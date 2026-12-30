"""One cycle of the continuous CSD press intake -- PREPARED, NOT ACTIVATED (no schedule is registered anywhere by this code).

A cycle, in order, each step reported in the status file (``<status-dir>/csd_cycle_status.json``, replaced atomically; one line
per cycle appended to ``csd_cycle_log.jsonl``):

1. **lock**: if the store's writer lock is held, ``lock_recovery.recover`` takes it over only if its owner provably no longer
   exists; otherwise the cycle stops with ``BLOCKED_LOCK`` (another writer runs, or a person must decide) -- never by age;
2. **intake**: ``press_incremental.build_increment`` with a new state id ``<prefix>-<UTC time>``. Only complete ledger lines are
   read (a line Session D is still writing waits for the next cycle); a begun intake of a crashed cycle is adopted or redone
   there. A failure is recorded; the next cycle retries from the same cursor (nothing was committed);
3. **verify**: the incremental verification of the new state on this copy (copy-bound evidence; the seal a gated reader needs);
4. **reports** (no action): compaction due (``compaction.due``) and the lifecycle plan (``lifecycle.plan``). Compaction runs as
   its own job outside the intake (``csd_press compact-due``); a lifecycle candidate is taken out of service only by an operator.

What a failure is (2026-12-22, audit closure, operator brief 9.B). Every failure of the intake or of the verification is put in ONE
of three classes (:func:`classify`), and the class decides what the cycle does:

* ``REVERSIBLE`` -- a condition of the moment that passes by itself: a lock held, a file or share unreachable, a full disk, a memory
  shortage, a timeout (:func:`is_transient`). The cycle tries again after 15 minutes, doubling up to 4 hours, FOR AS LONG AS IT TAKES.
  It never stops for good and never needs a person: the first cycle that gets through ends the episode.
* ``INTEGRITY`` -- a refusal on content: the ledger's processed prefix changed, a hash or digest does not match, a catalogue or
  index is damaged, the contract or the analysis contract refuses a document (:func:`is_integrity`). Retrying cannot repair it.
  After ``max_consecutive_failures`` (3) in a row the status is ``BLOCKED_FAILURES`` with the cause ``INTEGRITY`` and the error
  named, and the cycle stops trying until a person resets it (``reset``). The only lasting stop there is.
* ``UNKNOWN`` -- anything else. It is not known to be reversible and not known to be an integrity problem, so it is neither
  hammered at full rate nor left to stop the intake for good: it is ESCALATED at once (level ``WARNING``, ``CRITICAL`` after a day)
  and retried slowly (60 minutes, doubling up to 6 hours), and it ends by itself like a reversible one.

The status makes a run of failures impossible to overlook: ``episode`` (first and last error, the time of the first failure, the
age in hours, the number of attempts by class, the step, the level ``NOTICE``/``WARNING``/``CRITICAL``) grows while it lasts and is
closed by the next success (``last_episode`` keeps what it was); ``attention`` holds the line an operator sees, and the log line of
every cycle carries the level and the age. A ``BLOCKED_FAILURES`` written by the earlier rule (24 transient failures in a row) is
recognised by its blocker and dissolves by itself: the next cycle tries again.

Session D is never touched: the cycle reads its ledger (append-only) and the native objects, and writes only the CSD store, the
work index and the status files.
"""

from __future__ import annotations

import datetime as _dt
import errno
import json
import os
import re
import sqlite3
import time
import traceback
from pathlib import Path
from typing import Any, Callable

from .store import Store, utc_now

