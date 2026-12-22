"""CPD-0068, several intakes in one workspace: an earlier intake that waits for its finalization while the next one runs (offline, virtual time).

The review of the lifecycle found that "an earlier intake no longer blocks the next start" was only half built. Shown here, with the real
controller, worker, ledger, spool and local units of ``test_local_first_scenarios`` (the share goes away and returns on a virtual clock) and the
operator tool's tick:

* the pending bounds cover the **whole workspace** under ``local_first`` -- an earlier intake's single-copy packs of outlets the running intake
  does not have stop its requests at 72 h (and dual-copy ones at 336 h); without ``local_first`` nothing changes (review #1);
* the **local close-out**: at the first tick after the acquisition ended -- share away or not -- the intake's open packs are sealed and handed over, its
  unfinished runs closed, its units published (local ones included), and only then does it let a next intake start; its finalization waits while
  another intake runs or has not closed out, and then PASSes (#2, #3);
* a controller past its deadline that cannot take the ledger-writer lock records the end of the acquisition and switches off (#4);
* a running controller serves the units of a closed-out intake that cannot take the lock itself (#4);
* a foreign or broken spool record is reported, never raised by the drain (#5);
* one classification per decision point, a spool without records costs nothing per pack, a spool that cannot be resolved forgets the dual-copy
  answers (#6, #11);
* the worker-ensure records survive the tick that wrote them (#10); a finalized intake whose disarm was not clean never switches off a newer intake (#15).
"""

from __future__ import annotations

import dataclasses
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from coprepan import acquisition, core_pipeline as C, exchange as X, intake as I, intake_adaptive as IA, local_first, outage_spool, pack, preservation
from coprepan import preservation_worker as W
from coprepan import storage_roots as S
from coprepan.acquisition import RecordedExchange
from test_canary_findings import OTHER_OUTLET, OTHER_WWW, OUTLET
from test_intake import Bench as PlainBench, T0 as PLAIN_T0, site  # noqa: F401 - `site` is a fixture
from test_intake_operator import PLAN_PATH, git, states, tool, world  # noqa: F401 - `world` is a fixture
from test_intake_interleaved import PAGE, sites  # noqa: F401 - the fixture of the controller bench
from test_local_first_lifecycle import dual_is, other_process, policy, put_packs, tick_world  # noqa: F401 - `other_process` is a fixture
from test_local_first_scenarios import (DOWN_FOR_EVER, INTAKE, LF, acquisition_unfinished, arm_for_tick, during, finalized_pass, make, minutes)  # noqa: F401
from test_quarter_intake import Killed

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def age_packs(s, hours):
    """Seal every pack of the workspace ``hours`` before the virtual now (the ages the bounds read)."""
    at = (s.b.clock.now - timedelta(hours=hours)).timestamp()
    for path in s.workspace.packs.glob("*.warc.gz"):
        os.utime(path, (at, at))


def write_intake(runtime, name, **fields):
    """Another intake's state file in the runtime workspace (as ``other_intake_running`` and the finalization gate read it)."""
    directory = Path(runtime) / "intake" / name
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "state.json").write_text(json.dumps({"status": "FINALIZING", "finalized": None, **fields}), encoding="utf-8")


CLEAN = {"at": "t", "clean": True, "problems": []}
CLOSED_OUT = {"at": "t", "runs_closed": 0, "packs_sealed": 0}


# --- #1: the bounds cover the whole workspace --------------------------------------------------------------------------------------


@pytest.mark.parametrize("dual, age, expected", [(False, 100, "the oldest pending pack was sealed"), (False, 10, None),
                                                 (True, 100, None), (True, 340, "the oldest dual-copy pending pack was sealed")])
