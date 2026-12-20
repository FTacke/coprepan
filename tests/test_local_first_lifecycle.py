"""CPD-0068, the lifecycle of an intake against a temporary outage of the preservation share (offline; nothing real is contacted).

What is shown, with the operator tool of ``test_intake_operator`` (a temporary git repository, a recorder for the scheduled task) and the
controller bench of ``test_intake``:

* a start while the share is away: ``DEFERRED_LOCAL`` with the cached last-verified identity -- only when the local safety state allows it,
  never for a wrong marker on a reachable root, never without a cache; a refused start leaves no arming commit; a share lost after the suite
  ends in a clean disarm, and no storage refusal escapes the start;
* the end of the acquisition: the first tick after the controller ended turns the switch off *before* it drains or finalizes, even when nothing
  holds; an earlier intake that is disarmed but not yet finalized does not block the next start, a running one does;
* the ledger-writer lock between intakes: another process holding it makes a controller, a drain and a finalizer wait, and the tick says why;
* the pending bounds with a second local copy: a dual-copy pack is bounded by ``local_first.dual_copy`` (and only a risk signal below its age bound),
  a single-copy pack by ``pending`` as before;
* the worker is ensured on every tick of an unfinalized intake and the restart is on record; the lifecycle block of the status line.
"""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from coprepan import canary, canary_driver as D, freeze, intake as I, local_first, preservation_target as PT, resource_policy as R, storage_roots as S
from coprepan.canonical import record_json
from coprepan.exclusive import WorkspaceBusy
from test_intake import Bench, T0, site  # noqa: F401 - `site` is a fixture
from test_intake_operator import PLAN_PATH, RECORD_PATH, TODAY, git, states, tool, world  # noqa: F401 - `world` is a fixture

REPO = Path(__file__).resolve().parents[1]
TARGET_ID = "primary-test"
NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def policy(**changes):
    base = R.load_policy(REPO / "config" / "resource_policy.json")
    return dataclasses.replace(base, free_space_floor_bytes={"RUNTIME": 0, "SPOOL": 0, "BACKUP": 0}, **changes)


def local(**changes):
    return dataclasses.replace(R.load_policy(REPO / "config" / "resource_policy.json").local_first, **changes)


def put_packs(workspace, identifiers, *, age_hours=1.0, size=100, now=NOW):
    """Sealed packs as ``pending_refusal`` reads them: a file per pack, sealed ``age_hours`` before ``now``."""
    workspace.packs.mkdir(parents=True, exist_ok=True)
    for identifier in identifiers:
        path = workspace.packs / f"{identifier}.warc.gz"
        path.write_bytes(b"x" * size)
        at = (now - timedelta(hours=age_hours)).timestamp()
        os.utime(path, (at, at))


def handed_over(workspace, identifiers):
    """Inbox entries of the preservation worker for these packs (what an earlier /6 intake's controller wrote when it sealed them): only the entry's
    name is read by the bounds, so a stub file does (second review #1)."""
    from coprepan import preservation_worker as W

    directory = W.worker_directory(workspace) / W.INBOX
    directory.mkdir(parents=True, exist_ok=True)
    for identifier in identifiers:
        (directory / f"{identifier}.json").write_text("{}", encoding="utf-8")


def dual_is(monkeypatch, dual):
    """Which packs have a verified second copy -- decided here, not by the files (a tmp_path has no second volume)."""
    monkeypatch.setattr(local_first, "split", lambda workspace, spool, identifiers: ([i for i in identifiers if i in dual], [i for i in identifiers if i not in dual]))


def pack_ids(prefix, n):
    return [f"{prefix}{k:04d}" for k in range(n)]


def environment_of(bench, resource, spool=True):
    bench.environment.resource_policy = resource
    bench.environment.spool_root = (lambda: bench.spool) if spool else None
    return bench.environment


# --- pending bounds with a second local copy (A4) ----------------------------------------------------------------------------


def test_a_dual_copy_pack_is_bounded_by_the_local_first_policy_and_a_single_copy_pack_by_pending(tmp_path, site, monkeypatch):  # noqa: F811
    bench = Bench(tmp_path, site)
    env = environment_of(bench, policy(pending_max_packs=3, local_first=local(dual_max_packs=10)))
    dual, single = pack_ids("d", 5), pack_ids("s", 5)
    put_packs(bench.workspace, dual + single, age_hours=1)
    dual_is(monkeypatch, set(dual))
    assert I.pending_refusal(env, dual, NOW) is None                                           # 5 dual-copy packs: beyond pending's 3, inside the dual bound of 10
    assert "5 packs pending, more than the policy's 3" in I.pending_refusal(env, single, NOW)  # 5 single-copy packs: the unchanged bound
    assert "5 packs pending, more than the policy's 3" in I.pending_refusal(env, dual + single, NOW)
    assert I.pending_refusal(env, dual + single[:3], NOW) is None                              # 3 single within pending's bound, dual beside them
    over = pack_ids("e", 11)
    put_packs(bench.workspace, over)
    dual_is(monkeypatch, set(over))
    assert "11 dual-copy packs pending, more than the local-first policy's 10" in I.pending_refusal(env, over, NOW)


