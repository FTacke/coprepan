"""CPD-0068, the points added before activation (offline; no share, no publisher, no scheduled task is touched).

* the intake task repeats without end (a finalization may wait the whole 14 days of the preservation debt, and longer) and also runs at logon;
* a finalization is overtaken by one later acquisition only: the next start waits for it while it can run, and never for a share that is away;
* the permanent preservation watch gives an unfinalized intake of the local-first era its task back and keeps the worker while a backlog is open,
  never resumes an acquisition and never touches an intake from before local-first;
* before a wave a worker that is already supervised is ready, not a fault.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from coprepan import intake as I, preservation_worker as W, resource_policy as R
from test_intake import site  # noqa: F401 - a fixture
from test_intake_operator import tool, world  # noqa: F401 - `world` is a fixture
from test_local_first_lifecycle import NOW, nothing_armed, policy, start, write_state_of  # noqa: F401 - `start` is a fixture

ENDED = "2026-12-20T10:00:00Z"


def waiting(runtime, name="a-waiting", **fields):
    write_state_of(runtime, name, status="COMPLETED", preservation_mode="DIRECT", disarmed={"at": ENDED, "clean": True, "problems": []},
                   acquisition_closed={"at": ENDED}, closed_out={"at": ENDED, "runs_closed": 0, "packs_sealed": 0},
                   started_at_utc="2026-12-19T10:00:00Z", deadline_at_utc=ENDED, **fields)


def later(runtime, name="b-later", started="2026-12-20T11:00:00Z", **fields):
    write_state_of(runtime, name, status="COMPLETED", preservation_mode="DIRECT", started_at_utc=started, deadline_at_utc=started,
                   disarmed={"at": started, "clean": True, "problems": []}, closed_out={"at": started, "runs_closed": 0, "packs_sealed": 0},
                   acquisition_closed={"at": started}, **fields)


# --- the tasks -------------------------------------------------------------------------------------------------------------------


def test_the_intake_task_and_the_watch_repeat_without_end_and_run_at_logon(monkeypatch, tmp_path):
    commands = []
    monkeypatch.setattr(tool, "_powershell", lambda command: commands.append(command) or SimpleNamespace(returncode=0, stdout="", stderr=""))
    assert tool.register_task(tmp_path, "in1-test") is None and tool.register_watch(tmp_path) is None
    intake_task, watch = commands
    for command in commands:
        assert "RepetitionDuration" not in command and "-AtLogOn" in command and "-Trigger @($t, $l)" in command and "-StartWhenAvailable" in command
    assert "-TaskName 'coprepan-intake-in1-test'" in intake_task and "tick --intake in1-test" in intake_task
    assert f"-TaskName '{tool.WATCH_TASK_NAME}'" in watch and '" watch' in watch and f"-Minutes {tool.WATCH_MINUTES}" in watch


# --- a finalization is overtaken once ----------------------------------------------------------------------------------------------


def test_only_an_intake_that_a_later_one_has_already_overtaken_is_named(tmp_path):
    runtime = tmp_path / "runtime"
    waiting(runtime)
    assert I.overtaken_finalization(runtime) is None                                     # ended, nothing started since: the next start may overtake it
    later(runtime, name="0-earlier", started="2026-12-18T10:00:00Z", finalized={"at": "2026-12-18T12:00:00Z", "outcome": "COMPLETED", "verification": "PASS"})
    assert I.overtaken_finalization(runtime) is None                                     # an earlier one is no overtaking
    later(runtime, finalized={"at": None, "outcome": "BLOCKED", "verification": "not applicable"})
    assert I.overtaken_finalization(runtime) is None                                     # a start that never ran overtakes nothing
    later(runtime, finalized={"at": "2026-12-20T12:00:00Z", "outcome": "COMPLETED", "verification": "PASS"})
    assert I.overtaken_finalization(runtime) == ("a-waiting", "b-later")
    waiting(runtime, finalized={"at": "2026-12-20T13:00:00Z", "outcome": "COMPLETED", "verification": "PASS"})
    assert I.overtaken_finalization(runtime) is None


def test_a_start_waits_for_an_overtaken_finalization_that_can_run(start, capsys):  # noqa: F811
    waiting(start.runtime)
    later(start.runtime, finalized={"at": "2026-12-20T12:00:00Z", "outcome": "COMPLETED", "verification": "PASS"})
    assert start.go() == 1
    out = capsys.readouterr().out
    assert "has already been overtaken by b-later" in out and "coprepan-intake-a-waiting" in out
    assert nothing_armed(start) and start.share.calls.registered == []


def test_a_finalization_that_cannot_finish_is_waited_for_a_bounded_time_only(start, capsys):  # noqa: F811
    waiting(start.runtime, finalization_failure="RuntimeError: a step that always fails")
    later(start.runtime, finalized={"at": "2026-12-20T12:00:00Z", "outcome": "COMPLETED", "verification": "PASS"})
    assert start.go() == 1
    out = capsys.readouterr().out
    assert "a step that always fails" in out and nothing_armed(start)
    marker = tool.state_directory(start.runtime, "a-waiting") / tool.START_WAIT_FILE
    first = marker.read_text(encoding="utf-8")
    assert start.go() == 1 and marker.read_text(encoding="utf-8") == first            # written once: a retry does not push the bound away
    long_ago = datetime.now(timezone.utc) - timedelta(hours=tool.OVERTAKEN_WAIT_HOURS + 1)
    marker.write_text(json.dumps({"first_refused_at": long_ago.strftime("%Y-%m-%dT%H:%M:%SZ")}), encoding="utf-8")
    capsys.readouterr()
    assert start.go() == 0, capsys.readouterr().out
    assert "WARNING" in capsys.readouterr().out
    assert I.read_state(tool.state_directory(start.runtime, "in1-test"))["finalization_overdue_at_start"]["intake_id"] == "a-waiting"


def test_a_watch_that_fails_altogether_leaves_its_error_where_no_root_is_needed(monkeypatch, tmp_path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    def broken(*args, **kwargs):
        raise RuntimeError("the spool root cannot be resolved")

    monkeypatch.setattr(tool, "load_environment", broken)
    assert tool.main(["watch"], repository=tmp_path, runner=lambda *a, **k: "") == 1
    assert "the spool root cannot be resolved" in (tmp_path / "coprepan" / "watch_error.log").read_text(encoding="utf-8")


@pytest.mark.parametrize("why", ["share away", "transfers held"])
def test_a_start_does_not_wait_for_a_finalization_that_cannot_run(start, monkeypatch, capsys, why):  # noqa: F811
    waiting(start.runtime)
    later(start.runtime, finalized={"at": "2026-12-20T12:00:00Z", "outcome": "COMPLETED", "verification": "PASS"})
    if why == "share away":
        start.cache()
        start.share.up = False
    else:
        monkeypatch.setattr(R, "transfer_held", lambda root: "CO.RA.PAN is recovering")
    assert start.go() == 0, capsys.readouterr().out
    assert start.share.calls.registered == ["in1-test"]


# --- the preservation watch --------------------------------------------------------------------------------------------------------


@pytest.fixture
def watched(tmp_path):
    runtime = tmp_path / "runtime"
    (runtime / "intake").mkdir(parents=True)
    workspace = SimpleNamespace(root=runtime)
    calls = SimpleNamespace(registered=[], ensured=[], have=set())
    environment = SimpleNamespace(workspace=workspace, resource_policy=policy())

    def run():
        return tool.command_watch(None, tmp_path, loader=lambda repository: (environment, {"RUNTIME": runtime}),
                                  ensure=lambda repository, intake_id: calls.ensured.append(intake_id) or {"action": "started", "detail": ""},
                                  exists=lambda intake_id: intake_id in calls.have,
                                  register=lambda repository, intake_id: calls.registered.append(intake_id), now=NOW)

    return SimpleNamespace(runtime=runtime, workspace=workspace, environment=environment, calls=calls, run=run)


def inbox(workspace, *names):
    directory = W.worker_directory(workspace) / W.INBOX
    directory.mkdir(parents=True, exist_ok=True)
    for name in names:
        (directory / f"{name}.json").write_text("{}", encoding="utf-8")


def test_with_nothing_open_the_watch_registers_and_starts_nothing_and_writes_nothing(watched, capsys):
    write_state_of(watched.runtime, "in0-old", status="COMPLETED", disarmed=None)                    # before local-first: never touched
    waiting(watched.runtime, finalized={"at": ENDED, "outcome": "COMPLETED", "verification": "PASS"})
    (watched.runtime / "intake" / "a-waiting" / "report").mkdir()
    (watched.runtime / "intake" / "a-waiting" / "report" / "FINAL_REPORT.md").write_text("x", encoding="utf-8")
    assert watched.run() == 0
    assert watched.calls.registered == [] and watched.calls.ensured == []
    assert not W.worker_directory(watched.workspace).exists()
    assert json.loads(capsys.readouterr().out)["waiting"] == []


def test_an_unfinalized_intake_gets_its_task_back_and_the_worker_is_ensured(watched):
    write_state_of(watched.runtime, "in0-old", status="COMPLETED", disarmed=None)
    waiting(watched.runtime)
    assert watched.run() == 0
    assert watched.calls.registered == ["a-waiting"] and watched.calls.ensured == ["a-waiting"]
    assert '"tasks_registered": ["a-waiting"]' in (W.worker_directory(watched.workspace) / "watch.log").read_text(encoding="utf-8")
    watched.calls.have.add("a-waiting")
    assert watched.run() == 0
    assert watched.calls.registered == ["a-waiting"] and watched.calls.ensured == ["a-waiting", "a-waiting"]


def test_a_finalized_intake_without_its_report_gets_its_task_back(watched):
    waiting(watched.runtime, finalized={"at": ENDED, "outcome": "COMPLETED", "verification": "PASS"})
    assert watched.run() == 0
    assert watched.calls.registered == ["a-waiting"] and watched.calls.ensured == []


def test_the_watch_never_resumes_a_running_acquisition(watched, capsys):
    ahead = (NOW + timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    write_state_of(watched.runtime, "c-running", status="RUNNING", preservation_mode="DIRECT", disarmed=None, deadline_at_utc=ahead)
    assert watched.run() == 1
    assert watched.calls.registered == [] and watched.calls.ensured == []
    assert "never resumes an acquisition" in capsys.readouterr().out
    watched.calls.have.add("c-running")
    assert watched.run() == 0 and watched.calls.registered == []
    watched.calls.have.clear()                                                  # past its deadline it only ends: the task may come back
    write_state_of(watched.runtime, "c-running", status="RUNNING", preservation_mode="DIRECT", disarmed=None, deadline_at_utc=ENDED)
    assert watched.run() == 0 and watched.calls.registered == ["c-running"]


def test_queued_packs_keep_a_worker_outside_any_intake_and_refused_ones_do_not(watched, monkeypatch):
    inbox(watched.workspace, "elpais-20261220-0001")
    assert watched.run() == 0
    assert watched.calls.ensured == [None]
    monkeypatch.setattr(W, "read_status", lambda workspace: {"refused": {"elpais-20261220-0001": {}}})
    assert watched.run() == 0
    assert watched.calls.ensured == [None]


def test_without_local_first_the_watch_does_nothing(watched, capsys):
    waiting(watched.runtime)
    watched.environment.resource_policy = policy(local_first=None)
    assert watched.run() == 0
    assert watched.calls.registered == [] and watched.calls.ensured == [] and "inactive" in capsys.readouterr().out


def test_an_unreadable_state_is_reported_and_the_others_are_still_served(watched, capsys):
    (watched.runtime / "intake" / "0-broken").mkdir()
    (watched.runtime / "intake" / "0-broken" / "state.json").write_text("{", encoding="utf-8")
    waiting(watched.runtime)
    assert watched.run() == 1
    assert watched.calls.registered == ["a-waiting"] and "0-broken" in capsys.readouterr().out
