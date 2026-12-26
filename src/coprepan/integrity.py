"""The closing check of an intake and the complete integrity check of the workspace (decision CPD-0077).

Both are :func:`coprepan.recovery.diagnose` with a scope. Every check on the record tables (torn tails, chains, recorded run
heads, ledger, requests, candidates, identity) is made by both, in full. They differ in what is **re-hashed**:

* the **closing check** (``closing-check/1``, the finalizer of an intake) re-reads the workspace packs, layer answers and
  preserved masters that the intake wrote, that are new or changed since they were last verified, or that a row appended
  since the last check names. An older, unchanged object is looked at (its pack index and size, its slot's file names, sizes
  and times) and not re-read; the check's record says how many;
* the **complete check** (``complete-check/1``, weekly, ``scripts/integrity_check.py``) re-reads every pack and layer answer
  -- the full audit, beside production: it takes no writer lock. The record tables are read from a copy cut at their last
  complete line when the check starts; an object a writer is appending to is read again, and reported as in flight, never as
  damage, while it keeps changing.

**No object falls between the two.** ``checks/integrity/`` holds what was verified, each object with the signature of its
files (names, sizes, modification times) as listed *before* it was read: ``coverage-complete.state`` (the last complete
check) and one ``closing-<intake>.state`` per intake. The closing check re-reads every object whose signature is not the
verified one. A change of content that keeps names, sizes and times (bit rot) is not visible to any listing: that is what
the complete check is for, and what it could not verify stays off the list until a check that started after it ended has
verified it. These files are caches, never evidence: each carries the SHA-256 of its content. While one that is there is
unreadable or does not fit its hash, nothing counts as verified and everything is read; the next finished complete check
moves it aside to ``<name>.damaged``, which nothing reads. Their order is a sequence number (``sequence.state``), not the
clock.

The complete check's receipts (``checks/integrity/receipts/``) are evidence of one run each; none is rewritten after its run. A
missing, old or failed one is shown and is no gate.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import threading
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator, Mapping

from . import __version__, evidence, extraction, layer_store, naming, pack, recovery
from .canonical import canonical_json, record_json, sha256_bytes, write_bytes_atomic, write_bytes_exclusive
from .core_pipeline import Workspace
from .exclusive import exclusive
from .identity import format_instant

CLOSING_VERSION = "closing-check/1"
COMPLETE_VERSION = "complete-check/1"
RECEIPT_SCHEMA = naming.schema_id("integrity-receipt", 1)
COVERAGE_SCHEMA = naming.schema_id("integrity-coverage", 1)
DIRECTORY = "checks/integrity"
REFERENCING = "scientific"                     # its tables name stored objects (recovery.NOT_THE_ACQUISITIONS)
COMPLETE_COVERAGE = "coverage-complete.state"
PROGRESS = "progress.state"
ATTEMPT = "attempt.json"
SET_ASIDE = ".damaged"                         # an unusable coverage file a complete check moved out of the way
SEQUENCE = "sequence.state"                    # the order of the coverage files: a clock set back does not reorder them
RECEIPTS = "receipts"
_KINDS = ("packs", "layers", "versions")
OLD_AFTER = timedelta(days=8)                 # a weekly check, and one day of catch-up
RESUME_WITHIN = timedelta(hours=72)           # an interrupted complete check carries on within this, else it starts again
IN_FLIGHT_RETRIES, IN_FLIGHT_PAUSE = 5, 2.0   # an object that changes while it is read is read again
OPEN_PACK_QUIET = timedelta(hours=1)           # an open pack written more recently is being written: not opened
OK, FINDINGS, OLD, MISSING, FAILED = "OK", "FINDINGS", "OLD", "MISSING", "FAILED"

_FETCH = re.compile(rb"ft1:[0-9a-f]{64}")
_PACK = re.compile(rb"pk1-[a-z]{2}_[a-z0-9]+(?:_[a-z0-9]+)*-[0-9]{8}-[0-9]{3}")
_HEX = re.compile(rb'"([0-9a-f]{64})"')
#: identity and label rows of an intake's own fetches name the layer slots it wrote, however long ago they were covered
_ROWS_NAMING_LAYERS = ("identity/versions.jsonl", "admission/labels.jsonl")


# --- the objects, listed ------------------------------------------------------------------------------------------------


def _signature(files: Iterable[tuple[str, int, int]]) -> str:
    return sha256_bytes(canonical_json(sorted(list(f) for f in files)))[:20]


def list_packs(directory: Path) -> dict[str, dict[str, Any]]:
    """``{pack id: {signature, sealed, bytes}}`` from one listing of the pack directory; no file is opened."""
    found: dict[str, list[tuple[str, int, int]]] = {}
    if directory.is_dir():
        with os.scandir(directory) as entries:
            for entry in entries:
                identifier = entry.name.split(".")[0]
                if pack.is_pack_id(identifier):
                    stat = entry.stat()
                    found.setdefault(identifier, []).append((entry.name, stat.st_size, stat.st_mtime_ns))
    out = {}
    for identifier, files in found.items():
        sizes = {name: size for name, size, _ in files}
        paths = pack._paths(directory, identifier)
        out[identifier] = {"signature": _signature(files), "sealed": paths["manifest"].name in sizes,
                           "bytes": sizes.get(paths["sealed"].name, sizes.get(paths["open"].name, 0))}
    return out


def _slot_signature(slot: str) -> str | None:
    """The signature of the files of one layer slot, ``None`` while it holds no promoted answer."""
    files: list[tuple[str, int, int]] = []
    promoted = False
    with os.scandir(slot) as answers:
        for answer in answers:
            if not answer.is_dir():
                stat = answer.stat()
                files.append((answer.name, stat.st_size, stat.st_mtime_ns))
                continue
            with os.scandir(answer.path) as inside:
                for item in inside:
                    stat = item.stat()
                    files.append((f"{answer.name}/{item.name}", stat.st_size, stat.st_mtime_ns))
                    promoted = promoted or item.name == layer_store.MARKER_NAME
    return _signature(files) if promoted else None


def list_layers(directory: Path) -> dict[str, tuple[str | None, Path]]:
    """``{"stage/fingerprint": (signature, slot directory)}``: the slots ``recovery.diagnose`` would read. Directory
    listings only; no file is opened."""
    out: dict[str, tuple[str | None, Path]] = {}
    if not directory.is_dir():
        return out
    for stage in os.scandir(directory):
        if not stage.is_dir() or stage.name == ".staging":
            continue
        for prefix in os.scandir(stage.path):
            if not prefix.is_dir():
                continue
            with os.scandir(prefix.path) as slots:
                for slot in slots:
                    if slot.is_dir():
                        out[f"{stage.name}/{slot.name}"] = (_slot_signature(slot.path), Path(slot.path))
    return out


def _key(slot: Path) -> str:
    return f"{slot.parent.parent.name}/{slot.name}"


# --- the record tables: where a check ended, and what came after --------------------------------------------------------


def _relative_tables(root: Path) -> list[str]:
    return [path.relative_to(root).as_posix() for path in recovery._tables(root)]


def _referencing_tables(root: Path) -> list[str]:
    """Tables that are no part of the acquisition record (nothing checks them here) but whose rows name objects of the
    workspace: the ledger of scientific processing, whose documents rest on stored layer answers."""
    return [path.relative_to(root).as_posix() for path in sorted((root / REFERENCING).glob("*.jsonl"))]


def _end_of_lines(path: Path, size: int) -> tuple[int, int]:
    """``(bytes up to the last complete line, length of that line)`` within the first ``size`` bytes."""
    window = 1 << 16
    with open(path, "rb") as handle:
        while True:
            start = max(0, size - window)
            handle.seek(start)
            data = handle.read(size - start)
            end = data.rfind(b"\n")
            before = data.rfind(b"\n", 0, end) if end > 0 else -1
            if end >= 0 and (before >= 0 or start == 0):
                return start + end + 1, end - before
            if start == 0:
                return 0, 0
            window *= 4


def anchor_of(path: Path) -> dict[str, Any]:
    size, length = _end_of_lines(path, path.stat().st_size)
    with open(path, "rb") as handle:
        handle.seek(size - length)
        last = handle.read(length)
    return {"size": size, "last_len": length, "last_sha": sha256_bytes(last)}


def table_anchors(root: Path, tables: Callable[[Path], list[str]] = _relative_tables) -> dict[str, dict[str, Any]]:
    return {relative: anchor_of(root / relative) for relative in tables(root)}


def _holds(path: Path, anchor: Mapping[str, Any] | None) -> bool:
    if anchor is None or path.stat().st_size < anchor["size"]:
        return False
    with open(path, "rb") as handle:
        handle.seek(anchor["size"] - anchor["last_len"])
        return sha256_bytes(handle.read(anchor["last_len"])) == anchor["last_sha"]


def _lines_from(path: Path, offset: int) -> Iterator[bytes]:
    with open(path, "rb", buffering=1 << 20) as handle:
        handle.seek(offset)
        for line in handle:
            if line.endswith(b"\n"):
                yield line


def references(root: Path, anchors: Mapping[str, Mapping[str, Any]], own_fetches: set[str],
               fingerprints: set[str]) -> dict[str, Any]:
    """What the rows appended since ``anchors`` name: fetches, packs, layer slots (a slot is named by its fingerprint:
    of the 64-digit values only those in ``fingerprints`` are kept). A table without an anchor, or whose anchor no longer
    holds, is read as all new. ``named_fetches`` and ``named_packs`` decide which masters of other intakes are read on the
    share: they come **only** from rows of the preservation ledger after an anchor that holds, so that neither a missing
    anchor nor a reprocessing (which writes no ledger row) turns into a read of the share."""
    fetches: set[str] = set()
    packs: set[str] = set()
    hexes: set[str] = set()
    named_fetches: set[str] = set()
    named_packs: set[str] = set()
    new_rows = 0
    for relative in _relative_tables(root) + _referencing_tables(root):
        path = root / relative
        anchor = anchors.get(relative)
        held = _holds(path, anchor)
        for line in _lines_from(path, anchor["size"] if held else 0):
            new_rows += 1
            found = {m.decode("ascii") for m in _FETCH.findall(line)}
            named = {m.decode("ascii") for m in _PACK.findall(line)}
            fetches |= found
            packs |= named
            hexes.update(fingerprints.intersection(m.decode("ascii") for m in _HEX.findall(line)))
            if held and relative == evidence.LEDGER:
                named_fetches |= found
                named_packs |= named
        if relative in _ROWS_NAMING_LAYERS and held and own_fetches:
            for line in _lines_from(path, 0):
                if any(m.decode("ascii") in own_fetches for m in _FETCH.findall(line)):
                    hexes.update(fingerprints.intersection(m.decode("ascii") for m in _HEX.findall(line)))
    return {"fetches": fetches, "packs": packs, "hexes": hexes, "named_fetches": named_fetches, "named_packs": named_packs,
            "new_rows": new_rows}


def preserved_since(root: Path, anchor: Mapping[str, Any] | None) -> set[str]:
    """The packs that ledger rows after ``anchor`` report as preserved; none without an anchor that holds."""
    path = root / evidence.LEDGER
    if not path.is_file() or not _holds(path, anchor):
        return set()
    return {m.decode("ascii") for line in _lines_from(path, anchor["size"]) if b'"RAW_PRESERVED"' in line for m in _PACK.findall(line)}


# --- what has been verified ---------------------------------------------------------------------------------------------


def _directory(root: Path) -> Path:
    return Path(root) / DIRECTORY


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None
    return value if isinstance(value, dict) else None


def _sealed(content: Any) -> bytes:
    """A cache record with the hash of its content."""
    return canonical_json({"content": content, "sha256": sha256_bytes(canonical_json(content))})


def _opened(data: bytes) -> Any:
    """The content of a sealed cache record, ``None`` when it is not one whose hash fits."""
    try:
        value = json.loads(data.decode("utf-8"))
        if value["sha256"] == sha256_bytes(canonical_json(value["content"])):
            return value["content"]
    except (ValueError, KeyError, TypeError, RecursionError):
        pass
    return None


def _read_state(path: Path) -> Any:
    try:
        return _opened(path.read_bytes())
    except OSError:
        return None


def _write_state(path: Path, content: Any) -> None:
    write_bytes_atomic(path, _sealed(content))


def _names(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _coverage_row(path: Path) -> dict[str, Any] | None:
    """One coverage file, or ``None`` when it is missing, damaged or not of the expected shape: more is read then."""
    row = _read_state(path)
    try:
        ok = (row["schema"] == COVERAGE_SCHEMA and type(row["seq"]) is int
              and all(0 <= a["last_len"] <= a["size"] and isinstance(a["last_sha"], str) for a in row["anchors"].values())
              and all(isinstance(value, str) for kind in _KINDS for value in row[kind].values())
              and all(_names(row["failed"][kind]) for kind in _KINDS))
        if path.name == COMPLETE_COVERAGE:
            ok = (ok and type(row["seq_end"]) is int and isinstance(row["started_at"], str) and isinstance(row["receipt"], str)
                  and all(_names(row["gone"][kind]) for kind in _KINDS))
        else:
            ok = ok and isinstance(row["intake_id"], str) and _names(row["masters_failed"])
    except (KeyError, TypeError, AttributeError):
        return None
    return row if ok else None


def _coverage_files(directory: Path) -> dict[str, list[int]]:
    """``{name: [size, modification time]}`` of the coverage files that are there."""
    out = {}
    for path in (directory / COMPLETE_COVERAGE, *directory.glob("closing-*.state")):
        try:
            stat = path.stat()
        except OSError:
            continue
        out[path.name] = [stat.st_size, stat.st_mtime_ns]
    return out


def _set_aside_unusable(directory: Path, listed: Mapping[str, list[int]]) -> dict[str, list[str]]:
    """Move out of the way, to ``<name>.damaged`` (one generation, read by nothing), the coverage files that cannot be read
    and are still as ``listed`` when the complete check started. What such a file held is older than that start, so the
    check has read the objects itself since. A file that is new or changed since stays, a readable one always does."""
    there, moved, kept = _coverage_files(directory), [], []
    for name, as_listed in sorted(listed.items()):
        if there.get(name) != as_listed or _coverage_row(directory / name) is not None:
            continue
        try:
            os.replace(directory / name, directory / (name + SET_ASIDE))
        except OSError as error:
            kept.append(f"{name}: {type(error).__name__}")
        else:
            moved.append(name)
    return {"moved_aside": moved, "not_moved": kept} if moved or kept else {}


def _position(directory: Path) -> int:
    """The highest sequence number given out: the counter, or failing that the highest on a coverage file."""
    counter = _read_state(directory / SEQUENCE)
    if type(counter) is int:
        return counter
    rows = [_coverage_row(path) for path in (directory / COMPLETE_COVERAGE, *directory.glob("closing-*.state"))]
    return max((max(row["seq"], row.get("seq_end", 0)) for row in rows if row is not None), default=0)


def load_coverage(root: Path, *, exclude: str | None = None, despite_unusable_rows: bool = False) -> dict[str, Any]:
    """What the last complete check and the closing checks since then verified. ``exclude``: an intake whose own closing
    record is not counted as verification, so that its finalization run again reads what it read before. ``unusable``: the
    coverage files that are there and cannot be read; with one of them nothing counts as verified -- except, with
    ``despite_unusable_rows``, what the readable files hold while the complete check's own coverage is not among them."""
    directory = _directory(root)
    out: dict[str, Any] = {"complete_started_at": None, "closing_checks": 0, "anchors": {}, "packs": {}, "layers": {}, "versions": {},
                           "masters_failed": [], "masters_anchor": None, "unusable": []}
    base = _coverage_row(directory / COMPLETE_COVERAGE)
    if base is not None:
        out["complete_started_at"] = base["started_at"]
    rows = {path: _coverage_row(path) for path in sorted(directory.glob("closing-*.state"))}
    closing, unmerged, latest = [], [], None
    for row in filter(None, rows.values()):
        if row["intake_id"] == exclude:
            unmerged.append(row)
            continue
        if latest is None or row["seq"] > latest["seq"]:
            latest = row
        (closing if base is None or row["seq"] > base["seq"] else unmerged).append(row)
    closing.sort(key=lambda r: r["seq"])
    out["closing_checks"] = len(closing)
    if latest is not None:
        # the complete check reads no master: it must neither move the point from which newly preserved packs are looked
        # for, nor forget a master that is still to be read
        out["masters_anchor"] = latest["anchors"].get(evidence.LEDGER)
        out["masters_failed"] = latest["masters_failed"]
    out["unusable"] = [path.name for path, row in [(directory / COMPLETE_COVERAGE, base), *rows.items()]
                       if row is None and path.exists()]
    if out["unusable"] and not (despite_unusable_rows and COMPLETE_COVERAGE not in out["unusable"]):
        # what such a file held is unknown: a failure, or that something is gone. Without it the other files could vouch
        # for a damaged object, or report as gone what was already reported.
        return out
    for row in ([] if base is None else [base]) + closing:
        for kind in _KINDS:
            for key in row["failed"][kind]:                 # read and not verified: no longer on the list
                out[kind].pop(key, None)
            out[kind].update(row[kind])
        out["anchors"].update(row["anchors"])
    if base is not None:
        # a check that ran beside the complete check may have read an object before it was damaged: what the complete check
        # could not verify stays off the list unless a check that started after it ended verified it. What it found gone is
        # forgotten only once its receipt says so.
        after = [row for row in closing if row["seq"] > base["seq_end"]]
        reported = (directory / RECEIPTS / base["receipt"]).is_file()
        for kind in _KINDS:
            for key in base["failed"][kind] + (base["gone"][kind] if reported else []):
                if not any(key in row[kind] for row in after):
                    out[kind].pop(key, None)
    # a row that is not merged (no newer than the complete check, or this intake's own) may still be the last to have read
    # an object: what it could not verify stays off the list unless a check after it verified it
    others = [row for row in filter(None, rows.values()) if row["intake_id"] != exclude]
    for row in unmerged:
        for kind in _KINDS:
            for key in row["failed"][kind]:
                if not any(key in later[kind] for later in others if later["seq"] > row["seq"]):
                    out[kind].pop(key, None)
    return out


