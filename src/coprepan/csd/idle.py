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

One working state a day (CPD-0089): with ``state_after`` (``HH:MM``, local time) ordinary news waits until that time has passed since the
head was frozen; the answer is then ``idle`` with ``waiting`` (what waits, how much). Nothing is lost by waiting: the ledger is
append-only and the cursor moves only with a new state. A withdrawal, a begun intake and everything that is not plainly ordinary
news never wait, and an error is raised as before. Without the option (a release, a person's run) nothing waits.
"""

from __future__ import annotations

import datetime as _dt
from pathlib import Path
from typing import Any

from .store import Store
from .work_index import WorkIndex


def day_taken(frozen_utc: str, state_after: str, now: _dt.datetime) -> bool:
    """Whether the current day's state is frozen: after the last time the local clock (the zone of ``now``) showed ``state_after``."""
    hour, minute = (int(x) for x in state_after.split(":"))
    last = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if last > now:
        last -= _dt.timedelta(days=1)
    return _dt.datetime.fromisoformat(frozen_utc.replace("Z", "+00:00")) >= last


def probe(*, runtime: Path, ledger: Path, store_root: Path, index_path: Path, state_after: str | None = None,
          now: _dt.datetime | None = None) -> dict[str, Any]:
    """``{"idle": bool, "why": str, "cursor": {...}, "head": {"state", "manifest_sha256"} | None}``. Takes the store's writer lock
    for the reading (``StoreError`` when another writer holds it: the cycle's lock step has already dealt with that)."""
    from .. import analysis_export
    from . import linguistic as LI
    from . import release as R
    from .press_incremental import EMPTY_LEMMA_REFUSALS, VIOLATION, _Context, _sha_file

    out: dict[str, Any] = {"idle": False, "why": "", "cursor": None, "head": None}
    if not Path(index_path).exists():
        out["why"] = "no work index yet"
        return out
    idx = WorkIndex(index_path)

    def news(why: str, **what: Any) -> dict[str, Any]:
        """Ordinary news: a new state now, or, once the day's state is frozen, at the next regular time."""
        out["why"] = why
        if state_after and not set(store.withdrawn()) - set(idx.get("withdrawn_seen", [])):
            frozen = R.manifest(store, head["state"])["frozen_utc"]
            if day_taken(frozen, state_after, now or _dt.datetime.now().astimezone()):
                out.update(idle=True, why=f"{why}: waits for the day's state (after {state_after})",
                           waiting={"what": why, "head_frozen_utc": frozen, "state_after": state_after, **what})
        return out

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
            R.check_continuation(store, head["state"], LI.spec_for_state(store, head["state"]))
            ctx = _Context(Path(runtime))
            if idx.get("scope_versions") != ctx.versions:
                out["why"] = "scope versions changed"
                return out
            idx.verify_prefix(Path(ledger))                  # raises LedgerChanged: not idle, and the intake will say so itself
            rows, new_cursor, _blocks = idx.read_new(Path(ledger))
            for key, current in (("holds_sha256", ctx.holds_sha), ("registry_sha256", ctx.registry_sha)):
                if idx.get(key) != current:
                    return news(f"{key} differs from the last intake's (or none was recorded)", ledger_lines=len(rows))
            if rows or new_cursor["offset"] != cursor["offset"]:
                return news(f"{len(rows)} new complete ledger line(s) after the cursor", ledger_lines=len(rows))
            if (idx.get("lemma_rule") != analysis_export.EMPTY_LEMMA_RULE           # CPD-0096
                    and idx.db.execute(EMPTY_LEMMA_REFUSALS, (VIOLATION,)).fetchone()):
                return news("a document refused for an empty lemma is to be read again", ledger_lines=0)
            if idx.db.execute("SELECT 1 FROM fstate WHERE state='DONE' AND held=0 AND fetch_id NOT IN (SELECT fetch_id FROM fetch) "
                              "AND fetch_id NOT IN (SELECT fetch_id FROM refused) LIMIT 1").fetchone():
                return news("an annotated fetch is waiting to be read", ledger_lines=0)
            if set(store.withdrawn()) - set(idx.get("withdrawn_seen", [])):
                out["why"] = "a document was withdrawn since the last intake"
                return out
        out.update(idle=True, why="no new ledger line, same registry, holds and scope, nothing waiting, nothing withdrawn")
        return out
    finally:
        idx.close()


__all__ = ["probe", "day_taken"]
