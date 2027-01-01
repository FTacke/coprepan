"""The Observatory export (docs/architecture/OBSERVATORY_EXPORT_CONTRACT.md) on a synthetic workspace: everything but the CSD composition,
which needs pyarrow/duckdb (``test_observatory_export_csd.py``). Everything is written below ``tmp_path``; no scheduled task is touched.
"""

import ast
import hashlib
import importlib.util
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pytest

from coprepan import observatory_export as E
from coprepan import exchange, storage_roots
from coprepan.exclusive import exclusive

REPO = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 22, 15, 0, tzinfo=timezone.utc)
RELEASE = "synthetic-csd-2026-12-17.001"


def script():
    spec = importlib.util.spec_from_file_location("observatory_export_script", REPO / "scripts" / "observatory_export.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def put(path: Path, doc) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def snapshot(root: Path, name: str, words: dict, *, quarter="2026-Q4", month="2026-12"):
    """``words``: {(country, outlet): (body words, documents)}."""
    rows = [{"country_id": c, "outlet_id": o, "month": month, "body_words": w, "documents": n} for (c, o), (w, n) in sorted(words.items())]
    countries = {}
    for r in rows:
        entry = countries.setdefault(r["country_id"], {"country_id": r["country_id"], "body_words": 0, "documents": 0})
        entry["body_words"] += r["body_words"]
        entry["documents"] += r["documents"]
    return put(root / "scientific" / "stock" / "history" / name, {
        "quarter": quarter, "target_body_words_per_country": 1000, "counting_rule": "rule/1", "rows": rows, "countries": list(countries.values()),
        "generated_at": "2026-12-22T14:00:00Z", "valid_until": "2026-12-23T02:00:00Z", "data_as_of": "2026-12-22T13:00:00Z", "pending": {"documents": 0},
        "text_reuse": {"groups": 0}, "completeness": {"backlog": 4}, "beside_the_stock": {"states": {"DONE_ANNOTATED": 3}, "core_decisions": {"ACCEPT": 3}}})


def unit(intake: str, run: str, items: int, *, local=0):
    pack = {"pack_id": "pk1-ar_clarin-20261220-000", "sha256": "a" * 64, "bytes": 1}
    doc = {"schema": "coprepan-acquisition-unit/v1", "intake_id": intake, "run_id": run, "authorization_id": "D", "plan_sha256": "b" * 64,
           "closed_at": "2026-12-20T12:00:00Z", "quarter_scope": {}, "holdout": False, "backup_state": "NOT_YET", "verification": {"status": "PASS"},
           "counts": {"item_fetches": items, "items_2xx": items, "raw_preserved": items}, "packs": [pack],
           "items": [{"candidate_id": "c", "feed_published": [], "fetch_id": f"{run}-{n}", "fetch_started_at": "2026-12-20T11:00:00Z", "outlet_id": "ar_clarin",
                      "pack_id": pack["pack_id"], "requested_url": "https://example.org/a", "selection": {}, "status": 200} for n in range(items)]}
    if local:
        del doc["backup_state"]
        doc.update(schema=exchange.LOCAL_UNIT_SCHEMA, raw_basis="LOCAL_VERIFIED", verification={"status": "LOCAL_VERIFIED", "method": "m"},
                   packs=[{**pack, "raw_basis": "LOCAL_VERIFIED"}], counts={**doc["counts"], "raw_preserved": items - local, "local_verified": local})
    return doc


def state(root: Path, intake: str, **changes):
    doc = {"intake_id": intake, "controller": "intake-controller/6", "status": "COMPLETED", "cycle": 2, "started_at_utc": "2026-12-20T10:00:00Z",
           "deadline_at_utc": "2026-12-20T14:00:00Z", "requests_total": 10, "errors": [], "holds": {}, "adaptive": {"unpublished": {}},
           "finalized": {"at": "2026-12-20T15:00:00Z", "outcome": "COMPLETED", "verification": "PASS"},
           "baseline": {"plan": "config/intake/plans/plan.json"}, **changes}
    return put(root / "intake" / intake / "state.json", doc)


@pytest.fixture
def world(tmp_path):
    """A runtime workspace, a checkout with the tracked configuration, a BACKUP root and the CSD copies beside it."""
    runtime, checkout, holding = tmp_path / "ws", tmp_path / "checkout", tmp_path / "holding"
    for name in ("outlet_registry.json", "acquisition_policy.json", "resource_policy.json", "crosscorpus/contract_pins.json", "monitoring/source_holds.json"):
        target = checkout / "config" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / "config" / name, target)
    put(checkout / "config" / "intake" / "plans" / "plan.json", {"budget": {"total_requests": 500}})
    snapshot(runtime, "20261221T100000Z.json", {("ar", "ar_clarin"): (100, 1)})
    snapshot(runtime, "20261221T200000Z.json", {("ar", "ar_clarin"): (300, 2)})
    snapshot(runtime, "20261222T140000Z.json", {("ar", "ar_clarin"): (900, 3), ("ar", "ar_infobae"): (300, 1), ("bo", "bo_el_deber"): (50, 1)})
    put(runtime / "scientific" / "attention.json", {"escalated": 1, "needs_a_person": True, "escalated_fetch_ids": ["ft1:x"]})
    tick = {"at": "2026-12-22T14:49:00Z", "state": "RAN", "processed": 0, "backlog_before": 4, "units": {"admitted": 2, "refused": []}}
    (runtime / "scientific" / "ticks.jsonl").write_text(json.dumps(tick) + '\n{"at": "torn', encoding="utf-8")
    state(runtime, "in-a")
    put(runtime / "intake" / "in-a" / "receipt.json", {
        "requests": {"item": 7, "total": 10}, "item_pages_2xx": 6, "runs": 2, "outlets_with_item_pages": 1,
        "holds_that_arose": {"https://example.org": "rate_limited", "https://example.org/feed/": "forbidden", "ar_clarin": "an origin of the outlet is held"},
        "verification": {"status": "FAIL", "checks": [{"check": "fixity", "status": "FAIL"}, {"check": "open", "status": "PASS"}]}})
    put(runtime / "intake" / "in-a" / "units" / "run-1.json", unit("in-a", "run-1", 3))
    put(runtime / "csd" / "status" / "csd_cycle_status.json", {"at": "2026-12-22T14:42:00Z", "outcome": "OK", "state": "w-20261222T144202", "consecutive_failures": 0,
                                                               "blocker": None, "seconds": 3.0, "steps": {"verify": {"ok": True, "outcome": "PASS"}}})
    for name, kind, documents in (("w-20261222T144202", "working_state", 4), (RELEASE, "release", 2), ("base-1", "working_state", 2)):
        put(runtime / "csd" / "store" / "releases" / name / "CSD_RELEASE.json", {
            "format": "crosscorpus-scientific-dataset/v1", "contract_revision": 4, "freeze_kind": kind, "frozen_utc": "2026-12-17T09:00:00Z", "documents": documents,
            "membership_sha256": hashlib.sha256(name.encode()).hexdigest(), "statistics": {"parts": 9, "rows": 90}, "decision": "D-1", "previous_release": "base-1",
            "layers": {"core": {"table": "documents", "versions": ["content-quality/5"], "admission_status": "ACCEPTED_WITH_LIMITATION"}}})
    copies = holding / "csd_backup"
    put(copies / "2026-12-17" / "BACKUP_VERIFIED.json", {"created_by": "csd_press backup", "ok": True, "date": "2026-12-17", "at": "2026-12-17T09:33:00Z",
                                                         "copy_id": "copy-1", "bytes_copied": 77, "verified": {RELEASE: {"ok": True}}})
    (copies / "2026-12-17" / "store").mkdir()
    (copies / "2026-12-21" / "store").mkdir(parents=True)                       # an unfinished copy: no record, no marker
    put(copies / "preserve_state.json", {"last_preserved": {"date": "2026-12-17", "backup_copy_id": "copy-1", "at": "2026-12-17T15:00:00Z"}})
    put(holding / "backup" / "_backup" / "backup_receipt.json", {"written_at": "2026-12-22T07:35:00Z", "objects": 5, "bytes": 50, "problems": [],
                                                                 "verified_against_primary": True, "mode": "INCREMENTAL"})
    roots = E.Roots(runtime, checkout, None, holding / "backup", copies, {"SPOOL": "SPOOL: not set"})
    return roots


