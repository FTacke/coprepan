"""The window record a session writes under the quarter release. Offline: a temporary directory, the tracked release."""
from __future__ import annotations

import importlib.util
import json
import shutil
from datetime import datetime
from pathlib import Path

import pytest

from coprepan import intake
from coprepan.canonical import record_json, sha256_bytes

REPOSITORY = Path(__file__).resolve().parents[1]
RELEASE = "config/intake/releases/2027-Q1.json"
PLAN = "config/intake/plans/q1w1-20270104-72h.json"
START = datetime.fromisoformat("2027-01-04T08:00+01:00")


def tool():
    spec = importlib.util.spec_from_file_location("write_window_record", REPOSITORY / "scripts" / "write_window_record.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plan(outlet: str, **budget) -> dict:
    release = json.loads((REPOSITORY / RELEASE).read_text(encoding="utf-8"))
    return {"intake_id": "q1w1-20270104-72h", "policy_version": release["policy_versions"][0], "outlets": [{"outlet_id": outlet}],
            "budget": {**release["limits"]["per_window"], "ceiling_body_words_per_country": 3_000_000, **budget},
            "quota": {"quarter": "2027-Q1"}}


def checkout(tmp_path: Path, document: dict) -> Path:
    for relative in (RELEASE, PLAN):
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPOSITORY / RELEASE, tmp_path / RELEASE)
    (tmp_path / PLAN).write_bytes(record_json(document))
    (tmp_path / intake.AUTHORIZATION_RECORDS).mkdir(parents=True, exist_ok=True)
    return tmp_path


def test_a_record_under_the_tracked_release_names_it_by_digest(tmp_path):
    work = checkout(tmp_path, plan("uy_fm_gente"))
    path, record = tool().build(work, RELEASE, PLAN, "q1w1-20270104-72h", START)
    assert path == "config/intake/authorizations/2027-01-04_q1w1-20270104-72h.json"
    assert record["source"]["quarter_release"] == {"record": RELEASE, "sha256": sha256_bytes((work / RELEASE).read_bytes())}
    assert record["intake"]["plan_sha256"] == sha256_bytes((work / PLAN).read_bytes())
    assert record["valid_until"] == "2027-01-05"


@pytest.mark.parametrize("document", [plan("xx_not_released"), plan("uy_fm_gente", total_requests=40001)])
def test_a_plan_outside_the_release_is_refused(tmp_path, document):
    with pytest.raises(intake.IntakeStopped):
        tool().build(checkout(tmp_path, document), RELEASE, PLAN, "q1w1-20270104-72h", START)
