"""The export for the Panhispanic Media Corpus Observatory (docs/architecture/OBSERVATORY_EXPORT_CONTRACT.md).

    python scripts/observatory_export.py export [--out DIR]   write the status file and the compositions that are new
    python scripts/observatory_export.py status [--out DIR]   what stands there, how old it is, and the scheduled task
    python scripts/observatory_export.py register-task        run the export every 15 minutes and at logon, from this checkout
    python scripts/observatory_export.py remove-task

Run it with the interpreter of the CSD environment (pyarrow, duckdb): without them only the compositions are missing, and the file says so.
The sources are read only; the PRESERVATION share is neither resolved nor contacted; there is no network access.

``--checkout DIR`` reads the storage roots (``.env``) and the configuration (registry, plans, policies, holds, contract pins) of another
checkout: a run from a worktree then shows the configuration production runs with. ``--csd-backup-root DIR`` names the directory of the dated
CSD copies when it is not ``csd_backup`` beside the BACKUP root.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import observatory_export as E  # noqa: E402
from coprepan import storage_roots  # noqa: E402

TASK_NAME = "coprepan-observatory-export"
TASK_MINUTES = 15
TASK_LIMIT = "(New-TimeSpan -Minutes 10)"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _powershell(command: str) -> subprocess.CompletedProcess:
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          creationflags=NO_WINDOW, encoding="utf-8", errors="replace")


def interpreter() -> str:
    """The windowless interpreter beside this one, where there is one."""
    windowless = Path(sys.executable).with_name("pythonw.exe")
    return str(windowless if windowless.exists() else sys.executable)


def task_command(repository: Path) -> str:
    """The PowerShell that registers and starts the task, in the form of ``intake_operator.task_command``: it repeats without end (no
    RepetitionDuration) and also runs at the logon of this user. Priority 7 is below normal; one instance at a time."""
    script = repository / "scripts" / "observatory_export.py"
    return (
        f"$a = New-ScheduledTaskAction -Execute '{interpreter()}' -Argument '-B \"{script}\" export' -WorkingDirectory '{repository}'; "
        f"$t = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes {TASK_MINUTES}); "
        "$l = New-ScheduledTaskTrigger -AtLogOn -User ($env:USERDOMAIN + '\\' + $env:USERNAME); "
        "$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew "
        f"-ExecutionTimeLimit {TASK_LIMIT} -Priority 7; "
        f"Register-ScheduledTask -TaskName '{TASK_NAME}' -Action $a -Trigger @($t, $l) -Settings $s "
        "-Description 'CO.PRE.PAN export for the Observatory (read-only on every source)' -Force -ErrorAction Stop | Out-Null; "
        f"Start-ScheduledTask -TaskName '{TASK_NAME}'")


def registration_problem(repository: Path) -> str | None:
    """Why this checkout or this interpreter must not carry the task, or ``None``."""
    if not (repository / ".env").is_file():
        return "refused: this checkout has no .env (a worktree?); register from the primary checkout, which holds the storage roots"
    missing = [name for name in ("pyarrow", "duckdb") if importlib.util.find_spec(name) is None]
    return f"refused: this interpreter lacks {', '.join(missing)}; register with the interpreter of the CSD environment" if missing else None


def register_task(repository: Path, *, run=_powershell) -> str | None:
    problem = registration_problem(repository)
    if problem:
        return problem
    done = run(task_command(repository))
    return None if done.returncode == 0 else (done.stderr or done.stdout).strip()[:600]


def remove_task(*, run=_powershell) -> str | None:
    done = run(f"if (Get-ScheduledTask -TaskName '{TASK_NAME}' -ErrorAction SilentlyContinue) {{ Unregister-ScheduledTask -TaskName '{TASK_NAME}' -Confirm:$false }}")
    return None if done.returncode == 0 else (done.stderr or done.stdout).strip()[:300]


def task_state(*, run=_powershell) -> dict:
    done = run(f"$i = Get-ScheduledTaskInfo -TaskName '{TASK_NAME}' -ErrorAction SilentlyContinue; if ($i) {{ "
               "[string]$i.LastTaskResult + '|' + $i.LastRunTime.ToUniversalTime().ToString('s') + 'Z' }")
    text = (done.stdout or "").strip()
    if "|" not in text:
        return {"registered": False}
    result, at = text.splitlines()[-1].split("|", 1)
    return {"registered": True, "last_result": result, "last_run": at}


def command_status(directory: Path, *, run=_powershell, now: datetime | None = None) -> int:
    """0: the file is there, younger than an hour and complete; 3: a person should look."""
    path = directory / E.STATUS_FILE
    out: dict = {"file": str(path), "task": task_state(run=run)}
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(json.dumps({**out, "problem": f"no readable status file ({type(error).__name__})"}, indent=1, ensure_ascii=False))
        return 3
    age = ((now or datetime.now(timezone.utc)) - datetime.fromisoformat(doc["generated_at"].replace("Z", "+00:00"))).total_seconds() / 60
    missing = {name: block.get("reason") for name, block in doc.items() if isinstance(block, dict) and block.get("available") is False}
    compositions = {path.name: path.stat().st_size for path in sorted((directory / E.COMPOSITION_DIRECTORY).glob("*.json"))}
    print(json.dumps({**out, "generated_at": doc["generated_at"], "age_minutes": round(age, 1), "seconds": doc["seconds"],
                      "unavailable": missing, "compositions": compositions}, indent=1, ensure_ascii=False))
    return 0 if age <= 60 and not missing else 3


def main(argv: list[str] | None = None, *, repository: Path = REPOSITORY) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("export", "write the export"), ("status", "the state of the export and of its task")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("--out", type=Path, default=None, help="another directory than <RUNTIME>/observatory (never inside a source)")
        sub.add_argument("--checkout", type=Path, default=repository, help="the checkout whose .env and configuration are read (default: this one)")
        sub.add_argument("--csd-backup-root", type=Path, default=None)
    commands.add_parser("register-task", help=f"register the task {TASK_NAME} (every {TASK_MINUTES} minutes and at logon)")
    commands.add_parser("remove-task", help=f"remove the task {TASK_NAME}")
    arguments = parser.parse_args(argv)
    if arguments.command in ("register-task", "remove-task"):
        problem = register_task(repository) if arguments.command == "register-task" else remove_task()
        print(problem or f"{TASK_NAME}: {'registered' if arguments.command == 'register-task' else 'removed'}")
        return 1 if problem else 0
    try:
        env = storage_roots.workstation_environment(arguments.checkout)
        roots = E.resolve_roots(env, arguments.checkout.resolve(), csd_backup=arguments.csd_backup_root)
        directory = E.output_directory(roots, arguments.out)
        if arguments.command == "status":
            return command_status(directory)
        doc = E.export(roots, arguments.out)
    except (storage_roots.StorageRefusal, E.ExportRefused) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    missing = {name: block.get("reason") for name, block in doc.items() if isinstance(block, dict) and block.get("available") is False}
    print(json.dumps({"written": str(directory / E.STATUS_FILE), "seconds": doc["seconds"], "unavailable": missing}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