def test_the_age_of_a_dual_copy_pack_is_a_risk_below_336_hours_and_a_stop_beyond_and_a_single_copy_pack_stops_at_72(tmp_path, site, monkeypatch):  # noqa: F811
    bench = Bench(tmp_path, site)
    env = environment_of(bench, policy())
    assert (env.resource_policy.pending_max_age_hours, env.resource_policy.local_first.dual_warn_age_hours,
            env.resource_policy.local_first.dual_max_age_hours) == (72, 72, 336)
    put_packs(bench.workspace, ["d-100h"], age_hours=100)
    put_packs(bench.workspace, ["d-340h"], age_hours=340)
    put_packs(bench.workspace, ["s-100h"], age_hours=100)
    put_packs(bench.workspace, ["d-1h"], age_hours=1)
    dual_is(monkeypatch, {"d-100h", "d-340h", "d-1h"})
    assert I.pending_refusal(env, ["d-100h"], NOW) is None                                      # beyond 72 h, inside 336 h: goes on asking
    assert "dual-copy" in I.pending_risk(env, ["d-100h"], NOW) and "72 h" in I.pending_risk(env, ["d-100h"], NOW)     # ... and says so
    assert I.pending_risk(env, ["d-1h"], NOW) is None
    assert "the oldest dual-copy pending pack was sealed" in I.pending_refusal(env, ["d-340h"], NOW) and "336 h" in I.pending_refusal(env, ["d-340h"], NOW)
    assert "the oldest pending pack was sealed" in I.pending_refusal(env, ["s-100h"], NOW)      # single copy: 72 h, as before


def test_the_spool_floor_holds_only_while_a_dual_copy_pack_exists_and_the_runtime_floor_always(tmp_path, site, monkeypatch):  # noqa: F811
    bench = Bench(tmp_path, site)
    floors = {"RUNTIME": 0, "SPOOL": 1 << 60, "BACKUP": 0}
    env = environment_of(bench, dataclasses.replace(policy(), free_space_floor_bytes=floors))
    put_packs(bench.workspace, ["d1", "s1"])
    dual_is(monkeypatch, {"d1"})
    assert I.pending_refusal(env, ["s1"], NOW) is None                                          # no dual-copy pack: the SPOOL floor is not asked
    assert I.pending_refusal(env, ["d1"], NOW).startswith("SPOOL:")
    env.resource_policy = dataclasses.replace(env.resource_policy, free_space_floor_bytes={**floors, "SPOOL": 0, "RUNTIME": 1 << 60})
    assert I.pending_refusal(env, ["s1"], NOW).startswith("RUNTIME:")


def test_without_a_local_first_section_nothing_changes_and_a_spool_that_cannot_be_resolved_makes_every_pack_single(tmp_path, site, monkeypatch):  # noqa: F811
    bench = Bench(tmp_path, site)
    put_packs(bench.workspace, pack_ids("p", 4))
    old = environment_of(bench, policy(pending_max_packs=3, local_first=None))
    called = []
    real = local_first.split
    monkeypatch.setattr(local_first, "split", lambda *a: called.append(a))
    assert "4 packs pending, more than the policy's 3" in I.pending_refusal(old, pack_ids("p", 4), NOW) and not called and I.pending_risk(old, pack_ids("p", 4), NOW) is None
    monkeypatch.setattr(local_first, "split", real)
    env = environment_of(bench, policy(pending_max_packs=3))
    env.spool_root = lambda: (_ for _ in ()).throw(S.StorageRootUnreachable("SPOOL: gone"))
    assert "4 packs pending, more than the policy's 3" in I.pending_refusal(env, pack_ids("p", 4), NOW)       # an unreachable spool is no second copy


def test_the_controller_notes_the_copies_and_the_risk_in_its_state(tmp_path, site, monkeypatch):  # noqa: F811
    bench = Bench(tmp_path, site)
    env = environment_of(bench, policy())
    put_packs(bench.workspace, ["d1", "d2", "s1"], age_hours=100)
    dual_is(monkeypatch, {"d1", "d2"})
    state = {}
    I._note_local_copies(env, state, ["d1", "d2", "s1"], NOW)
    assert state["local_copies"] == {"at": I.format_instant(NOW), "dual_copy": 2, "single_copy": 1} and "2 dual-copy packs" in state["preservation_risk"]


# --- the lifecycle in the status line (A7) --------------------------------------------------------------------------------


def a_state(**changes):
    state = I.initial_state({"intake_id": "in1-test", "controller": I.CONTROLLER_6, "budget": {"duration_seconds": 3600}}, started_at=T0, baseline={})
    state.update(changes)
    return state


