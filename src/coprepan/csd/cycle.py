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

import datetime as _dt
import errno
import json
import os
import sqlite3
import time
import traceback
from pathlib import Path
from typing import Any, Callable

from .store import Store, utc_now

STATUS = "csd_cycle_status.json"
LOG = "csd_cycle_log.jsonl"
MAX_CONSECUTIVE_FAILURES = 3
BACKOFF_FIRST_MINUTES = 15               # a transient failure: wait this long, doubling per further one in a row ...
BACKOFF_MAX_MINUTES = 240                # ... up to this (OPS-10)
MAX_TRANSIENT_STREAK = 24                # transient failures in a row after which the condition counts as no longer passing
SEAL_REFRESH_DAYS = 1.0                 # an idle cycle re-verifies the head once its seal is older than this (readers take 7 days)

_TRANSIENT_ERRNO = {errno.EBUSY, errno.EAGAIN, errno.ENOSPC, errno.EMFILE, errno.ENFILE, errno.ENOMEM, errno.ETIMEDOUT,
                    errno.EACCES, errno.EPERM, errno.EIO, errno.ENETDOWN, errno.ENETUNREACH, errno.ECONNRESET, errno.EINTR}
_TRANSIENT_WINERROR = {5, 32, 33, 39, 53, 54, 64, 67, 112, 121, 1224, 1231, 1232, 1326}   # access/sharing/lock violation, disk full,
#                                                       share or network name gone, semaphore timeout, no logon server


def is_transient(error: BaseException) -> bool:
    """A failure that is a condition of the moment -- a lock held, a file or share temporarily unavailable, a resource shortage
    -- and passes by itself: the cycle waits and tries again (back-off), it does not stop for good. Everything else (a ledger
    or contract or verification refusal, a damaged index, any logic error) is an integrity problem: it stays sticky, a person
    looks. Unknown means sticky."""
    from .store import StoreError

    if isinstance(error, (MemoryError, TimeoutError, ConnectionError, BlockingIOError)):
        return True
    if isinstance(error, StoreError):
        return "another writer holds the store" in str(error)
    if isinstance(error, sqlite3.OperationalError):
        text = str(error).lower()
        return any(w in text for w in ("locked", "busy", "disk is full", "unable to open", "disk i/o"))
    if isinstance(error, OSError):
        return error.errno in _TRANSIENT_ERRNO or getattr(error, "winerror", None) in _TRANSIENT_WINERROR
    return False


def _write_status(status_dir: Path, status: dict[str, Any]) -> None:
    status_dir.mkdir(parents=True, exist_ok=True)
    tmp = status_dir / (STATUS + ".tmp")
    tmp.write_text(json.dumps(status, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, status_dir / STATUS)
    with open(status_dir / LOG, "a", encoding="utf-8") as handle:
        line = {k: status[k] for k in ("at", "outcome", "state", "seconds", "consecutive_failures", "blocker",
                                       "transient_failures", "retry_after") if k in status}
        # (2026-12-22) an IDLE line also carries the cursor: the log shows that the cycle ran and where the ledger stood
        intake = (status.get("steps") or {}).get("intake")
        if status.get("outcome") == "IDLE" and isinstance(intake, dict):
            line["cursor"] = intake.get("cursor")
        handle.write(json.dumps(line, sort_keys=True) + "\n")


def refused_documents(index_path: Path | str, *, limit: int = 50) -> dict[str, Any]:
    """The documents the CSD refuses (2026-12-22, OPS-4): annotated fetches that the analysis contract (or a recorded withdrawal)
    keeps out of the dataset, each with its reason, read from the work index (``refused``), read-only. They are counted in the stock
    and absent from the dataset; the cycle status and the stock's completeness say so instead of leaving a silent difference.
    ``{"count": n, "by_reason": {reason: n}, "documents": [{"fetch_id", "reason", "detail"}][:limit]}``; ``{"count": None, "error":
    ...}`` when the index cannot be read (never a failure of the cycle)."""
    path = Path(index_path)
    if not path.exists():
        return {"count": 0, "by_reason": {}, "documents": []}
    try:
        db = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True, timeout=5)
        try:
            rows = db.execute("SELECT fetch_id, reason, detail FROM refused ORDER BY reason, fetch_id").fetchall()
        finally:
            db.close()
    except sqlite3.Error as error:
        return {"count": None, "error": f"{type(error).__name__}: {str(error)[:160]}"}
    by_reason: dict[str, int] = {}
    for _fid, reason, _detail in rows:
        by_reason[reason] = by_reason.get(reason, 0) + 1
    return {"count": len(rows), "by_reason": by_reason,
            "documents": [{"fetch_id": f, "reason": r, "detail": (d or "")[:240]} for f, r, d in rows[:limit]]}