def files(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): (p.stat().st_mtime_ns, p.read_bytes()) for p in root.rglob("*") if p.is_file()}


def test_the_export_writes_only_its_directory_and_reads_everything_else(world, tmp_path):
    before = files(tmp_path)
    doc = E.export(world, now=NOW)
    after = files(tmp_path)
    assert {k: v for k, v in after.items() if not k.startswith("ws/observatory/")} == before
    assert json.loads((world.runtime / "observatory" / E.STATUS_FILE).read_text(encoding="utf-8")) == doc
    assert doc["schema"] == "coprepan-observatory-status/v1" and doc["generated_at"] == "2026-12-22T15:00:00Z"
    text = json.dumps(doc)
    assert "http" not in text and "ft1:" not in text and str(tmp_path.name) not in text       # no address, no document, no path
    assert set(doc["blocks_seconds"]) == {k for k, v in doc.items() if isinstance(v, dict) and "available" in v}


def test_stock_totals_countries_and_series(world):
    doc = E.export(world, now=NOW)
    stock = doc["stock"]
    assert stock["totals"] == {"body_words": 1250, "documents": 5, "countries_with_material": 2, "outlets_with_material": 3, "target_total": 20000,
                               "attainment": 0.0625, "countries_at_target": 1, "missing_words": 950 + 18 * 1000}      # the surplus of ar fills no gap
    countries = {c["country_id"]: c for c in stock["countries"]}
    assert len(countries) == 20 and stock["fresh"] is True and stock["source"] == "scientific/stock/history/20261222T140000Z.json"
    assert (countries["ar"]["body_words"], countries["ar"]["largest_outlet_id"], countries["ar"]["largest_outlet_share"]) == (1200, "ar_clarin", 0.75)
    empty = countries["cl"]
    assert (empty["body_words"], empty["documents"], empty["largest_outlet_id"]) == (0, 0, None) and empty["largest_outlet_reason"]
    assert [(d["date"], d["body_words"]) for d in stock["series"]] == [("2026-12-21", 300), ("2026-12-22", 1250)]          # the last of each day
    assert E.export(world, now=datetime(2026, 12, 23, 3, tzinfo=timezone.utc))["stock"]["fresh"] is False


