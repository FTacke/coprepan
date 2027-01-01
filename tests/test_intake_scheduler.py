"""Unattended operation (CPD-0093), offline: the slots and their states, and whole ticks against a real temporary git
repository. The plan and the record a tick writes go through the functions the start uses; a failed start is the real
``intake_operator.command_start`` with a test suite that fails.

It arms nothing real, registers no task and starts no intake: the start is a stand-in process here, and the task a text.
"""

from __future__ import annotations

import contextlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from coprepan import candidate_filter, core_pipeline, intake as I, intake_schedule as S, policy as P, registry as R, storage_roots
from coprepan.canonical import record_json, sha256_bytes

REPO = Path(__file__).resolve().parents[1]
BERLIN = ZoneInfo("Europe/Berlin")
EVALUATION = "docs/intake/qualification/q1_mxni_a_evaluation_acq1-20261230T135005001865Z-1efd8e12b67e.json"
BASE_OUTLETS = ("ar_clarin", "ar_infobae", "bo_el_deber")
ADDED = "mx_am"
RELEASE, SCHEDULE, SET = "config/intake/releases/test.json", "config/intake/schedules/2027-Q1.json", "config/intake/collection/2027-Q1.json"
FIRST, SECOND, THIRD = "q1-20270108T0800", "q1-20270111T0800", "q1-20270115T0800"