STATUS = "csd_cycle_status.json"
LOG = "csd_cycle_log.jsonl"
MAX_CONSECUTIVE_FAILURES = 3             # INTEGRITY failures in a row after which the cycle stops until a person resets it
BACKOFF_FIRST_MINUTES = 15               # a reversible failure: wait this long, doubling per further one in a row ...
BACKOFF_MAX_MINUTES = 240                # ... up to this (OPS-10): the cap of the retry frequency, never a stop
UNKNOWN_BACKOFF_FIRST_MINUTES = 60       # an UNKNOWN failure is retried slowly from the start ...
UNKNOWN_BACKOFF_MAX_MINUTES = 360        # ... and at most this far apart
# the level of an episode by the age of its first failure (hours); UNKNOWN is at WARNING from the first failure
LEVEL_HOURS_REVERSIBLE = (("NOTICE", 3.0), ("WARNING", 24.0), ("CRITICAL", 72.0))
LEVEL_HOURS_UNKNOWN = (("WARNING", 0.0), ("CRITICAL", 24.0))
SEAL_REFRESH_DAYS = 1.0                 # an idle cycle re-verifies the head once its seal is older than this (readers take 7 days)

REVERSIBLE, INTEGRITY, UNKNOWN, LOCK = "REVERSIBLE", "INTEGRITY", "UNKNOWN", "LOCK"
LEVELS = ("NOTICE", "WARNING", "CRITICAL")
_RANK = {REVERSIBLE: 1, LOCK: 1, UNKNOWN: 2, INTEGRITY: 3}
LEGACY_TRANSIENT_BLOCKER = "transient failures in a row (the condition does not pass)"   # the blocker of the earlier 24-in-a-row rule

_TRANSIENT_ERRNO = {errno.EBUSY, errno.EAGAIN, errno.ENOSPC, errno.EMFILE, errno.ENFILE, errno.ENOMEM, errno.ETIMEDOUT,
                    errno.EACCES, errno.EPERM, errno.EIO, errno.ENETDOWN, errno.ENETUNREACH, errno.ECONNRESET, errno.EINTR}
_TRANSIENT_WINERROR = {5, 32, 33, 39, 53, 54, 64, 67, 112, 121, 1224, 1231, 1232, 1326}   # access/sharing/lock violation, disk full,
#                                                       share or network name gone, semaphore timeout, no logon server

# an error that says "the data or the contract disagree with themselves" -- retrying cannot repair it. By the class the code itself
# raises (matched by name along the MRO, so this module imports none of them) ...
_INTEGRITY_CLASSES = {"LedgerChanged", "WorkIndexError", "ExportRefused", "IntakeRefused", "FreezeRefused", "RestateRefused",
                      "WithdrawnParts", "ArrowInvalid"}
# ... and, for an error of no class of ours, by what its message says
_INTEGRITY_WORDS = re.compile(r"sha-?256|digest|checksum|\bhash|does not match|mismatch|changed after|prefix|corrupt|damaged|tamper|"
                              r"malformed|not the bytes|disagree|hash chain|previous_line|refus", re.IGNORECASE)


def is_transient(error: BaseException) -> bool:
    """A failure that is a condition of the moment -- a lock held, a file or share temporarily unavailable, a resource shortage
    -- and passes by itself: the cycle waits and tries again (back-off), it does not stop for good. Everything else is either an
    integrity refusal (:func:`is_integrity`) or UNKNOWN (:func:`classify`)."""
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


def is_integrity(error: BaseException) -> bool:
    """A refusal on content that retrying cannot repair: an error class the store, the work index, the intake or the freeze raise
    for a refusal (a ledger prefix that changed, a hash that does not match, a damaged catalogue or index, a document the contract
    refuses), a damaged SQLite file, or -- for any other class -- a message that says so."""
    from .store import StoreError

    if is_transient(error):
        return False
    if isinstance(error, StoreError):
        return "no scientific dataset store" not in str(error)      # a root that is not there is not a damaged store: UNKNOWN
    if isinstance(error, sqlite3.DatabaseError) and not isinstance(error, sqlite3.OperationalError):
        return True                                         # "file is not a database", "malformed", integrity error
    if isinstance(error, sqlite3.OperationalError):
        return "malformed" in str(error).lower() or "not a database" in str(error).lower()
    if {c.__name__ for c in type(error).__mro__} & _INTEGRITY_CLASSES:
        return True
    return type(error) in (RuntimeError, ValueError, AssertionError) and bool(_INTEGRITY_WORDS.search(str(error)))