def test_a_closing_snapshot_replaces_the_last_one_of_its_quarter_and_is_final_once_nothing_is_open():
    day = {"date": "2026-12-31", "quarter": "2026-Q4", "file": "20261231T200000Z.json", "target": 1000, "countries": {}}
    series = {"days": {"2026-12-31|2026-Q4": day}}
    closing = {**day, "file": "20270102T090000Z.json", "countries": {"uy": {"body_words": 500, "documents": 1}}, "pending": 3}
    (quarter,) = E.quarters_block("2027-Q1", series, {"2026-Q4": closing})
    assert quarter["snapshot"] == closing["file"] and quarter["final"] is False and quarter["countries"][0]["body_words"] == 500
    (quarter,) = E.quarters_block("2027-Q1", series, {"2026-Q4": {**closing, "pending": 0}})
    assert quarter["final"] is True


def test_a_snapshot_is_read_once_and_a_past_quarter_is_final(world, monkeypatch):
    E.export(world, now=NOW)
    read = []
    monkeypatch.setattr(E, "_read_json", lambda path, real=E._read_json: (read.append(path.name), real(path))[1])
    E.export(world, now=NOW)
    assert [n for n in read if n.startswith("2026")] == ["20261222T140000Z.json"]             # only the newest, for the block itself
    snapshot(world.runtime, "20270101T060000Z.json", {("ar", "ar_clarin"): (10, 1)}, quarter="2027-Q1", month="2027-01")
    (world.runtime / "scientific" / "stock" / "history" / "20270101T050000Z.json").write_text("{", encoding="utf-8")
    doc = E.export(world, now=NOW)
    assert [(q["quarter"], q["final"]) for q in doc["quarters"]] == [("2026-Q4", True), ("2027-Q1", False)]
    assert doc["quarters"][0]["countries"][0] == {"country_id": "ar", "body_words": 1200, "documents": 4, "attainment": 1.2}
    assert [d["date"] for d in doc["stock"]["series"]] == ["2027-01-01"] and doc["stock"]["series_skipped"] == ["20270101T050000Z.json"]