def _missing(coverage: Mapping[str, Any], packs: Mapping[str, Any], layers: Mapping[str, tuple[str | None, Path]]) -> tuple[list[str], list[str]]:
    """``(pack ids, layer keys)`` that were verified earlier and are not there."""
    return (sorted(set(coverage["packs"]) - set(packs)),
            [key for key in sorted(coverage["layers"]) if layers.get(key, (None,))[0] is None])


def _gone(coverage: Mapping[str, Any], packs: Mapping[str, Any], layers: Mapping[str, tuple[str | None, Path]]) -> list[str]:
    lost_packs, lost_layers = _missing(coverage, packs, layers)
    return [f"pack {identifier}" for identifier in lost_packs] + [f"layer answer {key}" for key in lost_layers]


# --- the scopes ---------------------------------------------------------------------------------------------------------


def _listed_pack(directory: Path, identifier: str) -> tuple[str, dict[str, Any], list[Any] | None, tuple[str, str] | None]:
    """A sealed pack that is not re-read: its index (which the manifest binds) gives the fetches it holds, and the pack file
    has the size the manifest states. No byte of the pack is read."""
    paths = pack._paths(directory, identifier)
    try:
        entries = pack.read_index(directory, identifier)
        if paths["sealed"].stat().st_size != pack._manifest(paths, identifier)["pack_size_bytes"]:
            raise pack.PackError(f"{identifier}: the sealed pack has not the size its manifest states")
    except (pack.PackError, OSError, ValueError, KeyError, TypeError) as error:
        return identifier, {"state": "DAMAGED", "error": str(error)}, None, ("damaged", f"{identifier}: {error}")
    return identifier, {"state": "SEALED", "fetches": len(entries)}, entries, None