def test_the_lifecycle_tells_acquisition_preservation_finalization_and_release_apart():
    open_ = I.lifecycle(a_state())
    assert open_["acquisition"] == {"state": "ACQUISITION_OPEN"} and open_["finalization"]["state"] == "FINALIZATION_WAITING" and open_["release_eligible"] is False
    waiting = I.lifecycle(a_state(status=I.FINALIZING, acquisition_closed={"at": "2026-12-20T11:00:00Z", "status": I.FINALIZING}, preservation="pending: 7 packs",
                                  local_copies={"at": "x", "dual_copy": 6, "single_copy": 1}, preservation_risk="a risk", finalization_waits="the share is away",
                                  preservation_mode="DEFERRED_LOCAL"))
    assert waiting["acquisition"] == {"state": "ACQUISITION_CLOSED", "at": "2026-12-20T11:00:00Z"}
    assert waiting["preservation"] == {"state": "PRESERVATION_PENDING_LOCAL", "dual_copy": 6, "single_copy": 1, "counted_at": "x", "risk": "a risk"}
    assert waiting["finalization"] == {"state": "FINALIZATION_WAITING", "reason": "the share is away"} and waiting["release_eligible"] is False
    assert waiting["preservation_mode"] == "DEFERRED_LOCAL"
    done = I.lifecycle(a_state(status=I.COMPLETED, finalized={"at": "t", "outcome": "COMPLETED", "verification": "PASS"}))
    assert done["finalization"] == {"state": "FINALIZED", "outcome": "COMPLETED", "verification": "PASS"} and done["release_eligible"] is True
    assert done["preservation"] == {"state": "PRESERVATION_COMPLETE"}
    failed = I.lifecycle(a_state(status=I.COMPLETED, finalized={"at": "t", "outcome": "PARTIAL", "verification": "FAIL"}, preservation="pending: 1 packs"))
    assert failed["release_eligible"] is False and failed["preservation"]["state"] == "PRESERVATION_PENDING_LOCAL"
    assert I.status_line(a_state(), T0)["lifecycle"] == open_                                  # the status line carries it, from the state alone


# --- the ledger-writer lock between intakes (A2) --------------------------------------------------------------------------------


HOLDER = (
    "import sys\n"
    "from pathlib import Path\n"
    "from coprepan.exclusive import exclusive\n"
    "with exclusive(Path(sys.argv[1]), 'another intake'):\n"
    "    print('ready', flush=True)\n"
    "    sys.stdin.readline()\n")


@pytest.fixture
def other_process(tmp_path):
    """A second process that holds the ledger-writer lock of a runtime workspace until the test ends it."""
    script = tmp_path / "holder.py"
    script.write_text(HOLDER, encoding="utf-8")
    started = []

    def hold(directory):
        child = subprocess.Popen([sys.executable, str(script), str(directory)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                 env={**os.environ, "PYTHONPATH": str(REPO / "src")})
        started.append(child)
        assert child.stdout.readline().strip() == "ready"
        return child

    yield hold
    for child in started:
        if child.poll() is None:
            child.stdin.close()
            child.wait(timeout=30)


def test_an_intake_that_meets_the_ledger_writer_lock_waits_and_the_lock_file_is_no_intake(tmp_path, site, other_process):  # noqa: F811
    bench = Bench(tmp_path, site)
    bench.start()
    holder = other_process(bench.workspace.root / "intake")
    for call in (lambda: I.run(bench.plan, bench.state_dir, bench.environment), lambda: I.drain(bench.plan, bench.state_dir, bench.environment),
                 lambda: I.finalize(bench.plan, bench.state_dir, bench.environment)):
        with pytest.raises(I.LedgerWriterBusy, match="another intake holds the ledger writer"):
            call()
        assert issubclass(I.LedgerWriterBusy, WorkspaceBusy)                                  # every caller that waits for a busy writer keeps waiting
    assert tool.other_intake_running(bench.workspace.root) == "in1-test is RUNNING and not finalized"
    holder.stdin.close()
    holder.wait(timeout=30)
    assert I.drain(bench.plan, bench.state_dir, bench.environment) == 0                      # free again: the same call goes through
    lock = bench.workspace.root / "intake" / ".writer.lock"
    assert lock.is_file() and [p.name for p in sorted((bench.workspace.root / "intake").glob("*/state.json"))] == ["state.json"]
    assert [p.name for p in (bench.workspace.root / "intake").glob("*") if p.is_dir()] == ["in1-test"]       # as the units/stock globs read the directory


def tick_world(world, bench, **state_changes):
    """The tick's inputs: a state of the intake, its plan and baseline file in the temporary repository (armed, as an intake leaves it)."""
    state = I.initial_state(world.plan, started_at=bench.clock(), baseline={"manifest_sha256": "b" * 64, "file": "docs/baseline.json", "pinned_commit": world.pinned,
                                                                              "plan": PLAN_PATH, "authorization": {}, "tests_passed": 1, "preflight": "READY"})
    state["disarmed"] = None
    state.update(state_changes)
    I.write_state(bench.state_dir, state)
    (world.work / "docs" / "baseline.json").write_bytes(record_json(world.baseline))
    git(world.work, "add", "--", "docs/baseline.json")
    if git(world.work, "status", "--porcelain", "--", "docs/baseline.json"):
        git(world.work, "commit", "-q", "-m", "baseline")
        git(world.work, "push", "-q", "origin", "main")
    return SimpleNamespace(intake="in1-test"), (lambda repository: (bench.environment, {"RUNTIME": bench.workspace.root}))


def test_the_tick_of_an_old_intake_waits_while_another_controller_is_the_ledger_writer_and_says_why(world, tmp_path, site, other_process):  # noqa: F811
    bench = Bench(tmp_path / "bench", site, plan=world.plan)
    bench.environment.resource_policy = policy()
    arguments, loader = tick_world(world, bench, status=I.FINALIZING)
    other_process(bench.workspace.root / "intake")
    removed = []
    assert tool.command_tick(arguments, world.work, world.run, unregister=removed.append, loader=loader) == 0
    state = I.read_state(bench.state_dir)
    assert state["finalization_waits"] == "another intake's controller is the ledger writer" and state["finalized"] is None and removed == []
    assert state["acquisition_closed"]["status"] == I.FINALIZING and state["disarmed"]["clean"] is True                  # the switch went off first
    assert states(world) == {"file": "disabled", "HEAD": "disabled", "origin": "disabled"}
    assert I.lifecycle(state)["finalization"] == {"state": "FINALIZATION_WAITING", "reason": "another intake's controller is the ledger writer"}


# --- the end of the acquisition: disarm first (A1) ----------------------------------------------------------------------------


def test_the_first_tick_after_the_controller_ended_disarms_before_it_finalizes_even_when_nothing_holds(world, tmp_path, site, monkeypatch):  # noqa: F811
    bench = Bench(tmp_path / "bench", site, plan=world.plan)
    arguments, loader = tick_world(world, bench, status=I.STOPPED, stopped_because="a stop was requested")
    assert states(world)["file"] == "enabled"
    seen = []

    def finalize(plan, state_dir, environment, **kwargs):
        seen.append(states(world))                                                              # what the switch says when the finalizer starts
        raise RuntimeError("the finalizer is not under test")

    monkeypatch.setattr(I, "finalize", finalize)
    assert tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader) == 1
    assert seen == [{"file": "disabled", "HEAD": "disabled", "origin": "disabled"}]
    state = I.read_state(bench.state_dir)
    assert state["acquisition_closed"]["status"] == I.STOPPED and state["disarmed"]["clean"] is True and "RuntimeError" in state["finalization_failure"]
    first = state["acquisition_closed"]["at"]
    time.sleep(1.1)
    assert tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader) == 1
    assert I.read_state(bench.state_dir)["acquisition_closed"]["at"] == first                  # recorded once


