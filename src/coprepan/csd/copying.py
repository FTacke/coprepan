"""The controlled copy (backup, restore, relocation to another volume) of a CSD store: the store's files, never its copy state,
followed by the new copy's own physical verification.

Copy state -- ``COPY_ID``, ``COPY_ID.binding.json``, ``EVIDENCE.jsonl``, ``seals/``, set-aside ``*.inherited-*`` files, the
writer lock and its recovery records -- belongs to one physical copy (contract section 9.2, revision-4 candidate R4.8). It is
not copied: the new copy starts with NO_COPY_ID, a gated reader refuses it, and ``verify`` gives it its own id and evidence by
reading every object of the states asked for (``full``). So a backup or a restore made with this procedure never inherits the
source's evidence, and a restore to the same path as a lost original is a new copy, not the old one. A copy made any other way
(a file-level backup tool, a directory duplicate) is recognised by the copy binding (INHERITED) where the file system gives a
file identity; detecting every external copy is not promised.

The source is read under its writer lock (no intake writes meanwhile; readers are not disturbed). The destination must not
exist. Nothing at the source is changed apart from the lock file's coming and going.
"""

from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any, Iterable

from .store import Store, StoreError

COPY_STATE_NAMES = ("COPY_ID", "COPY_ID.binding.json", "EVIDENCE.jsonl", ".writer.lock", ".writer.lock.released",
                    ".writer.lock.recovery", ".writer.lock.recovery.done", ".writer.lock.recovery.jsonl")


def _is_copy_state(rel: Path) -> bool:
    name = rel.name
    if rel.parts and rel.parts[0] in ("seals", "tmp"):
        return True
    return name in COPY_STATE_NAMES or ".inherited-" in name or name.startswith(".writer.lock.stale-") \
        or name.endswith(".tmp")


def copy_store(source: Path | str, destination: Path | str, *, states: Iterable[str] | None = None,
               verify_copy: bool = True) -> dict[str, Any]:
    """Copy ``source`` to ``destination`` (which must not exist) and verify the copy in full for ``states`` (default: every
    frozen state). Returns what was copied, left out and verified; ``ok`` only if every verification passed."""
    from . import verify as V

    src, dst = Path(source), Path(destination)
    if dst.exists():
        raise StoreError(f"{dst}: the destination exists; a copy is made into a new directory only")
    store = Store(src)
    started = time.perf_counter()
    copied = left_out = nbytes = 0
    with store.writer(f"copy to {dst.name}"):
        for path in sorted(src.rglob("*")):
            rel = path.relative_to(src)
            if path.is_dir():
                continue
            if _is_copy_state(rel):
                left_out += 1
                continue
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
            nbytes += path.stat().st_size
            copied += 1
    copy_seconds = round(time.perf_counter() - started, 3)
    out: dict[str, Any] = {"source": str(src), "destination": str(dst), "files_copied": copied, "bytes_copied": nbytes,
                           "copy_state_left_out": left_out, "copy_seconds": copy_seconds}
    if not verify_copy:
        return {**out, "verified": {}, "ok": False, "note": "not verified: a gated reader refuses this copy until verify runs"}
    copy = Store(dst)
    verified = {}
    for state in (list(states) if states is not None else copy.states()):
        t0 = time.perf_counter()
        res = V.verify_state(copy, state, full=True)
        verified[state] = {"ok": bool(res.get("ok")), "copy_binding": res.get("copy_binding"), "seconds": round(time.perf_counter() - t0, 3)}
    return {**out, "copy_id": Store(dst).copy_id, "verified": verified,
            "ok": bool(verified) and all(v["ok"] for v in verified.values())}


__all__ = ["copy_store", "COPY_STATE_NAMES"]
