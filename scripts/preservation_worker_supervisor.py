"""The preservation worker's supervisor: a detached, supervised start and a clean stop (prepared 2026-12-19, NOT scheduled, NOT started).

The worker (``scripts/preservation_worker.py run``) must not depend on VS Code or on any interactive session. This tool starts it as
a process of its own and keeps it alive; it never writes the ledger, never touches the share and never contacts a publisher.

``start``   launch the supervisor detached (no console; ``pythonw`` where there is one), and wait until the worker is alive.
            Refused (3) when a supervisor or a worker is already alive (also a worker whose supervisor died); refused (4) when a
            STOP file stands from an earlier stop, unless ``--clear-stale-stop`` (cleared only when nothing is alive).
``ensure``  (CPD-0068) what the intake's tick runs every few minutes: ``start`` iff no worker or supervisor is alive and no STOP file
            stands; one JSON line ``{"action": started|alive|stopped_by_operator|gave_up|refused, "detail": ...}``; a STOP is never cleared.
            When the supervisor gave up on a systemic fault (``MAX_FAST_FAILURES``) it left ``supervisor/gave_up.json`` (reason, time):
            ``ensure`` then answers ``gave_up`` and launches nothing, so the give-up rule is not defeated by the tick; only an
            operator's ``start`` clears the marker (an operator decision) and tries again. A supervisor started by another path
            (``supervise`` from an at-logon task) whose child has lived ``STABLE_SECONDS`` clears a stale marker itself: it is a healthy
            supervisor, and ``ensure`` must not report ``gave_up`` over a worker that works.
``supervise``  the supervisor process itself (what ``start`` launches, and what a scheduled task would run): one worker child at a
            time; a child that fell is started again after a bounded backoff (10, 20, 40 ... 300 s; reset after a child lived 600 s);
            after ``MAX_FAST_FAILURES`` falls in a row it gives up (a systemic fault is not hidden by restarting for ever). A child
            that ended cleanly (STOP, idle exit) or was refused as a second worker (exit 3) ends the supervisor.
``stop``    write the STOP file, wait for the worker and the supervisor to end, confirm that no process holds the worker's lock, and
            say whether inbox and receipts are empty (``--require-drained`` makes a non-empty queue exit 2). ``--intake ID`` refuses
            (4) while that intake is not finalized: the controller still needs the worker. A clean stop removes its own STOP file.
``status``  local reads only: the worker summary, the supervisor's record, whether either is alive.

Paths: the RUNTIME workspace resolved from the environment (fail closed); everything lies under ``work/preservation_worker/``
(``supervisor/`` holds the supervisor's lock, ``supervisor.log`` and ``supervisor.json``; the worker's own files are unchanged).
Exit codes: 0 done; 1 failed or timed out; 2 not drained; 3 already running (refused); 4 refused by a standing STOP or an unfinalized intake.

**Arm** (the order is the point): ``preservation_worker.py readiness --phase pre-arm`` all PASS; ``start``; ``status`` shows the worker
alive and a first heartbeat; only then ``intake_operator.py start`` (the controller's first cycle). **Disarm**: the controller drains
(applies, derives, waits for ``derive_backlog``) and finalizes PASS, disarmed; then ``stop --intake ID --require-drained``; then
``preservation_worker.py readiness --phase post-disarm``. Without a worker a ``/6`` controller falls back to the bounded inline catch-up,
so stopping the worker never loses a pack; it only costs the controller time.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

SUPERVISOR_DIRECTORY = "supervisor"
LOG_NAME, STATE_NAME = "supervisor.log", "supervisor.json"
GAVE_UP_NAME = "gave_up.json"    # in the supervisor's directory: written when the supervisor gives up; ``ensure`` honours it, ``start`` clears it
BACKOFF_INITIAL, BACKOFF_MAX = 10.0, 300.0
STABLE_SECONDS = 600.0           # a child that lived this long was not a crash loop: the backoff starts again
MAX_FAST_FAILURES = 8            # consecutive falls before the supervisor gives up
POLL_SECONDS = 2.0
LOG_ROTATE_BYTES = 5 * 1024 * 1024
WORKER_SCRIPT = REPOSITORY / "scripts" / "preservation_worker.py"
EXIT_OK, EXIT_FAILED, EXIT_NOT_DRAINED, EXIT_RUNNING, EXIT_REFUSED = 0, 1, 2, 3, 4

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DETACHED = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
BREAKAWAY = 0x01000000                                  # CREATE_BREAKAWAY_FROM_JOB: leave the job object of a terminal, where it may


# --- locks and paths ----------------------------------------------------------------------------------------------------


def lock_held(directory: Path) -> bool:
    """Whether a process holds the lock of ``directory`` now: a try-lock on a new descriptor, released at once. The lock file is
    **not** created for the question: no file, no holder. Nothing is written."""
    from coprepan.exclusive import LOCK_NAME, _lock

    path = Path(directory) / LOCK_NAME
    try:
        descriptor = os.open(path, os.O_RDWR | getattr(os, "O_BINARY", 0))
    except FileNotFoundError:
        return False
    try:
        try:
            _lock(descriptor)
        except OSError:
            return True
        return False
    finally:
        os.close(descriptor)


def supervisor_directory(workspace) -> Path:
    from coprepan import preservation_worker as W

    return W.worker_directory(workspace) / SUPERVISOR_DIRECTORY


def worker_running(workspace) -> bool:
    from coprepan import preservation_worker as W

    return lock_held(W.worker_directory(workspace))


def supervisor_running(workspace) -> bool:
    return lock_held(supervisor_directory(workspace))


def stop_path(workspace) -> Path:
    from coprepan import preservation_worker as W

    return W.worker_directory(workspace) / W.STOP_FILE


def load_workspace(repository: Path):
    """The RUNTIME workspace as the controller resolves it (no PRESERVATION or BACKUP root is resolved: no share is touched)."""
    from coprepan import core_pipeline, storage_roots

    workstation = storage_roots.workstation_environment()
    roles = storage_roots.resolve_configured_roles(env={k: v for k, v in workstation.items() if k not in ("COPREPAN_PRESERVATION_ROOT", "COPREPAN_BACKUP_ROOT")})
    return core_pipeline.Workspace(roles["RUNTIME"])


def interpreter() -> str:
    """The windowless interpreter beside this one, where there is one."""
    windowless = Path(sys.executable).with_name("pythonw.exe")
    return str(windowless if windowless.exists() else sys.executable)


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Record:
    """The supervisor's log and its small state file (its own; the worker never reads them)."""

    def __init__(self, directory: Path) -> None:
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        self.log_path, self.state_path = directory / LOG_NAME, directory / STATE_NAME
        if self.log_path.exists() and self.log_path.stat().st_size > LOG_ROTATE_BYTES:
            os.replace(self.log_path, self.log_path.with_name(LOG_NAME + ".1"))      # the supervisor's own log: the older generation is replaced
        self.state: dict[str, Any] = {"status": "RUNNING", "started_at": _stamp(), "restarts": 0, "consecutive_failures": 0, "last_exit": None, "ended": None}

    def log(self, message: str) -> None:
        with open(self.log_path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(f"{_stamp()} {message}\n")

    def write(self, **changes: Any) -> None:
        from coprepan.canonical import record_json, write_bytes_atomic

        self.state.update(changes)
        write_bytes_atomic(self.state_path, record_json(self.state))


# --- the supervisor ----------------------------------------------------------------------------------------------------------


def worker_command(arguments: argparse.Namespace, *, script: Path = WORKER_SCRIPT) -> list[str]:
    command = [sys.executable, str(script), "run", "--max-packs", str(arguments.max_packs), "--step-max-seconds", str(arguments.step_max_seconds),
               "--interval-seconds", str(arguments.interval_seconds), "--pause-seconds", str(arguments.pause_seconds)]
    if arguments.idle_exit_seconds is not None:
        command += ["--idle-exit-seconds", str(arguments.idle_exit_seconds)]
    return command


def spawn_child(command: list[str], log_path: Path, repository: Path = REPOSITORY):
    """The worker as a child with no console and no stdin; its output goes to the supervisor's log."""
    handle = open(log_path, "ab")
    try:
        return subprocess.Popen(command, cwd=repository, stdin=subprocess.DEVNULL, stdout=handle, stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
    finally:
        handle.close()


def supervise(workspace, command: list[str], *, spawn: Callable[..., Any] | None = None, sleep: Callable[[float], None] = time.sleep,
              clock: Callable[[], float] = time.monotonic, backoff_initial: float = BACKOFF_INITIAL, backoff_max: float = BACKOFF_MAX,
              stable_seconds: float = STABLE_SECONDS, max_fast_failures: int = MAX_FAST_FAILURES, poll_seconds: float = POLL_SECONDS) -> int:
    """Run one worker child at a time until it ended cleanly, was refused, a STOP stands, or it kept falling. Returns the exit code."""
    from coprepan.exclusive import WorkspaceBusy, exclusive

    directory = supervisor_directory(workspace)
    if worker_running(workspace):
        return EXIT_RUNNING                                       # a worker (e.g. an orphan of a dead supervisor) is alive: refused before any lock
    try:
        with exclusive(directory, "preservation worker supervisor"):
            record = Record(directory)
            spawn = spawn or (lambda c: spawn_child(c, record.log_path))
            record.log(f"supervisor started: {' '.join(command[1:3])} …")
            record.write()
            failures, restarts = 0, 0
            while True:
                if stop_path(workspace).exists():
                    return _end(record, "stop_requested", EXIT_OK)
                child = spawn(command)
                began = clock()
                record.log(f"worker child started (pid {getattr(child, 'pid', '?')})")
                marker_cleared = False
                while child.poll() is None:
                    sleep(poll_seconds)
                    if not marker_cleared and clock() - began >= stable_seconds:
                        # CPD-0068 (review #6): a child that has lived a stable run is no crash loop. A give-up marker left by an earlier supervisor
                        # (or an operator's start that cleared nothing, a supervisor started by the at-logon task) must not outlive a healthy one:
                        # ``ensure`` would answer ``gave_up`` over a worker that works.
                        marker_cleared = True
                        if gave_up_path(workspace).exists():
                            gave_up_path(workspace).unlink(missing_ok=True)
                            record.log(f"worker child stable for {stable_seconds:.0f} s: the give-up marker of an earlier supervisor is cleared")
                code, lived = child.returncode, clock() - began
                if lived >= stable_seconds and gave_up_path(workspace).exists():       # a child that ended after a stable run, between two polls
                    gave_up_path(workspace).unlink(missing_ok=True)
                record.state["last_exit"] = {"code": code, "at": _stamp(), "lived_seconds": round(lived, 1)}
                if stop_path(workspace).exists():
                    return _end(record, "stop_requested", EXIT_OK)
                if code == EXIT_RUNNING:
                    return _end(record, "worker_busy: another worker holds the lock", EXIT_RUNNING)
                if code == 0:
                    return _end(record, "worker_ended_cleanly", EXIT_OK)
                failures = 1 if lived >= stable_seconds else failures + 1       # a child that lived long enough was not a crash loop
                record.write(consecutive_failures=failures)
                if failures > max_fast_failures:
                    write_gave_up(workspace, f"{failures} falls in a row (last exit {code})")
                    return _end(record, f"gave_up: {failures} falls in a row", EXIT_FAILED, status="FAILED")
                delay = min(backoff_max, backoff_initial * 2 ** (failures - 1))
                restarts += 1
                record.log(f"worker child fell (exit {code}) after {lived:.0f} s; restart {restarts} in {delay:.0f} s")
                record.write(restarts=restarts, next_restart_in_seconds=delay)
                waited = 0.0
                while waited < delay and not stop_path(workspace).exists():       # a STOP during the backoff ends it at once
                    step = min(poll_seconds, delay - waited)
                    sleep(step)
                    waited += step
    except WorkspaceBusy:
        return EXIT_RUNNING


def gave_up_path(workspace) -> Path:
    return supervisor_directory(workspace) / GAVE_UP_NAME


def write_gave_up(workspace, reason: str) -> None:
    """The marker a supervisor leaves when it gives up on a systemic fault (CPD-0068): ``ensure`` honours it, only an operator's ``start``
    clears it. Written atomically; a marker that cannot be written must not hide the give-up, so the error is swallowed (the supervisor
    state file still says FAILED)."""
    path = gave_up_path(workspace)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps({"gave_up": True, "reason": reason, "at": _stamp()}, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporary, path)
    except OSError:
        pass


def _end(record: Record, why: str, code: int, *, status: str = "ENDED") -> int:
    record.log(f"supervisor ends: {why}")
    record.write(status=status, ended={"at": _stamp(), "because": why})
    return code


# --- start --------------------------------------------------------------------------------------------------------------------


def refusal_to_start(workspace, *, clear_stale_stop: bool) -> tuple[int, str] | None:
    if supervisor_running(workspace):
        return EXIT_RUNNING, "a supervisor is already running: refused"
    if worker_running(workspace):
        return EXIT_RUNNING, "a preservation worker is already running (its supervisor is not): refused; `stop` ends it"
    path = stop_path(workspace)
    if path.exists():
        if not clear_stale_stop:
            return EXIT_REFUSED, "a STOP file stands from an earlier stop: a worker started now would end at once; `start --clear-stale-stop` removes it (nothing is alive)"
        path.unlink()
    return None


def launch_detached(command: list[str], log_path: Path, repository: Path = REPOSITORY):
    """The supervisor as a process of its own: no console, no stdin, not a child of the terminal that started it."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(log_path, "ab")
    try:
        if os.name == "nt":
            for flags in (DETACHED | BREAKAWAY, DETACHED):                    # a job object that forbids breakaway refuses the first
                try:
                    return subprocess.Popen(command, cwd=repository, stdin=subprocess.DEVNULL, stdout=handle, stderr=subprocess.STDOUT, creationflags=flags)
                except OSError:
                    continue
            raise OSError("the supervisor could not be started detached")
        return subprocess.Popen(command, cwd=repository, stdin=subprocess.DEVNULL, stdout=handle, stderr=subprocess.STDOUT, start_new_session=True)
    finally:
        handle.close()


def command_start(workspace, arguments, *, launch=launch_detached, sleep: Callable[[float], None] = time.sleep,
                  clock: Callable[[], float] = time.monotonic) -> int:
    refusal = refusal_to_start(workspace, clear_stale_stop=arguments.clear_stale_stop)
    if refusal is not None:
        print(refusal[1])
        return refusal[0]
    directory = supervisor_directory(workspace)
    directory.mkdir(parents=True, exist_ok=True)
    gave_up_path(workspace).unlink(missing_ok=True)               # an operator's start is the decision to try again after a give-up
    command = [interpreter(), str(Path(__file__).resolve()), "supervise", "--max-packs", str(arguments.max_packs), "--step-max-seconds", str(arguments.step_max_seconds),
               "--interval-seconds", str(arguments.interval_seconds), "--pause-seconds", str(arguments.pause_seconds)]
    if arguments.idle_exit_seconds is not None:
        command += ["--idle-exit-seconds", str(arguments.idle_exit_seconds)]
    if arguments.child_script:
        command += ["--child-script", str(arguments.child_script)]
    process = launch(command, directory / LOG_NAME)
    deadline = clock() + arguments.wait
    while clock() < deadline:
        if worker_running(workspace):
            print(json.dumps({"started": True, "supervisor_pid": getattr(process, "pid", None), "log": str(directory / LOG_NAME)}))
            return EXIT_OK
        if process.poll() is not None:
            break
        sleep(1.0)
    print(f"the worker is not alive after {arguments.wait:.0f} s (supervisor exit: {process.poll()}); read {directory / LOG_NAME}")
    return EXIT_FAILED


def command_ensure(workspace, arguments, *, launch=launch_detached, sleep: Callable[[float], None] = time.sleep,
                   clock: Callable[[], float] = time.monotonic) -> int:
    """Keep a worker alive without ever overriding the operator (CPD-0068; the intake's tick calls this every few minutes). One JSON line
    ``{"action", "detail"}``; exit 0 for ``started``, ``alive`` and ``stopped_by_operator``, 1 for ``refused``.

    ``alive``: a worker or a supervisor holds its lock (a try-lock, nothing is written). ``stopped_by_operator``: a STOP file stands and
    nothing is alive -- it is never cleared here (``start --clear-stale-stop`` is the only way, and only the operator uses it), so a
    deliberate ``stop`` is honoured, and so is a STOP left over from before a reboot: the existing rule, not a new guess about its age.
    ``started``: launched exactly as ``start`` does. Two concurrent calls: a short lock of its own (``supervisor/ensure``) lets one
    launch; the other answers ``alive``, and a supervisor that still got started twice is refused by the supervisor's own lock."""
    from coprepan.exclusive import WorkspaceBusy, exclusive

    def say(action: str, detail: str, code: int = EXIT_OK) -> int:
        print(json.dumps({"action": action, "detail": detail}, ensure_ascii=False))
        return code

    if arguments.intake:
        try:
            json.loads((Path(workspace.root) / "intake" / arguments.intake / "state.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            return say("refused", f"the state of {arguments.intake} cannot be read ({type(error).__name__})", EXIT_REFUSED)
    if worker_running(workspace) or supervisor_running(workspace):
        return say("alive", "a preservation worker or its supervisor holds its lock")
    if stop_path(workspace).exists():
        return say("stopped_by_operator", "a STOP file stands and nothing is alive; not cleared here (`start --clear-stale-stop` is the operator's)")
    directory = supervisor_directory(workspace)
    if gave_up_path(workspace).exists():
        try:
            held = json.loads(gave_up_path(workspace).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            held = {}
        return say("gave_up", f"the supervisor gave up on a systemic fault ({held.get('reason', 'unreadable marker')} at {held.get('at', '?')}); "
                              f"not relaunched here -- read {directory / LOG_NAME}; the operator's `start` clears the marker", EXIT_OK)
    try:
        with exclusive(directory / "ensure", "preservation worker ensure"):
            if worker_running(workspace) or supervisor_running(workspace):          # asked again under the lock: another call may have won
                return say("alive", "started by a concurrent call")
            command = [interpreter(), str(Path(__file__).resolve()), "supervise", "--max-packs", str(arguments.max_packs), "--step-max-seconds", str(arguments.step_max_seconds),
                       "--interval-seconds", str(arguments.interval_seconds), "--pause-seconds", str(arguments.pause_seconds)]
            if arguments.idle_exit_seconds is not None:
                command += ["--idle-exit-seconds", str(arguments.idle_exit_seconds)]
            if arguments.child_script:
                command += ["--child-script", str(arguments.child_script)]
            try:
                process = launch(command, directory / LOG_NAME)
            except OSError as error:
                return say("refused", f"the supervisor could not be launched: {type(error).__name__}", EXIT_FAILED)
            deadline = clock() + arguments.wait
            while clock() < deadline:
                if worker_running(workspace):
                    return say("started", f"supervisor pid {getattr(process, 'pid', None)}, worker alive")
                if process.poll() is not None:
                    break
                sleep(0.5)
            if worker_running(workspace):
                return say("started", "worker alive")
            if process.poll() is None:
                return say("started", f"supervisor pid {getattr(process, 'pid', None)} launched; the worker is not alive yet (read {directory / LOG_NAME})")
            if process.poll() == EXIT_RUNNING:
                return say("alive", "another supervisor or worker took the lock first")
            return say("refused", f"the supervisor ended at once (exit {process.poll()}); read {directory / LOG_NAME}", EXIT_FAILED)
    except WorkspaceBusy:
        return say("alive", "another ensure is launching the supervisor")


# --- stop and status --------------------------------------------------------------------------------------------------------


def intake_unfinalized(runtime: Path, intake_id: str) -> str | None:
    try:
        state = json.loads((Path(runtime) / "intake" / intake_id / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return f"the state of {intake_id} cannot be read ({type(error).__name__}): the worker is not stopped for an intake that cannot be shown to be finished"
    if state.get("finalized") is None:
        return f"{intake_id} is {state.get('status')} and not finalized: its controller still needs the worker (stop it after the finalization)"
    return None


def queue_counts(workspace) -> dict[str, int]:
    from coprepan import preservation_worker as W

    directory = W.worker_directory(workspace)
    return {"inbox": len(W._names(directory / W.INBOX)), "receipts": len(W._names(directory / W.RECEIPTS))}


def command_stop(workspace, arguments, *, sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic) -> int:
    from coprepan import preservation_worker as W

    if arguments.intake:
        why = intake_unfinalized(workspace.root, arguments.intake)
        if why:
            print(why)
            return EXIT_REFUSED
    path = stop_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("stop\n", encoding="utf-8", newline="\n")
    deadline = clock() + arguments.wait
    while clock() < deadline and (worker_running(workspace) or supervisor_running(workspace)):
        sleep(1.0)
    alive = {"worker": worker_running(workspace), "supervisor": supervisor_running(workspace)}
    counts = queue_counts(workspace)
    drained = counts["inbox"] == 0 and counts["receipts"] == 0
    report = {"stop_requested": True, "alive_after_wait": alive, "queue": counts, "drained": drained}
    if alive["worker"] or alive["supervisor"]:
        print(json.dumps({**report, "result": "TIMEOUT: a process still holds a lock; the STOP file is left in place"}))
        return EXIT_FAILED
    if not arguments.keep_stop:
        path.unlink(missing_ok=True)                                       # nothing is alive: a standing STOP would only end the next start at once
    report["stop_file_removed"] = not arguments.keep_stop
    print(json.dumps({**report, "result": "STOPPED"}))
    if arguments.require_drained and not drained:
        return EXIT_NOT_DRAINED
    return EXIT_OK


def command_status(workspace) -> int:
    from coprepan import preservation_worker as W

    record = None
    try:
        record = json.loads((supervisor_directory(workspace) / STATE_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    print(json.dumps({"worker_alive": worker_running(workspace), "supervisor_alive": supervisor_running(workspace), "stop_requested": stop_path(workspace).exists(),
                      "queue": queue_counts(workspace), "supervisor": record, "worker": {k: v for k, v in W.read_status(workspace).items() if k in ("heartbeat_at", "last_step", "refused")}},
                     indent=2, ensure_ascii=False, default=str))
    return EXIT_OK


def main(argv: list[str] | None = None, *, repository: Path = REPOSITORY, loader=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)

    def worker_options(sub):
        sub.add_argument("--max-packs", type=int, default=50, help="per step")
        sub.add_argument("--step-max-seconds", type=float, default=600.0)
        sub.add_argument("--interval-seconds", type=float, default=30.0)
        sub.add_argument("--pause-seconds", type=float, default=0.0)
        sub.add_argument("--idle-exit-seconds", type=float, default=None)
        sub.add_argument("--child-script", type=Path, default=None, help=argparse.SUPPRESS)       # a test double of the worker script

    start = commands.add_parser("start", help="launch the supervisor detached and wait for the worker")
    worker_options(start)
    start.add_argument("--clear-stale-stop", action="store_true")
    start.add_argument("--wait", type=float, default=60.0)
    ensure = commands.add_parser("ensure", help="start the supervisor iff no worker is alive and no operator STOP stands; one JSON line")
    worker_options(ensure)
    ensure.add_argument("--intake", default=None, help="the intake whose tick asks (its state must be readable)")
    ensure.add_argument("--wait", type=float, default=20.0)
    supervise_parser = commands.add_parser("supervise", help="the supervisor process (what start launches)")
    worker_options(supervise_parser)
    stop = commands.add_parser("stop", help="STOP file, wait for the end, confirm no process")
    stop.add_argument("--intake", default=None)
    stop.add_argument("--wait", type=float, default=900.0)
    stop.add_argument("--require-drained", action="store_true")
    stop.add_argument("--keep-stop", action="store_true")
    commands.add_parser("status", help="local reads only")
    arguments = parser.parse_args(argv)
    workspace = (loader or load_workspace)(repository)
    if arguments.command == "status":
        return command_status(workspace)
    if arguments.command == "stop":
        return command_stop(workspace, arguments)
    if arguments.command == "start":
        return command_start(workspace, arguments)
    if arguments.command == "ensure":
        return command_ensure(workspace, arguments)
    return supervise(workspace, worker_command(arguments, script=arguments.child_script or WORKER_SCRIPT))


if __name__ == "__main__":
    raise SystemExit(main())