class _Listed(recovery.ReadEverything):
    """A scope over objects listed before they are read."""

    def __init__(self, packs: Mapping[str, Mapping[str, Any]], layers: Mapping[str, tuple[str | None, Path]]) -> None:
        self.listed_packs, self.listed_layers = packs, layers
        self.read_packs: set[str] = set()
        self.read_slots: set[str] = set()
        self.verified_packs: dict[str, str] = {}
        self.verified_layers: dict[str, str] = {}
        self.verified_versions: dict[str, str] = {}
        self.fingerprints_read: set[str] = set()
        self.versions_read: set[str] = set()
        self.fetch_packs: dict[str, str] = {}

    def prepare(self, objects: Workspace, book: Any) -> None:
        if book is not None:
            for record in book.records():
                named = (record.details or {}).get("pack_id")
                if named:
                    self.fetch_packs[record.subject] = named

    def pack_ids(self, directory: Path) -> list[str]:
        return sorted(self.listed_packs)

    def leftovers(self, root, preservation_root):
        """The workspace without its layer store (abandoned writes there are counted beside), and no preservation root:
        a walk of both grows with the stock, and leftovers decide no classification."""
        staging, sidecars = 0, []
        for directory, subdirectories, files in os.walk(root):
            if Path(directory) == root:
                subdirectories[:] = [d for d in subdirectories if d != "layers"]
            staging += sum(1 for name in files if ".part-" in name)
            sidecars += [name for name in files if ".torn-" in name]
        return {"staging_files": staging, "identity_rebuilds": sorted(p.name for p in root.glob("identity.*") if p.is_dir()),
                "torn_sidecars": sorted(sidecars)}

    def _pack_ok(self, identifier: str) -> None:
        if self.listed_packs[identifier]["sealed"]:
            self.verified_packs[identifier] = self.listed_packs[identifier]["signature"]

    def _slot_ok(self, key: str) -> None:
        signature = self.listed_layers.get(key, (None,))[0]
        if signature is not None:
            self.verified_layers[key] = signature

    def holds_slot(self, stage: str, fingerprint: str) -> bool:
        return self.listed_layers.get(f"{stage}/{fingerprint}", (None,))[0] is not None

    def version_verified(self, version: str, row: dict[str, Any]) -> None:
        self.verified_versions[version] = _row_hash(row)


