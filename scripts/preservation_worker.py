"""The preservation worker's command line (prepared 2026-12-19, NOT scheduled, NOT activated).

The worker preserves the packs an intake controller (``intake-controller/6``) has sealed and handed over: it promotes pack and index to the
PRESERVATION root, re-reads both masters past the client cache, and writes one receipt per pack. It never writes the ledger, never takes the
workspace writer lock, and never touches a publisher. The controller applies the receipts. See ``docs/intake/preservation_async_design_2026-12-19.md``.

``status``  what the worker has in front of it and did last; local reads only, no contact with the share.
``step``    one bounded step now (at most ``--max-packs`` packs and ``--max-seconds``); stops at the first gate that holds.
``run``     the worker process: bounded steps until the STOP file appears, ``--idle-exit-seconds`` without work, or ``--max-seconds``.
``stop``    ask a running worker to end after the pack it is on (``--clear`` removes the request so that a worker may start again).
``readiness``  PASS / FAIL / INFO per prerequisite of regular operation (worker and supervisor not running, no STOP file, inbox and
            receipts empty or accounted, roots, the gates' state, scheduled task, no process holding the workspace lock); local reads
            only, no contact with the share; exit 1 on any FAIL. ``--phase post-disarm`` after a drained disarm.

The detached, supervised start and the clean stop are ``scripts/preservation_worker_supervisor.py`` (its docstring has the arm and disarm order).

Every transfer waits for the same gates the controller's inline path used: the share's back-off after a failed contact, CO.RA.PAN's fresh
observation (degraded, slow, recovering), CO.RA.PAN's quiet windows, the operator's PAUSE_IO file, and the RUNTIME free-space floor. While a
gate holds, the pending packs are spooled without any contact (as before). Budgets are the resource policy's (``catch_up_packs_per_hour``,
``cache_warm_reads_per_hour``), counted in the worker's own status file. One worker at a time: a second process is refused at once.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))


def _setup(repository: Path, loader=None):
    """The environment the controller uses, and the worker's composition of the existing gates."""
    import intake_operator as OP
    from coprepan import canary_driver, local_first, preservation_worker as W, resource_policy as R, storage_roots

    environment, roles = (loader or OP.load_environment)(repository)
    policy = environment.resource_policy
    variables = storage_roots.workstation_environment()
    now = lambda: datetime.now(timezone.utc)  # noqa: E731

    def hold() -> str | None:
        return R.transfer_held(environment.preservation_root) or R.free_space_refusal("RUNTIME", environment.workspace.root, policy)

    def throttle() -> int | None:
        limit = R.maintenance_throttle(policy, now(), variables)            # CPD-0051: a slow but usable share gets a small step
        return None if limit is None else limit["packs_per_step"]

    options = dict(now=now, hold=hold, throttle=throttle, packs_per_hour=policy.catch_up_packs_per_hour, warm_reads_per_hour=policy.cache_warm_reads_per_hour,
                   on_failure=lambda reason: R.report_failure(environment.preservation_root, reason),
                   spool_root=environment.spool_root, spool_policy=local_first.spool_policy(policy) or environment.spool_policy)   # CPD-0068: one policy for both writers
    return W, environment, options, canary_driver


TASK_NAME = "COPREPAN_PreservationWorker"          # the name scripts/install_preservation_worker_task.ps1 registers (when the operator decides to)
PROCESS_MARKERS = ("intake_operator.py", "preservation_worker.py", "preservation_worker_supervisor.py", "preservation_backup.py", "csd_press.py",
                   "scientific_processing.py", "preservation_audit.py", "canary_driver", "canary_operator.py")


def probe_task() -> bool | None:
    """Whether the worker's scheduled task is registered (a read of the task list; ``None``: it could not be asked)."""
    if os.name != "nt":
        return None
    command = f"if (Get-ScheduledTask -TaskName '{TASK_NAME}' -ErrorAction SilentlyContinue) {{ exit 0 }} else {{ exit 3 }}"
    try:
        done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return True if done.returncode == 0 else False if done.returncode == 3 else None