def classify(error: BaseException) -> str:
    """``REVERSIBLE`` (passes by itself: retried, back-off capped), ``INTEGRITY`` (retrying cannot repair it: stops after the third,
    named) or ``UNKNOWN`` (escalated, retried slowly, never a lasting stop). Unknown is not integrity and not reversible."""
    if is_transient(error):
        return REVERSIBLE
    if is_integrity(error):
        return INTEGRITY
    return UNKNOWN


def _iso(moment: _dt.datetime) -> str:
    return moment.astimezone(_dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _parse(value: Any) -> _dt.datetime | None:
    try:
        moment = _dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=_dt.timezone.utc)


def episode_level(episode: dict[str, Any], now: _dt.datetime) -> tuple[str | None, float]:
    """``(level, age in hours)`` of an open episode at ``now``. ``REVERSIBLE``/``LOCK`` rise with the age (3 h NOTICE, 24 h WARNING,
    72 h CRITICAL); ``UNKNOWN`` is WARNING at once and CRITICAL after 24 h; ``INTEGRITY`` is CRITICAL."""
    since = _parse(episode.get("degraded_since"))
    age = max(0.0, (now - since).total_seconds() / 3600) if since else 0.0
    if episode.get("class") == INTEGRITY:
        return "CRITICAL", age
    ladder = LEVEL_HOURS_UNKNOWN if episode.get("class") == UNKNOWN else LEVEL_HOURS_REVERSIBLE
    level = None
    for name, hours in ladder:
        if age >= hours:
            level = name
    return level, age


def _attention(episode: dict[str, Any], level: str | None, age: float, retry_after: str | None) -> list[str]:
    if level is None:
        return []
    counts = episode.get("attempts") or {}
    if episode.get("class") == INTEGRITY:
        head = (f"CYCLE_INTEGRITY: {episode.get('last_error_class')} at step {episode.get('step')}: a person looks (the cycle stops "
                f"after {MAX_CONSECUTIVE_FAILURES} such failures and waits for a reset)")
    elif episode.get("class") == UNKNOWN:
        head = "CYCLE_UNKNOWN_ERROR: not known to be reversible, not known to be an integrity problem; retried slowly, never given up"
    elif episode.get("class") == LOCK:
        head = "CYCLE_LOCK_HELD: the store's writer lock is held and its owner is not provably gone"
    else:
        head = "CYCLE_DEGRADED: a condition of the moment keeps the intake from running; retried every 4 h at most, no person needed"
    return [f"{head} -- {level}: failing for {age:.1f} h since {episode.get('degraded_since')}; attempts {json.dumps(counts, sort_keys=True)}; "
            f"first error: {episode.get('first_error')}; last error: {episode.get('last_error')}"
            + (f"; next try after {retry_after}" if retry_after else "")]


