"""Admission of the raw pages of closed qualification runs into regular scientific processing -- PROPOSED tool, see
``docs/intake/qualification_import_design_2026-12-19.md`` and ``src/coprepan/qualification_import.py``.

    python scripts/qualification_import.py census --runtime <workspace> [--run <run id> ...] [--wave <label> ...] [--exclude-held]
                                                  [--out <json file outside the workspace and the repository>]
    python scripts/qualification_import.py build-unit --runtime <workspace> --out <directory outside the workspace>
                                                  --intake-id <id> --authorization-id <DIA-...> --adopt-doa <DOA-...> [--adopt-doa ...]
                                                  [--run <run id> ...] [--wave <label> ...] [--exclude-held]

``census`` is a read-only dry run: per run and per outlet, what could be delivered now, what waits for its run, and why the rest is
left out. ``build-unit`` writes ``<out>/intake/<intake-id>/units/<run id>.json`` (the workspace layout) for each unit-ready run; it
refuses an ``--out`` inside the workspace or the repository, an intake/authorisation pair that is not recorded in
``config/intake/authorizations``, and a run whose operator authorisation is not named by that record. It never writes the workspace:
copying a unit there is a person's act after the exchange owner's review. No network, no request, no extraction.

Exit codes: 0 done, 1 failed, 3 refused or blocked (a person may act).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from coprepan import qualification_import as Q  # noqa: E402

REPOSITORY = Path(__file__).resolve().parents[1]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _select(arguments, runs):
    chosen = [r for r in runs if (not arguments.run or r.run_id in arguments.run) and (not arguments.wave or r.label in arguments.wave)]
    missing = sorted(set(arguments.run or ()) - {r.run_id for r in chosen})
    if missing:
        raise Q.ImportRefused(f"not a canary run of this workspace: {missing}")
    return chosen


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("census", "build-unit"):
        p = sub.add_parser(name)
        p.add_argument("--runtime", type=Path, default=os.environ.get("COPREPAN_RUNTIME_ROOT"), help="the runtime workspace (read only)")
        p.add_argument("--run", action="append", help="only this run id (repeatable)")
        p.add_argument("--wave", action="append", help="only runs of this baseline wave label (repeatable)")
        p.add_argument("--exclude-held", action="store_true", help="leave out documents of an outlet under a scientific hold (default: the tick labels them)")
        p.add_argument("--out", type=Path, required=(name == "build-unit"))
        if name == "build-unit":
            p.add_argument("--intake-id", required=True)
            p.add_argument("--authorization-id", required=True)
            p.add_argument("--adopt-doa", action="append", default=[])
    arguments = parser.parse_args(argv)
    if arguments.runtime is None or not Path(arguments.runtime).is_dir():
        print("--runtime (or COPREPAN_RUNTIME_ROOT) must name an existing workspace", file=sys.stderr)
        return 1
    runtime = Path(arguments.runtime)
    forbidden = (runtime, REPOSITORY)
    try:
        if arguments.out is not None:
            Q.assert_outside(arguments.out, forbidden)
        runs = _select(arguments, Q.load_runs(runtime, REPOSITORY))
        if arguments.command == "census":
            plans = Q.classify(runs, Q.load_view(runtime, REPOSITORY, runs), exclude_held=arguments.exclude_held)
            recorded, named = Q.recorded_authorizations(REPOSITORY)
            report = Q.census(plans)
            doas = sorted({r.operator_authorization_id for r in runs if r.operator_authorization_id})
            report["authorization"] = {
                "operator_authorizations_of_the_runs": doas,
                "intake_authorization_records_naming_them": {a: sorted(set(doas) & set(n)) for a, n in named.items() if set(doas) & set(n)},
                "recorded_intakes": sorted(recorded),
                "unit_would_be_admitted": bool({a for a, n in named.items() if set(doas) & set(n)})}
            text = json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
            if arguments.out:
                Path(arguments.out).resolve().parent.mkdir(parents=True, exist_ok=True)
                Path(arguments.out).resolve().write_bytes(text.encode("utf-8"))
            print(text, end="")
            return 0
        recorded, named = Q.recorded_authorizations(REPOSITORY)
        plans = Q.classify(runs, Q.load_view(runtime, REPOSITORY, runs), exclude_held=arguments.exclude_held)
        authorization = Q.check_authorization(plans, intake_id=arguments.intake_id, authorization_id=arguments.authorization_id,
                                              recorded=recorded, adopted_by=named, adopt=arguments.adopt_doa)
        if authorization["unit"]:                      # before the slow reading of the discovery tables
            raise Q.ImportRefused("authorisation: " + "; ".join(authorization["unit"]))
        view = Q.load_view(runtime, REPOSITORY, runs, with_acquisition_context=True)
        plans = Q.classify(runs, view, exclude_held=arguments.exclude_held)
        results = Q.write_units(plans, view, arguments.out, intake_id=arguments.intake_id, authorization_id=arguments.authorization_id,
                                checked_at=_now(), forbidden=forbidden, authorization=authorization)
        print(json.dumps(results, indent=1, sort_keys=True))
        return 3 if any(r["state"] in ("CONFLICT", "REFUSED") for r in results) else 0
    except Q.ImportRefused as error:
        print(f"REFUSED: {error}", file=sys.stderr)
        return 3
    except Exception as error:  # noqa: BLE001 -- reported, never swallowed silently
        print(f"FAILED: {type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