def test_one_failed_block_says_why_and_stops_no_other(world, tmp_path):
    newest = world.runtime / "scientific" / "stock" / "history" / "20261222T140000Z.json"
    broken = json.loads(newest.read_text(encoding="utf-8"))
    broken["countries"][0]["body_words"] += 1
    put(newest, broken)
    (world.runtime / "scientific" / "attention.json").unlink()
    doc = E.export(world, now=NOW)
    assert doc["stock"]["available"] is False and "do not give its country total" in doc["stock"]["reason"]
    assert doc["processing"]["available"] is False and "FileNotFoundError" in doc["processing"]["reason"] and doc["processing"]["source"]
    assert doc["qualification"]["escalated"] is None and doc["qualification"]["escalated_reason"]
    assert all(doc[name]["available"] for name in ("registry", "intakes", "acquisition", "csd", "qualification", "storage"))
    assert tmp_path.name not in json.dumps(doc)


def test_a_finished_intake(world):
    entry = E.export(world, now=NOW)["intakes"]["history"][0]
    assert (entry["requests"], entry["request_budget"], entry["item_requests"], entry["item_pages_2xx"], entry["runs"], entry["outlets"]) == (10, 500, 7, 6, 2, 1)
    assert (entry["ended_at"], entry["ended_at_basis"], entry["hours"]) == ("2026-12-20T14:00:00Z", "the binding deadline", 4.0)
    assert (entry["units"], entry["raw_preserved"], entry["local_verified"], entry["verification"], entry["verification_failed_checks"]) == (1, 3, 0, "FAIL", ["fixity"])
    assert entry["holds_that_arose"] == [{"kind": "outlet", "subject": "ar_clarin", "reason": "an origin of the outlet is held"},
                                         {"kind": "origin", "subject": "example.org", "reason": "rate_limited"},
                                         {"kind": "address", "subject": "example.org", "reason": "forbidden"}]


def test_unit_sums_are_kept_until_a_unit_is_added(world, monkeypatch):
    E.export(world, now=NOW)
    opened = []
    monkeypatch.setattr(exchange, "read_unit", lambda path, real=exchange.read_unit: (opened.append(path.name), real(path))[1])
    assert E.export(world, now=NOW)["raw_copies"]["raw_preserved_items"] == 3 and opened == []
    put(world.runtime / "intake" / "in-a" / "units" / "run-2.json", unit("in-a", "run-2", 2))
    assert E.export(world, now=NOW)["raw_copies"]["raw_preserved_items"] == 5 and opened == ["run-1.json", "run-2.json"]


def test_local_units_count_until_the_regular_unit_stands(world):
    local = world.runtime / "intake" / "in-a" / "units_local"
    put(local / "run-1.json", unit("in-a", "run-1", 3, local=3))                                 # superseded by units/run-1.json
    put(local / "run-9.json", unit("in-a", "run-9", 4, local=3))
    raw = E.export(world, now=NOW)["raw_copies"]
    assert (raw["raw_preserved_items"], raw["local_verified_items"]) == (3 + 1, 3)
    put(world.runtime / "intake" / "in-a" / "units" / "run-9.json", {"not": "a unit"})
    raw = E.export(world, now=NOW)["raw_copies"]
    assert (raw["raw_preserved_items"], raw["local_verified_items"]) == (None, None) and "in-a" in raw["reason"]


@pytest.mark.parametrize("status, expected", [("RUNNING", "INTAKE_RUNNING"), ("FINALIZING", "FINALIZING"), (None, "IDLE")])
def test_acquisition_state_and_the_open_intake(world, status, expected):
    if status:
        state(world.runtime, "in-b", status=status, finalized=None, holds={"https://example.org/x/": "forbidden"}, errors=[{}], adaptive={"unpublished": {"r": 1}})
    doc = E.export(world, now=NOW)
    assert doc["acquisition"]["state"] == expected and doc["acquisition"]["external_acquisition"] in ("enabled", "disabled")
    current = doc["intakes"]["current"]
    if status is None:
        assert current is None
    else:
        assert (current["intake_id"], current["errors"], current["units_published"], current["units_waiting"], current["request_budget"]) == ("in-b", 1, 0, 1, 500)
        assert current["holds"] == [{"kind": "address", "subject": "example.org", "reason": "forbidden"}] and current["raw_preserved_reason"]


