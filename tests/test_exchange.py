"""exchange/v1 (CPD-0059): units are whole, write-once and checkable against their packs; the stock is read newest-valid-first and
a missing, old or broken one says so."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from coprepan import exchange as X
from coprepan.canonical import sha256_bytes

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)


def a_unit(**changes):
    item = {"fetch_id": "ft1:" + "a" * 64, "pack_id": "pk1-aa_one-20261214-000", "outlet_id": "aa_one",
            "requested_url": "https://one.example/a", "fetch_started_at": "2026-12-14T11:00:00Z", "status": 200,
            "candidate_id": "cd1:x", "feed_published": ["2026-12-14T09:00:00Z"], "selection": {"tier": "new", "class": "CURRENT"}}
    unit = {"schema": X.UNIT_SCHEMA, "intake_id": "in5-test", "run_id": "acq1-20261214T110000000000Z-abc", "authorization_id": "DIA-x",
            "plan_sha256": "b" * 64, "closed_at": "2026-12-14T12:00:00Z", "quarter_scope": {"rule": "quarter-scope/1", "at": "2026-12-14T11:00:00Z"},
            "holdout": False, "verification": {"status": "PASS", "method": X.VERIFICATION_METHOD}, "backup_state": "NOT_YET",
            "counts": {"item_fetches": 1, "items_2xx": 1, "raw_preserved": 1},
            "packs": [{"pack_id": "pk1-aa_one-20261214-000", "sha256": sha256_bytes(b"pack"), "bytes": 4}], "items": [item]}
    unit.update(changes)
    return unit


def test_a_unit_is_published_once_and_read_back(tmp_path):
    path = X.write_unit(tmp_path, a_unit())
    assert path == tmp_path / "intake" / "in5-test" / "units" / "acq1-20261214T110000000000Z-abc.json"
    assert X.read_unit(path)["items"][0]["status"] == 200 and X.unit_files(tmp_path, "in5-test") == [path]
    with pytest.raises(FileExistsError):
        X.write_unit(tmp_path, a_unit())
    assert X.read_unit(path)["closed_at"] == "2026-12-14T12:00:00Z"


@pytest.mark.parametrize("change", [
    {"holdout": True}, {"verification": {"status": "FAIL"}}, {"packs": []}, {"counts": {"item_fetches": 1, "items_2xx": 1, "raw_preserved": 0}},
    {"extra": 1}])
def test_a_unit_that_is_not_complete_is_refused(tmp_path, change):
    with pytest.raises(X.ExchangeError):
        X.write_unit(tmp_path, a_unit(**change))
    assert X.unit_files(tmp_path, "in5-test") == []


def test_a_reader_sees_a_pack_that_is_not_the_one_named(tmp_path):
    unit = a_unit()
    (tmp_path / "pk1-aa_one-20261214-000.warc.gz").write_bytes(b"pack")
    assert X.pack_mismatches(unit, tmp_path) == []
    (tmp_path / "pk1-aa_one-20261214-000.warc.gz").write_bytes(b"pacK")
    assert "differ" in X.pack_mismatches(unit, tmp_path)[0]


def a_stock(generated=NOW, **changes):
    doc = {"schema": X.STOCK_SCHEMA, "quarter": "2026-Q4", "counting_rule": "crosscorpus-body-words/test", "generated_at": generated.isoformat(),
           "data_as_of": generated.isoformat(),
           "rows": [{"country_id": "aa", "outlet_id": "aa_one", "month": "2026-12", "body_words": 1200, "documents": 3}],
           "outlets": [{"outlet_id": "aa_one", "pending_documents": 2, "expected_additional_body_words": 800,
                        "yield_body_words_per_fetched_document": 400.0}],
           "runs_accounted": ["acq1-x"]}
    doc.update(changes)
    return doc


def put(tmp_path, name, doc):
    directory = X.stock_directory(tmp_path)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(doc if isinstance(doc, str) else json.dumps(doc), encoding="utf-8")


def test_the_newest_valid_stock_of_the_quarter_is_read_and_its_age_is_said(tmp_path):
    assert X.read_latest_stock(tmp_path, "2026-Q4", now=NOW)[1] == X.MISSING
    put(tmp_path, "20261214T100000Z.json", a_stock(NOW - timedelta(hours=2)))
    put(tmp_path, "20261214T110000Z.json", "{ broken")
    stock, status, detail = X.read_latest_stock(tmp_path, "2026-Q4", now=NOW)
    assert status == X.FRESH and stock.name == "20261214T100000Z.json" and "20261214T110000Z" in detail
    assert stock.words[("aa", "aa_one", "2026-12")] == 1200 and stock.outlets["aa_one"].yield_per_fetched_document == 400.0
    assert X.read_latest_stock(tmp_path, "2026-Q4", now=NOW + timedelta(hours=20))[1] == X.STALE
    assert X.read_latest_stock(tmp_path, "2027-Q1", now=NOW)[:2] == (None, X.INVALID)


@pytest.mark.parametrize("change", [
    {"rows": [{"country_id": "aa", "outlet_id": "aa_one", "month": "December", "body_words": 1, "documents": 1}]},
    {"rows": [{"country_id": "aa", "outlet_id": "aa_one", "month": "2026-12", "body_words": -1, "documents": 1}]},
    {"quarter": "Q4"}, {"counting_rule": ""}, {"generated_at": "2026-12-14T10:00:00"}])
def test_an_inconsistent_stock_is_not_used(tmp_path, change):
    put(tmp_path, "20261214T100000Z.json", a_stock(**change))
    assert X.read_latest_stock(tmp_path, "2026-Q4", now=NOW)[:2] == (None, X.INVALID)
