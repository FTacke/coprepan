"""Unattended operation of the collection windows of a quarter (decision CPD-0093).

One scheduled task, ``coprepan-intake-scheduler``, runs ``tick`` every 15 minutes and at logon. A tick decides from git, the
schedule file and the intake states what the running slot needs, writes its plan and authorisation record under the
committed quarter release, and calls ``intake_operator.py start`` as it is. It is no second start path: every gate of a
start stays the start's own.

``tick``          what the task runs.
``check``         could the running or the next slot start? Reads, derives in memory, writes nothing.
``status``        the status file of the last tick.
``resume``        after two failed starts in a row: a person says why it goes on.
``register-task``, ``remove-task``   the scheduled task, from the primary checkout.

What it never does: disarm or touch a switch or a file it did not arm or write; start a slot a second time after an
arming -- except once, where the release permits it and it is proven that the first start made no publisher request;
write a window without a committed, valid quarter release that lets it; push another session's commits; pull,
merge, reset or stash. Its runtime directory ``<RUNTIME>/scheduler`` is a view and a memory of its own attempts; files
there are overwritten or appended to, never removed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import traceback
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

import derive_intake_plan as derivation  # noqa: E402
import intake_operator as tool  # noqa: E402

from coprepan import intake, intake_schedule as S, quarter_release  # noqa: E402
from coprepan.canonical import record_json, sha256_bytes, write_bytes_atomic, write_bytes_exclusive  # noqa: E402

DEFAULT_SCHEDULE = f"{S.SCHEDULE_RECORDS}/2027-Q1.json"
TICK_MINUTES = 15
TASK_TIME_LIMIT = "(New-TimeSpan -Hours 3)"    # a start took 14-22 minutes in the last six (measured); its child runs inside the tick
WAITING_HOURS_FOR_A_PERSON = 2
REFUSED_STARTS_FOR_A_PERSON = 3
PENDING_WRITE, RESUME, STATUS, JOURNAL, LOG = "pending_write.json", "resume.json", "status.json", "journal.jsonl", "scheduler.log"
ARM = re.compile(r"^Arm the intake (\S+): external_acquisition enabled")


# --- what is asked of the workstation (a test replaces each) -------------------------------------------------------


def process_born(pid: int) -> int | None:
    """When the live process ``pid`` was created, or ``None`` when no such process runs. A reused id has another instant."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        k32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        k32.GetProcessTimes.argtypes = (wintypes.HANDLE, *[ctypes.POINTER(wintypes.FILETIME)] * 4)
        k32.CloseHandle.argtypes = (wintypes.HANDLE,)
        handle = k32.OpenProcess(0x1000, False, pid)                       # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return None
        try:
            code = wintypes.DWORD()
            if not k32.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != 259:     # STILL_ACTIVE
                return None
            times = [wintypes.FILETIME() for _ in range(4)]
            if not k32.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]):
                return None
            return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        finally:
            k32.CloseHandle(handle)
    try:
        return int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19])
    except (OSError, ValueError, IndexError):
        return None


def launch(command: list[str], log: Path, cwd: Path) -> subprocess.Popen:
    with open(log, "ab") as handle:
        return subprocess.Popen(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=handle, stderr=subprocess.STDOUT, creationflags=tool.NO_WINDOW,
                                env={**os.environ, "PYTHONPATH": "src"})


def holds_now(environment) -> dict[str, str]:
    from coprepan import canary_driver

    return canary_driver.access_holds_from_evidence(environment.workspace, reclassify=True)


@dataclass
class Machine:
    run: Callable
    loader: Callable
    clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
    launch: Callable = launch
    born: Callable[[int], int | None] = process_born
    holds: Callable = holds_now
    task_exists: Callable[[str], bool] = tool.task_exists


@dataclass
class Context:
    repository: Path
    machine: Machine
    schedule_path: str
    schedule: dict
    slots: list
    environment: Any
    runtime: Path

    @property
    def run(self):
        return self.machine.run

    @property
    def directory(self) -> Path:
        return self.runtime / "scheduler"


def context(repository: Path, machine: Machine, schedule_path: str) -> Context:
    environment, roles = machine.loader(repository)
    schedule = json.loads((repository / schedule_path).read_text(encoding="utf-8"))
    return Context(repository, machine, schedule_path, schedule, S.slots(schedule), environment, Path(roles["RUNTIME"]))


def stamp(now: datetime) -> str:
    return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def keep(ctx: Context, name: str, record: dict) -> None:
    ctx.directory.mkdir(parents=True, exist_ok=True)
    write_bytes_atomic(ctx.directory / name, record_json(record))


def journal(ctx: Context, event: str, **facts) -> None:
    ctx.directory.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"at": stamp(ctx.machine.clock()), "event": event, **facts}, ensure_ascii=False, default=str)
    with open(ctx.directory / JOURNAL, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
    print(line, flush=True)


# --- facts from git and the runtime workspace ----------------------------------------------------------------------


def lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.strip()]


def armed_commits(run) -> dict[str, list[str]]:
    """intake id -> the commits that armed it, newest first, from the subjects in HEAD."""
    found: dict[str, list[str]] = {}
    for line in lines(run("git", "log", "--format=%H%x09%s", "--grep=^Arm the intake ", "HEAD", capture=True)):
        commit, _, subject = line.partition("\t")
        match = ARM.match(subject)
        if match:
            found.setdefault(match.group(1), []).append(commit)
    return found


