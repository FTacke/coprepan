"""Regular scientific processing of new, safely stored intake (CPD-0053, CPD-0057; module ``coprepan.scientific_processing``).

    python scripts/scientific_processing.py status --runtime <workspace>
    python scripts/scientific_processing.py run    --runtime <workspace> --store <layer store> [--limit N]          (regular; refused while INACTIVE)
    python scripts/scientific_processing.py run    --runtime <workspace> --store <layer store> --only <fetch ids file>  (a named run: canary, test)
    python scripts/scientific_processing.py tick   --runtime <workspace> --store <layer store>                      (one turn of the schedule)
    python scripts/scientific_processing.py export --runtime <workspace> --store <layer store> --out <bundle dir>
    python scripts/scientific_processing.py stock  --runtime <workspace> [--force]                                  (write the stock now)
    python scripts/scientific_processing.py identity --runtime <workspace> [--limit N]                              (once: identity of /2 rows)
    python scripts/scientific_processing.py escalation --runtime <workspace> --fetch-id <id> --action retry|acknowledge --by <name> --reason <text>
                                                                                                 (a decision on an ESCALATED document)
    python scripts/scientific_processing.py schedule register|remove|status [--runtime <workspace> --store <layer store>]
    python scripts/scientific_processing.py reprocess --runtime <workspace> --store <layer store> --only <fetch ids file> --core <rule set>
                                            --expect <outlet_id>=<extractor> [--expect ...] [--decision <CPD ref>] [--dry-run] [--threads N]

``status`` reads only (it checks no new unit). ``run`` and ``tick`` write the layer store they are given and the processing ledger
``<workspace>/scientific/processing.jsonl``; ``tick`` also appends to ``ticks.jsonl``, says in ``attention.json`` there whether a
person is needed and, after a run under a scope that admits units, writes the stock (``scientific/stock/history/``, CPD-0060).
``export`` writes the analysis bundle of what that ledger holds as annotated, and nothing else. ``identity`` appends to
``scientific/identity.jsonl`` the document identity and BODY digest of rows written before ``scientific-processing/3`` (no
document is processed again).
``reprocess`` processes the named fetches once more, including terminal ones, under the adopted versions (targeted reprocessing,
docs/extraction/VERSION_ACTIVATION_RUNBOOK.md): ``--core`` and ``--expect`` state the expected target and a real run refuses another
than the adopted one; ``--dry-run`` writes nothing and may name any registered version. Exit codes: 0, 1 (a document failed or the run
was paused), 2 (refused), 3 (blocked), 4 (busy). ``schedule register`` creates the Windows task that runs ``tick`` every quarter of an hour
(``MultipleInstances IgnoreNew``: batches never overlap); it is refused while the scope is INACTIVE and from a linked worktree (the
task would die with it).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import core_pipeline, scientific_processing as SP  # noqa: E402

TASK_NAME = "CoPrepan-ScientificProcessing"
TICK_MINUTES = 15            # CPD-0060: closed runs arrive about hourly during a wave; a batch stays at 500 documents and 6 threads
TASK_LIMIT_HOURS = 2


def _powershell(command: str) -> subprocess.CompletedProcess:
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace",
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def schedule_command(runtime: Path, store: Path, *, repository: Path = REPOSITORY, interpreter: str | None = None) -> str:
    """The PowerShell that registers the task. Pure: it registers nothing."""
    if interpreter is None:
        windowless = Path(sys.executable).with_name("pythonw.exe")
        interpreter = str(windowless if windowless.exists() else sys.executable)
    script = repository / "scripts" / "scientific_processing.py"
    return (f"$a = New-ScheduledTaskAction -Execute '{interpreter}' -Argument '\"{script}\" tick --runtime \"{runtime}\" --store \"{store}\"' "
            f"-WorkingDirectory '{repository}'; "
            f"$t = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(5) -RepetitionInterval (New-TimeSpan -Minutes {TICK_MINUTES}); "
            "$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -StartWhenAvailable -MultipleInstances IgnoreNew "
            f"-ExecutionTimeLimit (New-TimeSpan -Hours {TASK_LIMIT_HOURS}) -Priority 7; "
            f"Register-ScheduledTask -TaskName '{TASK_NAME}' -Action $a -Trigger $t -Settings $s "
            f"-Description 'CO.PRE.PAN regular scientific processing: at most one bounded batch every {TICK_MINUTES} minutes, never two at once "
            "(CPD-0057, CPD-0060)' -Force | Out-Null")


def schedule_refusal(scope: SP.Scope, repository: Path = REPOSITORY) -> str | None:
    if scope.status != "ACTIVE":
        return f"{scope.version} is {scope.status}: nothing is scheduled for an inactive scope"
    if not (repository / ".git").is_dir():
        return "register from the primary checkout, not from a linked worktree"
    return None


def _schedule(arguments, scope: SP.Scope) -> int:
    if arguments.action == "status":
        done = _powershell(f"Get-ScheduledTask -TaskName '{TASK_NAME}' -ErrorAction SilentlyContinue | "
                           "Get-ScheduledTaskInfo | Select-Object LastRunTime,LastTaskResult,NextRunTime | ConvertTo-Json")
        print(done.stdout.strip() or json.dumps({"task": "not registered"}))
        return 0
    if arguments.action == "remove":
        done = _powershell(f"if (Get-ScheduledTask -TaskName '{TASK_NAME}' -ErrorAction SilentlyContinue) "
                           f"{{ Unregister-ScheduledTask -TaskName '{TASK_NAME}' -Confirm:$false }}")
    else:
        refusal = schedule_refusal(scope)
        if refusal or arguments.runtime is None or arguments.store is None:
            print(json.dumps({"refused": refusal or "register needs --runtime and --store"}))
            return 2
        done = _powershell(schedule_command(arguments.runtime.resolve(), arguments.store.resolve()))
    print(json.dumps({"task": TASK_NAME, "action": arguments.action, "ok": done.returncode == 0,
                      "message": (done.stderr or done.stdout).strip()[:400]}))
    return 0 if done.returncode == 0 else 1


def _reprocess(arguments, scope: SP.Scope, workspace) -> int:
    from coprepan import exclusive  # noqa: PLC0415

    pairs = [value.partition("=") for value in arguments.expect]
    if any(not outlet or not name for outlet, _eq, name in pairs) or len({o for o, _e, _n in pairs}) != len(pairs):
        print(json.dumps({"refused": "--expect takes OUTLET=EXTRACTOR, each outlet once"}))
        return 2
    if arguments.threads:
        scope = SP.Scope(**{**scope.__dict__, "threads": arguments.threads})
    try:
        result = SP.reprocess(workspace, scope, fetch_ids=arguments.only.read_text(encoding="utf-8").splitlines(), core=arguments.core,
                              extractors={outlet: name for outlet, _eq, name in pairs}, decision=arguments.decision,
                              store_root=arguments.store, dry_run=arguments.dry_run)
    except (SP.ReprocessRefused, SP.ScopeInactive) as error:
        print(json.dumps({"refused": str(error)}))
        return 2
    except exclusive.WorkspaceBusy as error:
        print(json.dumps({"busy": str(error)}))
        return 4
    print(json.dumps(result, indent=1))
    if not result["started"]:
        return 3
    return 1 if result["errors"] or result["paused"] else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("status")
    p.add_argument("--runtime", type=Path, required=True)
    p = sub.add_parser("run")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--only", type=Path, default=None, help="a file of fetch ids, one per line: a named run outside regular processing")
    p.add_argument("--allow-run", action="append", default=[], help="a run protected by start time whose owner declared it no holdout")
    p = sub.add_parser("tick")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    p = sub.add_parser("export")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("stock")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("identity")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--limit", type=int, default=None)
    p = sub.add_parser("escalation", help="record an operator's decision on one ESCALATED document: retry (after a code fix) or "
                                          "acknowledge (seen; stays ESCALATED, stops keeping needs_a_person on)")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--fetch-id", required=True)
    p.add_argument("--action", choices=("retry", "acknowledge"), required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--reason", required=True)
    p = sub.add_parser("reprocess", help="process named documents once more under the adopted versions (targeted reprocessing)")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--only", type=Path, required=True, help="a file of fetch ids, one per line")
    p.add_argument("--core", required=True, help="the expected CORE rule set")
    p.add_argument("--expect", action="append", required=True, metavar="OUTLET=EXTRACTOR",
                   help="the expected extractor of an outlet (repeatable; every outlet of the list)")
    p.add_argument("--decision", default="", help="the recorded change decision (required without --dry-run)")
    p.add_argument("--dry-run", action="store_true", help="write nothing; report what would change")
    p.add_argument("--threads", type=int, default=None, help="annotator threads (default: the scope's)")
    p = sub.add_parser("schedule")
    p.add_argument("action", choices=("register", "remove", "status"))
    p.add_argument("--runtime", type=Path, default=None)
    p.add_argument("--store", type=Path, default=None)
    arguments = parser.parse_args(argv)
    scope = SP.load_scope()
    if arguments.command == "schedule":
        return _schedule(arguments, scope)
    workspace = core_pipeline.Workspace(arguments.runtime)
    if arguments.command == "reprocess":
        return _reprocess(arguments, scope, workspace)
    if arguments.command == "tick":
        if sys.stdout is None or sys.stderr is None:          # the windowless interpreter of the task: keep what libraries print
            log = workspace.root / "scientific" / "tick.log"
            log.parent.mkdir(parents=True, exist_ok=True)
            sys.stdout = sys.stderr = log.open("a", encoding="utf-8")
        outcome = SP.tick(workspace, scope, store_root=arguments.store)
        print(json.dumps(outcome))
        return 3 if outcome["needs_a_person"] else 0
    if arguments.command == "escalation":
        from coprepan import exclusive  # noqa: PLC0415
        try:
            row = SP.decide_escalation(workspace, scope, fetch_id=arguments.fetch_id, action=arguments.action.upper(),
                                       by=arguments.by, reason=arguments.reason)
        except ValueError as error:
            print(json.dumps({"refused": str(error)}))
            return 2
        except exclusive.WorkspaceBusy as error:
            print(json.dumps({"busy": str(error)}))
            return 4
        print(json.dumps({"recorded": row}, indent=1))
        return 0
    if arguments.command == "export":
        print(json.dumps(SP.export(workspace, scope, store_root=arguments.store, out_dir=arguments.out), indent=1))
        return 0
    if arguments.command == "status":
        planned = SP.plan(workspace, scope, check_units=False)
        # CPD-0068: the documents processed from a local unit whose raw data the share does not hold yet (their regular unit is not admitted)
        basis = SP.current_raw_basis(workspace)
        print(json.dumps({"scope": scope.version, "status": scope.status, "eligible": planned["eligible"], "backlog": planned["backlog"],
                          "states": planned["states"], "escalated": planned["escalated"], "units": planned["units"],
                          "documents_local_basis": sum(1 for value in basis.values() if value == SP.LOCAL_VERIFIED),
                          "blocked_now": SP.blocked(workspace, scope)}, indent=1))
        return 0
    if arguments.command in ("stock", "identity"):
        from coprepan import exclusive, scientific_stock  # noqa: PLC0415
        try:
            with exclusive.exclusive(SP.ledger_path(workspace).parent, f"scientific {arguments.command}"):
                if arguments.command == "stock":
                    result = scientific_stock.write(workspace, scope, force=arguments.force)
                    result["closing"] = scientific_stock.write_closing(workspace, scope)
                else:
                    result = scientific_stock.backfill_identity(workspace, scope, limit=arguments.limit)
        except exclusive.WorkspaceBusy as error:
            print(json.dumps({"busy": str(error)}))
            return 4
        print(json.dumps(result, indent=1, default=str))
        return 0
    if arguments.allow_run:
        scope = SP.Scope(**{**scope.__dict__, "allow_runs": scope.allow_runs | frozenset(arguments.allow_run)})
    only = [line.strip() for line in arguments.only.read_text(encoding="utf-8").splitlines() if line.strip()] if arguments.only else None
    try:
        result = SP.run(workspace, scope, store_root=arguments.store, regular=only is None, only=only, limit=arguments.limit)
    except SP.ScopeInactive as error:
        print(json.dumps({"refused": str(error)}))
        return 2
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