def test_the_open_intake_keeps_its_unit_count_and_drops_a_wait_that_is_over(world):
    state(world.runtime, "in-b", status="FINALIZING", finalized=None, adaptive={"unpublished": {}}, preservation="nothing pending",
          finalization_waits="2 packs still pending")
    put(world.runtime / "intake" / "in-b" / "units" / "run-1.json", unit("in-b", "run-1", 2))
    for _ in range(2):                                                                           # the second export reuses the sums
        current = E.export(world, now=NOW)["intakes"]["current"]
        assert (current["units_published"], current["raw_preserved"], current["finalization_waits"]) == (1, 2, None)


def test_an_intake_without_unit_files_has_no_unit_count(world):
    state(world.runtime, "in-old")
    entry = next(e for e in E.export(world, now=NOW)["intakes"]["history"] if e["intake_id"] == "in-old")
    assert entry["units"] is None and entry["units_reason"] and entry["raw_preserved"] is None


def test_an_unreadable_intake_state_leaves_the_acquisition_unknown(world):
    (world.runtime / "intake" / "in-z").mkdir()
    (world.runtime / "intake" / "in-z" / "state.json").write_text("{", encoding="utf-8")
    doc = E.export(world, now=NOW)
    assert doc["intakes"]["available"] and doc["intakes"]["unreadable"][0]["intake_id"] == "in-z"
    assert doc["acquisition"]["available"] is False and doc["raw_copies"]["available"] is False


def test_a_stopped_intake_ends_at_its_last_checkpoint(world):
    state(world.runtime, "in-s", stopped_because="a stop was requested", last_checkpoint_at="2026-12-20T11:30:00Z")
    entry = next(e for e in E.export(world, now=NOW)["intakes"]["history"] if e["intake_id"] == "in-s")
    assert (entry["ended_at"], entry["hours"]) == ("2026-12-20T11:30:00Z", 1.5) and "lower bound" in entry["ended_at_basis"]
    assert entry["item_pages_2xx"] is None and entry["reason"]


def test_worker_is_asked_without_leaving_a_trace(world):
    directory = world.runtime / "work" / "preservation_worker"
    assert E.export(world, now=NOW)["worker"]["available"] is False and not directory.exists()
    (directory / "inbox").mkdir(parents=True)
    (directory / ".writer.lock").touch()
    worker = E.export(world, now=NOW)["worker"]
    assert (worker["alive"], worker["supervisor_alive"], worker["expected"], worker["inbox"]) == (False, False, False, 0)
    assert not (directory / "supervisor").exists()
    put(directory / "inbox" / "pk1-ar_clarin-20261220-000.json", {})
    with exclusive(directory, "test"), exclusive(directory / "supervisor", "test"):
        worker = E.export(world, now=NOW)["worker"]
    assert (worker["alive"], worker["supervisor_alive"], worker["expected"], worker["inbox"]) == (True, True, True, 1)


def test_csd_backups_and_release_protection(world):
    csd = E.export(world, now=NOW)["csd"]
    assert csd["backup"]["unfinished_copies"] == ["2026-12-21"] and csd["backup"]["last_attempt_outcome"] == "UNFINISHED"
    assert csd["backup"]["last_verified_at"] == "2026-12-17T09:33:00Z" and csd["backup"]["age_days"] == 5.23
    assert csd["fixity"] is None and "protection_status.json" in csd["fixity_reason"]
    assert [r["release_id"] for r in csd["releases"]] == [RELEASE]                              # neither base-1 nor a working state
    release = csd["releases"][0]
    assert (release["backup"]["state"], release["preservation"]["state"]) == ("VERIFIED", "VERIFIED")
    assert release["predecessor"] is None and "base-1" in release["predecessor_reason"] and release["verified"] is None and release["verified_reason"]
    assert release["composition_file"] is None and release["composition_reason"]                 # these stores bind nothing
    assert csd["cycle"]["refused"] is None and csd["cycle"]["refused_reason"] and csd["stock_difference"]["refused_reason"]
    assert (csd["stock_difference"]["stock_documents"], csd["stock_difference"]["csd_documents"], csd["stock_difference"]["difference"]) == (5, 4, 1)
    assert csd["contract"]["decision_record"] == "CPD-0069" and csd["contract"]["activated"] is True
    put(world.csd_backup / "preserve_state.json", {"last_preserved": {"date": "2026-12-17", "backup_copy_id": "another"}})
    put(world.csd_backup / "protection_status.json", {"updated_utc": "u", "attention": [], "copies": {"BACKUP": {"result": "PASS", "path": "secret"}}})
    csd = E.export(world, now=NOW)["csd"]
    assert csd["releases"][0]["preservation"]["state"] == "UNKNOWN" and csd["fixity"]["copies"] == {"BACKUP": {"result": "PASS"}}


