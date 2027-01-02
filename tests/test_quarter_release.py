"""The quarter release: what a window record that names one has to stay inside. No network, no storage root."""
from __future__ import annotations

import copy
import json
from datetime import date
from pathlib import Path

import pytest

from coprepan import intake, intake_schedule, quarter_release
from coprepan.canonical import sha256_bytes

PER_WINDOW = {"duration_seconds": 259200, "item_requests_per_outlet": 720, "item_requests_per_outlet_hour": 360,
              "item_requests_per_origin": 800, "total_requests": 40000, "requests_per_window": 20000,
              "transport_requests_per_outlet": 900, "transport_requests_per_origin": 1000}
TODAY = date(2027, 1, 11)
RELEASE_PATH = "config/intake/releases/2027-Q1.json"


def release(**limits):
    return {"schema": quarter_release.SCHEMA, "release_id": "QR-2027-Q1-1", "issued_by": "operator", "issued_on": "2027-01-02",
            "issued_to": "agent", "quarter": "2027-Q1", "valid_from": "2027-01-04", "valid_until": "2027-03-31",
            "policy_versions": ["canary/x"], "source": {"commission": "the operator's release, quoted"},
            "limits": {"windows_max": 3, "total_requests_quarter": 100000, "per_window": dict(PER_WINDOW), **limits},
            "outlets": ["uy_a", "ni_b"], "conditions": []}


def window(intake_id="q1w2", reference=True, **ceilings):
    source = {"commission": "window under the release"}
    if reference:
        source["quarter_release"] = {"record": RELEASE_PATH, "sha256": "0" * 64}
    return {"schema": intake.AUTHORIZATION_SCHEMA, "kind": intake.MODE_DELEGATED_INTAKE, "authorization_id": "DIA-" + intake_id,
            "issued_on": "2027-01-11", "issued_by": "operator", "issued_to": "agent", "valid_until": "2027-01-14",
            "policy_versions": ["canary/x"], "source": source, "conditions": [],
            "intake": {"intake_id": intake_id, "plan": f"config/intake/plans/{intake_id}.json", "plan_sha256": "0" * 64,
                       "ceilings": {**PER_WINDOW, **ceilings}, "excluded_outlets": []}}


QUOTA = {"budget": {"ceiling_body_words_per_country": 3_000_000}, "quota": {"quarter": "2027-Q1"}}
PLAN = {"outlets": [{"outlet_id": "uy_a"}], **QUOTA}


def check(release_=None, record=None, plan=PLAN, others=(), today=TODAY):
    quarter_release.check_window(release_ or release(), record or window(), plan, other_records=list(others), today=today)


def refused(match, **kwargs):
    with pytest.raises(intake.IntakeStopped, match=match):
        check(**kwargs)


def test_a_window_inside_the_release_passes():
    check()
    check(others=[window("q1w1")])


@pytest.mark.parametrize("label, first, last", [("2027-Q1", date(2027, 1, 1), date(2027, 3, 31)),
                                                ("2027-Q4", date(2027, 10, 1), date(2027, 12, 31))])
def test_the_days_of_a_quarter(label, first, last):
    assert quarter_release.quarter_days(label) == (first, last)


@pytest.mark.parametrize("change", [{"valid_from": "2026-12-31"}, {"valid_until": "2027-04-01"}, {"quarter": "2027-1"},
                                    {"outlets": []}, {"outlets": ["uy_a", "uy_a"]}, {"issued_by": "NOT_ISSUED"},
                                    {"source": {"commission": "NOT_ISSUED"}}, {"extra": 1}])
def test_a_malformed_release_is_refused(change):
    with pytest.raises(intake.IntakeStopped):
        quarter_release.validate_release({**release(), **change})


def test_every_limit_of_the_release_holds():
    refused("outlets the release does not", plan={"outlets": [{"outlet_id": "uy_a"}, {"outlet_id": "cu_c"}]})
    refused("ceiling per window: total_requests", record=window(total_requests=40001))
    refused("ceiling per window: requests_per_window", record=window(requests_per_window=20001))
    refused("allows 3 windows", others=[window("q1w1", total_requests=1), window("q1w3", total_requests=1),
                                        window("q1w4", total_requests=1)])
    refused("releases 100000 for the quarter", others=[window("q1w1"), window("q1w3")])
    refused("names the same intake", others=[window("q1w2")])
    refused("valid from", today=date(2027, 1, 3))
    refused("past the end", release_={**release(), "valid_until": "2027-01-12"})
    refused("not issued by", record={**window(), "issued_by": "someone else"})
    refused("policy version", record={**window(), "policy_versions": ["canary/y"]})
    short = window()
    del short["intake"]["ceilings"]["requests_per_window"], short["intake"]["ceilings"]["transport_requests_per_outlet"]
    del short["intake"]["ceilings"]["transport_requests_per_origin"]
    refused("states every ceiling", record=short)