def load_scheduler():
    spec = importlib.util.spec_from_file_location("intake_scheduler_under_test", REPO / "scripts" / "intake_scheduler.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module                       # a dataclass of the module looks itself up
    spec.loader.exec_module(module)
    return module


sched = load_scheduler()
tool = sched.tool
REAL_STOCK_GATE = tool.require_fresh_stock            # the fixture puts a stand-in in its place


def at(day: str, clock: str = "08:05") -> datetime:
    return datetime.fromisoformat(f"{day}T{clock}:00").replace(tzinfo=BERLIN).astimezone(timezone.utc)


def git(repository, *arguments) -> str:
    return subprocess.run(["git", *arguments], cwd=repository, text=True, capture_output=True, check=True, encoding="utf-8").stdout.strip()


def committed_schedule() -> dict:
    return json.loads((REPO / SCHEDULE).read_text(encoding="utf-8"))


# --- the pure part -------------------------------------------------------------------------------------------------


def test_the_committed_schedule_has_its_slots_and_an_end_is_elapsed_time_across_the_change_of_the_clocks():
    found = S.slots(committed_schedule())
    assert [s.intake_id for s in found[:3]] == [FIRST, SECOND, THIRD] and len(found) == 24
    assert all(a.end <= b.start for a, b in zip(found, found[1:]))
    march = next(s for s in found if s.intake_id == "q1-20270325T2000")
    assert march.end - march.start.astimezone(timezone.utc) == timedelta(hours=72)
    assert march.as_record()["end"] == "2027-03-28T21:00:00+02:00"
    assert found[0].hours == 60 and found[0].plan_path == f"config/intake/plans/{FIRST}.json"
    overlapping = committed_schedule()
    overlapping["exceptions"].append({"date": "2027-01-09", "time": "08:00", "hours": 24})
    with pytest.raises(I.IntakeStopped, match="overlap"):
        S.validate_schedule(overlapping)


def state(status, finalized=None, **more):
    return {"status": status, "finalized": finalized, **more}


@pytest.mark.parametrize("facts, now, expected", [
    ({}, at("2027-01-07"), S.UPCOMING),
    ({}, at("2027-01-08"), S.OPEN),
    ({"written_seconds": 215000}, at("2027-01-08", "09:00"), S.WRITTEN),
    ({"written_seconds": 215000}, at("2027-01-08", "14:00"), S.MISSED),                     # would end more than 4 h after the slot
    ({}, at("2027-01-10", "08:30"), S.MISSED),                                              # under 12 h left
    ({"armed": True}, at("2027-01-08"), S.FAILED_START),
    ({"armed": True, "starting": True}, at("2027-01-08"), S.STARTING),
    ({"armed": True, "repeatable": True, "written_seconds": 215000}, at("2027-01-08", "08:20"), S.REPEATABLE),
    ({"armed": True, "repeatable": True, "written_seconds": 215000, "starting": True}, at("2027-01-08", "08:20"), S.STARTING),
    ({"armed": True, "repeatable": True}, at("2027-01-08", "08:20"), S.FAILED_START),      # no written window of the scheduler to repeat
    # without the time for a repetition the slot is a failed one, never a missed one
    ({"armed": True, "repeatable": True, "written_seconds": 215000}, at("2027-01-08", "14:00"), S.FAILED_START),
    ({"armed": True, "repeatable": True, "written_seconds": 3600}, at("2027-01-10", "08:30"), S.FAILED_START),
    ({"intake_state": state(I.BLOCKED, {"at": None}), "armed": True, "repeatable": True, "written_seconds": 215000}, at("2027-01-08"), S.FAILED_START),
    ({"intake_state": state(I.RUNNING), "armed": True}, at("2027-01-08"), S.RUNNING),
    ({"intake_state": state(I.COMPLETED)}, at("2027-01-11"), S.CLOSING),
    ({"intake_state": state(I.COMPLETED, {"at": "x"})}, at("2027-01-11"), S.DONE),
    ({"intake_state": state(I.BLOCKED, {"at": "x"})}, at("2027-01-09"), S.ENDED_EARLY),
    ({"intake_state": state(I.BLOCKED, {"at": None})}, at("2027-01-08"), S.FAILED_START),   # a start that never began
    ({"unreadable": True}, at("2027-01-08"), S.UNREADABLE),
])
def test_the_state_of_a_slot_follows_from_facts(facts, now, expected):
    slot = S.slots(committed_schedule())[0]
    assert S.slot_state(slot, now, minimum_hours=12, maximum_overrun_hours=4, **facts)[0] == expected


def test_two_failed_starts_in_a_row_are_counted_until_a_window_runs_or_a_person_answers():
    rows = lambda *states: [{"intake_id": f"s{n}", "state": s} for n, s in enumerate(states)]  # noqa: E731
    assert S.failed_starts_in_a_row(rows(S.FAILED_START, S.MISSED, S.FAILED_START, S.UPCOMING), []) == ["s0", "s2"]
    assert S.failed_starts_in_a_row(rows(S.FAILED_START, S.DONE, S.FAILED_START), []) == ["s2"]
    assert S.failed_starts_in_a_row(rows(S.FAILED_START, S.FAILED_START), ["s0", "s1"]) == []


def test_a_slot_counts_once_as_a_failed_start_from_its_first_failure_on():
    row = lambda n, state, attempts=1: {"intake_id": f"s{n}", "state": state, "attempts": attempts}  # noqa: E731
    assert S.failed_starts_in_a_row([row(0, S.FAILED_START, 2)], []) == ["s0#2"]
    for pending in (S.REPEATABLE, S.WAITING):                                                   # its repetition is due or waits
        assert S.failed_starts_in_a_row([row(0, S.FAILED_START, 2), row(1, pending)], []) == ["s0#2", "s1"]
    assert S.failed_starts_in_a_row([row(0, S.FAILED_START), row(1, S.WAITING, 0)], []) == ["s0"]      # waits and was never armed
    assert S.failed_starts_in_a_row([row(0, S.FAILED_START), row(1, S.RUNNING, 2)], []) == []          # the repetition ran
    assert S.failed_starts_in_a_row([row(0, S.FAILED_START, 2)], ["s0"]) == ["s0#2"]                   # answered after the first failure only


def test_the_permissions_are_the_sentences_of_the_committed_release():
    released = json.loads((REPO / "config" / "intake" / "releases" / "2027-Q1.json").read_text(encoding="utf-8"))["conditions"]
    assert S.SCHEDULER_CONDITION in released and S.REPEAT_CONDITION in released


# --- the world of a tick -------------------------------------------------------------------------------------------


def policy_version() -> str:
    return P.load_policy()["policy_version"]


def release_record(outlets=(*BASE_OUTLETS, ADDED), **changes) -> dict:
    record = {
        "schema": "coprepan-quarter-release/v1", "release_id": "QR-TEST", "issued_by": "An Operator", "issued_on": "2027-01-02", "issued_to": "an agent",
        "quarter": "2027-Q1", "valid_from": "2027-01-04", "valid_until": "2027-03-31", "policy_versions": [policy_version()],
        "source": {"commission": "a test commission"},
        "limits": {"windows_max": 28, "total_requests_quarter": 850000, "per_window": {
            "duration_seconds": 259200, "item_requests_per_origin": 800, "item_requests_per_outlet": 720, "item_requests_per_outlet_hour": 360,
            "requests_per_window": 20000, "total_requests": 40000, "transport_requests_per_origin": 1000, "transport_requests_per_outlet": 900}},
        "outlets": list(outlets), "conditions": [S.SCHEDULER_CONDITION]}
    record.update(changes)
    return record


def write(work: Path, relative: str, value) -> None:
    path = work / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(value if isinstance(value, bytes) else record_json(value))


def commit(world, message="a change", push=True) -> None:
    git(world.work, "add", "-A")
    git(world.work, "commit", "-q", "-m", message)
    if push:
        git(world.work, "push", "-q", "origin", "main")


def collection_set(**changes) -> dict:
    value = {"schema": "coprepan-collection-set/v1", "quarter": "2027-Q1", "base_plan": "config/intake/plans/base.json", "drop": [],
             "add": [{"outlet_id": ADDED, "evaluations": [EVALUATION], "admitted_on": "2026-12-30", "basis": "test"}],
             "budget": {"target_body_words_per_country": 2500000}, "poll_seconds": {}, "item_allowances": {"ar_clarin": 700}}
    value.update(changes)
    return value


class Start:
    """Stands for the process of ``intake_operator.py start``. ``how``: run, refuse, fail (armed, then disarmed) or die."""

    def __init__(self, world):
        self.world, self.how, self.commands = world, "run", []

    def __call__(self, command, log, cwd):
        self.commands.append(command)
        world, how = self.world, self.how
        record_path = Path(command[-1])
        intake_id = record_path.stem.split("_", 1)[1]

        def wait():
            with open(log, "a", encoding="utf-8") as out, contextlib.redirect_stdout(out):
                if how == "refuse":
                    print("STOPPED: the workspace is RESUMABLE, not CLEAN")
                    return 1
                # the files the scheduler wrote pass the gate the start itself applies
                _, plan, _, _ = tool.authorized_plan(world.run, world.work, record_path, world.clock[0].astimezone().date())
                print("Arming under DIA: the record covers exactly this intake.")
                tool.O.set_switch("enabled", world.work / tool.POLICY_RELATIVE)
                git(world.work, "commit", "-q", "-m", f"Arm the intake {intake_id}: external_acquisition enabled (CPD-0029)", "--", tool.POLICY_RELATIVE)
                if how == "die":
                    raise PowerCut
                if how == "fail":
                    tool.disarm(world.run, world.work, intake_id)
                    print("STOPPED: the test suite did not pass")
                    return 1
                git(world.work, "push", "-q", "origin", "main")
                state_dir = tool.state_directory(world.runtime, intake_id)
                state_dir.mkdir(parents=True)
                I.write_state(state_dir, I.initial_state(plan, started_at=world.clock[0], baseline={}))
                return 0

        return SimpleNamespace(pid=4711, wait=wait)


class PowerCut(BaseException):
    pass


@pytest.fixture
def world(tmp_path, monkeypatch):
    for name in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(name, "A Tester")
    for name in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(name, "tester@example.test")
    remote, work, runtime = tmp_path / "origin.git", tmp_path / "work", tmp_path / "runtime"
    subprocess.run(["git", "init", "-q", "--bare", "--initial-branch=main", str(remote)], check=True)
    subprocess.run(["git", "clone", "-q", str(remote), str(work)], check=True, capture_output=True)
    git(work, "checkout", "-q", "-b", "main")
    git(work, "config", "core.autocrlf", "false")
    (work / "config").mkdir()
    for name in ("outlet_registry.json", "candidate_rules.json", "acquisition_policy.json", "schedule_policy.json", "crawler_identity.json"):
        shutil.copyfile(REPO / "config" / name, work / "config" / name)
    tool.O.set_switch("disabled", work / "config" / "acquisition_policy.json")
    base = json.loads((REPO / "config" / "intake" / "plans" / "in8-20261219-72h.json").read_text(encoding="utf-8"))
    base["outlets"] = [o for o in base["outlets"] if o["outlet_id"] in BASE_OUTLETS]
    write(work, "config/intake/plans/base.json", base)
    write(work, EVALUATION, (REPO / EVALUATION).read_bytes())
    write(work, SET, collection_set())
    write(work, RELEASE, release_record())
    schedule = committed_schedule()
    schedule["release"] = {"record": RELEASE, "sha256": sha256_bytes((work / RELEASE).read_bytes())}
    write(work, SCHEDULE, schedule)
    (work / "config" / "intake" / "authorizations").mkdir(parents=True)
    runtime.mkdir()
    world = SimpleNamespace(work=work, remote=remote, runtime=runtime, run=tool.make_runner(work), clock=[at("2027-01-08")], holds={}, alive={}, tasks=True)
    commit(world, "set up")

    def loader(repository, need_preservation=False):
        environment = SimpleNamespace(
            workspace=core_pipeline.Workspace(runtime), registry=R.load_registry(repository / "config" / "outlet_registry.json"),
            policy=P.load_policy(repository / "config" / "acquisition_policy.json"),
            candidate_rules=candidate_filter.load_rules(repository / "config" / "candidate_rules.json"), resource_policy=None)
        return environment, {"RUNTIME": runtime}

    world.loader, world.start = loader, Start(world)
    world.machine = sched.Machine(run=world.run, loader=loader, clock=lambda: world.clock[0], launch=world.start, born=lambda pid: world.alive.get(pid),
                                  holds=lambda environment: world.holds,           # the task of an intake: registered with its state
                                  task_exists=lambda intake_id: world.tasks and (runtime / "intake" / intake_id).exists())
    monkeypatch.setattr(tool, "require_fresh_stock", lambda plan, runtime, now: None)
    monkeypatch.setattr(tool, "stay_awake", lambda: None)
    return world


def tick(world, when: datetime | None = None) -> dict:
    if when:
        world.clock[0] = when
    assert sched.run_tick(world.work, world.machine, SCHEDULE) == 0, (world.runtime / "scheduler" / "scheduler.log").read_text(encoding="utf-8")
    return json.loads((world.runtime / "scheduler" / "status.json").read_text(encoding="utf-8"))


def row(status: dict, intake_id: str = FIRST) -> dict:
    return next(r for r in status["slots"] if r["intake_id"] == intake_id)


def switch(world) -> str:
    return tool.O.switch_state(policy=world.work / tool.POLICY_RELATIVE)


def plans(world) -> list[str]:
    return sorted(p.name for p in (world.work / "config" / "intake" / "plans").glob("q1-*.json"))


def plan_of(world, intake_id: str = FIRST) -> dict:
    return json.loads((world.work / "config" / "intake" / "plans" / f"{intake_id}.json").read_text(encoding="utf-8"))


def test_a_tick_writes_one_window_commits_its_two_files_and_calls_the_start_unchanged_once(world):
    status = tick(world)
    assert row(status)["state"] == S.RUNNING and status["current_slot"]["intake_id"] == FIRST
    record_path = f"config/intake/authorizations/2027-01-08_{FIRST}.json"
    assert world.start.commands == [[tool.console_interpreter(), "-X", "utf8", str(world.work / "scripts" / "intake_operator.py"), "start",
                                     "--authorization", str(world.work / record_path)]]
    window = git(world.work, "log", "--format=%H", "--", record_path)
    assert git(world.work, "show", "--name-only", "--format=", window).splitlines() == [record_path, f"config/intake/plans/{FIRST}.json"]
    assert S.TRAILER in git(world.work, "show", "-s", "--format=%B", window).splitlines()
    plan, record = plan_of(world), json.loads((world.work / record_path).read_text(encoding="utf-8"))
    assert plan["budget"]["duration_seconds"] == 59 * 3600 and plan["budget"]["total_requests"] == 20000 and plan["budget"]["requests_per_window"] == 10000
    assert [o["outlet_id"] for o in plan["outlets"]] == sorted((*BASE_OUTLETS, ADDED))
    assert record["issued_by"] == "An Operator" and record["source"]["quarter_release"]["record"] == RELEASE and record["valid_until"] == "2027-01-10"   # the day of the latest start
    assert status["windows"] == {"used": 1, "released": 28} and status["requests"] == {"authorised": 20000, "released": 850000}
    assert status["scheduler"]["needs_a_person"] is False and status["next_slot"]["ready"] is None

    head = git(world.work, "rev-parse", "HEAD")
    again = tick(world, at("2027-01-08", "08:20"))
    assert row(again)["state"] == S.RUNNING and len(world.start.commands) == 1 and git(world.work, "rev-parse", "HEAD") == head and switch(world) == "enabled"
    world.tasks = False
    assert "without its scheduled task" in tick(world)["scheduler"]["reason"]


def no_release(world):
    schedule = json.loads((world.work / SCHEDULE).read_text(encoding="utf-8"))
    write(world.work, SCHEDULE, {**schedule, "release": None})
    commit(world)


def release_as(value):
    def change(world):
        other = f"config/intake/releases/{len(value['conditions'])}-{value['valid_from']}.json"
        write(world.work, other, value)
        schedule = json.loads((world.work / SCHEDULE).read_text(encoding="utf-8"))
        write(world.work, SCHEDULE, {**schedule, "release": {"record": other, "sha256": sha256_bytes((world.work / other).read_bytes())}})
        commit(world)
    return change


def edited_release(world):
    (world.work / RELEASE).write_bytes((world.work / RELEASE).read_bytes() + b"\n")
    commit(world, "the release was edited")


def dirty(world):
    write(world.work, "docs/someone.md", b"work in progress\n")


def unpushed(world):
    write(world.work, "docs/someone.md", b"a commit\n")
    commit(world, "not pushed", push=False)


def armed_by_another(world):
    tool.O.set_switch("enabled", world.work / tool.POLICY_RELATIVE)
    git(world.work, "commit", "-q", "-m", "Arm the canary of another session", "--", tool.POLICY_RELATIVE)
    git(world.work, "push", "-q", "origin", "main")


def unfinished_intake(world):
    write(world.runtime, "intake/q1w1-test/state.json", {"status": "RUNNING", "finalized": None})


@pytest.mark.parametrize("change, said", [
    (no_release, "names no quarter release"),
    (release_as(release_record(conditions=[])), "does not let the scheduled task write windows"),
    (release_as(release_record(valid_from="2027-02-01")), "valid from 2027-02-01"),
    (edited_release, "written and committed once"),
    (dirty, "not clean"),
    (unpushed, "pushes only its own"),
    (armed_by_another, "the switch is `enabled`"),
    (unfinished_intake, "another intake is not finished"),
])
def test_an_unmet_precondition_is_waited_for_and_nothing_is_written_started_or_disarmed(world, change, said):
    change(world)
    head, before = git(world.work, "rev-parse", "HEAD"), switch(world)
    status = tick(world)
    assert row(status)["state"] == S.WAITING and said in row(status)["reason"]
    assert plans(world) == [] and world.start.commands == [] and switch(world) == before and git(world.work, "rev-parse", "HEAD") == head


def test_a_stale_stock_waits_and_the_next_tick_goes_on_with_the_real_gate_of_the_start(world, monkeypatch):
    monkeypatch.setattr(tool, "require_fresh_stock", REAL_STOCK_GATE)
    status = tick(world)
    assert "scientific stock" in row(status)["reason"] and plans(world) == []
    monkeypatch.setattr(tool, "require_fresh_stock", lambda plan, runtime, now: None)
    assert row(tick(world, at("2027-01-08", "08:20")))["state"] == S.RUNNING


def test_a_workspace_below_its_disk_floor_waits_and_asks_for_a_person(world, monkeypatch):
    from coprepan import resource_policy

    monkeypatch.setattr(resource_policy, "free_space_refusal", lambda role, path, policy: f"{role}: below the floor")
    loader = world.loader

    def with_a_policy(repository, need_preservation=False):
        environment, roles = loader(repository)
        environment.resource_policy = SimpleNamespace(local_first=None)
        return environment, roles

    world.machine.loader = with_a_policy
    status = tick(world)
    assert row(status)["reason"] == "RUNTIME: below the floor" and status["scheduler"]["needs_a_person"] and plans(world) == []


def test_the_status_is_published_before_the_start_takes_its_time(world):
    seen = []

    def launch(command, log, cwd):
        seen.append(json.loads((world.runtime / "scheduler" / "status.json").read_text(encoding="utf-8")))
        return world.start(command, log, cwd)

    world.machine.launch = launch
    assert row(tick(world))["state"] == S.RUNNING and seen[0]["current_slot"]["state"] == S.STARTING


def test_a_late_start_is_shortened_and_too_late_is_missed_without_a_file(world):
    dirty(world)
    assert row(tick(world, at("2027-01-09", "08:05")))["state"] == S.WAITING
    assert tick(world, at("2027-01-09", "12:00"))["scheduler"]["needs_a_person"] is True      # it has waited for hours
    (world.work / "docs" / "someone.md").unlink()
    missed = tick(world, at("2027-01-10", "08:30"))
    assert row(missed)["state"] == S.MISSED and plans(world) == [] and world.start.commands == []
    assert row(tick(world, at("2027-01-12", "07:59")), SECOND)["state"] == S.RUNNING
    assert plan_of(world, SECOND)["budget"]["duration_seconds"] == 48 * 3600


def test_a_start_refused_before_arming_is_tried_again_with_the_same_record(world):
    world.start.how = "refuse"
    status = tick(world)
    assert row(status)["state"] == S.WAITING and "refused before arming" in row(status)["reason"] and "not CLEAN" in row(status)["reason"]
    head = git(world.work, "rev-parse", "HEAD")
    world.start.how = "run"
    assert row(tick(world, at("2027-01-08", "08:20")))["state"] == S.RUNNING
    assert len(world.start.commands) == 2 and world.start.commands[0] == world.start.commands[1]
    assert git(world.work, "log", "--format=%s", f"{head}..HEAD").startswith(f"Arm the intake {FIRST}:") and plans(world) == [f"{FIRST}.json"]


def the_real_start_with_a_failing_suite(world):
    """``intake_operator.command_start`` itself, as the child would run it; only the test suite is made to fail."""
    def launch(command, log, cwd):
        def run(*line, capture=False):
            if "pytest" in line:
                raise tool.Stop("the test suite did not pass")
            return world.run(*line, capture=capture)

        def wait():
            with open(log, "a", encoding="utf-8") as out, contextlib.redirect_stdout(out):
                return tool.command_start(SimpleNamespace(authorization=Path(command[-1])), world.work, run,
                                          today=world.clock[0].astimezone().date(), loader=world.loader)
        return SimpleNamespace(pid=4712, wait=wait)
    return launch


def test_a_failure_after_arming_closes_the_slot_and_two_in_a_row_wait_for_a_person(world, monkeypatch):
    monkeypatch.setattr(storage_roots, "workstation_environment", lambda *a, **k: {})
    world.machine.launch = the_real_start_with_a_failing_suite(world)
    status = tick(world)
    log = (world.runtime / "scheduler" / f"start_{FIRST}.log").read_text(encoding="utf-8")
    assert row(status)["state"] == S.FAILED_START and "the test suite did not pass" in row(status)["reason"], log
    assert switch(world) == "disabled" and git(world.work, "rev-parse", "HEAD") == git(world.work, "rev-parse", "origin/main")
    head = git(world.work, "rev-parse", "HEAD")
    assert row(tick(world, at("2027-01-08", "08:20")))["state"] == S.FAILED_START and git(world.work, "rev-parse", "HEAD") == head    # no second attempt

    assert row(tick(world, at("2027-01-11")), SECOND)["state"] == S.FAILED_START                  # the next slot is a window of its own
    third = tick(world, at("2027-01-15"))
    assert row(third, THIRD)["state"] == S.WAITING and third["scheduler"]["needs_a_person"] and f"{THIRD}.json" not in plans(world)
    ctx = sched.context(world.work, world.machine, SCHEDULE)
    assert sched.resume(ctx, "the suite is repaired") == [FIRST, SECOND]
    world.machine.launch = world.start
    assert row(tick(world, at("2027-01-15", "08:20")), THIRD)["state"] == S.RUNNING


# --- the one repetition of a start that stopped before any publisher request ---------------------------------------


def permitting(world) -> None:
    release_as(release_record(conditions=[S.SCHEDULER_CONDITION, S.REPEAT_CONDITION]))(world)


def armings(world, intake_id: str = FIRST) -> int:
    return sum(line.startswith(f"Arm the intake {intake_id}:") for line in git(world.work, "log", "--format=%s").splitlines())


def marker_of(world, intake_id: str = FIRST) -> Path:
    return world.runtime / "scheduler" / f"start_{intake_id}.json"


def test_a_failed_start_is_repeated_once_with_the_same_record_and_the_real_start_takes_it(world, monkeypatch):
    monkeypatch.setattr(storage_roots, "workstation_environment", lambda *a, **k: {})
    permitting(world)
    world.machine.launch = the_real_start_with_a_failing_suite(world)
    first = tick(world)
    assert (row(first)["state"], row(first)["attempts"]) == (S.REPEATABLE, 1) and "the test suite did not pass" in row(first)["repetition"]
    assert first["scheduler"]["needs_a_person"] is False and switch(world) == "disabled"
    record = world.work / "config" / "intake" / "authorizations" / f"2027-01-08_{FIRST}.json"
    bytes_before = record.read_bytes()
    assert "except the one repetition" in json.loads(bytes_before)["conditions"][0]

    second = tick(world, at("2027-01-08", "08:20"))
    log = (world.runtime / "scheduler" / f"start_{FIRST}.log").read_text(encoding="utf-8")
    assert log.count("Running the full test suite on the arming commit") == 2, log          # no gate of the start refuses the same record
    assert (row(second)["state"], row(second)["attempts"]) == (S.FAILED_START, 2) and row(second)["repetition"].startswith("used:")
    assert armings(world) == 2 and record.read_bytes() == bytes_before and plans(world) == [f"{FIRST}.json"]
    assert switch(world) == "disabled" and git(world.work, "rev-parse", "HEAD") == git(world.work, "rev-parse", "origin/main")
    assert second["scheduler"]["needs_a_person"] is False                                   # one slot failed, not two
    head = git(world.work, "rev-parse", "HEAD")
    assert row(tick(world, at("2027-01-08", "08:35")))["state"] == S.FAILED_START and git(world.work, "rev-parse", "HEAD") == head   # no third

    # the next slot fails once: two slots in a row, and its repetition waits for a person
    stopped = tick(world, at("2027-01-11"))
    assert (row(stopped, SECOND)["state"], row(stopped, SECOND)["attempts"]) == (S.REPEATABLE, 1) and stopped["scheduler"]["needs_a_person"]
    held = tick(world, at("2027-01-11", "08:20"))
    assert row(held, SECOND)["state"] == S.WAITING and "2 starts in a row failed" in row(held, SECOND)["reason"] and armings(world, SECOND) == 1
    ctx = sched.context(world.work, world.machine, SCHEDULE)
    assert sched.resume(ctx, "the suite is repaired") == [f"{FIRST}#2", SECOND]
    world.machine.launch = world.start
    ran = tick(world, at("2027-01-11", "08:35"))
    assert (row(ran, SECOND)["state"], row(ran, SECOND)["attempts"]) == (S.RUNNING, 2) and row(ran, SECOND)["repetition"].startswith("used:")


def test_a_repetition_refused_before_arming_is_still_due(world):
    permitting(world)
    world.start.how = "fail"
    tick(world)
    world.start.how = "refuse"
    refused = tick(world, at("2027-01-08", "08:20"))
    assert (row(refused)["state"], row(refused)["attempts"]) == (S.WAITING, 1) and "refused before arming" in row(refused)["reason"]
    assert "the test suite did not pass" in row(refused)["repetition"]                    # why the first start stopped, not the refusal
    world.start.how = "run"
    ran = tick(world, at("2027-01-08", "08:35"))
    assert (row(ran)["state"], row(ran)["attempts"]) == (S.RUNNING, 2) and len(world.start.commands) == 3 and len(set(map(tuple, world.start.commands))) == 1


def an_intake_state_directory(world):
    tool.state_directory(world.runtime, FIRST).mkdir(parents=True)


def a_task_of_the_intake(world):
    world.machine.task_exists = lambda intake_id: True


def a_baseline_once_frozen(world):
    baseline = f"docs/intake/BASELINE_FROZEN_2027-01-08_{FIRST}.json"
    write(world.work, baseline, b"{}\n")
    commit(world, "a baseline")
    (world.work / baseline).unlink()                                      # gone from the tree, still in the history
    commit(world, "removed")


def armed_again_by_a_session(world):
    tool.O.set_switch("enabled", world.work / tool.POLICY_RELATIVE)
    git(world.work, "commit", "-q", "-m", f"Arm the intake {FIRST}: external_acquisition enabled (CPD-0029)", "--", tool.POLICY_RELATIVE)
    tool.disarm(world.run, world.work, FIRST)


def no_record_of_the_launch(world):
    marker_of(world).unlink()


def marker_with(**changes):
    def change(world):
        marker = json.loads(marker_of(world).read_text(encoding="utf-8"))
        marker_of(world).write_bytes(record_json({**marker, **changes}))
    return change


@pytest.mark.parametrize("change, said", [
    (an_intake_state_directory, "an intake state exists"),
    (a_task_of_the_intake, "a scheduled task of this intake exists"),
    (a_baseline_once_frozen, "a baseline was frozen"),
    (armed_again_by_a_session, "(recorded: 1, in git: 2)"),
    (no_record_of_the_launch, "no record of its own launch"),
    (marker_with(armed_commit="0" * 40), "not the one of the scheduler's own start"),
    (marker_with(returncode=2), "did not disarm cleanly"),
    (marker_with(returncode=None), "not proven that the start process ended"),
])
def test_without_the_proof_there_is_no_repetition(world, change, said):
    permitting(world)
    world.start.how = "fail"
    assert row(tick(world))["state"] == S.REPEATABLE
    change(world)
    world.start.how = "run"
    status = tick(world, at("2027-01-08", "08:20"))
    assert row(status)["state"] == S.FAILED_START and said in row(status)["repetition"], row(status)
    assert len(world.start.commands) == 1 and switch(world) == "disabled"


def test_a_permission_that_came_after_the_window_was_written_repeats_nothing(world):
    world.start.how = "fail"
    assert row(tick(world))["repetition"] == "none: the release does not permit a repetition"
    permitting(world)
    status = tick(world, at("2027-01-08", "08:20"))
    assert row(status)["state"] == S.FAILED_START and "does not carry" in row(status)["repetition"] and len(world.start.commands) == 1


def test_a_due_repetition_waits_for_a_clean_published_disarmed_checkout(world):
    permitting(world)
    world.start.how = "fail"
    tick(world)
    world.start.how = "run"
    ctx = sched.context(world.work, world.machine, SCHEDULE)
    assert sched.not_disarmed_now(ctx) is None
    dirty(world)
    assert "not clean" in sched.not_disarmed_now(ctx)
    waiting = tick(world, at("2027-01-08", "08:20"))
    assert (row(waiting)["state"], row(waiting)["attempts"]) == (S.WAITING, 1) and "not clean" in row(waiting)["reason"] and len(world.start.commands) == 1
    commit(world, "not pushed", push=False)
    assert "HEAD is not origin/main" in sched.not_disarmed_now(ctx)
    git(world.work, "push", "-q", "origin", "main")
    tool.O.set_switch("enabled", world.work / tool.POLICY_RELATIVE)
    git(world.work, "commit", "-q", "-m", "Arm the canary of another session", "--", tool.POLICY_RELATIVE)
    git(world.work, "push", "-q", "origin", "main")
    assert "in the file" in sched.not_disarmed_now(ctx)
    tool.disarm(world.run, world.work, "canary")
    assert row(tick(world, at("2027-01-08", "08:35")))["state"] == S.RUNNING and len(world.start.commands) == 2


def test_a_repetition_keeps_to_the_slot_and_a_slot_without_the_time_stays_failed(world):
    permitting(world)
    world.start.how = "fail"
    tick(world)
    world.start.how = "run"
    status = tick(world, at("2027-01-08", "14:00"))                      # the written window would end more than 4 h after the slot
    assert row(status)["state"] == S.FAILED_START and row(status)["repetition"] == "none: no time is left in the slot" and len(world.start.commands) == 1
    ctx = sched.context(world.work, world.machine, SCHEDULE)
    assert S.failed_starts_in_a_row(sched.rows_at(ctx, at("2027-01-12")), []) == [FIRST]          # after its slot it is still a failed start


def test_a_start_ended_by_a_power_cut_is_disarmed_and_repeated_once_its_process_is_gone(world):
    permitting(world)
    world.start.how = "die"
    world.alive[4711] = 1000
    with pytest.raises(PowerCut):
        sched.run_tick(world.work, world.machine, SCHEDULE)
    assert row(tick(world, at("2027-01-08", "08:20")))["state"] == S.STARTING and len(world.start.commands) == 1
    world.alive.clear()
    world.start.how = "run"
    status = tick(world, at("2027-01-08", "09:00"))                      # disarmed and, proven not to have asked anything, repeated
    assert (row(status)["state"], row(status)["attempts"]) == (S.RUNNING, 2) and len(world.start.commands) == 2
    assert "ended without disarming" in row(status)["repetition"]


def test_a_start_ended_by_a_power_cut_is_disarmed_and_its_slot_closed(world):
    world.start.how = "die"
    world.alive[4711] = 1000                                            # the instant the launched process was created
    with pytest.raises(PowerCut):
        sched.run_tick(world.work, world.machine, SCHEDULE)
    assert switch(world) == "enabled"
    still = tick(world, at("2027-01-08", "08:20"))                      # the start still runs: it keeps its switch
    assert row(still)["state"] == S.STARTING and switch(world) == "enabled"
    world.alive[4711] = 2000                                            # gone: another process has its id now
    status = tick(world, at("2027-01-08", "09:00"))
    assert switch(world) == "disabled" and git(world.work, "rev-parse", "HEAD") == git(world.work, "rev-parse", "origin/main")
    assert row(status)["state"] == S.FAILED_START and len(world.start.commands) == 1


def test_an_arming_the_scheduler_did_not_launch_is_never_disarmed(world):
    world.start.how = "refuse"
    tick(world)                                                         # the record is written; the launch was refused
    tool.O.set_switch("enabled", world.work / tool.POLICY_RELATIVE)     # then a session starts the same record by hand
    git(world.work, "commit", "-q", "-m", f"Arm the intake {FIRST}: external_acquisition enabled (CPD-0029)", "--", tool.POLICY_RELATIVE)
    head = git(world.work, "rev-parse", "HEAD")
    tick(world, at("2027-01-08", "08:20"))
    assert switch(world) == "enabled" and git(world.work, "rev-parse", "HEAD") == head and len(world.start.commands) == 1


def test_a_write_that_was_interrupted_is_finished_with_exactly_the_recorded_bytes(world):
    ctx = sched.context(world.work, world.machine, SCHEDULE)
    plan, record = sched.build_window(ctx, ctx.slots[0], world.clock[0])
    files = {ctx.slots[0].plan_path: record_json(plan).decode("utf-8"), ctx.slots[0].record_path: record_json(record).decode("utf-8")}
    sched.keep(ctx, sched.PENDING_WRITE, {"intake_id": FIRST, "release_id": "QR-TEST", "files": files})
    write(world.work, ctx.slots[0].plan_path, files[ctx.slots[0].plan_path].encode("utf-8"))       # the process ended after the first file
    status = tick(world, at("2027-01-08", "08:20"))
    assert row(status)["state"] == S.RUNNING and plan_of(world) == plan                            # not derived again
    assert git(world.work, "status", "--porcelain") == ""


def test_a_rejected_push_of_the_window_is_repeated_and_nothing_is_forced(world):
    git(world.work, "config", "remote.origin.pushurl", str(world.work.parent / "nowhere.git"))
    status = tick(world)
    assert "push" in row(status)["reason"] and world.start.commands == [] and plans(world) == [f"{FIRST}.json"]
    write(world.work, "docs/someone.md", b"another session commits on top\n")
    commit(world, "theirs, not pushed", push=False)
    git(world.work, "config", "--unset", "remote.origin.pushurl")
    theirs = tick(world, at("2027-01-08", "08:15"))
    assert "pushes only its own" in row(theirs)["reason"] and git(world.work, "rev-list", "--count", "origin/main..HEAD") == "2"
    git(world.work, "push", "-q", "origin", "HEAD~1:main")                      # the window commit alone, as if the person did it
    git(world.work, "reset", "-q", "--hard", "HEAD~1")
    assert row(tick(world, at("2027-01-08", "08:20")))["state"] == S.RUNNING and plans(world) == [f"{FIRST}.json"]


def test_held_outlets_are_left_out_and_an_outlet_enters_only_when_it_is_in_the_set_and_in_the_release(world):
    world.holds = {"https://www.infobae.com": "forbidden"}
    tick(world)
    plan = plan_of(world)
    assert [o["outlet_id"] for o in plan["outlets"]] == ["ar_clarin", "bo_el_deber", ADDED]
    assert "held" in plan["derived_from"]["held_outlets"]["ar_infobae"]
    assert plan["quota"]["quarter"] == "2027-Q1" and plan["budget"]["ceiling_body_words_per_country"] == 3_000_000
    ctx = sched.context(world.work, world.machine, SCHEDULE)
    quota = {"version": "quota-sampling/1", "outlet_exponent": 0.5}
    write(world.work, SET, collection_set(quota=quota))
    only = sched.derive_window(ctx, ctx.slots[1], at("2027-01-11"), {}, list(BASE_OUTLETS))       # in the set, not in the release
    assert only["derived_from"]["not_in_release"] == [ADDED] and only["quota"] == quota
    write(world.work, SET, collection_set(add=[]))
    both = sched.derive_window(ctx, ctx.slots[1], at("2027-01-11"), {}, [*BASE_OUTLETS, ADDED])   # in the release, not in the set
    assert ADDED not in [o["outlet_id"] for o in both["outlets"]]


def test_the_release_bounds_the_number_of_windows(world):
    limits = release_record()["limits"]
    release_as(release_record(limits={**limits, "windows_max": 1}, conditions=[S.SCHEDULER_CONDITION, "one window"]))(world)
    tick(world)
    state_file = tool.state_directory(world.runtime, FIRST) / "state.json"
    I.write_state(state_file.parent, {**I.read_state(state_file.parent), "status": I.COMPLETED, "finalized": {"at": "2027-01-10T00:00:00Z"}})
    tool.disarm(world.run, world.work, FIRST)
    status = tick(world, at("2027-01-11"))
    assert "allows 1 windows" in row(status, SECOND)["reason"] and plans(world) == [f"{FIRST}.json"] and row(status)["state"] == S.DONE


def test_check_says_whether_a_slot_could_start_and_writes_nothing(world, capsys):
    world.clock[0] = at("2027-01-06", "12:00")
    head = git(world.work, "rev-parse", "HEAD")
    assert sched.main(["check", "--schedule", SCHEDULE], repository=world.work, machine=world.machine) == 0
    said = json.loads(capsys.readouterr().out)
    assert said["ready"] and said["slot"]["intake_id"] == FIRST and said["plan"]["outlets"] == 4
    assert git(world.work, "rev-parse", "HEAD") == head and plans(world) == [] and not (world.runtime / "scheduler" / "status.json").exists()
    no_release(world)
    assert sched.main(["check", "--schedule", SCHEDULE], repository=world.work, machine=world.machine) == 1
    said = json.loads(capsys.readouterr().out)
    assert "names no quarter release" in said["reasons"][0] and said["plan"]["outlets"] == 4


def test_the_task_is_the_intake_tools_shape_with_this_script_and_is_registered_from_the_primary_checkout_only(tmp_path, capsys):
    text = sched.task_registration(tmp_path, SCHEDULE)
    assert "intake_scheduler.py" in text and "intake_operator.py" not in text and f"tick --schedule {SCHEDULE}" in text
    assert f"-TaskName '{S.TASK_NAME}'" in text and "-Minutes 15" in text and "-AtLogOn" in text
    (tmp_path / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")                        # a linked worktree
    assert sched.main(["register-task"], repository=tmp_path, machine=SimpleNamespace()) == 1
    assert "primary checkout" in capsys.readouterr().out


def test_a_live_process_has_an_instant_of_creation_and_a_gone_one_none():
    assert sched.process_born(os.getpid()) is not None and sched.process_born(os.getpid()) == sched.process_born(os.getpid())
    gone = subprocess.Popen([tool.console_interpreter(), "-c", "pass"])
    gone.wait()
    born = sched.process_born(gone.pid)
    assert born is None or born != sched.process_born(os.getpid())


def test_the_derivation_tool_takes_a_collection_set_and_a_snapshot_of_the_holds(tmp_path, capsys):
    holds, out = tmp_path / "holds.json", tmp_path / "plan.json"
    holds.write_bytes(record_json({"held_origins": {"https://www.infobae.com": "forbidden"}, "held_urls": {}}))
    arguments = ["--collection-set", str(REPO / SET), "--holds", str(holds), "--intake-id", "check", "--out", str(out), "--as-of", "2027-01-08"]
    assert sched.derivation.main(arguments) == 0
    plan = json.loads(out.read_text(encoding="utf-8"))
    assert "ar_infobae" in plan["derived_from"]["held_outlets"] and "ar_infobae" not in [o["outlet_id"] for o in plan["outlets"]]
    with pytest.raises(SystemExit):
        sched.derivation.main([*arguments, "--drop", "ar_clarin"])                              # the set says it, not the command line
    capsys.readouterr()


def test_the_committed_collection_set_derives_a_valid_plan_of_the_outlets_it_names():
    collection, _ = sched.derivation.load_collection(REPO, SET)
    registry = R.load_registry(REPO / "config" / "outlet_registry.json")
    plan = sched.derivation.derive_from_collection(
        REPO, SET, intake_id=FIRST, registry_document=registry, policy=P.load_policy(), rules=candidate_filter.load_rules(), holds={},
        as_of=date(2027, 1, 8), overrides={**committed_schedule()["budget"], "duration_seconds": 216000})
    I.validate_plan(plan, registry, P.load_policy(), {})
    base = json.loads((REPO / collection["base_plan"]).read_text(encoding="utf-8"))
    expected = ({o["outlet_id"] for o in base["outlets"]} - {e["outlet_id"] for e in collection["drop"]}) | {e["outlet_id"] for e in collection["add"]}
    assert {o["outlet_id"] for o in plan["outlets"]} == expected and plan["left_out"] == {}
