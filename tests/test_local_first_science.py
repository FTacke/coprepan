"""Local units and the local basis of scientific processing (CPD-0068, offline, synthetic data only).

While the preservation share is away, a closed run whose 2xx items are verified locally -- the sealed workspace pack and a second,
re-hashed copy in the spool on another volume -- is published as a **local unit** (``units_local/<run>.json``, basis
``LOCAL_VERIFIED``, nothing in it says *preserved*). Scientific processing may take it (resource policy ``local_first.process_local_units``)
and records the basis in every row; the stock counts those documents and shows them apart per country; an export, a dataset or a
deletion approval takes ``RAW_PRESERVED`` documents only. When the receipts arrive the regular unit is published, the local unit is left
as it was, nothing is processed twice, and the documents are exportable.

Real packs, real ledger and real spool code; the volumes of a test lie on one disk, so ``local_first.independent_volumes`` is told they
differ (the one thing a test cannot make true). The NLP model is not loaded: ``process_document`` is replaced by a row maker.
"""

from __future__ import annotations

import dataclasses
import json
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from coprepan import acquisition, core_pipeline as C, exchange as X, intake as I, intake_adaptive as IA, local_first, outage_spool
from coprepan import resource_policy as R, scientific_processing as SP, scientific_stock as ST
from coprepan.acquisition import RecordedExchange
from coprepan.canonical import sha256_file
from coprepan.crawler_identity import loopback_test_identity
from coprepan.identity import format_instant
from coprepan.validation_holdout import HoldoutRuns
from support_http import FakeClock
from test_canary_findings import OUTLET, WWW, two_outlets
from test_intake_interleaved import PAGE, T0, paced_policy, plan_of
from test_offline_e2e import SCHEDULE

REPO = Path(__file__).resolve().parents[1]
INTAKE = "in3-test"
AUTH = "DIA-x"
SCOPE = SP.Scope(version="scientific-processing/3", status="ACTIVE", fetched_from="2026-10-01T00:00:00Z", allow_runs=frozenset(),
                 max_documents=500, threads=1, max_attempts=3, respect_pause=False, respect_quiet=False, admit_completed_intakes=True,
                 admit_units=True, carries=frozenset())
POLICY = outage_spool.SpoolPolicy(min_free_bytes=1, max_spool_bytes=1 << 30)
NOW = T0 + timedelta(hours=2)


def _policy(**local):
    base = R.load_policy(REPO / "config" / "resource_policy.json")
    changes = {"free_space_floor_bytes": {"RUNTIME": 0, "SPOOL": 0, "BACKUP": 0}}
    if local.get("absent"):
        changes["local_first"] = None
    elif local:
        changes["local_first"] = dataclasses.replace(base.local_first, **local)
    return dataclasses.replace(base, **changes)


class Bench:
    """A workspace with sealed, pending packs of closed runs, a spool, a preservation root and the environment of ``publish_units``."""

    def __init__(self, tmp_path, monkeypatch):
        self.workspace = C.Workspace(tmp_path / "workspace")
        self.root, self.spool, self.state_dir = tmp_path / "preservation", tmp_path / "spool", tmp_path / "workspace" / "intake" / INTAKE
        for directory in (self.workspace.root, self.root, self.spool, self.state_dir):
            directory.mkdir(parents=True, exist_ok=True)
        self.clock = FakeClock(NOW)
        self.plan = plan_of()
        self.env = I.Environment(
            workspace=self.workspace, registry=two_outlets(), policy=paced_policy(), identity=loopback_test_identity(), schedule_policy=SCHEDULE,
            candidate_rules={}, preservation_root=lambda: self.root, spool_root=lambda: self.spool, spool_policy=POLICY, clock=self.clock,
            sleep=self.clock.sleep, resource_policy=_policy())
        self.state = I.initial_state(self.plan, started_at=T0, baseline={"manifest_sha256": "b" * 64, "authorization": {"authorization_id": AUTH}})
        self.held = IA.adaptive_state(self.state)
        self.runs: dict[str, list[str]] = {}
        monkeypatch.setattr(local_first, "independent_volumes", lambda runtime, spool: True)       # one disk in a test
        monkeypatch.setattr(SP, "intake_authorizations", lambda root=None: {INTAKE: AUTH})
        monkeypatch.setattr(SP.reservations, "load", lambda: [])
        monkeypatch.setattr("coprepan.validation_holdout.holdout_runs", lambda *a, **k: HoldoutRuns(()))

    def closed_run(self, k, *, items=2, spool=True):
        """A closed run of ``items`` 2xx item fetches, its pack sealed and ``PRESERVATION_PENDING``; with ``spool`` a second copy lies in the spool."""
        at = T0 + timedelta(minutes=k)
        run = C.recorded_replay_run(at, [OUTLET], {"run": k})
        exchanges = [RecordedExchange(requested_url=f"{WWW}/n{k}-{i}", fetch_started_at=at + timedelta(seconds=i), fetch_finished_at=at + timedelta(seconds=i + 1),
                                      status=200, response_headers=(("Content-Type", "text/html; charset=utf-8"),),
                                      body=PAGE.format(n=f"{k}-{i}").encode("utf-8"), channel_id=f"{OUTLET}:ch:rss_001") for i in range(items)]
        got = C.acquire_recorded(self.workspace, self.env.registry, run, OUTLET, exchanges)
        acquisition.close_run(self.workspace.root, run, finished_at=at + timedelta(minutes=1), status="COMPLETED", counts={}, pack_ids=[], errors=[])
        for identifier in got["open_pack_ids"]:
            C._seal_and_mark_pending(self.workspace, identifier, at)
            if spool:
                C.spool_pending_pack(self.workspace, identifier, spool_root=self.spool, spool_policy=POLICY, reason="target_unavailable", now=at)
        self.held["unpublished"][run.run_id] = sorted(got["open_pack_ids"])
        self.runs[run.run_id] = sorted(got["open_pack_ids"])
        return run.run_id

    def publish(self):
        return IA.publish_units(self.env, self.plan, self.state, self.state_dir)

    def reconnect(self):
        """The share is back: the spool is drained to it, every pack is read back and its fetches become ``RAW_PRESERVED``."""
        return C.drain_spooled_packs(self.workspace, spool_root=self.spool, preservation_root=lambda: self.root, now=NOW + timedelta(hours=1))

    def local_path(self, run):
        return X.local_unit_path(self.workspace.root, INTAKE, run)

    def regular_path(self, run):
        return X.unit_path(self.workspace.root, INTAKE, run)


