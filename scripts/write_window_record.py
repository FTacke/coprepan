#!/usr/bin/env python
"""Write the authorisation record of one window that a session starts itself, under the quarter release (CPD-0090).

    python scripts/write_window_record.py --release config/intake/releases/2027-Q1.json \\
        --plan config/intake/plans/<intake_id>.json --intake-id <intake_id> --start 2027-01-04T08:00+01:00 [--write]

The record is built as the scheduler builds one (``coprepan.intake_schedule.window_record``) and held against the release
and the plan by the checks of a start before anything is written. Without ``--write`` it is a dry run. A record is written
once. It starts and arms nothing; ``scripts/intake_operator.py start --authorization <record>`` does.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import intake, intake_schedule, quarter_release  # noqa: E402
from coprepan.canonical import record_json, sha256_bytes  # noqa: E402


def build(repository: Path, release_relative: str, plan_relative: str, intake_id: str, start: datetime) -> tuple[str, dict]:
    """``(path of the record, record)`` for a window that starts at ``start`` (aware). Raises what the checks raise."""
    if start.tzinfo is None:
        raise intake.IntakeStopped("the start states its offset from UTC")
    release_bytes = (repository / release_relative).read_bytes()
    release = json.loads(release_bytes.decode("utf-8"))
    plan_bytes = (repository / plan_relative).read_bytes()
    plan = json.loads(plan_bytes.decode("utf-8"))
    if plan.get("intake_id") != intake_id or plan_bytes != record_json(plan):
        raise intake.IntakeStopped("the plan is not the file of this intake as the derivation wrote it")
    seconds = plan["budget"]["duration_seconds"]
    slot = intake_schedule.Slot(intake_id, start, start.astimezone(timezone.utc) + timedelta(seconds=seconds), seconds // 3600)
    day = start.date()
    reference = {"record": release_relative, "sha256": sha256_bytes(release_bytes)}
    record = intake_schedule.window_record(release, reference, plan, slot=slot, today=day,
                                           latest_start=day + timedelta(days=1), excluded=[])
    record["source"]["what_this_record_is"] = "one window of the quarter, written and started by a session under the release it names"
    record["conditions"] = ["exactly one window: one start under this record", *release["conditions"]]
    record["intake"]["plan"] = plan_relative
    path = f"{intake.AUTHORIZATION_RECORDS}/{day.isoformat()}_{intake_id}.json"
    others = []
    for existing in sorted((repository / intake.AUTHORIZATION_RECORDS).glob("*.json")):
        if existing.relative_to(repository).as_posix() == path:
            continue
        other = json.loads(existing.read_text(encoding="utf-8"))
        named = quarter_release.release_reference(other) if isinstance(other.get("source"), dict) else None
        if named is not None and named["record"] == release_relative:
            others.append(other)
    quarter_release.check_window(release, record, plan, other_records=others, today=day)
    intake.check_authorization(record, plan, plan_path=plan_relative, policy_version=plan["policy_version"], today=day)
    return path, record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--release", required=True)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--intake-id", required=True)
    parser.add_argument("--start", required=True, type=datetime.fromisoformat)
    parser.add_argument("--write", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        path, record = build(REPOSITORY, arguments.release, arguments.plan, arguments.intake_id, arguments.start)
    except intake.IntakeStopped as refusal:
        print(f"REFUSED: {refusal}")
        return 1
    if arguments.write:
        target = REPOSITORY / path
        if target.exists():
            print(f"REFUSED: {path} exists; a record is written once")
            return 1
        target.write_bytes(record_json(record))
    print(json.dumps({"record": path, "written": arguments.write, "intake_id": arguments.intake_id,
                      "ceilings": record["intake"]["ceilings"], "valid_until": record["valid_until"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