def test_the_pending_packs_of_another_intake_are_counted_by_the_bounds_of_a_controller_that_has_none_of_their_outlets(make, dual, age, expected):
    s = make(share_down=DOWN_FOR_EVER, dual=dual, cycles=2)
    s.run()
    s.step()                                                                              # the worker's held spooling: the second copy of each pack
    pending = s.pending()
    assert pending
    age_packs(s, age)
    state = {}
    waiting = I._worker_pass(s.env, state, ["xx_not_in_the_packs"])                       # a controller whose outlets are not the pending packs'
    assert waiting == set() and s.env.foreign_pending == set(pending)                      # nothing of it to catch up -- but all of it known
    refusal = I.pending_refusal(s.env, sorted(waiting), s.b.clock.now)
    assert (refusal is None) if expected is None else (expected in refusal)
    s.env.resource_policy = dataclasses.replace(s.resource, local_first=None)              # without local_first: exactly what it was (own packs only)
    assert I.pending_refusal(s.env, sorted(waiting), s.b.clock.now) is None


def seed_foreign_pack(s, *, age_hours):
    """A sealed, pending pack of the other outlet of the registry -- an earlier intake's, which the plan of the running intake does not have --
    sealed ``age_hours`` before the virtual now (the file's time is what the age bound reads)."""
    at = s.b.clock.now - timedelta(hours=age_hours)
    run = C.recorded_replay_run(at, [OTHER_OUTLET], {"seed": "foreign"})
    exchange = RecordedExchange(requested_url=f"{OTHER_WWW}/seed", fetch_started_at=at, fetch_finished_at=at + timedelta(seconds=1), status=200,
                                response_headers=(("Content-Type", "text/html; charset=utf-8"),), body=PAGE.format(n=0).encode("utf-8"),
                                channel_id=f"{OTHER_OUTLET}:ch:rss_001")
    got = C.acquire_recorded(s.workspace, s.env.registry, run, OTHER_OUTLET, [exchange])
    acquisition.close_run(s.workspace.root, run, finished_at=at, status="COMPLETED", counts={}, pack_ids=[], errors=[])
    identifier, = got["open_pack_ids"]
    C._seal_and_mark_pending(s.workspace, identifier, at)
    sealed = s.workspace.packs / f"{identifier}.warc.gz"
    os.utime(sealed, (at.timestamp(), at.timestamp()))
    return identifier


def only_one_outlet(s):
    """The running intake has one outlet; the other outlet's packs are 'another intake's'."""
    s.b.plan = {**s.b.plan, "outlets": [o for o in s.b.plan["outlets"] if o["outlet_id"] == OUTLET]}
    assert len(s.plan["outlets"]) == 1


def hand_over(s, identifier):
    """What an earlier /6 intake's controller did with the pack: an inbox entry of the worker (the worker preserves it whatever the outlet)."""
    manifest = pack.verify_sealed(s.workspace.packs, identifier)
    assert W.handover(s.workspace, identifier, manifest, now=s.b.clock.now) == "written"


@pytest.mark.parametrize("with_local_first", [True, False])
def test_a_controller_holds_its_requests_for_the_handed_over_single_copy_packs_of_an_earlier_intake_and_not_without_local_first(make, with_local_first):
    s = make(share_down=DOWN_FOR_EVER, dual=False, cycles=2, local=() if with_local_first else None)
    only_one_outlet(s)
    foreign = seed_foreign_pack(s, age_hours=100)                                           # an earlier intake's single-copy pack, 100 h old ...
    hand_over(s, foreign)                                                                   # ... handed over to the worker (second review #1)
    state = s.run()
    if with_local_first:
        assert state["cycle"] == 0 and state["run_ids"] == []                               # not one request: the 72 h bound of the foreign pack holds it
        assert "the oldest pending pack was sealed" in state["held_because"] and "no request" in s.log()
        assert state["local_copies_workspace"] == {"dual_copy": 0, "single_copy": 1} and state["local_copies"]["single_copy"] == 0
        assert s.env.foreign_pending == {foreign} and s.env.foreign_unmanaged == set() and "foreign_unmanaged_pending" not in state
    else:                                                                                   # the same intake without a local_first section: as before
        assert state["cycle"] == 2 and len(state["run_ids"]) == 2 and state["held_because"] is None