def probe_processes() -> list[str] | None:
    """The command lines of python processes that name a CO.PRE.PAN tool (a local process listing; ``None``: not asked)."""
    if os.name != "nt":
        return None
    command = "Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python' } | ForEach-Object { \"$($_.ProcessId) $($_.CommandLine)\" }"
    try:
        done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=60, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return None
    mine = str(os.getpid())
    return [line.strip() for line in done.stdout.splitlines()
            if any(marker in line for marker in PROCESS_MARKERS) and " readiness" not in line and not line.strip().startswith(mine + " ")]


def readiness(workspace, environment, roles, *, phase: str = "pre-arm", expect_task: str = "absent", probes: dict | None = None) -> list[tuple[str, str, str]]:
    """The prerequisites of regular worker operation, each ``(PASS|FAIL|INFO, name, detail)``. Local reads only: the PRESERVATION root is
    neither resolved nor listed, no lock file is created, nothing is written. ``phase``: ``pre-arm`` (before the worker is started for a
    wave) or ``post-disarm`` (after the controller finalized and the worker was stopped: the queue must be empty, not merely accounted)."""
    import preservation_worker_supervisor as SV
    from coprepan import canary_driver, preservation, resource_policy as R, storage_roots
    from coprepan import preservation_worker as W

    probes = probes or {}
    rows: list[tuple[str, str, str]] = []

    def add(ok: bool, name: str, detail: str) -> None:
        rows.append(("PASS" if ok else "FAIL", name, detail))

    def info(name: str, detail: str) -> None:
        rows.append(("INFO", name, detail))

    directory = W.worker_directory(workspace)
    working, supervising = SV.lock_held(directory), SV.lock_held(SV.supervisor_directory(workspace))
    # CPD-0068: before a wave a *supervised* worker may already run (the preservation watch keeps one while a backlog is open); it is what
    # `supervisor start` would make. A worker without its supervisor, or a supervisor without its worker, is not ready; after a wave neither runs.
    supervised = phase == "pre-arm" and working and supervising
    add(supervised or not working, "worker_not_running", "a supervised worker already runs (nothing to start)" if supervised else
        "no process holds the worker's lock" if not working else "a preservation worker holds its lock now")
    add(supervised or not supervising, "supervisor_not_running", "its supervisor holds its lock" if supervised else
        "no supervisor holds its lock" if not supervising else "a supervisor holds its lock now")
    add(not (directory / W.STOP_FILE).exists(), "stop_file_absent", "no STOP file" if not (directory / W.STOP_FILE).exists() else "a STOP file stands: `preservation_worker_supervisor.py start --clear-stale-stop` (nothing alive) or `preservation_worker.py stop --clear`")
    inbox, receipts = set(W._names(directory / W.INBOX)), set(W._names(directory / W.RECEIPTS))
    if phase == "post-disarm":
        add(not inbox and not receipts, "queue_empty", f"inbox {len(inbox)}, receipts waiting {len(receipts)} (both must be 0 after a drained disarm)")
    elif not inbox and not receipts:
        add(True, "queue_accounted", "inbox and receipts are empty")
    else:
        try:
            pending = {preservation._object_id(p) for p in canary_driver.pending_pack_ids(workspace)}
            stray = sorted((inbox | receipts) - pending)
            add(not stray, "queue_accounted", f"inbox {len(inbox)}, receipts {len(receipts)}; " + ("every entry names a pack that is still pending in the ledger" if not stray else f"{len(stray)} entries name no pending pack: {stray[:5]} (a controller pass settles them; inspect first)"))
        except Exception as error:  # noqa: BLE001 - an unreadable ledger is a finding of this check, not a crash of the command
            add(False, "queue_accounted", f"the ledger could not be read to account for the queue: {type(error).__name__}: {str(error)[:150]}")
    status = W.read_status(workspace)
    refused = status.get("refused") or {}
    rejected = sorted(p.name for p in (directory / W.REJECTED).glob("*.json")) if (directory / W.REJECTED).is_dir() else []
    if phase == "post-disarm":
        add(not refused, "no_refused_pack", f"{len(refused)} packs refused for their content" + (f": {sorted(refused)[:5]}" if refused else ""))
    else:
        info("refused_packs", f"{len(refused)} refused for their content (skipped until an operator clears them)" + (f": {sorted(refused)[:5]}" if refused else ""))
    info("rejected_receipts", f"{len(rejected)} files in rejected/ (kept, never deleted)")
    runtime = Path(roles["RUNTIME"])
    add(runtime.is_dir(), "runtime_root", "resolved from the environment" if runtime.is_dir() else "RUNTIME is not a directory")
    floor = R.free_space_refusal("RUNTIME", workspace.root, environment.resource_policy) if runtime.is_dir() else "RUNTIME unavailable"
    add(floor is None, "runtime_free_space_floor", "above the policy's floor" if floor is None else floor)
    spool = getattr(environment, "spool_root", None)
    if spool is None:
        info("spool_root", "no SPOOL configured: a held pack stays in the workspace, pending")
    else:
        try:
            add(Path(spool()).is_dir(), "spool_root", "resolved and present")
        except Exception as error:  # noqa: BLE001
            add(False, "spool_root", f"{type(error).__name__}: {str(error)[:150]}")
    local_ok = _local_first_facts(workspace, environment, spool, add, info)
    variables = probes["environment"] if "environment" in probes else storage_roots.workstation_environment()
    add(bool((variables.get("COPREPAN_PRESERVATION_ROOT") or "").strip()), "preservation_root_configured",
        "COPREPAN_PRESERVATION_ROOT is set (not resolved, not contacted)" if (variables.get("COPREPAN_PRESERVATION_ROOT") or "").strip() else "COPREPAN_PRESERVATION_ROOT is unset: refused, never a default")
    held = R.transfer_held(environment.preservation_root)
    info("transfer_gate", "open: the worker would transfer now" if held is None else f"HELD (the worker waits and spools): {held}")
    if local_ok is not None:                      # CPD-0068, start_without_share: the share being away is a state, not a failure, while the local facts hold
        state = "SHARE_GATE_OPEN" if held is None else "SHARE_UNAVAILABLE_LOCAL_OK" if local_ok else "SHARE_UNAVAILABLE_LOCAL_FAILED"
        info("share_state", state + ("" if held is None else f" ({held})"))
    task = probes["task"]() if "task" in probes else probe_task()
    if task is None:
        info("scheduled_task", "could not be asked on this system")
    else:
        add(task == (expect_task == "present"), "scheduled_task", f"{TASK_NAME} is {'registered' if task else 'not registered'} (expected: {expect_task})")
    add(not SV.lock_held(workspace.root), "workspace_lock_free", "no CO.PRE.PAN process holds the workspace's writer lock" if not SV.lock_held(workspace.root) else "a process holds the workspace's writer lock (a controller or a finalizer is writing)")
    try:
        import intake_operator as OP

        running = OP.other_intake_running(runtime)
    except Exception as error:  # noqa: BLE001
        running = f"intake states could not be read: {type(error).__name__}"
    add(running is None, "no_unfinished_intake", "every intake of the workspace is finalized" if running is None else running)
    found = probes["processes"]() if "processes" in probes else probe_processes()
    info("other_processes", "could not be listed on this system" if found is None else (f"{len(found)} CO.PRE.PAN python processes: {found[:4]}" if found else "none"))
    return rows