def test_an_intake_disarmed_cleanly_at_its_acquisitions_end_never_touches_the_switch_again_the_next_intake_may_be_armed(world, tmp_path, site, monkeypatch):  # noqa: F811
    bench = Bench(tmp_path / "bench", site, plan=world.plan)
    arguments, loader = tick_world(world, bench, status=I.COMPLETED, disarmed={"at": "t", "clean": True, "problems": []})
    assert states(world)["file"] == "enabled"                                                   # another intake armed the one switch meanwhile
    disarmed = []
    monkeypatch.setattr(tool, "disarm", lambda *a: disarmed.append(a) or [])
    # not yet finalized: the finalizer runs (a fake) and the tick must not touch the switch of the intake that is armed now
    monkeypatch.setattr(I, "finalize", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("stop here")))
    tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader)
    assert disarmed == [] and states(world)["file"] == "enabled"


# --- an earlier intake does not block the next start; a running one does (A3) -------------------------------------------------------


def write_state_of(runtime, name, **fields):
    directory = Path(runtime) / "intake" / name
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "state.json").write_text(json.dumps({"status": "FINALIZING", "finalized": None, **fields}), encoding="utf-8")


def test_an_intake_disarmed_cleanly_and_not_finalized_does_not_block_a_start_with_local_first_and_every_other_state_does(tmp_path):
    runtime = tmp_path / "runtime"
    write_state_of(runtime, "a-waiting", disarmed={"at": "t", "clean": True, "problems": []})
    # review #2: cleanly disarmed is not enough -- its open packs and unfinished runs must be sealed and closed (closed_out) before another intake starts
    assert "not closed out locally" in tool.other_intake_running(runtime, waiting_may_stand=True)
    write_state_of(runtime, "a-waiting", disarmed={"at": "t", "clean": True, "problems": []}, closed_out={"at": "t", "runs_closed": 0, "packs_sealed": 0})
    assert tool.other_intake_running(runtime, waiting_may_stand=True) is None
    assert "a-waiting is FINALIZING and not finalized" in tool.other_intake_running(runtime)           # without local_first: as before
    write_state_of(runtime, "b-running", status="RUNNING", disarmed=None)
    assert tool.other_intake_running(runtime, waiting_may_stand=True) == "b-running is RUNNING and not finalized"
    write_state_of(runtime, "b-running", status="RUNNING", disarmed={"at": "t", "clean": True, "problems": []})
    assert "b-running is RUNNING" in tool.other_intake_running(runtime, waiting_may_stand=True)         # a clean disarm does not make a running controller wait
    write_state_of(runtime, "b-running", status="FINALIZING", disarmed={"at": "t", "clean": False, "problems": ["the push"]})
    assert "not recorded as cleanly disarmed" in tool.other_intake_running(runtime, waiting_may_stand=True)
    write_state_of(runtime, "b-running", status="BLOCKED", disarmed=None)
    assert "b-running is BLOCKED" in tool.other_intake_running(runtime, waiting_may_stand=True)
    write_state_of(runtime, "b-running", status="COMPLETED", finalized={"at": "t", "outcome": "COMPLETED", "verification": "PASS"}, disarmed=True)
    assert tool.other_intake_running(runtime, waiting_may_stand=True) is None
    (runtime / "intake" / ".writer.lock").write_bytes(b"")                                          # the ledger-writer lock file is no intake
    assert tool.other_intake_running(runtime, waiting_may_stand=True) is None


