"""The cycle's failure classes over fourteen days of a simulated clock (audit closure 2026-12-22, operator brief 9.B).

``MAX_TRANSIENT_STREAK = 24`` used to turn about a day of temporary errors into a ``BLOCKED_FAILURES`` that only a person could lift.
Now: a REVERSIBLE failure (lock, share or disk gone, memory, timeout) is retried on a capped back-off for as long as it lasts and
ends by itself; an UNKNOWN failure is escalated at once and retried slowly, never a lasting stop; an INTEGRITY failure still stops
after the third, named; a block written by the old rule dissolves by itself; the status shows the age, the count, the first and the
last error and the level while it lasts, and the next success closes the episode.

Written below ``tmp_path``; a simulated clock drives every wait (nothing sleeps). Needs the CANDIDATE pins pyarrow/duckdb.
"""

from __future__ import annotations

import errno
import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("duckdb")

from test_csd_ops_repairs import _cycle_world  # noqa: E402

from coprepan.csd import cycle  # noqa: E402
from coprepan.csd.store import Store, StoreError  # noqa: E402
from coprepan.csd.work_index import LedgerChanged, WorkIndexError  # noqa: E402

T0 = datetime(2026, 12, 22, 3, 0, tzinfo=timezone.utc)
STEP = timedelta(minutes=15)                 # the scheduled task's rhythm


def _run(kw, calls, error, *, days=14.0, t0=T0, step=STEP, state_prefix="w"):
    """Run the cycle every ``step`` for ``days`` while the intake raises ``error``; return the list of (time, status)."""
    calls["raise"] = error
    out, t = [], t0
    while t < t0 + timedelta(days=days):
        out.append((t, dict(cycle.run_cycle(**kw, clock=lambda: t, state_prefix=state_prefix))))
        t += step
    return out, t


# --- classification, including the negatives ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("error,expected", [
    # reversible: locks, share or disk not reachable, memory, timeouts, disk space
    (OSError(errno.EBUSY, "busy"), "REVERSIBLE"), (OSError(errno.ENOSPC, "disk full"), "REVERSIBLE"),
    (PermissionError(errno.EACCES, "denied"), "REVERSIBLE"), (OSError(13, "sharing violation", None, 32), "REVERSIBLE"),
    (OSError(2, "network name gone", None, 53), "REVERSIBLE"), (OSError(2, "no logon server", None, 1326), "REVERSIBLE"),
    (sqlite3.OperationalError("database is locked"), "REVERSIBLE"), (TimeoutError(), "REVERSIBLE"), (MemoryError(), "REVERSIBLE"),
    (ConnectionResetError(), "REVERSIBLE"), (StoreError("/x: another writer holds the store ({})"), "REVERSIBLE"),
    # integrity: the data or the contract disagree with themselves
    (LedgerChanged("processing.jsonl: block 3 changed after it was processed"), "INTEGRITY"),
    (WorkIndexError("the index's head is not the state frozen in this store"), "INTEGRITY"),
    (StoreError("segment catalogue does not match its header"), "INTEGRITY"),
    (sqlite3.DatabaseError("file is not a database"), "INTEGRITY"), (sqlite3.OperationalError("database disk image is malformed"), "INTEGRITY"),
    (RuntimeError("the ledger prefix changed"), "INTEGRITY"), (ValueError("sha256 mismatch on the unit"), "INTEGRITY"),
    # unknown: neither known to pass nor known to be an integrity problem -- NOT integrity, NOT reversible
    (FileNotFoundError(errno.ENOENT, "gone"), "UNKNOWN"), (ValueError("bad"), "UNKNOWN"), (KeyError("x"), "UNKNOWN"),
    (RuntimeError("injected intake failure"), "UNKNOWN"), (StoreError("/x: no scientific dataset store"), "UNKNOWN"),
    (sqlite3.OperationalError("no such table: units"), "UNKNOWN"), (AttributeError("none has no attribute 'x'"), "UNKNOWN")])
def test_failures_are_classified_reversible_integrity_or_unknown(error, expected):
    assert cycle.classify(error) == expected
    assert cycle.is_transient(error) is (expected == "REVERSIBLE")
    assert cycle.is_integrity(error) is (expected == "INTEGRITY")


# --- REVERSIBLE: fourteen days, never a lasting stop, escalating, recovering by itself -----------------------------------------------


