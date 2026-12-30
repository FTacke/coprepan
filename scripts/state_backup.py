"""Back up the runtime state that exists only on the workstation (decision CPD-0078).

``run`` takes one incremental copy of the workspace into ``--target`` (a second disk), then copies what is new to
``--mirror`` (the share) unless the share is not to be used now, then re-reads segments that are due. ``status``,
``verify``, ``restore`` and ``acknowledge`` work on a target. Nothing is deleted, nothing is held by this: a deferred or failed run is
caught up by the next one.

Exit codes: 0 done or deferred; 1 files that could not be read, open losses, damage, a mirror conflict or a failed restore; 2 refused or failed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from coprepan import resource_policy, state_backup, storage_roots  # noqa: E402
from coprepan.csd import preserve  # noqa: E402
from coprepan.exclusive import WorkspaceBusy  # noqa: E402


def below_normal_priority() -> None:
    if os.name == "nt":
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        kernel32.SetPriorityClass.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
        kernel32.SetPriorityClass(kernel32.GetCurrentProcess(), 0x4000)      # BELOW_NORMAL_PRIORITY_CLASS


def share_policy(runtime: Path):
    """``(hold, bytes per second)`` for the share: the rules the CSD preservation follows (windows, weekend, pause, share state)."""
    env = storage_roots.workstation_environment()
    policy = resource_policy.load_policy(resource_policy.default_policy_path(storage_roots.CHECKOUT))

    def hold() -> str | None:
        held = preserve.share_hold(policy, runtime, env, datetime.now(timezone.utc))
        return None if held is None else held[1]

    return hold, preserve.budgets(policy, datetime.now(timezone.utc), env)["max_bytes_per_second"]


def emit(log: Path | None, document: dict) -> None:
    line = json.dumps({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **document}, sort_keys=True)
    if log is not None:
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
    if sys.stdout is not None:
        print(line)


def run(arguments: argparse.Namespace) -> int:
    runtime = arguments.runtime or storage_roots.resolve_root("RUNTIME", env=storage_roots.workstation_environment())
    below_normal_priority()
    result: dict = {"command": "run"}
    result["copy"] = state_backup.run(Path(runtime), arguments.target)
    bad = bool(result["copy"]["errors"]) or bool(result["copy"]["lost"])
    result["verify"] = state_backup.verify(arguments.target, max_age_days=arguments.max_age_days)
    bad = bad or bool(result["verify"]["damaged"])
    if arguments.mirror is not None:
        try:
            hold, rate = share_policy(Path(runtime))
            why = hold()
            if why:
                result["mirror"] = {"deferred": why}
            else:
                result["mirror"] = state_backup.mirror(arguments.target, arguments.mirror, hold=hold, max_bytes_per_second=rate)
                bad = bad or bool(result["mirror"]["conflicts"])
                result["mirror_verify"] = state_backup.verify(arguments.mirror, max_age_days=arguments.max_age_days, hold=hold)
                bad = bad or bool(result["mirror_verify"]["damaged"])
        except OSError as error:                       # an unreachable share defers; the next run copies what is missing
            result["mirror"] = {"deferred": f"{type(error).__name__}: {str(error)[:200]}"}
    emit(arguments.log, result)
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--log", type=Path, default=None)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("run")
    command.add_argument("--runtime", type=Path, default=None, help="default: the RUNTIME role")
    command.add_argument("--target", type=Path, required=True)
    command.add_argument("--mirror", type=Path, default=None)
    command.add_argument("--max-age-days", type=int, default=state_backup.VERIFY_DAYS)
    command = commands.add_parser("status")
    command.add_argument("--target", type=Path, required=True)
    command.add_argument("--mirror", type=Path, default=None)
    command = commands.add_parser("verify")
    command.add_argument("--target", type=Path, required=True)
    command.add_argument("--max-age-days", type=int, default=state_backup.VERIFY_DAYS)
    command = commands.add_parser("acknowledge", help="accept open losses, with a reason")
    command.add_argument("--target", type=Path, required=True)
    command.add_argument("--path", action="append", default=None, help="one open loss; without it: all")
    command.add_argument("--reason", required=True)
    command = commands.add_parser("restore")
    command.add_argument("--target", type=Path, required=True)
    command.add_argument("--to", type=Path, required=True)
    command.add_argument("--manifest", default=None)
    command.add_argument("--prefix", default="")
    command.add_argument("--compare-with", type=Path, default=None, help="the source, for a restore proof")
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "run":
            return run(arguments)
        if arguments.command == "status":
            emit(arguments.log, {"command": "status", **state_backup.status(arguments.target, arguments.mirror)})
            return 0
        if arguments.command == "verify":
            out = state_backup.verify(arguments.target, max_age_days=arguments.max_age_days)
            emit(arguments.log, {"command": "verify", **out})
            return 1 if out["damaged"] else 0
        if arguments.command == "acknowledge":
            out = state_backup.acknowledge(arguments.target, arguments.path, arguments.reason)
            emit(arguments.log, {"command": "acknowledge", "reason": arguments.reason, **out})
            return 0
        out = state_backup.restore(arguments.target, arguments.to, manifest=arguments.manifest, prefix=arguments.prefix)
        bad = bool(out["failures"])
        if arguments.compare_with is not None:
            proof = state_backup.compare(arguments.to, arguments.compare_with, arguments.target, manifest=arguments.manifest)
            out["compare"] = proof
            bad = bad or bool(proof["differences"])
        emit(arguments.log, {"command": "restore", **out})
        return 1 if bad else 0
    except WorkspaceBusy:
        emit(arguments.log, {"command": arguments.command, "deferred": "another state backup is running"})
        return 0
    except (state_backup.StateBackupError, storage_roots.StorageRefusal) as refusal:
        emit(arguments.log, {"command": arguments.command, "refused": str(refusal)})
        return 2
    except Exception:  # noqa: BLE001 -- recorded: the scheduled task has no console
        emit(arguments.log, {"command": arguments.command, "failed": traceback.format_exc().replace("\n", " | ")[-1500:]})
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