# --- a start while the share is away (A5) ---------------------------------------------------------------------------------------


class Share:
    """The preservation share as the fake loader sees it, and what the start asked of the collaborators it would otherwise really call."""

    def __init__(self):
        self.up, self.refusal, self.after_suite = True, None, None
        self.calls = SimpleNamespace(manifest=[], pin=[], readiness=[], preflight=[], registered=[], suite=0)


@pytest.fixture
def start(world, tmp_path, monkeypatch, site):  # noqa: F811
    tool.disarm(world.run, world.work, "fixture")                                                # `world` is armed; a start begins disarmed
    bench = Bench(tmp_path / "bench", site, plan=world.plan)
    share, runtime = Share(), bench.workspace.root
    bench.environment.resource_policy = policy()
    bench.environment.spool_root = lambda: bench.spool
    monkeypatch.setattr(S, "workstation_environment", lambda *a, **k: {S.EXPECTED_IDENTITY_VARIABLE: TARGET_ID})
    monkeypatch.setattr(local_first, "independent_volumes", lambda runtime_, spool: True)

    def loader(repository, need_preservation=False):
        roles = {"RUNTIME": runtime, "SPOOL": bench.spool}
        if need_preservation:
            if share.refusal is not None:
                raise share.refusal
            if not share.up:
                raise S.StorageRootUnreachable("PRESERVATION: COPREPAN_PRESERVATION_ROOT does not name a reachable directory")
            roles["PRESERVATION"] = bench.root
        return bench.environment, roles

    def runner(*command, capture=False):
        if command[:3] == (sys.executable, "-m", "pytest"):
            share.calls.suite += 1
            if share.after_suite is not None:
                share.after_suite(share)
            return "5 passed in 0.1s"
        return world.run(*command, capture=capture)

    share.after_suite = None
    monkeypatch.setattr(PT, "check_readiness", lambda root, **kw: share.calls.readiness.append(kw) or {"status": PT.READY, "target_id": TARGET_ID, "checks": []})
    monkeypatch.setattr(I, "intake_pin", lambda *a, **kw: share.calls.pin.append((a, kw)) or {})
    monkeypatch.setattr(freeze, "build_manifest", lambda **kw: share.calls.manifest.append(kw) or {"state": freeze.READY_TO_FREEZE, "blocking": [], "manifest_sha256": "m" * 64})
    monkeypatch.setattr(freeze, "freeze", lambda manifest, **kw: {**world.baseline, "manifest_sha256": "f" * 64})
    monkeypatch.setattr(canary, "preflight", lambda **kw: share.calls.preflight.append(kw) or {"status": canary.READY, "checks": []})
    arguments = SimpleNamespace(authorization=world.work / RECORD_PATH)
    head = git(world.work, "rev-parse", "HEAD")

    def go():
        return tool.command_start(arguments, world.work, runner, today=TODAY, loader=loader,
                                  register=lambda repository, intake_id: share.calls.registered.append(intake_id))

    return SimpleNamespace(world=world, bench=bench, share=share, runtime=runtime, go=go, head=head, arguments=arguments,
                           cache=lambda: PT.remember_identity(runtime, {"target_id": TARGET_ID, "schema": PT.TARGET_SCHEMA}, now=NOW))


def nothing_armed(start):
    return states(start.world) == {"file": "disabled", "HEAD": "disabled", "origin": "disabled"}


def test_a_start_with_the_share_reachable_is_direct_pins_the_marker_and_remembers_the_identity(start, capsys):
    assert start.go() == 0
    out = capsys.readouterr().out
    state = I.read_state(tool.state_directory(start.runtime, "in1-test"))
    assert state["preservation_mode"] == "DIRECT" and state["preservation_debt_at_start"] == {"dual_copy": 0, "single_copy": 0, "spool_bytes": 0}
    assert '"preservation_mode": "DIRECT"' in out and start.share.calls.registered == ["in1-test"] and start.share.calls.suite == 1
    assert start.share.calls.readiness[0]["remember_in"] == start.runtime                      # a verified identity is cached for a later outage
    assert "cached_identity" not in start.share.calls.pin[0][1] and start.share.calls.preflight[0]["deferred_preservation"] is False
    assert states(start.world)["file"] == "enabled" and start.share.calls.manifest[0]["scope"] == freeze.SCOPE_CANARY


def test_a_start_while_the_share_is_away_is_deferred_local_with_the_cached_identity(start, capsys):
    start.cache()
    start.share.up = False
    assert start.go() == 0
    out = capsys.readouterr().out
    state = I.read_state(tool.state_directory(start.runtime, "in1-test"))
    assert state["preservation_mode"] == "DEFERRED_LOCAL" and '"preservation_mode": "DEFERRED_LOCAL"' in out
    assert state["preservation_identity"]["source"] == "CACHED_LAST_VERIFIED" and state["preservation_identity"]["target_id"] == TARGET_ID
    (args, kwargs), = start.share.calls.pin
    assert kwargs["cached_identity"]["target_id"] == TARGET_ID and args[4] is None            # the target is not contacted: no root is passed
    assert start.share.calls.manifest[0]["storage_target"]["mode"] == "deferred_local" and start.share.calls.preflight[0]["deferred_preservation"] is True
    assert start.share.calls.readiness == [] and start.share.calls.registered == ["in1-test"] and states(start.world)["file"] == "enabled"