def read_status(status_dir: Path) -> dict[str, Any]:
    p = Path(status_dir) / STATUS
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def reset(status_dir: Path, *, by: str, reason: str) -> dict[str, Any]:
    """A person's reset after ``BLOCKED_FAILURES`` (recorded)."""
    status = {**read_status(status_dir), "consecutive_failures": 0, "transient_failures": 0, "retry_after": None, "outcome": "RESET", "at": utc_now(),
              "reset": {"by": by, "reason": reason}, "blocker": None}
    _write_status(Path(status_dir), status)
    return status


def run_cycle(*, store_root: Path, index_path: Path, status_dir: Path, increment: Callable[..., dict[str, Any]],
              state_prefix: str = "w", verify_state: Callable[..., dict[str, Any]] | None = None,
              max_consecutive_failures: int = MAX_CONSECUTIVE_FAILURES, keep_last: int = 8,
              idle_probe: Callable[[], dict[str, Any]] | None = None,
              clock: Callable[[], _dt.datetime] | None = None) -> dict[str, Any]:
    """``increment(state_id=...)``: the intake (``press_incremental.build_increment`` with runtime and ledger bound).

    ``idle_probe()`` (``idle.probe`` bound to runtime and ledger): when it answers ``idle`` -- nothing an intake reads has changed
    -- no state is created. The cycle returns the head state, records ``IDLE`` with the cursor and the time, and re-verifies the
    head only when its seal is older than ``SEAL_REFRESH_DAYS`` (readers take a seal up to 7 days old). A probe that fails or is
    in doubt means a normal cycle.
    ``clock``: the time source of the back-off (tests)."""
    from . import compaction, lifecycle, lock_recovery
    from . import verify as V

    verify_state = verify_state or V.verify_state
    clock = clock or (lambda: _dt.datetime.now(_dt.timezone.utc))
    started = time.perf_counter()
    status_dir = Path(status_dir)
    prev = read_status(status_dir)
    failures = int(prev.get("consecutive_failures") or 0)
    transient = int(prev.get("transient_failures") or 0)
    status: dict[str, Any] = {"at": utc_now(), "consecutive_failures": failures, "transient_failures": transient, "steps": {},
                              "blocker": None}

    def done(outcome: str, **extra) -> dict[str, Any]:
        status.update(outcome=outcome, seconds=round(time.perf_counter() - started, 3), **extra)
        if outcome in ("OK", "IDLE", "VERIFY_FAILED"):        # OPS-4: a document the contract refuses is never silent
            status["refused"] = refused_documents(index_path)
        _write_status(status_dir, status)
        return status

    def transient_failure(error: BaseException, step: str) -> dict[str, Any]:
        """OPS-10: a condition of the moment. Wait (15 min, doubling, at most 4 h) and try again; it never makes the cycle stick,
        and the first cycle that gets through resets it. Only a condition that does not pass (``MAX_TRANSIENT_STREAK``) stops."""
        n = transient + 1
        status["transient_failures"] = n
        status["steps"][step] = {"error": f"{type(error).__name__}: {str(error)[:300]}", "transient": True,
                                 "trace": traceback.format_exc(limit=3)[-800:]}
        if n >= MAX_TRANSIENT_STREAK:
            return done("BLOCKED_FAILURES", blocker=f"{n} transient failures in a row (the condition does not pass); last: "
                                                    f"{type(error).__name__}: {str(error)[:200]}")
        wait = min(BACKOFF_FIRST_MINUTES * 2 ** (n - 1), BACKOFF_MAX_MINUTES)
        retry_after = (clock() + _dt.timedelta(minutes=wait)).isoformat(timespec="seconds").replace("+00:00", "Z")
        return done("TRANSIENT_FAILED", retry_after=retry_after, blocker=f"transient {type(error).__name__}; next try after {retry_after}")

    if prev.get("outcome") == "BLOCKED_FAILURES":
        return done("BLOCKED_FAILURES", blocker=prev.get("blocker") or "consecutive failures: a person resets the cycle")
    if prev.get("outcome") in ("TRANSIENT_FAILED", "BACKOFF") and prev.get("retry_after"):
        try:
            waiting = clock() < _dt.datetime.fromisoformat(str(prev["retry_after"]).replace("Z", "+00:00"))
        except ValueError:
            waiting = False
        if waiting:
            return done("BACKOFF", retry_after=prev["retry_after"], blocker=f"a transient failure; waiting until {prev['retry_after']}")
    rec = lock_recovery.recover(store_root, index_path=index_path, actor="csd cycle")
    status["steps"]["lock"] = rec
    if rec["status"] == "BLOCKED":
        return done("BLOCKED_LOCK", blocker=rec["why"])
    if idle_probe is not None:
        try:
            idle = idle_probe()
        except Exception as error:  # noqa: BLE001 -- in doubt: a normal cycle (which reports the real error itself)
            idle = {"idle": False, "why": f"the idle probe failed: {type(error).__name__}: {str(error)[:200]}"}
        status["steps"]["idle_probe"] = {"idle": bool(idle.get("idle")), "why": idle.get("why")}
        if idle.get("idle"):
            head = (idle.get("head") or {})["state"]
            status["consecutive_failures"] = 0
            status["transient_failures"] = 0
            status["state"] = head
            status["steps"]["intake"] = {"idle": True, "cursor": idle.get("cursor"), "head": idle.get("head"),
                                         "note": "nothing new: no state was created; the head state is returned"}
            store = Store(store_root)
            if verify_state is V.verify_state and not V.check_seal(store, head, max_age_days=SEAL_REFRESH_DAYS):
                status["steps"]["verify"] = {"skipped": f"the head's seal is younger than {SEAL_REFRESH_DAYS} day(s)"}
            else:
                try:
                    ver = verify_state(store, head)
                except Exception as error:  # noqa: BLE001
                    if is_transient(error):
                        return transient_failure(error, "verify")
                    raise
                status["steps"]["verify"] = {k: ver.get(k) for k in ("ok", "outcome", "seconds")}
                if not ver.get("ok"):
                    return done("VERIFY_FAILED", blocker=f"verification of the head {head}: {ver.get('outcome')}")
            return done("IDLE")
    state_id = f"{state_prefix}-{utc_now().replace(':', '').replace('-', '').replace('.', '')[:15]}"
    try:
        out = increment(state_id=state_id)
    except Exception as error:  # noqa: BLE001 -- recorded; the next cycle retries from the same cursor
        if is_transient(error):
            return transient_failure(error, "intake")
        failures += 1
        status["consecutive_failures"] = failures
        status["steps"]["intake"] = {"error": f"{type(error).__name__}: {str(error)[:300]}",
                                     "trace": traceback.format_exc(limit=3)[-800:]}
        if failures >= max_consecutive_failures:
            return done("BLOCKED_FAILURES", blocker=f"{failures} intakes failed in a row; last: {type(error).__name__}: {str(error)[:200]}")
        return done("FAILED")
    status["consecutive_failures"] = 0
    status["transient_failures"] = 0
    status["state"] = state_id
    status["steps"]["intake"] = {k: out.get(k) for k in ("documents", "new_rows", "added", "removed", "manifest_sha256", "seconds",
                                                          "freeze_validation", "adopted")}
    store = Store(store_root)
    try:
        ver = verify_state(store, state_id)
    except Exception as error:  # noqa: BLE001
        if is_transient(error):
            return transient_failure(error, "verify")
        raise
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
