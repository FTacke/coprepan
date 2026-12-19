"""The preservation worker's supervisor (``scripts/preservation_worker_supervisor.py``), offline: a detached start, one instance only, a restart
after a crash with a bounded backoff, a clean stop (STOP file, wait, confirm that no process holds a lock), a stale STOP file.

Real code throughout: the real supervisor, the real OS locks, real child processes (a test double of the worker script that takes the worker's
real lifetime lock) on temporary directories; the backoff is exercised on a virtual clock. No worker is started on a workspace store, no task is
registered, nothing contacts a share.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import textwrap
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from coprepan import core_pipeline, preservation_worker as W

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("preservation_worker_supervisor_under_test", REPO / "scripts" / "preservation_worker_supervisor.py")
SV = importlib.util.module_from_spec(spec)
spec.loader.exec_module(SV)

FAKE_WORKER = textwrap.dedent("""
    import os, sys, time
    from pathlib import Path
    from coprepan.exclusive import WorkspaceBusy, exclusive

    mode, directory = sys.argv[1], Path(sys.argv[2])
    if mode == "crash":
        sys.exit(7)
    counter = directory / "starts.txt"
    starts = int(counter.read_text()) + 1 if counter.exists() else 1
    counter.write_text(str(starts))
    if mode == "crash_once" and starts == 1:
        sys.exit(9)
    try:
        with exclusive(directory, "fake worker"):
            while not (directory / "STOP").exists():
                time.sleep(0.05)
    except WorkspaceBusy:
        sys.exit(3)
""")

HOLDER = textwrap.dedent("""
    import sys, time
    from pathlib import Path
    from coprepan.exclusive import exclusive

    with exclusive(Path(sys.argv[1]), "a holder"):
        print("held", flush=True)
        time.sleep(120)