@pytest.mark.parametrize("what", ["no cache", "another target", "no expected id", "no second volume", "spool below its floor", "runtime below its floor",
                                  "policy forbids", "debt beyond bounds"])
def test_a_start_without_the_share_is_refused_before_anything_is_armed_unless_the_whole_local_safety_state_holds(start, monkeypatch, capsys, what):
    start.cache()
    start.share.up = False
    resource = start.bench.environment.resource_policy
    if what == "no cache":
        PT.identity_cache_path(start.runtime).unlink()
    elif what == "another target":
        PT.remember_identity(start.runtime, {"target_id": "somebody-else"}, now=NOW)
    elif what == "no expected id":
        monkeypatch.setattr(S, "workstation_environment", lambda *a, **k: {})
    elif what == "no second volume":
        monkeypatch.setattr(local_first, "independent_volumes", lambda runtime_, spool: False)
    elif what == "spool below its floor":
        start.bench.environment.resource_policy = dataclasses.replace(resource, free_space_floor_bytes={**resource.free_space_floor_bytes, "SPOOL": 1 << 60})
    elif what == "runtime below its floor":
        start.bench.environment.resource_policy = dataclasses.replace(resource, free_space_floor_bytes={**resource.free_space_floor_bytes, "RUNTIME": 1 << 60})
    elif what == "policy forbids":
        start.bench.environment.resource_policy = dataclasses.replace(resource, local_first=local(start_without_share=False))
    else:
        start.bench.environment.resource_policy = dataclasses.replace(resource, pending_max_packs=1)
        put_packs(start.bench.workspace, ["s1", "s2"], now=datetime.now(timezone.utc))
        handed_over(start.bench.workspace, ["s1", "s2"])                                       # a pack nobody handed over is no debt (second review #1)
        monkeypatch.setattr(D, "pending_pack_ids", lambda workspace, **kw: ["s1", "s2"])
    assert start.go() == 1
    out = capsys.readouterr().out
    assert "STOPPED" in out and ("preservation debt" in out if what == "debt beyond bounds" else "a start without it is not permitted" in out)
    assert nothing_armed(start) and git(start.world.work, "rev-parse", "HEAD") == start.head      # no arming commit, nothing to undo
    assert start.share.calls.suite == 0 and start.share.calls.registered == []


def test_a_wrong_marker_or_a_read_only_root_on_a_reachable_share_is_not_availability_and_still_refuses(start, capsys):
    start.cache()
    for refusal in (S.StorageTargetIdentityMismatch("PRESERVATION: TARGET_IDENTITY_MISMATCH (the root is 'x')"), S.StorageRootReadOnly("PRESERVATION: not writable"),
                    S.StorageRootUnreachable("SPOOL: COPREPAN_SPOOL_ROOT does not name a reachable directory")):
        start.share.refusal = refusal
        assert start.go() == 1
        assert "STOPPED" in capsys.readouterr().out and nothing_armed(start) and git(start.world.work, "rev-parse", "HEAD") == start.head
    assert start.share.calls.registered == []


def test_without_local_first_a_start_with_the_share_away_is_refused_before_arming(start, capsys):
    start.bench.environment.resource_policy = policy(local_first=None)
    start.share.up = False
    assert start.go() == 1
    assert "the resource policy does not allow a start without the share" in capsys.readouterr().out
    assert nothing_armed(start) and git(start.world.work, "rev-parse", "HEAD") == start.head


def test_a_share_lost_after_the_suite_ends_in_a_clean_disarm_when_a_start_without_it_is_not_allowed(start, capsys):
    start.bench.environment.resource_policy = policy(local_first=local(start_without_share=False))
    start.share.after_suite = lambda share: setattr(share, "up", False)                          # the suite ran for minutes; the share went away meanwhile
    assert start.go() == 1                                                                       # and nothing escaped
    out = capsys.readouterr().out
    assert "STOPPED" in out and "a start without it is not permitted" in out and "Disarmed: external_acquisition is `disabled`" in out
    assert nothing_armed(start) and start.share.calls.suite == 1 and start.share.calls.registered == []
    assert not tool.state_directory(start.runtime, "in1-test").exists()


def test_a_share_lost_after_the_suite_still_starts_deferred_when_everything_local_allows_it(start, capsys):
    start.cache()
    start.share.after_suite = lambda share: setattr(share, "up", False)
    assert start.go() == 0
    assert I.read_state(tool.state_directory(start.runtime, "in1-test"))["preservation_mode"] == "DEFERRED_LOCAL"
    assert start.share.calls.preflight[0]["deferred_preservation"] is True


def test_no_storage_refusal_and_no_unexpected_error_escapes_the_start_after_the_arming(start, capsys):
    def after(share):
        share.refusal = S.StorageRootReadOnly("PRESERVATION: not writable")
    start.share.after_suite = after
    assert start.go() == 1
    assert "STOPPED" in capsys.readouterr().out and nothing_armed(start)
    start.share.refusal = None
    start.share.after_suite = lambda share: (_ for _ in ()).throw(ZeroDivisionError("an unforeseen failure"))
    assert start.go() == 1                                                                       # an unexpected exception is reported and the arming undone, too
    out = capsys.readouterr().out
    assert "FAILED unexpectedly" in out and "Disarmed: external_acquisition is `disabled`" in out and nothing_armed(start)