def test_csd_backups_with_the_lasting_copy_alone_and_beside_a_dated_one(world):
    """CPD-0089: the lasting copy is what is shown; a dated directory that still exists changes nothing; a run cut off is named."""
    copies = world.csd_backup
    put(copies / "lasting" / "BACKUP_VERIFIED.json", {"created_by": "csd_press backup", "ok": True, "date": "lasting", "at": "2026-12-22T09:00:00Z",
                                                      "copy_id": "copy-2", "content_key": "k", "verified": {RELEASE: {"ok": True}}})
    (copies / "lasting" / "store").mkdir()
    put(copies / "preserve_state.json", {"last_preserved": {"date": "lasting", "at": "2026-12-22T12:00:00Z", "releases": [RELEASE], "file_fixity": "PASS"}})
    for _with_dated in (True, False):
        csd = E.export(world, now=NOW)["csd"]
        assert csd["backup"]["last_verified_at"] == "2026-12-22T09:00:00Z"
        release = csd["releases"][0]
        assert release["backup"] == {"state": "VERIFIED", "verified_at": "2026-12-22T09:00:00Z", "copy": "lasting"}
        assert release["preservation"]["state"] == "VERIFIED" and release["preservation"]["copy"] == "lasting"
        if _with_dated:
            shutil.rmtree(copies / "2026-12-17")
            shutil.rmtree(copies / "2026-12-21")
    assert csd["backup"]["unfinished_copies"] == []
    (copies / "backup_log.jsonl").write_text('{"event": "backup_started", "kind": "lasting", "at": "2026-12-22T11:00:00Z"}\n', encoding="utf-8")
    assert E.export(world, now=NOW)["csd"]["backup"]["last_attempt_outcome"] == "UNFINISHED"
    with open(copies / "backup_log.jsonl", "a", encoding="utf-8") as handle:
        handle.write('{"event": "backup", "kind": "lasting", "at": "2026-12-22T11:00:00Z", "outcome": "UNCHANGED"}\n')
    assert E.export(world, now=NOW)["csd"]["backup"]["last_attempt_outcome"] == "UNCHANGED"


def test_a_waiting_cycle_names_the_last_state_of_the_log(world):
    status = world.runtime / "csd" / "status"
    put(status / "csd_cycle_status.json", {"at": "2026-12-22T14:57:00Z", "outcome": "BACKOFF", "attention": ["waits"], "refused": {"count": 2, "by_reason": {"x": 2},
                                                                                                                                      "documents": ["ft1:y"]}})
    (status / "csd_cycle_log.jsonl").write_text('{"state": "w-20261222T144202"}\n{"state": null}\n', encoding="utf-8")
    csd = E.export(world, now=NOW)["csd"]
    assert csd["working_state"]["state_id"] == "w-20261222T144202" and csd["cycle"]["refused"] == {"count": 2, "by_reason": {"x": 2}}
    assert csd["stock_difference"]["refused"] == 2 and csd["cycle"]["attention"] == ["waits"]


def test_storage_names_what_it_did_not_measure(world):
    storage = E.export(world, now=NOW)["storage"]
    volumes = {v["role"]: v for v in storage["volumes"]}
    assert volumes["RUNTIME"]["free_bytes"] > 0 and volumes["RUNTIME"]["floor_bytes"] == 60 * 2**30
    assert volumes["SPOOL"]["free_bytes"] is None and volumes["SPOOL"]["reason"] and storage["spool"] is None and storage["spool_reason"]
    assert volumes["PRESERVATION"]["free_bytes"] is None and "never contacted" in volumes["PRESERVATION"]["reason"]
    assert storage["raw_backup"]["ok"] is True and storage["raw_backup"]["bytes"] == 50
    assert [m["bytes"] for m in storage["measured"]] == [50, 77]


