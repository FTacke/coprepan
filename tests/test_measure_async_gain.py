"""``scripts/measure_async_gain.py``, offline, on synthetic intake records: the per-cycle waits, the maximum wait without cycle 1, who made the
promotions, the worker's promotion seconds, the backlog at the end, the finalizer's stage seconds, and the six acceptance criteria of
``docs/intake/preservation_async_design_2026-12-19.md`` section 9 as PASS / FAIL / NOT_MEASURABLE.

The workspace is built from the real writers (the real ledger and its hash chain, the real chained request log, the real receipt schema of the
worker); what the records do not hold is NOT_MEASURABLE, never zero. Nothing here is a production measurement.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from coprepan import core_pipeline, http_acquisition, pack, preservation_worker as W
from coprepan.jsonl import append_chained

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("measure_async_gain_under_test", REPO / "scripts" / "measure_async_gain.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

START = datetime(2026, 12, 20, 6, 0, tzinfo=timezone.utc)
OUTLET, OTHER = "es_alpha", "es_beta"
INTAKE = "in8-test"


def instant(at):
    return at.strftime("%Y-%m-%dT%H:%M:%SZ")


def pack_of(day, sequence, outlet=OUTLET):
    return pack.pack_id(outlet, day, sequence)


def build(tmp_path, *, waits=(5, 40, 90), pre_cycle=(10.0, 30.0, 44.0), worker_packs=2, controller_packs=0, other_outlet_controller_packs=0, pending=0,
          derive_backlog=(), stage_seconds=None, receipt=True, diagnosis="PASS", missing_verified_by=False, log=True, ledger=True, receipts_seconds=(11.0, 13.0)):
    runtime = tmp_path / "runtime"
    state_dir = runtime / "intake" / INTAKE
    (state_dir / "report").mkdir(parents=True)
    run_ids = [f"run{k}" for k in range(1, len(waits) + 1)]
    state = {"schema": "x", "intake_id": INTAKE, "controller": "intake-controller/6", "status": "COMPLETED", "started_at_utc": instant(START),
             "cycle": len(waits), "run_ids": run_ids, "pre_cycle_seconds": {str(k): v for k, v in enumerate(pre_cycle, start=1)},
             "worker_pass": {"route": "worker", "backlog": pending, "inline": None}, "derive_backlog": list(derive_backlog)}
    (state_dir / "state.json").write_text(json.dumps(state), encoding="utf-8")
    (state_dir / "report" / "plan.json").write_text(json.dumps({"outlets": [{"outlet_id": OUTLET}]}), encoding="utf-8")
    if receipt:
        stages = stage_seconds if stage_seconds is not None else {"records_and_ledger": 120.0, "bodies_read_back": 400.0, "recovery_diagnosis": 900.0, "budget_accounting": 30.0}
        doc = {"finalized_at_utc": instant(START + timedelta(hours=26)), "stage_seconds": stages,
               "verification": {"status": "PASS", "checks": [{"check": "recovery_diagnosis", "status": diagnosis}]}}
        (state_dir / "receipt.json").write_text(json.dumps(doc), encoding="utf-8")
    cycle_start = START
    for k, (run_id, wait) in enumerate(zip(run_ids, waits), start=1):
        cycle_start = START + timedelta(hours=k)
        (runtime / "runs" / run_id).mkdir(parents=True)
        (runtime / "runs" / run_id / "run.json").write_text(json.dumps({"started_at": instant(cycle_start)}), encoding="utf-8")
        if log:
            path = http_acquisition.request_log_path(core_pipeline.Workspace(runtime))
            path.parent.mkdir(parents=True, exist_ok=True)
            for n, extra in enumerate((wait + 60, wait)):                       # the first request is the earliest planned one, not the first row
                append_chained(path, http_acquisition.REQUEST_LOG_SCHEMA, {"event": "PLANNED", "request_id": f"{run_id}-{n}", "run_id": run_id,
                                                                            "planned_at": instant(cycle_start + timedelta(seconds=extra))})
    if ledger:
        book = core_pipeline.Workspace(runtime).ledger()
        at = START + timedelta(hours=1)

        def preserve(fetch_id, pack_id, *, by_worker, verified=True):
            for state_name in ("DISCOVERED", "FETCH_PLANNED", "FETCHED", "RAW_VERIFIED"):
                book.transition(fetch_id, state_name, at=at)
            book.transition(fetch_id, "PRESERVATION_PENDING", at=at, details={"pack_id": pack_id})
            if pack_id is not None and by_worker is not None:
                details = {"pack_id": pack_id, "master": "m"}
                if by_worker:
                    details["applied_from_receipt"] = "a" * 64
                    if verified and not missing_verified_by:
                        details["verified_by"] = W.WORKER_VERSION
                book.transition(fetch_id, "RAW_PRESERVED", at=at + timedelta(minutes=5), details=details)

        for n in range(worker_packs):
            preserve(f"f-w{n}", pack_of("20261220", n), by_worker=True)
        for n in range(controller_packs):
            preserve(f"f-c{n}", pack_of("20261220", 100 + n), by_worker=False)
        for n in range(other_outlet_controller_packs):                          # not the intake's outlet: must not be counted against it
            preserve(f"f-o{n}", pack_of("20261220", n, OTHER), by_worker=False)
        for n in range(pending):
            preserve(f"f-p{n}", pack_of("20261220", 200 + n), by_worker=None)
    applied = runtime / "work" / "preservation_worker" / "applied"
    applied.mkdir(parents=True)
    for n, seconds in enumerate(receipts_seconds):
        name = pack_of("20261220", n)
        doc = {"schema": W.RECEIPT_SCHEMA, "pack_id": name, "verified_at": instant(START + timedelta(hours=1, minutes=n)),
               "seconds": {"promote": seconds - 4, "reread": 4.0}}
        (applied / f"{name}.json").write_text(json.dumps(doc), encoding="utf-8")
    (applied / f"{pack_of('20261220', 0)}.inbox.json").write_text(json.dumps({"schema": W.HANDOVER_SCHEMA, "pack_id": "x"}), encoding="utf-8")
    return runtime


def verdicts(result):
    return {c["n"]: c["verdict"] for c in result["criteria"]}


def run(runtime, **kwargs):
    return M.measure(runtime, INTAKE, hourly_budget=kwargs.pop("hourly_budget", 200), **kwargs)


def test_a_good_intake_passes_every_criterion_it_can_show_and_the_session_e_reader_stays_not_measurable(tmp_path):
    result = run(build(tmp_path))
    figures = result["figures"]
    assert figures["wait_before_first_request_by_cycle"] == {1: 5.0, 2: 40.0, 3: 90.0}            # the earliest request of the run, not the first row
    assert figures["pre_cycle_seconds_by_cycle"] == {1: 10.0, 2: 30.0, 3: 44.0}
    assert figures["max_wait_excluding_cycle_1_seconds"] == 90.0 and figures["acquisition_seconds_lost"] == 0.0
    assert figures["controller_promotion_transitions"] == 0 and figures["worker_applied_transitions"] == 2
    assert figures["worker_promotion_seconds"] == {"packs": 2, "total_seconds": 24.0, "median_seconds": 12.0, "max_seconds": 13.0}
    assert figures["backlog_at_end"] == 0 and figures["finalizer_stage_total_seconds"] == 1450.0
    assert verdicts(result) == {"1": M.PASS, "2": M.PASS, "3": M.PASS, "4": M.PASS, "5": M.PASS, "6": M.NOT_MEASURABLE}
    assert M.render(result).count("PASS") >= 5 and "NOT_MEASURABLE" in M.render(result)


def test_the_cycle_one_wait_is_excluded_and_a_long_wait_in_a_later_cycle_fails_the_first_criterion_and_counts_as_lost_acquisition(tmp_path):
    result = run(build(tmp_path, waits=(4000, 40, 5874, 300)))
    figures = result["figures"]
    assert figures["max_wait_excluding_cycle_1_seconds"] == 5874.0 and figures["acquisition_seconds_lost"] == 6174.0       # 5,874 + 300, both above 120 s
    assert verdicts(result)["1"] == M.FAIL
    assert run(build(tmp_path / "again", waits=(4000, 40, 100))) ["criteria"][0]["verdict"] == M.PASS                       # only cycle 1 was long: allowed
    row = next(r for r in result["comparison"] if r["measure"].startswith("longest wait"))
    assert row["baseline"] == 5874.0 and "in7 receipt" in row["baseline_label"] and row["now"] == 5874.0


def test_a_promotion_by_the_controller_fails_the_second_and_fifth_criteria_but_only_for_the_intakes_own_outlets(tmp_path):
    result = run(build(tmp_path, controller_packs=1, other_outlet_controller_packs=3))
    assert result["figures"]["controller_promotion_transitions"] == 1 and len(result["figures"]["controller_promoted_packs"]) == 1
    assert verdicts(result)["2"] == M.FAIL and verdicts(result)["5"] == M.FAIL
    assert verdicts(run(build(tmp_path / "other", other_outlet_controller_packs=3)))["2"] == M.PASS                         # the other outlet is not this intake's


def test_a_worker_transition_without_verified_by_or_a_diagnosis_that_is_not_clean_fails_the_fifth_criterion(tmp_path):
    assert verdicts(run(build(tmp_path, missing_verified_by=True)))["5"] == M.FAIL
    assert verdicts(run(build(tmp_path / "d", diagnosis="FAIL")))["5"] == M.FAIL


def test_the_backlog_must_be_below_one_hourly_budget_and_the_derive_backlog_empty(tmp_path):
    assert verdicts(run(build(tmp_path, pending=3), hourly_budget=3))["4"] == M.FAIL                                         # 3 pending is not below 3
    assert verdicts(run(build(tmp_path / "b", pending=3), hourly_budget=4))["4"] == M.PASS
    assert verdicts(run(build(tmp_path / "c", derive_backlog=["p"])))["4"] == M.FAIL
    assert run(build(tmp_path / "e", pending=3))["figures"]["backlog_at_end"] == 3 and verdicts(run(build(tmp_path / "f"), hourly_budget=None))["4"] == M.NOT_MEASURABLE


def test_a_finalizer_receipt_without_the_stages_is_a_fail_and_without_a_receipt_not_measurable(tmp_path):
    assert verdicts(run(build(tmp_path, stage_seconds={"records_and_ledger": 5.0})))["3"] == M.FAIL
    unfinished = run(build(tmp_path / "u", receipt=False))
    assert verdicts(unfinished)["3"] == M.NOT_MEASURABLE and verdicts(unfinished)["5"] == M.NOT_MEASURABLE
    assert unfinished["figures"]["finalizer_stage_total_seconds"] is None
    assert next(r for r in unfinished["comparison"] if r["measure"].startswith("finalizer"))["now"] is None                  # never a number that was not measured


def test_without_the_request_log_the_controllers_own_pre_cycle_seconds_are_the_labelled_lower_bound_and_without_the_ledger_nothing_is_invented(tmp_path):
    result = run(build(tmp_path, log=False, ledger=False))
    assert result["figures"]["wait_before_first_request_by_cycle"] is None and "request log" in result["figures"]["wait_source"]
    first = result["criteria"][0]
    assert first["verdict"] == M.PASS and "only pre_cycle_seconds is available" in first["detail"]
    assert verdicts(result)["2"] == M.NOT_MEASURABLE and verdicts(result)["4"] == M.NOT_MEASURABLE and verdicts(result)["5"] == M.NOT_MEASURABLE
    assert result["figures"]["controller_promotion_transitions"] is None and result["figures"]["backlog_at_end"] is None
    one_cycle = run(build(tmp_path / "one", waits=(5,), pre_cycle=(10.0,), log=False))
    assert verdicts(one_cycle)["1"] == M.NOT_MEASURABLE


def test_baselines_are_labelled_and_can_be_replaced_and_the_operators_statement_about_the_reader_is_kept_apart(tmp_path):
    runtime = build(tmp_path)
    result = run(runtime, baseline={"first_request_wait_seconds": 1000.0, "finalizer_seconds": 7200.0}, session_e_reader_ok=True)
    rows = {r["measure"].split(",")[0]: r for r in result["comparison"]}
    assert rows["longest wait before a first request (s)"]["baseline"] == 1000.0 and rows["finalizer"]["baseline"] == 7200.0
    assert M.BASELINE["first_request_wait_seconds"] == 5874.0 and M.BASELINE["acquisition_lost_seconds"] == 15708.0 and M.BASELINE["finalizer_seconds"] == 10800.0
    assert "approximate" in M.BASELINE_LABEL["finalizer_seconds"] and "measured, in7 receipt" in M.BASELINE_LABEL["first_request_wait_seconds"]
    assert verdicts(result)["6"] == M.PASS and "stated by the operator" in result["criteria"][-1]["detail"]


def test_a_missing_intake_is_said_not_measured_and_the_command_prints_a_table_and_writes_nothing(tmp_path, capsys):
    assert "no readable state.json" in M.measure(tmp_path / "nowhere", INTAKE)["error"]
    runtime = build(tmp_path)
    before = sorted((str(p.relative_to(runtime)), p.stat().st_size) for p in runtime.rglob("*"))
    assert M.main(["--intake", INTAKE, "--runtime", str(runtime), "--hourly-budget", "200"]) == 0
    printed = capsys.readouterr().out
    assert "acceptance criteria" in printed and "in7 receipt" in printed and "6. NOT_MEASURABLE" in printed
    assert M.main(["--intake", INTAKE, "--runtime", str(runtime), "--hourly-budget", "200", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["intake_id"] == INTAKE
    assert sorted((str(p.relative_to(runtime)), p.stat().st_size) for p in runtime.rglob("*")) == before                      # read-only
