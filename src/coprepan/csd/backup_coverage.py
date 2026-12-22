"""Unfinished CSD backup directories: what they hold, and the proof that a LATER complete, verified copy covers all of it.

``backup.run_backup`` writes ``<root>/<date>/store`` and, only after the copy verified in full, ``BACKUP_VERIFIED.json``. A dated
directory without it is an interrupted copy or a failed verification: never counted, never reused, never removed by that module
(the earlier code of 2026-12-18..21 timed out inside its 2 h 50 window on the verification, which read every object once per
state). This module is the READ-ONLY check an operator needs before deciding about such directories: an inventory (size, files,
content), and per file whether the later verified copy holds the same bytes. It deletes nothing and never writes below the root.

Coverage, file by file (copy state -- ``COPY_ID``, ``EVIDENCE.jsonl``, ``seals/``, lock files -- belongs to one physical copy and
is no content; it is excluded as ``copying`` itself excludes it):

* ``IDENTICAL``     the verified copy holds the file at the same path with the same size (and, for every file that is not
                    content-addressed, the same SHA-256; ``deep``: for every file);
* ``PREFIX``        the file is the beginning of the verified copy's file (an append-only register, or a file the interrupted copy
                    did not finish): the verified copy holds all of it and more;
* ``RELOCATED``     a content-addressed object the verified copy holds under ``retired/`` or ``quarantine/`` (same address, same size);
* ``RETIRED_STATE`` a state directory that a retention run moved to the archive (the store's journal): not in any copy made after it,
                    held by the archive only -- reported separately, never counted as covered by a COPY;
* ``MISSING``       the verified copy does not hold it: NOT covered (the verdict says so and lists them);
* ``CONFLICT``      the same path with other bytes (not a prefix): a finding.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Iterable

from . import backup as B
from .copying import _is_copy_state
from .identity import sha256_file
from .store import utc_now

APPEND_ONLY = ("REGISTRY.jsonl", "INTAKES.jsonl")
ALWAYS_HASH_BELOW = 64 << 20                    # a file that is not content-addressed and is smaller than this is hashed, deep or not


def _addressed(rel: Path) -> bool:
    return bool(rel.parts) and rel.parts[0] in ("objects", "retired", "quarantine") and rel.suffix == ".parquet"


def _walk(base: Path) -> Iterable[tuple[Path, os.DirEntry]]:
    stack = [base]
    while stack:
        d = stack.pop()
        with os.scandir(d) as it:
            for e in it:
                if e.is_dir(follow_symlinks=False):
                    stack.append(Path(e.path))
                elif e.is_file(follow_symlinks=False):
                    yield Path(e.path).relative_to(base), e


def inventory(dated: Path | str) -> dict[str, Any]:
    """What one dated directory holds (sizes by class, states, objects; nothing hashed)."""
    dated = Path(dated)
    store = dated / B.COPY_DIR
    out: dict[str, Any] = {"directory": dated.name, "path": str(dated), "entries": sorted(p.name for p in dated.iterdir()),
                           "has_verification_record": B.read_record(dated) is not None, "has_started_marker": B.read_started(dated) is not None}
    classes: dict[str, dict[str, int]] = {}
    states: set[str] = set()
    times = []
    if store.is_dir():
        for rel, e in _walk(store):
            st = e.stat()
            times.append(st.st_mtime)
            top = rel.parts[0] if len(rel.parts) > 1 else rel.name
            key = "copy_state" if _is_copy_state(rel) else ("registers" if top in ("REGISTRY.jsonl", "INTAKES.jsonl", "TYPES.json", "STORE.json")
                                                          else top)
            c = classes.setdefault(key, {"files": 0, "bytes": 0})
            c["files"] += 1
            c["bytes"] += st.st_size
            if rel.parts[0] == "releases" and len(rel.parts) > 2:
                states.add(rel.parts[1])
        copy_id = store / "COPY_ID"
        out["copy_id"] = copy_id.read_text(encoding="utf-8").strip() if copy_id.is_file() else None
    out.update(classes=classes, files=sum(c["files"] for c in classes.values()), bytes=sum(c["bytes"] for c in classes.values()),
               content_bytes=sum(c["bytes"] for k, c in classes.items() if k != "copy_state"), states=len(states),
               first_write=_iso(min(times)) if times else None, last_write=_iso(max(times)) if times else None)
    return out


def _iso(ts: float) -> str:
    import datetime as dt

    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def unfinished(root: Path | str) -> list[dict[str, Any]]:
    """The dated directories of the backup root that carry no verification record, each inventoried (read-only)."""
    root = Path(root)
    return [inventory(root / name) for name in B.classify(root)["unverified"]]


def covering_copy(root: Path | str, unfinished_date: str, *, against: str | None = None) -> dict[str, Any]:
    """The copy that can cover ``unfinished_date``: the newest verified copy LATER than it with every state verified. ``against``
    names another verified copy for an informative comparison only (the verdict then says it is no cover)."""
    root = Path(root)
    verified = sorted(B.classify(root)["verified"])
    if against:
        rec = B.read_record(root / against)
        return {"date": against, "record": rec, "later": against > unfinished_date, "complete": bool((rec or {}).get("verification_complete", True)),
                "informative_only": True} if rec else {"date": None, "why": f"{against} is not a verified copy"}
    for name in reversed(verified):
        rec = B.read_record(root / name) or {}
        if name > unfinished_date and rec.get("verification_complete", True):
            return {"date": name, "record": rec, "later": True, "complete": True, "informative_only": False}
    return {"date": None, "why": f"no verified copy later than {unfinished_date} in which every state was verified"}


def coverage(root: Path | str, unfinished_date: str, *, against: str | None = None, deep: bool = False,
             retired_states: Iterable[str] = (), sample_limit: int = 20) -> dict[str, Any]:
    """The read-only proof that a later complete verified copy holds everything of an unfinished one (see the module text)."""
    root = Path(root)
    mine = root / unfinished_date
    if unfinished_date not in B.classify(root)["unverified"]:
        raise ValueError(f"{unfinished_date} is not an unverified (unfinished) directory of {root}")
    cover = covering_copy(root, unfinished_date, against=against)
    out: dict[str, Any] = {"event": "backup_coverage", "at": utc_now(), "read_only": True, "unfinished": unfinished_date,
                           "inventory": inventory(mine), "deep": deep}
    if cover.get("date") is None:
        return {**out, "verdict": "NO_LATER_COMPLETE_VERIFIED_COPY", "covered": False, "why": cover["why"]}
    theirs = root / cover["date"] / B.COPY_DIR
    out["covering_copy"] = {"date": cover["date"], "copy_id": cover["record"].get("copy_id"), "verified_at": cover["record"].get("at"),
                            "verification_complete": cover["complete"], "informative_only": cover["informative_only"]}
    retired = set(retired_states)
    counts: dict[str, dict[str, int]] = {}
    samples: dict[str, list[str]] = {}

    def add(kind: str, rel: Path, size: int) -> None:
        c = counts.setdefault(kind, {"files": 0, "bytes": 0})
        c["files"] += 1
        c["bytes"] += size
        if kind not in ("IDENTICAL", "PREFIX", "RELOCATED") and len(samples.setdefault(kind, [])) < sample_limit:
            samples[kind].append(rel.as_posix())

    for rel, e in _walk(mine / B.COPY_DIR):
        if _is_copy_state(rel):
            continue
        size = e.stat().st_size
        other = theirs / rel
        if not other.is_file():
            if _addressed(rel) and rel.parts[0] == "objects":
                alt = [theirs / d / rel.parts[1] / rel.name for d in ("retired", "quarantine")]
                hit = next((a for a in alt if a.is_file() and a.stat().st_size == size), None)
                if hit is not None:
                    add("RELOCATED", rel, size)
                    continue
            if rel.parts[0] == "releases" and len(rel.parts) > 2 and rel.parts[1] in retired:
                add("RETIRED_STATE", rel, size)
            else:
                add("MISSING", rel, size)
            continue
        osize = other.stat().st_size
        hashed = deep or not _addressed(rel)
        if osize == size:
            if hashed and (size <= ALWAYS_HASH_BELOW or deep) and sha256_file(e.path) != sha256_file(other):
                add("CONFLICT", rel, size)
            else:
                add("IDENTICAL", rel, size)
        elif size < osize:
            with open(e.path, "rb") as a, open(other, "rb") as b:
                same = True
                while True:
                    x = a.read(1 << 20)
                    if not x:
                        break
                    if x != b.read(len(x)):
                        same = False
                        break
            add("PREFIX" if same else "CONFLICT", rel, size)
        else:
            add("CONFLICT", rel, size)
    missing = counts.get("MISSING", {}).get("files", 0) + counts.get("CONFLICT", {}).get("files", 0)
    out.update(counts=counts, samples=samples)
    if cover["informative_only"]:
        out.update(verdict="INFORMATIVE_ONLY_NOT_A_COVER", covered=False,
                   why=f"{cover['date']} is {'not later than' if not cover['later'] else 'named by hand, not chosen as the cover for'} {unfinished_date}")
    elif missing:
        out.update(verdict="NOT_COVERED", covered=False, why=f"{missing} file(s) of the unfinished copy are not (identically) in the {cover['date']} copy")
    elif counts.get("RETIRED_STATE"):
        out.update(verdict="COVERED_EXCEPT_RETIRED_STATES", covered=False,
                   why="every other file is covered; the retired states' files are held by the retention archive only, not by a copy")
    else:
        out.update(verdict="COVERED", covered=True,
                   why=f"every content file of the unfinished copy is in the {cover['date']} copy (complete, verified) with the same bytes, as a "
                       "prefix of its append-only/longer file, or relocated under retired/ or quarantine/; the unfinished copy's own evidence "
                       "and copy state are bound to its physical copy and are no content")
    return out


__all__ = ["inventory", "unfinished", "covering_copy", "coverage"]