def _local_first_facts(workspace, environment, spool, add, info) -> bool | None:
    """The local facts of local-first operation (CPD-0068), local reads only: the spool lies on a volume other than the runtime's, its
    bytes against the unified ceiling, the pending spool records. ``None`` without a ``local_first`` section (nothing is added: the
    readiness is what it was); otherwise whether the facts hold -- a FAIL row each when ``start_without_share`` makes them the basis
    of starting without the share, an INFO row otherwise."""
    from coprepan import local_first, outage_spool

    local = getattr(getattr(environment, "resource_policy", None), "local_first", None)
    if local is None:
        return None
    gate = add if local.start_without_share else (lambda ok, name, detail: info(name, ("ok: " if ok else "NOT MET: ") + detail))
    holds = True
    if spool is None:
        info("local_spool_independent", "no SPOOL configured (already said above as INFO): there is no second local copy, so no pack can be DUAL")
        return False
    try:
        directory = Path(spool())
        independent = local_first.independent_volumes(workspace.root, directory)
        gate(independent, "local_spool_independent", "the spool lies on a volume other than the runtime's" if independent else "the spool is not on a volume of its own (or a volume could not be read): a spooled pack would not be a second copy")
        held_bytes = outage_spool.spooled_bytes(directory) if directory.is_dir() else 0
        within = held_bytes <= local.spool_max_bytes
        gate(within, "local_spool_bytes", f"{held_bytes} bytes in the spool, ceiling {local.spool_max_bytes} (local_first.spool_max_gib)")
        pending_dir = directory / "state" / "pending"
        records = sum(1 for e in os.scandir(pending_dir) if e.name.endswith(".json")) if pending_dir.is_dir() else 0
        info("local_spool_records", f"{records} pending spool records (released by the worker once their packs are receipted)")
        holds = independent and within
    except Exception as error:  # noqa: BLE001 - a spool that cannot be read is a finding, not a crash
        gate(False, "local_spool_independent", f"{type(error).__name__}: {str(error)[:150]}")
        holds = False
    return holds