def test_roots_resolve_without_the_share_and_without_a_write(tmp_path, monkeypatch):
    for name in ("ws", "holding/backup"):
        (tmp_path / name).mkdir(parents=True)
    asked = []
    monkeypatch.setattr(storage_roots, "resolve_root", lambda role, real=storage_roots.resolve_root, **k: (asked.append((role, k["writable"])), real(role, **k))[1])
    env = {"COPREPAN_WORKSPACE_ROOT": str(tmp_path / "ws"), "COPREPAN_BACKUP_ROOT": str(tmp_path / "holding" / "backup"),
           "COPREPAN_PRESERVATION_ROOT": str(tmp_path / "away")}
    roots = E.resolve_roots(env, REPO)
    assert asked == [("RUNTIME", False), ("SPOOL", False), ("BACKUP", False)]
    assert roots.spool is None and roots.reasons["SPOOL"] and roots.csd_backup is None and "csd_backup" in roots.reasons["CSD_BACKUP"]
    with pytest.raises(storage_roots.StorageRefusal):
        E.resolve_roots({}, REPO)


def test_the_output_never_lies_in_a_source(world, tmp_path):
    own = world.runtime / "observatory"
    assert E.output_directory(world, None) == own and E.output_directory(world, own / "x") == own / "x"
    assert E.output_directory(world, tmp_path / "elsewhere") == tmp_path / "elsewhere"
    for bad in (world.runtime / "scientific", world.runtime, world.backup / "o", world.csd_backup / "2026-12-21", world.config / "o", REPO / "docs"):
        with pytest.raises(E.ExportRefused):
            E.output_directory(world, bad)


def test_only_unreferenced_working_state_files_are_dropped(tmp_path):
    keep = ["ws-" + "a" * 16 + ".json", RELEASE + ".json", "ws-notes.json"]
    for name in [*keep, "ws-" + "b" * 16 + ".json"]:
        put(tmp_path / "composition" / name, {})
    assert E._drop_unreferenced(tmp_path, "ws-" + "a" * 16) == ["ws-" + "b" * 16 + ".json"]
    assert sorted(p.name for p in (tmp_path / "composition").iterdir()) == sorted(keep)
    tree = ast.parse((REPO / "src" / "coprepan" / "observatory_export.py").read_text(encoding="utf-8"))
    deleting = [(f.name, n.func.attr) for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) for n in ast.walk(f)
                if isinstance(n, ast.Call) and getattr(n.func, "attr", None) in {"unlink", "remove", "rmtree", "rmdir", "removedirs", "truncate"}]
    assert deleting == [("_drop_unreferenced", "unlink")]                                       # the entry of tests/test_preservation.py


def test_the_tracked_qualification_table(tmp_path):
    table = E.load_qualification(REPO / E.QUALIFICATION_PATH)
    for row in [*table["components"], *table["validation_debts"]]:
        for source in row["source"].split("; "):
            assert (REPO / source).is_file(), source
    # no component of this corpus has a human reference: whoever adds one changes this line with its evidence
    assert {r["evidence_kind"] for r in table["components"]} == {"AGENT_REFERENCE", "TECHNICAL_CHECK", "OPERATOR_DECISION"}
    assert table["human_review"]["state"] == "NOT_PERFORMED"
    for change in ({"evidence_kind": "EXPERT"}, {"source": ""}):
        with pytest.raises(E.ExportRefused):
            E.load_qualification(put(tmp_path / "q.json", {**table, "components": [{**table["components"][0], **change}]}))