@pytest.fixture
def bench(tmp_path, monkeypatch):
    return Bench(tmp_path, monkeypatch)


def fake_rows(monkeypatch, words=500):
    """The processing without its model: every document is annotated, in the quarter, with ``words`` BODY words."""
    def process(record, path, entry, **kw):
        return {"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "run_id": record["run_id"], "document_id": f"doc:{record['fetch_id']}",
                "state": SP.DONE_ANNOTATED, "core": {"decision": "ACCEPT"}, "publication_date": {"date": "2026-10-09", "basis": "test"},
                "extraction_payload_sha256": "e" * 64, "nlp": {"fingerprint": "f" * 64, "parser_words_by_text_type": {"body": words}}}
    monkeypatch.setattr(SP, "process_document", process)
    monkeypatch.setattr(__import__("coprepan.editorial_metadata", fromlist=["x"]), "load_section_map", lambda *a: None)
    monkeypatch.setattr(SP.source_monitor, "holds", lambda root=None: [])


def process(bench, monkeypatch):
    fake_rows(monkeypatch)
    return SP.run(bench.workspace, SCOPE, store_root=bench.workspace.root / "layers", regular=True, annotator=object())


def stock_of(bench, monkeypatch):
    monkeypatch.setattr(ST, "_country", lambda root: {OUTLET: "uy"})
    planned = SP.plan(bench.workspace, SCOPE, check_units=False)
    doc = ST.compute(bench.workspace, SCOPE, now=NOW, planned=planned, holds=[])
    doc["generated_at"] = format_instant(NOW)
    return doc


# --- C1: the local unit ------------------------------------------------------------------------------------------------------------


def test_a_closed_run_with_dual_copy_packs_gets_a_local_unit_and_no_regular_unit(bench):
    run = bench.closed_run(1)
    assert bench.publish() == []                                           # nothing is RAW_PRESERVED: no regular unit
    unit = X.read_local_unit(bench.local_path(run))
    assert not bench.regular_path(run).exists()
    assert unit["schema"] == X.LOCAL_UNIT_SCHEMA == "coprepan-exchange-local-unit/v1" and unit["raw_basis"] == "LOCAL_VERIFIED"
    assert unit["verification"]["status"] == "LOCAL_VERIFIED" and "backup_state" not in unit
    assert unit["counts"] == {"item_fetches": 2, "items_2xx": 2, "raw_preserved": 0, "local_verified": 2}
    assert [p["raw_basis"] for p in unit["packs"]] == ["LOCAL_VERIFIED"] and len(unit["items"]) == 2
    assert X.pack_mismatches(unit, bench.workspace.packs) == []             # the pack is the one the unit names
    assert bench.held["units_local_published"] == 1 and run in bench.held["unpublished"]    # still to be delivered regularly
    assert not any(v == "RAW_PRESERVED" for v in bench.workspace.ledger().states().values())   # nothing claims preservation


def test_a_local_unit_is_write_once_and_a_run_that_has_one_is_not_verified_again(bench, monkeypatch):
    run = bench.closed_run(1)
    bench.publish()
    before = bench.local_path(run).read_bytes()
    calls = []
    real = local_first.copy_state
    monkeypatch.setattr(local_first, "copy_state", lambda *a, **k: calls.append(k) or real(*a, **k))
    bench.clock.sleep(3600)
    bench.publish()
    assert calls == [] and bench.local_path(run).read_bytes() == before
    with pytest.raises(FileExistsError):
        X.write_local_unit(bench.workspace.root, X.read_local_unit(bench.local_path(run)))