def test_an_old_single_copy_pack_nobody_handed_over_neither_refuses_nor_holds_and_is_reported_as_a_risk(make):
    """A deferred qualification pack (CPD-0036): preserved by hand on a weekday, never handed to the worker. Nothing of the intake can preserve it, so a
    bound on it could only hold acquisition for good -- it is a reported risk, never a bound (second review #1)."""
    s = make(share_down=DOWN_FOR_EVER, dual=False, cycles=2)
    only_one_outlet(s)
    foreign = seed_foreign_pack(s, age_hours=100)
    state = s.run()
    assert state["cycle"] == 2 and len(state["run_ids"]) == 2 and state["held_because"] is None      # the controller is not held
    assert s.env.foreign_pending == set() and s.env.foreign_unmanaged == {foreign}
    risk = state["foreign_unmanaged_pending"]
    assert risk["packs"] == 1 and risk["oldest_sealed"] == I.format_instant(datetime.fromtimestamp((s.workspace.packs / f"{foreign}.warc.gz").stat().st_mtime, timezone.utc))
    assert I.status_line(state, s.b.clock.now)["foreign_unmanaged_pending"] == risk
    assert foreign in s.pending()                                                            # still pending, and nobody took it


def test_with_no_worker_alive_and_the_share_up_the_inline_catch_up_preserves_the_handed_over_foreign_pack_and_the_hold_lifts(make):
    """No livelock (second review #1): a handed-over foreign pack over the bound holds the controller; with no worker alive the inline catch-up
    takes it within the hourly budget, the bound lifts and the intake asks on. A foreign pack nobody handed over is left alone."""
    s = make(share_down=lambda at: False, worker=False, dual=False, cycles=2)
    only_one_outlet(s)
    handed = seed_foreign_pack(s, age_hours=100)
    left_alone = seed_foreign_pack(s, age_hours=130)
    hand_over(s, handed)
    state = s.run()
    assert state["cycle"] == 2 and len(state["run_ids"]) == 2 and state["held_because"] is None      # held at first, lifted by the catch-up: no stall
    assert "no request" not in s.log()                                                       # the hold lifted within the same pass: not one logged stall
    assert handed not in s.pending() and left_alone in s.pending()                           # exactly the handed-over one was preserved
    assert all(preservation.verify_master(s.root, area, handed) for area in W.AREAS)           # a verified master on the share
    assert s.env.foreign_pending == set() and s.env.foreign_unmanaged == {left_alone}
    assert state["foreign_unmanaged_pending"]["packs"] == 1
    assert state["worker_pass"]["route"] in ("inline", "no_worker")


# --- #2, #3: the local close-out ------------------------------------------------------------------------------------------------------


def killed_in_the_second_cycle(s):
    s.env.still_permitted = lambda: (_ for _ in ()).throw(Killed()) if s.b.clock.now >= minutes(25) else None
    with pytest.raises(Killed):
        s.run()
    s.env.still_permitted = None
    assert I.read_state(s.state_dir)["status"] == I.RUNNING and acquisition_unfinished(s)


def open_packs(s):
    return [p.name for p in s.workspace.packs.glob("*.warc.gz.open") if p.stat().st_size]