def test_the_tables_figures_are_the_ones_of_their_result_files():
    def read(name):
        return json.loads((REPO / "docs" / name).read_text(encoding="utf-8"))

    rows = {r["component"]: r["result"] for r in E.load_qualification(REPO / E.QUALIFICATION_PATH)["components"]}
    body = read("intake/validation/holdout_2026-11-28/qualification_result_2026-11-28.json")["estimates"]["outlets"]["candidate"]
    assert f"{body['word_recall']['estimate']:.1%}".replace("%", " %") in rows["BODY extraction"]
    assert f"{body['word_precision']['estimate']:.1%}".replace("%", " %") in rows["BODY extraction"]
    types = read("intake/validation/holdout_2026-11-28/qualification_breakdown_2026-11-28.json")["text_types"]["outlets"]
    for kind, row in (("title", "Title and subtitle"), ("subtitle", "Title and subtitle"), ("subheading", "Subheading and caption"), ("caption", "Subheading and caption")):
        assert f"{types[kind]['candidate']['recall']['estimate']:.1%}".replace("%", " %") in rows[row]
    core = read("intake/validation/qualification_2026-12-07/core_result.json")
    assert f"{core['estimates']['outlet_equal']['Q1_false_accept_share_5']['estimate']:.1%}".replace("%", " %") in rows["CORE decision"]
    assert f"{core['body_population']['share_kept_by_5']:.1%}".replace("%", " %") in rows["CORE decision"]
    m2 = read("intake/validation/M2_REUSE_RESULT_2026-12-10.json")["m2"]
    for question, row in (("Q-SEC", "Section labels"), ("Q-AI", "AI declaration"), ("Q-AGENCY", "Agency credit")):
        assert f"{m2[question]['known_values']['k']} of {m2[question]['known_values']['n']} known values" in rows[row]


def test_the_task_repeats_without_end_runs_at_logon_and_is_not_registered_from_a_worktree(tmp_path, monkeypatch):
    S = script()
    command = S.task_command(tmp_path)
    assert "RepetitionDuration" not in command and "-RepetitionInterval (New-TimeSpan -Minutes 15)" in command
    assert "-AtLogOn" in command and "@($t, $l)" in command and "-Priority 7" in command and "IgnoreNew" in command and "coprepan-observatory-export" in command
    ran = []
    done = type("Done", (), {"returncode": 0, "stdout": "", "stderr": ""})
    assert "no .env" in S.register_task(tmp_path, run=lambda c: ran.append(c)) and ran == []
    (tmp_path / ".env").touch()
    monkeypatch.setattr(S.importlib.util, "find_spec", lambda name: None)
    assert "pyarrow" in S.register_task(tmp_path, run=lambda c: ran.append(c)) and ran == []
    monkeypatch.setattr(S.importlib.util, "find_spec", lambda name: object())
    assert S.register_task(tmp_path, run=lambda c: (ran.append(c), done)[1]) is None and ran == [S.task_command(tmp_path)]
    assert S.remove_task(run=lambda c: (ran.append(c), done)[1]) is None and "Unregister-ScheduledTask" in ran[-1]


def test_status_command(world, capsys):
    S = script()
    none = lambda c: type("Done", (), {"returncode": 0, "stdout": "", "stderr": ""})  # noqa: E731
    out = world.runtime / "observatory"
    assert S.command_status(out, run=none, now=NOW) == 3
    E.export(world, now=NOW)
    capsys.readouterr()
    assert S.command_status(out, run=none, now=NOW) == 3                                        # the worker block is unavailable
    answer = json.loads(capsys.readouterr().out)
    assert answer["age_minutes"] == 0.0 and list(answer["unavailable"]) == ["worker"] and answer["task"] == {"registered": False}


def test_the_script_exports_from_the_environment(world, monkeypatch, capsys, tmp_path):
    S = script()
    (world.config / ".env").write_text(f"COPREPAN_WORKSPACE_ROOT={world.runtime}\nCOPREPAN_BACKUP_ROOT={world.backup}\n", encoding="utf-8")
    assert S.main(["export", "--checkout", str(world.config), "--out", str(tmp_path / "out")]) == 0
    doc = json.loads((tmp_path / "out" / E.STATUS_FILE).read_text(encoding="utf-8"))
    assert doc["stock"]["available"] and doc["csd"]["backup"]["unfinished_copies"] == ["2026-12-21"] and not (world.runtime / "observatory").exists()
    assert S.main(["export", "--checkout", str(tmp_path / "nowhere")]) == 2 and "refused" in capsys.readouterr().err