def _row_hash(row: Mapping[str, Any]) -> str:
    return sha256_bytes(canonical_json(dict(row)))[:20]


class ClosingScope(_Listed):
    def __init__(self, packs, layers, *, coverage: Mapping[str, Any], own_packs: set[str], own_fetches: set[str],
                 refs: Mapping[str, Any], masters: set[str]) -> None:
        super().__init__(packs, layers)
        self.coverage, self.own_packs, self.own_fetches, self.refs, self.masters = coverage, own_packs, own_fetches, refs, masters
        self.why: dict[str, Counter] = {"packs": Counter(), "layer_answers": Counter()}
        self.failed_masters: list[str] = []
        self.masters_read: dict[str, bool] = {}
        self.wanted: set[str] = set()                    # the masters that were to be read
        self.preserved: set[str] | None = None           # packs the ledger calls preserved; None while it cannot be read

    def masters_checked(self, verified, failed):
        self.masters_read, self.failed_masters = dict(verified), list(failed)

    def prepare(self, objects: Workspace, book: Any) -> None:
        super().prepare(objects, book)
        referenced = set(self.refs["packs"]) | {self.fetch_packs[f] for f in self.refs["fetches"] if f in self.fetch_packs}
        for identifier, held in self.listed_packs.items():
            why = ("of_this_intake" if identifier in self.own_packs
                   else "new_or_changed" if self.coverage["packs"].get(identifier) != held["signature"]
                   else "named_by_new_rows" if identifier in referenced else None)
            if why:
                self.read_packs.add(identifier)
                self.why["packs"][why] += 1
        for key, (signature, _slot) in self.listed_layers.items():
            why = ("named_by_new_rows" if key.split("/", 1)[1] in self.refs["hexes"]
                   else "new_or_changed" if signature is None or self.coverage["layers"].get(key) != signature else None)
            if why:
                self.read_slots.add(key)
                self.fingerprints_read.add(key.split("/", 1)[1])
                self.why["layer_answers"][why] += 1
        # the masters on the share: this intake's packs, those that ledger rows appended since a known point name, and any
        # that did not verify, or could not be read, last time
        others = set(self.coverage["masters_failed"]) | set(self.refs["named_packs"])
        others |= {self.fetch_packs[f] for f in self.refs["named_fetches"] if f in self.fetch_packs}
        self.wanted = set(self.masters) | others
        if book is not None:
            states = book.states()

            def in_state(state: str) -> set[str]:
                return {self.fetch_packs[f] for f, held in states.items() if held == state and f in self.fetch_packs}

            self.preserved = in_state("RAW_PRESERVED")
            # another intake's promotion that is not recorded to the end is the preservation worker's, not a finding here
            self.masters.update((others & self.preserved) - in_state("PRESERVATION_PENDING"))

    def read_pack(self, directory, identifier):
        held = self.listed_packs[identifier]
        if identifier not in self.read_packs and held["sealed"]:
            return _listed_pack(directory, identifier)
        result = recovery._read_pack(directory, identifier)
        if result[3] is None:
            self._pack_ok(identifier)
        return result

    def layer_slots(self, layers):
        return sorted(self.listed_layers[key][1] for key in self.read_slots)

    def read_slot(self, store, slot):
        finding = recovery._read_slot(store, slot)
        if finding is None:
            self._slot_ok(_key(slot))
        return finding

    def reads_version(self, version, row):
        read = (self.coverage["versions"].get(version) != _row_hash(row) or row.get("fetch_id") in self.own_fetches
                or row.get("extraction_fingerprint") in self.fingerprints_read)
        if read:
            self.versions_read.add(version)
        return read

    def findings(self):
        lost = _gone(self.coverage, self.listed_packs, self.listed_layers)
        return [f"EVIDENCE LOST: {len(lost)} objects verified earlier are gone: {lost[:5]}"] if lost else []