def _write_status(status_dir: Path, status: dict[str, Any]) -> None:
    status_dir.mkdir(parents=True, exist_ok=True)
    tmp = status_dir / (STATUS + ".tmp")
    tmp.write_text(json.dumps(status, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, status_dir / STATUS)
    with open(status_dir / LOG, "a", encoding="utf-8") as handle:
        line = {k: status[k] for k in ("at", "outcome", "state", "seconds", "consecutive_failures", "blocker",
                                       "transient_failures", "unknown_failures", "retry_after") if k in status}
        # (2026-12-22) an IDLE line also carries the cursor: the log shows that the cycle ran and where the ledger stood
        intake = (status.get("steps") or {}).get("intake")
        if status.get("outcome") == "IDLE" and isinstance(intake, dict):
            line["cursor"] = intake.get("cursor")
        ep = status.get("episode")
        if isinstance(ep, dict):                       # (2026-12-22, 9.B) the log shows how long and how bad
            line.update(episode_class=ep.get("class"), episode_level=ep.get("level"), episode_age_hours=ep.get("age_hours"))
        if status.get("last_episode") and status.get("episode_closed_now"):
            line["episode_ended_after_hours"] = status["last_episode"].get("duration_hours")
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
    """A person's reset after ``BLOCKED_FAILURES`` (recorded). It also closes an open episode (kept as ``last_episode``)."""
    prev = read_status(status_dir)
    status = {**prev, "consecutive_failures": 0, "transient_failures": 0, "unknown_failures": 0, "retry_after": None,
              "outcome": "RESET", "at": utc_now(), "reset": {"by": by, "reason": reason}, "blocker": None, "blocked_cause": None,
              "episode": None, "attention": []}
    if prev.get("episode"):
        status["last_episode"] = {**prev["episode"], "ended_at": status["at"], "ended_by": f"reset by {by}"}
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
    ``clock``: the time source of the back-off, of the episode's age and of the state id (tests; default: the wall clock)."""
    from . import compaction, lifecycle, lock_recovery
    from . import verify as V

    verify_state = verify_state or V.verify_state
    clock = clock or (lambda: _dt.datetime.now(_dt.timezone.utc))
    started = time.perf_counter()
    status_dir = Path(status_dir)
    prev = read_status(status_dir)
    now = clock()
    failures = int(prev.get("consecutive_failures") or 0)
    transient = int(prev.get("transient_failures") or 0)
    unknown = int(prev.get("unknown_failures") or 0)
    status: dict[str, Any] = {"at": _iso(now), "consecutive_failures": failures, "transient_failures": transient,
                              "unknown_failures": unknown, "steps": {}, "blocker": None,
                              "episode": dict(prev["episode"]) if isinstance(prev.get("episode"), dict) else None,
                              "attention": []}
    if prev.get("last_episode"):
        status["last_episode"] = prev["last_episode"]

    def note_failure(klass: str, step: str, error_class: str, text: str) -> dict[str, Any]:
        """Open or extend the episode: the time of the first failure after the last success never moves while it lasts."""
        ep = status["episode"]
        if ep is None:
            ep = {"degraded_since": _iso(now), "first_error": text, "first_error_class": error_class, "attempts": {}}
        worst = max((ep.get("class"), klass), key=lambda c: _RANK.get(c, 0))     # the episode's class only ever rises
        ep.update(**{"class": worst, "step": step, "last_at": _iso(now), "last_error": text, "last_error_class": error_class})
        ep["attempts"][klass] = int(ep["attempts"].get(klass, 0)) + 1
        ep["count"] = sum(ep["attempts"].values())
        status["episode"] = ep
        return ep

    def close_episode() -> None:
        ep = status["episode"]
        if ep:
            since = _parse(ep.get("degraded_since"))
            status["last_episode"] = {**ep, "ended_at": _iso(now), "ended_by": "the next success",
                                      "duration_hours": round((now - since).total_seconds() / 3600, 2) if since else None}
            status["episode_closed_now"] = True
        status["episode"] = None

    def done(outcome: str, **extra) -> dict[str, Any]:
        status.update(outcome=outcome, seconds=round(time.perf_counter() - started, 3), **extra)
        if outcome in ("OK", "IDLE"):
            close_episode()
        elif status["episode"]:
            level, age = episode_level(status["episode"], now)
            status["episode"].update(level=level, age_hours=round(age, 2))
            status["attention"] = _attention(status["episode"], level, age, status.get("retry_after"))
        if outcome in ("OK", "IDLE", "VERIFY_FAILED"):        # OPS-4: a document the contract refuses is never silent
            status["refused"] = refused_documents(index_path)
        _write_status(status_dir, status)
        status.pop("episode_closed_now", None)
        return status

    def reset_counts() -> None:
        status["consecutive_failures"] = status["transient_failures"] = status["unknown_failures"] = 0

    def step_error(error: BaseException) -> dict[str, Any]:
        return {"error": f"{type(error).__name__}: {str(error)[:300]}", "class": classify(error),
                "trace": traceback.format_exc(limit=3)[-800:]}

    def failure(error: BaseException, step: str) -> dict[str, Any]:
        """The class decides: REVERSIBLE waits (15 min doubling, at most 4 h) and tries again for as long as it takes; UNKNOWN is
        escalated and tries slowly (60 min doubling, at most 6 h); INTEGRITY counts and, at the third in a row, stops by name."""
        nonlocal failures
        klass = classify(error)
        text = f"{type(error).__name__}: {str(error)[:200]}"
        note_failure(klass, step, type(error).__name__, text)
        status["steps"][step] = step_error(error)
        if klass == REVERSIBLE:
            n = transient + 1
            status["transient_failures"] = n
            wait = min(BACKOFF_FIRST_MINUTES * 2 ** min(n - 1, 12), BACKOFF_MAX_MINUTES)
            retry_after = _iso(now + _dt.timedelta(minutes=wait))
            return done("TRANSIENT_FAILED", retry_after=retry_after, blocker=f"transient {type(error).__name__}; next try after {retry_after}")
        if klass == UNKNOWN:
            n = unknown + 1
            status["unknown_failures"] = n
            wait = min(UNKNOWN_BACKOFF_FIRST_MINUTES * 2 ** min(n - 1, 12), UNKNOWN_BACKOFF_MAX_MINUTES)
            retry_after = _iso(now + _dt.timedelta(minutes=wait))
            return done("UNKNOWN_FAILED", retry_after=retry_after,
                        blocker=f"an error of no known kind ({type(error).__name__}), escalated; slow retry after {retry_after}")
        failures += 1
        status["consecutive_failures"] = failures
        if failures >= max_consecutive_failures:
            return done("BLOCKED_FAILURES", blocked_cause=INTEGRITY,
                        blocker=f"INTEGRITY: {failures} failures in a row at step {step}; last: {text}")
        return done("FAILED")

    if prev.get("outcome") == "BLOCKED_FAILURES":
        legacy = prev.get("blocked_cause") is None and LEGACY_TRANSIENT_BLOCKER in str(prev.get("blocker") or "")
        if prev.get("blocked_cause") == INTEGRITY or not (legacy or prev.get("blocked_cause") == REVERSIBLE):
            return done("BLOCKED_FAILURES", blocked_cause=prev.get("blocked_cause") or INTEGRITY,
                        blocker=prev.get("blocker") or "consecutive failures: a person resets the cycle")
        # a block that came from reversible causes only (the earlier 24-in-a-row rule) dissolves by itself
        status["steps"]["dissolved_block"] = {"was": prev.get("blocker"), "since": prev.get("at"),
                                              "note": "a stop caused by transient failures only: tried again without a person"}
        if status["episode"] is None:
            status["episode"] = {"degraded_since": prev.get("at"), "first_error": "(before the episode record existed) " + str(prev.get("blocker"))[:200],
                                 "first_error_class": "legacy", "attempts": {REVERSIBLE: transient}, "count": transient, "class": REVERSIBLE,
                                 "step": "unknown", "last_at": prev.get("at"), "last_error": str(prev.get("blocker"))[:200],
                                 "last_error_class": "legacy"}
    elif prev.get("outcome") in ("TRANSIENT_FAILED", "UNKNOWN_FAILED", "BACKOFF") and prev.get("retry_after"):
        waiting = False
        retry = _parse(prev["retry_after"])
        if retry is not None:
            waiting = now < retry
        if waiting:
            return done("BACKOFF", retry_after=prev["retry_after"],
                        blocker=f"a failure that is retried on a back-off; waiting until {prev['retry_after']}")
    rec = lock_recovery.recover(store_root, index_path=index_path, actor="csd cycle")
    status["steps"]["lock"] = rec
    if rec["status"] == "BLOCKED":
        note_failure(LOCK, "lock", "StoreLock", str(rec.get("why"))[:200])
        return done("BLOCKED_LOCK", blocker=rec["why"])
    if idle_probe is not None:
        try:
            idle = idle_probe()
        except Exception as error:  # noqa: BLE001 -- in doubt: a normal cycle (which reports the real error itself)
            idle = {"idle": False, "why": f"the idle probe failed: {type(error).__name__}: {str(error)[:200]}"}
        status["steps"]["idle_probe"] = {"idle": bool(idle.get("idle")), "why": idle.get("why")}
        if idle.get("waiting"):                                 # one state a day (CPD-0089): news that waits is stated, it is no fault
            status["waiting"] = idle["waiting"]
        if idle.get("idle"):
            head = (idle.get("head") or {})["state"]
            status["state"] = head
            status["steps"]["intake"] = {"idle": True, "cursor": idle.get("cursor"), "head": idle.get("head"),
                                         "note": ("the day's state is frozen: what is new waits for the next one; the head state is returned"
                                                  if idle.get("waiting") else "nothing new: no state was created; the head state is returned")}
            store = Store(store_root)
            if verify_state is V.verify_state and not V.check_seal(store, head, max_age_days=SEAL_REFRESH_DAYS):
                status["steps"]["verify"] = {"skipped": f"the head's seal is younger than {SEAL_REFRESH_DAYS} day(s)"}
            else:
                try:
                    ver = verify_state(store, head)
                except Exception as error:  # noqa: BLE001
                    return failure(error, "verify")
                status["steps"]["verify"] = {k: ver.get(k) for k in ("ok", "outcome", "seconds")}
                if not ver.get("ok"):
                    note_failure(INTEGRITY, "verify", "VerifyFailed", f"verification of the head {head}: {ver.get('outcome')}")
                    return done("VERIFY_FAILED", blocker=f"verification of the head {head}: {ver.get('outcome')}")
            reset_counts()
            return done("IDLE")
    state_id = f"{state_prefix}-{now.astimezone(_dt.timezone.utc).strftime('%Y%m%dT%H%M%S')}"
    try:
        out = increment(state_id=state_id)
    except Exception as error:  # noqa: BLE001 -- recorded; the next cycle retries from the same cursor
        return failure(error, "intake")
    status["state"] = state_id
    status["steps"]["intake"] = {k: out.get(k) for k in ("documents", "new_rows", "added", "removed", "manifest_sha256", "seconds",
                                                          "freeze_validation", "adopted")}
    store = Store(store_root)
    try:
        ver = verify_state(store, state_id)
    except Exception as error:  # noqa: BLE001
        return failure(error, "verify")
    status["steps"]["verify"] = {k: ver.get(k) for k in ("ok", "outcome", "seconds")}
    if not ver.get("ok"):
        reset_counts()                                      # the intake itself worked; the state's verdict is a finding of its own
        note_failure(INTEGRITY, "verify", "VerifyFailed", f"verification of {state_id}: {ver.get('outcome')}")
        return done("VERIFY_FAILED", blocker=f"verification of {state_id}: {ver.get('outcome')}")
    reset_counts()
    due = compaction.due(store, state_id=state_id)
    status["steps"]["compaction_due"] = {"due_pairs": due["due_pairs"],
                                         "due": [f"{r['table']}/{r['layer']}" for r in due["pairs"] if r["due"]]}
    head = [state_id]
    plan = lifecycle.plan(store, keep_last=keep_last, recovery=head)
    status["steps"]["lifecycle"] = {"states": plan["states"], "candidates": len(plan["candidates"])}
    return done("OK")


__all__ = ["run_cycle", "read_status", "reset", "classify", "is_transient", "is_integrity", "episode_level", "STATUS", "LOG",
           "MAX_CONSECUTIVE_FAILURES"]