def committed(run, path: str) -> bool:
    return bool(run("git", "ls-tree", "--name-only", "HEAD", "--", path, capture=True).strip())


def written_by_the_scheduler(run, path: str) -> bool:
    bodies = [body for body in run("git", "log", "--format=%B%x00", "HEAD", "--", path, capture=True).split("\0") if body.strip()]
    return len(bodies) == 1 and S.TRAILER in bodies[0].splitlines()


def marker_name(intake_id: str) -> str:
    return f"start_{intake_id}.json"


def alive(ctx: Context, marker: dict | None) -> bool:
    if not marker or marker.get("returncode") is not None or not marker.get("pid"):
        return False
    born = ctx.machine.born(marker["pid"])
    return born is not None and born == marker.get("born")


def repeat_refusal(ctx: Context, slot, marker: dict | None, armings: list[str], release: dict | None) -> str | None:
    """Why the failed start of this slot is **not** repeated, or ``None``. Each line proves one thing from the release, git
    or the runtime workspace; what cannot be read proves nothing.

    The proof that no publisher was asked anything: only the controller of an intake asks, its tick reads the intake's state,
    and ``intake_operator.command_start`` writes that state after the baseline and the preflight. So: no state directory, no
    scheduled task of the intake, and (stricter than needed) no baseline. Whether the switch is off and the checkout is
    clean and published is asked when the repetition is launched (:func:`not_disarmed_now`)."""
    try:
        if release is None or S.REPEAT_CONDITION not in release["conditions"]:
            return "the release does not permit a repetition"
        if tool.state_directory(ctx.runtime, slot.intake_id).exists():
            return "an intake state exists: publisher requests cannot be ruled out"
        record = json.loads(ctx.run("git", "show", f"HEAD:{slot.record_path}", capture=True))
        if S.REPEAT_CONDITION not in record["conditions"]:
            return "the window record does not carry the release's permission"
        if not marker:
            return "the scheduler has no record of its own launch of this slot"
        if marker.get("armings") != 1 or len(armings) != 1:
            return f"one arming by a start of this scheduler is not proven (recorded: {marker.get('armings')}, in git: {len(armings)})"
        if armings[0] != (marker.get("first_armed_commit") or marker.get("armed_commit")):
            return "the arming commit is not the one of the scheduler's own start"
        if marker.get("returncode") is None:
            # ended without returning: only the first start, disarmed by this scheduler, and its process provably gone
            if marker.get("repetition") or not marker.get("recovered_at") or not marker.get("pid") or marker.get("born") is None or alive(ctx, marker):
                return "it is not proven that the start process ended"
        elif marker["returncode"] == 0:
            return "the start reported success and left no intake: a person has to look"
        elif marker["returncode"] == 2:
            return "the start did not disarm cleanly: a person has to look"
        baselines = f"docs/intake/BASELINE_FROZEN_*_{slot.intake_id}.json"
        if any(ctx.repository.glob(baselines)) or ctx.run("git", "log", "--format=%H", "HEAD", "--", baselines, capture=True).strip():
            return "a baseline was frozen for this intake"
        if ctx.machine.task_exists(slot.intake_id):
            return "a scheduled task of this intake exists"
    except (tool.Stop, OSError, ValueError, KeyError, TypeError) as failure:
        return f"it cannot be proven: {failure}"[:300]
    return None


def not_disarmed_now(ctx: Context) -> str | None:
    """Right before a repetition: the checkout clean, ``HEAD`` = ``origin/main`` and the switch ``disabled`` in the file, in
    ``HEAD`` and on ``origin/main``. ``None``, or what is not so."""
    run = ctx.run
    if lines(run("git", "status", "--porcelain", "--untracked-files=all", capture=True)):
        return "no repetition yet: the working tree is not clean"
    if run("git", "rev-parse", "HEAD", capture=True).strip() != run("git", "rev-parse", "origin/main", capture=True).strip():
        return "no repetition yet: HEAD is not origin/main"
    if tool.O.switch_state(policy=ctx.repository / tool.POLICY_RELATIVE) != "disabled":
        return "no repetition yet: the switch is not `disabled` in the file"
    for reference in ("HEAD", "origin/main"):
        if tool.O.switch_state(run("git", "show", f"{reference}:{tool.POLICY_RELATIVE}", capture=True)) != "disabled":
            return f"no repetition yet: the switch is not `disabled` in {reference}"
    return None


