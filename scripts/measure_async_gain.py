"""Measure the real gain of the asynchronous preservation worker from an intake's own records (offline, read-only; 2026-12-19).

Input: the runtime workspace of one finished (or running) ``intake-controller/6`` intake: its ``state.json`` and ``receipt.json``, the runs'
``run.json`` and the request log, the worker's applied receipts (``work/preservation_worker/applied/``) and the preservation ledger.
Nothing is written, nothing is contacted, no share is read. The figures it prints are what those records say; a figure whose record is
missing is ``NOT_MEASURABLE``, never ``0`` and never estimated.

Baseline (``in7-20261218-24h``, ``intake-controller/5``; ``docs/intake/preservation_async_design_2026-12-19.md`` section 1): the longest wait
before a first request 5,874 s (cycles 9, 10, 11 waited 5,083 / 5,874 / 4,751 s: 15,708 s without an item request) -- *measured, in7 receipt*;
the finalizer "about 3 h" with no per-stage timing -- *approximate (design text), 10,800 s*. All three are arguments and can be replaced.

The acceptance criteria are those of design section 9. The wait before a first request is read two ways, and the first is preferred: the
request log (the first ``PLANNED`` request of a run minus the run's ``started_at``, which is the cycle's start) and the state's
``pre_cycle_seconds`` (what the controller itself measured in front of the cycle, a lower bound of the wait).

Usage: ``python scripts/measure_async_gain.py --intake in8-... [--runtime <dir>] [--plan <plan.json>] [--json]``; ``--runtime`` defaults to the
RUNTIME root of the environment.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

PASS, FAIL, NOT_MEASURABLE = "PASS", "FAIL", "NOT_MEASURABLE"
WAIT_LIMIT_SECONDS = 120.0                       # design section 9, criterion 1
STAGES = ("records_and_ledger", "bodies_read_back", "recovery_diagnosis", "budget_accounting")      # the stages the finalizer times (section 9, criterion 3)
BASELINE = {"first_request_wait_seconds": 5874.0, "acquisition_lost_seconds": 15708.0, "finalizer_seconds": 10800.0}
BASELINE_LABEL = {"first_request_wait_seconds": "measured, in7 receipt (design 2026-12-19 section 1)",
                  "acquisition_lost_seconds": "measured, in7 receipt (design 2026-12-19 section 1)",
                  "finalizer_seconds": "approximate: 'about 3 h' in the design, no per-stage timing"}


def _instant(text: Any) -> datetime | None:
    if not isinstance(text, str) or not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def _json(path: Path) -> dict[str, Any] | None:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def waits_by_cycle(runtime: Path, state: dict[str, Any]) -> tuple[dict[int, float] | None, str | None]:
    """``{cycle: seconds from the cycle's start to its first planned request}`` from the run records and the request log, or ``(None, why)``."""
    from coprepan import core_pipeline, http_acquisition

    try:
        first: dict[str, datetime] = {}
        for row in http_acquisition.request_rows(core_pipeline.Workspace(runtime)):
            at = _instant(row.get("planned_at"))
            if row.get("event") == http_acquisition.EVENT_PLANNED and at is not None and (row["run_id"] not in first or at < first[row["run_id"]]):
                first[row["run_id"]] = at
    except Exception as error:  # noqa: BLE001 - an unreadable log is a missing measurement, not a crash
        return None, f"the request log could not be read: {type(error).__name__}"
    waits: dict[int, float] = {}
    for cycle, run_id in enumerate(state.get("run_ids") or [], start=1):
        record = _json(runtime / "runs" / run_id / "run.json")
        started = _instant((record or {}).get("started_at"))
        if started is not None and run_id in first:
            waits[cycle] = round((first[run_id] - started).total_seconds(), 1)      # a cycle that made no request has no wait to show
    return waits, None


def ledger_facts(runtime: Path, started: datetime | None, outlets: set[str] | None) -> tuple[dict[str, Any] | None, str | None]:
    """What the preservation ledger says about the intake's promotions: who made them (a receipt applied by the controller from the worker's
    work, or the controller's own), and what is still pending. Reading the ledger verifies its hash chain."""
    from coprepan import core_pipeline, pack

    if not core_pipeline.Workspace(runtime).ledger_path.is_file():
        return None, "there is no preservation ledger in this workspace"
    try:
        ledger = core_pipeline.Workspace(runtime).ledger()
        records = ledger.records()
        states = ledger.states()
    except Exception as error:  # noqa: BLE001
        return None, f"the preservation ledger could not be read: {type(error).__name__}"

    def mine(record) -> bool:
        identifier = record.details.get("pack_id")
        if outlets is not None and (not isinstance(identifier, str) or pack.pack_outlet(identifier) not in outlets):
            return False
        at = _instant(record.at)
        return started is None or (at is not None and at >= started)

    preserved = [r for r in records if r.new_state == "RAW_PRESERVED" and mine(r)]
    by_worker = [r for r in preserved if r.details.get("applied_from_receipt")]
    by_controller = [r for r in preserved if not r.details.get("applied_from_receipt")]
    incomplete = [r for r in by_worker if not r.details.get("verified_by")]
    pending_packs = {r.details.get("pack_id") for r in records if r.new_state == "PRESERVATION_PENDING" and states.get(r.subject) == "PRESERVATION_PENDING"
                     and isinstance(r.details.get("pack_id"), str) and (outlets is None or pack.pack_outlet(r.details["pack_id"]) in outlets)}
    return {"raw_preserved": len(preserved), "applied_from_receipt": len(by_worker), "controller_transitions": len(by_controller),
            "controller_packs": sorted({r.details.get("pack_id") or r.subject for r in by_controller}), "without_verified_by": len(incomplete),
            "pending_packs_now": len(pending_packs), "chain_verified": True}, None


def worker_seconds(runtime: Path, started: datetime | None, finished: datetime | None, outlets: set[str] | None) -> dict[str, Any] | None:
    """Promotion seconds per pack from the worker's applied receipts of this intake's window (pack and index, promote plus re-read)."""
    from coprepan import pack, preservation_worker as W

    directory = runtime / "work" / "preservation_worker" / "applied"
    if not directory.is_dir():
        return None
    totals: list[float] = []
    for path in sorted(directory.glob("*.json")):
        doc = _json(path)
        if not doc or doc.get("schema") != W.RECEIPT_SCHEMA:
            continue                                                       # inbox entries and settled records are not receipts
        at = _instant(doc.get("verified_at"))
        identifier = doc.get("pack_id")
        if (started is not None and (at is None or at < started)) or (finished is not None and at is not None and at > finished):
            continue
        if outlets is not None and (not isinstance(identifier, str) or pack.pack_outlet(identifier) not in outlets):
            continue
        seconds = doc.get("seconds") or {}
        if "promote" in seconds and "reread" in seconds:
            totals.append(float(seconds["promote"]) + float(seconds["reread"]))
    if not totals:
        return None
    return {"packs": len(totals), "total_seconds": round(sum(totals), 1), "median_seconds": round(statistics.median(totals), 1), "max_seconds": round(max(totals), 1)}


def measure(runtime: Path, intake_id: str, *, outlets: set[str] | None = None, baseline: dict[str, float] | None = None,
            hourly_budget: int | None = None, session_e_reader_ok: bool = False) -> dict[str, Any]:
    runtime = Path(runtime)
    baseline = {**BASELINE, **(baseline or {})}
    state_dir = runtime / "intake" / intake_id
    state, receipt = _json(state_dir / "state.json"), _json(state_dir / "receipt.json")
    if state is None:
        return {"intake_id": intake_id, "error": f"{state_dir.name}: no readable state.json: nothing to measure", "criteria": []}
    plan = _json(state_dir / "report" / "plan.json")
    if outlets is None and plan:
        outlets = {o["outlet_id"] for o in plan.get("outlets", [])}
    started, finished = _instant(state.get("started_at_utc")), _instant((receipt or {}).get("finalized_at_utc"))

    pre_cycle = {int(k): float(v) for k, v in (state.get("pre_cycle_seconds") or {}).items()}
    waits, waits_problem = waits_by_cycle(runtime, state)
    source = "request log and run records"
    if not waits:
        waits, source = None, waits_problem or "the request log holds no planned request of this intake's runs"
    later = {c: w for c, w in (waits or {}).items() if c > 1}
    later_pre = {c: w for c, w in pre_cycle.items() if c > 1}
    facts, ledger_problem = ledger_facts(runtime, started, outlets)
    worker = worker_seconds(runtime, started, finished, outlets)
    stage_seconds = (receipt or {}).get("stage_seconds")
    worker_pass = state.get("worker_pass") or {}
    derive_backlog = len(state.get("derive_backlog") or [])
    budget = hourly_budget

    max_wait = max(later.values()) if later else None
    lost = round(sum(w for w in later.values() if w > WAIT_LIMIT_SECONDS), 1) if later else None
    figures = {
        "controller": state.get("controller"), "cycles": state.get("cycle"),
        "pre_cycle_seconds_by_cycle": dict(sorted(pre_cycle.items())),
        "wait_before_first_request_by_cycle": dict(sorted((waits or {}).items())) if waits else None, "wait_source": source,
        "max_wait_excluding_cycle_1_seconds": max_wait, "max_pre_cycle_excluding_cycle_1_seconds": max(later_pre.values()) if later_pre else None,
        "acquisition_seconds_lost": lost, "controller_promotion_transitions": None if facts is None else facts["controller_transitions"],
        "controller_promoted_packs": None if facts is None else facts["controller_packs"], "worker_applied_transitions": None if facts is None else facts["applied_from_receipt"],
        "worker_promotion_seconds": worker, "controller_promotions_in_last_pass": worker_pass.get("inline"),
        "last_worker_pass_route": worker_pass.get("route"), "backlog_at_end": None if facts is None else facts["pending_packs_now"],
        "backlog_last_recorded_pass": worker_pass.get("backlog"), "derive_backlog": derive_backlog, "finalizer_stage_seconds": stage_seconds,
        "finalizer_stage_total_seconds": round(sum(float(v) for v in stage_seconds.values()), 1) if isinstance(stage_seconds, dict) and stage_seconds else None}

    criteria: list[dict[str, str]] = []

    def judge(number: int, text: str, verdict: str, detail: str) -> None:
        criteria.append({"n": str(number), "criterion": text, "verdict": verdict, "detail": detail})

    if later:
        judge(1, f"no cycle waits more than {WAIT_LIMIT_SECONDS:.0f} s before its first request, except cycle 1", PASS if max_wait <= WAIT_LIMIT_SECONDS else FAIL,
              f"longest wait {max_wait:.0f} s over {len(later)} later cycles ({source}); baseline {baseline['first_request_wait_seconds']:.0f} s")
    elif later_pre:
        top = max(later_pre.values())
        judge(1, f"no cycle waits more than {WAIT_LIMIT_SECONDS:.0f} s before its first request, except cycle 1", PASS if top <= WAIT_LIMIT_SECONDS else FAIL,
              f"only pre_cycle_seconds is available ({top:.0f} s at most; a lower bound of the wait): {waits_problem or source}")
    else:
        judge(1, f"no cycle waits more than {WAIT_LIMIT_SECONDS:.0f} s before its first request, except cycle 1", NOT_MEASURABLE, "fewer than two cycles with a recorded wait")
    if facts is None:
        judge(2, "the controller made 0 promotions", NOT_MEASURABLE, ledger_problem or "no ledger")
    elif facts["raw_preserved"] == 0:
        judge(2, "the controller made 0 promotions", NOT_MEASURABLE, "no RAW_PRESERVED transition of this intake's outlets in its window: nothing to attribute to anyone")
    else:
        judge(2, "the controller made 0 promotions", PASS if facts["controller_transitions"] == 0 else FAIL,
              f"{facts['controller_transitions']} RAW_PRESERVED transitions without a receipt ({facts['controller_packs'][:3]}); {facts['applied_from_receipt']} applied from receipts")
    if stage_seconds is None:
        judge(3, "the finalizer's receipt carries stage_seconds", NOT_MEASURABLE, "no receipt.json yet: the intake is not finalized")
    else:
        missing = [s for s in STAGES if s not in stage_seconds]
        judge(3, "the finalizer's receipt carries stage_seconds", PASS if not missing else FAIL,
              f"{figures['finalizer_stage_total_seconds']} s over {len(stage_seconds)} stages" + (f"; missing {missing}" if missing else ""))
    if facts is None or budget is None:
        judge(4, "backlog at the end is below one hourly budget and derive_backlog is empty", NOT_MEASURABLE, ledger_problem or "no hourly budget given")
    else:
        judge(4, "backlog at the end is below one hourly budget and derive_backlog is empty", PASS if facts["pending_packs_now"] < budget and derive_backlog == 0 else FAIL,
              f"{facts['pending_packs_now']} pending of this intake's outlets (budget {budget} an hour, ledger at the time of measuring); derive_backlog {derive_backlog}")
    diagnosis = next((c for c in ((receipt or {}).get("verification") or {}).get("checks", []) if c.get("check") == "recovery_diagnosis"), None)
    if facts is None or receipt is None:
        judge(5, "every RAW_PRESERVED has applied_from_receipt and verified_by; chain verifies; diagnose clean", NOT_MEASURABLE, ledger_problem or "no receipt.json yet")
    else:
        ok = facts["controller_transitions"] == 0 and facts["without_verified_by"] == 0 and facts["raw_preserved"] > 0 and (diagnosis or {}).get("status") == "PASS"
        judge(5, "every RAW_PRESERVED has applied_from_receipt and verified_by; chain verifies; diagnose clean", PASS if ok else FAIL,
              f"{facts['raw_preserved']} RAW_PRESERVED, {facts['controller_transitions']} without a receipt, {facts['without_verified_by']} without verified_by; ledger chain read; recovery diagnosis {(diagnosis or {}).get('status', 'not in the receipt')}")
    judge(6, "Session E's reader was run against a copy first", PASS if session_e_reader_ok else NOT_MEASURABLE,
          "stated by the operator (--session-e-reader-ok)" if session_e_reader_ok else "an external record of Session E: nothing in this workspace can show it")
    comparison = [
        {"measure": "longest wait before a first request (s)", "baseline": baseline["first_request_wait_seconds"], "baseline_label": BASELINE_LABEL["first_request_wait_seconds"], "now": max_wait},
        {"measure": "seconds lost to waits above 120 s, cycles after the first", "baseline": baseline["acquisition_lost_seconds"], "baseline_label": BASELINE_LABEL["acquisition_lost_seconds"], "now": lost},
        {"measure": "finalizer, sum of its timed stages (s)", "baseline": baseline["finalizer_seconds"], "baseline_label": BASELINE_LABEL["finalizer_seconds"], "now": figures["finalizer_stage_total_seconds"]},
    ]
    return {"intake_id": intake_id, "figures": figures, "comparison": comparison, "criteria": criteria}


def render(result: dict[str, Any]) -> str:
    if result.get("error"):
        return result["error"]
    figures = result["figures"]
    lines = [f"Intake {result['intake_id']} ({figures['controller']}, {figures['cycles']} cycles)", ""]
    lines.append("cycle  pre_cycle_s  wait_before_first_request_s")
    waits = figures["wait_before_first_request_by_cycle"] or {}
    for cycle in sorted(set(figures["pre_cycle_seconds_by_cycle"]) | set(waits)):
        pre, wait = figures["pre_cycle_seconds_by_cycle"].get(cycle), waits.get(cycle)
        lines.append(f"{cycle:>5}  {('NOT_MEASURABLE' if pre is None else f'{pre:.1f}'):>11}  {('NOT_MEASURABLE' if wait is None else f'{wait:.1f}'):>27}")
    lines += ["", f"wait source: {figures['wait_source']}", ""]
    seconds = figures["worker_promotion_seconds"]
    for label, value in (("controller promotion transitions", figures["controller_promotion_transitions"]), ("worker-applied transitions", figures["worker_applied_transitions"]),
                         ("worker promotion seconds", "NOT_MEASURABLE" if seconds is None else f"{seconds['packs']} packs, median {seconds['median_seconds']} s, max {seconds['max_seconds']} s, total {seconds['total_seconds']} s"),
                         ("backlog at end (ledger, now)", figures["backlog_at_end"]), ("backlog, last recorded worker pass", figures["backlog_last_recorded_pass"]),
                         ("derive_backlog", figures["derive_backlog"]), ("finalizer stage_seconds", figures["finalizer_stage_seconds"])):
        lines.append(f"{label:<38} {'NOT_MEASURABLE' if value is None else value}")
    lines += ["", "gain against the in7 baseline"]
    for row in result["comparison"]:
        now = "NOT_MEASURABLE" if row["now"] is None else f"{row['now']:.0f}"
        lines.append(f"  {row['measure']:<58} baseline {row['baseline']:.0f} [{row['baseline_label']}]  now {now}")
    lines += ["", "acceptance criteria (design 2026-12-19 section 9)"]
    for c in result["criteria"]:
        lines.append(f"  {c['n']}. {c['verdict']:<14} {c['criterion']}  --  {c['detail']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--intake", required=True)
    parser.add_argument("--runtime", type=Path, default=None, help="the RUNTIME workspace (default: resolved from the environment)")
    parser.add_argument("--plan", type=Path, default=None, help="the intake's plan.json, to restrict the ledger and the receipts to its outlets (default: the report's copy)")
    parser.add_argument("--hourly-budget", type=int, default=None, help="default: catch_up_packs_per_hour of config/resource_policy.json")
    parser.add_argument("--baseline-first-request-wait-s", type=float, default=None)
    parser.add_argument("--baseline-acquisition-lost-s", type=float, default=None)
    parser.add_argument("--baseline-finalizer-s", type=float, default=None)
    parser.add_argument("--session-e-reader-ok", action="store_true", help="the operator states that Session E's reader ran against a copy")
    parser.add_argument("--json", action="store_true")
    arguments = parser.parse_args(argv)
    runtime = arguments.runtime
    if runtime is None:
        from coprepan import storage_roots

        workstation = storage_roots.workstation_environment()
        runtime = storage_roots.resolve_configured_roles(env={k: v for k, v in workstation.items() if k not in ("COPREPAN_PRESERVATION_ROOT", "COPREPAN_BACKUP_ROOT")})["RUNTIME"]
    budget = arguments.hourly_budget
    if budget is None:
        from coprepan import resource_policy

        budget = resource_policy.load_policy(resource_policy.default_policy_path(REPOSITORY)).catch_up_packs_per_hour
    outlets = None
    if arguments.plan is not None:
        outlets = {o["outlet_id"] for o in json.loads(arguments.plan.read_text(encoding="utf-8")).get("outlets", [])}
    given = {"first_request_wait_seconds": arguments.baseline_first_request_wait_s, "acquisition_lost_seconds": arguments.baseline_acquisition_lost_s,
             "finalizer_seconds": arguments.baseline_finalizer_s}
    result = measure(runtime, arguments.intake, outlets=outlets, baseline={k: v for k, v in given.items() if v is not None}, hourly_budget=budget,
                     session_e_reader_ok=arguments.session_e_reader_ok)
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str) if arguments.json else render(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