def test_the_debt_of_an_earlier_run_within_bounds_is_recorded_and_does_not_stop_the_start(start, monkeypatch):
    put_packs(start.bench.workspace, ["d1", "d2", "s1"], now=datetime.now(timezone.utc))
    handed_over(start.bench.workspace, ["d1", "d2", "s1"])
    dual_is(monkeypatch, {"d1", "d2"})
    monkeypatch.setattr(D, "pending_pack_ids", lambda workspace, **kw: ["d1", "d2", "s1"])
    (start.bench.spool / "preservation" / "pending").mkdir(parents=True)
    (start.bench.spool / "preservation" / "pending" / "x.bin").write_bytes(b"y" * 1000)
    assert start.go() == 0
    assert I.read_state(tool.state_directory(start.runtime, "in1-test"))["preservation_debt_at_start"] == {"dual_copy": 2, "single_copy": 1, "spool_bytes": 1000}


def test_an_old_pending_pack_nobody_handed_over_does_not_refuse_a_start_and_is_in_its_debt_record_as_a_risk(start, monkeypatch):
    """The deferred qualification packs of CPD-0036 (preserved by hand on a weekday, never handed to the worker) are single-copy and older than 72 h:
    counted by a bound they would refuse every local_first start for good (second review #1). They are reported, never a stop."""
    old = datetime.now(timezone.utc)
    put_packs(start.bench.workspace, ["q1", "q2"], age_hours=100, now=old)
    monkeypatch.setattr(D, "pending_pack_ids", lambda workspace, **kw: ["q1", "q2"])
    assert start.go() == 0
    debt = I.read_state(tool.state_directory(start.runtime, "in1-test"))["preservation_debt_at_start"]
    assert (debt["dual_copy"], debt["single_copy"]) == (0, 0) and debt["foreign_unmanaged_pending"]["packs"] == 2
    assert debt["foreign_unmanaged_pending"]["oldest_sealed"] is not None


def test_a_spool_beyond_its_ceiling_stops_a_start_and_pending_spool_records_no_longer_do(start, capsys):
    resource = start.bench.environment.resource_policy
    start.bench.environment.resource_policy = dataclasses.replace(resource, local_first=local(spool_max_bytes=500, dual_max_bytes=400))
    (start.bench.spool / "preservation" / "pending").mkdir(parents=True)
    (start.bench.spool / "preservation" / "pending" / "x.bin").write_bytes(b"y" * 1000)
    assert start.go() == 1
    assert "more than local_first.spool_max_gib" in capsys.readouterr().out and nothing_armed(start)
    (start.bench.spool / "state" / "pending").mkdir(parents=True)                                # a pending spool record: the old stop
    (start.bench.spool / "state" / "pending" / "pack--x.json").write_text(json.dumps({"schema": I.outage_spool.SPOOL_RECORD_SCHEMA, "object_id": "x", "spooled_at": "t"}), encoding="utf-8")
    (start.bench.spool / "preservation" / "pending" / "x.bin").write_bytes(b"y" * 100)
    assert len(I.outage_spool.pending_records(start.bench.spool)) == 1
    assert start.go() == 0                                                                       # local_first: a debt within bounds, not a stop


# --- the identity cache (A5) ----------------------------------------------------------------------------------------------------


def test_a_ready_check_remembers_the_identity_and_nothing_else_does(tmp_path):
    share, runtime = tmp_path / "share", tmp_path / "runtime"
    share.mkdir()
    runtime.mkdir()
    marker = PT.initialise_target(share, TARGET_ID, operator="a test", now=NOW)
    report = PT.check_readiness(share, required_free_bytes=1, now=NOW, remember_in=runtime)
    assert report["status"] == PT.READY
    cache = PT.read_identity_cache(runtime)
    assert cache == {"schema": PT.IDENTITY_CACHE_SCHEMA, "target_id": TARGET_ID, "marker_sha256": PT.marker_digest(PT.read_target(share)), "verified_at": I.format_instant(NOW)}
    assert marker["target_id"] == cache["target_id"]
    assert PT.check_readiness(share, required_free_bytes=1, now=NOW)["status"] == PT.READY       # no `remember_in`: the cache is not touched
    PT.identity_cache_path(runtime).unlink()
    bad = PT.check_readiness(share, required_free_bytes=1 << 62, now=NOW, remember_in=runtime)    # not READY: nothing is written
    assert bad["status"] == PT.NOT_READY and PT.read_identity_cache(runtime) is None
    for text in ("{", json.dumps({"schema": PT.IDENTITY_CACHE_SCHEMA, "target_id": "x"}), json.dumps([1])):
        PT.identity_cache_path(runtime).write_text(text, encoding="utf-8")
        assert PT.read_identity_cache(runtime) is None                                           # never a guess


