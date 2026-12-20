"""CPD-0068, the worker's and the spool's side of local-first operation: an outage spools the whole queue over several held steps (the
packs become DUAL, a dual pack is skipped cheaply), the share's return lets the worker preserve and then release the spool copy of
exactly the packs that have a receipt, a second outage or a crash during the release loses nothing, a full spool says why, and
``ensure`` keeps a worker alive without overriding an operator's STOP.

Synthetic sealed packs (an open pack with only its warcinfo record, sealed) on temporary directories; the "share" is a local
directory, the "second volume" is a monkeypatched ``local_first.independent_volumes``. No network, no storage root, no ledger.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from coprepan import core_pipeline, local_first, outage_spool, pack, preservation, preservation_worker as W, resource_policy as R
from coprepan.exclusive import exclusive

REPO = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
POLICY = outage_spool.SpoolPolicy(min_free_bytes=1, max_spool_bytes=1 << 30)


def load(name, script):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SV = load("preservation_worker_supervisor_local_first", "preservation_worker_supervisor.py")
CLI = load("preservation_worker_cli_local_first", "preservation_worker.py")


class World:
    """A workspace with ``count`` sealed, handed-over packs, a share directory and a spool directory."""

    def __init__(self, tmp_path, count):
        self.workspace = core_pipeline.Workspace(tmp_path / "ws")
        self.workspace.packs.mkdir(parents=True, exist_ok=True)
        self.root, self.spool = tmp_path / "share", tmp_path / "spool"
        self.root.mkdir()
        self.spool.mkdir()
        self.packs = []
        for sequence in range(1, count + 1):
            identifier = pack.pack_id("uy_el_pais", "20261220", sequence)
            pack.OpenPack(self.workspace.packs, identifier, opened_at=NOW)
            manifest = pack.seal(self.workspace.packs, identifier, sealed_at=NOW)
            W.handover(self.workspace, identifier, manifest, now=NOW)
            self.packs.append(identifier)

    def step(self, *, root=None, policy=POLICY, **kwargs):
        kwargs.setdefault("max_packs", 50)
        return W.run_step(self.workspace, lambda: root or self.root, now=lambda: NOW, spool_root=lambda: self.spool, spool_policy=policy, **kwargs)

    def outage(self, **kwargs):
        return self.step(hold=lambda: "the share is away", **kwargs)

    def states(self):
        return {identifier: local_first.copy_state(self.workspace, self.spool, identifier)["state"] for identifier in self.packs}

    def spool_records(self):
        return outage_spool.pending_records(self.spool)


@pytest.fixture(autouse=True)
def second_volume(monkeypatch):
    monkeypatch.setattr(local_first, "independent_volumes", lambda runtime, spool: True)


# --- B3: an outage spools the whole queue, a dual pack is skipped ------------------------------------------------------------------


def test_an_outage_spools_the_whole_queue_over_several_held_steps_and_never_hashes_a_dual_pack_again(tmp_path, monkeypatch):
    world = World(tmp_path, 5)
    seen = []
    real = outage_spool.spool_object
    monkeypatch.setattr(outage_spool, "spool_object", lambda source, **kw: (seen.append(kw["object_id"]), real(source, **kw))[1])
    counts = []
    for _ in range(4):
        before = len(seen)
        spool = world.outage(spool_max_packs=2)["spool"]
        counts.append((len(spool["spooled"]), spool["already_dual"], len(seen) - before))
    assert counts == [(2, 0, 4), (2, 2, 4), (1, 4, 2), (0, 5, 0)]            # the next not-yet-dual packs each step; the last step spools (hashes) nothing
    assert set(world.states().values()) == {local_first.DUAL}
    assert len(world.spool_records()) == 10
    assert W.queue(world.workspace) == world.packs and not list(world.root.iterdir())    # acquired twice over, preserved not at all, the share untouched


def test_a_full_spool_leaves_the_packs_single_and_the_step_says_why(tmp_path):
    world = World(tmp_path, 3)
    record = world.outage(policy=outage_spool.SpoolPolicy(min_free_bytes=1, max_spool_bytes=1))
    assert record["spool"]["spooled"] == [] and record["spool"]["not_spooled"].startswith("spool full")
    assert set(world.states().values()) == {local_first.SINGLE}
    assert W.read_status(world.workspace)["last_step"]["spool"]["not_spooled"].startswith("spool full")


# --- B1: the release after preservation ------------------------------------------------------------------------------------------


def test_after_the_share_is_back_the_worker_preserves_and_releases_the_spool_copies_of_receipted_packs_only(tmp_path, monkeypatch):
    world = World(tmp_path, 4)
    world.outage()
    bad = world.packs[3]
    real = preservation.promote

    def promote(source, **kw):
        if kw["object_id"] == bad:
            raise preservation.HashMismatch("landed bytes differ")            # a pack refused for its content: no receipt, ever
        return real(source, **kw)

    monkeypatch.setattr(preservation, "promote", promote)
    record = world.step()
    assert record["receipted"] == world.packs[:3] and bad in record["refused"] and record["stopped_because"] is None
    assert record["spool_released"] == 6 and record["spool_release_stopped"] is None and record["spool_kept_without_receipt"] == 1
    assert {r["object_id"] for r in world.spool_records()} == {bad}                          # only the unreceipted pack keeps its copy
    for identifier in world.packs[:3]:
        assert all(preservation.verify_master(world.root, area, identifier) for area in W.AREAS)
    assert local_first.copy_state(world.workspace, world.spool, bad)["state"] == local_first.DUAL
    assert all((world.workspace.packs / f"{p}.warc.gz").is_file() for p in world.packs)      # nothing of the workspace is touched
    assert W.read_status(world.workspace)["history"][-1]["spool_released"] == 6
    again = world.step()
    assert again["spool_released"] == 0 and {r["object_id"] for r in world.spool_records()} == {bad}      # idempotent


def test_the_release_is_bounded_per_step_and_not_made_in_a_step_that_ran_out_of_budget(tmp_path):
    world = World(tmp_path, 3)
    world.outage()
    first = world.step(max_packs=3)
    assert first["stopped_because"] is None and first["spool_released"] == 6          # 2 x max_packs objects allowed, all done
    world2 = World(tmp_path / "w2", 3)
    world2.outage()
    spent = world2.step(max_packs=2)                                                    # one pack left in the queue: the step budget ends it
    assert spent["stopped_because"] == "step_budget_spent" and spent["spool_released"] == 0 and len(world2.spool_records()) == 6
    bounded = world2.step(max_packs=1)                                                  # the last pack; the release takes 2 x 1 objects
    assert bounded["spool_released"] == 2 and len(world2.spool_records()) == 4
    assert world2.step(max_packs=1)["spool_released"] == 2 and world2.step(max_packs=1)["spool_released"] == 2 and world2.spool_records() == []


def test_a_held_gate_does_not_release_and_an_empty_queue_still_does(tmp_path):
    world = World(tmp_path, 2)
    world.outage()
    for identifier in world.packs:
        W.preserve_to_receipt(world.workspace, identifier, root=world.root, now=NOW)      # receipted by an earlier step; the queue is empty now
    held = world.step(hold=lambda: "CO.RA.PAN is recovering")
    assert held["queue_before"] == 0 and held["spool_released"] == 0 and held["spool_release_stopped"] == "held: CO.RA.PAN is recovering"
    assert len(world.spool_records()) == 4
    assert world.step()["spool_released"] == 4 and world.spool_records() == []


def test_a_second_outage_during_the_release_stops_cleanly_and_a_later_step_finishes(tmp_path, monkeypatch):
    world = World(tmp_path, 4)
    world.outage()
    for identifier in world.packs:
        W.preserve_to_receipt(world.workspace, identifier, root=world.root, now=NOW)
    real, calls = preservation.promote, []

    def flaky(source, **kw):
        calls.append(kw["object_id"])
        if len(calls) == 3:
            raise OSError("the share went away")
        return real(source, **kw)

    monkeypatch.setattr(preservation, "promote", flaky)
    record = world.step()
    assert record["spool_released"] == 2 and record["spool_release_stopped"].startswith("target_unavailable")
    assert len(world.spool_records()) == 6
    monkeypatch.setattr(preservation, "promote", real)
    later = world.step()
    assert later["spool_released"] == 6 and later["spool_release_stopped"] is None and world.spool_records() == []


def test_a_crash_between_promote_and_release_is_repeated_without_error(tmp_path, monkeypatch):
    world = World(tmp_path, 2)
    world.outage()
    for identifier in world.packs:
        W.preserve_to_receipt(world.workspace, identifier, root=world.root, now=NOW)
    real = outage_spool._release

    def crash(spool_root, record):
        raise KeyboardInterrupt

    monkeypatch.setattr(outage_spool, "_release", crash)
    with pytest.raises(KeyboardInterrupt):
        world.step()
    assert len(world.spool_records()) == 4                                                # promoted and verified, not yet released
    monkeypatch.setattr(outage_spool, "_release", real)
    assert world.step()["spool_released"] == 4 and world.spool_records() == []

    world = World(tmp_path / "again", 1)                                                  # a crash between the two deletions: the copy is gone, the record stays
    world.outage()
    W.preserve_to_receipt(world.workspace, world.packs[0], root=world.root, now=NOW)
    first = world.spool_records()[0]
    (world.spool / first["spool_relative_path"]).unlink()
    done = world.step()
    assert done["spool_released"] == 2 and done["spool_release_stopped"] is None and world.spool_records() == []


def test_a_record_whose_copy_is_gone_and_whose_master_is_missing_is_refused_and_kept(tmp_path):
    world = World(tmp_path, 1)
    world.outage()
    receipt_only = world.packs[0]
    W.receipt_path(world.workspace, receipt_only).parent.mkdir(parents=True, exist_ok=True)
    W.receipt_path(world.workspace, receipt_only).write_text("{}", encoding="utf-8")        # a receipt on paper only: the share holds nothing
    for record in world.spool_records():
        (world.spool / record["spool_relative_path"]).unlink()
    results = outage_spool.drain(world.spool, preservation_root=lambda: world.root, now=NOW, select=lambda r: True)
    assert [r.action for r in results] == [outage_spool.DRAIN_REFUSED] * 2 and len(world.spool_records()) == 2


# --- B2: one spool policy -----------------------------------------------------------------------------------------------------------


def test_the_worker_and_the_manual_tool_use_the_unified_spool_policy_only_under_local_first():
    policy = R.load_policy(R.default_policy_path(REPO))
    unified = local_first.spool_policy(policy)
    assert unified is not None and unified.max_spool_bytes == policy.local_first.spool_max_bytes
    environment = SimpleNamespace(resource_policy=policy, spool_policy="what the intake wired", spool_root=None, preservation_root=None, workspace=None)
    spool = load("storage_spool_local_first", "storage_spool.py")
    assert spool._spool_policy(policy) == unified and spool._spool_policy(policy).min_free_bytes == policy.free_space_floor_bytes["SPOOL"]
    import dataclasses
    plain = dataclasses.replace(policy, local_first=None)
    assert spool._spool_policy(plain).max_spool_bytes == spool.SPOOL_MAX_BYTES
    _, built, options, _ = CLI._setup(REPO, loader=lambda repository: (environment, {}))
    assert options["spool_policy"] == unified
    _, _, options, _ = CLI._setup(REPO, loader=lambda repository: (SimpleNamespace(**{**vars(environment), "resource_policy": plain}), {}))
    assert options["spool_policy"] == "what the intake wired"


# --- B6: readiness --------------------------------------------------------------------------------------------------------------------


def readiness(world, *, held=None, spool=True):
    from test_preservation_worker_readiness import GREEN, Share, environment

    env = environment(world.workspace, share=Share(held), policy=R.load_policy(R.default_policy_path(REPO)))
    env.spool_root = (lambda: world.spool) if spool else None
    rows = CLI.readiness(world.workspace, env, {"RUNTIME": world.workspace.root}, probes=GREEN)
    return {name: (status, detail) for status, name, detail in rows}


def test_readiness_reports_the_local_facts_and_an_unreachable_share_is_a_state_not_a_failure(tmp_path, monkeypatch):
    world = World(tmp_path, 2)
    world.outage()
    rows = readiness(world, held="the share is backing off")
    assert rows["local_spool_independent"][0] == "PASS" and rows["local_spool_bytes"][0] == "PASS"
    assert "4 pending spool records" in rows["local_spool_records"][1]
    assert rows["share_state"] == ("INFO", "SHARE_UNAVAILABLE_LOCAL_OK (the share is backing off)")
    assert readiness(world)["share_state"][1] == "SHARE_GATE_OPEN"
    monkeypatch.setattr(local_first, "independent_volumes", lambda runtime, spool: False)           # C: and the spool on one volume
    rows = readiness(world, held="the share is backing off")
    assert rows["local_spool_independent"][0] == "FAIL" and rows["share_state"][1].startswith("SHARE_UNAVAILABLE_LOCAL_FAILED")


def test_readiness_without_local_first_is_what_it_was(tmp_path):
    import dataclasses
    from test_preservation_worker_readiness import GREEN, Share, environment

    world = World(tmp_path, 1)
    policy = dataclasses.replace(R.load_policy(R.default_policy_path(REPO)), local_first=None)
    rows = CLI.readiness(world.workspace, environment(world.workspace, share=Share("held"), policy=policy), {"RUNTIME": world.workspace.root}, probes=GREEN)
    assert not [name for _, name, _ in rows if name.startswith("local_spool") or name == "share_state"]


# --- B4: ensure ---------------------------------------------------------------------------------------------------------------------


def arguments(**changes):
    base = dict(intake=None, max_packs=50, step_max_seconds=600.0, interval_seconds=30.0, pause_seconds=0.0, idle_exit_seconds=None, child_script=None, wait=0.5)
    return SimpleNamespace(**{**base, **changes})


class Launched:
    def __init__(self, alive, *, exit_code=None):
        self.pid, self.alive, self.exit_code, self.calls = 4242, alive, exit_code, 0

    def __call__(self, command, log_path):
        self.calls += 1
        self.alive["on"] = self.exit_code is None
        return SimpleNamespace(pid=self.pid, poll=lambda: self.exit_code)


def ensure(world, capsys, monkeypatch, launch, alive, **changes):
    monkeypatch.setattr(SV, "worker_running", lambda workspace: alive["on"])
    code = SV.command_ensure(world.workspace, arguments(**changes), launch=launch, sleep=lambda s: None)
    return code, json.loads(capsys.readouterr().out)


def test_ensure_starts_a_dead_worker_and_leaves_a_live_one_and_an_operator_stop_alone(tmp_path, capsys, monkeypatch):
    world = World(tmp_path, 0)
    alive = {"on": False}
    launch = Launched(alive)
    code, said = ensure(world, capsys, monkeypatch, launch, alive)
    assert code == 0 and said["action"] == "started" and launch.calls == 1
    code, said = ensure(world, capsys, monkeypatch, launch, alive)                         # now alive: nothing is launched
    assert code == 0 and said["action"] == "alive" and launch.calls == 1

    stopped = World(tmp_path / "stopped", 0)
    alive = {"on": False}
    launch = Launched(alive)
    W.stop_requested(stopped.workspace)
    (W.worker_directory(stopped.workspace)).mkdir(parents=True, exist_ok=True)
    (W.worker_directory(stopped.workspace) / W.STOP_FILE).write_text("stop\n", encoding="utf-8")
    code, said = ensure(stopped, capsys, monkeypatch, launch, alive)
    assert code == 0 and said["action"] == "stopped_by_operator" and launch.calls == 0
    assert (W.worker_directory(stopped.workspace) / W.STOP_FILE).exists()                  # never cleared


def test_ensure_with_the_real_locks_a_held_worker_lock_is_alive_and_a_concurrent_ensure_does_not_launch_twice(tmp_path, capsys):
    world = World(tmp_path, 0)
    launch = Launched({"on": False})
    with exclusive(W.worker_directory(world.workspace), "a worker"):
        assert SV.command_ensure(world.workspace, arguments(), launch=launch) == 0
    assert json.loads(capsys.readouterr().out)["action"] == "alive" and launch.calls == 0
    from test_preservation_worker_readiness import hold, release

    holder = hold(tmp_path, SV.supervisor_directory(world.workspace) / "ensure")          # another process is in the middle of launching
    try:
        assert SV.command_ensure(world.workspace, arguments(), launch=launch) == 0
    finally:
        release(holder)
    assert json.loads(capsys.readouterr().out)["action"] == "alive" and launch.calls == 0


def test_ensure_reports_a_supervisor_that_ended_at_once_and_an_unreadable_intake_as_refused(tmp_path, capsys, monkeypatch):
    world = World(tmp_path, 0)
    alive = {"on": False}
    code, said = ensure(world, capsys, monkeypatch, Launched(alive, exit_code=1), alive)
    assert code == 1 and said["action"] == "refused"
    code, said = ensure(world, capsys, monkeypatch, Launched(alive, exit_code=SV.EXIT_RUNNING), alive)
    assert code == 0 and said["action"] == "alive"                                         # lost the race against another supervisor
    code, said = ensure(world, capsys, monkeypatch, Launched(alive), alive, intake="in-nothing")
    assert code == SV.EXIT_REFUSED and said["action"] == "refused"


def test_a_supervisor_that_gave_up_leaves_a_marker_ensure_honours_and_only_an_operators_start_clears(tmp_path, capsys, monkeypatch):
    world = World(tmp_path, 0)

    class Fallen:
        pid, returncode = 1, 2

        def poll(self):
            return 2

    code = SV.supervise(world.workspace, ["worker"], spawn=lambda command: Fallen(), sleep=lambda s: None, max_fast_failures=2)
    assert code == SV.EXIT_FAILED
    marker = json.loads(SV.gave_up_path(world.workspace).read_text(encoding="utf-8"))
    assert marker["gave_up"] is True and "3 falls in a row" in marker["reason"] and marker["at"]

    alive = {"on": False}
    launch = Launched(alive)
    for _ in range(2):                                                                    # tick after tick: nothing is launched
        code, said = ensure(world, capsys, monkeypatch, launch, alive)
        assert code == 0 and said["action"] == "gave_up" and "3 falls in a row" in said["detail"] and launch.calls == 0
    assert SV.gave_up_path(world.workspace).exists()

    monkeypatch.setattr(SV, "worker_running", lambda workspace: alive["on"])
    assert SV.command_start(world.workspace, arguments(clear_stale_stop=False, wait=1.0), launch=launch, sleep=lambda s: None) == 0
    capsys.readouterr()
    assert launch.calls == 1 and not SV.gave_up_path(world.workspace).exists()           # the operator's decision
    alive["on"] = False
    code, said = ensure(world, capsys, monkeypatch, launch, alive)
    assert said["action"] == "started" and launch.calls == 2                              # ensure works again


# --- review #7 / #8: a long outage must not make every step walk the whole queue or read every record -----------------------------


def test_a_held_step_with_many_already_spooled_packs_reads_no_record_and_checks_no_copy_state(tmp_path, monkeypatch):
    world = World(tmp_path, 6)
    world.outage(spool_max_packs=4)
    assert len(world.spool_records()) == 8
    reads, states = [], []
    real_read, real_state = Path.read_text, local_first.copy_state
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (reads.append(self), real_read(self, *a, **k))[1])
    monkeypatch.setattr(local_first, "copy_state", lambda *a, **k: (states.append(a), real_state(*a, **k))[1])
    spooled = []
    real_spool = outage_spool.spool_object
    monkeypatch.setattr(outage_spool, "spool_object", lambda source, **kw: (spooled.append(kw["object_id"]), real_spool(source, **kw))[1])
    result = W.spool_held(world.workspace, world.packs, spool_root=lambda: world.spool, spool_policy=POLICY, now=NOW, reason="test", max_packs=2)
    assert result["already_dual"] == 4 and result["spooled"] == world.packs[4:]           # the first max_packs packs that are not yet spooled
    assert set(spooled) == set(world.packs[4:])
    assert not [path for path in reads if path.parent == world.spool / "state" / "pending"] and states == []
    again = W.spool_held(world.workspace, world.packs, spool_root=lambda: world.spool, spool_policy=POLICY, now=NOW, reason="test", max_packs=2)
    assert again["spooled"] == [] and again["already_dual"] == 6


def test_a_legacy_record_counts_for_the_area_whose_named_record_is_missing(tmp_path):
    names = {outage_spool.record_name(W.AREAS[0], "p1"), "p1.json"}
    assert W._has_both_records(names, "p1") and not W._has_both_records({outage_spool.record_name(W.AREAS[0], "p1")}, "p1")
    assert not W._has_both_records(set(), "p1")


def test_drain_with_names_reads_only_the_named_records_and_the_release_uses_it(tmp_path, monkeypatch):
    world = World(tmp_path, 4)
    world.outage()
    assert len(world.spool_records()) == 8
    pending = world.spool / "state" / "pending"
    reads = []
    real_read = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (reads.append(self.name) if self.parent == pending else None, real_read(self, *a, **k))[1])
    monkeypatch.setattr(outage_spool, "pending_records", lambda root: pytest.fail("the whole pending directory must not be read"))
    target = (W.AREAS[0], world.packs[1])
    results = outage_spool.drain(world.spool, preservation_root=lambda: world.root, now=NOW, names=[target, (W.AREAS[1], "no-such-pack")])
    assert [r.object_id for r in results] == [world.packs[1]] and results[0].action == outage_spool.DRAIN_PRESERVED
    assert set(reads) - {outage_spool.record_name(W.AREAS[1], "no-such-pack")} == {outage_spool.record_name(*target)}                              # exactly the named record, nothing else
    assert (pending / outage_spool.record_name(W.AREAS[1], world.packs[1])).exists()      # its twin was not named: untouched
    assert outage_spool.named_records(world.spool, [(W.AREAS[1], world.packs[1]), target])[0]["object_id"] == world.packs[1]


def test_the_worker_release_reads_only_the_records_of_receipted_packs(tmp_path, monkeypatch):
    world = World(tmp_path, 4)
    world.outage()
    first = world.step(max_packs=2)                                                        # the share is back: two packs receipted, released
    monkeypatch.setattr(outage_spool, "pending_records", lambda root: pytest.fail("the whole pending directory must not be read"))
    rest = world.step(max_packs=50)
    assert not list((world.spool / "state" / "pending").glob("*.json"))
