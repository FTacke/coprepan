"""The workflow of a bounded, timed intake (decision CPD-0029; runbook §12).

An intake runs for hours and must not depend on the session that started it. So the workflow is in
three parts, and each is a command of this tool:

``plan``     build the plan of an intake from an intake-readiness file. Deterministic; no request.

``start``    under a committed **intake authorisation record**: check everything, arm, run the full
             test suite on the arming commit, build and freeze the baseline, run the preflight, write
             the intake's state (the clock starts there, and the deadline is fixed) and hand the
             intake to a scheduled task of the operating system. It returns as soon as the controller
             runs. Anything that fails before the state is written disarms again.

``tick``     what the scheduled task runs every few minutes, and the only thing that makes requests:
             while the intake is ``RUNNING`` and its deadline has not come, be the controller (or
             leave at once when another process is); afterwards finalize — preserve, verify, receipt,
             measurement, report — **disarm**, and remove the task. Restartable at every point.

``status``, ``stop``, ``import-report`` — read the state; ask a running controller to stop; copy a
finished intake's report from the runtime workspace into the checkout (it commits nothing).

Local-first operation (CPD-0068; only with a ``local_first`` section in the resource policy, except where it says "always"):

* a ``start`` while the preservation share is away begins as ``DEFERRED_LOCAL`` -- if the local safety state allows it (spool on another volume
  and above its floor, runtime above its floor, the debt of earlier runs inside its bounds, and the identity the share was last verified to have
  cached and equal to ``COPREPAN_PRESERVATION_TARGET_ID``) -- and pins that cached identity as such. The share is looked at before anything is
  armed and again after the suite. A wrong marker on a reachable root is not an outage and still refuses. Always: any storage refusal after the
  arming ends in the clean stop and the disarming, never in an exception;
* a ``tick`` turns the switch off as soon as the state is anything but ``RUNNING`` (always), before it drains or finalizes: a share that is away
  holds the finalization, never the switch. It also asks the worker supervisor to keep the preservation worker alive (always, controller /6);
* an earlier intake that is disarmed cleanly and waits for its finalization does not stop the next start -- once: when another intake has been
  started after it ended already and the finalization can run (share reachable, no transfer hold), the next start waits for it;
* the intake task repeats without end and also runs at logon; ``register-watch`` installs a permanent ``watch`` task that keeps the preservation
  worker alive while a backlog is open and gives an unfinalized intake its task back, with or without a running acquisition.

It asks nothing and accepts nothing typed: what stands in the place of the person is the record, as in
the delegated canary mode (CPD-0023). There is no force option. The only git operations it makes
unattended are the ones a canary makes — the commit of the one switch and a plain push, never a
forced one, never a rebase, never another file; when the push is refused the report says so, and the
file on disk, which is what the controller obeys, is ``disabled`` either way.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

import canary_operator as O  # noqa: E402

POLICY_RELATIVE = O.POLICY_RELATIVE
REQUIRED_FREE_BYTES = O.REQUIRED_FREE_BYTES
TICK_MINUTES = 5
WATCH_MINUTES = 15           # CPD-0068: the permanent preservation watch
WATCH_TASK_NAME = "coprepan-preservation-watch"
WATCH_LOG_BYTES = 1024 * 1024
OVERTAKEN_WAIT_HOURS = 72    # CPD-0068: how long a start waits, at most, for an overtaken finalization that does not finish
START_WAIT_FILE = "start_waited.json"
MAX_CONTROLLER_FALLS = 6     # a controller that fell is started again by the next tick; after this many falls the intake ends as FAILED and is finalized
PINNED_FILES = ("registry", "policy", "crawler_identity", "schedule_policy", "candidate_rules")
Stop = O.Stop


NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)       # a windowless task must not open a console for every git call


def make_runner(repository: Path):
    """The canary tool's runner, for a process that may have no console: output is always captured, and no window opens."""
    def run(*command: str, capture: bool = False) -> str:
        done = subprocess.run(command, cwd=repository, text=True, capture_output=True, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW,
                              env={**os.environ, "PYTHONPATH": "src"}, encoding="utf-8", errors="replace")
        if done.returncode != 0:
            raise Stop(f"{' '.join(command[:4])} … exited {done.returncode}\n{done.stdout[-1500:]}\n{done.stderr[-1500:]}")
        return done.stdout
    return run


def task_name(intake_id: str) -> str:
    return f"coprepan-intake-{intake_id}"


def state_directory(runtime: Path, intake_id: str) -> Path:
    return Path(runtime) / "intake" / intake_id


# --- the environment of a controller ---------------------------------------------------------------------------


def require_fresh_stock(plan: dict, runtime: Path, now: datetime) -> None:
    """M2: an intake steered by the stock (``intake-controller/5`` and ``/6``) starts only with a current stock of the quarter."""
    from coprepan import exchange, intake, quarter
    if plan["controller"] not in intake.ADAPTIVE_CONTROLLERS:
        return
    label = quarter.current_quarter(now, None).label
    _, stock_status, detail = exchange.read_latest_stock(runtime, label, now=now)
    if stock_status != exchange.FRESH:
        raise Stop(f"the scientific stock of {label} is {stock_status}, not {exchange.FRESH}: {detail}")


def load_environment(repository: Path, *, need_preservation: bool = False):
    """Everything a controller or a finalizer runs against, as this checkout and this workstation configure it.

    ``need_preservation``: resolve the PRESERVATION root now (a start checks the target's readiness). Otherwise (every tick of a
    running intake) it is **not** resolved here: the controller resolves it through the share gate when it preserves, so a share
    that is away is neither contacted at every tick nor a reason for the tick to fail (CPD-0033); ``roles["PRESERVATION"]`` is
    then ``None``, a statement, never a default."""
    from coprepan import candidate_filter, core_pipeline, crawler_identity, intake, policy, registry, schedule, storage_roots
    from coprepan import canary_driver

    from coprepan import local_first, primary_backup, resource_policy

    workstation = storage_roots.workstation_environment()
    if need_preservation:
        roles = storage_roots.resolve_configured_roles(env=workstation)
    else:
        shared = ("COPREPAN_PRESERVATION_ROOT", "COPREPAN_BACKUP_ROOT")     # the share, and the backup whose volume check needs it
        roles = storage_roots.resolve_configured_roles(env={k: v for k, v in workstation.items() if k not in shared})
    resources = resource_policy.load_policy(resource_policy.default_policy_path(repository))
    # CPD-0033: every resolution of the share goes through the persisted back-off; after a failed contact the share is not
    # contacted again before the back-off ends (and not while CO.RA.PAN's fresh observation says it is degraded).
    gate = resource_policy.ShareGate(roles["RUNTIME"], resources, env=workstation)
    # CPD-0035: the controller resolves the root to write new preservation, so the gate's transfer purpose holds it also while
    # CO.RA.PAN's fresh observation says the share is slow or recovering, and while PAUSE_IO exists; the packs stay pending.
    environment = intake.Environment(
        workspace=core_pipeline.Workspace(roles["RUNTIME"]), registry=registry.load_registry(repository / "config" / "outlet_registry.json"),
        policy=policy.load_policy(repository / "config" / "acquisition_policy.json"), identity=crawler_identity.load_identity(repository / "config" / "crawler_identity.json"),
        schedule_policy=schedule.load_schedule_policy(repository / "config" / "schedule_policy.json"),
        candidate_rules=candidate_filter.load_rules(repository / "config" / "candidate_rules.json"),
        preservation_root=gate.guard(lambda: storage_roots.resolve_root("PRESERVATION", env=storage_roots.workstation_environment()), transfer=True),
        # intake-controller/6: the controller only READS the root (derivation of a pack the worker preserved); a read is not a transfer, so
        # PAUSE_IO / the quiet window / a slow share do not hold it, only the persisted back-off and a degraded share do.
        read_root=gate.guard(lambda: storage_roots.resolve_root("PRESERVATION", env=storage_roots.workstation_environment()), transfer=False),
        # CPD-0068: with a ``local_first`` section the controller and the worker write the spool under one policy (``spool_max_gib``, the SPOOL
        # floor); without it the canary's 10 GiB / 20 GiB as before.
        spool_root=(lambda: roles["SPOOL"]) if roles.get("SPOOL") is not None else None, spool_policy=local_first.spool_policy(resources) or canary_driver.CANARY_SPOOL,
        resource_policy=resources)
    if workstation.get("COPREPAN_BACKUP_ROOT"):                # where a running backup holds its lock (never read from or written to here)
        roles = {**roles, "BACKUP_STATE": Path(workstation["COPREPAN_BACKUP_ROOT"]) / primary_backup.STATE}
    return environment, roles