def test_the_baseline_pins_the_cached_identity_as_cached_and_the_live_marker_exactly_as_before(tmp_path, monkeypatch):
    from test_fetcher import make_registry
    from test_intake import make_plan
    from coprepan import policy as P

    monkeypatch.setattr(D, "crawler_page_pin", lambda repository: {})
    share = tmp_path / "share"
    share.mkdir()
    PT.initialise_target(share, TARGET_ID, operator="a test", now=NOW)
    plan, registry = make_plan(), make_registry()
    args = (plan, PLAN_PATH, {"mode": "x"}, registry)
    live = I.intake_pin(*args, share, P.loopback_test_policy(), REPO)["storage_target"]
    assert live == {"target_id": TARGET_ID, "marker_sha256": PT.marker_digest(PT.read_target(share))}          # no new key: older baselines are unchanged
    cache = PT.remember_identity(tmp_path, PT.read_target(share), now=NOW)
    cached = I.intake_pin(*args, None, P.loopback_test_policy(), REPO, cached_identity=cache)["storage_target"]
    assert cached == {**live, "identity_source": "CACHED_LAST_VERIFIED", "verified_at": I.format_instant(NOW)}


# --- the worker is ensured on every tick (A6) --------------------------------------------------------------------------------------


def test_the_tick_ensures_the_worker_of_an_unfinalized_intake_and_records_a_restart(world, tmp_path, site, monkeypatch):  # noqa: F811
    bench = Bench(tmp_path / "bench", site, plan=world.plan)
    plan6 = {**world.plan, "controller": I.CONTROLLER_6}
    (world.work / PLAN_PATH).write_bytes(record_json(plan6))
    arguments, loader = tick_world(world, bench, status=I.STOPPED)
    monkeypatch.setattr(tool, "backup_running", lambda roles: "the preservation backup is running")        # nothing else to do in this tick
    answers = [{"action": "started", "pid": 4711}, {"action": "alive", "pid": 4711}, {"action": "stopped_by_operator"}]
    asked = []

    def ensure(repository, intake_id):
        asked.append((repository, intake_id))
        return answers[len(asked) - 1]

    for _ in range(3):
        assert tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader, ensure=ensure) == 0
    assert asked == [(world.work, "in1-test")] * 3
    state = I.read_state(bench.state_dir)
    assert state["worker_ensure"]["action"] == "stopped_by_operator" and [r["action"] for r in state["worker_restarts"]] == ["started"]
    assert state["worker_restarts"][0]["pid"] == 4711 and state["finalization_waits"] == "the preservation backup is running"


def test_the_worker_is_not_ensured_for_an_older_controller_a_finalized_intake_or_when_the_hook_fails(world, tmp_path, site, monkeypatch):  # noqa: F811
    bench = Bench(tmp_path / "bench", site, plan=world.plan)
    monkeypatch.setattr(tool, "backup_running", lambda roles: "the preservation backup is running")
    asked = []
    ensure = lambda repository, intake_id: asked.append(intake_id) or {"action": "alive"}  # noqa: E731
    arguments, loader = tick_world(world, bench, status=I.STOPPED)                           # the plan of the fixture is /3: no worker
    assert tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader, ensure=ensure) == 0 and asked == []
    (world.work / PLAN_PATH).write_bytes(record_json({**world.plan, "controller": I.CONTROLLER_6}))
    finalized = {"at": "t", "outcome": "COMPLETED", "verification": "PASS"}
    arguments, loader = tick_world(world, bench, status=I.COMPLETED, finalized=finalized, disarmed={"at": "t", "clean": True, "problems": []})
    report = bench.state_dir / "report"
    report.mkdir()
    (report / "FINAL_REPORT.md").write_text("done\n", encoding="utf-8")
    removed = []
    assert tool.command_tick(arguments, world.work, world.run, unregister=removed.append, loader=loader, ensure=ensure) == 0
    assert asked == [] and removed == ["in1-test"]                                               # finalized: never
    arguments, loader = tick_world(world, bench, status=I.STOPPED)
    boom = lambda repository, intake_id: (_ for _ in ()).throw(OSError("no such script"))  # noqa: E731
    assert tool.command_tick(arguments, world.work, world.run, unregister=lambda i: None, loader=loader, ensure=boom) == 0     # a hook that raises is an answer
    assert I.read_state(bench.state_dir)["worker_ensure"]["action"] == "error"


def test_the_default_ensure_never_raises_and_reads_the_supervisors_json(tmp_path):
    ok = lambda command, **kw: SimpleNamespace(stdout='noise\n{"action": "started", "pid": 7}\n', stderr="", returncode=0)  # noqa: E731
    assert tool.ensure_worker(tmp_path, "in1-test", runner=ok) == {"action": "started", "pid": 7}
    seen = {}
    tool.ensure_worker(tmp_path, "in1-test", runner=lambda command, **kw: seen.update(command=command, **kw) or SimpleNamespace(stdout="{}", stderr="", returncode=0))
    assert seen["command"][1:] == [str(tmp_path / "scripts" / "preservation_worker_supervisor.py"), "ensure", "--intake", "in1-test"] and seen["timeout"] > 0
    for runner in (lambda command, **kw: SimpleNamespace(stdout="", stderr="Traceback", returncode=1), lambda command, **kw: (_ for _ in ()).throw(FileNotFoundError("x")),
                   lambda command, **kw: (_ for _ in ()).throw(subprocess.TimeoutExpired("x", 1))):
        assert tool.ensure_worker(tmp_path, "in1-test", runner=runner)["action"] == "error"