def test_a_reversible_condition_for_fourteen_days_is_retried_capped_escalates_and_ends_by_itself(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    history, t_end = _run(kw, calls, OSError(errno.EBUSY, "resource busy"))
    outcomes = {s["outcome"] for _t, s in history}
    assert outcomes <= {"TRANSIENT_FAILED", "BACKOFF"}, outcomes                 # never BLOCKED_FAILURES, whatever the age
    # the retry frequency has a cap: after the first day, no more than 6 real attempts in any 24 hours (back-off cap 4 h)
    tried = [t for t, s in history if s["outcome"] == "TRANSIENT_FAILED"]
    assert len(tried) == calls["n"] and calls["n"] <= 4 + 6 * 14 + 2
    for day in range(1, 14):
        window = [t for t in tried if T0 + timedelta(days=day) <= t < T0 + timedelta(days=day + 1)]
        assert 5 <= len(window) <= 6, (day, len(window))
    gaps = [(b - a) for a, b in zip(tried, tried[1:])]
    assert gaps[:4] == [timedelta(minutes=m) for m in (15, 30, 60, 120)] and max(gaps) == timedelta(hours=4)
    # the escalation grows with the age and names the count, the first and the last error
    by_age = {}
    for t, s in history:
        ep = s["episode"]
        assert ep["degraded_since"] == "2026-12-22T03:00:00Z" and ep["first_error"].startswith("OSError")
        age = (t - T0).total_seconds() / 3600
        assert abs(ep["age_hours"] - age) < 0.01
        by_age.setdefault(ep["level"], []).append(age)
        if ep["level"]:
            assert s["attention"] and "CYCLE_DEGRADED" in s["attention"][0] and "first error: OSError" in s["attention"][0]
            assert f"failing for {age:.1f} h" in s["attention"][0] and "no person needed" in s["attention"][0]
        else:
            assert s["attention"] == []
    assert max(by_age[None]) < 3 <= min(by_age["NOTICE"]) and max(by_age["NOTICE"]) < 24 <= min(by_age["WARNING"])
    assert max(by_age["WARNING"]) < 72 <= min(by_age["CRITICAL"])
    last = history[-1][1]
    assert last["episode"]["count"] == calls["n"] and last["episode"]["attempts"] == {"REVERSIBLE": calls["n"]}
    assert last["transient_failures"] == calls["n"] and last["consecutive_failures"] == 0
    log = [json.loads(x) for x in (kw["status_dir"] / cycle.LOG).read_text(encoding="utf-8").splitlines()]
    assert log[-1]["episode_level"] == "CRITICAL" and log[-1]["episode_age_hours"] > 330 and len(log) == len(history)
    # the condition passes: the first cycle that gets through ends the episode; nobody reset anything
    calls["raise"] = None
    t = max(t_end, datetime.fromisoformat(last["retry_after"].replace("Z", "+00:00")) + timedelta(minutes=1))
    ok = cycle.run_cycle(**kw, clock=lambda: t)
    assert ok["outcome"] == "OK" and ok["episode"] is None and ok["attention"] == [] and ok["transient_failures"] == 0
    assert "reset" not in ok and ok["last_episode"]["duration_hours"] > 330 and ok["last_episode"]["ended_by"] == "the next success"
    assert ok["last_episode"]["attempts"] == {"REVERSIBLE": calls["n"] - 1}
    log = [json.loads(x) for x in (kw["status_dir"] / cycle.LOG).read_text(encoding="utf-8").splitlines()]
    assert log[-1]["episode_ended_after_hours"] > 330 and "episode_level" not in log[-1]
    assert cycle.run_cycle(**kw, clock=lambda: t + STEP, state_prefix="x")["outcome"] == "OK"     # and it stays healthy


def test_a_verification_that_fails_for_a_reversible_reason_is_retried_not_a_crash(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    box = {"error": OSError(errno.EIO, "disk i/o"), "n": 0}

    def verify_state(store_, state):
        box["n"] += 1
        if box["error"]:
            raise box["error"]
        return {"ok": True, "outcome": "PASS"}

    t = T0
    first = cycle.run_cycle(**kw, clock=lambda: t, verify_state=verify_state)           # formerly: a non-transient error here escaped
    assert first["outcome"] == "TRANSIENT_FAILED" and first["steps"]["verify"]["class"] == "REVERSIBLE"
    assert first["episode"]["step"] == "verify" and first["episode"]["class"] == "REVERSIBLE"
    box["error"] = ValueError("nobody knows")
    t += timedelta(hours=1)
    second = cycle.run_cycle(**kw, clock=lambda: t, state_prefix="y", verify_state=verify_state)
    assert second["outcome"] == "UNKNOWN_FAILED" and second["episode"]["class"] == "UNKNOWN"   # the class only rises within an episode
    box["error"] = None
    t += timedelta(hours=7)
    assert cycle.run_cycle(**kw, clock=lambda: t, state_prefix="z", verify_state=verify_state)["outcome"] == "OK"


# --- the block of the old rule dissolves by itself; an integrity block does not ------------------------------------------------------


def _legacy_status(kw, *, blocker, transient=24, consecutive=0):
    d = kw["status_dir"]
    d.mkdir(parents=True, exist_ok=True)
    (d / cycle.STATUS).write_text(json.dumps({"at": "2026-12-20T05:00:00Z", "outcome": "BLOCKED_FAILURES", "blocker": blocker,
                                               "transient_failures": transient, "consecutive_failures": consecutive,
                                               "retry_after": None, "steps": {}}), encoding="utf-8")


def test_a_block_from_the_earlier_transient_rule_dissolves_without_a_person(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    _legacy_status(kw, blocker="24 transient failures in a row (the condition does not pass); last: OSError: [Errno 16] busy")
    out = cycle.run_cycle(**kw, clock=lambda: T0)
    assert out["outcome"] == "OK" and out["steps"]["dissolved_block"]["was"].startswith("24 transient failures")
    assert out["transient_failures"] == 0 and out["last_episode"]["first_error_class"] == "legacy"
    # and while the cause still persists it retries on the capped back-off instead of staying blocked
    store, kw, calls = _cycle_world(tmp_path / "again")
    _legacy_status(kw, blocker="24 transient failures in a row (the condition does not pass); last: OSError: busy")
    calls["raise"] = OSError(errno.EBUSY, "busy")
    first = cycle.run_cycle(**kw, clock=lambda: T0)
    assert first["outcome"] == "TRANSIENT_FAILED" and first["episode"]["degraded_since"] == "2026-12-20T05:00:00Z"
    assert datetime.fromisoformat(first["retry_after"].replace("Z", "+00:00")) - T0 == timedelta(hours=4)      # the cap, not a restart at 15 min
    assert first["attention"] and first["episode"]["level"] == "WARNING"


def test_a_block_from_an_integrity_failure_does_not_dissolve_and_a_person_still_resets_it(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    _legacy_status(kw, blocker="3 intakes failed in a row; last: RuntimeError: the ledger prefix changed", transient=0, consecutive=3)
    t = T0
    for _ in range(14 * 96):                                       # fourteen days at the task's rhythm: not one attempt
        out = cycle.run_cycle(**kw, clock=lambda: t)
        assert out["outcome"] == "BLOCKED_FAILURES"
        t += STEP
    assert calls["n"] == 0
    cycle.reset(kw["status_dir"], by="test operator", reason="cause fixed")
    assert cycle.run_cycle(**kw, clock=lambda: t)["outcome"] == "OK"


# --- INTEGRITY: still stops reliably, and says what ----------------------------------------------------------------------------------


def test_an_integrity_failure_stops_after_the_third_names_the_error_and_waits_for_a_person(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    history, t_end = _run(kw, calls, LedgerChanged("processing.jsonl: block 7 changed after it was processed"), days=14)
    assert [s["outcome"] for _t, s in history[:4]] == ["FAILED", "FAILED", "BLOCKED_FAILURES", "BLOCKED_FAILURES"]
    assert {s["outcome"] for _t, s in history[2:]} == {"BLOCKED_FAILURES"} and calls["n"] == 3     # nothing is tried for 14 days
    blocked = history[-1][1]
    assert blocked["blocked_cause"] == "INTEGRITY" and "INTEGRITY: 3 failures in a row at step intake" in blocked["blocker"]
    assert "LedgerChanged" in blocked["blocker"]
    ep = blocked["episode"]
    assert ep["class"] == "INTEGRITY" and ep["level"] == "CRITICAL" and ep["attempts"] == {"INTEGRITY": 3} and ep["age_hours"] > 330
    assert "CYCLE_INTEGRITY: LedgerChanged" in blocked["attention"][0] and "a person looks" in blocked["attention"][0]
    calls["raise"] = None
    assert cycle.run_cycle(**kw, clock=lambda: t_end)["outcome"] == "BLOCKED_FAILURES"          # the cause going away is not enough
    reset = cycle.reset(kw["status_dir"], by="test operator", reason="ledger restored")
    assert reset["episode"] is None and reset["last_episode"]["ended_by"] == "reset by test operator"
    ok = cycle.run_cycle(**kw, clock=lambda: t_end + STEP)
    assert ok["outcome"] == "OK" and ok["episode"] is None


def test_reversible_failures_in_between_do_not_wipe_out_integrity_failures(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    t = T0
    calls["raise"] = WorkIndexError("the index's head is not the state frozen in this store")
    assert cycle.run_cycle(**kw, clock=lambda: t)["outcome"] == "FAILED"
    assert cycle.run_cycle(**kw, clock=lambda: t)["outcome"] == "FAILED"
    calls["raise"] = OSError(errno.EBUSY, "busy")                  # a share hiccup between two integrity failures
    assert cycle.run_cycle(**kw, clock=lambda: t)["outcome"] == "TRANSIENT_FAILED"
    t += timedelta(hours=1)
    calls["raise"] = WorkIndexError("the index's head is not the state frozen in this store")
    third = cycle.run_cycle(**kw, clock=lambda: t)
    assert third["outcome"] == "BLOCKED_FAILURES" and third["episode"]["class"] == "INTEGRITY"
    assert third["episode"]["attempts"] == {"INTEGRITY": 3, "REVERSIBLE": 1}


# --- UNKNOWN: escalated at once, slow, never a lasting stop ------------------------------------------------------------------------


def test_an_unknown_error_for_fourteen_days_is_escalated_slow_and_never_a_lasting_stop(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    history, t_end = _run(kw, calls, RuntimeError("something nobody has seen"))
    assert {s["outcome"] for _t, s in history} <= {"UNKNOWN_FAILED", "BACKOFF"}            # never BLOCKED_FAILURES, never FAILED at full rate
    tried = [t for t, s in history if s["outcome"] == "UNKNOWN_FAILED"]
    gaps = [b - a for a, b in zip(tried, tried[1:])]
    assert gaps[:4] == [timedelta(minutes=m) for m in (60, 120, 240, 360)] and max(gaps) == timedelta(hours=6) and min(gaps) == timedelta(hours=1)
    assert calls["n"] == len(tried) <= 4 + 4 * 14 + 2                  # full rate would be 14 * 96 = 1344 attempts
    first = history[0][1]
    assert first["episode"]["level"] == "WARNING" and "CYCLE_UNKNOWN_ERROR" in first["attention"][0]      # escalated from the first failure
    assert [s["episode"]["level"] for t, s in history if (t - T0) >= timedelta(hours=24)][0] == "CRITICAL"
    assert history[-1][1]["episode"]["attempts"] == {"UNKNOWN": calls["n"]} and history[-1][1]["unknown_failures"] == calls["n"]
    calls["raise"] = None
    t = datetime.fromisoformat(history[-1][1]["retry_after"].replace("Z", "+00:00"))
    ok = cycle.run_cycle(**kw, clock=lambda: t)
    assert ok["outcome"] == "OK" and ok["episode"] is None and ok["unknown_failures"] == 0 and ok["last_episode"]["duration_hours"] > 330


def test_an_integrity_looking_message_on_an_unknown_class_counts_as_integrity_and_a_plain_one_does_not(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    calls["raise"] = ValueError("the unit's digest does not match the ledger row")
    assert cycle.run_cycle(**kw, clock=lambda: T0)["outcome"] == "FAILED"
    store, kw, calls = _cycle_world(tmp_path / "plain")
    calls["raise"] = ValueError("could not convert string to float")
    assert cycle.run_cycle(**kw, clock=lambda: T0)["outcome"] == "UNKNOWN_FAILED"


# --- a held lock is aged and shown too ------------------------------------------------------------------------------------------------


def test_a_held_lock_is_an_episode_with_an_age_and_ends_when_the_lock_is_free(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    t = T0
    with Store(store.root).writer("a live writer"):
        for _ in range(4 * 4 + 1):                                  # four hours of 15-minute cycles
            out = cycle.run_cycle(**kw, clock=lambda: t)
            assert out["outcome"] == "BLOCKED_LOCK" and out["episode"]["class"] == "LOCK"
            t += STEP
    assert out["episode"]["level"] == "NOTICE" and "CYCLE_LOCK_HELD" in out["attention"][0] and calls["n"] == 0
    ok = cycle.run_cycle(**kw, clock=lambda: t)
    assert ok["outcome"] == "OK" and ok["episode"] is None and 4 <= ok["last_episode"]["duration_hours"] <= 4.5
