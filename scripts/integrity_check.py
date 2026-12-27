"""The complete integrity check of the runtime workspace, on its own (decision CPD-0077).

``complete`` re-reads every workspace pack and layer answer and checks the whole record, beside whatever writes the
workspace: no writer lock, below-normal priority, a receipt under ``<runtime>/checks/integrity/receipts/``. ``--if-due`` is
what the scheduled task runs (scripts/install_integrity_task.ps1): it does nothing unless no complete check has started
since the last weekly slot, so a missed or interrupted one is caught up at the next trigger. ``status`` says how old the
last one is and what it found. Neither contacts the share or a publisher, and neither is a gate.

Exit codes: 0 done without findings, deferred or not due; 1 findings; 2 refused or failed.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import traceback
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from coprepan import integrity, resource_policy, storage_roots  # noqa: E402
from coprepan.exclusive import WorkspaceBusy  # noqa: E402

SLOT_WEEKDAY = 5                       # Saturday
SLOT_TIME = time(10, 0)                # on the wall clock of the resource policy's zone
SLOT_CREDIT = timedelta(days=1)        # a check started this long before a slot counts for it (at most 8 days between starts)
FREE_COMMIT_FLOOR = 8 * (1 << 30)      # below this a check is deferred: production has the machine
LOG = "runs.log"


def last_slot(now: datetime) -> datetime:
    """The latest weekly slot at or before ``now`` (a UTC instant)."""
    day = resource_policy.local_time(now).date()
    day -= timedelta(days=(day.weekday() - SLOT_WEEKDAY) % 7)
    slot = resource_policy.from_local(day, SLOT_TIME)
    return slot if slot <= now else resource_policy.from_local(day - timedelta(days=7), SLOT_TIME)


def due(runtime: Path, now: datetime) -> bool:
    """No complete check that finished has started since the last weekly slot, or shortly (SLOT_CREDIT) before it."""
    receipts = Path(runtime) / integrity.DIRECTORY / integrity.RECEIPTS
    since = last_slot(now) - SLOT_CREDIT
    for path in sorted(receipts.glob("complete-*.json"), reverse=True) if receipts.is_dir() else []:
        if path.name.endswith(".diagnosis.json"):
            continue
        try:
            started = json.loads(path.read_text(encoding="utf-8"))["started_at"]
            return datetime.fromisoformat(started.replace("Z", "+00:00")) < since
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return True


def free_commit() -> int | None:
    """Commit still available to this process in bytes (Windows), ``None`` where it cannot be read."""
    if os.name != "nt":
        return None
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in ("phys", "avail_phys", "page", "avail_page", "virtual", "avail_virtual", "extended")]

    status = Status()
    status.length = ctypes.sizeof(Status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    return int(status.avail_page)


def below_normal_priority() -> None:
    """Production runs beside this. Not Windows' background mode: it caps the working set, and the check would page."""
    if os.name == "nt":
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        kernel32.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
        kernel32.SetPriorityClass(kernel32.GetCurrentProcess(), 0x4000)      # BELOW_NORMAL_PRIORITY_CLASS
    else:
        os.nice(5)


def code_commit() -> str | None:
    try:
        done = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=30,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() or None if done.returncode == 0 else None


def hold(runtime: Path, now: datetime, *, ignore_windows: bool) -> str | None:
    """Why the check should not start now. The pause file and a short machine always hold; the quiet windows of the
    resource policy unless the operator says otherwise. The maintenance calendar of the share does not apply: this check
    reads the local workspace only."""
    reason = resource_policy.paused(runtime)
    if reason:
        return reason
    if not ignore_windows:
        policy = resource_policy.load_policy(resource_policy.default_policy_path(storage_roots.CHECKOUT))
        reason = policy.quiet_window(now)
        if reason:
            return reason
    available = free_commit()
    if available is not None and available < FREE_COMMIT_FLOOR:
        return f"free commit {available / (1 << 30):.1f} GiB is below {FREE_COMMIT_FLOOR >> 30} GiB"
    return None


def note(runtime: Path, text: str) -> None:
    """One line per run that did or refused something: the scheduled task has no console."""
    path = Path(runtime) / integrity.DIRECTORY / LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ} {text}\n")
    if sys.stdout is not None:
        print(text)


def complete(runtime: Path, arguments: argparse.Namespace) -> int:
    now = datetime.now(timezone.utc)
    if arguments.if_due and not due(runtime, now):
        if sys.stdout is not None:
            print("not due: a complete check has finished since the last weekly slot")
        return 0
    reason = hold(runtime, now, ignore_windows=arguments.ignore_windows)
    if reason:
        note(runtime, f"deferred: {reason}")
        return 0
    below_normal_priority()
    try:
        receipt = integrity.complete_check(runtime, scratch=arguments.scratch, workers=arguments.workers, code_commit=code_commit())
    except WorkspaceBusy:
        note(runtime, "deferred: a complete check is already running")
        return 0
    except integrity.Refused as refusal:
        note(runtime, f"refused: {refusal}")
        return 2
    except Exception:
        note(runtime, "failed: " + traceback.format_exc().replace("\n", " | "))
        return 2
    counts = receipt["counts"]
    note(runtime, f"{receipt['result']} in {receipt['seconds']} s: {counts['packs']} packs, {sum(counts['layer_answers'].values())} layer "
                  f"answers; {len(receipt['findings']['damaged'])} damaged, {len(receipt['findings']['vanished'])} vanished, "
                  f"{len(receipt['in_flight_not_judged'])} in flight")
    return 0 if receipt["result"] == integrity.OK else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--runtime", type=Path, default=None, help="default: the RUNTIME role (COPREPAN_WORKSPACE_ROOT)")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("complete")
    command.add_argument("--if-due", action="store_true")
    command.add_argument("--scratch", type=Path, default=None, help="where the record tables are copied to (default: the temp folder)")
    command.add_argument("--workers", type=int, default=2)
    command.add_argument("--ignore-windows", action="store_true", help="the operator's explicit order to run in a quiet window")
    commands.add_parser("status")
    arguments = parser.parse_args(argv)
    runtime = arguments.runtime
    if runtime is None:
        try:
            runtime = storage_roots.resolve_root("RUNTIME", env=storage_roots.workstation_environment())
        except storage_roots.StorageRefusal as refusal:
            if sys.stderr is not None:
                print(f"refused: {refusal}", file=sys.stderr)
            return 2
    if not Path(runtime).is_dir():
        if sys.stderr is not None:
            print("refused: the runtime workspace is not a directory", file=sys.stderr)
        return 2
    if arguments.command == "status":
        now = datetime.now(timezone.utc)
        status = integrity.complete_status(runtime, now)
        out: dict[str, Any] = {**status, "attention": integrity.attention(status), "due": due(runtime, now)}
        print(json.dumps(out, indent=2, sort_keys=True))
        return 0
    return complete(Path(runtime), arguments)


if __name__ == "__main__":
    raise SystemExit(main())