def _checkout(tmp_path, release_record, records):
    (tmp_path / "config/intake/releases").mkdir(parents=True)
    (tmp_path / "config/intake/authorizations").mkdir(parents=True)
    payload = json.dumps(release_record).encode("utf-8")
    (tmp_path / RELEASE_PATH).write_bytes(payload)
    for record in records:
        record = copy.deepcopy(record)
        if "quarter_release" in record["source"]:
            record["source"]["quarter_release"]["sha256"] = sha256_bytes(payload)
        (tmp_path / f"config/intake/authorizations/{record['intake']['intake_id']}.json").write_text(json.dumps(record), encoding="utf-8")
    return sha256_bytes(payload)


def _run(commits):
    return lambda *command, capture=False: "\n".join("abc" for _ in range(commits))


def test_the_gate_reads_the_release_and_the_other_windows_from_the_checkout(tmp_path):
    digest = _checkout(tmp_path, release(total_requests_quarter=60000), [window("q1w1"), window("own", reference=False)])
    record = window()
    record["source"]["quarter_release"]["sha256"] = digest
    arguments = (tmp_path, record, "config/intake/authorizations/q1w2.json", PLAN, TODAY)
    with pytest.raises(intake.IntakeStopped, match="releases 60000"):
        quarter_release.check_record_in_checkout(_run(1), *arguments)


def test_a_release_changed_after_it_was_written_is_refused(tmp_path):
    digest = _checkout(tmp_path, release(), [])
    record = window()
    record["source"]["quarter_release"]["sha256"] = digest
    arguments = (tmp_path, record, "config/intake/authorizations/q1w2.json", PLAN, TODAY)
    assert quarter_release.check_record_in_checkout(_run(1), *arguments)["release_id"] == "QR-2027-Q1-1"
    with pytest.raises(intake.IntakeStopped, match="written once"):
        quarter_release.check_record_in_checkout(_run(2), *arguments)
    record["source"]["quarter_release"]["sha256"] = "1" * 64
    with pytest.raises(intake.IntakeStopped, match="digest"):
        quarter_release.check_record_in_checkout(_run(1), *arguments)


def test_a_record_without_a_release_is_judged_as_before(tmp_path):
    record = window(reference=False)
    assert quarter_release.check_record_in_checkout(_run(0), tmp_path, record, "x.json", PLAN, TODAY) is None


@pytest.mark.parametrize("reference", [{"record": "config/intake/plans/x.json", "sha256": "0"}, {"record": RELEASE_PATH},
                                       {"record": "config/intake/releases/../x.json", "sha256": "0"}])
def test_a_reference_outside_the_release_records_is_refused(reference):
    record = window()
    record["source"]["quarter_release"] = reference
    with pytest.raises(intake.IntakeStopped):
        quarter_release.release_reference(record)


def test_a_plan_of_a_quarter_with_a_ceiling_cannot_run_unthrottled():
    bare = {"outlets": PLAN["outlets"]}
    for plan in (bare,
                 {**PLAN, "budget": {"ceiling_body_words_per_country": 3_000_001}},
                 {**PLAN, "budget": {}},
                 {**PLAN, "quota": {"quarter": "2027-Q2"}}):
        refused("carries its quota block", plan=plan)


def test_the_release_of_2027_q1_is_the_one_the_schedule_names_and_covers_the_collection_set():
    repository = Path(__file__).resolve().parents[1]
    schedule = json.loads((repository / "config" / "intake" / "schedules" / "2027-Q1.json").read_text(encoding="utf-8"))
    release_bytes = (repository / schedule["release"]["record"]).read_bytes()
    assert sha256_bytes(release_bytes) == schedule["release"]["sha256"]
    tracked = json.loads(release_bytes)
    assert intake_schedule.release_refusal(tracked, quarter="2027-Q1", day=date(2027, 1, 8)) is None
    chosen = json.loads((repository / schedule["collection_set"]).read_text(encoding="utf-8"))
    assert {entry["outlet_id"] for entry in chosen["add"]} <= set(tracked["outlets"])
