"""CPD-0068, the second independent review of the local-first resilience (offline; virtual time, temporary directories).

The first review's fixes (``test_local_first_coexistence``) left points open. Shown here, with the real controller, worker, ledger, spool and the
operator tool's tick:

* #2 a tick writes only the keys it owns, into a fresh read, under the intake's state lock -- another intake's controller may hold that lock and
  write the state's unit counters; a busy state skips the write and the next tick records it;
* #3 the close-out's publication replays the ledger, so after the first it runs only when the worker's directory or the spool changed for the
  intake's packs, or every ``SERVE_CLOSED_SECONDS``;
* #4 a failure in the first part of the close-out is recorded (``close_out_error``), fail-closed (the intake still blocks others), shown to the
  operator, and does not stop the drain and the finalization of the tick; the next tick closes out;
* #5 only a ``/6`` intake is closed out;
* #6 a supervisor whose child lived a stable run clears a stale give-up marker; the tick names ``gave_up`` once;
* #7 one bad (foreign, broken, incomplete) named spool record is refused by itself; the others are released and the worker does not call it the
  share's absence;
* #8 a tick without ``local_first`` does not record the end of an acquisition for a busy ledger writer (it waits as before).

(#1, the foreign pending packs that nobody handed over, is in ``test_local_first_coexistence`` and ``test_local_first_lifecycle``.)
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pytest

from coprepan import intake as I, outage_spool, preservation, preservation_worker as W
from coprepan.canonical import record_json
from test_local_first_coexistence import CLEAN, CLOSED_OUT, killed_in_the_second_cycle, open_packs, write_intake  # noqa: F401
from test_local_first_lifecycle import other_process, policy, tick_world  # noqa: F401 - `other_process` is a fixture
from test_local_first_scenarios import DOWN_FOR_EVER, INTAKE, LF, acquisition_unfinished, arm_for_tick, during, make  # noqa: F401 - `make` is a fixture
from test_local_first_spool import NOW, World
from test_intake import Bench, site  # noqa: F401 - `site` is a fixture
from test_intake_interleaved import sites  # noqa: F401 - the fixture of the controller bench
from test_intake_operator import PLAN_PATH, git, states, tool, world  # noqa: F401 - `world` is a fixture
from test_preservation_worker_supervisor import Child, SV, Virtual, run_supervisor, workspace  # noqa: F401 - `workspace` is a fixture


# --- #2: the tick's writes are merged into a fresh read, under the state lock ------------------------------------------------------------------


def test_merge_state_keeps_what_another_writer_wrote_meanwhile_and_skips_a_busy_state(tmp_path, site, other_process):  # noqa: F811
    bench = Bench(tmp_path / "bench", site)
    bench.start()
    stale = I.read_state(bench.state_dir)                                                    # what a tick read before the other controller wrote
    other = dict(stale)
    other["adaptive"] = {"units_local_published": 7}
    I.write_state(bench.state_dir, other)                                                    # another intake's controller served this state meanwhile
    assert tool.merge_state(bench.state_dir, {"finalization_waits": "the share is away"}) is True
    merged = I.read_state(bench.state_dir)
    assert merged["finalization_waits"] == "the share is away" and merged["adaptive"] == {"units_local_published": 7}      # nothing lost
    assert "adaptive" not in stale                                                           # (writing the stale copy would have lost it)
    holder = other_process(bench.state_dir)                                                   # its state lock is another process's
    assert tool.merge_state(bench.state_dir, {"finalization_waits": "something else"}) is False
    assert I.read_state(bench.state_dir)["finalization_waits"] == "the share is away"        # nothing written
    holder.stdin.close()
    holder.wait(timeout=30)
    assert tool.merge_state(bench.state_dir, {"finalization_waits": "something else"}) is True


def test_a_tick_that_meets_the_state_lock_writes_nothing_and_records_what_it_owns_at_the_next_tick(world, tmp_path, site, other_process):  # noqa: F811
    bench = Bench(tmp_path / "bench", site, plan=world.plan)
    bench.environment.resource_policy = policy()
    arguments, loader = tick_world(world, bench, status=I.FINALIZING)
    holder = other_process(bench.state_dir)
    tick = lambda: tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader,  # noqa: E731
                                     ensure=lambda repository, intake_id: {"action": "alive"})
    assert tick() == 0
    state = I.read_state(bench.state_dir)
    assert "acquisition_closed" not in state and state["disarmed"] is None                   # the write was skipped, not forced ...
    assert states(world) == {"file": "disabled", "HEAD": "disabled", "origin": "disabled"}   # ... and the switch went off regardless
    holder.stdin.close()
    holder.wait(timeout=30)
    tick()
    assert I.read_state(bench.state_dir)["acquisition_closed"]["status"] == I.FINALIZING


# --- #3: the close-out's publication is throttled ---------------------------------------------------------------------------------------


def test_the_close_outs_publication_runs_when_something_changed_or_every_few_minutes_and_not_at_every_tick(make):
    s = make(share_down=during((0, 120)), cycles=2)
    s.run()
    s.step()
    first = I.close_out(s.plan, s.state_dir, s.env)
    held = I.read_state(s.state_dir)["closed_out"]
    assert first["first"] is True and "publish_skipped" not in first and held["published_at"]
    for _ in range(3):                                                                       # three ticks in a row: nothing changed
        again = I.close_out(s.plan, s.state_dir, s.env)
        assert again["publish_skipped"] is True and again["published"] == []
    assert I.read_state(s.state_dir)["closed_out"]["published_at"] == held["published_at"]
    s.wait(I.SERVE_CLOSED_SECONDS + 1)                                                       # time passed: it looks again, whatever changed
    assert "publish_skipped" not in I.close_out(s.plan, s.state_dir, s.env)
    skipped = I.close_out(s.plan, s.state_dir, s.env)
    assert skipped["publish_skipped"] is True
    receipt = W.worker_directory(s.workspace) / W.RECEIPTS / "a-receipt-the-worker-wrote-since.json"
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text("{}", encoding="utf-8")                                               # the worker's directory changed: sooner than the interval
    assert "publish_skipped" not in I.close_out(s.plan, s.state_dir, s.env)
    receipt.unlink()


# --- #4: a failed close-out is recorded, fail-closed, visible, and does not stop the tick -------------------------------------------------


def test_a_close_out_that_fails_is_recorded_blocks_others_is_shown_and_is_retried_by_the_next_tick(make, world, monkeypatch):  # noqa: F811
    s = make(share_down=during((0, 80)))
    s.run()
    s.step()
    arguments, loader = arm_for_tick(world, s)
    removed = []
    tick = lambda: tool.command_tick(arguments, world.work, world.run, unregister=removed.append, loader=loader,  # noqa: E731
                                     ensure=lambda repository, intake_id: {"action": "alive"})
    real, calls = I.acquisition.unfinished_runs, []

    def fails_once(root):                                                                     # the close-out's call; the drain's own later ones are fine
        calls.append(root)
        if len(calls) == 1:
            raise RuntimeError("the runs cannot be listed")
        return real(root)

    monkeypatch.setattr(I.acquisition, "unfinished_runs", fails_once)
    assert tick() == 0                                                                    # not "tick failed": the tick went on to the drain
    state = I.read_state(s.state_dir)
    assert "closed_out" not in state and "the runs cannot be listed" in state["close_out_error"]["error"] and state["close_out_error"]["at"]
    assert state["finalization_waits"] and state["finalized"] is None and removed == []      # the drain ran and the finalization waits for the share
    assert "the local close-out failed" in (s.state_dir / "tick.log").read_text(encoding="utf-8")
    assert I.lifecycle(state)["acquisition"]["close_out_error"] == state["close_out_error"]
    assert I.status_line(state, s.b.clock.now)["close_out_error"] == state["close_out_error"]
    runtime = s.workspace.root
    why = tool.other_intake_running(runtime, waiting_may_stand=True)                         # fail-closed: it still blocks a next start ...
    assert why and "not closed out locally" in why and "the runs cannot be listed" in why
    assert "close-out failed: RuntimeError" in I.other_intakes_block_finalization(runtime, "in-another")      # ... and the others' finalizations
    monkeypatch.setattr(I.acquisition, "unfinished_runs", real)
    assert tick() == 0
    state = I.read_state(s.state_dir)
    assert state["closed_out"] and "close_out_error" not in state
    assert tool.other_intake_running(runtime, waiting_may_stand=True) is None


# --- #5: only a /6 intake is closed out ---------------------------------------------------------------------------------------------


def test_only_a_controller_6_intake_is_closed_out_and_an_older_one_records_nothing_and_still_blocks(make):
    s = make(share_down=during((0, 120)), cycles=3)
    killed_in_the_second_cycle(s)
    s.to(70)
    assert I.mark_acquisition_ended(s.state_dir, s.b.clock.now) is True
    state = I.read_state(s.state_dir)
    state["disarmed"] = dict(CLEAN)
    I.write_state(s.state_dir, state)
    before_open = open_packs(s)
    assert before_open
    done = I.close_out({**s.plan, "controller": I.CONTROLLER_5}, s.state_dir, s.env)
    assert done == {"first": False, "runs_closed": 0, "packs_sealed": 0, "published": []}
    assert "closed_out" not in I.read_state(s.state_dir) and open_packs(s) == before_open and acquisition_unfinished(s)      # nothing sealed, nothing closed
    assert tool.other_intake_running(s.workspace.root, waiting_may_stand=True)                # it blocks a next start as before
    assert I.close_out(s.plan, s.state_dir, s.env)["first"] is True                           # the /6 plan of the same intake is closed out


# --- #6: the supervisor clears a stale give-up marker once its child is stable; the tick names gave_up ------------------------------------


def test_a_supervisor_whose_child_lived_a_stable_run_clears_a_stale_give_up_marker_and_a_short_lived_one_does_not(workspace):  # noqa: F811
    SV.write_gave_up(workspace, "an earlier supervisor gave up")
    code, _ = run_supervisor(workspace, [Child(0, polls=0)], Virtual())                      # a child that ended at once: no stable run
    assert code == SV.EXIT_OK and SV.gave_up_path(workspace).exists()
    virtual = Virtual()
    code, _ = run_supervisor(workspace, [Child(0, polls=1)], virtual, poll_seconds=600.0, stable_seconds=600.0)       # lived 600 s
    assert code == SV.EXIT_OK and not SV.gave_up_path(workspace).exists()
    SV.write_gave_up(workspace, "again")
    virtual = Virtual()
    run_supervisor(workspace, [Child(0, polls=3)], virtual, poll_seconds=100.0, stable_seconds=250.0)       # cleared while the child still runs, not at its end
    assert not SV.gave_up_path(workspace).exists()


def test_the_tick_names_gave_up_in_its_log_once_and_keeps_it_in_the_state(world, tmp_path, site, monkeypatch):  # noqa: F811
    bench = Bench(tmp_path / "bench", site, plan=world.plan)
    (world.work / PLAN_PATH).write_bytes(record_json({**world.plan, "controller": I.CONTROLLER_6}))
    arguments, loader = tick_world(world, bench, status=I.STOPPED)
    monkeypatch.setattr(tool, "backup_running", lambda roles: "the preservation backup is running")
    gave_up = {"action": "gave_up", "detail": "the supervisor gave up on a systemic fault (8 falls in a row)"}
    for _ in range(3):
        assert tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader, ensure=lambda repository, intake_id: gave_up) == 0
    log = (bench.state_dir / "tick.log").read_text(encoding="utf-8")
    assert log.count("preservation worker:") == 1 and '"action": "gave_up"' in log          # named when it began, not every five minutes
    assert I.read_state(bench.state_dir)["worker_ensure"]["action"] == "gave_up"


# --- #7: one bad named spool record is refused by itself ----------------------------------------------------------------------------------


def bad_variants(spool: Path, area: str, identifiers):
    """Three ways a record can be unusable: foreign schema, not JSON, and a spool record without its fields."""
    directory = spool / "state" / "pending"
    schema = outage_spool.SPOOL_RECORD_SCHEMA
    texts = [json.dumps({"schema": "somebody/else/v1", "object_id": identifiers[0]}), "{ not json", json.dumps({"schema": schema, "object_id": identifiers[2]})]
    for identifier, text in zip(identifiers, texts):
        (directory / outage_spool.record_name(area, identifier)).write_text(text, encoding="utf-8")


def test_named_records_skip_and_report_the_bad_ones_when_asked_and_raise_as_before_when_not(tmp_path):
    world = World(tmp_path, 4)
    world.outage()
    area = W.AREAS[0]
    bad_variants(world.spool, area, world.packs[:3])
    wanted = [(a, i) for i in world.packs for a in W.AREAS]
    errors: list = []
    records = outage_spool.named_records(world.spool, wanted, errors=errors)
    assert {(r["area"], r["object_id"]) for r in records} == {(W.AREAS[1], i) for i in world.packs[:3]} | {(a, world.packs[3]) for a in W.AREAS}
    assert sorted(i for _, i, _ in errors) == sorted(world.packs[:3]) and all(a == area for a, _, _ in errors)
    assert "PreservationError" in errors[0][2] or "JSONDecodeError" in errors[0][2] or "lacks" in errors[0][2]
    assert any("lacks" in reason for _, _, reason in errors)
    with pytest.raises((ValueError, preservation.PreservationError)):                        # without the list: the meaning is unchanged
        outage_spool.named_records(world.spool, wanted)


def test_a_drain_by_names_refuses_a_bad_record_by_itself_and_releases_the_others(tmp_path):
    world = World(tmp_path, 3)
    world.outage()
    bad_variants(world.spool, W.AREAS[0], world.packs)
    results = outage_spool.drain(world.spool, preservation_root=lambda: world.root, now=NOW, names=[(a, i) for i in world.packs for a in W.AREAS])
    refused = [r for r in results if r.action == outage_spool.DRAIN_REFUSED]
    released = [r for r in results if r.action == outage_spool.DRAIN_PRESERVED]
    assert sorted(r.object_id for r in refused) == sorted(world.packs) and all("spool record" in (r.detail or "") or "lacks" in (r.detail or "") for r in refused)
    assert len(released) == 3 and not any(r.action == outage_spool.DRAIN_TARGET_UNAVAILABLE for r in results)         # the index records went through
    remaining = sorted(p.name for p in (world.spool / "state" / "pending").glob("*.json"))
    assert remaining == sorted(outage_spool.record_name(W.AREAS[0], i) for i in world.packs)                    # only the bad ones are left


def test_the_workers_release_names_a_bad_record_and_does_not_call_it_the_shares_absence(tmp_path):
    world = World(tmp_path, 3)
    world.outage()
    bad_variants(world.spool, W.AREAS[0], world.packs)
    record = world.step()
    assert record["receipted"] == world.packs                                                # the packs themselves were preserved
    assert record["spool_released"] == 3 and record["spool_release_stopped"].startswith("refused ") and "target_unavailable" not in record["spool_release_stopped"]
    released = W.spool_release(world.workspace, lambda: world.root, spool_root=lambda: world.spool, now=NOW, max_objects=10)
    assert released["released"] == 0 and len(released["refused"]) == 3 and released["stopped"].startswith("refused ")        # reported, repeatable, nothing raised


def test_the_controllers_release_reports_the_bad_ones_and_releases_the_rest(make):
    s = make(share_down=lambda at: False, cycles=2)
    s.run()
    s.catch_up()
    pending = s.spool / "state" / "pending"
    pending.mkdir(parents=True, exist_ok=True)
    sealed = s.sealed()
    for identifier in sealed[:2]:                                                             # a preserved pack's records: one foreign, one broken
        for area, text in zip(W.AREAS, [json.dumps({"schema": "somebody/else/v1"}), "{ not json"]):
            (pending / outage_spool.record_name(area, identifier)).write_text(text, encoding="utf-8")
    report = I.release_preserved_spool(s.env)
    assert report["released"] == 0 and len(report["refused"]) == 4 and report["stopped"].startswith("refused")
    assert s.drain() == 0                                                                    # the drain goes on


# --- #8: without local_first a busy ledger writer is waited for, as before --------------------------------------------------------------------


@pytest.mark.parametrize("with_local_first, ended", [(True, True), (False, False)])
def test_only_under_local_first_a_tick_past_its_deadline_records_the_end_for_a_busy_ledger_writer(world, tmp_path, site, other_process, with_local_first, ended):  # noqa: F811
    from test_intake import T0 as PLAIN_T0

    bench = Bench(tmp_path / "bench", site, plan=world.plan)
    bench.environment.resource_policy = policy() if with_local_first else policy(local_first=None)
    arguments, loader = tick_world(world, bench, status=I.RUNNING, deadline_at_utc=I.format_instant(PLAIN_T0 - timedelta(hours=1)))
    other_process(bench.workspace.root / "intake")
    assert tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader) == 0
    state = I.read_state(bench.state_dir)
    assert (state["status"] == I.FINALIZING) is ended and (state.get("acquisition_closed") is not None) is ended
    assert (states(world)["file"] == "disabled") is ended


# --- third review ------------------------------------------------------------------------------------------------------------------------------


def test_third_1_the_close_out_hands_over_a_sealed_pending_pack_without_an_inbox_entry_and_is_not_recorded_while_one_is_left(make, monkeypatch):
    s = make(share_down=DOWN_FOR_EVER, cycles=2)
    s.run()
    pending = s.pending()
    assert pending and I.read_state(s.state_dir).get("closed_out") is None
    for identifier in pending:                                                               # a crash between the ledger transition and the inbox write
        W.inbox_path(s.workspace, identifier).unlink()
    real = W.reconcile
    monkeypatch.setattr(W, "reconcile", lambda *a, **k: {"handed_over": [], "settled": [], "conflicts": {}})       # a reconcile that hands nothing over
    failed = I.close_out(s.plan, s.state_dir, s.env)
    state = I.read_state(s.state_dir)
    assert "no inbox entry" in failed["error"] and "closed_out" not in state and "no inbox entry" in state["close_out_error"]["error"]      # fail-closed, retried
    monkeypatch.setattr(W, "reconcile", real)
    done = I.close_out(s.plan, s.state_dir, s.env)
    assert "error" not in done and I.read_state(s.state_dir)["closed_out"]["at"]
    assert all(W.inbox_path(s.workspace, i).is_file() for i in pending)                      # handed over by the close-out itself, no share contacted


def test_third_2_a_foreign_pack_the_worker_refused_is_no_bound_not_caught_up_and_reported(make):
    from test_local_first_coexistence import hand_over, only_one_outlet, seed_foreign_pack

    s = make(share_down=lambda at: False, worker=False, dual=False, cycles=2)
    only_one_outlet(s)
    refused = seed_foreign_pack(s, age_hours=100)
    hand_over(s, refused)
    W._write_status(s.workspace, {**W.read_status(s.workspace), "refused": {refused: "ContentRefusal: the sealed pack is not the one the entry names"}})
    state = s.run()
    assert state["cycle"] == 2 and state["held_because"] is None                              # the 72 h bound does not count it
    assert refused in s.pending()                                                            # and the inline catch-up did not try (it would fail on it)
    assert s.env.foreign_pending == set() and s.env.foreign_refused == {refused}
    assert state["foreign_refused_pending"] == {"packs": 1, "ids": [refused]}
    assert "foreign_unmanaged_pending" not in state


def test_third_3_a_legacy_spool_record_that_is_no_json_object_is_reported_never_raised(tmp_path):
    world = World(tmp_path, 3)
    world.outage()
    pending = world.spool / "state" / "pending"
    (pending / "ghost.json").write_text("[1, 2]", encoding="utf-8")
    (pending / f"{world.packs[0]}.json").write_text("3", encoding="utf-8")                  # beside the proper records of this pack
    assert outage_spool._record_path(world.spool, W.AREAS[0], "ghost") == pending / outage_spool.record_name(W.AREAS[0], "ghost")
    errors: list = []
    records = outage_spool.named_records(world.spool, [(a, i) for i in ["ghost", *world.packs] for a in W.AREAS], errors=errors)
    assert sorted(a for a, i, _ in errors if i == "ghost") == sorted(W.AREAS) and all("not a JSON object" in why for _, _, why in errors)
    assert len(records) == 3 * len(W.AREAS)                                                  # the proper records are all there
    assert outage_spool.named_records(world.spool, [(W.AREAS[0], "ghost")]) == []           # without the list: nothing found, nothing raised
    released = W.spool_release(world.workspace, lambda: world.root, spool_root=lambda: world.spool, now=NOW, max_objects=10)
    assert isinstance(released, dict)


@pytest.mark.parametrize("error", [AttributeError("x"), TypeError("x")])
def test_third_3_the_workers_and_the_controllers_release_catch_attribute_and_type_errors(tmp_path, make, monkeypatch, error):
    world = World(tmp_path, 2)
    world.step()
    monkeypatch.setattr(outage_spool, "drain", lambda *a, **k: (_ for _ in ()).throw(error))
    monkeypatch.setattr(W, "_has_receipt", lambda workspace, identifier: True)
    monkeypatch.setattr(W, "_spooled_object_ids", lambda directory: ["x"])
    out = W.spool_release(world.workspace, lambda: world.root, spool_root=lambda: world.spool, now=NOW, max_objects=10)
    assert out["released"] == 0 and out["stopped"].startswith("spool_record_error")


def test_third_3_the_controllers_release_survives_an_attribute_error_of_the_drain(make, monkeypatch):
    s = make(share_down=lambda at: False, cycles=2)
    s.run()
    s.catch_up()
    pending = s.spool / "state" / "pending"
    pending.mkdir(parents=True, exist_ok=True)
    (pending / outage_spool.record_name(W.AREAS[0], s.sealed()[0])).write_text("{}", encoding="utf-8")
    monkeypatch.setattr(outage_spool, "drain", lambda *a, **k: (_ for _ in ()).throw(AttributeError("x")))
    report = I.release_preserved_spool(s.env)
    assert report["released"] == 0 and report["stopped"] == "AttributeError"


@pytest.mark.parametrize("local", [True, False])
def test_third_4_nothing_left_open_is_narrowed_only_under_local_first_and_an_unparseable_open_file_counts_as_open(make, local):
    s = make(share_down=during((0, 80)), cycles=2, local=() if local else None)
    s.run()
    s.to(90)
    s.catch_up()
    stray = s.workspace.packs / "not-a-pack.warc.gz.open"
    stray.write_bytes(b"x")
    checks = {c["check"]: c["status"] for c in s.finalize()["verification"]["checks"]}
    assert checks["nothing_left_open"] == "FAIL"                                             # fail-closed with or without local_first
    stray.unlink()


@pytest.mark.parametrize("local", [True, False])
def test_third_4_a_foreign_outlets_open_pack_is_ignored_only_under_local_first(make, local):
    from test_canary_findings import OTHER_OUTLET
    from test_local_first_coexistence import only_one_outlet

    s = make(share_down=during((0, 80)), cycles=2, local=() if local else None)
    only_one_outlet(s)
    s.run()
    s.to(90)
    s.catch_up()
    sid = s.sealed()[0]
    stray = s.workspace.packs / f"{sid.replace(I.pack.pack_outlet(sid), OTHER_OUTLET, 1)}.warc.gz.open"
    stray.write_bytes(b"x")
    checks = {c["check"]: c["status"] for c in s.finalize()["verification"]["checks"]}
    assert checks["nothing_left_open"] == ("PASS" if local else "FAIL")
    stray.unlink()


def test_third_6_the_unit_reconciliation_of_the_close_out_is_repeated_by_later_calls_until_it_succeeded(make, monkeypatch):
    from coprepan import intake_adaptive as IA

    s = make(share_down=DOWN_FOR_EVER, cycles=2)
    s.run()
    real, calls = IA.reconcile_units, []

    def fails_once(env, plan, state, only=None):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("boom")
        return real(env, plan, state, only=only)

    monkeypatch.setattr(IA, "reconcile_units", fails_once)
    I.close_out(s.plan, s.state_dir, s.env)
    held = I.read_state(s.state_dir)["closed_out"]
    assert held["reconciled"] is False and "boom" in held["publish_error"] and len(calls) == 1
    again = I.close_out(s.plan, s.state_dir, s.env)                                          # not publish-due, still reconciles
    assert len(calls) == 2 and "publish_skipped" not in again
    held = I.read_state(s.state_dir)["closed_out"]
    assert held["reconciled"] is True and "publish_error" not in held
    I.close_out(s.plan, s.state_dir, s.env)
    assert len(calls) == 2                                                                   # once it has succeeded, never again


def test_third_8_the_start_debt_counts_pending_packs_of_the_new_plans_outlets_without_an_inbox_entry_as_managed(make):
    from test_canary_findings import OTHER_OUTLET
    from test_local_first_coexistence import only_one_outlet, seed_foreign_pack

    s = make(share_down=DOWN_FOR_EVER, dual=False, cycles=2)
    only_one_outlet(s)
    mine = seed_foreign_pack(s, age_hours=100)                                               # a pack of OTHER_OUTLET, sealed pending, no inbox entry
    roles = {"SPOOL": s.spool}
    debt, why = tool.preservation_debt(s.env, roles, s.b.clock.now)
    assert (debt["single_copy"], why) == (0, None) and debt["foreign_unmanaged_pending"]["packs"] == 1      # as before: a risk, no bound
    debt, why = tool.preservation_debt(s.env, roles, s.b.clock.now, outlets=[OTHER_OUTLET])
    assert debt["single_copy"] == 1 and "foreign_unmanaged_pending" not in debt and "the oldest pending pack was sealed" in why
    assert mine in s.pending()