def test_the_close_out_seals_closes_the_runs_and_publishes_local_units_without_the_share_and_a_later_call_adds_what_became_possible(make):
    s = make(share_down=during((0, 120)), cycles=3)
    killed_in_the_second_cycle(s)
    s.to(70)                                                                                # past the deadline of 60 minutes; the share is still away
    assert I.mark_acquisition_ended(s.state_dir, s.b.clock.now) is True and I.read_state(s.state_dir)["status"] == I.FINALIZING
    s.step()                                                                               # the worker's held spooling gives the packs their second copy
    before_open = open_packs(s)
    refuse = lambda: (_ for _ in ()).throw(AssertionError("the share was contacted by the close-out"))  # noqa: E731
    s.env.preservation_root = s.env.read_root = refuse
    done = I.close_out(s.plan, s.state_dir, s.env)
    state = I.read_state(s.state_dir)
    assert before_open and done["first"] is True and done["runs_closed"] >= 1 and done["packs_sealed"] == len(before_open)       # an open pack with content was sealed
    core = lambda held: {key: held[key] for key in ("at", "runs_closed", "packs_sealed")}      # noqa: E731 - the rest is the publication's throttle (second review #3)
    assert core(state["closed_out"]) == {"at": state["closed_out"]["at"], "runs_closed": done["runs_closed"], "packs_sealed": done["packs_sealed"]}
    assert state["closed_out"]["published_at"] and set(state["closed_out"]["publish_signal"]) == {"receipts", "applied", "spooled"}
    assert not acquisition_unfinished(s) and open_packs(s) == []                            # nothing of the intake open, no run unfinished
    runs = state["run_ids"]
    regular, local = s.units()
    assert regular == [] and 1 <= len(local) < len(runs) >= 2                               # the runs whose packs had their second copy are delivered, share away
    assert {X.read_local_unit(p)["raw_basis"] for p in local} == {"LOCAL_VERIFIED"} and not s.preserved_rows()
    blob = {p.name: p.read_bytes() for p in local}
    # the run that was cut short: its pack was sealed only now and has no second copy yet; the worker spools it, and the next call delivers it
    again = I.close_out(s.plan, s.state_dir, s.env)
    assert again["first"] is False and again["runs_closed"] == 0 and len(s.units()[1]) == len(local)         # (the retry interval has not passed)
    assert again["publish_skipped"] is True                                                 # nothing changed in the worker's directory or the spool: no replay of the ledger
    s.step()
    s.wait(IA.LOCAL_UNIT_RETRY_SECONDS + 1)
    later = I.close_out(s.plan, s.state_dir, s.env)                                         # repeated every tick: what became possible is added, nothing twice
    assert later["first"] is False and later["packs_sealed"] == 0 and len(s.units()[1]) == len(runs)
    assert all((p.name in blob and p.read_bytes() == blob[p.name]) or p.name not in blob for p in s.units()[1])
    assert core(I.read_state(s.state_dir)["closed_out"]) == core(state["closed_out"]) and not s.preserved_rows()
    assert I.lifecycle(I.read_state(s.state_dir))["acquisition"]["closed_out_at"] == state["closed_out"]["at"]


def test_the_close_out_refuses_a_running_intake_and_waits_for_the_ledger_writer(make, other_process):
    s = make(share_down=DOWN_FOR_EVER, cycles=2)
    s.start()
    with pytest.raises(I.IntakeStopped, match="acquisition has not ended"):
        I.close_out(s.plan, s.state_dir, s.env)
    state = I.read_state(s.state_dir)
    state["status"] = I.FINALIZING
    I.write_state(s.state_dir, state)
    holder = other_process(s.workspace.root / "intake")
    with pytest.raises(I.LedgerWriterBusy):
        I.close_out(s.plan, s.state_dir, s.env)
    assert "closed_out" not in I.read_state(s.state_dir)
    holder.stdin.close()
    holder.wait(timeout=30)
    assert I.close_out(s.plan, s.state_dir, s.env)["first"] is True


def test_the_tick_closes_an_intake_out_with_the_share_away_and_only_then_may_a_next_intake_start(make, world, monkeypatch):  # noqa: F811
    s = make(share_down=during((0, 120)))
    s.run()
    s.step()
    assert I.read_state(s.state_dir)["status"] == I.FINALIZING and s.pending()
    arguments, loader = arm_for_tick(world, s)
    runtime = s.workspace.root
    assert tool.other_intake_running(runtime, waiting_may_stand=True)                      # not yet disarmed, not closed out: it blocks a start
    removed = []
    assert tool.command_tick(arguments, world.work, world.run, unregister=removed.append, loader=loader,
                             ensure=lambda repository, intake_id: {"action": "alive"}) == 0
    state = I.read_state(s.state_dir)
    assert state["closed_out"] and state["disarmed"]["clean"] is True and state["finalized"] is None and removed == []
    assert s.units()[1], "the last runs of an intake whose end fell into the outage were not delivered locally"
    assert tool.other_intake_running(runtime, waiting_may_stand=True) is None               # closed out and disarmed: the next intake may start
    assert "pending" in state["finalization_waits"] or "away" in state["finalization_waits"] or "held" in state["finalization_waits"]