def backup_running(roles) -> str | None:
    """Why the finalization waits for the daily preservation backup, or ``None``. A finalization re-hashes every master of its
    intake on the share the backup is reading (CPD-0059): one after the other is faster for both. Asked by trying the
    backup's own lock and releasing it at once."""
    from coprepan.exclusive import WorkspaceBusy, exclusive

    state = roles.get("BACKUP_STATE")
    if state is None or not Path(state).is_dir():
        return None
    try:
        with exclusive(Path(state), "ask whether a backup runs"):
            return None
    except WorkspaceBusy:
        return "the preservation backup is running: the finalization starts when it has ended"


def permission(repository: Path, baseline: dict, plan_path: Path, plan_sha256: str):
    """``None`` while the intake may go on, or the reason it may not: the switch, and every file the baseline pins.
    Read from disk each time it is asked — turning the switch off in the file stops a running intake at its next request.
    """
    from coprepan.canonical import record_json, sha256_bytes

    files = {name: repository / baseline[name]["path"] for name in PINNED_FILES}

    def check() -> str | None:
        try:
            if O.switch_state(policy=repository / POLICY_RELATIVE) != "enabled":
                return "external_acquisition is `disabled` in the policy file"
            for name, path in files.items():
                if sha256_bytes(path.read_bytes()) != baseline[name]["sha256"]:
                    return f"{baseline[name]['path']} is not the file the baseline pins"
            if sha256_bytes(record_json(json.loads(plan_path.read_text(encoding="utf-8")))) != plan_sha256:
                return "the plan file is not the plan the intake was started with"
        except (OSError, ValueError, Stop) as error:
            return f"the pinned configuration cannot be read: {error}"
        return None
    return check


# Records that routine work appends below ``config`` and that no intake reads (CPD-0084): the own-material verdicts and the
# outlet-profile side tables. Exactly these; every other file below ``config`` is code.
RECORD_FILES = re.compile(r"config/validation/own_material_verdicts\.json"
                          r"|config/outlet_profiles/coprepan-outlet-profile-v1_[0-9a-f]{64}\.json")


def code_unchanged(run, pinned_commit: str) -> str | None:
    """``None`` when the code is the code of the pinned commit: HEAD may have moved on by documents only, and nothing
    under ``src``, ``scripts`` or ``config`` is modified in the working tree (the switch at the end excepted: it is checked by itself).
    """
    try:
        # ``-z``: names as they are (a quoted non-ASCII name would not read as a document); ``--no-renames``: both names of a move
        listed = run("git", "diff", "--no-renames", "--name-only", "-z", pinned_commit, "HEAD", capture=True).split("\0")
        changed = [name for name in listed if name and not name.startswith("docs/") and not RECORD_FILES.fullmatch(name)]
        status = run("git", "status", "--porcelain", "--untracked-files=all", "--", "src", "scripts", "config", capture=True)
        dirty = [line[3:] for line in status.splitlines() if not RECORD_FILES.fullmatch(line[3:])]
    except Stop as failure:
        return f"git could not be asked: {failure}"
    if changed or dirty:
        return f"the checkout differs from the pinned commit beyond documents: {(changed + dirty)[:6]}"
    return None


# --- disarming --------------------------------------------------------------------------------------------------


def disarm(run, repository: Path, intake_id: str) -> list[str]:
    """Turn the switch off in the file — first, and whatever else fails — then commit that one file and push.
    Never raises, never forces, never touches another path. Returns what could not be done; the state reported is read back.
    """
    policy, problems = repository / POLICY_RELATIVE, []
    try:
        if O.switch_state(policy=policy) != "disabled":
            O.set_switch("disabled", policy)
    except (Stop, OSError) as failure:
        problems.append(f"the file: {failure}")
    try:
        if run("git", "rev-parse", "--abbrev-ref", "HEAD", capture=True).strip() != "main":
            problems.append("the checkout is not on main: the switch is off in the file and was not committed")
        else:
            if O.git_changed(run, POLICY_RELATIVE):
                # A commit of this path and no other: whatever else is staged or modified stays as it is.
                run("git", "commit", "-q", "-m", f"Disarm after the intake {intake_id}: external_acquisition disabled", "--", POLICY_RELATIVE)
            try:
                run("git", "push", "origin", "main")
            except Stop as failure:
                problems.append(f"the push (a plain push, not forced; the file and the local commit are fine): {str(failure)[:200]}")
    except Stop as failure:
        problems.append(f"the commit: {str(failure)[:200]}")
    try:
        if O.switch_state(policy=policy) != "disabled":
            problems.append("the file on disk still says `enabled`")
        for reference in ("HEAD", "origin/main"):
            if O.switch_state(run("git", "show", f"{reference}:{POLICY_RELATIVE}", capture=True)) != "disabled":
                problems.append(f"{reference} still says `enabled`")
    except Stop as failure:
        problems.append(f"reading the state back: {failure}")
    return problems


def cleanly_disarmed(state: dict) -> bool:
    """Whether the state records a disarming that was clean (the file, HEAD and origin/main all said `disabled`). ``True`` is what a start that
    never began writes; a dict is what the tick writes."""
    disarmed = state.get("disarmed")
    return disarmed is True or (isinstance(disarmed, dict) and disarmed.get("clean") is True)


# --- the preservation worker ------------------------------------------------------------------------------------


WORKER_ENSURE_TIMEOUT_SECONDS = 120
WORKER_RESTARTS_KEPT = 20


def console_interpreter() -> str:
    """The interpreter whose output can be read: ``python.exe`` beside this one (a task runs ``pythonw.exe``, which has no stdout to capture)."""
    console = Path(sys.executable).with_name("python.exe")
    return str(console if console.exists() else sys.executable)


def ensure_worker(repository: Path, intake_id: str | None, *, runner=subprocess.run) -> dict:
    """CPD-0068: ask the worker supervisor to make sure the preservation worker of this intake is running -- started again after a reboot or a
    crash, never when an operator stopped it on purpose (the supervisor decides: ``started``, ``alive``, ``stopped_by_operator``, ``refused``).
    A subprocess of the script, so that nothing of the supervisor runs in this process; its one JSON answer is returned. **Never raises**: a
    tick that cannot ask is a tick that records ``{"action": "error"}`` and goes on."""
    command = [console_interpreter(), str(repository / "scripts" / "preservation_worker_supervisor.py"), "ensure", *(["--intake", intake_id] if intake_id else [])]
    try:
        done = runner(command, cwd=repository, text=True, capture_output=True, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, encoding="utf-8",
                      errors="replace", timeout=WORKER_ENSURE_TIMEOUT_SECONDS, env={**os.environ, "PYTHONPATH": "src"})
        text = (done.stdout or "").strip()
        answer = json.loads(text[text.index("{"):]) if "{" in text else None
        if not isinstance(answer, dict) or "action" not in answer:
            return {"action": "error", "detail": f"exit {done.returncode}: {(text or (done.stderr or '').strip())[:300]}"}
        return answer
    except Exception as error:  # noqa: BLE001 - a missing script, a timeout, unreadable output: the tick records it and goes on
        return {"action": "error", "detail": f"{type(error).__name__}: {str(error)[:300]}"}


def record_worker_ensure(state_dir: Path, answer: dict, at: str) -> None:
    """Write the answer into the state (``worker_ensure``; ``worker_restarts`` when the supervisor started the worker). Skipped, not waited for, when
    a controller holds the state directory: the state is not rewritten from a second process while it is the controller's."""
    from coprepan import intake
    from coprepan.exclusive import WorkspaceBusy, exclusive

    try:
        with exclusive(state_dir, "record the worker ensure"):
            state = intake.read_state(state_dir)
            state["worker_ensure"] = {"at": at, **answer}
            if answer.get("action") == "started":
                state["worker_restarts"] = (state.get("worker_restarts") or []) + [{"at": at, **answer}]
                del state["worker_restarts"][:-WORKER_RESTARTS_KEPT]
            intake.write_state(state_dir, state)
    except (WorkspaceBusy, intake.IntakeStopped, OSError):
        pass


def merge_state(state_dir: Path, changes: dict) -> bool:
    """CPD-0068 (second review #2): write the keys a tick owns into a **fresh** read of the state, under the state lock. Another intake's controller
    holds this state's lock in ``serve_closed_intakes`` and writes its unit counters; a tick that wrote the older copy it read before would lose that
    update. Never waits: a busy state is skipped (``False``) and the next tick writes again -- what a tick owns is repeatable."""
    from coprepan import intake
    from coprepan.exclusive import WorkspaceBusy, exclusive

    try:
        with exclusive(state_dir, "tick state update"):
            fresh = intake.read_state(state_dir)
            fresh.update(changes)
            intake.write_state(state_dir, fresh)
        return True
    except WorkspaceBusy:
        return False


# --- the scheduled task -----------------------------------------------------------------------------------------


def _powershell(command: str) -> subprocess.CompletedProcess:
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          creationflags=NO_WINDOW, encoding="utf-8", errors="replace")


def interpreter() -> str:
    """The interpreter a task runs: the windowless one beside this interpreter, where there is one."""
    windowless = Path(sys.executable).with_name("pythonw.exe")
    return str(windowless if windowless.exists() else sys.executable)