""")


@pytest.fixture
def workspace(tmp_path):
    return core_pipeline.Workspace(tmp_path / "ws")


def hold(tmp_path, directory):
    """A real process holding the lock of ``directory`` (what a live worker or supervisor does)."""
    script = tmp_path / "holder.py"
    script.write_text(HOLDER, encoding="utf-8")
    process = subprocess.Popen([sys.executable, str(script), str(directory)], stdout=subprocess.PIPE, text=True,
                               env={**os.environ, "PYTHONPATH": str(REPO / "src")})
    assert process.stdout.readline().strip() == "held"
    return process


def release(process):
    process.kill()
    process.wait()


class Child:
    """A scripted child process: still running for ``polls`` polls, then ended with ``code``."""

    def __init__(self, code, polls=1, pid=1):
        self.code, self.polls, self.pid, self.returncode = code, polls, pid, None

    def poll(self):
        if self.polls > 0:
            self.polls -= 1
            return None
        self.returncode = self.code
        return self.code


class Virtual:
    """A virtual clock and sleep: every sleep moves the clock; the sleeps are kept."""

    def __init__(self, on_sleep=None):
        self.now, self.sleeps, self.on_sleep = 1000.0, [], on_sleep

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds
        if self.on_sleep:
            self.on_sleep(seconds)


def run_supervisor(workspace, children, virtual, **kwargs):
    spawned = []
    queue = list(children)

    def spawn(command):
        spawned.append(command)
        return queue.pop(0)

    kwargs.setdefault("poll_seconds", 100000.0)                      # a poll sleep is distinguishable from a backoff sleep
    kwargs.setdefault("max_fast_failures", 50)
    kwargs.setdefault("stable_seconds", 10.0 ** 9)                  # the long virtual poll must not count as a stable run
    code = SV.supervise(workspace, ["worker", "run"], spawn=spawn, sleep=virtual.sleep, clock=virtual.clock, **kwargs)
    return code, spawned


def backoffs(virtual):
    return [s for s in virtual.sleeps if s < 100000.0]


def record(workspace):
    return json.loads((SV.supervisor_directory(workspace) / SV.STATE_NAME).read_text(encoding="utf-8"))


# --- the backoff ----------------------------------------------------------------------------------------------------------------


def test_a_crashed_worker_is_started_again_after_a_doubling_backoff_and_a_clean_end_ends_the_supervisor(workspace):
    virtual = Virtual()
    code, spawned = run_supervisor(workspace, [Child(1), Child(1), Child(137), Child(0)], virtual)
    assert code == SV.EXIT_OK and len(spawned) == 4
    assert backoffs(virtual) == [10.0, 20.0, 40.0]
    state = record(workspace)
    assert state["status"] == "ENDED" and state["restarts"] == 3 and state["ended"]["because"] == "worker_ended_cleanly"
    assert not SV.supervisor_running(workspace)                                          # the lock went with the supervisor's work


def test_the_backoff_is_capped_and_a_child_that_lived_long_starts_it_again_from_the_beginning(workspace):
    virtual = Virtual()
    run_supervisor(workspace, [Child(1) for _ in range(8)] + [Child(0)], virtual, backoff_initial=10.0, backoff_max=300.0, stable_seconds=10 ** 9)
    assert backoffs(virtual) == [10.0, 20.0, 40.0, 80.0, 160.0, 300.0, 300.0, 300.0]
    virtual = Virtual()
    # a child that lived stable_seconds (its one poll sleeps 600 s on the virtual clock) was no crash loop
    run_supervisor(workspace, [Child(1, polls=0), Child(1, polls=0), Child(1, polls=1), Child(1, polls=0), Child(0)], virtual, poll_seconds=600.0, stable_seconds=600.0)
    assert [s for s in virtual.sleeps if s != 600.0] == [10.0, 20.0, 10.0, 20.0]


def test_a_crash_loop_ends_in_failure_instead_of_restarting_for_ever(workspace):
    virtual = Virtual()
    code, spawned = run_supervisor(workspace, [Child(2) for _ in range(10)], virtual, max_fast_failures=3)
    assert code == SV.EXIT_FAILED and len(spawned) == 4                                    # the fourth fall in a row is the one it gives up on
    state = record(workspace)
    assert state["status"] == "FAILED" and state["ended"]["because"].startswith("gave_up")


def test_a_stop_during_the_backoff_ends_the_supervisor_without_another_start(workspace):
    stop = SV.stop_path(workspace)

    def on_sleep(seconds):
        if seconds == 10.0:
            stop.parent.mkdir(parents=True, exist_ok=True)
            stop.write_text("stop\n", encoding="utf-8")

    virtual = Virtual(on_sleep)
    code, spawned = run_supervisor(workspace, [Child(1), Child(0)], virtual)
    assert code == SV.EXIT_OK and len(spawned) == 1
    assert record(workspace)["ended"]["because"] == "stop_requested"


def test_a_worker_that_is_refused_as_a_second_worker_ends_the_supervisor_with_3(workspace):
    code, spawned = run_supervisor(workspace, [Child(3)], Virtual())
    assert code == SV.EXIT_RUNNING and len(spawned) == 1
    assert record(workspace)["ended"]["because"].startswith("worker_busy")


# --- one instance --------------------------------------------------------------------------------------------------------------


def test_a_second_supervisor_is_refused_at_once_and_a_worker_without_a_supervisor_is_refused_too(workspace, tmp_path):
    first = hold(tmp_path, SV.supervisor_directory(workspace))
    try:
        spawned = []
        assert SV.supervise(workspace, ["worker"], spawn=lambda c: spawned.append(c)) == SV.EXIT_RUNNING and spawned == []
        assert SV.refusal_to_start(workspace, clear_stale_stop=False)[0] == SV.EXIT_RUNNING
    finally:
        release(first)
    assert SV.refusal_to_start(workspace, clear_stale_stop=False) is None                  # a killed holder leaves no stale lock
    orphan = hold(tmp_path, W.worker_directory(workspace))                                 # the supervisor died, its worker did not
    try:
        spawned = []
        assert SV.supervise(workspace, ["worker"], spawn=lambda c: spawned.append(c)) == SV.EXIT_RUNNING and spawned == []
        code, why = SV.refusal_to_start(workspace, clear_stale_stop=True)
        assert code == SV.EXIT_RUNNING and "its supervisor is not" in why
    finally:
        release(orphan)
    assert SV.refusal_to_start(workspace, clear_stale_stop=False) is None


def test_a_stale_stop_file_is_refused_and_cleared_only_when_nothing_is_alive(workspace, tmp_path):
    stop = SV.stop_path(workspace)
    stop.parent.mkdir(parents=True, exist_ok=True)
    stop.write_text("stop\n", encoding="utf-8")
    code, why = SV.refusal_to_start(workspace, clear_stale_stop=False)
    assert code == SV.EXIT_REFUSED and "STOP" in why and stop.exists()
    alive = hold(tmp_path, W.worker_directory(workspace))
    try:
        assert SV.refusal_to_start(workspace, clear_stale_stop=True)[0] == SV.EXIT_RUNNING and stop.exists()     # a live worker: nothing is cleared
    finally:
        release(alive)
    assert SV.refusal_to_start(workspace, clear_stale_stop=True) is None and not stop.exists()


def test_a_supervisor_that_finds_a_stop_file_ends_without_starting_a_worker(workspace):
    stop = SV.stop_path(workspace)
    stop.parent.mkdir(parents=True, exist_ok=True)
    stop.write_text("stop\n", encoding="utf-8")
    code, spawned = run_supervisor(workspace, [Child(0)], Virtual())
    assert code == SV.EXIT_OK and spawned == []


# --- real processes ------------------------------------------------------------------------------------------------------------


def test_a_real_worker_process_that_fell_is_restarted_and_a_stop_ends_everything_and_removes_its_own_stop_file(workspace, tmp_path, monkeypatch):
    script = tmp_path / "fake_worker.py"
    script.write_text(FAKE_WORKER, encoding="utf-8")
    directory = W.worker_directory(workspace)
    directory.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("PYTHONPATH", str(REPO / "src"))
    command = [sys.executable, str(script), "crash_once", str(directory)]
    ended: list[int] = []
    thread = threading.Thread(target=lambda: ended.append(SV.supervise(workspace, command, backoff_initial=0.05, poll_seconds=0.05)))
    thread.start()
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline and not (SV.worker_running(workspace) and SV.supervisor_running(workspace)):
            time.sleep(0.05)
        assert SV.worker_running(workspace) and SV.supervisor_running(workspace)
        assert int((directory / "starts.txt").read_text()) == 2                           # it fell once and was started again
        arguments = SimpleNamespace(intake=None, wait=30.0, require_drained=True, keep_stop=False)
        assert SV.command_stop(workspace, arguments) == SV.EXIT_OK
    finally:
        if thread.is_alive():                                                              # only when an assertion above failed: do not leave a thread running
            directory.joinpath("STOP").write_text("stop\n", encoding="utf-8")
        thread.join(timeout=30)
    assert ended == [SV.EXIT_OK] and not thread.is_alive()
    assert not SV.worker_running(workspace) and not SV.supervisor_running(workspace) and not SV.stop_path(workspace).exists()
    state = record(workspace)
    assert state["restarts"] == 1 and state["ended"]["because"] == "stop_requested" and state["last_exit"]["code"] == 0
    assert "fell (exit 9)" in (SV.supervisor_directory(workspace) / SV.LOG_NAME).read_text(encoding="utf-8")


def test_the_detached_launch_is_a_real_process_without_a_console_that_the_terminal_does_not_own(tmp_path):
    log = tmp_path / "log" / "out.log"
    process = SV.launch_detached([sys.executable, "-c", "print('detached')"], log)
    assert process.wait(timeout=60) == 0
    assert "detached" in log.read_text(encoding="utf-8")
    if os.name == "nt":
        assert SV.DETACHED & subprocess.DETACHED_PROCESS and SV.DETACHED & subprocess.CREATE_NEW_PROCESS_GROUP    # no console, own process group
    assert Path(SV.interpreter()).name in ("pythonw.exe", Path(sys.executable).name)


def test_start_launches_the_supervisor_with_the_worker_options_and_waits_for_the_worker(workspace, tmp_path, monkeypatch):
    launched = []
    states = iter([False, False, True])
    monkeypatch.setattr(SV, "worker_running", lambda ws: next(states))
    arguments = SimpleNamespace(clear_stale_stop=False, max_packs=7, step_max_seconds=60.0, interval_seconds=5.0, pause_seconds=0.0, idle_exit_seconds=None, wait=30.0,
                                child_script=None)
    process = SimpleNamespace(pid=4242, poll=lambda: None)

    def launch(command, log):
        launched.append((command, log))
        return process

    virtual = Virtual()
    assert SV.command_start(workspace, arguments, launch=launch, sleep=virtual.sleep, clock=virtual.clock) == SV.EXIT_OK
    command, log = launched[0]
    assert command[1].endswith("preservation_worker_supervisor.py") and command[2] == "supervise" and "7" in command and log.name == SV.LOG_NAME
    monkeypatch.setattr(SV, "worker_running", lambda ws: False)
    assert SV.command_start(workspace, arguments, launch=launch, sleep=virtual.sleep, clock=virtual.clock) == SV.EXIT_FAILED       # no worker: said, not claimed


# --- stop ---------------------------------------------------------------------------------------------------------------------


def stop_arguments(**changes):
    return SimpleNamespace(**{"intake": None, "wait": 0.2, "require_drained": False, "keep_stop": False, **changes})


def write_intake_state(workspace, intake_id, **state):
    path = workspace.root / "intake" / intake_id / "state.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state), encoding="utf-8")


def test_stop_is_refused_while_the_intake_is_not_finalized_or_its_state_cannot_be_read(workspace, capsys):
    write_intake_state(workspace, "in8", status="RUNNING", finalized=None)
    assert SV.command_stop(workspace, stop_arguments(intake="in8")) == SV.EXIT_REFUSED and not SV.stop_path(workspace).exists()
    assert "not finalized" in capsys.readouterr().out
    assert SV.command_stop(workspace, stop_arguments(intake="in9")) == SV.EXIT_REFUSED                  # no state: not shown to be finished
    write_intake_state(workspace, "in8", status="COMPLETED", finalized={"at": "2026-12-20T00:00:00Z"})
    assert SV.command_stop(workspace, stop_arguments(intake="in8")) == SV.EXIT_OK


def test_a_clean_stop_removes_its_stop_file_but_a_process_that_does_not_end_leaves_it_and_fails(workspace, tmp_path, capsys):
    assert SV.command_stop(workspace, stop_arguments()) == SV.EXIT_OK and not SV.stop_path(workspace).exists()
    assert json.loads(capsys.readouterr().out)["result"] == "STOPPED"
    stubborn = hold(tmp_path, W.worker_directory(workspace))                                           # a worker that ignores STOP
    try:
        assert SV.command_stop(workspace, stop_arguments(wait=0.3)) == SV.EXIT_FAILED
        assert SV.stop_path(workspace).exists() and "TIMEOUT" in capsys.readouterr().out
    finally:
        release(stubborn)
    assert SV.command_stop(workspace, stop_arguments(keep_stop=True)) == SV.EXIT_OK and SV.stop_path(workspace).exists()


def test_require_drained_exits_2_while_an_inbox_entry_or_a_receipt_waits(workspace, capsys):
    inbox = W.worker_directory(workspace) / W.INBOX
    inbox.mkdir(parents=True)
    (inbox / "a-20261220-0001.json").write_text("{}", encoding="utf-8")
    assert SV.command_stop(workspace, stop_arguments(require_drained=True)) == SV.EXIT_NOT_DRAINED
    assert json.loads(capsys.readouterr().out)["queue"] == {"inbox": 1, "receipts": 0}
    assert SV.command_stop(workspace, stop_arguments()) == SV.EXIT_OK                                  # without the demand it only reports


def test_status_reads_locally_and_creates_nothing(workspace, capsys):
    assert SV.command_status(workspace) == SV.EXIT_OK
    shown = json.loads(capsys.readouterr().out)
    assert shown["worker_alive"] is False and shown["supervisor_alive"] is False and shown["stop_requested"] is False
    assert not workspace.root.exists()                                                                   # not even a lock file was made to ask