def test_the_finalization_waits_while_another_intake_runs_or_has_not_closed_out_and_then_passes(make, world, monkeypatch):  # noqa: F811
    s = make(share_down=during((0, 80)))
    s.run()
    s.step()
    arguments, loader = arm_for_tick(world, s)
    s.to(85)
    s.catch_up()
    s.assert_preserved_and_consistent()
    runtime = s.workspace.root
    removed = []
    tick = lambda: tool.command_tick(arguments, world.work, world.run, unregister=removed.append, loader=loader,  # noqa: E731
                                     ensure=lambda repository, intake_id: {"action": "alive"})
    write_intake(runtime, "in9-next", status="RUNNING", disarmed=None)
    assert tick() == 0
    waiting = I.read_state(s.state_dir)
    assert waiting["finalized"] is None and "in9-next is RUNNING" in waiting["finalization_waits"] and removed == []
    write_intake(runtime, "in9-next", status="FINALIZING", disarmed=CLEAN)                   # its acquisition ended, but its packs and runs are not closed
    assert tick() == 0
    assert "in9-next has not closed out" in I.read_state(s.state_dir)["finalization_waits"] and removed == []
    write_intake(runtime, "in9-next", status="FINALIZING", disarmed=CLEAN, closed_out=CLOSED_OUT)
    assert tick() == 0
    done = I.read_state(s.state_dir)
    assert done["finalized"]["verification"] == "PASS" and done["finalization_waits"] is None and removed == [INTAKE]
    assert (s.state_dir / "report" / "FINAL_REPORT.md").exists()


# --- #4: the deadline does not wait for another intake's finalizer -----------------------------------------------------------------------


def test_an_intake_past_its_deadline_that_cannot_take_the_ledger_writer_lock_records_the_end_and_switches_off(world, tmp_path, site, other_process):  # noqa: F811
    bench = PlainBench(tmp_path / "bench", site, plan=world.plan)
    bench.environment.resource_policy = policy()
    late = I.format_instant(PLAIN_T0 - timedelta(hours=1))
    arguments, loader = tick_world(world, bench, status=I.RUNNING, deadline_at_utc=late)
    other_process(bench.workspace.root / "intake")                                           # another intake's finalizer holds the lock
    removed = []
    assert tool.command_tick(arguments, world.work, world.run, unregister=removed.append, loader=loader) == 0
    state = I.read_state(bench.state_dir)
    assert state["status"] == I.FINALIZING and state["acquisition_closed"]["status"] == I.FINALIZING and state["disarmed"]["clean"] is True
    assert states(world) == {"file": "disabled", "HEAD": "disabled", "origin": "disabled"}   # the switch is off although the controller never ran
    assert state["finalization_waits"] == "another intake's controller is the ledger writer" and removed == []
    assert "closed_out" not in state                                                          # the close-out needs the lock too: it waits for it


def test_an_intake_before_its_deadline_that_cannot_take_the_lock_stays_running_and_armed(world, tmp_path, site, other_process):  # noqa: F811
    bench = PlainBench(tmp_path / "bench", site, plan=world.plan)
    bench.environment.resource_policy = policy()
    arguments, loader = tick_world(world, bench, status=I.RUNNING)
    other_process(bench.workspace.root / "intake")
    assert tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader) == 0
    assert I.read_state(bench.state_dir)["status"] == I.RUNNING and states(world)["file"] == "enabled"
    assert I.mark_acquisition_ended(bench.state_dir, PLAIN_T0) is False                      # the deadline is four hours away: nothing is recorded