def task_command(repository: Path, name: str, argument: str, minutes: int, limit: str, description: str) -> str:
    """The PowerShell that registers and starts a CO.PRE.PAN task of this tool. CPD-0068: it repeats **without end** (a finalization may wait for
    the share for the whole 14 days of the preservation debt, and longer: the task goes away when its work is done, not when a period ends) and
    it also runs at the logon of this user, so that a reboot costs nothing until the next repetition. Interactive: without a logon nothing runs."""
    script = repository / "scripts" / "intake_operator.py"
    return (
        f"$a = New-ScheduledTaskAction -Execute '{interpreter()}' -Argument '\"{script}\" {argument}' -WorkingDirectory '{repository}'; "
        f"$t = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes {minutes}); "
        "$l = New-ScheduledTaskTrigger -AtLogOn -User ($env:USERDOMAIN + '\\' + $env:USERNAME); "
        "$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew "
        f"-ExecutionTimeLimit {limit}; "
        f"Register-ScheduledTask -TaskName '{name}' -Action $a -Trigger @($t, $l) -Settings $s -Description '{description}' -Force -ErrorAction Stop | Out-Null; "
        f"Start-ScheduledTask -TaskName '{name}'")


def register_task(repository: Path, intake_id: str) -> str | None:
    """Register and start the task that keeps the intake alive and ends it. ``None``, or why it could not be done."""
    done = _powershell(task_command(repository, task_name(intake_id), f"tick --intake {intake_id}", TICK_MINUTES, "([TimeSpan]::Zero)",
                                    f"CO.PRE.PAN intake {intake_id}: resume and finalize (removes itself)"))
    return None if done.returncode == 0 else (done.stderr or done.stdout).strip()[:600]


def register_watch(repository: Path) -> str | None:
    """Register and start the permanent preservation watch (:func:`command_watch`). ``None``, or why it could not be done."""
    done = _powershell(task_command(repository, WATCH_TASK_NAME, "watch", WATCH_MINUTES, "(New-TimeSpan -Minutes 10)",
                                    "CO.PRE.PAN preservation watch (CPD-0068): the worker while a backlog is open, and the task of an unfinalized intake"))
    return None if done.returncode == 0 else (done.stderr or done.stdout).strip()[:600]


def remove_watch() -> str | None:
    done = _powershell(f"if (Get-ScheduledTask -TaskName '{WATCH_TASK_NAME}' -ErrorAction SilentlyContinue) {{ Unregister-ScheduledTask -TaskName '{WATCH_TASK_NAME}' -Confirm:$false }}")
    return None if done.returncode == 0 else (done.stderr or done.stdout).strip()[:300]


def remove_task(intake_id: str) -> str | None:
    done = _powershell(f"if (Get-ScheduledTask -TaskName '{task_name(intake_id)}' -ErrorAction SilentlyContinue) {{ Unregister-ScheduledTask -TaskName '{task_name(intake_id)}' -Confirm:$false }}")
    return None if done.returncode == 0 else (done.stderr or done.stdout).strip()[:300]


def task_exists(intake_id: str) -> bool:
    return _powershell(f"if (Get-ScheduledTask -TaskName '{task_name(intake_id)}' -ErrorAction SilentlyContinue) {{ exit 0 }} else {{ exit 3 }}").returncode == 0


def stay_awake() -> None:
    """Ask the system not to sleep while this process runs (Windows; released when the process ends)."""
    if os.name == "nt":
        import ctypes

        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)       # ES_CONTINUOUS | ES_SYSTEM_REQUIRED


# --- plan ------------------------------------------------------------------------------------------------------


def command_plan(arguments, repository: Path) -> int:
    from coprepan import intake, policy
    from coprepan.canonical import record_json, sha256_bytes

    readiness_bytes = arguments.readiness.read_bytes()
    budget = intake.IntakeBudget(
        duration_seconds=arguments.duration_seconds, cycle_seconds=arguments.cycle_seconds, item_requests_per_outlet=arguments.item_requests_per_outlet,
        item_requests_per_outlet_hour=arguments.item_requests_per_outlet_hour, item_requests_per_origin=arguments.item_requests_per_origin,
        total_requests=arguments.total_requests, items_per_outlet_cycle=arguments.items_per_outlet_cycle,
        backlog_items_per_outlet_cycle=arguments.backlog_items_per_outlet_cycle)
    plan = intake.build_plan(json.loads(readiness_bytes.decode("utf-8")), intake_id=arguments.intake_id, budget=budget,
                             policy=policy.load_policy(repository / "config" / "acquisition_policy.json"),
                             registry_sha256=sha256_bytes((repository / "config" / "outlet_registry.json").read_bytes()),
                             readiness_sha256=sha256_bytes(readiness_bytes), outlets=arguments.outlet or None)
    if arguments.out.exists():
        raise SystemExit(f"{arguments.out.name} exists: a plan is written once")
    arguments.out.parent.mkdir(parents=True, exist_ok=True)
    arguments.out.write_bytes(record_json(plan))
    print(json.dumps({"plan": arguments.out.as_posix(), "plan_sha256": sha256_bytes(record_json(plan)), "totals": plan["totals"], "left_out": plan["left_out"],
                      "bulk_channels_not_polled": {o["outlet_id"]: o["bulk_channels_not_polled"] for o in plan["outlets"] if o["bulk_channels_not_polled"]}}, indent=2))
    return 0


# --- start -----------------------------------------------------------------------------------------------------


def authorized_plan(run, repository: Path, record_path: Path, today):
    """The record, the plan it names and the block a baseline pins — or a stop. Nothing is armed here."""
    from coprepan import intake, quarter_release

    try:
        relative = record_path.resolve().relative_to(repository.resolve()).as_posix()
    except ValueError as failure:
        raise Stop("the authorisation record is not a file of this checkout") from failure
    if not relative.startswith(intake.AUTHORIZATION_RECORDS + "/"):
        raise Stop(f"an intake authorisation lies in {intake.AUTHORIZATION_RECORDS}/")
    commits = run("git", "log", "--format=%H", "--", relative, capture=True).split()
    if len(commits) != 1:
        raise Stop(f"an authorisation record is written once: {len(commits)} commits touched {relative}")
    record_bytes = (repository / relative).read_bytes()
    record = json.loads(record_bytes.decode("utf-8"))
    try:
        intake.validate_authorization(record)
        plan_relative = record["intake"]["plan"]
        if len(run("git", "log", "--format=%H", "--", plan_relative, capture=True).split()) != 1:
            raise Stop(f"a plan is written once: {plan_relative} is not committed exactly once")
        plan = json.loads((repository / plan_relative).read_text(encoding="utf-8"))
        intake.check_authorization(record, plan, plan_path=plan_relative, policy_version=plan["policy_version"], today=today)
        quarter_release.check_record_in_checkout(run, repository, record, relative, plan, today)
    except intake.IntakeStopped as refusal:
        raise Stop(f"the authorisation does not cover this intake: {refusal}") from refusal
    return record, plan, plan_relative, intake.authorization_block(record, relative, record_bytes)


def other_intake_running(runtime: Path, *, waiting_may_stand: bool = False) -> str | None:
    """Why another intake stops this start, or ``None``. Every intake not yet finalized does, as before -- unless ``waiting_may_stand`` (CPD-0068,
    ``local_first``): an intake that is no longer ``RUNNING``, whose switch is off **cleanly** and which has not been finalized yet is only waiting
    for its preservation (its finalization waits for the share, and takes the ledger-writer lock when it runs); it is no reason not to ask."""
    for path in sorted((Path(runtime) / "intake").glob("*/state.json")):
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return f"{path.parent.name}: its state cannot be read"
        if state.get("finalized") is not None:
            continue
        if waiting_may_stand and state.get("status") != "RUNNING" and cleanly_disarmed(state) and state.get("closed_out") is not None:
            continue
        if not waiting_may_stand or state.get("status") == "RUNNING":
            why = ""
        elif not cleanly_disarmed(state):
            why = " (and not recorded as cleanly disarmed)"
        else:
            # fail-closed (second review #4): an intake whose local close-out failed (``close_out_error``) or that is not a /6 intake (never closed out)
            # keeps blocking; the operator reads why
            failed = (state.get("close_out_error") or {}).get("error")
            why = " (and not closed out locally: its open packs and runs are still to be sealed and closed)" + (f"; its close-out failed: {failed}" if failed else "")
        return f"{path.parent.name} is {state.get('status')} and not finalized{why}"


