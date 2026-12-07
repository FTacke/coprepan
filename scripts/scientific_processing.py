"""Regular scientific processing of new, safely stored intake (CPD-0053; module ``coprepan.scientific_processing``).

    python scripts/scientific_processing.py status --runtime <workspace>
    python scripts/scientific_processing.py run    --runtime <workspace> --store <layer store> [--limit N]          (regular; refused while INACTIVE)
    python scripts/scientific_processing.py run    --runtime <workspace> --store <layer store> --only <fetch ids file>  (a named run: canary, test)
    python scripts/scientific_processing.py export --runtime <workspace> --store <layer store> --out <bundle dir>

``status`` reads only. ``run`` writes the layer store it is given and the processing ledger ``<workspace>/scientific/processing.jsonl``.
``export`` writes the analysis bundle of what that ledger holds as annotated, and nothing else.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import core_pipeline, scientific_processing as SP  # noqa: E402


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
    p = sub.add_parser("export")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--store", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    workspace = core_pipeline.Workspace(arguments.runtime)
    scope = SP.load_scope()
    if arguments.command == "export":
        print(json.dumps(SP.export(workspace, scope, store_root=arguments.store, out_dir=arguments.out), indent=1))
        return 0
    if arguments.command == "status":
        planned = SP.plan(workspace, scope)
        print(json.dumps({"scope": scope.version, "status": scope.status, "eligible": planned["eligible"], "backlog": planned["backlog"],
                          "states": planned["states"], "escalated": planned["escalated"], "blocked_now": SP.blocked(workspace, scope)}, indent=1))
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