def test_a_running_controller_serves_the_units_of_a_closed_out_intake_that_cannot_take_the_lock(make, other_process):
    s = make(share_down=during((0, 90)), cycles=2)
    s.run()
    s.step()
    s.wait(IA.LOCAL_UNIT_RETRY_SECONDS + 1)
    state = I.read_state(s.state_dir)
    state["closed_out"], state["disarmed"] = dict(CLOSED_OUT), dict(CLEAN)
    held = IA.adaptive_state(state)
    assert held["unpublished"]
    for path in s.units()[1]:                                                               # the units the intake's own tick has not yet written
        path.unlink()
    held["local_unit_retry_at"] = {}
    I.write_state(s.state_dir, state)
    running = s.workspace.root / "intake" / "in9-running"                                    # "another intake's" state directory: its controller is calling
    running.mkdir()
    served = I.serve_closed_intakes(s.env, running, force=True)
    assert set(served) == {INTAKE} and len(s.units()[1]) == len(state["run_ids"]) and not s.preserved_rows()
    after = I.read_state(s.state_dir)
    assert after["adaptive"]["units_local_published"] >= len(state["run_ids"]) and after["closed_out"] == CLOSED_OUT
    assert (running / "controller.log").exists() and "published" in (running / "controller.log").read_text(encoding="utf-8")
    assert I.serve_closed_intakes(s.env, running) == {}                                      # throttled: it looked a moment ago
    # not served: another process holds that intake's state lock (its own tick), a running / unclosed / unclean / finalized intake
    for path in s.units()[1]:
        path.unlink()
    held = IA.adaptive_state(after)
    held["local_unit_retry_at"] = {}
    I.write_state(s.state_dir, after)
    holder = other_process(s.state_dir)
    assert I.serve_closed_intakes(s.env, running, force=True) == {} and s.units()[1] == []
    holder.stdin.close()
    holder.wait(timeout=30)
    for change in ({"status": I.RUNNING}, {"closed_out": None}, {"disarmed": {"at": "t", "clean": False, "problems": ["x"]}},
                   {"finalized": {"at": "t", "outcome": "COMPLETED", "verification": "PASS"}}):
        changed = {**after, **change}
        I.write_state(s.state_dir, changed)
        assert I.serve_closed_intakes(s.env, running, force=True) == {} and s.units()[1] == [], change
    I.write_state(s.state_dir, after)
    assert I.serve_closed_intakes(dataclasses.replace(s.env, resource_policy=dataclasses.replace(s.resource, local_first=None)), running, force=True) == {}   # not without local_first
    assert set(I.serve_closed_intakes(s.env, running, force=True)) == {INTAKE}


# --- #5: a spool record the drain cannot read is reported, not raised -------------------------------------------------------------------


@pytest.mark.parametrize("text, what", [(json.dumps({"schema": "somebody/else/v1", "object_id": "x"}), "PreservationError"), ("{ not json", "JSONDecodeError")])
def test_a_foreign_or_broken_spool_record_is_reported_by_the_release_and_never_raised_by_the_drain(make, text, what):
    s = make(share_down=lambda at: False, cycles=2)
    s.run()
    s.catch_up()
    (s.spool / "state" / "pending").mkdir(parents=True, exist_ok=True)
    # a stray record of no pack of the workspace is never read (only record names are listed) and stays untouched
    stray = s.spool / "state" / "pending" / "raw--stray.json"
    stray.write_text(text, encoding="utf-8")
    assert I.release_preserved_spool(s.env) == {"released": 0, "kept_pending": 1, "stopped": None}
    # the same bytes under the name of a preserved pack are read when the release wants that pack: reported, never raised
    preserved = sorted(p.name[: -len(".warc.gz")] for p in s.env.workspace.packs.glob("*.warc.gz"))[0]
    (s.spool / "state" / "pending" / f"raw--{preserved}.json").write_text(text, encoding="utf-8")
    report = I.release_preserved_spool(s.env)
    assert report["released"] == 0 and what in report["stopped"]
    assert s.drain() == 0                                                                    # the drain goes on: the finalization is not stopped for good
    assert what in I.read_state(s.state_dir)["spool_release"]["stopped"]
    assert stray.read_text(encoding="utf-8") == text


# --- #6, #11: one classification, no per-pack cost without records, no dual answer without a spool ---------------------------------------