def rows_at(ctx: Context, now: datetime) -> list[dict]:
    """Every slot of the schedule with its state at ``now``."""
    armed, rows = armed_commits(ctx.run), []
    try:
        release = load_release(ctx)[0]
    except (intake.IntakeStopped, tool.Stop, OSError, ValueError):
        release = None
    plans = set(lines(ctx.run("git", "ls-tree", "--name-only", "HEAD", "--", S.PLAN_RECORDS + "/", capture=True)))
    for slot in ctx.slots:
        state_file = tool.state_directory(ctx.runtime, slot.intake_id) / intake.STATE_FILE
        state = read_json(state_file)
        marker = read_json(ctx.directory / marker_name(slot.intake_id))
        written, foreign = None, False
        if slot.plan_path in plans:
            if written_by_the_scheduler(ctx.run, slot.plan_path) and committed(ctx.run, slot.record_path):
                written = json.loads(ctx.run("git", "show", f"HEAD:{slot.plan_path}", capture=True))["budget"]["duration_seconds"]
            else:
                foreign = True
        armings = armed.get(slot.intake_id, [])
        was_armed = bool(armings or (marker and marker.get("armed")))
        refused = repeat_refusal(ctx, slot, marker, armings, release) if was_armed else None
        state_name, reason = S.slot_state(
            slot, now, minimum_hours=ctx.schedule["minimum_hours"], maximum_overrun_hours=ctx.schedule["maximum_overrun_hours"],
            intake_state=state, unreadable=state is None and state_file.exists(), armed=was_armed,
            starting=alive(ctx, marker), written_seconds=written, repeatable=was_armed and refused is None)
        attempts = max(len(armings), (marker or {}).get("armings", 0), int(was_armed))
        first = (marker or {}).get("first_stopped") or (marker or {}).get("stopped") or "see the start log"
        repetition = None
        if state_name == S.REPEATABLE:
            repetition = f"due: the first start stopped before any publisher request — {first}"
        elif attempts >= 2 and (marker or {}).get("repetition"):
            repetition = f"used: the first start stopped before any publisher request — {marker.get('first_stopped') or 'see the start log'}"
        elif state_name == S.FAILED_START and was_armed:
            repetition = f"none: {refused or 'no time is left in the slot'}"
        if state_name in (S.FAILED_START, S.REPEATABLE) and marker and marker.get("stopped"):
            reason = f"{reason or 'the start failed'} — {marker['stopped']}"
        if foreign and state_name in S.STARTABLE:
            state_name, reason = S.WAITING, "files of this slot are committed that the scheduler did not write: it does not start them"
        rows.append({**slot.as_record(), "state": state_name, "reason": reason, "attempts": attempts, "repetition": repetition})
    return rows


def acknowledged(ctx: Context) -> list[str]:
    return (read_json(ctx.directory / RESUME) or {}).get("acknowledged", [])


# --- the release ---------------------------------------------------------------------------------------------------


def load_release(ctx: Context) -> tuple[dict, dict]:
    """``(release, reference)`` of the schedule: committed exactly once and the bytes the schedule names, or a refusal."""
    reference = ctx.schedule["release"]
    if reference is None:
        raise intake.IntakeStopped("the schedule names no quarter release: none has been issued, so no window is written")
    relative = reference["record"]
    commits = ctx.run("git", "log", "--format=%H", "HEAD", "--", relative, capture=True).split()
    if len(commits) != 1 or not (ctx.repository / relative).is_file():
        raise intake.IntakeStopped(f"a quarter release is written and committed once: {len(commits)} commits touched {relative}")
    data = (ctx.repository / relative).read_bytes()
    if sha256_bytes(data) != reference["sha256"]:
        raise intake.IntakeStopped("the release file is not the one the schedule names (digest)")
    release = json.loads(data.decode("utf-8"))
    quarter_release.validate_release(release)
    return release, dict(reference)


def records_under(ctx: Context) -> list[dict]:
    if ctx.schedule["release"] is None:
        return []
    found = []
    for path in sorted((ctx.repository / intake.AUTHORIZATION_RECORDS).glob("*.json")):
        record = read_json(path)
        source = (record or {}).get("source")
        if isinstance(source, dict) and (source.get("quarter_release") or {}).get("record") == ctx.schedule["release"]["record"]:
            found.append(record)
    return found


# --- the preconditions ---------------------------------------------------------------------------------------------


