"""Regular scientific processing (CPD-0053) and the CORE requalification classes (CPD-0052): eligibility, idempotence, refusals,
escalation, and the precision's classes K1-K7. Synthetic records only; no workspace, no network."""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from coprepan import scientific_processing as SP
from coprepan.validation_holdout import HoldoutRuns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def _scope(**change):
    base = dict(version="scientific-processing/1", status="INACTIVE", fetched_from="2026-12-04T00:00:00Z", allow_runs=frozenset(),
                max_documents=500, threads=2, max_attempts=3, respect_pause=False, respect_quiet=False)
    return SP.Scope(**{**base, **change})


def _record(fid, run="acq1-20261204T150000000000Z-aaaaaaaaaaaa", at="2026-12-04T15:10:00Z", status=200, kind="item"):
    return {"fetch_id": fid, "run_id": run, "fetch_kind": kind, "outcome": "FETCHED", "fetch_started_at": at, "outlet_id": "uy_x",
            "response": {"status": status}}


def _holdout():
    register = HoldoutRuns({"acq1-20261128T171316359582Z-52bb5dcb0ce4"})
    register.protected_from = datetime(2026, 11, 28, 11, tzinfo=timezone.utc)
    return register


def test_the_scope_in_the_repository_is_inactive_and_regular_processing_refuses():
    scope = SP.load_scope()
    assert scope.status == "INACTIVE" and scope.fetched_from >= "2026-12-04"
    with pytest.raises(SP.ScopeInactive):
        SP.run(None, scope, store_root=Path("unused"), regular=True)
    with pytest.raises(ValueError):
        SP.run(None, scope, store_root=Path("unused"), regular=False, only=None)


def test_only_new_safely_stored_items_outside_the_holdout_are_eligible():
    old, canary, listed = "ft1:old", "ft1:canary", "ft1:listed"
    records = [_record(old, run="acq1-20261110T090000000000Z-bbbbbbbbbbbb", at="2026-11-10T09:00:00Z"), _record(canary),
               _record(listed, run="acq1-20261128T171316359582Z-52bb5dcb0ce4"), _record("ft1:pending"), _record("ft1:404", status=404),
               _record("ft1:listing", kind="channel")]
    preserved = {f: "RAW_PRESERVED" for f in (old, canary, listed, "ft1:404", "ft1:listing")} | {"ft1:pending": "PRESERVATION_PENDING"}
    assert SP.eligible(records, preserved, _scope(), _holdout()) == []                           # the canary run is protected by start time
    allowed = _scope(allow_runs=frozenset({"acq1-20261204T150000000000Z-aaaaaaaaaaaa", "acq1-20261128T171316359582Z-52bb5dcb0ce4"}))
    assert [r["fetch_id"] for r in SP.eligible(records, preserved, allowed, _holdout())] == [canary]   # a listed holdout run never


def test_a_terminal_row_makes_a_document_done_and_failures_escalate_after_the_limit():
    rows = [{"fetch_id": "a", "scope_version": "v1", "state": "DONE_ANNOTATED"},
            {"fetch_id": "b", "scope_version": "v1", "state": "FAILED"}, {"fetch_id": "b", "scope_version": "v1", "state": "FAILED"},
            {"fetch_id": "c", "scope_version": "v0", "state": "DONE_ANNOTATED"}]
    state = SP.last_state(rows, "v1")
    assert state["a"]["state"] in SP.TERMINAL and state["b"]["failures"] == 2 and "c" not in state
    assert SP.ESCALATED in SP.TERMINAL and SP.FAILED not in SP.TERMINAL


@pytest.mark.parametrize("reference,four,five,expected", [
    ("no", "ACCEPT", "REJECT", "K1_corrected_rejected"), ("no", "ACCEPT", "UNSURE", "K2_corrected_withheld"),
    ("unsure", "ACCEPT", "UNSURE", "K3_unsure_stays_out"), ("unsure", "ACCEPT", "REJECT", "K3_unsure_stays_out"),
    ("yes", "ACCEPT", "REJECT", "K4_new_false_reject"), ("yes", "ACCEPT", "UNSURE", "K5_correct_accept_withheld"),
    ("no", "ACCEPT", "ACCEPT", "K6_unchanged_accept"), ("yes", "REJECT", "REJECT", "K7_unchanged_reject")])
def test_the_precision_classes(reference, four, five, expected):
    import core_requalification as CR
    assert CR.classify(reference, four, five) == expected


def test_unsure_moves_are_no_correction_under_the_precised_rule():
    import core_requalification as CR
    rows = [{"class": "K3_unsure_stays_out", "reference": "unsure", "core_4": "ACCEPT", "core_5": "UNSURE", "body_words": 300,
             "outlet_id": "a", "country_id": "x", "reasons_5": []},
            {"class": "K5_correct_accept_withheld", "reference": "yes", "core_4": "ACCEPT", "core_5": "UNSURE", "body_words": 500,
             "outlet_id": "a", "country_id": "x", "reasons_5": []}]
    result = CR.summarize(rows)
    assert result["frozen_rule"]["corrections"] == 1 and result["precised_rule"]["corrections_K1_K2"] == 0
    assert result["precised_rule"]["cost_K5"] == 1 and result["recommendation"] == "not recommended on this evidence"
    assert result["outlets_losing_all_positive_core"] == ["a"] and result["body_population"]["in_positive_core_5"] == 0