def test_one_decision_point_classifies_once_and_a_dual_answer_does_not_outlive_the_spool(tmp_path, site, monkeypatch):  # noqa: F811
    bench = PlainBench(tmp_path, site)
    env = bench.environment
    env.resource_policy = policy()
    env.spool_root = lambda: bench.spool
    put_packs(bench.workspace, ["d1", "d2", "s1"], age_hours=100, now=bench.clock.now)
    calls = []
    real = local_first.split
    monkeypatch.setattr(local_first, "split", lambda workspace, spool, ids: calls.append(list(ids)) or ([i for i in ids if i.startswith("d")], [i for i in ids if i.startswith("s")]))
    state = {}
    classified = I._note_local_copies(env, state, ["d1", "d2", "s1"], bench.clock.now)
    assert len(calls) == 1 and state["preservation_risk"]
    assert I.pending_refusal(env, ["d1", "d2", "s1"], bench.clock.now, classified=classified) is not None and len(calls) == 1      # the single 100 h pack stops
    assert I.pending_risk(env, ["d1", "d2", "s1"], bench.clock.now, classified=classified) and len(calls) == 1
    assert set(env.dual_seen) == {"d1", "d2"}
    env.spool_root = lambda: (_ for _ in ()).throw(S.StorageRootUnreachable("SPOOL: gone"))
    assert I.classify_pending(env, ["d1", "d2", "s1"], bench.clock.now) == ([], ["d1", "d2", "s1"], None) and env.dual_seen == {}      # forgotten
    floors = {"RUNTIME": 0, "SPOOL": 1 << 60, "BACKUP": 0}
    env.resource_policy = dataclasses.replace(env.resource_policy, free_space_floor_bytes=floors)
    assert not I.pending_refusal(env, ["d1", "d2"], bench.clock.now) or not I.pending_refusal(env, ["d1", "d2"], bench.clock.now).startswith("SPOOL:")   # no dual pack: no spool floor
    monkeypatch.setattr(local_first, "split", real)


def test_split_is_cheap_a_spool_without_records_a_shared_volume_and_a_pack_without_its_two_record_names_cost_no_read(tmp_path, monkeypatch):
    from coprepan import core_pipeline

    workspace, spool = core_pipeline.Workspace(tmp_path / "ws"), tmp_path / "spool"
    workspace.packs.mkdir(parents=True)
    spool.mkdir()
    ids = [f"p{n}" for n in range(50)]
    seen = {"copy": [], "volumes": 0}
    monkeypatch.setattr(local_first, "copy_state", lambda ws, sp, identifier, **kw: seen["copy"].append((identifier, kw)) or {"state": local_first.DUAL})
    real_volumes = local_first.independent_volumes
    monkeypatch.setattr(local_first, "independent_volumes", lambda a, b: seen.__setitem__("volumes", seen["volumes"] + 1) or True)
    assert local_first.split(workspace, spool, ids) == ([], ids) and seen["copy"] == [] and seen["volumes"] == 0      # no state/pending: nothing is asked of anything
    assert local_first.split(workspace, None, ids) == ([], ids) and local_first.split(workspace, spool, []) == ([], [])
    pending = spool / "state" / "pending"
    pending.mkdir(parents=True)
    for identifier in ("p1", "p2"):
        for area in local_first.AREAS:
            (pending / outage_spool.record_name(area, identifier)).write_text("{}", encoding="utf-8")
    (pending / "raw--p3.json").write_text("{}", encoding="utf-8")                              # only one of the two objects: no second copy
    (pending / "p4.json").write_text("{}", encoding="utf-8")                                   # the older naming: left to copy_state
    dual, single = local_first.split(workspace, spool, ids)
    assert dual == ["p1", "p2", "p4"] and len(single) == 47 and seen["volumes"] == 1             # the volume check once, for fifty packs
    assert [i for i, _ in seen["copy"]] == ["p1", "p2", "p4"] and all(kw == {"volumes_checked": True} for _, kw in seen["copy"])
    monkeypatch.setattr(local_first, "independent_volumes", lambda a, b: False)
    assert local_first.split(workspace, spool, ids) == ([], ids) and len(seen["copy"]) == 3     # a spool on the runtime's volume: all single, no read
    monkeypatch.setattr(local_first, "independent_volumes", real_volumes)