def start_first_waited(runtime: Path, waiting: str, now: datetime) -> datetime:
    """CPD-0068: when a start was first refused for the finalization of ``waiting`` -- written once beside its state, never rewritten."""
    from coprepan.canonical import record_json, write_bytes_atomic

    path = state_directory(runtime, waiting) / START_WAIT_FILE
    try:
        return datetime.fromisoformat(json.loads(path.read_text(encoding="utf-8"))["first_refused_at"].replace("Z", "+00:00"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        write_bytes_atomic(path, record_json({"first_refused_at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}))
        return now


def another_intake_running(runtime: Path, own_intake: str) -> str | None:
    """The id of another intake of the workspace whose state is ``RUNNING`` (it owns the one switch), or ``None``. An unreadable state is not
    guessed at: it counts as not running (it cannot have been started: a start needs the switch found disabled)."""
    for path in sorted((Path(runtime) / "intake").glob("*/state.json")):
        if path.parent.name == own_intake:
            continue
        try:
            if json.loads(path.read_text(encoding="utf-8")).get("status") == "RUNNING":
                return path.parent.name
        except (OSError, ValueError):
            continue
    return None


def disarm_unless_taken_over(run, repository: Path, runtime: Path, intake_id: str) -> tuple[list[str], str | None]:
    """CPD-0068 (review #15): :func:`disarm` -- except while **another intake is ``RUNNING``**. The one switch then belongs to it: its start
    required the switch found ``disabled``, so this intake's arming is over, and a task of this one that disarmed again would switch the
    running intake off. ``(problems, skipped)``: the problems of the disarming, or ``([], why it was not touched)``."""
    running = another_intake_running(runtime, intake_id)
    if running is not None:
        return [], f"{running} is RUNNING and owns the switch (it started on a switch found disabled): not touched"
    return disarm(run, repository, intake_id), None


def disarmed_record(stamp: str, problems: list[str], skipped: str | None) -> dict:
    """The ``disarmed`` entry of a state: clean when nothing is wrong, or when the switch was not this intake's to touch (``skipped`` says why)."""
    return {"at": stamp, "clean": not problems, "problems": problems, **({"skipped": skipped} if skipped else {})}


# --- the start without the share (CPD-0068) ----------------------------------------------------------------------


MODE_DIRECT, MODE_DEFERRED = "DIRECT", "DEFERRED_LOCAL"


def start_environment(repository: Path, loader):
    """``(environment, roles, away)``: the environment of a start with the PRESERVATION root resolved, or -- when **only the share** is not
    reachable (``StorageRootUnreachable`` of the PRESERVATION role, which a ``ShareBackingOff`` is) -- the environment without it and the reason.
    A wrong or missing marker on a reachable root (``StorageTargetIdentityMismatch``), a read-only root, an unreachable RUNTIME or SPOOL, a
    configuration error: not availability, they stay refusals (``StorageRefusal``, which ``command_start`` ends in a clean stop)."""
    from coprepan import resource_policy, storage_roots

    try:
        environment, roles = loader(repository, need_preservation=True)
        return environment, roles, None
    except storage_roots.StorageRootUnreachable as unreachable:
        if not str(unreachable).startswith("PRESERVATION:") and not isinstance(unreachable, resource_policy.ShareBackingOff):
            raise
        environment, roles = loader(repository)
        return environment, roles, f"{type(unreachable).__name__}: {unreachable}"


def preservation_debt(environment, roles, now: datetime, outlets=None) -> tuple[dict, str | None]:
    """CPD-0068, under ``local_first``: the preservation debt of earlier runs at the time of a start -- ``({"dual_copy", "single_copy", "spool_bytes"},
    why a new start is refused or None)``. Refused beyond the bounds the controller itself obeys (``intake.pending_refusal``: single-copy packs by
    ``pending``, dual-copy packs by ``local_first.dual_copy``, the RUNTIME and, with dual-copy packs, the SPOOL floor) or when the spool holds more than
    ``local_first.spool_max_bytes``. A debt is no reason by itself: the share being away for a day is what the dual copy is for. Only packs
    **handed over to the worker** are counted (second review #1); pending packs nobody handed over are in ``debt["foreign_unmanaged_pending"]``."""
    from coprepan import canary_driver, intake, outage_spool

    spool = roles.get("SPOOL")
    spool = Path(spool) if spool is not None and Path(spool).is_dir() else None
    every = sorted(canary_driver.pending_pack_ids(environment.workspace))
    # Second review #1: only a pack the intake's machinery can preserve counts toward a bound -- the packs **handed over to the worker** (an inbox
    # entry stands: the worker preserves it whatever the outlet, and the inline catch-up with no worker). A pending pack nobody handed over (a deferred
    # qualification pack of CPD-0036, preserved by hand on a weekday) would hold every start for good: it is reported as a risk, never refused for.
    pending, unmanaged = intake.split_handed_over(environment.workspace, every)
    if outlets:
        # third review #8: a pending pack of the NEW plan's own outlets without an inbox entry is this intake's to hand over (its controller's
        # reconcile does), so it is managed -- bounded here as there -- not "unmanaged"
        from coprepan import pack

        own = set(outlets)
        def _is_own(identifier):
            try:
                return pack.pack_outlet(identifier) in own
            except pack.PackError:          # a name that is no pack id stays unmanaged (reported, never a bound)
                return False

        mine = [p for p in unmanaged if _is_own(p)]
        pending, unmanaged = sorted(set(pending) | set(mine)), [p for p in unmanaged if p not in set(mine)]
    dual, single, _ = intake.classify_pending(environment, pending, now)
    spooled = outage_spool.spooled_bytes(spool) if spool is not None else 0
    debt = {"dual_copy": len(dual), "single_copy": len(single), "spool_bytes": spooled}
    risk = intake.unmanaged_report(environment.workspace, unmanaged)
    if risk is not None:
        debt["foreign_unmanaged_pending"] = risk
    why = intake.pending_refusal(environment, pending, now)
    ceiling = environment.resource_policy.local_first.spool_max_bytes
    if why is None and spooled > ceiling:
        why = f"the spool holds {spooled} bytes, more than local_first.spool_max_gib ({ceiling} bytes)"
    return debt, why


def deferred_refusals(environment, roles, workstation) -> tuple[dict | None, list[str]]:
    """``(cached identity, reasons)``: what a start with the share away needs of the **local** safety state -- all of it, or the start does not
    happen. The SPOOL role resolved, writable (resolution probes it) and above its floor; the spool on another volume than the runtime's (a second
    copy on the same volume is not independence); the RUNTIME above its floor; and an identity the share was last
    verified to have, which is the identity ``COPREPAN_PRESERVATION_TARGET_ID`` names."""
    from coprepan import local_first, preservation_target, resource_policy, storage_roots

    reasons: list[str] = []
    policy = environment.resource_policy
    local = getattr(policy, "local_first", None)
    if local is None or not local.start_without_share:
        return None, ["the resource policy does not allow a start without the share (local_first.start_without_share)"]
    spool, runtime = roles.get("SPOOL"), roles.get("RUNTIME")
    if spool is None or not Path(spool).is_dir():
        reasons.append("no SPOOL role is resolved: there is no second local copy")
    else:
        reasons += [r for r in (resource_policy.free_space_refusal("SPOOL", Path(spool), policy),) if r]
        if not local_first.independent_volumes(runtime, Path(spool)):
            reasons.append("the spool is not on a volume of its own (or its volume cannot be read): a second copy there is not independent")
    if runtime is None:
        reasons.append("no RUNTIME role is resolved")
    else:
        reasons += [r for r in (resource_policy.free_space_refusal("RUNTIME", Path(runtime), policy),) if r]
    cached = preservation_target.read_identity_cache(runtime) if runtime is not None else None
    expected = workstation.get(storage_roots.EXPECTED_IDENTITY_VARIABLE, "").strip()
    if cached is None:
        reasons.append("no last-verified identity of the preservation target is cached (a start with the share reachable writes it)")
    elif not expected:
        reasons.append(f"{storage_roots.EXPECTED_IDENTITY_VARIABLE} is not set: the cached identity cannot be confirmed")
    elif cached["target_id"] != expected:
        reasons.append(f"the cached identity {cached['target_id']!r} is not the target {storage_roots.EXPECTED_IDENTITY_VARIABLE} names ({expected!r})")
    return cached, reasons


def decide_mode(environment, roles, away: str | None, now: datetime, *, workstation: dict | None = None, outlets=None):
    """How a start preserves: ``(mode, cached identity, debt)`` -- or a :class:`Stop`.

    ``DIRECT``: the share resolves (``away`` is ``None``); the target is checked and its identity read as before. ``DEFERRED_LOCAL``: the share is
    away and the policy and the local safety state allow a start (:func:`deferred_refusals`). Anything else is a :class:`Stop`. Asked twice by
    ``command_start`` -- before anything is armed (a refused start leaves no arming commit) and again after the suite (the share may have gone
    away meanwhile). Without a ``local_first`` section: the share must resolve (a :class:`Stop` otherwise) and nothing about the debt is asked."""
    from coprepan import storage_roots

    workstation = storage_roots.workstation_environment() if workstation is None else workstation
    local = getattr(environment.resource_policy, "local_first", None)
    debt, debt_why = preservation_debt(environment, roles, now, outlets) if local is not None else (None, None)
    if debt_why is not None:
        raise Stop(f"the preservation debt of earlier runs is beyond its bounds: {debt_why}")
    if away is None:
        return MODE_DIRECT, None, debt
    cached, reasons = deferred_refusals(environment, roles, workstation)
    if reasons:
        raise Stop(f"the preservation share is not available ({away}) and a start without it is not permitted: " + "; ".join(reasons))
    return MODE_DEFERRED, cached, debt


def command_start(arguments, repository: Path, run, today=None, register=register_task, loader=None) -> int:
    from coprepan import (canary, canary_driver, exchange, freeze, incremental_check, intake, outage_spool, policy, preservation_target,
                          quarter, recovery, registry, resource_policy, storage_roots)
    from coprepan.canonical import record_json, sha256_bytes, write_bytes_exclusive

    day = today or datetime.now().astimezone().date()
    policy_path = repository / POLICY_RELATIVE
    loader = loader or load_environment
    armed, started, status, intake_id = False, False, 0, "start"
    try:
        # §0 — before anything; nothing is armed yet
        if run("git", "status", "--porcelain", capture=True).strip():
            raise Stop("the working tree is not clean")
        run("git", "fetch", "origin", "--quiet")
        if run("git", "rev-parse", "HEAD", capture=True).strip() != run("git", "rev-parse", "origin/main", capture=True).strip():
            raise Stop("HEAD is not origin/main")
        if O.switch_state(policy=policy_path) != "disabled":
            raise Stop("the switch is `enabled`: something else is armed, or was not disarmed")
        record, plan, plan_relative, block = authorized_plan(run, repository, arguments.authorization, day)
        intake_id = plan["intake_id"]
        # CPD-0068: the share is contacted here, before anything is armed: a start that will be refused leaves no arming commit. Only the
        # *availability* of the PRESERVATION role is told apart (start_environment); anything else about a root is a StorageRefusal and a stop.
        environment, roles, away = start_environment(repository, loader)
        local = getattr(environment.resource_policy, "local_first", None)
        state_dir = state_directory(roles["RUNTIME"], intake_id)
        baseline_path = repository / "docs" / "intake" / f"BASELINE_FROZEN_{day.isoformat()}_{intake_id}.json"
        if state_dir.exists() or baseline_path.exists():
            raise Stop(f"{intake_id} was started before: an intake is started once, under its own authorisation")
        busy = other_intake_running(roles["RUNTIME"], waiting_may_stand=local is not None)
        if busy:
            raise Stop(f"another intake is not finished: {busy}")
        # CPD-0068: one later intake may overtake a waiting finalization, not a second one -- or back-to-back acquisitions would postpone it for
        # ever. Only when it can run at all (the share reachable, no transfer hold, no backup): a start never waits for a share that is away.
        # And never for good: a finalization that cannot finish (a refused pack, a failing step) is waited for at most OVERTAKEN_WAIT_HOURS.
        overdue = None
        if local is not None and away is None and resource_policy.transfer_held(environment.preservation_root) is None and backup_running(roles) is None:
            overtaken = intake.overtaken_finalization(roles["RUNTIME"])
            if overtaken:
                waiting, later = overtaken
                held = json.loads((state_directory(roles["RUNTIME"], waiting) / intake.STATE_FILE).read_text(encoding="utf-8"))
                reason = held.get("finalization_failure") or held.get("finalization_waits") or "its task has not finalized it yet"
                now = datetime.now(timezone.utc)
                hours = (now - start_first_waited(roles["RUNTIME"], waiting, now)).total_seconds() / 3600
                if hours < OVERTAKEN_WAIT_HOURS:
                    raise Stop(f"the finalization of {waiting} has already been overtaken by {later} and can run now: it runs first (its task "
                               f"`{task_name(waiting)}` finalizes it, every {TICK_MINUTES} minutes; why it waits: {reason}). Start again afterwards; "
                               f"if it cannot finish, a start {OVERTAKEN_WAIT_HOURS} hours after the first refusal goes ahead")
                overdue = {"intake_id": waiting, "waited_hours": round(hours, 1), "reason": str(reason)[:300]}
                print(f"WARNING: the finalization of {waiting} is overdue for {hours:.0f} hours and did not finish ({reason}): the start goes ahead; "
                      "the operator has to resolve it", flush=True)
        if local is None and roles.get("SPOOL") is not None and roles["SPOOL"].is_dir() and outage_spool.pending_records(roles["SPOOL"]):
            raise Stop("the spool holds pending objects: they are drained before an intake starts")
        # With local_first an earlier run's pending preservation is a *debt* within bounds, not a stop (the dual copy is what it is for).
        mode, cached_identity, debt = decide_mode(environment, roles, away, datetime.now(timezone.utc), outlets=[o["outlet_id"] for o in plan["outlets"]])
        print(f"Preservation mode: {mode}" + (f" (the share is away: {away})" if away else "") + (f"; debt of earlier runs: {json.dumps(debt)}" if debt else ""), flush=True)
        print("Reading the holds from every preserved answer, and the state of the workspace …", flush=True)
        holds = canary_driver.access_holds_from_evidence(environment.workspace, reclassify=True)
        try:
            intake.validate_plan(plan, environment.registry, environment.policy, holds)
        except (intake.IntakeStopped, registry.UnregisteredOutlet) as refusal:
            raise Stop(f"the plan cannot be run as things are: {refusal}") from refusal
        # The same check the intake makes between its cycles (CPD-0037): what is new since the last verified point plus a rotating
        # audit; the whole-workspace diagnosis (about an hour on the runtime workspace) when there is no valid check state, the last
        # full audit is older than a week, or the incremental check meets anything it does not classify.
        diagnosis, _ = incremental_check.checkpoint(roles["RUNTIME"], None)
        print(f"Workspace check: {diagnosis['classification']} ({diagnosis.get('check', {}).get('mode', 'full')}).", flush=True)
        if diagnosis["classification"] != recovery.CLEAN:
            raise Stop(f"the workspace is {diagnosis['classification']}, not CLEAN")
        require_fresh_stock(plan, roles["RUNTIME"], datetime.now(timezone.utc))
        by = f" under {record['authorization_id']} ({intake.MODE_DELEGATED_INTAKE}, no typed confirmation)"
        operator = f"{record['issued_to']} under {record['authorization_id']} ({intake.MODE_DELEGATED_INTAKE}; issued by {record['issued_by']})"
        print(json.dumps({"intake_id": intake_id, "totals": plan["totals"], "budget": plan["budget"], "policy_version": plan["policy_version"],
                          "authorization": block, "held_keys_now": len(holds)}, indent=2))

        # §1 — arm
        print(f"Arming{by}: the record covers exactly this intake.")
        armed = True
        O.set_switch("enabled", policy_path)
        run("git", "commit", "-q", "-m", f"Arm the intake {intake_id}: external_acquisition enabled (CPD-0029){by}", "--", POLICY_RELATIVE)
        pinned = run("git", "rev-parse", "HEAD", capture=True).strip()

        # §2 — the full suite on the arming commit;  §3 — baseline, freeze, commit, push
        print("Running the full test suite on the arming commit …", flush=True)
        passed = O.test_summary(run(sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", capture=True))
        # The policy as armed, and the share as it is now: the suite ran for minutes, and the share may have gone away (or come back) since the
        # first look. The mode is decided again; anything refused now ends in the clean disarm below, never in an exception that leaves the arming.
        environment, roles, away = start_environment(repository, loader)
        now = datetime.now(timezone.utc)
        mode, cached_identity, debt = decide_mode(environment, roles, away, now, outlets=[o["outlet_id"] for o in plan["outlets"]])
        if mode == MODE_DIRECT:
            readiness = preservation_target.check_readiness(roles["PRESERVATION"], required_free_bytes=REQUIRED_FREE_BYTES, now=now, remember_in=roles["RUNTIME"])
        else:
            readiness = preservation_target.deferred_readiness(roles["RUNTIME"], required_free_bytes=REQUIRED_FREE_BYTES, now=now)
        print(f"Preservation mode: {mode}" + (f" (the share is away: {away})" if away else ""), flush=True)
        manifest = freeze.build_manifest(
            code_commit=pinned, created_at=now, operator=operator, test_baseline={"suite": "python -m pytest", "passed": passed}, storage_target=readiness,
            scope=freeze.SCOPE_CANARY, repository=repository,
            canary=intake.intake_pin(plan, plan_relative, block, environment.registry, roles.get("PRESERVATION"), environment.policy, repository,
                                     **({"cached_identity": cached_identity} if mode == MODE_DEFERRED else {})))
        if manifest["state"] != freeze.READY_TO_FREEZE or manifest["blocking"]:
            raise Stop(f"the baseline is not ready to freeze on the arming commit: {manifest['blocking']}")
        baseline = freeze.freeze(manifest, operator=operator, confirmed_at=datetime.now(timezone.utc), confirmation=manifest["manifest_sha256"])
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        write_bytes_exclusive(baseline_path, record_json(baseline))
        print(f"Baseline {baseline['manifest_sha256']} frozen{by}.")
        run("git", "add", "--", baseline_path.relative_to(repository).as_posix())
        run("git", "commit", "-q", "-m", f"Baseline of the intake {intake_id} frozen (O-12, canary scope){by}", "--", baseline_path.relative_to(repository).as_posix())
        run("git", "push", "origin", "main")

        # §4 — preflight: every precondition against what is on disk
        report = canary.preflight(outlet_ids=[o["outlet_id"] for o in plan["outlets"]], tests_passed=passed, tests_commit=pinned, code_commit=pinned,
                                  approved_baseline=baseline, required_free_bytes=REQUIRED_FREE_BYTES, now=datetime.now(timezone.utc),
                                  environment=storage_roots.workstation_environment(), repository=repository,
                                  deferred_preservation=mode == MODE_DEFERRED)
        if report["status"] != canary.READY:
            raise Stop("the preflight is not READY: " + "; ".join(f"{c['check']}: {c['detail']}" for c in report["checks"] if c["status"] != "PASS")[:900])
        refusal = permission(repository, baseline, repository / plan_relative, sha256_bytes(record_json(plan)))() or code_unchanged(run, pinned)
        if refusal:
            raise Stop(refusal)

        # §5 — the state: the clock starts here, and the deadline is fixed
        started_at = datetime.now(timezone.utc)
        state = intake.initial_state(plan, started_at=started_at, baseline={
            "manifest_sha256": baseline["manifest_sha256"], "file": baseline_path.relative_to(repository).as_posix(), "pinned_commit": pinned,
            "plan": plan_relative, "authorization": block, "tests_passed": passed, "preflight": report["status"]})
        state["disarmed"] = None
        state["preservation_mode"] = mode                       # CPD-0068: DIRECT (the share was there) or DEFERRED_LOCAL (started while it was away)
        if mode == MODE_DEFERRED:
            state["preservation_identity"] = {"source": intake.IDENTITY_CACHED, "target_id": cached_identity["target_id"], "verified_at": cached_identity["verified_at"]}
        if debt is not None:
            state["preservation_debt_at_start"] = debt
        if overdue is not None:
            state["finalization_overdue_at_start"] = overdue
        state_dir.mkdir(parents=True)
        intake.write_state(state_dir, state)
        started = True
        print(json.dumps({"intake_id": intake_id, "started_at_utc": state["started_at_utc"], "deadline_at_utc": state["deadline_at_utc"],
                          "started_at_local": state["started_at_local"], "deadline_at_local": state["deadline_at_local"], "state": str(state_dir / intake.STATE_FILE),
                          "preservation_mode": mode, **({"preservation_debt_at_start": debt} if debt is not None else {})}, indent=2))

        # §6 — hand over to the scheduled task: from here on the intake does not need this process
        problem = register(repository, intake_id)
        if problem:
            raise Stop(f"the scheduled task could not be registered: {problem}")
        print(f"Scheduled task `{task_name(intake_id)}` registered and started: it resumes the controller every {TICK_MINUTES} minutes if it is not running, "
              "finalizes after the deadline, disarms and removes itself.")
    except (Stop, storage_roots.StorageRefusal, preservation_target.TargetError, intake.IntakeStopped) as stop:
        # A storage refusal anywhere (a root that went away after the arming, a marker that is wrong) is a stop like any other: the disarming below
        # happens, and nothing escapes. (2026-12-20 01:13: a StorageRootUnreachable after the arming escaped, and the arming commit stayed.)
        print(f"\nSTOPPED: {type(stop).__name__}: {stop}" if not isinstance(stop, Stop) else f"\nSTOPPED: {stop}")
        status = 1
    except KeyboardInterrupt:
        print("\nINTERRUPTED")
        status = 1
    except Exception:  # noqa: BLE001 - nothing unexpected leaves the switch on: it is reported, and the disarming below runs
        print(f"\nFAILED unexpectedly:\n{traceback.format_exc()}")
        status = 1
    finally:
        if armed and status != 0:
            # Whatever failed after the arming: nothing is left armed. A state that was already written is marked, so that no tick takes it up.
            if started:
                state = intake.read_state(state_dir)
                state["status"], state["stopped_because"] = intake.BLOCKED, "the start did not complete: the intake was never handed to its controller"
                state["finalized"], state["disarmed"] = {"at": None, "outcome": intake.BLOCKED, "verification": "not applicable: no request was made"}, True
                intake.write_state(state_dir, state)
            problems = disarm(run, repository, intake_id)
            print("Disarmed: external_acquisition is `disabled` in the file, in HEAD and on origin/main." if not problems
                  else "\n!!! NOT DISARMED CLEANLY:\n!!! " + "\n!!! ".join(problems))
            status = 2 if problems else status
    return status


# --- tick ------------------------------------------------------------------------------------------------------


def command_tick(arguments, repository: Path, run, unregister=remove_task, loader=None, ensure=None) -> int:
    """Be the controller while the intake runs; afterwards finalize, disarm and remove the task. Safe to run at any time, any number of times.

    CPD-0068, in this order: (1) the preservation worker is **ensured** (``ensure``, default :func:`ensure_worker`) while the intake is not
    finalized -- after a reboot nothing else starts it; (2) the controller runs while the state is ``RUNNING``; (3) **as soon as the state is
    anything else the switch is turned off** and the end of the acquisition recorded (``acquisition_closed``), before anything is drained or
    finalized: a share that is away holds the finalization for hours, never the switch; (4) drain and finalize wait, with their reason in the
    state (``finalization_waits``), while the share is away or another intake's controller is the ledger writer."""
    from coprepan import intake, intake_report
    from coprepan.canonical import record_json, write_bytes_atomic
    from coprepan.exclusive import WorkspaceBusy, exclusive

    environment, roles = (loader or load_environment)(repository)
    state_dir = state_directory(roles["RUNTIME"], arguments.intake)
    log = open(state_dir / "tick.log", "a", encoding="utf-8", buffering=1)                    # a windowless interpreter has no console to write to
    sys.stdout = sys.stderr = log
    stamp = lambda: datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731

    def waits_for(text: str) -> None:
        current = intake.read_state(state_dir)
        if current.get("finalization_waits") != text:
            print(f"{stamp()} the finalization waits: {text}")
            merge_state(state_dir, {"finalization_waits": text})

    try:
        state = intake.read_state(state_dir)
        plan_path = repository / state["baseline"]["plan"]
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        baseline = json.loads((repository / state["baseline"]["file"]).read_text(encoding="utf-8"))

        local_on = getattr(environment.resource_policy, "local_first", None) is not None

        def ensure_now(current: dict) -> dict:
            """The worker of an intake with a worker (controller /6), until it is finalized. Never raises; the answer is in the state, which is
            **read again** and returned: ``record_worker_ensure`` writes ``worker_ensure``/``worker_restarts`` into the file, and a tick that went on
            with its older copy would write them away (review #10)."""
            if plan["controller"] != intake.CONTROLLER_6 or current.get("finalized") is not None:
                return current
            try:
                answer = (ensure or ensure_worker)(repository, arguments.intake)
            except Exception as error:  # noqa: BLE001 - a hook that raises is an answer, not a reason to fail the tick
                answer = {"action": "error", "detail": f"{type(error).__name__}: {str(error)[:300]}"}
            record_worker_ensure(state_dir, answer, stamp())
            # ``gave_up`` is named once, when it begins (second review #6): the supervisor gave up on a systemic fault and ``ensure`` launches nothing
            # until an operator's ``start`` -- every tick would repeat it for days; the state's ``worker_ensure`` keeps the last answer either way
            first_gave_up = answer.get("action") == "gave_up" and (current.get("worker_ensure") or {}).get("action") != "gave_up"
            if answer.get("action") in ("started", "error", "refused") or first_gave_up:
                print(f"{stamp()} preservation worker: {json.dumps(answer, default=str)[:400]}")
            return intake.read_state(state_dir)

        state = ensure_now(state)
        controller_ran = False
        if state["status"] == intake.RUNNING:
            environment.still_permitted = permission(repository, baseline, plan_path, state["plan_sha256"])
            refusal = code_unchanged(run, state["baseline"]["pinned_commit"])
            if refusal is not None:
                if merge_state(state_dir, {"status": intake.BLOCKED, "stopped_because": refusal}):
                    print(f"{stamp()} BLOCKED before any request: {refusal}")
                else:
                    print(f"{stamp()} not blocked yet (the state is busy): {refusal}")
                    return 0
            else:
                stay_awake()
                try:
                    controller_ran = True
                    state = intake.run(plan, state_dir, environment)
                except intake.LedgerWriterBusy:
                    # CPD-0068 (review #4): the controller cannot run, but the deadline does not wait for another intake's finalizer. Past it the
                    # end of the acquisition is recorded here (it needs no ledger) and the tick goes on to the switch; before it, the next tick tries again.
                    # Only under local_first (second review #8): without it nothing new ends an acquisition here -- the controller waits as it did.
                    if not local_on or not intake.mark_acquisition_ended(state_dir, environment.clock()):
                        print(f"{stamp()} the controller waits: another intake's drain or finalizer is the ledger writer of this workspace")
                        return 0
                    print(f"{stamp()} the deadline has passed while another intake is the ledger writer: the end of the acquisition is recorded without the controller")
                    controller_ran = False
                except WorkspaceBusy:
                    return 0                                                                    # the controller is running in another process: nothing to do
                except Exception as error:  # noqa: BLE001 - a controller that fell is started again by the next tick, but not for ever
                    print(f"{stamp()} the controller fell:\n{traceback.format_exc()}")
                    try:
                        with exclusive(state_dir, "record the controller's fall"):          # fresh read under the lock: another intake's controller may serve this state
                            fallen = intake.read_state(state_dir)
                            fallen["controller_falls"] = fallen.get("controller_falls", 0) + 1
                            fallen["errors"].append({"at": stamp(), "cycle": fallen["cycle"], "outlet_id": None, "error": f"controller: {type(error).__name__}: {str(error)[:300]}"})
                            if fallen["controller_falls"] >= MAX_CONTROLLER_FALLS:
                                fallen["status"], fallen["stopped_because"] = intake.FAILED, f"the controller fell {MAX_CONTROLLER_FALLS} times: a systemic fault"
                            intake.write_state(state_dir, fallen)
                    except WorkspaceBusy:
                        print(f"{stamp()} the fall is not recorded (the state is busy); the next tick starts the controller again")
        state = intake.read_state(state_dir)
        if state["status"] == intake.RUNNING:
            return 0
        if controller_ran:
            state = ensure_now(state)                            # the controller ran for hours: the worker may have fallen meanwhile
        if state.get("finalized") is None:
            # CPD-0068: the acquisition is over (the deadline, a stop, a block, a systemic failure). The switch goes off now -- before the drain, before
            # the finalization, whatever the share does -- and the end is recorded once. Drain and finalize make no request, so they never need it.
            # The keys this tick owns are merged into a fresh read under the state lock (second review #2): another intake's controller may hold this
            # state's lock in ``serve_closed_intakes`` and write its unit counters; a tick that wrote its older copy would lose that update. A busy
            # state skips the write: the next tick records it (the disarming is repeatable).
            changes: dict = {}
            if state.get("acquisition_closed") is None:
                changes["acquisition_closed"] = {"at": stamp(), "status": state["status"]}
                print(f"{stamp()} the acquisition is closed ({state['status']}): disarming before the drain and the finalization")
            if not cleanly_disarmed(state):
                problems, skipped = disarm_unless_taken_over(run, repository, roles["RUNTIME"], arguments.intake)
                changes["disarmed"] = disarmed_record(stamp(), problems, skipped)
            if changes:
                state.update(changes)
                merge_state(state_dir, changes)
            if local_on:
                # CPD-0068 (review #2, #3): the local close-out -- the intake's open packs sealed and handed over, its unfinished runs closed, the receipts
                # that stand applied, its units published (regular and local) -- at the first tick after the acquisition ended, without the share and
                # whatever else is going on; repeated every tick (the units a later copy makes possible). Only a closed-out intake lets a next one start.
                try:
                    done = intake.close_out(plan, state_dir, environment)
                except intake.LedgerWriterBusy:
                    waits_for("another intake's controller is the ledger writer")
                    return 0
                except WorkspaceBusy:
                    return 0
                if done.get("error"):
                    # second review #4: recorded in the state (``close_out_error``), the intake keeps blocking others; the drain and the finalization go on
                    print(f"{stamp()} the local close-out failed (recorded in the state; the drain and the finalization go on): {done['error']}")
                elif done["first"]:
                    print(f"{stamp()} closed out locally: {done['runs_closed']} runs closed, {done['packs_sealed']} open packs sealed")
                if done["published"]:
                    print(f"{stamp()} units published at the close-out: {', '.join(done['published'])}")
                state = intake.read_state(state_dir)
        from coprepan import resource_policy

        waits = resource_policy.transfer_held(environment.preservation_root)
        if waits is None and state.get("finalized") is None:
            waits = backup_running(roles)
        if waits is None and state.get("finalized") is None and environment.resource_policy is not None:
            try:
                remaining = intake.drain(plan, state_dir, environment)        # the backlog first, bounded per hour (CPD-0035)
            except intake.LedgerWriterBusy:
                waits_for("another intake's controller is the ledger writer")
                return 0
            except WorkspaceBusy:
                return 0
            state = intake.read_state(state_dir)
            if remaining:
                waits = f"{remaining} packs still pending: preserved at most {environment.resource_policy.catch_up_packs_per_hour} per hour before the finalization"
        if waits is None and state.get("finalized") is None and local_on:
            # CPD-0068 (review #2): the finalizer's recovery diagnosis reads the whole workspace -- another intake that runs, or has not closed out, would
            # make it RESUMABLE and this verification FAIL for good. It waits (the switch is off, the units are published) until the others are closed out.
            waits = intake.other_intakes_block_finalization(roles["RUNTIME"], arguments.intake)
        if waits is not None and state.get("finalized") is None:
            # CPD-0035: the finalizer preserves what is open and reads back from the share; while the gate holds transfers it
            # waits without a contact and without a traceback per tick. The requests ended with the deadline; the switch is off (above).
            if state.get("finalization_waits") != waits:
                print(f"{stamp()} the finalization waits: {waits}")
            state["finalization_waits"] = waits
            merge_state(state_dir, {"finalization_waits": waits})             # a fresh read under the state lock: not this tick's older copy (second review #2)
            return 0
        if state.get("finalized") is None or not (state_dir / "report" / "FINAL_REPORT.md").exists():
            print(f"{stamp()} finalizing ({state['status']})")
            failure = None
            try:
                receipt = intake.finalize(plan, state_dir, environment)
                state = intake.read_state(state_dir)
                measurement = intake_report.measure(roles["RUNTIME"], plan, state)
            except intake.LedgerWriterBusy:
                waits_for("another intake's controller is the ledger writer")
                return 0
            except WorkspaceBusy:
                return 0
            except Exception as error:  # noqa: BLE001 - whatever the finalization meets, the disarming below still happens
                failure = f"{type(error).__name__}: {error}"
                print(f"{stamp()} the finalization failed: {failure}\n{traceback.format_exc()}")
            state = intake.read_state(state_dir)
            if cleanly_disarmed(state):
                problems = []        # the switch went off when the acquisition ended (above); it is not touched again -- another intake may be armed by now
            else:
                problems, skipped = disarm_unless_taken_over(run, repository, roles["RUNTIME"], arguments.intake)
                state["disarmed"] = disarmed_record(stamp(), problems, skipped)
            if failure is None:
                state["finalization_waits"] = None
            if failure is not None:
                # not finalized: another intake's controller may still serve this state's units -- merge the keys of this tick into a fresh read
                merge_state(state_dir, {"finalization_failure": failure, **({"disarmed": state["disarmed"]} if "disarmed" in state else {})})
                return 1                                                                      # the task stays: the next tick tries the finalization again
            report = state_dir / "report"
            report.mkdir(exist_ok=True)
            write_bytes_atomic(report / "receipt.json", record_json(receipt))
            write_bytes_atomic(report / "measurement.json", record_json(measurement))
            write_bytes_atomic(report / "review_package.json", record_json(intake_report.review_package(measurement)))
            write_bytes_atomic(report / "plan.json", record_json(plan))
            intake.write_state(state_dir, state)
            write_bytes_atomic(report / "state.json", record_json(state))
            write_bytes_atomic(report / "FINAL_REPORT.md", intake_report.render(receipt, measurement, plan, problems).encode("utf-8"))
            print(f"{stamp()} finalized: {receipt['outcome']}, verification {receipt['verification']['status']}; disarmed {'cleanly' if not problems else 'NOT cleanly: ' + '; '.join(problems)}")
        elif not cleanly_disarmed(state):
            # A disarming that was not clean is tried again -- never while another intake is RUNNING (review #15): the switch is then its, and
            # the old task would switch it off. The skip is on record; the arming of this intake is over (the other one started on a disabled switch).
            problems, skipped = disarm_unless_taken_over(run, repository, roles["RUNTIME"], arguments.intake)
            state["disarmed"] = disarmed_record(stamp(), problems, skipped)
            intake.write_state(state_dir, state)
            if skipped:
                print(f"{stamp()} the disarming is not repeated: {skipped}")
            if problems:
                return 1
        problem = unregister(arguments.intake)
        print(f"{stamp()} " + ("the scheduled task is removed: nothing of this intake runs any more" if not problem else f"the scheduled task could not be removed: {problem}"))
        return 0 if not problem else 1
    except Exception:  # noqa: BLE001 - a tick never dies silently
        print(f"{stamp()} tick failed:\n{traceback.format_exc()}")
        return 1
    finally:
        sys.stdout, sys.stderr = sys.__stdout__, sys.__stderr__
        log.close()


# --- status, stop, import-report -----------------------------------------------------------------------------


def command_status(arguments, repository: Path) -> int:
    from coprepan import intake, storage_roots

    runtime = storage_roots.resolve_configured_roles(env=storage_roots.workstation_environment())["RUNTIME"]
    found = sorted((Path(runtime) / "intake").glob("*/state.json")) if arguments.intake is None else [state_directory(runtime, arguments.intake) / "state.json"]
    for path in found:
        state = intake.read_state(path.parent)
        line = intake.status_line(state, datetime.now(timezone.utc))
        line.update({"switch_in_file": O.switch_state(policy=repository / POLICY_RELATIVE), "disarmed": state.get("disarmed"), "state_file": str(path),
                     "scheduled_task": task_exists(state["intake_id"]) if os.name == "nt" else None, "stopped_because": state.get("stopped_because"),
                     "complete_check": intake.complete_check_line(Path(runtime), datetime.now(timezone.utc))})
        print(json.dumps(line, indent=2, ensure_ascii=False))
    return 0


def command_stop(arguments, repository: Path) -> int:
    from coprepan import intake, storage_roots

    state_dir = state_directory(storage_roots.resolve_configured_roles(env=storage_roots.workstation_environment())["RUNTIME"], arguments.intake)
    intake.read_state(state_dir)
    (state_dir / intake.STOP_FILE).write_text(f"stop requested at {datetime.now(timezone.utc).isoformat()}\n", encoding="utf-8")
    print("Stop requested: the controller ends after the request it is making; the next tick finalizes and disarms.")
    return 0


def command_import(arguments, repository: Path) -> int:
    """Copy a finished intake's report into the checkout. Deterministic; it commits nothing."""
    from coprepan import storage_roots

    source = state_directory(storage_roots.resolve_configured_roles(env=storage_roots.workstation_environment())["RUNTIME"], arguments.intake) / "report"
    target = repository / "docs" / "intake" / "reports" / arguments.intake
    if not (source / "FINAL_REPORT.md").exists():
        raise SystemExit("this intake has no final report yet")
    if target.exists():
        raise SystemExit(f"{target.relative_to(repository).as_posix()} exists: a report is imported once")
    target.mkdir(parents=True)
    for name in ("FINAL_REPORT.md", "receipt.json", "measurement.json", "review_package.json", "plan.json", "state.json"):
        shutil.copyfile(source / name, target / name)
    print(f"Imported into {target.relative_to(repository).as_posix()}. Nothing was committed.")
    return 0


# --- the preservation watch (CPD-0068) --------------------------------------------------------------------------


def watch_error_path() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()) / "coprepan" / "watch_error.log"


def keep_watch_error(text: str) -> None:
    """The last error of the watch (overwritten, so it cannot grow); a log that cannot be written is not a second fault."""
    print(text, file=sys.stderr)
    try:
        path = watch_error_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}\n{text}", encoding="utf-8", newline="\n")
    except OSError:
        pass


def command_watch(arguments, repository: Path, loader=None, ensure=None, exists=task_exists, register=register_task, now: datetime | None = None) -> int:
    """What the permanent watch task runs at logon and every :data:`WATCH_MINUTES` minutes, whether or not an acquisition runs. It asks no
    publisher and writes no ledger. (1) An intake of the local-first era (its state has ``preservation_mode``; older intakes are never touched)
    that still has work -- not finalized, its report missing or its disarming unclean -- and has lost its task gets the task again. An intake that
    is still ``RUNNING`` before its deadline is only reported: the watch never resumes an acquisition. (2) While such a finalization waits or the
    worker's inbox holds packs it has not refused, the worker is ensured (the supervisor honours an operator's STOP and its give-up marker)."""
    from coprepan import intake, preservation_worker

    environment, roles = (loader or load_environment)(repository)
    if getattr(environment.resource_policy, "local_first", None) is None:
        print(json.dumps({"watch": "inactive: no local_first section in the resource policy"}))
        return 0
    runtime = Path(roles["RUNTIME"])
    now = now or datetime.now(timezone.utc)
    waiting, registered, problems = [], [], []
    for path in sorted((runtime / "intake").glob("*/state.json")):
        intake_id = path.parent.name
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
            if state.get("preservation_mode") is None:
                continue
            finalized = state.get("finalized")
            if finalized is not None and (finalized.get("at") is None or (cleanly_disarmed(state) and (path.parent / "report" / "FINAL_REPORT.md").exists())):
                continue
            running = state.get("status") == intake.RUNNING and now < datetime.fromisoformat(state["deadline_at_utc"].replace("Z", "+00:00"))
        except (OSError, ValueError, KeyError, AttributeError) as error:
            problems.append(f"{intake_id}: its state cannot be read ({type(error).__name__})")
            continue
        if running:
            if not exists(intake_id):
                problems.append(f"{intake_id} is RUNNING without its task: not registered here (the watch never resumes an acquisition)")
            continue
        if finalized is None:
            waiting.append(intake_id)
        if not exists(intake_id):
            problem = register(repository, intake_id)
            if problem:
                problems.append(f"{intake_id}: its task could not be registered: {problem}")
            else:
                registered.append(intake_id)
    worker = None
    refused = set(preservation_worker.read_status(environment.workspace).get("refused") or {})
    queued = sorted(intake.handed_over_packs(environment.workspace) - refused)
    if waiting or queued:
        worker = (ensure or ensure_worker)(repository, waiting[0] if waiting else None)
    report = {"at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "waiting": waiting, "queued_packs": len(queued), "tasks_registered": registered,
              "problems": problems, "worker": worker}
    print(json.dumps(report, default=str))
    if registered or problems or (worker or {}).get("action") not in (None, "alive"):
        # the task runs without a console: what it did or could not do is kept beside the worker's own files
        log = preservation_worker.worker_directory(environment.workspace) / "watch.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        if log.exists() and log.stat().st_size > WATCH_LOG_BYTES:
            os.replace(log, log.with_name("watch.log.1"))
        with open(log, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(report, default=str) + "\n")
    return 1 if problems else 0


def main(argv: list[str] | None = None, *, repository: Path = REPOSITORY, runner=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="build the plan of an intake from an intake-readiness file (no request)")
    plan.add_argument("--readiness", type=Path, required=True)
    plan.add_argument("--intake-id", required=True)
    plan.add_argument("--out", type=Path, required=True)
    plan.add_argument("--outlet", action="append", default=[], help="only these outlets (a pilot); default: every outlet of the readiness file")
    for name, default in (("duration-seconds", 86400), ("cycle-seconds", 3600), ("item-requests-per-outlet", 120), ("item-requests-per-outlet-hour", 10),
                          ("item-requests-per-origin", 150), ("total-requests", 12000), ("items-per-outlet-cycle", 3), ("backlog-items-per-outlet-cycle", 1)):
        plan.add_argument(f"--{name}", type=int, default=default)
    start = commands.add_parser("start", help="under an intake authorisation: arm, test, freeze, preflight, start. Makes real requests through its controller")
    start.add_argument("--authorization", type=Path, required=True)
    for name, text in (("tick", "the scheduled task's command: be the controller, or finalize, disarm and remove the task"), ("stop", "ask a running controller to stop"),
                       ("import-report", "copy a finished intake's report into docs/intake/reports/ (commits nothing)")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("--intake", required=True)
    status = commands.add_parser("status", help="the state of an intake (or of all)")
    status.add_argument("--intake", default=None)
    commands.add_parser("watch", help="the preservation watch task's command: the worker while a backlog is open, the task of an unfinalized intake")
    commands.add_parser("register-watch", help="register the permanent watch task (at logon and every 15 minutes) from this checkout")
    commands.add_parser("remove-watch", help="remove the watch task")
    arguments = parser.parse_args(argv)
    run = runner or make_runner(repository)
    if arguments.command == "watch":
        try:
            return command_watch(arguments, repository)
        except Exception:  # noqa: BLE001 - under pythonw there is no console: what stopped the watch is kept where no root has to resolve
            keep_watch_error(traceback.format_exc())
            return 1
    if arguments.command in ("register-watch", "remove-watch"):
        problem = register_watch(repository) if arguments.command == "register-watch" else remove_watch()
        print(problem or f"{WATCH_TASK_NAME}: {'registered' if arguments.command == 'register-watch' else 'removed'}")
        return 1 if problem else 0
    if arguments.command == "plan":
        return command_plan(arguments, repository)
    if arguments.command == "start":
        return command_start(arguments, repository, run)
    if arguments.command == "tick":
        return command_tick(arguments, repository, run)
    if arguments.command == "status":
        return command_status(arguments, repository)
    if arguments.command == "stop":
        return command_stop(arguments, repository)
    return command_import(arguments, repository)


if __name__ == "__main__":
    raise SystemExit(main())
