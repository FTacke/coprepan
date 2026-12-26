"""After an interruption: say what is on disk, and repair what can be repaired without judgement
(decision CPD-0009 §4).

Two functions, deliberately unequal:

* :func:`diagnose` reads and **classifies**. It never raises on damaged content and never
  changes anything: every state a workspace can be left in has a name here, and a state that has
  none is reported as ``unclassified`` — which is a defect of this module, not a state to live with.
* :func:`repair` does exactly one thing: it moves the **torn tail** of an append-only file (the
  incomplete last line of the ledger or of a table, the incomplete last fetch of an open pack)
  into a sidecar beside it. Nothing is discarded, no record is rewritten, no state is invented.

Everything else is either completed by simply running the interrupted step again (each step
recognises its own finished work), or needs a person: lost evidence, a master that no longer
verifies, two rows that contradict each other. Those are reported and left exactly as found.

**What is re-hashed is asked of a scope** (CPD-0077). :class:`ReadEverything`, the default, is the full
audit: every pack, every layer answer, every version's extraction layer. :mod:`coprepan.integrity`
supplies the two others: the closing check of an intake, which re-hashes new, changed and newly
referenced objects only, and the complete check, which reads everything beside production.
"""

from __future__ import annotations

import json
import os
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Mapping

from . import acquisition, document_identity, evidence, extraction, identity, layer_store, ledger as ledger_module, naming, pack, preservation
from .core_pipeline import AREA_INDEXES, AREA_PACKS, Workspace
from .exclusive import exclusive
from .jsonl import JsonlError, TornTail, iter_chained
from .ordered_threads import READ_WORKERS, ordered_map

DIAGNOSIS_SCHEMA = naming.schema_id("workspace-diagnosis", 1)
CLEAN, RESUMABLE, NEEDS_REPAIR, DAMAGED = "CLEAN", "INCOMPLETE_RESUMABLE", "NEEDS_REPAIR", "DAMAGED"
_HELD = ("FETCHED", "RAW_VERIFIED", "PRESERVATION_PENDING", "RAW_PRESERVED")


#: Directories of a workspace that are not the acquisition's record: scientific processing's own tables and the CSD working state (csd/: its cycle log
#: is written with Windows line endings by another writer; found 2026-12-17, when it made a clean workspace DAMAGED) (it appends to them
#: while an intake runs, CPD-0060), the working files of sessions and review packages. The acquisition neither checks them --
#: a line caught half-written would stop it -- nor repairs them, which would cut another writer's row.
NOT_THE_ACQUISITIONS = ("scientific", "work", "review", "csd")


def _tables(root: Path) -> list[Path]:
    """Every append-only line file of the acquisition's record (pack indexes are written whole, not appended). Directories
    that hold none are not entered: walking packs and layers to discard what is found there took two listings of every
    layer slot."""
    found: list[Path] = []
    for directory, subdirectories, files in os.walk(root):
        relative = Path(directory).relative_to(root).parts
        subdirectories[:] = [d for d in subdirectories if d not in ("packs", "layers") and ".rebuild-" not in d and ".replaced-" not in d
                             and not (not relative and d in NOT_THE_ACQUISITIONS)]
        found += [Path(directory) / name for name in files if name.lower().endswith(".jsonl") and ".torn-" not in name
                  and ".rebuild-" not in name and ".replaced-" not in name]
    return sorted(found)


def _torn(path: Path) -> bool:
    with open(path, "rb") as handle:
        if handle.seek(0, os.SEEK_END) == 0:
            return False
        handle.seek(-1, os.SEEK_END)
        return handle.read(1) != b"\n"


def _pack_ids(directory: Path) -> list[str]:
    if not directory.is_dir():
        return []
    return sorted({path.name.split(".")[0] for path in directory.iterdir() if pack.is_pack_id(path.name.split(".")[0])})