def test_copy_state_with_volumes_checked_does_not_stat_the_volumes_again(tmp_path, monkeypatch):
    from coprepan import core_pipeline

    workspace = core_pipeline.Workspace(tmp_path / "ws")
    monkeypatch.setattr(local_first, "independent_volumes", lambda a, b: (_ for _ in ()).throw(AssertionError("the volumes were looked at again")))
    assert local_first.copy_state(workspace, tmp_path / "spool", "p1", volumes_checked=True)["why"].startswith("the sealed pack")      # on to the seal record, not the volumes
    with pytest.raises(AssertionError):
        local_first.copy_state(workspace, tmp_path / "spool", "p1")


# --- #10: the worker-ensure records survive the tick that wrote them ---------------------------------------------------------------------


def test_the_worker_ensure_records_survive_the_tick_that_wrote_them(world, tmp_path, site, monkeypatch):  # noqa: F811
    bench = PlainBench(tmp_path / "bench", site, plan=world.plan)
    from coprepan.canonical import record_json

    (world.work / PLAN_PATH).write_bytes(record_json({**world.plan, "controller": I.CONTROLLER_6}))
    arguments, loader = tick_world(world, bench, status=I.STOPPED)                           # the first tick after the end writes ``acquisition_closed`` too
    monkeypatch.setattr(tool, "backup_running", lambda roles: "the preservation backup is running")
    assert tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader,
                             ensure=lambda repository, intake_id: {"action": "started", "pid": 4711}) == 0
    state = I.read_state(bench.state_dir)
    assert state["acquisition_closed"]["status"] == I.STOPPED and state["finalization_waits"] == "the preservation backup is running"
    assert state["worker_ensure"]["action"] == "started" and [r["pid"] for r in state["worker_restarts"]] == [4711]       # one tick: not lost


# --- #15: a finalized intake whose disarm was not clean never switches off a newer intake -----------------------------------------------


def test_an_old_task_does_not_switch_off_a_newer_running_intake_and_the_skip_is_on_record(world, tmp_path, site, monkeypatch):  # noqa: F811
    bench = PlainBench(tmp_path / "bench", site, plan=world.plan)
    finalized = {"at": "t", "outcome": "COMPLETED", "verification": "PASS"}
    unclean = {"at": "t", "clean": False, "problems": ["the push was refused"]}
    arguments, loader = tick_world(world, bench, status=I.COMPLETED, finalized=finalized, disarmed=unclean)
    report = bench.state_dir / "report"
    report.mkdir()
    (report / "FINAL_REPORT.md").write_text("done\n", encoding="utf-8")
    calls = []
    real = tool.disarm
    monkeypatch.setattr(tool, "disarm", lambda *a: calls.append(a) or real(*a))
    write_intake(bench.workspace.root, "in2-newer", status="RUNNING", disarmed=None)           # armed after this one finished: the switch is its
    assert states(world)["file"] == "enabled"
    removed = []
    assert tool.command_tick(arguments, world.work, world.run, unregister=removed.append, loader=loader) == 0
    assert calls == [] and states(world)["file"] == "enabled"
    state = I.read_state(bench.state_dir)
    assert state["disarmed"]["clean"] is True and "in2-newer is RUNNING" in state["disarmed"]["skipped"] and removed == ["in1-test"]
    # without a running intake the old task disarms as ever
    write_intake(bench.workspace.root, "in2-newer", status="COMPLETED", finalized=finalized, disarmed=True)
    tick_world(world, bench, status=I.COMPLETED, finalized=finalized, disarmed=unclean)
    assert tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader) == 0
    assert len(calls) == 1 and states(world)["file"] == "disabled" and I.read_state(bench.state_dir)["disarmed"]["clean"] is True
