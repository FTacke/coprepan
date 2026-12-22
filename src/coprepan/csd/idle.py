"""Is a CSD cycle idle? (2026-12-22, OPS-2.)

A cycle with nothing new must not freeze a new working state: it made 96 states a day that differ from their predecessor in
nothing, each with its own seal and evidence, and verification of the store (the daily backup) grew with their number. CO.RA.PAN's
cycle reports ``IDLE`` and builds nothing when nothing is pending (``scientific_dataset/cycle.py``); this is the press's counterpart.

The probe is deliberately conservative and read-only: it answers ``idle`` only when EVERY input of an intake (``press_incremental
.build_increment``) is provably the one the work index already took -- no begun journal entry, no complete ledger line after the
cursor, the same outlet registry, source holds and scope versions as at the last intake, no annotated fetch waiting to be read,
no newly withdrawn document, and the head state is the frozen state the index names, continuing under the current specification.
In any doubt it says not idle, and the cycle builds a state exactly as before. It reads ``press_incremental``'s own readings of the
repository (``_Context``) and changes nothing there.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .store import Store
from .work_index import WorkIndex


def probe(*, runtime: Path, ledger: Path, store_root: Path, index_path: Path) -> dict[str, Any]:
    """``{"idle": bool, "why": str, "cursor": {...}, "head": {"state", "manifest_sha256"} | None}``. Takes the store's writer lock
    for the reading (``StoreError`` when another writer holds it: the cycle's lock step has already dealt with that)."""
    from . import press as P
    from . import release as R
    from .press_incremental import _Context, _sha_file

    out: dict[str, Any] = {"idle": False, "why": "", "cursor": None, "head": None}
    if not Path(index_path).exists():
        out["why"] = "no work index yet"
        return out
    idx = WorkIndex(index_path)
    try:
        cursor = idx.cursor()
        out["cursor"] = {"offset": cursor["offset"], "lines": cursor["lines"]}
        head = idx.get("head")
        if not head:
            out["why"] = "the index names no head state"
            return out
        out["head"] = {"state": head["state"], "manifest_sha256": head["manifest_sha256"]}
        if idx.begun():
            out["why"] = "an intake was begun and not committed (recovery is the intake's)"
            return out
        store = Store(store_root)
        with store.writer("csd idle probe"):
            if head["state"] not in store.states() or _sha_file(store.release_dir(head["state"]) / "CSD_RELEASE.json") != head["manifest_sha256"]:
                out["why"] = "the head named by the index is not the state frozen in the store"
                return out
            spec = P.load_spec()
            R.check_continuation(store, head["state"], spec)
            ctx = _Context(Path(runtime))
            if idx.get("scope_versions") != ctx.versions:
                out["why"] = "scope versions changed"
                return out
            for key, now in (("holds_sha256", ctx.holds_sha), ("registry_sha256", ctx.registry_sha)):
                if idx.get(key) != now:
                    out["why"] = f"{key} differs from the last intake's (or none was recorded)"
                    return out
            idx.verify_prefix(Path(ledger))                  # raises LedgerChanged: not idle, and the intake will say so itself
            rows, new_cursor, _blocks = idx.read_new(Path(ledger))
            if rows or new_cursor["offset"] != cursor["offset"]:
                out["why"] = f"{len(rows)} new complete ledger line(s) after the cursor"
                return out
            if idx.db.execute("SELECT 1 FROM fstate WHERE state='DONE' AND held=0 AND fetch_id NOT IN (SELECT fetch_id FROM fetch) "
                              "AND fetch_id NOT IN (SELECT fetch_id FROM refused) LIMIT 1").fetchone():
                out["why"] = "an annotated fetch is waiting to be read"
                return out
            if set(store.withdrawn()) - set(idx.get("withdrawn_seen", [])):
                out["why"] = "a document was withdrawn since the last intake"
                return out
        out.update(idle=True, why="no new ledger line, same registry, holds and scope, nothing waiting, nothing withdrawn")
        return out
    finally:
        idx.close()


__all__ = ["probe"]