def _read_pack(directory: Path, identifier: str) -> tuple[str, dict[str, Any], list[Any] | None, tuple[str, str] | None]:
    """One pack's ``(identifier, state, entries, finding)``; ``finding`` is ``(list, message)`` or ``None``. Reads only, so it
    runs beside others."""
    paths = pack._paths(directory, identifier)
    info: dict[str, Any] = {}
    finding: tuple[str, str] | None = None
    entries = None
    try:
        if paths["manifest"].exists():
            pack.verify_sealed(directory, identifier)
            info["state"], entries = "SEALED", pack.read_index(directory, identifier)
        elif paths["sealed"].exists():
            info["state"], entries = "SEALED_WITHOUT_MANIFEST", pack.scan(paths["sealed"], identifier)
            finding = ("resumable", f"{identifier}: sealing was interrupted after the rename; seal again")
        elif paths["open"].exists() and paths["open"].stat().st_size == 0:
            info["state"], entries = "OPEN_EMPTY", []
        else:
            info["state"], entries = "OPEN", pack.scan(paths["open"], identifier)
        info["fetches"] = len(entries)
    except pack.PackTornTail as tail:
        info.update(state="OPEN_TORN_TAIL" if not paths["sealed"].exists() else "SEALED_DAMAGED", offset=tail.offset)
        finding = ("needs_repair" if info["state"] == "OPEN_TORN_TAIL" else "damaged",
                   f"{identifier}: incomplete fetch at offset {tail.offset}")
    except (pack.PackError, OSError, ValueError, KeyError) as error:
        info.update(state="DAMAGED", error=str(error))
        finding = ("damaged", f"{identifier}: {error}")
    return identifier, info, entries, finding


def _read_slot(store: layer_store.LayerStore, slot: Path) -> str | None:
    """``"conflict"``, ``"unverifiable"`` or ``None`` for one layer slot: every stored answer is re-read and hashed, whether or
    not anything points at it. Reads only, so it runs beside others."""
    if sum(1 for answer in slot.iterdir() if (answer / layer_store.MARKER_NAME).is_file()) > 1:
        return "conflict"
    try:
        if store.get(slot.parent.parent.name, slot.name) is not None:
            store.read(slot.parent.parent.name, slot.name)
        elif any(slot.iterdir()) and store.get(slot.parent.parent.name, slot.name) is None:     # looked twice: an answer is
            return "unverifiable"                                 # renamed in whole, perhaps between the two; else not an answer
    except (layer_store.LayerStoreError, ValueError):
        return "unverifiable"
    return None


class ReadEverything:
    """The full audit's scope: every object is read. A narrower scope overrides what it answers differently; the order of
    the passes and every check on what is read stay those of :func:`diagnose`."""

    def prepare(self, objects: Workspace, book: Any) -> None:
        """Called once, after the ledger was read and before any object."""

    def pack_ids(self, directory: Path) -> list[str]:
        return _pack_ids(directory)

    def read_pack(self, directory: Path, identifier: str) -> tuple[str, dict[str, Any], list[Any] | None, tuple[str, str] | None]:
        return _read_pack(directory, identifier)

    def undecided(self, fetch_id: str) -> bool:
        """True when the pack of this fetch could not be read to the end because a writer was appending to it."""
        return False

    def layer_slots(self, layers: Path) -> list[Path]:
        return sorted(path for path in layers.glob("*/*/*") if path.is_dir() and path.parent.parent.name != ".staging")

    def read_slot(self, store: layer_store.LayerStore, slot: Path) -> str | None:
        return _read_slot(store, slot)

    def reads_version(self, version: str, row: dict[str, Any]) -> bool:
        """Whether this identity row is held against its extraction layer by reading it."""
        return True

    def holds_slot(self, stage: str, fingerprint: str) -> bool:
        """For a version that is not read: whether its layer slot is there."""
        raise NotImplementedError("a scope that does not read a version must say whether its slot is there")

    def version_verified(self, version: str, row: dict[str, Any]) -> None:
        """A version that was held against its extraction layer and fits it."""

    def masters_checked(self, verified: Mapping[str, bool], failed: list[str]) -> None:
        """``verified``: every pack whose master was read on the root, and whether it verified. ``failed``: the packs of
        ``RAW_PRESERVED`` fetches whose preserved master does not verify."""

    def findings(self) -> list[str]:
        """What the scope itself found beyond the passes (objects verified earlier that are gone)."""
        return []

    def leftovers(self, root: Path, preservation_root: Path | None) -> dict[str, Any]:
        bases = [root] + ([Path(preservation_root)] if preservation_root is not None else [])
        return {"staging_files": sum(len(list(base.rglob("*.part-*"))) for base in bases),
                "identity_rebuilds": sorted(path.name for path in root.glob("identity.*") if path.is_dir()),
                "torn_sidecars": sorted(path.name for base in bases for path in base.rglob("*.torn-*"))}