# --- the closing check --------------------------------------------------------------------------------------------------


def closing_check(workspace_root: Path, preservation_root: Path | None, *, intake_id: str, own_packs: set[str],
                  own_fetches: set[str], now: datetime, part_seconds: dict[str, float] | None = None,
                  clock: Callable[[], float] | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """``(diagnosis, record)`` of the closing check of one intake. The caller holds the writer lock of the workspace's
    ledger; nothing but this module's own cache is written."""
    root = Path(workspace_root)
    objects = Workspace(root)
    directory = _directory(root)
    try:                                              # taken before anything is read: the place of this check among the others
        sequence: int | None = _position(directory) + 1
        _write_state(directory / SEQUENCE, sequence)
    except OSError:
        sequence = None                               # no record of this check then: the next one reads more
    coverage = load_coverage(root, exclude=intake_id)
    anchors = {**table_anchors(root), **table_anchors(root, _referencing_tables)}
    packs, layers = list_packs(objects.packs), list_layers(objects.layers)
    refs = references(root, coverage["anchors"], own_fetches, {key.split("/", 1)[1] for key in layers})
    refs["named_packs"] |= preserved_since(root, coverage["masters_anchor"])
    masters = set(own_packs)
    scope = ClosingScope(packs, layers, coverage=coverage, own_packs=set(own_packs), own_fetches=set(own_fetches), refs=refs,
                         masters=masters)
    diagnosis = recovery.diagnose(root, preservation_root, master_scope=masters, part_seconds=part_seconds, clock=clock, scope=scope)

    # a master that was to be read and was not (its workspace pack is damaged, the ledger cannot be read) is carried over,
    # or the anchor moves past the row that named it
    unread = scope.wanted - set(scope.masters_read if preservation_root is not None else ())
    if scope.preserved is not None:                # what the ledger does not call preserved, a later row of it names
        unread &= scope.preserved
    row = {"schema": COVERAGE_SCHEMA, "version": CLOSING_VERSION, "intake_id": intake_id, "seq": sequence, "at": format_instant(now),
           "anchors": anchors, "packs": scope.verified_packs, "layers": scope.verified_layers, "versions": scope.verified_versions,
           "failed": {"packs": sorted(scope.read_packs - set(scope.verified_packs)),
                      "layers": sorted(scope.read_slots - set(scope.verified_layers)),
                      "versions": sorted(scope.versions_read - set(scope.verified_versions))},
           "masters_failed": sorted(set(scope.failed_masters) | unread)}
    if sequence is not None:
        try:
            _write_state(directory / f"closing-{intake_id}.state", row)
        except OSError:
            pass                                   # a cache: without it the next check reads more

    answers = {key for key, (signature, _) in layers.items() if signature is not None}
    skipped_packs = [identifier for identifier in packs if identifier not in scope.read_packs and packs[identifier]["sealed"]]
    versions = (diagnosis.get("identity") or {}).get("versions", 0)
    complete = complete_status(root, now)
    basis = (f"unusable cache files in {DIRECTORY} ({', '.join(coverage['unusable'][:3])}): nothing counted as verified and "
             "everything was read; the next finished complete check moves them aside" if coverage["unusable"] else
             "no complete check and no earlier closing check: everything was read"
             if coverage["complete_started_at"] is None and not coverage["closing_checks"] else
             (f"the complete check started {coverage['complete_started_at']}" if coverage["complete_started_at"] else "no complete check")
             + f" and {coverage['closing_checks']} closing checks after it")
    record = {
        "version": CLOSING_VERSION,
        "basis": basis,
        "complete_check": {name: complete.get(name) for name in ("state", "ended_at", "result", "receipt", "unfinished_attempt_since")},
        "read": {"packs": len(packs) - len(skipped_packs), "pack_bytes": sum(packs[i]["bytes"] for i in packs if i not in set(skipped_packs)),
                 "layer_answers": dict(sorted(Counter(key.split("/")[0] for key in scope.read_slots & answers).items())),
                 "version_layer_relations": len(scope.versions_read), "masters_on_root": diagnosis.get("masters_checked_on_root", 0),
                 "rows_appended_since_the_last_check": refs["new_rows"],
                 "because": {kind: dict(sorted(counts.items())) for kind, counts in scope.why.items()}},
        "not_reread": {"packs": len(skipped_packs), "pack_bytes": sum(packs[i]["bytes"] for i in skipped_packs),
                       "layer_answers": dict(sorted(Counter(key.split("/")[0] for key in answers - scope.read_slots).items())),
                       "version_layer_relations": max(0, versions - len(scope.versions_read)),
                       "masters_on_root": diagnosis.get("masters_not_checked", 0),
                       "masters_carried_over": len(unread),
                       "preservation_root_leftovers": "not listed"},
    }
    return diagnosis, record


def describe(record: Mapping[str, Any]) -> str:
    """One line of a closing record, for a check's detail text and a log."""
    skipped, complete = record["not_reread"], record["complete_check"]
    since = f" of {complete['ended_at']}" if complete.get("ended_at") else ""
    carried = f" ({skipped['masters_carried_over']} still to be read)" if skipped.get("masters_carried_over") else ""
    return (f"not re-read: {skipped['packs']} packs, {sum(skipped['layer_answers'].values())} layer answers, "
            f"{skipped['masters_on_root']} masters on the root{carried}; last complete check: {complete['state']}{since}")


# --- the last complete check --------------------------------------------------------------------------------------------


def _receipts(directory: Path) -> list[Path]:
    """The receipts of complete checks, the newest last."""
    found = (directory / RECEIPTS).glob("complete-*.json") if (directory / RECEIPTS).is_dir() else []
    return sorted(path for path in found if not path.name.endswith(".diagnosis.json"))


def recent_complete_check(workspace_root: Path, now: datetime) -> str | None:
    """``started_at`` of a complete check that stands in for a full audit that is due by its age alone
    (:mod:`coprepan.incremental_check`), else ``None``. Only the newest receipt counts: of this schema and version, result
    ``OK``, started not after ``now`` and not more than :data:`OLD_AFTER` ago, with no layer answer left in flight (the
    incremental check re-reads old answers only in rotation). None either while the coverage names another receipt: a later
    complete check wrote what it verified and was stopped before its own."""
    receipts = _receipts(_directory(workspace_root))
    if not receipts:
        return None
    coverage = _coverage_row(_directory(workspace_root) / COMPLETE_COVERAGE)
    if coverage is not None and coverage["receipt"] != receipts[-1].name:
        return None
    last = _read_json(receipts[-1])
    try:
        if (last["schema"], last["check_version"], last["result"]) != (RECEIPT_SCHEMA, COMPLETE_VERSION, OK):
            return None
        if any(entry.startswith("layer ") for entry in last["in_flight_not_judged"]):
            return None
        age = now - datetime.fromisoformat(last["started_at"].replace("Z", "+00:00"))
        return last["started_at"] if timedelta(0) <= age <= OLD_AFTER else None
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def complete_status(workspace_root: Path, now: datetime) -> dict[str, Any]:
    """``OK`` · ``OLD`` (older than :data:`OLD_AFTER`) · ``FAILED`` (the last one found something) · ``MISSING``. From the
    receipts alone; an attempt that started after the last receipt and has none is named."""
    directory = _directory(workspace_root)
    receipts = _receipts(directory)
    out: dict[str, Any] = {"state": MISSING, "ended_at": None, "result": None, "receipt": None}
    if receipts:
        last = _read_json(receipts[-1])
        out["receipt"] = f"{DIRECTORY}/{RECEIPTS}/{receipts[-1].name}"
        try:
            if last["schema"] != RECEIPT_SCHEMA:
                raise ValueError("not a receipt")
            ended = datetime.fromisoformat(last["ended_at"].replace("Z", "+00:00"))
            result, age = str(last["result"]), now - ended
            out.update(ended_at=last["ended_at"], result=result, age_days=round(age.total_seconds() / 86400, 1),
                       state=FAILED if result != OK else OLD if age > OLD_AFTER else OK)
        except (KeyError, TypeError, ValueError, AttributeError):
            out.update(state=FAILED, unusable=True)
    attempt = _read_json(directory / ATTEMPT)
    if attempt is not None:
        out["unfinished_attempt_since"] = attempt.get("started_at")
    return out


def attention(status: Mapping[str, Any]) -> str | None:
    """What an operator should read about the complete check, or ``None``. Never a hold."""
    state = status["state"]
    unfinished = status.get("unfinished_attempt_since")
    tail = f" (an attempt started {unfinished} has not finished)" if unfinished else ""
    if state == OK:
        return None
    if state == FAILED and status.get("unusable"):
        return f"the receipt of the last complete integrity check cannot be used: {status.get('receipt')}{tail}"
    if state == FAILED:
        return f"the last complete integrity check found damage: read {status.get('receipt')}{tail}"
    if state == OLD:
        return f"the last complete integrity check is {status.get('age_days')} days old (scripts/integrity_check.py complete){tail}"
    return f"no complete integrity check of the workspace on record (scripts/integrity_check.py complete){tail}"


# --- the complete check -------------------------------------------------------------------------------------------------


class CompleteScope(_Listed):
    """Everything listed at the start, read beside a writer. ``done``: what an interrupted attempt already verified, by
    signature; it is not read again."""

    def __init__(self, packs, layers, *, done: Mapping[str, Mapping[str, str]], progress: Callable[[str, str, str], None],
                 pause: float = IN_FLIGHT_PAUSE, sleep: Callable[[float], None] = time.sleep) -> None:
        super().__init__(packs, layers)
        self.done, self.progress, self.pause, self.sleep = done, progress, pause, sleep
        self.in_flight: list[str] = []
        self.in_flight_packs: set[str] = set()
        self.resumed: Counter = Counter()
        self.failed_packs: set[str] = set()
        self.failed_slots: set[str] = set()

    def _files_of(self, directory: Path, identifier: str) -> list[tuple[str, int, int]]:
        out = []
        for path in pack._paths(directory, identifier).values():
            try:
                stat = path.stat()
            except OSError:
                continue
            out.append((path.name, stat.st_size, stat.st_mtime_ns))
        return out

    def _being_written(self, directory: Path, identifier: str) -> bool:
        written = max((mtime for _name, _size, mtime in self._files_of(directory, identifier)), default=0)
        return time.time() - written / 1e9 < OPEN_PACK_QUIET.total_seconds()

    def _settled(self, read: Callable[[], Any], failed: Callable[[Any], bool], look: Callable[[], Any]) -> tuple[Any, bool]:
        """``(result, settled)``: a finding counts only when the object did not change around the read."""
        result = None
        for _ in range(IN_FLIGHT_RETRIES):
            before = look()
            result = read()
            if not failed(result):
                return result, True
            self.sleep(self.pause)
            if look() == before:
                return result, True
        return result, False

    def read_pack(self, directory, identifier):
        held = self.listed_packs[identifier]
        if not held["sealed"] and self._being_written(directory, identifier):
            # not opened at all: while it is open here, Windows refuses the writer the rename that seals it
            self.in_flight.append(f"pack {identifier}")
            self.in_flight_packs.add(identifier)
            return identifier, {"state": "IN_FLIGHT"}, [], None
        if held["sealed"] and self.done["packs"].get(identifier) == held["signature"]:
            self.resumed["packs"] += 1
            listed = _listed_pack(directory, identifier)
            if listed[3] is None:
                self.verified_packs[identifier] = held["signature"]
            else:
                self.failed_packs.add(identifier)
            return listed
        result, settled = self._settled(lambda: recovery._read_pack(directory, identifier), lambda r: r[3] is not None,
                                        lambda: self._files_of(directory, identifier))
        if not settled:
            self.in_flight.append(f"pack {identifier}")
            self.in_flight_packs.add(identifier)
            return identifier, {"state": "IN_FLIGHT"}, [], None
        if result[3] is None:
            self._pack_ok(identifier)
            if held["sealed"]:
                self.progress("packs", identifier, held["signature"])
        else:
            self.failed_packs.add(identifier)
        return result

    def undecided(self, fetch_id):
        return self.fetch_packs.get(fetch_id) in self.in_flight_packs

    def layer_slots(self, layers):
        slots = []
        for key, (signature, slot) in self.listed_layers.items():
            if signature is not None and self.done["layers"].get(key) == signature:
                self.resumed["layers"] += 1
                self.verified_layers[key] = signature
            else:
                slots.append(slot)
        return sorted(slots)

    def read_slot(self, store, slot):
        finding, settled = self._settled(lambda: recovery._read_slot(store, slot), lambda f: f is not None,
                                         lambda: _slot_signature(str(slot)))
        if not settled:
            self.in_flight.append(f"layer {_key(slot)}")
            return None
        if finding is None:
            self._slot_ok(_key(slot))
            if _key(slot) in self.verified_layers:
                self.progress("layers", _key(slot), self.verified_layers[_key(slot)])
        else:
            self.failed_slots.add(_key(slot))
        return finding

    def reads_version(self, version, row):
        key = f"{extraction.STAGE}/{row.get('extraction_fingerprint')}"
        signature = self.listed_layers.get(key, (None,))[0]
        if signature is not None and self.done["layers"].get(key) == signature and self.done["versions"].get(version) == _row_hash(row):
            self.verified_versions[version] = _row_hash(row)
            self.resumed["versions"] += 1
            return False
        self.versions_read.add(version)
        return True

    def version_verified(self, version, row):
        super().version_verified(version, row)
        self.progress("versions", version, self.verified_versions[version])


class _Progress:
    """What an attempt has verified, appended in batches: the cache from which an interrupted attempt carries on. Its
    first line keeps what was taken when the check started (``coverage_files``: the coverage files there then)."""

    def __init__(self, path: Path, started_at: str, now: datetime, sequence: int, coverage_files: dict[str, list[int]]) -> None:
        self.path, self.lock, self.buffer = path, threading.Lock(), []
        self.done: dict[str, dict[str, str]] = {kind: {} for kind in _KINDS}
        self.started_at, self.sequence, self.resumed = started_at, sequence, False
        self.coverage_files = coverage_files
        try:
            head, *batches = [_opened(line) for line in path.read_bytes().split(b"\n")[:-1]]
            if (now - datetime.fromisoformat(head["started_at"].replace("Z", "+00:00")) <= RESUME_WITHIN
                    and head["version"] == COMPLETE_VERSION and type(head["seq"]) is int):
                for batch in batches:
                    for kind, key, signature in batch:          # a damaged line opens as None: nothing is resumed
                        self.done[kind][key] = signature
                self.started_at, self.sequence, self.resumed = head["started_at"], head["seq"], True
                self.coverage_files = head.get("coverage_files", {})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        if not self.resumed:
            self.done = {kind: {} for kind in _KINDS}
            head = {"version": COMPLETE_VERSION, "started_at": started_at, "seq": sequence, "coverage_files": coverage_files}
            write_bytes_atomic(path, _sealed(head) + b"\n")
        else:
            data = path.read_bytes()
            if not data.endswith(b"\n"):       # a half line of the interrupted attempt
                write_bytes_atomic(path, data[: data.rfind(b"\n") + 1])

    def add(self, kind: str, key: str, signature: str) -> None:
        with self.lock:
            self.buffer.append([kind, key, signature])
            if len(self.buffer) >= 200:
                self._flush()

    def _flush(self) -> None:
        if self.buffer:
            with open(self.path, "ab") as handle:
                handle.write(_sealed(self.buffer) + b"\n")
            self.buffer = []

    def flush(self) -> None:
        with self.lock:
            self._flush()


#: Referencing tables are copied before what they refer to, so that every reference in the copy is satisfied by what is
#: copied, or listed, after it: identity names documents, ledger states and layers; candidates name events; the ledger
#: names packs. The run records, whose heads name rows of the tables, are copied first of all.
_SNAPSHOT_ORDER = ("identity/relations", "identity/versions", "identity/observations", "identity/documents", "admission/",
                   "discovery/candidates", "discovery/events", "discovery/qualifications", "discovery/inputs", "requests/")


def _copy_prefix(source: Path, target: Path, *, pause: float, sleep: Callable[[float], None]) -> None:
    """The complete lines of a table as it is now. An incomplete last line that does not change for ``pause`` seconds is
    nobody's write in progress: it is copied, and reported as the torn tail it is."""
    size = source.stat().st_size
    cut = _end_of_lines(source, size)[0] if size else 0
    if cut != size:
        sleep(pause)
        if source.stat().st_size == size:
            cut = size
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(source, "rb") as reader, open(target, "wb") as writer:
        left = cut
        while left:
            block = reader.read(min(left, 1 << 20))
            if not block:
                break
            writer.write(block)
            left -= len(block)


def _copy_runs(source: Path, target: Path) -> None:
    """The run records. A writer's temporary file that is gone again before it is copied is not a record."""
    for directory, _subdirectories, files in os.walk(source):
        into = target / Path(directory).relative_to(source)
        into.mkdir(parents=True, exist_ok=True)
        for name in files:
            if ".part-" in name:
                continue
            try:
                shutil.copy2(Path(directory) / name, into / name)
            except FileNotFoundError:
                continue


def snapshot(root: Path, target: Path, *, pause: float = IN_FLIGHT_PAUSE, sleep: Callable[[float], None] = time.sleep) -> int:
    """Copy the record of a workspace (run records and line tables) below ``target``. Returns the bytes copied."""
    target.mkdir(parents=True)
    if (root / "runs").is_dir():
        _copy_runs(root / "runs", target / "runs")

    def order(relative: str) -> tuple[int, str]:
        if relative.startswith("ledgers/"):
            return len(_SNAPSHOT_ORDER) + 1, relative
        return next((n for n, prefix in enumerate(_SNAPSHOT_ORDER) if relative.startswith(prefix)), len(_SNAPSHOT_ORDER)), relative

    copied = 0
    for relative in sorted(_relative_tables(root), key=order):
        try:
            _copy_prefix(root / relative, target / relative, pause=pause, sleep=sleep)
        except FileNotFoundError:          # gone since it was listed: as if it had not been listed
            continue
        copied += (target / relative).stat().st_size
    return copied


def _size(path: Path) -> int:
    try:
        return path.stat().st_size
    except FileNotFoundError:
        return 0


class Refused(RuntimeError):
    """The complete check cannot start as things are; nothing was checked."""


def complete_check(workspace_root: Path, *, now: datetime | None = None, clock: Callable[[], float] | None = None,
                   scratch: Path | None = None, workers: int = 2, code_commit: str | None = None,
                   pause: float = IN_FLIGHT_PAUSE, sleep: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    """Every pack, every layer answer and the whole record of a workspace, beside whatever writes it. Takes no writer lock
    and writes only below ``checks/integrity`` (and a copy of the record tables below ``scratch``, removed at the end).
    Returns the receipt it wrote."""
    root = Path(workspace_root)
    directory = _directory(root)
    clock = time.monotonic if clock is None else clock
    moment = (lambda: now) if now is not None else (lambda: datetime.now(timezone.utc))
    scratch = Path(tempfile.gettempdir() if scratch is None else scratch)
    if scratch.resolve() == root.resolve() or root.resolve() in scratch.resolve().parents:
        raise Refused("the scratch folder lies inside the workspace")
    with exclusive(directory, "complete integrity check"):
        began, start = clock(), moment()
        # coverage files with a higher number were written by checks that started after this one (an attempt carried on
        # keeps the number of its start)
        progress = _Progress(directory / PROGRESS, format_instant(start), start, _position(directory), _coverage_files(directory))
        write_bytes_atomic(directory / ATTEMPT, record_json({"started_at": progress.started_at}))
        holder = scratch / f"coprepan-integrity-{sha256_bytes(str(root.resolve()).encode('utf-8'))[:12]}"
        shutil.rmtree(holder, ignore_errors=True)      # this check's own copy, left by an attempt that was killed
        try:
            needed = sum(_size(root / relative) for relative in _relative_tables(root))
            scratch.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(scratch).free < needed + (1 << 30):
                raise Refused(f"the scratch volume has not the {needed} bytes of the record tables and 1 GiB to spare")
            copy = holder / "record"
            table_bytes = snapshot(root, copy, pause=pause, sleep=sleep)
            heads = evidence.heads(copy)
            anchors = table_anchors(copy)          # of the copy: rows appended later are new to the next closing check
            objects = Workspace(root)
            # before the listing: a closing check that ends meanwhile may have verified objects the listing has not
            # only what is gone is taken from it, and that cannot be read again: an unusable closing record does not
            # silence it. The complete check's own coverage says what was reported; without it nothing is named.
            earlier = load_coverage(root, despite_unusable_rows=True)
            referencing = table_anchors(root, _referencing_tables)      # before the listing, as the record's copy
            packs, layers = list_packs(objects.packs), list_layers(objects.layers)
            scope = CompleteScope(packs, layers, done=progress.done, progress=progress.add, pause=pause, sleep=sleep)
            parts: dict[str, float] = {}
            try:
                diagnosis = recovery.diagnose(copy, scope=scope, objects_root=root, part_seconds=parts, clock=clock, workers=workers)
            finally:
                progress.flush()
            position_end = _position(directory)
        finally:
            shutil.rmtree(holder, ignore_errors=True)
        vanished = _gone(earlier, packs, layers)
        bad = diagnosis["classification"] not in (recovery.CLEAN, recovery.RESUMABLE) or bool(vanished)
        answers = Counter(key.split("/")[0] for key, (signature, _) in layers.items() if signature is not None)
        end = moment()
        receipt = {
            "schema": RECEIPT_SCHEMA, "check_version": COMPLETE_VERSION,
            "code": {"software_version": __version__, "commit": code_commit},
            "started_at": progress.started_at, "resumed_at": format_instant(start) if progress.resumed else None,
            "ended_at": format_instant(end), "seconds": round(clock() - began, 1),
            "scope": {"record_tables": "all, as they stood at the start (complete lines)", "packs": "every workspace pack re-hashed",
                      "layers": "every layer answer re-read", "identity": "self-consistency and every version against its extraction layer",
                      "masters_on_preservation_root": "not read: the backup's fixity rotation and scripts/preservation_audit.py",
                      "identity_rebuild": "not run"},
            "counts": {"table_bytes": table_bytes, "packs": len(packs), "pack_bytes": sum(p["bytes"] for p in packs.values()),
                       "layer_answers": dict(sorted(answers.items())),
                       "versions": (diagnosis.get("identity") or {}).get("versions", 0), "read_in_an_earlier_attempt": dict(scope.resumed)},
            "record_heads_at_start": heads,
            "result": FINDINGS if bad else OK,
            "classification": diagnosis["classification"],
            "findings": {"needs_repair": diagnosis["needs_repair"], "damaged": diagnosis["damaged"], "vanished": vanished},
            "resumable": diagnosis["resumable"], "in_flight_not_judged": sorted(scope.in_flight), "part_seconds": parts,
        }
        stamp = end.strftime("%Y%m%dT%H%M%S%fZ")
        if bad:
            detail = {name: value for name, value in diagnosis.items() if name != "packs"}
            detail["packs_not_sealed_or_damaged"] = {k: v for k, v in diagnosis["packs"].items() if v.get("state") != "SEALED"}
            write_bytes_exclusive(directory / RECEIPTS / f"complete-{stamp}.diagnosis.json", record_json(detail))
        # the coverage before the receipt: killed in between, the findings are still read again and the check is still due.
        # What is gone stays on the list until the receipt that names it exists (load_coverage).
        gone_packs, gone_layers = _missing(earlier, packs, layers)
        _write_state(directory / COMPLETE_COVERAGE,
                     {"schema": COVERAGE_SCHEMA, "version": COMPLETE_VERSION, "seq": progress.sequence, "seq_end": position_end,
                      "started_at": progress.started_at, "ended_at": format_instant(end), "receipt": f"complete-{stamp}.json",
                      "anchors": {**anchors, **referencing},
                      "packs": {**{i: earlier["packs"][i] for i in gone_packs}, **scope.verified_packs},
                      "layers": {**{k: earlier["layers"][k] for k in gone_layers}, **scope.verified_layers},
                      "versions": scope.verified_versions,
                      "failed": {"packs": sorted(scope.failed_packs), "layers": sorted(scope.failed_slots),
                                 "versions": sorted(scope.versions_read - set(scope.verified_versions))},
                      "gone": {"packs": gone_packs, "layers": gone_layers, "versions": []}})
        write_bytes_exclusive(directory / RECEIPTS / f"complete-{stamp}.json", record_json(receipt))
        # only now, with the coverage and the receipt on disk and whatever the result: an unusable coverage file would make
        # every closing check read everything for ever. What became of them is added to this receipt before the run ends.
        aside = _set_aside_unusable(directory, progress.coverage_files)
        if aside:
            receipt["unusable_cache_files"] = aside
            try:
                write_bytes_atomic(directory / RECEIPTS / f"complete-{stamp}.json", record_json(receipt))
            except OSError:
                pass                                   # the receipt stands as written
        (directory / PROGRESS).unlink(missing_ok=True)      # this module's own cache and marker
        (directory / ATTEMPT).unlink(missing_ok=True)
    return receipt


__all__ = ["CLOSING_VERSION", "COMPLETE_VERSION", "OLD_AFTER", "Refused", "closing_check", "complete_check", "complete_status",
           "attention", "describe", "load_coverage",
           "recent_complete_check", "list_packs", "list_layers", "references", "snapshot", "table_anchors",
           "ClosingScope", "CompleteScope"]