def test_a_pack_is_verified_once_per_call_and_a_run_that_cannot_be_made_is_looked_at_again_only_later(bench, monkeypatch):
    first, second = bench.closed_run(1, spool=False), bench.closed_run(2, spool=False)
    verifying = []
    real = local_first.copy_state
    monkeypatch.setattr(local_first, "copy_state", lambda *a, **k: verifying.append(k.get("verify")) or real(*a, **k))
    bench.publish()
    assert verifying and not any(verifying)                                   # no spool copy: the cheap check said SINGLE, no byte was hashed
    assert not bench.local_path(first).exists() and not bench.local_path(second).exists()
    verifying.clear()
    bench.publish()                                                          # within the retry interval: not looked at at all
    assert verifying == []
    bench.clock.sleep(IA.LOCAL_UNIT_RETRY_SECONDS + 1)
    bench.publish()
    assert verifying                                                         # and then looked at again


def test_a_corrupted_spool_copy_gives_no_local_unit(bench):
    run = bench.closed_run(1)
    record = next(iter(local_first.spool_records(bench.spool, bench.runs[run][0]).values()))
    copy = bench.spool / record["spool_relative_path"]
    data = bytearray(copy.read_bytes())
    data[len(data) // 2] ^= 0xFF
    copy.write_bytes(bytes(data))                                            # same size, other bytes: only a re-hash notices
    assert local_first.copy_state(bench.workspace, bench.spool, bench.runs[run][0])["state"] == local_first.DUAL
    bench.publish()
    assert not bench.local_path(run).exists() and bench.held["units_local_published"] == 0


def test_a_spool_that_cannot_be_resolved_or_a_missing_spool_gives_no_local_unit(bench):
    run = bench.closed_run(1)
    from coprepan.storage_roots import StorageRefusal

    def refuse():
        raise StorageRefusal("SPOOL: not reachable")
    bench.env.spool_root = refuse
    bench.publish()
    assert not bench.local_path(run).exists()
    bench.env.spool_root = None
    bench.clock.sleep(IA.LOCAL_UNIT_RETRY_SECONDS + 1)
    bench.publish()
    assert not bench.local_path(run).exists()


@pytest.mark.parametrize("policy", [_policy(absent=True), _policy(process_local_units=False), None], ids=["no section", "switched off", "no policy"])
def test_without_local_first_there_is_no_local_unit(bench, policy):
    run = bench.closed_run(1)
    bench.env.resource_policy = policy
    assert bench.publish() == []
    assert not bench.local_path(run).exists() and not X.local_units_directory(bench.workspace.root, INTAKE).exists()


def test_a_run_with_one_preserved_item_and_a_dual_copy_pack_counts_the_two_bases_apart(bench):
    run = bench.closed_run(1, items=2)
    ledger = bench.workspace.ledger()
    first = sorted(r["fetch_id"] for r in __import__("coprepan.canary_driver", fromlist=["x"]).fetch_records(bench.workspace) if r["run_id"] == run)[0]
    ledger.transition(first, "RAW_PRESERVED", at=NOW, details={"pack_id": bench.runs[run][0], "master": "x"})
    bench.publish()
    unit = X.read_local_unit(bench.local_path(run))
    assert unit["counts"]["raw_preserved"] == 1 and unit["counts"]["local_verified"] == 1 and unit["raw_basis"] == "LOCAL_VERIFIED"


# --- C2: admission, provenance, the current basis -----------------------------------------------------------------------------------


def test_science_admits_the_local_unit_processes_it_and_every_row_carries_the_basis(bench, monkeypatch):
    run = bench.closed_run(1)
    bench.publish()
    planned = SP.plan(bench.workspace, SCOPE)
    assert planned["units"]["admitted"] == 1 and planned["units"]["admitted_local"] == 1 and planned["units"]["refused"] == []
    assert len(planned["due"]) == 2 and {r["_delivery"]["raw_basis"] for r in planned["due"]} == {"LOCAL_VERIFIED"}
    result = process(bench, monkeypatch)
    assert result["processed"] == 2
    rows = SP.ledger_rows(bench.workspace)
    assert {r["delivery"]["raw_basis"] for r in rows} == {"LOCAL_VERIFIED"} and {r["delivery"]["run_id"] for r in rows} == {run}
    assert set(SP.current_raw_basis(bench.workspace).values()) == {"LOCAL_VERIFIED"}


def test_eligible_takes_local_verified_only_for_a_record_of_a_local_unit(bench):
    bench.closed_run(1)
    bench.publish()
    local = SP.plan(bench.workspace, SCOPE)["due"]
    assert len(SP.eligible(local, {r["fetch_id"]: "LOCAL_VERIFIED" for r in local}, SCOPE, HoldoutRuns(()), [], admitted={r["run_id"] for r in local})) == 2
    # the same basis in the map is no key to a record that does not come from a local unit (a legacy document, a regular unit's item)
    legacy = [{k: v for k, v in r.items() if k != "_delivery"} for r in local]
    regular = [{**r, "_delivery": {**r["_delivery"], "raw_basis": "RAW_PRESERVED"}} for r in local]
    for records in (legacy, regular):
        assert SP.eligible(records, {r["fetch_id"]: "LOCAL_VERIFIED" for r in records}, SCOPE, HoldoutRuns(()), [], admitted={r["run_id"] for r in records}) == []
    assert SP.eligible(local, {r["fetch_id"]: "PRESERVATION_PENDING" for r in local}, SCOPE, HoldoutRuns(()), [], admitted={r["run_id"] for r in local}) == []


def test_a_local_unit_passes_the_checks_of_a_regular_one(bench, monkeypatch):
    run = bench.closed_run(1)
    bench.publish()
    path = bench.local_path(run)
    good = json.loads(path.read_text(encoding="utf-8"))
    path.unlink()
    for name, change, expect in [("authorisation", {"authorization_id": "DIA-other"}, "is not authorised"),
                                 ("pack bytes", {"packs": [{**good["packs"][0], "sha256": "0" * 64}]}, "packs differ"),
                                 ("basis", {"raw_basis": "RAW_PRESERVED"}, "basis is LOCAL_VERIFIED"),
                                 ("verification", {"verification": {"status": "PASS", "method": "x"}}, "local verification"),
                                 ("holdout", {"holdout": True}, "never a holdout")]:
        path.write_text(json.dumps({**good, **change}), encoding="utf-8")
        refused = SP.unit_admissions(bench.workspace)
        assert refused["admitted"] == {} and len(refused["refused"]) == 1 and expect in refused["refused"][0]["reason"], name
        path.unlink()
    path.write_text(json.dumps(good), encoding="utf-8")
    # a pack that is no longer the one the unit names is refused once and stays refused (the check is remembered)
    monkeypatch.setattr(X, "pack_mismatches", lambda unit, packs: ["x: bytes differ from the unit"])
    assert SP.unit_admissions(bench.workspace)["admitted"] == {}


@pytest.mark.parametrize("how", ["absent", "off", "unreadable"])
def test_processing_never_reads_a_local_unit_unless_the_repository_policy_allows(bench, monkeypatch, how):
    bench.closed_run(1)
    bench.publish()
    off, absent = _policy(process_local_units=False), _policy(absent=True)         # made before load_policy is replaced
    if how == "off":
        monkeypatch.setattr("coprepan.resource_policy.load_policy", lambda path: off)
    elif how == "absent":
        monkeypatch.setattr("coprepan.resource_policy.load_policy", lambda path: absent)
    else:
        monkeypatch.setattr("coprepan.resource_policy.load_policy", lambda path: (_ for _ in ()).throw(R.ResourcePolicyError("unreadable")))
    assert SP.local_units_allowed() is False
    got = SP.unit_admissions(bench.workspace)
    assert got["admitted"] == {} and got["refused"] == [] and got["named_packs"] == set() and SP.plan(bench.workspace, SCOPE)["due"] == []


def test_the_repository_policy_allows_local_units(bench):
    assert SP.local_units_allowed() is True


def test_a_run_with_a_regular_unit_uses_the_regular_unit_only(bench, monkeypatch):
    run = bench.closed_run(1)
    bench.publish()
    bench.reconnect()
    assert bench.publish() == [run]
    got = SP.unit_admissions(bench.workspace)
    assert got["admitted"][run]["raw_basis"] == "RAW_PRESERVED" and got["regular_runs"] == {run}
    assert "admitted_local" not in SP.plan(bench.workspace, SCOPE)["units"]
    # not even a *refused* regular unit lets the local unit decide in its place
    bench.regular_path(run).write_text(json.dumps({"schema": "nonsense"}), encoding="utf-8")
    refused = SP.unit_admissions(bench.workspace)
    assert refused["admitted"] == {} and len(refused["refused"]) == 1


def test_documents_processed_locally_are_not_processed_again_when_the_regular_unit_arrives(bench, monkeypatch):
    run = bench.closed_run(1)
    bench.publish()
    assert process(bench, monkeypatch)["processed"] == 2
    local_bytes = bench.local_path(run).read_bytes()
    before = SP.ledger_rows(bench.workspace)
    bench.reconnect()
    assert bench.publish() == [run]
    assert bench.local_path(run).read_bytes() == local_bytes                  # superseded, never touched
    assert X.read_unit(bench.regular_path(run))["counts"]["raw_preserved"] == 2
    planned = SP.plan(bench.workspace, SCOPE)
    assert planned["due"] == [] and planned["units"]["admitted"] == 1 and "admitted_local" not in planned["units"]
    assert process(bench, monkeypatch)["processed"] == 0 and SP.ledger_rows(bench.workspace) == before
    # the basis is computed, not stored again: the rows still say what they said at processing time, the current basis moved on
    assert {r["delivery"]["raw_basis"] for r in SP.ledger_rows(bench.workspace)} == {"LOCAL_VERIFIED"}
    assert set(SP.current_raw_basis(bench.workspace).values()) == {"RAW_PRESERVED"}


def test_the_current_basis_of_a_legacy_document_and_of_an_unchecked_regular_unit(bench, monkeypatch):
    run = bench.closed_run(1)
    bench.publish()
    process(bench, monkeypatch)
    legacy = {"fetch_id": "ft1:legacy", "scope_version": SCOPE.version, "state": SP.DONE_ANNOTATED, "run_id": "acq1-x", "outlet_id": OUTLET}
    rows = SP.ledger_rows(bench.workspace) + [legacy]
    assert SP.current_raw_basis(bench.workspace, rows)["ft1:legacy"] == "RAW_PRESERVED"
    bench.reconnect()
    bench.publish()
    # the regular unit exists but has not been checked yet (check=False reads the record of checks only): fail-closed, still local
    assert set(SP.current_raw_basis(bench.workspace).values()) == {"LOCAL_VERIFIED"}
    SP.unit_admissions(bench.workspace)                                       # the check is made (as a processing run does)
    assert set(SP.current_raw_basis(bench.workspace).values()) == {"RAW_PRESERVED"}
    assert run in SP.unit_admissions(bench.workspace, check=False)["regular_runs"]


# --- C4: the stock -----------------------------------------------------------------------------------------------------------------


def test_the_stock_counts_local_documents_and_shows_them_apart_per_country(bench, monkeypatch):
    bench.closed_run(1)
    bench.publish()
    process(bench, monkeypatch)
    doc = stock_of(bench, monkeypatch)
    country = {c["country_id"]: c for c in doc["countries"]}["uy"]
    assert country["body_words"] == 1000 and country["documents"] == 2                       # counted in the stock: no over-collection
    assert country["local_basis"] == {"documents": 2, "words": 1000} and doc["completeness"]["documents_local_basis"] == 2
    stock = X.validate_stock(doc)
    assert stock.words[("uy", OUTLET, "2026-10")] == 1000 and stock.local_basis == {"uy": (2, 1000)}
    # after the regular unit the same documents count as preserved
    bench.reconnect()
    bench.publish()
    SP.unit_admissions(bench.workspace)
    assert stock_of(bench, monkeypatch)["countries"][0]["local_basis"] == {"documents": 0, "words": 0}


def test_a_stock_without_the_field_reads_as_before_and_a_malformed_field_is_refused():
    base = {"schema": X.STOCK_SCHEMA, "quarter": "2026-Q4", "counting_rule": "x", "generated_at": "2026-12-14T12:00:00Z", "data_as_of": "2026-12-14T12:00:00Z",
            "rows": [], "outlets": [], "runs_accounted": [], "countries": [{"country_id": "uy", "body_words": 5, "documents": 1}]}
    assert X.validate_stock(base).local_basis == {}
    assert X.validate_stock({k: v for k, v in base.items() if k != "countries"}).local_basis == {}
    assert X.validate_stock({**base, "countries": [{"country_id": "uy", "local_basis": {"documents": 1, "words": 7}}]}).local_basis == {"uy": (1, 7)}
    for bad in ({"documents": 1}, {"documents": -1, "words": 1}, "x"):
        with pytest.raises(X.ExchangeError):
            X.validate_stock({**base, "countries": [{"country_id": "uy", "local_basis": bad}]})


def test_the_stock_written_during_an_outage_keeps_the_next_start_fresh(bench, monkeypatch):
    """The stock was STALE after 12 h without processing: with local units processing goes on and a stock is written again."""
    bench.closed_run(1)
    bench.publish()
    process(bench, monkeypatch)
    monkeypatch.setattr(ST, "_country", lambda root: {OUTLET: "uy"})
    written = ST.write(bench.workspace, SCOPE, now=NOW)
    assert written["written"]
    stock, status, _ = X.read_latest_stock(bench.workspace.root, "2026-Q4", now=NOW + timedelta(hours=11))
    assert status == X.FRESH and stock.local_basis == {"uy": (2, 1000)}


# --- C3: export, release, dataset ---------------------------------------------------------------------------------------------------


def test_an_export_takes_only_preserved_documents_and_counts_the_others_as_pending_local(bench, monkeypatch, tmp_path):
    run = bench.closed_run(1)
    bench.publish()
    process(bench, monkeypatch)
    (tmp_path / "layers").mkdir()
    rows = SP.ledger_rows(bench.workspace)
    basis = SP.current_raw_basis(bench.workspace, rows)
    pending = {f for f, b in basis.items() if b != "RAW_PRESERVED"}
    chosen, left = SP.exportable(rows, SCOPE.version, lambda row: False, pending)
    assert chosen == [] and left == {"PRESERVATION_PENDING_LOCAL": 2}
    assert len(SP.exportable(rows, SCOPE.version, lambda row: False)[0]) == 2            # without the guard they would be taken (the default is the old rule)
    # export_candidates: the same partition, by fetch id, with nothing read from a pack
    left, ids = {}, {}
    assert list(SP.export_candidates(bench.workspace, SCOPE, store_root=tmp_path / "layers", left=left, left_ids=ids)) == []
    assert left == {"PRESERVATION_PENDING_LOCAL": 2} and sorted(ids["PRESERVATION_PENDING_LOCAL"]) == sorted(pending)
    # the receipts arrive: the regular unit is checked and admitted, the documents are exportable and no longer pending
    bench.reconnect()
    bench.publish()
    SP.unit_admissions(bench.workspace)
    left, ids = {}, {}
    taken = set(r["fetch_id"] for r in rows)
    assert list(SP.export_candidates(bench.workspace, SCOPE, store_root=tmp_path / "layers", left=left, left_ids=ids, skip=taken)) == []   # skipped: not read
    assert "PRESERVATION_PENDING_LOCAL" not in left and "PRESERVATION_PENDING_LOCAL" not in ids
    chosen, left = SP.exportable(rows, SCOPE.version, lambda row: False, {f for f, b in SP.current_raw_basis(bench.workspace).items() if b != "RAW_PRESERVED"})
    assert len(chosen) == 2 and left == {}
    assert run in SP.unit_admissions(bench.workspace, check=False)["regular_runs"]


def test_a_non_annotated_local_document_is_pending_local_too():
    rows = [{"fetch_id": "a", "scope_version": "v", "state": "DONE_NOT_CORE", "run_id": "r", "outlet_id": "o"},
            {"fetch_id": "b", "scope_version": "v", "state": "DONE_ANNOTATED", "run_id": "r", "outlet_id": "o"}]
    assert SP.exportable(rows, "v", lambda row: False, {"a", "b"}) == ([], {"PRESERVATION_PENDING_LOCAL": 2})
    assert SP.exportable(rows, "v", lambda row: False, {"a"})[1] == {"PRESERVATION_PENDING_LOCAL": 1} and len(SP.exportable(rows, "v", lambda row: False, {"a"})[0]) == 1


# --- C3: the dataset intake (csd) --------------------------------------------------------------------------------------------------


def _ledger_row(fetch_id, run, *, delivery=None, state="DONE_ANNOTATED", scope="scientific-processing/3"):
    row = {"fetch_id": fetch_id, "scope_version": scope, "state": state, "run_id": run, "outlet_id": OUTLET}
    if delivery:
        row["delivery"] = delivery
    return row


def test_the_dataset_intake_defers_local_rows_remembers_them_and_takes_them_when_the_regular_unit_is_admitted(bench, tmp_path):
    from coprepan.csd import press_incremental as PI
    from coprepan.csd.work_index import WorkIndex

    run = bench.closed_run(1)
    bench.publish()
    local = {"intake_id": INTAKE, "run_id": run, "unit_sha256": "a" * 64, "raw_basis": "LOCAL_VERIFIED"}
    ledger = tmp_path / "processing.jsonl"
    lines = [_ledger_row("f1", run, delivery=local), _ledger_row("f2", run, delivery=local, state="FAILED"),
             _ledger_row("g1", "acq1-legacy"), _ledger_row("f2", run, delivery=local)]
    ledger.write_text("".join(json.dumps(r) + "\n" for r in lines), encoding="utf-8")
    ctx = types.SimpleNamespace(SP=SP, workspace=bench.workspace)
    idx = WorkIndex(tmp_path / "index.db")
    idx.begin()
    rows, cursor, blocks = idx.read_new(ledger)
    idx.db.executemany("INSERT INTO lrows(line, offset, length, run_id, fetch_id) VALUES (?,?,?,?,?)",
                       [(ln, off, n, r.get("run_id"), r.get("fetch_id")) for ln, off, n, r in rows])
    take, pending, deferred, restate = PI._gate_local(idx, ctx, ledger, rows)
    assert [r["fetch_id"] for _ln, _o, _n, r in take] == ["f1", "f2", "g1", "f2"]       # all in ledger order; the gate marks which wait
    assert pending == {"f1": [1], "f2": [2, 4]} and deferred == {1, 2, 4}
    # the next intake: nothing new, the regular unit is not there yet -> still pending, still remembered
    idx.put("deferred_local", pending)
    again, still, lines_, _restate = PI._gate_local(idx, ctx, ledger, [])
    assert again == [] and still == pending and lines_ == {1, 2, 4}
    # the receipts arrive, the regular unit is published and checked: the rows are released (their lines, in order) and nothing is pending
    bench.reconnect()
    bench.publish()
    SP.unit_admissions(bench.workspace)
    released, still, lines_, _restate = PI._gate_local(idx, ctx, ledger, [])
    assert [ln for ln, _o, _n, _r in released] == [1, 2, 4] and still == {} and lines_ == set()
    assert [r["fetch_id"] for _ln, _o, _n, r in released] == ["f1", "f2", "f2"]
    # a decision log without them while they wait
    assert [ln for ln, _r in idx.run_rows(ledger, run, skip_lines={1, 2, 4})] == []
    assert [ln for ln, _r in idx.run_rows(ledger, run)] == [1, 2, 4]
    idx.rollback()
    idx.close()


def test_the_dataset_intake_loads_the_regular_unit_for_a_row_processed_locally(bench, tmp_path):
    from coprepan.csd import press_incremental as PI
    from coprepan.csd.work_index import WorkIndex

    run = bench.closed_run(1)
    bench.publish()
    bench.reconnect()
    bench.publish()
    SP.unit_admissions(bench.workspace)
    ctx = types.SimpleNamespace(SP=SP, workspace=bench.workspace)
    idx = WorkIndex(tmp_path / "index.db")
    idx.begin()
    PI._load_unit(idx, ctx, {"intake_id": INTAKE, "run_id": run, "unit_sha256": "a" * 64, "raw_basis": "LOCAL_VERIFIED"})
    sha = sha256_file(bench.regular_path(run))[0]
    assert idx.db.execute("SELECT unit_sha256 FROM units").fetchall() == [(sha,)]
    assert idx.db.execute("SELECT count(*) FROM loc WHERE source='unit'").fetchone()[0] == 2
    idx.rollback()
    idx.close()


def _gate_bench(bench, tmp_path, lines):
    from coprepan.csd.work_index import WorkIndex

    ledger = tmp_path / "processing.jsonl"
    ledger.write_text("".join(json.dumps(r) + "\n" for r in lines), encoding="utf-8")
    ctx = types.SimpleNamespace(SP=SP, workspace=bench.workspace)
    idx = WorkIndex(tmp_path / "index.db")
    idx.begin()
    rows, _cursor, _blocks = idx.read_new(ledger)
    idx.db.executemany("INSERT INTO lrows(line, offset, length, run_id, fetch_id) VALUES (?,?,?,?,?)",
                       [(ln, off, n, r.get("run_id"), r.get("fetch_id")) for ln, off, n, r in rows])
    return ctx, idx, ledger, rows


def test_a_later_row_supersedes_a_held_local_row_which_is_dropped_never_applied(bench, tmp_path):
    """#13: the held line of a fetch whose regular unit is not admitted is not applied when a later row of the fetch is."""
    from coprepan.csd import press_incremental as PI

    run = bench.closed_run(1)
    bench.publish()                                                         # a local unit only: no regular unit file, nothing admitted
    local = {"intake_id": INTAKE, "run_id": run, "unit_sha256": "a" * 64, "raw_basis": "LOCAL_VERIFIED"}
    lines = [_ledger_row("f1", run, delivery=local), _ledger_row("g1", "acq1-legacy"), _ledger_row("f1", "acq1-legacy", state="FAILED")]
    ctx, idx, ledger, rows = _gate_bench(bench, tmp_path, lines)
    take, pending, skip, restate = PI._gate_local(idx, ctx, ledger, rows)       # one batch: the local row, then a later non-local row of its fetch
    assert [ln for ln, _o, _n, _r in take] == [2, 3] and pending == {} and skip == {1} and restate == set()
    assert idx.get("superseded_local") == [1]
    # the next intake: still dropped (the regular unit is still not admitted), still left out of the decision log, nothing to restate
    take, pending, skip, restate = PI._gate_local(idx, ctx, ledger, [])
    assert take == [] and skip == {1} and restate == set()
    # across batches: held in one intake, superseded in the next
    idx.rollback()
    idx.close()
    (tmp_path / "b").mkdir()
    ctx, idx, ledger, rows = _gate_bench(bench, tmp_path / "b", lines)
    _take, pending, _skip, _r = PI._gate_local(idx, ctx, ledger, rows[:1])
    assert pending == {"f1": [1]}
    idx.put("deferred_local", pending)
    take, pending, skip, _r = PI._gate_local(idx, ctx, ledger, [rows[2]])         # the next intake brings the later, non-local row of f1
    assert [ln for ln, _o, _n, _r2 in take] == [3] and pending == {} and skip == {1}
    idx.rollback()
    idx.close()


def test_a_dropped_row_whose_regular_unit_is_admitted_later_is_taken_and_its_run_restated(bench, tmp_path):
    from coprepan.csd import press_incremental as PI

    run = bench.closed_run(1)
    bench.publish()
    local = {"intake_id": INTAKE, "run_id": run, "unit_sha256": "a" * 64, "raw_basis": "LOCAL_VERIFIED"}
    ctx, idx, ledger, rows = _gate_bench(bench, tmp_path, [_ledger_row("f1", run, delivery=local), _ledger_row("f1", "acq1-legacy", state="FAILED")])
    _take, _pending, skip, _restate = PI._gate_local(idx, ctx, ledger, rows)
    assert skip == {1}
    bench.reconnect()
    bench.publish()
    SP.unit_admissions(bench.workspace)
    take, pending, skip, restate = PI._gate_local(idx, ctx, ledger, [])
    assert skip == set() and pending == {} and restate == {run} and idx.get("superseded_local") == []
    idx.rollback()
    idx.close()


def test_a_local_row_whose_regular_unit_is_not_published_is_a_work_index_error_not_a_file_error(bench, tmp_path):
    from coprepan.csd import press_incremental as PI
    from coprepan.csd.work_index import WorkIndex, WorkIndexError

    run = bench.closed_run(1)
    bench.publish()
    assert not bench.regular_path(run).exists()
    ctx = types.SimpleNamespace(SP=SP, workspace=bench.workspace)
    idx = WorkIndex(tmp_path / "index.db")
    idx.begin()
    with pytest.raises(WorkIndexError, match="regular unit of its run is not published"):
        PI._load_unit(idx, ctx, {"intake_id": INTAKE, "run_id": run, "unit_sha256": "a" * 64, "raw_basis": "LOCAL_VERIFIED"})
    idx.rollback()
    idx.close()


def test_the_regular_unit_takes_feed_dates_and_selection_from_the_local_unit_and_the_pin_is_recorded(bench, monkeypatch):
    """#14: processing judged the publication-date rule on the local unit's metadata; the regular unit of the run says the same."""
    run = bench.closed_run(1)
    other = bench.closed_run(2)
    real = IA._unit_items

    def drifting(run_id, delivered, candidate_of, dates, selections):
        items = real(run_id, delivered, candidate_of, dates, selections)
        if bench.drift:
            for item in items:
                item["feed_published"], item["selection"] = ["2099-01-01T00:00:00Z"], {"drift": True}
        return items

    bench.drift = False
    monkeypatch.setattr(IA, "_unit_items", drifting)
    bench.publish()
    local = X.read_local_unit(bench.local_path(run))
    bench.drift = True                                                      # the regular unit's own recomputation would now differ
    bench.reconnect()
    bench.closed_run(3, spool=False)                                        # a run without a local unit is not pinned
    assert sorted(bench.publish()) == sorted([run, other])
    regular = X.read_unit(bench.regular_path(run))
    assert [(i["fetch_id"], i["feed_published"], i["selection"]) for i in regular["items"]] == \
        [(i["fetch_id"], i["feed_published"], i["selection"]) for i in local["items"]]
    assert all(i["selection"] != {"drift": True} for i in regular["items"])
    assert bench.held["local_unit_pinned"][run] == sha256_file(bench.local_path(run))[0]
    assert set(bench.held["local_unit_pinned"]) == {run, other}               # exactly the runs that had a local unit
    assert set(regular) == set(X.UNIT_KEYS)                                 # exchange/v1 untouched: the pin lives in the adaptive state


def test_the_decision_log_of_a_full_build_leaves_out_the_rows_of_a_local_basis(bench):
    run = bench.closed_run(1)
    bench.publish()
    local = {"intake_id": INTAKE, "run_id": run, "unit_sha256": "a" * 64, "raw_basis": "LOCAL_VERIFIED"}
    rows = [_ledger_row("f1", run, delivery=local), _ledger_row("g1", "acq1-legacy")]
    regular = SP.unit_admissions(bench.workspace, check=False, local=False)["regular_runs"]
    assert [r["fetch_id"] for r in rows if SP.row_raw_basis(r, regular) == SP.RAW_PRESERVED] == ["g1"]
    assert SP.row_raw_basis(rows[0], {run}) == "RAW_PRESERVED"


# --- repeated outages ---------------------------------------------------------------------------------------------------------------


def test_repeated_outages_publish_each_unit_once_and_the_catch_up_is_idempotent(bench, monkeypatch):
    first = bench.closed_run(1)
    bench.publish()
    process(bench, monkeypatch)
    second = bench.closed_run(2, items=3)                                   # a second outage, a second run
    bench.publish()
    assert bench.local_path(first).exists() and bench.local_path(second).exists() and bench.held["units_local_published"] == 2
    assert process(bench, monkeypatch)["processed"] == 3 and process(bench, monkeypatch)["processed"] == 0
    bench.reconnect()
    assert sorted(bench.publish()) == sorted([first, second]) and bench.publish() == []
    snapshot = {p.name: p.read_bytes() for p in X.local_units_directory(bench.workspace.root, INTAKE).glob("*.json")}
    bench.reconnect()                                                       # a second catch-up changes nothing
    bench.publish()
    assert {p.name: p.read_bytes() for p in X.local_units_directory(bench.workspace.root, INTAKE).glob("*.json")} == snapshot
    assert process(bench, monkeypatch)["processed"] == 0
    assert set(SP.current_raw_basis(bench.workspace).values()) == {"RAW_PRESERVED"} and len(SP.ledger_rows(bench.workspace)) == 5