class _Parts:
    """Seconds spent in each part of one diagnosis, written into the caller's dictionary as each part ends. A measurement
    beside the diagnosis, never part of it: two diagnoses of one workspace stay equal."""

    def __init__(self, out: dict[str, float] | None, clock: Callable[[], float] | None = None) -> None:
        self.clock = time.monotonic if clock is None else clock
        self.out, self.since = out if out is not None else {}, self.clock()

    def done(self, name: str) -> None:
        now = self.clock()
        self.out[name] = round(self.out.get(name, 0.0) + now - self.since, 3)
        self.since = now

    def carve(self, name: str, began: float) -> None:
        """Count the time since ``began`` as ``name``, not as the part it happened inside."""
        spent = self.clock() - began
        self.out[name] = round(self.out.get(name, 0.0) + spent, 3)
        self.since += spent


def diagnose(workspace_root: Path, preservation_root: Path | None = None, registry: Any = None,
             extractor: extraction.Extractor = extraction.BASELINE, *, master_scope: set[str] | None = None,
             part_seconds: dict[str, float] | None = None, clock: Callable[[], float] | None = None,
             scope: ReadEverything | None = None, objects_root: Path | None = None, workers: int = READ_WORKERS) -> dict[str, Any]:
    """What an interrupted (or healthy) workspace holds. Read-only; takes no lock.

    ``part_seconds``: filled with the seconds of each part as it ends (2026-12-25: a finalizer spent 16,798 s here and
    nothing recorded where), read from ``clock`` (seconds; the process's monotonic clock when left out).

    With ``registry`` and ``preservation_root`` the identity tables are also held against a rebuild
    from the preserved evidence (:mod:`coprepan.identity_rebuild`); without them they are checked
    for self-consistency only.

    ``master_scope`` (CPD-0033): the packs whose masters are re-hashed **on the preservation root** for the relation
    "ledger against the root"; ``None`` is every pack the ledger relates (a full fixity read of the root -- an explicit,
    operator-ordered check, never a regular cycle). A finalizer names the packs of its own run. Packs outside the scope
    are reported as ``masters_not_checked``, never as verified.

    ``scope`` (CPD-0077): what is re-hashed; without it everything (the full audit). ``objects_root``: the workspace whose
    packs and layers are read, when the record tables below ``workspace_root`` are a snapshot of it (the complete check
    beside a writer). ``workers``: reading threads.
    """
    workspace = Workspace(Path(workspace_root))
    root = workspace.root
    objects = workspace if objects_root is None else Workspace(Path(objects_root))
    scope = ReadEverything() if scope is None else scope
    needs_repair: list[str] = []      # repair() handles these
    resumable: list[str] = []         # running the step again completes these
    damaged: list[str] = []           # a person has to look
    out: dict[str, Any] = {"schema": DIAGNOSIS_SCHEMA}
    parts = _Parts(part_seconds, clock)

    # --- append-only files ---
    torn, unreadable = [], {}
    for path in _tables(root):
        name = path.relative_to(root).as_posix()
        if _torn(path):
            torn.append(name)
    out["torn_tails"] = torn
    needs_repair += [f"torn tail: {name}" for name in torn]
    parts.done("torn_tails")

    # --- ledger ---
    book = None
    try:
        book = workspace.ledger()
        out["ledger"] = dict(sorted(Counter(book.states().values()).items()))
    except ledger_module.LedgerTornTail:
        out["ledger"] = "TORN_TAIL"
    except ledger_module.LedgerError as error:
        out["ledger"] = "UNREADABLE"
        unreadable["ledgers/preservation.jsonl"] = str(error)
        damaged.append(f"ledger is not a consistent record: {error}")
    parts.done("ledger")
    scope.prepare(objects, book)

    # --- packs ---
    packs: dict[str, dict[str, Any]] = {}
    in_pack: dict[str, tuple[str, str]] = {}
    # Each pack is read and hashed on its own, a few side by side; what is appended below is appended in pack order.
    for identifier, info, entries, finding in ordered_map(lambda i: scope.read_pack(objects.packs, i), scope.pack_ids(objects.packs),
                                                         workers=workers):
        if entries is not None:
            in_pack.update({entry.fetch_id: (identifier, entry.outcome) for entry in entries})
        if finding is not None:
            {"resumable": resumable, "needs_repair": needs_repair, "damaged": damaged}[finding[0]].append(finding[1])
        packs[identifier] = info
    out["packs"] = packs
    parts.done("packs")

    # --- ledger against packs and against the preservation root ---
    relation: dict[str, list[str]] = {"in_pack_ledger_planned": [], "ledger_claims_bytes_no_pack_has": [],
                                      "planned_without_bytes": [], "pending_and_master_verifies": [],
                                      "preserved_but_master_does_not_verify": []}
    if book is not None:
        torn_packs = any(info["state"] in ("OPEN_TORN_TAIL", "DAMAGED", "SEALED_DAMAGED") for info in packs.values())
        verified: dict[str, bool] = {}

        def master_ok(identifier: str) -> bool:
            if identifier not in verified:
                began = parts.clock()
                try:
                    verified[identifier] = preservation_root is not None and all(
                        preservation.verify_master(preservation_root, area, identifier) for area in (AREA_PACKS, AREA_INDEXES))
                except preservation.PreservationError:
                    verified[identifier] = False
                parts.carve("masters_on_root", began)
            return verified[identifier]

        not_checked: set[str] = set()

        def in_scope(identifier: str) -> bool:
            if master_scope is None or identifier in master_scope:
                return True
            not_checked.add(identifier)
            return False

        for fetch_id, state in sorted(book.states().items()):
            held = in_pack.get(fetch_id)
            if state == "FETCH_PLANNED":
                relation["in_pack_ledger_planned" if held else "planned_without_bytes"].append(fetch_id)
            elif state in _HELD and held is None and not torn_packs and not scope.undecided(fetch_id):
                relation["ledger_claims_bytes_no_pack_has"].append(fetch_id)
            elif state == "PRESERVATION_PENDING" and held and in_scope(held[0]) and master_ok(held[0]):
                relation["pending_and_master_verifies"].append(fetch_id)
            elif state == "RAW_PRESERVED" and preservation_root is not None and held and in_scope(held[0]) and not master_ok(held[0]):
                relation["preserved_but_master_does_not_verify"].append(fetch_id)
        scope.masters_checked(verified, sorted({in_pack[f][0] for f in relation["preserved_but_master_does_not_verify"]}))
        out["masters_checked_on_root"] = len(verified)
        out["masters_not_checked"] = len(not_checked)
        if relation["in_pack_ledger_planned"]:
            resumable.append("fetches are in a pack while the ledger says FETCH_PLANNED; sealing reconciles them")
        if relation["planned_without_bytes"]:
            resumable.append("fetches were planned and nothing was recorded: interrupted before any bytes; they can be planned again")
        if relation["pending_and_master_verifies"]:
            resumable.append("promotion finished and the last transition is missing; preserve again")
        if relation["ledger_claims_bytes_no_pack_has"]:
            damaged.append("EVIDENCE LOST: the ledger records fetched bytes that no pack holds")
        if relation["preserved_but_master_does_not_verify"]:
            damaged.append("RAW_PRESERVED fetches whose preserved master does not verify")
    out["ledger_and_packs"] = {key: len(value) for key, value in relation.items()}
    out["fetch_ids"] = {key: value[:20] for key, value in relation.items() if value}
    parts.done("ledger_against_packs")

    # --- runs and requests ---
    try:
        out["unfinished_runs"] = acquisition.unfinished_runs(root)
        runs = root / "runs"
        out["runs_without_record"] = sorted(p.name for p in runs.iterdir() if p.is_dir() and not (p / "run.json").exists()) if runs.is_dir() else []
        if out["unfinished_runs"]:
            resumable.append("runs without a result: interrupted or still running")
        if out["runs_without_record"]:
            resumable.append("a run directory without a run record: the start itself was interrupted; start the run again")
        altered, head_problems, closed = [], [], []
        unusable = (OSError, ValueError, AttributeError, acquisition.AcquisitionError, acquisition.RunStateError)
        for directory in sorted(p for p in runs.iterdir() if (p / "run.json").exists()) if runs.is_dir() else []:
            try:
                record = json.loads((directory / "run.json").read_text(encoding="utf-8"))
                if record.get("run_id") != directory.name or not acquisition.verify_run_record(record):
                    altered.append(directory.name)
                result = acquisition.read_run_result(root, directory.name)
                if result is not None:   # the heads recorded when the run closed anchor the newest rows of the chains
                    closed.append((directory.name, result.get("evidence_heads", {})))
            except unusable:
                altered.append(directory.name)
        parts.done("run_records")
        # one streaming read per table for the heads of all runs, not one read of every table per run
        check = evidence.HeadCheck(root, [heads for _, heads in closed])
        for name, heads in closed:
            try:
                for problem in check.mismatches(heads):
                    head_problems.append(f"{name}: {problem}")
            except unusable:
                altered.append(name)
        parts.done("evidence_heads")
        out["run_records_that_do_not_verify"] = sorted(set(altered))
        out["evidence_heads_that_do_not_hold"] = head_problems
        if head_problems:
            damaged.append("evidence tables no longer hold what was recorded when a run closed")
        if altered:
            damaged.append("run records or results that are not the records their run id names")
    except OSError as error:
        unreadable["runs"] = str(error)
    requests = root / "requests" / "requests.jsonl"
    if requests.exists() and "requests/requests.jsonl" not in torn:
        try:
            from .http_acquisition import request_rows, unfinished_of
            rows = request_rows(workspace)
            # An intent without an end stays on record for good: the request may or may not have
            # been sent. Once the same URL has been asked again and that request has ended, the
            # old intent is history, not an open task.
            ended: dict[str, dict[str, int]] = {}            # url -> fetch kind -> position of its last end
            position: dict[int, int] = {}
            for number, row in enumerate(rows):
                position[id(row)] = number
                if row["event"] == "FINISHED":
                    ended.setdefault(row["url"], {})[row["fetch_kind"]] = number
            unfinished = unfinished_of(rows)
            pending = [row for row in unfinished
                       if not (ended and row["url"] in ended and ended[row["url"]].get(row["fetch_kind"], -1) > position[id(row)])]
            out["requests_planned_without_end"] = len(pending)
            out["interrupted_requests_repeated_later"] = len(unfinished) - len(pending)
            if pending:
                resumable.append("requests were planned and have no end on record: the request may or may not have been sent")
        except (JsonlError, KeyError, TypeError, ValueError) as error:
            if not isinstance(error, JsonlError):   # a chain break is reported below; rows of another shape are not rows
                unreadable["requests/requests.jsonl"] = f"{type(error).__name__}: {error}"
                damaged.append(f"requests/requests.jsonl: its rows are not request-log rows: {error}")

    parts.done("requests")

    # --- identity tables: derived state, held against the evidence when it is given ---
    rebuilt = None
    if registry is not None and preservation_root is not None:
        from . import identity_rebuild
        rebuilt = identity_rebuild.verify(workspace, registry, preservation_root=preservation_root, extractor=extractor)
        out["identity_rebuild"] = rebuilt
        unreadable_tables = (rebuilt["detail"] or "").startswith("existing tables unreadable")
        if rebuilt["status"] == identity_rebuild.SOURCE_EVIDENCE_DAMAGED:
            damaged.append(f"identity tables cannot be verified or rebuilt, the preserved evidence is damaged: {rebuilt['detail']}")
        elif rebuilt["status"] == identity_rebuild.CONFLICTING:
            damaged.append("identity tables conflict with the preserved evidence")
        elif rebuilt["status"] == identity_rebuild.REBUILDABLE:
            (needs_repair if unreadable_tables else resumable).append(
                "identity tables are " + ("unreadable" if unreadable_tables else "incomplete") + " and rebuildable from the preserved evidence")

    parts.done("identity_rebuild")

    # --- identity tables and the layers they point at ---
    identity_torn = any(name.startswith("identity/") for name in torn)
    if workspace.identity.is_dir() and not identity_torn:
        try:
            tables = document_identity.IdentityTables(workspace.identity)
            missing = []
            store = objects.layer_store() if objects.layers.is_dir() else None
            wrong_ids = []   # an id is derived from what it identifies: a row whose id no longer fits was changed
            for document, row in sorted(tables.documents.items()):
                if identity.document_id(row["outlet_id"], row["url_key"]) != document:
                    wrong_ids.append(document)
            for version, row in sorted(tables.versions.items()):
                try:
                    if identity.document_version_id(row["document_id"], row["extracted_text_sha256"]) != version:
                        wrong_ids.append(version)
                    if not scope.reads_version(version, row):
                        if store is None or not scope.holds_slot(extraction.STAGE, row["extraction_fingerprint"]):
                            missing.append(version)
                    elif store is None or store.get(extraction.STAGE, row["extraction_fingerprint"]) is None:
                        missing.append(version)
                    else:
                        stored = json.loads(store.read(extraction.STAGE, row["extraction_fingerprint"]).decode("utf-8"))
                        if (stored.get("extracted_text_sha256"), stored.get("body_text_sha256")) != (row["extracted_text_sha256"], row["body_text_sha256"]):
                            missing.append(version)   # the layer verifies, but it is not the text this version names
                        else:
                            scope.version_verified(version, row)
                except (layer_store.LayerStoreError, ValueError, TypeError):
                    missing.append(version)
            not_preserved = sorted(fetch for (_, fetch) in tables.version_observations
                                   if book is not None and book.state(fetch) != "RAW_PRESERVED")
            unknown = sorted({row["document_id"] for row in tables.observations.values() if row["document_id"] not in tables.documents}
                             | {row["document_id"] for row in tables.versions.values() if row["document_id"] not in tables.documents})
            out["identity"] = {"documents": len(tables.documents), "versions": len(tables.versions),
                               "versions_without_verifying_extraction": missing, "versions_of_unpreserved_fetches": not_preserved,
                               "ids_that_do_not_fit_their_rows": wrong_ids, "rows_naming_unknown_documents": unknown}
            if missing:
                damaged.append("document versions whose extraction layer is missing or does not verify")
            if not_preserved:
                damaged.append("document versions rest on fetches that are not RAW_PRESERVED")
            if wrong_ids or unknown:
                damaged.append("identity rows whose ids do not fit their content, or that name documents the tables do not hold")
        except (JsonlError, ValueError, TypeError, KeyError) as error:
            unreadable["identity"] = str(error)
            if rebuilt is None:   # with the evidence at hand, the rebuild above decides what this means
                damaged.append(f"identity tables contradict themselves: {error}")

    parts.done("identity")

    # --- chained primary-evidence tables: every row must authenticate the rows before it ---
    chained = evidence.chained_tables()
    chain_breaks = []
    for name, schema in chained.items():
        path = root / name
        if name in torn or not path.exists():
            continue
        try:
            for _row in iter_chained(path, schema):    # the checks of read_chained without holding the rows (events: ~14 GB)
                pass
        except JsonlError as error:
            unreadable[name] = str(error)
            chain_breaks.append(name)
            damaged.append(f"{name}: {error}")
    out["chain_broken_or_unreadable"] = chain_breaks
    parts.done("chains")

    # --- derived tables: the candidates must be what the evidence gives ---
    candidates = root / "discovery" / "candidates.jsonl"
    if candidates.exists() and not {"discovery/candidates.jsonl", "discovery/inputs.jsonl", "discovery/events.jsonl", "requests/requests.jsonl"} & (set(torn) | set(chain_breaks)):
        try:
            from .http_acquisition import candidate_consistency
            consistency = candidate_consistency(workspace)
            out["candidates"] = {key: len(value) for key, value in consistency.items()}
            if consistency["unsupported"] or consistency["different"]:
                damaged.append("candidate rows the discovery evidence does not support or contradicts")
            elif consistency["missing"]:
                resumable.append("candidates the evidence gives are missing from the table: complete_candidates")
        except (JsonlError, KeyError, TypeError, ValueError) as error:
            unreadable["discovery/candidates.jsonl"] = f"{type(error).__name__}: {error}"
            damaged.append(f"discovery/candidates.jsonl: {error}")

    parts.done("candidates")

    # --- every other table must at least be readable as lines ---
    for path in _tables(root):
        name = path.relative_to(root).as_posix()
        if name in torn or name in unreadable or name in chained or name.startswith("identity/"):
            continue
        try:
            for number, line in enumerate(path.read_bytes().split(b"\n")[:-1], 1):
                if not line.startswith(b"{") or not line.endswith(b"}"):
                    raise JsonlError(f"line {number} is not a record")
        except JsonlError as error:
            unreadable[name] = str(error)
            damaged.append(f"{name}: {error}")
    out["unreadable"] = unreadable
    parts.done("other_tables")

    # --- layers ---
    conflicts, unverifiable, staging = [], [], 0
    if objects.layers.is_dir():
        store = objects.layer_store()
        staging = len(list((objects.layers / ".staging").glob("*"))) if (objects.layers / ".staging").is_dir() else 0
        slots = scope.layer_slots(objects.layers)
        for slot, finding in zip(slots, ordered_map(lambda s: scope.read_slot(store, s), slots, workers=workers)):
            if finding is not None:
                (conflicts if finding == "conflict" else unverifiable).append(slot.name[:16])
    if conflicts:
        damaged.append("layer slots holding more than one answer")
    if unverifiable:
        damaged.append("stored layer answers that do not verify")
    out["layers"] = {"slots_with_several_answers": conflicts, "answers_that_do_not_verify": unverifiable, "abandoned_writes": staging}
    parts.done("layers")

    # --- leftovers that are never read as data ---
    damaged += scope.findings()
    out["leftovers"] = scope.leftovers(objects.root, preservation_root)
    parts.done("leftovers")

    out["needs_repair"], out["resumable"], out["damaged"] = needs_repair, resumable, damaged
    out["classification"] = DAMAGED if damaged else NEEDS_REPAIR if needs_repair else RESUMABLE if resumable else CLEAN
    return out


def repair(workspace_root: Path) -> dict[str, Any]:
    """Move torn tails aside. Holds the writer lock; idempotent; changes nothing else."""
    workspace = Workspace(Path(workspace_root))
    moved: list[str] = []
    with exclusive(workspace.root, "repair torn tails"):
        for path in _tables(workspace.root):
            sidecar = ledger_module.quarantine_torn_tail(path)
            if sidecar is not None:
                moved.append(sidecar.relative_to(workspace.root).as_posix())
        for identifier in _pack_ids(workspace.packs):
            paths = pack._paths(workspace.packs, identifier)
            if paths["open"].exists() and paths["open"].stat().st_size and not paths["sealed"].exists():
                try:
                    sidecar = pack.quarantine_torn_tail(workspace.packs, identifier)
                except pack.PackError:
                    continue  # not a torn tail: damage of another kind, left for diagnose() to name
                if sidecar is not None:
                    moved.append(sidecar.relative_to(workspace.root).as_posix())
    return {"moved_aside": moved, "nothing_else_changed": True}


__all__ = ["diagnose", "repair", "ReadEverything", "CLEAN", "RESUMABLE", "NEEDS_REPAIR", "DAMAGED", "TornTail"]
