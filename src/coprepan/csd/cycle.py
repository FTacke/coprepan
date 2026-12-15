"""One cycle of the continuous CSD press intake -- PREPARED, NOT ACTIVATED (no schedule is registered anywhere by this code).

A cycle, in order, each step reported in the status file (``<status-dir>/csd_cycle_status.json``, replaced atomically; one line
per cycle appended to ``csd_cycle_log.jsonl``):

1. **lock**: if the store's writer lock is held, ``lock_recovery.recover`` takes it over only if its owner provably no longer
   exists; otherwise the cycle stops with ``BLOCKED_LOCK`` (another writer runs, or a person must decide) -- never by age;
2. **intake**: ``press_incremental.build_increment`` with a new state id ``<prefix>-<UTC time>``. Only complete ledger lines are
   read (a line Session D is still writing waits for the next cycle); a begun intake of a crashed cycle is adopted or redone
   there. A failure is recorded; the next cycle retries from the same cursor (nothing was committed). After
   ``max_consecutive_failures`` failures in a row the status is ``BLOCKED_FAILURES`` and the cycle stops trying until a person
   resets it (``reset``);
3. **verify**: the incremental verification of the new state on this copy (copy-bound evidence; the seal a gated reader needs);
4. **reports** (no action): compaction due (``compaction.due``) and the lifecycle plan (``lifecycle.plan``). Compaction runs as
   its own job outside the intake (``csd_press compact-due``); a lifecycle candidate is taken out of service only by an operator.

Session D is never touched: the cycle reads its ledger (append-only) and the native objects, and writes only the CSD store, the
work index and the status files.
"""

from __future__ import annotations

import json
import os
import time
import traceback
from pathlib import Path
from typing import Any, Callable

from .store import Store, utc_now

STATUS = "csd_cycle_status.json"
LOG = "csd_cycle_log.jsonl"
MAX_CONSECUTIVE_FAILURES = 3


def _write_status(status_dir: Path, status: dict[str, Any]) -> None:
    status_dir.mkdir(parents=True, exist_ok=True)
    tmp = status_dir / (STATUS + ".tmp")
    tmp.write_text(json.dumps(status, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, status_dir / STATUS)
    with open(status_dir / LOG, "a", encoding="utf-8") as handle:
        handle.write(json.dumps({k: status[k] for k in ("at", "outcome", "state", "seconds", "consecutive_failures", "blocker")
                                 if k in status}, sort_keys=True) + "\n")


def read_status(status_dir: Path) -> dict[str, Any]:
    p = Path(status_dir) / STATUS
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def reset(status_dir: Path, *, by: str, reason: str) -> dict[str, Any]:
    """A person's reset after ``BLOCKED_FAILURES`` (recorded)."""
    status = {**read_status(status_dir), "consecutive_failures": 0, "outcome": "RESET", "at": utc_now(),
              "reset": {"by": by, "reason": reason}, "blocker": None}
    _write_status(Path(status_dir), status)
    return status


def run_cycle(*, store_root: Path, index_path: Path, status_dir: Path, increment: Callable[..., dict[str, Any]],
              state_prefix: str = "w", verify_state: Callable[..., dict[str, Any]] | None = None,
              max_consecutive_failures: int = MAX_CONSECUTIVE_FAILURES, keep_last: int = 8) -> dict[str, Any]:
    """``increment(state_id=...)``: the intake (``press_incremental.build_increment`` with runtime and ledger bound)."""
    from . import compaction, lifecycle, lock_recovery
    from . import verify as V

    verify_state = verify_state or V.verify_state
    started = time.perf_counter()
    status_dir = Path(status_dir)
    prev = read_status(status_dir)
    failures = int(prev.get("consecutive_failures") or 0)
    status: dict[str, Any] = {"at": utc_now(), "consecutive_failures": failures, "steps": {}, "blocker": None}

    def done(outcome: str, **extra) -> dict[str, Any]:
        status.update(outcome=outcome, seconds=round(time.perf_counter() - started, 3), **extra)
        _write_status(status_dir, status)
        return status

    if prev.get("outcome") == "BLOCKED_FAILURES":
        return done("BLOCKED_FAILURES", blocker=prev.get("blocker") or "consecutive failures: a person resets the cycle")
    rec = lock_recovery.recover(store_root, index_path=index_path, actor="csd cycle")
    status["steps"]["lock"] = rec
    if rec["status"] == "BLOCKED":
        return done("BLOCKED_LOCK", blocker=rec["why"])
    state_id = f"{state_prefix}-{utc_now().replace(':', '').replace('-', '').replace('.', '')[:15]}"
    try:
        out = increment(state_id=state_id)
    except Exception as error:  # noqa: BLE001 -- recorded; the next cycle retries from the same cursor
        failures += 1
        status["consecutive_failures"] = failures
        status["steps"]["intake"] = {"error": f"{type(error).__name__}: {str(error)[:300]}",
                                     "trace": traceback.format_exc(limit=3)[-800:]}
        if failures >= max_consecutive_failures:
            return done("BLOCKED_FAILURES", blocker=f"{failures} intakes failed in a row; last: {type(error).__name__}: {str(error)[:200]}")
        return done("FAILED")
    status["consecutive_failures"] = 0
    status["state"] = state_id
    status["steps"]["intake"] = {k: out.get(k) for k in ("documents", "new_rows", "added", "removed", "manifest_sha256", "seconds",
                                                          "freeze_validation", "adopted")}
    store = Store(store_root)
    ver = verify_state(store, state_id)
    status["steps"]["verify"] = {k: ver.get(k) for k in ("ok", "outcome", "seconds")}
    if not ver.get("ok"):
        return done("VERIFY_FAILED", blocker=f"verification of {state_id}: {ver.get('outcome')}")
    due = compaction.due(store, state_id=state_id)
    status["steps"]["compaction_due"] = {"due_pairs": due["due_pairs"],
                                         "due": [f"{r['table']}/{r['layer']}" for r in due["pairs"] if r["due"]]}
    head = [state_id]
    plan = lifecycle.plan(store, keep_last=keep_last, recovery=head)
    status["steps"]["lifecycle"] = {"states": plan["states"], "candidates": len(plan["candidates"])}
    return done("OK")


__all__ = ["run_cycle", "read_status", "reset", "STATUS", "LOG", "MAX_CONSECUTIVE_FAILURES"]