def own_window_commit(run, commit: str) -> bool:
    """A commit of the scheduler: its trailer, and exactly the two files of one window."""
    if S.TRAILER not in run("git", "show", "-s", "--format=%B", commit, capture=True).splitlines():
        return False
    paths = sorted(lines(run("git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit, capture=True)))
    if len(paths) != 2 or not paths[0].startswith(intake.AUTHORIZATION_RECORDS + "/") or not paths[1].startswith(S.PLAN_RECORDS + "/"):
        return False
    return paths[0].endswith("_" + paths[1].rsplit("/", 1)[1])


def precheck(ctx: Context, rows: list[dict], day: date, *, may_push: bool) -> tuple[str | None, bool]:
    """``(why nothing is written or started now, whether a person is needed)``. It only prevents records being written for a
    start that would be refused; the start repeats every gate of its own."""
    streak = S.failed_starts_in_a_row(rows, acknowledged(ctx))
    if len(streak) >= S.FAILED_STARTS_FOR_A_PERSON:
        return f"{len(streak)} starts in a row failed ({', '.join(streak)}): a person looks and runs `intake_scheduler.py resume --reason …`", True
    try:
        release, _ = load_release(ctx)
        refusal = S.release_refusal(release, quarter=ctx.schedule["quarter"], day=day)
        if refusal:
            return refusal, True
        run = ctx.run
        branch = run("git", "rev-parse", "--abbrev-ref", "HEAD", capture=True).strip()
        if branch != "main":
            return f"the checkout is on {branch}, not on main", False
        dirty = lines(run("git", "status", "--porcelain", "--untracked-files=all", capture=True))
        if dirty:
            return f"the working tree is not clean ({len(dirty)} paths): {', '.join(line[3:] for line in dirty[:5])}", False
        run("git", "fetch", "origin", "--quiet")
        behind = lines(run("git", "rev-list", "HEAD..origin/main", capture=True))
        ahead = lines(run("git", "rev-list", "origin/main..HEAD", capture=True))
        if behind:
            return f"origin/main has {len(behind)} commits the checkout has not: a session brings it forward; nothing is pulled here", False
        if ahead:
            if not all(own_window_commit(run, commit) for commit in ahead):
                return f"{len(ahead)} local commits are not pushed; the scheduler pushes only its own", False
            if not may_push:
                return "a window commit of the scheduler is not pushed yet: the next tick pushes it", False
            run("git", "push", "origin", "main")
            journal(ctx, "pushed its own window commit")
        if tool.O.switch_state(policy=ctx.repository / tool.POLICY_RELATIVE) != "disabled":
            return "the switch is `enabled`: something else is armed, or was not disarmed; it is not this scheduler's to touch", False
        local = getattr(ctx.environment.resource_policy, "local_first", None)
        busy = tool.other_intake_running(ctx.runtime, waiting_may_stand=local is not None)
        if busy:
            return f"another intake is not finished: {busy}", False
        collection, _ = derivation.load_collection(ctx.repository, ctx.schedule["collection_set"])
        base = json.loads((ctx.repository / collection["base_plan"]).read_text(encoding="utf-8"))
        tool.require_fresh_stock({"controller": collection.get("controller") or base["controller"]}, ctx.runtime, ctx.machine.clock())
        if ctx.environment.resource_policy is not None:
            from coprepan import resource_policy

            floor = resource_policy.free_space_refusal("RUNTIME", ctx.runtime, ctx.environment.resource_policy)
            if floor:
                return floor, True
    except (tool.Stop, intake.IntakeStopped, OSError, ValueError, KeyError) as failure:
        return str(failure)[:600], isinstance(failure, intake.IntakeStopped)
    return None, False


# --- writing a window ----------------------------------------------------------------------------------------------


def derive_window(ctx: Context, slot, at: datetime, holds: dict, allowed: list[str] | None) -> dict:
    hours = S.whole_hours(slot, at)
    return derivation.derive_from_collection(
        ctx.repository, ctx.schedule["collection_set"], intake_id=slot.intake_id, registry_document=ctx.environment.registry, policy=ctx.environment.policy,
        rules=ctx.environment.candidate_rules, holds=holds, as_of=at.astimezone().date(),
        overrides={**ctx.schedule["budget"], "duration_seconds": hours * 3600}, allowed=allowed)


def build_window(ctx: Context, slot, at: datetime) -> tuple[dict, dict]:
    """The plan and the record of a window, checked in memory by the functions the start uses. Nothing is written."""
    release, reference = load_release(ctx)
    today = at.astimezone().date()                                # the workstation's day, as the start reads it
    holds = ctx.machine.holds(ctx.environment)
    plan = derive_window(ctx, slot, at, holds, release["outlets"])
    excluded = [*plan["derived_from"].get("held_outlets", {}), *plan["derived_from"]["outlets_dropped"]]
    record = S.window_record(release, reference, plan, slot=slot, today=today,
                             latest_start=(slot.end - timedelta(hours=ctx.schedule["minimum_hours"])).astimezone().date(), excluded=excluded)
    intake.validate_plan(plan, ctx.environment.registry, ctx.environment.policy, holds)
    intake.check_authorization(record, plan, plan_path=slot.plan_path, policy_version=plan["policy_version"], today=today)
    quarter_release.check_record_in_checkout(ctx.run, ctx.repository, record, slot.record_path, plan, today)
    return plan, record


def commit_pending(ctx: Context, *, recovering: bool) -> str | None:
    """Commit the two files named in ``pending_write.json``, then push. Their bytes are recorded **before** they are written, so
    a process that ended in between can finish exactly its own write and touches nothing else."""
    pending = read_json(ctx.directory / PENDING_WRITE)
    if not pending or not pending.get("intake_id"):
        return None
    files = pending["files"]
    done = {"intake_id": None, "last": pending["intake_id"]}
    if all(committed(ctx.run, path) for path in files):
        keep(ctx, PENDING_WRITE, done)
        return None
    if recovering and not any((ctx.repository / path).exists() for path in files):
        keep(ctx, PENDING_WRITE, done)                            # nothing reached the checkout: the window is derived again
        return None
    if ctx.run("git", "rev-parse", "--abbrev-ref", "HEAD", capture=True).strip() != "main":
        return "an unfinished write of a window waits: the checkout is not on main"
    changed = [path for path, text in files.items() if (ctx.repository / path).exists() and (ctx.repository / path).read_bytes() != text.encode("utf-8")]
    if changed:
        return f"an unfinished write of a window: {changed[0]} is not what the scheduler wrote; a person has to look"
    for path, text in files.items():
        if not (ctx.repository / path).exists():
            (ctx.repository / path).parent.mkdir(parents=True, exist_ok=True)
            write_bytes_exclusive(ctx.repository / path, text.encode("utf-8"))
    message = ctx.directory / "commit_message.txt"
    message.write_text(f"Window {pending['intake_id']}: plan and authorisation under {pending['release_id']}\n\n{S.TRAILER}\n", encoding="utf-8", newline="\n")
    ctx.run("git", "add", "--", *files)
    ctx.run("git", "commit", "-q", "-F", str(message), "--", *files)
    keep(ctx, PENDING_WRITE, done)
    journal(ctx, "window written", intake_id=pending["intake_id"], files=sorted(files))
    if not all(own_window_commit(ctx.run, commit) for commit in lines(ctx.run("git", "rev-list", "origin/main..HEAD", capture=True))):
        return "the window commit is not pushed: commits of another session are unpushed below it, and the scheduler pushes only its own"
    try:
        ctx.run("git", "push", "origin", "main")
    except tool.Stop as failure:
        return f"the push of the window commit was refused (not forced): {str(failure)[:200]}"
    return None


def write_window(ctx: Context, slot, at: datetime) -> str | None:
    plan, record = build_window(ctx, slot, at)
    for path in (slot.plan_path, slot.record_path):
        if (ctx.repository / path).exists():
            raise intake.IntakeStopped(f"{path} exists: a plan and a record are written once")
    keep(ctx, PENDING_WRITE, {"intake_id": slot.intake_id, "release_id": record["source"]["quarter_release"]["record"],
                              "files": {slot.plan_path: record_json(plan).decode("utf-8"), slot.record_path: record_json(record).decode("utf-8")}})
    return commit_pending(ctx, recovering=False)


# --- the start -----------------------------------------------------------------------------------------------------


def start_command(repository: Path, record_path: str) -> list[str]:
    """The existing start, unchanged. ``-X utf8``: its output goes to a file, and no character of it may end it."""
    return [tool.console_interpreter(), "-X", "utf8", str(repository / "scripts" / "intake_operator.py"), "start", "--authorization", str(repository / record_path)]


def start_window(ctx: Context, slot, announce: Callable[[], None]) -> str | None:
    """Launch ``intake_operator.py start`` for a written window and wait for it. ``None``, or why no window runs.
    ``announce`` publishes the status first: a start takes its time, and no other tick runs meanwhile."""
    release, _ = load_release(ctx)
    record = json.loads((ctx.repository / slot.record_path).read_text(encoding="utf-8"))
    plan = json.loads((ctx.repository / slot.plan_path).read_text(encoding="utf-8"))
    today = ctx.machine.clock().astimezone().date()
    quarter_release.check_record_in_checkout(ctx.run, ctx.repository, record, slot.record_path, plan, today)   # a revoked release launches nothing
    name, log = marker_name(slot.intake_id), ctx.directory / f"start_{slot.intake_id}.log"
    offset = log.stat().st_size if log.exists() else 0
    before = armed_commits(ctx.run).get(slot.intake_id, [])
    earlier = read_json(ctx.directory / name) or {}
    armings = earlier.get("armings", 0)
    repetition = bool(before or armings)
    # of a repetition, what the first start left: its arming commit and why it stopped
    first_commit = (earlier.get("first_armed_commit") or earlier.get("armed_commit")) if repetition else None
    first_stopped = (earlier.get("first_stopped") if earlier.get("repetition") else earlier.get("stopped")) if repetition else None
    marker = {"intake_id": slot.intake_id, "at": stamp(ctx.machine.clock()), "head": ctx.run("git", "rev-parse", "HEAD", capture=True).strip(),
              "pid": None, "born": None, "returncode": None, "armed": repetition, "armed_commit": None, "stopped": None,
              "refusals": earlier.get("refusals", 0), "recovered_at": None,
              "armings": armings, "repetition": repetition, "first_armed_commit": first_commit, "first_stopped": first_stopped}
    keep(ctx, name, marker)
    journal(ctx, "start launched", intake_id=slot.intake_id, release=release["release_id"], repetition=repetition)
    announce()
    tool.stay_awake()
    process = ctx.machine.launch(start_command(ctx.repository, slot.record_path), log, ctx.repository)
    marker.update({"pid": process.pid, "born": ctx.machine.born(process.pid)})
    keep(ctx, name, marker)
    code = process.wait()
    said = log.read_bytes()[offset:].decode("utf-8", errors="replace") if log.exists() else ""
    new = [commit for commit in armed_commits(ctx.run).get(slot.intake_id, []) if commit not in before]     # of this launch only
    if new and ctx.run("git", "rev-parse", f"{new[0]}^", capture=True).strip() == marker["head"]:
        marker["armed_commit"] = new[0]
    armed_now = bool(new) or bool(re.search(r"(?m)^Arming ", said))
    reasons = [line.strip() for line in said.splitlines() if line.startswith(("STOPPED", "FAILED", "INTERRUPTED", "!!!"))]
    marker.update({"returncode": code, "armed": repetition or armed_now, "armings": armings + int(armed_now), "stopped": " ".join(reasons)[:400] or None})
    marker["refusals"] += int(code != 0 and not armed_now)
    keep(ctx, name, marker)
    journal(ctx, "start returned", intake_id=slot.intake_id, exit=code, armed=armed_now, said=marker["stopped"])
    if code == 0:
        return None
    if armed_now:
        return f"the start failed after arming (exit {code}): {marker['stopped'] or 'see the start log'}"
    return f"the start refused before arming (exit {code}); the same record is used again: {marker['stopped'] or 'see the start log'}"


# --- a start that the computer ended -------------------------------------------------------------------------------


def push_only_of(run, intake_id: str) -> Callable:
    """The runner of the scheduler's disarming: a push is withheld while anything but this intake's own commits is unpushed."""
    own = (f"Arm the intake {intake_id}:", f"Baseline of the intake {intake_id} ", f"Disarm after the intake {intake_id}:")

    def guarded(*command: str, capture: bool = False) -> str:
        if command[:2] == ("git", "push"):
            unpushed = lines(run("git", "log", "--format=%s", "origin/main..HEAD", capture=True))
            if not all(subject.startswith(own) for subject in unpushed):
                raise tool.Stop("the push is withheld: commits of another session are not pushed")
        return run(*command, capture=capture)
    return guarded


def recover_start(ctx: Context) -> None:
    """Disarm after a start of **this scheduler** that did not disarm (power cut, a killed process). Every link is proven or
    nothing is touched: the switch is enabled by the committed arming of one of its slots, that arming sits on the HEAD its own
    launch recorded, the launched process is gone (or returned having left this arming), and no intake owns the switch."""
    policy = ctx.repository / tool.POLICY_RELATIVE
    if tool.O.switch_state(policy=policy) != "enabled":
        return
    commit, _, subject = ctx.run("git", "log", "-1", "--format=%H%x09%s", "HEAD", "--", tool.POLICY_RELATIVE, capture=True).strip().partition("\t")
    match = ARM.match(subject)
    if not match or match.group(1) not in {slot.intake_id for slot in ctx.slots}:
        return
    intake_id = match.group(1)
    marker = read_json(ctx.directory / marker_name(intake_id))
    if not marker or marker.get("recovered_at") or ctx.run("git", "rev-parse", f"{commit}^", capture=True).strip() != marker.get("head"):
        return
    if marker.get("returncode") is None:
        if not marker.get("pid") or alive(ctx, marker):
            return
    elif marker.get("armed_commit") != commit:
        return
    if ctx.run("git", "status", "--porcelain", "--", tool.POLICY_RELATIVE, capture=True).strip():
        return                                                     # the file is not the committed arming: someone changed it since
    if (tool.state_directory(ctx.runtime, intake_id) / intake.STATE_FILE).exists() or tool.another_intake_running(ctx.runtime, intake_id):
        return                                                     # an intake owns the switch: its own tick disarms
    problems = tool.disarm(push_only_of(ctx.run, intake_id), ctx.repository, intake_id)
    if marker.get("returncode") is None:                           # this arming is proven to be of that launch, and was not yet counted
        marker.update({"armed_commit": commit, "armings": marker.get("armings", 0) + 1})
    marker.update({"armed": True, "recovered_at": stamp(ctx.machine.clock()), "stopped": "the start process ended without disarming; disarmed by the scheduler"})
    keep(ctx, marker_name(intake_id), marker)
    journal(ctx, "disarmed after a start that did not finish", intake_id=intake_id, problems=problems)


# --- tick ----------------------------------------------------------------------------------------------------------


def publish(ctx: Context, now: datetime, rows: list[dict], current: str | None, upcoming: dict | None, person: list[str]) -> dict:
    """Write ``status.json`` and journal every slot whose state or reason changed."""
    try:
        release = load_release(ctx)[0]
    except (intake.IntakeStopped, tool.Stop, OSError, ValueError):
        release = None
    status = S.status_document(
        now=now, quarter=ctx.schedule["quarter"], schedule={"path": ctx.schedule_path, "sha256": sha256_bytes((ctx.repository / ctx.schedule_path).read_bytes())},
        needs_a_person=bool(person), reason=person[0] if person else None, release=release, records=records_under(ctx), rows=rows,
        current=current, upcoming=upcoming)
    before = read_json(ctx.directory / STATUS) or {}
    seen = {r["intake_id"]: (r["state"], r["reason"]) for r in before.get("slots", [])}
    for r in rows:
        if seen.get(r["intake_id"], (S.UPCOMING, None)) != (r["state"], r["reason"]):
            journal(ctx, "slot", intake_id=r["intake_id"], state=r["state"], reason=r["reason"])
    keep(ctx, STATUS, status)
    return status


def attempt(ctx: Context, slot, row: dict, now: datetime, announce: Callable[[], None]) -> tuple[str | None, bool]:
    """Write the window of the running slot if it is not written, and start it. ``(why not, whether a person is needed)``."""
    try:
        if row["state"] == S.OPEN:
            try:
                why = write_window(ctx, slot, now)
            except (intake.IntakeStopped, tool.Stop, SystemExit, LookupError, ValueError, OSError, RuntimeError) as failure:
                return f"the window cannot be written: {failure}"[:600], True
            if why:
                return why, False
        if row["state"] == S.REPEATABLE:
            why = not_disarmed_now(ctx)
            if why:
                return why, False
        return start_window(ctx, slot, announce), False
    except (intake.IntakeStopped, tool.Stop, LookupError, ValueError, OSError) as failure:
        return f"the window is not started: {failure}"[:600], True


def tick(ctx: Context) -> dict:
    """One decision. Safe to run at any time and any number of times; returns the status it wrote."""
    now = ctx.machine.clock()
    person: list[str] = []
    try:
        unfinished = commit_pending(ctx, recovering=True)
        recover_start(ctx)
    except (tool.Stop, OSError, ValueError, KeyError) as failure:
        unfinished = f"the recovery of an earlier attempt failed: {failure}"[:600]
    if unfinished:
        journal(ctx, "unfinished", reason=unfinished)
    rows = rows_at(ctx, now)
    slot = S.current_slot(ctx.slots, now)
    row = next((r for r in rows if slot and r["intake_id"] == slot.intake_id), None)
    why = None
    found = row["state"] if row else None                                                # as this tick found it
    if row and row["state"] in S.STARTABLE:
        why, needed = precheck(ctx, rows, now.astimezone().date(), may_push=True)
        if why is None:
            starting = [{**r, "state": S.STARTING, "reason": None} if r["intake_id"] == slot.intake_id else r for r in rows]
            why, needed = attempt(ctx, slot, row, now, lambda: publish(ctx, ctx.machine.clock(), starting, slot.intake_id, None, []))
            now = ctx.machine.clock()                                                  # a start takes its time
            rows = rows_at(ctx, now)
            row = next(r for r in rows if r["intake_id"] == slot.intake_id)
        if why:
            failed_in_this_tick = row["state"] == S.REPEATABLE and found != S.REPEATABLE      # it stays so: not waiting for anything
            if row["state"] in S.STARTABLE and not failed_in_this_tick:
                row.update({"state": S.WAITING, "reason": why})
            if needed:
                person.append(why)
    upcoming = S.next_slot(ctx.slots, now)
    ahead = None
    if upcoming:
        ready, reason = None, "a window is running or being started"
        if not row or row["state"] not in (S.WAITING, S.RUNNING, S.STARTING, *S.STARTABLE):
            reason, needed = precheck(ctx, rows, upcoming.start.astimezone().date(), may_push=False)
            ready = reason is None
            if needed:
                person.append(reason)
        ahead = {**upcoming.as_record(), "ready": ready, "reason": reason}

    streak = S.failed_starts_in_a_row(rows, acknowledged(ctx))
    if len(streak) >= S.FAILED_STARTS_FOR_A_PERSON:
        person.append(f"starts in a row failed: {', '.join(streak)}")
    person += [f"{r['intake_id']}: {r['reason']}" for r in rows if r["state"] == S.UNREADABLE]
    if row and row["state"] == S.WAITING and now - slot.start > timedelta(hours=WAITING_HOURS_FOR_A_PERSON):
        person.append(f"{row['intake_id']} has waited for more than {WAITING_HOURS_FOR_A_PERSON} hours: {row['reason']}")
    marker = (read_json(ctx.directory / marker_name(row["intake_id"])) if row else None) or {}
    if row and row["state"] == S.WAITING and marker.get("refusals", 0) >= REFUSED_STARTS_FOR_A_PERSON:
        person.append(f"{row['intake_id']}: the start refused {REFUSED_STARTS_FOR_A_PERSON} times or more: {row['reason']}")
    if row and row["state"] == S.FAILED_START and marker.get("returncode") == 2:
        person.append(f"{row['intake_id']}: the failed start did not disarm cleanly: {marker.get('stopped')}")
    for r in rows:
        if r["state"] == S.RUNNING and not ctx.machine.task_exists(r["intake_id"]):
            person.append(f"{r['intake_id']} is RUNNING without its scheduled task")
    if unfinished:
        person.append(unfinished)

    return publish(ctx, now, rows, row["intake_id"] if row else None, ahead, person)


# --- check, status, resume, the task ---------------------------------------------------------------------------------


def check(ctx: Context) -> dict:
    """Whether the running slot, or else the next one, could start: the preconditions and the derivation in memory. It writes
    nothing in the checkout or the runtime workspace (it fetches ``origin``)."""
    now = ctx.machine.clock()
    rows = rows_at(ctx, now)
    slot = S.current_slot(ctx.slots, now)
    at = now
    if not slot or next(r for r in rows if r["intake_id"] == slot.intake_id)["state"] not in (*S.STARTABLE, S.WAITING):
        slot = S.next_slot(ctx.slots, now)
        if slot is None:
            return {"slot": None, "ready": False, "reasons": ["the schedule has no further slot"]}
        at = slot.start
    reasons = []
    why, _ = precheck(ctx, rows, at.astimezone().date(), may_push=False)
    if why:
        reasons.append(why)
    plan = None
    try:
        if ctx.schedule["release"] is None:
            plan = derive_window(ctx, slot, at, ctx.machine.holds(ctx.environment), None)
            intake.validate_plan(plan, ctx.environment.registry, ctx.environment.policy, {})
        else:
            plan = build_window(ctx, slot, at)[0]
    except (intake.IntakeStopped, tool.Stop, SystemExit, LookupError, ValueError, OSError, RuntimeError) as failure:
        reasons.append(f"the window cannot be derived: {failure}"[:600])
    return {"slot": slot.as_record(), "ready": not reasons, "reasons": reasons,
            "plan": None if plan is None else {"outlets": plan["totals"]["outlets"], "channels": plan["totals"]["channels"], "budget": plan["budget"],
                                               "left_out": plan["left_out"], "quota_block": "quota" in plan}}


def show_status(ctx: Context) -> dict | None:
    status = read_json(ctx.directory / STATUS)
    if status is None:
        return None
    last = datetime.fromisoformat(status["scheduler"]["last_tick_at"].replace("Z", "+00:00"))
    return {**status, "stale": ctx.machine.clock() - last > timedelta(minutes=S.STALE_AFTER_MINUTES)}


def resume(ctx: Context, reason: str) -> list[str]:
    """A person has looked at the failed starts: they no longer count. Nothing is started by this."""
    if not reason.strip():
        raise tool.Stop("resume needs a reason")
    streak = S.failed_starts_in_a_row(rows_at(ctx, ctx.machine.clock()), acknowledged(ctx))
    if streak:
        record = read_json(ctx.directory / RESUME) or {"acknowledged": [], "entries": []}
        record["acknowledged"] = sorted(set(record["acknowledged"]) | set(streak))
        record["entries"].append({"at": stamp(ctx.machine.clock()), "reason": reason, "slots": streak})
        keep(ctx, RESUME, record)
        journal(ctx, "resumed", reason=reason, slots=streak)
    return streak


def task_registration(repository: Path, schedule_path: str) -> str:
    """The PowerShell that registers and starts the task: the intake tool's own shape of a task, with this script."""
    text = tool.task_command(repository, S.TASK_NAME, f"tick --schedule {schedule_path}", TICK_MINUTES, TASK_TIME_LIMIT,
                             "CO.PRE.PAN unattended windows (CPD-0093)")
    theirs = str(repository / "scripts" / "intake_operator.py")
    if theirs not in text:
        raise tool.Stop("the task command of the intake tool changed shape: nothing is registered")
    return text.replace(theirs, str(repository / "scripts" / "intake_scheduler.py"))


def keep_error(text: str) -> None:
    """The last error of a tick that could not reach the runtime workspace (overwritten, so it cannot grow)."""
    print(text, file=sys.stderr)
    try:
        path = tool.watch_error_path().with_name("scheduler_error.log")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{stamp(datetime.now(timezone.utc))}\n{text}", encoding="utf-8", newline="\n")
    except OSError:
        pass


def run_tick(repository: Path, machine: Machine, schedule_path: str) -> int:
    from coprepan.exclusive import WorkspaceBusy, exclusive

    try:
        ctx = context(repository, machine, schedule_path)
        with exclusive(ctx.directory, "intake scheduler"):
            before = sys.stdout, sys.stderr
            with open(ctx.directory / LOG, "a", encoding="utf-8", errors="replace", buffering=1) as log:    # a windowless task has no console
                sys.stdout = sys.stderr = log
                try:
                    tick(ctx)
                    return 0
                except Exception:  # noqa: BLE001 - a tick never dies silently
                    print(f"{stamp(machine.clock())} tick failed:\n{traceback.format_exc()}")
                    return 1
                finally:
                    sys.stdout, sys.stderr = before
    except WorkspaceBusy:
        return 0                                                      # another tick is at work (a start takes its time)
    except Exception:  # noqa: BLE001 - no schedule, no storage root: kept where no root has to resolve
        keep_error(traceback.format_exc())
        return 1


def main(argv: list[str] | None = None, *, repository: Path = REPOSITORY, machine: Machine | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("tick", "the scheduled task's command"), ("check", "could the running or next slot start? writes nothing"),
                       ("status", "the status of the last tick"), ("resume", "after failed starts: a person says why it goes on"),
                       ("register-task", "register the scheduled task from this checkout"), ("remove-task", "remove the scheduled task")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("--schedule", default=DEFAULT_SCHEDULE, help="repository-relative path of the schedule file")
        if name == "resume":
            sub.add_argument("--reason", required=True)
    arguments = parser.parse_args(argv)
    machine = machine or Machine(run=tool.make_runner(repository), loader=tool.load_environment)
    if arguments.command == "tick":
        return run_tick(repository, machine, arguments.schedule)
    if arguments.command == "remove-task":
        done = tool._powershell(f"if (Get-ScheduledTask -TaskName '{S.TASK_NAME}' -ErrorAction SilentlyContinue) "
                                f"{{ Unregister-ScheduledTask -TaskName '{S.TASK_NAME}' -Confirm:$false }}")
        print(f"{S.TASK_NAME}: removed" if done.returncode == 0 else (done.stderr or done.stdout).strip()[:300])
        return int(done.returncode != 0)
    if arguments.command == "register-task":
        if not (repository / ".git").is_dir():
            print("register the task from the primary checkout: this is a linked worktree, which is removed after its run")
            return 1
        S.validate_schedule(json.loads((repository / arguments.schedule).read_text(encoding="utf-8")))
        done = tool._powershell(task_registration(repository, arguments.schedule))
        print(f"{S.TASK_NAME}: registered and started" if done.returncode == 0 else (done.stderr or done.stdout).strip()[:600])
        return int(done.returncode != 0)
    ctx = context(repository, machine, arguments.schedule)
    if arguments.command == "check":
        result = check(ctx)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return int(not result["ready"])
    if arguments.command == "status":
        status = show_status(ctx)
        print("no tick has written a status yet" if status is None else json.dumps(status, indent=2, ensure_ascii=False))
        return 0
    from coprepan.exclusive import WorkspaceBusy, exclusive

    try:
        with exclusive(ctx.directory, "intake scheduler resume"):
            streak = resume(ctx, arguments.reason)
    except WorkspaceBusy:
        print("a tick is at work: run resume again in a moment")
        return 1
    print(f"acknowledged: {', '.join(streak)}" if streak else "nothing to resume: no run of failed starts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