def print_readiness(rows: list[tuple[str, str, str]]) -> int:
    for status, name, detail in rows:
        print(f"{status:<5} {name:<30} {detail}")
    failed = [name for status, name, _ in rows if status == "FAIL"]
    print("READY" if not failed else f"NOT READY: {', '.join(failed)}")
    return 1 if failed else 0


def main(argv: list[str] | None = None, *, repository: Path = REPOSITORY, loader=None, probes: dict | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="what the worker has in front of it (local reads only)")
    check = commands.add_parser("readiness", help="PASS/FAIL per prerequisite of regular operation (local reads only; no share contact)")
    check.add_argument("--phase", choices=("pre-arm", "post-disarm"), default="pre-arm")
    check.add_argument("--expect-task", choices=("absent", "present"), default="absent")
    step = commands.add_parser("step", help="one bounded step now")
    step.add_argument("--max-packs", type=int, default=50)
    step.add_argument("--max-seconds", type=float, default=600.0)
    run = commands.add_parser("run", help="the worker process")
    run.add_argument("--max-packs", type=int, default=50, help="per step")
    run.add_argument("--step-max-seconds", type=float, default=600.0)
    run.add_argument("--interval-seconds", type=float, default=30.0)
    run.add_argument("--idle-exit-seconds", type=float, default=None)
    run.add_argument("--max-seconds", type=float, default=None)
    run.add_argument("--pause-seconds", type=float, default=0.0, help="between two packs (one stream, as CO.RA.PAN asks)")
    stop = commands.add_parser("stop", help="ask a running worker to end")
    stop.add_argument("--clear", action="store_true")
    arguments = parser.parse_args(argv)
    W, environment, options, _ = _setup(repository, loader)
    workspace = environment.workspace
    if arguments.command == "readiness":
        return print_readiness(readiness(workspace, environment, {"RUNTIME": workspace.root}, phase=arguments.phase, expect_task=arguments.expect_task, probes=probes))
    if arguments.command == "status":
        print(json.dumps({"summary": W.summary(workspace), "status": W.read_status(workspace)}, indent=2, ensure_ascii=False, default=str))
        return 0
    if arguments.command == "stop":
        path = W.worker_directory(workspace) / W.STOP_FILE
        if arguments.clear:
            path.unlink(missing_ok=True)
            print("stop request removed")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("stop\n", encoding="utf-8", newline="\n")
            print("stop requested: the worker ends after the pack it is on")
        return 0
    from coprepan.exclusive import WorkspaceBusy

    try:
        if arguments.command == "step":
            result = W.run_step(workspace, environment.preservation_root, max_packs=arguments.max_packs, max_seconds=arguments.max_seconds, **options)
        else:
            result = W.run_loop(workspace, environment.preservation_root, max_packs=arguments.max_packs, max_seconds=arguments.max_seconds,
                                interval_seconds=arguments.interval_seconds, idle_exit_seconds=arguments.idle_exit_seconds,
                                pause_seconds=arguments.pause_seconds, step_max_seconds=arguments.step_max_seconds, **options)
    except WorkspaceBusy:
        print("another preservation worker holds the lock: refused")
        return 3
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
