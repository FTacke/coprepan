"""intake-controller/5 (CPD-0059): steering by the scientific stock, limits over any 24 hours, closed units. Offline: two
loopback outlets of two countries, a clock that does not wait."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest

from coprepan import canary_driver as D, editorial_metadata, exchange, incremental_check, intake as I, intake_adaptive as IA, recovery
from coprepan import scientific_processing as SP
from coprepan.canonical import record_json
from coprepan.identity import format_instant
from coprepan.storage_roots import StorageRefusal
from test_canary_findings import OTHER_OUTLET, OTHER_WWW, OUTLET, WWW, two_outlets
from test_intake_interleaved import T0, Bench, paced_policy, plan_of, sites  # noqa: F401  (sites: the fixture)
from test_quarter_intake import Killed, paths, selection, serve

REPO = Path(__file__).resolve().parents[1]
NEW = T0 + timedelta(minutes=1)                  # published after the intake started
BEFORE = T0 - timedelta(hours=2)                 # published before it: backlog
LAST_MONTH = T0.replace(day=2)                   # earlier in the quarter
# OUTLET is of country uy, OTHER_OUTLET of country es (test_intake_interleaved.readiness)


def budget(**changes):
    base = dict(duration_seconds=3600 + 120, cycle_seconds=3600, item_requests_per_outlet=720, item_requests_per_outlet_hour=360,
                item_requests_per_origin=800, total_requests=60000, items_per_outlet_cycle=360, backlog_items_per_outlet_cycle=360,
                transport_requests_per_outlet=900, transport_requests_per_origin=1000, clarification_items_per_outlet_cycle=2,
                limit_window_seconds=86400, requests_per_window=20000, target_body_words_per_country=2_000_000)
    return I.IntakeBudget(**{**base, **changes})


def bench(tmp_path, first, second, **changes):
    return Bench(tmp_path, first, second, plan_of(controller=I.CONTROLLER_5, budget=budget(**changes)))


def put_stock(b, words, *, at=T0 - timedelta(minutes=1)):
    """words: {(country, outlet): qualified words of 2026-10}."""
    directory = exchange.stock_directory(b.workspace.root)
    directory.mkdir(parents=True, exist_ok=True)
    document = {"schema": exchange.STOCK_SCHEMA, "quarter": "2026-Q4", "counting_rule": "test", "generated_at": format_instant(at),
                "data_as_of": format_instant(at),
                "rows": [{"country_id": c, "outlet_id": o, "month": "2026-10", "body_words": n, "documents": 1} for (c, o), n in words.items()],
                "outlets": [{"outlet_id": o, "pending_documents": 0, "expected_additional_body_words": 0,
                             "yield_body_words_per_fetched_document": 400} for o in (OUTLET, OTHER_OUTLET)],
                "runs_accounted": []}
    (directory / f"{at.strftime('%Y%m%dT%H%M%SZ')}.json").write_bytes(record_json(document))


def units(b):
    return [exchange.read_unit(path) for path in exchange.unit_files(b.workspace.root, "in3-test")]


def test_what_is_published_after_the_start_comes_first_and_every_run_is_delivered_as_a_closed_unit(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [("/a1", BEFORE), ("/a2", NEW), ("/a3", LAST_MONTH)])
    serve(second, OTHER_WWW, "b", [("/b1", NEW)])
    b = bench(tmp_path, first, second)
    put_stock(b, {})
    state = b.run()
    got = paths(b, OUTLET)
    assert got[0] == "a2" and sorted(got) == ["a1", "a2", "a3"] and paths(b, OTHER_OUTLET) == ["b1"]
    tiers = {r["candidate_id"]: r["tier"] for r in selection(b)}
    assert sorted(tiers.values()) == ["backlog", "backlog", "new", "new"]
    published = units(b)
    assert [u["run_id"] for u in published] == state["run_ids"]
    items = [i for u in published for i in u["items"]]
    assert len(items) == 4 and all(i["status"] == 200 and i["candidate_id"] and i["selection"]["tier"] in tiers.values() for i in items)
    assert all(i["feed_published"] for i in items)
    assert published[0]["quarter_scope"]["rule"] == "quarter-scope/1"
    for unit in published:
        assert exchange.pack_mismatches(unit, b.workspace.packs) == []
    receipt = I.finalize(b.plan, b.state_dir, b.environment)
    checks = {c["check"]: c for c in receipt["verification"]["checks"]}
    assert receipt["verification"]["status"] == "PASS", checks
    assert "in any 24 h" in checks["budget_respected"]["detail"] and checks["every_run_is_delivered"]["status"] == "PASS"
    assert units(b) == published                              # the finalizer rewrote nothing


def test_processing_takes_every_item_of_a_unit_from_its_sealed_pack_while_the_intake_is_unfinished(tmp_path, sites, monkeypatch):
    """The handover with CPD-0060: the units this controller writes are admitted as they are, and nothing else is needed."""
    first, second = sites
    serve(first, WWW, "a", [("/a1", BEFORE), ("/a2", NEW)])
    serve(second, OTHER_WWW, "b", [("/b1", NEW)])
    b = bench(tmp_path, first, second)
    put_stock(b, {})
    state = b.run()
    authorised = {u["intake_id"]: u["authorization_id"] for u in units(b)}
    monkeypatch.setattr(SP, "intake_authorizations", lambda root=None: authorised)
    monkeypatch.setattr(SP.source_monitor, "holds", lambda root=None: [])
    monkeypatch.setattr(editorial_metadata, "load_section_map", lambda *a: None)
    monkeypatch.setattr(SP, "acquisition_context", lambda w: (_ for _ in ()).throw(AssertionError("request log read")))
    seen = []

    def process(record, path, entry, **kw):
        seen.append((record["fetch_id"], kw["acquired"]))
        return {"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "run_id": record["run_id"], "state": "DONE_NOT_CORE"}
    monkeypatch.setattr(SP, "process_document", process)
    scope = SP.Scope(version="scientific-processing/3", status="ACTIVE", fetched_from="2026-01-01T00:00:00Z", allow_runs=frozenset(),
                     max_documents=500, threads=1, max_attempts=3, respect_pause=True, respect_quiet=False,
                     admit_completed_intakes=True, admit_units=True, carries=frozenset())
    result = SP.run(b.workspace, scope, store_root=tmp_path / "layers", regular=True, annotator=object())
    assert result["started"] and result["processed"] == 3 and result["not_found_in_sealed_packs"] == []
    assert result["units"] == {"admitted": len(state["run_ids"]), "refused": [], "unchecked": 0}
    assert sorted(fetch for fetch, _ in seen) == sorted(i["fetch_id"] for u in units(b) for i in u["items"])
    assert all(acquired["scope_at"] and acquired["feed_published"] for _, acquired in seen)
    assert I.finalize(b.plan, b.state_dir, b.environment)["verification"]["status"] == "PASS"


def test_a_line_processing_is_writing_neither_stops_the_intake_nor_is_it_repaired(tmp_path, sites):
    """The workspace check covers the acquisition's record. A half-written row of processing, or a working file with Windows
    line endings, is not damage of it; and a repair must never cut another writer's row."""
    first, second = sites
    serve(first, WWW, "a", [("/a1", NEW)])
    serve(second, OTHER_WWW, "b", [("/b1", NEW)])
    b = bench(tmp_path, first, second)
    put_stock(b, {})
    root = b.workspace.root
    others = {root / "scientific" / "processing.jsonl": b'{"fetch_id": "x"}\n{"fetch_id": "half',
              root / "work" / "session" / "census.jsonl": b'{"a": 1}\r\n',
              root / "review" / "package" / "cases.jsonl": b"not a record\n",
              root / "csd" / "status" / "csd_cycle_log.jsonl": b'{"at": "2026-12-17T09:42:02Z", "outcome": "OK"}\r\n'}
    for path, data in others.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    b.run()
    assert I.finalize(b.plan, b.state_dir, b.environment)["verification"]["status"] == "PASS"
    assert recovery.diagnose(root)["classification"] == recovery.CLEAN
    diagnosis, held = incremental_check.checkpoint(root, None, now=T0 + timedelta(hours=2))
    assert diagnosis["classification"] == recovery.CLEAN
    diagnosis, _ = incremental_check.checkpoint(root, held, now=T0 + timedelta(hours=3))
    assert diagnosis["classification"] == recovery.CLEAN and diagnosis["check"]["mode"] != "full"
    assert recovery.repair(root)["moved_aside"] == []
    assert {path: path.read_bytes() for path in others} == others


def test_the_backlog_goes_to_the_country_that_is_behind(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [(f"/a{k}", BEFORE - timedelta(minutes=k)) for k in range(20)])
    serve(second, OTHER_WWW, "b", [(f"/b{k}", BEFORE - timedelta(minutes=k)) for k in range(20)])
    b = bench(tmp_path, first, second, requests_per_window=288)           # about 11 requests an hour for the backlog
    put_stock(b, {("uy", OUTLET): 300_000})
    state = b.run()
    behind, ahead = len(paths(b, OTHER_OUTLET)), len(paths(b, OUTLET))
    assert behind >= 5 and ahead == 0, (behind, ahead)
    assert state["adaptive"]["stock"]["status"] == exchange.FRESH
    cycle = state["adaptive"]["cycles"][0]
    assert cycle["left_unrequested"]["backlog"] == 40 - behind            # everything not asked is in the account
    assert state["adaptive"]["left"][OUTLET]["backlog"] == 20


def test_new_articles_are_not_held_back_by_the_pace_of_the_backlog(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [(f"/a{k}", NEW) for k in range(15)])
    serve(second, OTHER_WWW, "b", [(f"/b{k}", BEFORE) for k in range(15)])
    b = bench(tmp_path, first, second, requests_per_window=288)
    put_stock(b, {("uy", OUTLET): 300_000})                  # even for the country that is ahead
    b.run()
    assert len(paths(b, OUTLET)) == 15


def test_a_country_above_its_surplus_mark_gets_a_few_new_articles_and_no_backlog(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [(f"/a{k}", NEW) for k in range(6)] + [("/a9", BEFORE)])
    serve(second, OTHER_WWW, "b", [("/b1", BEFORE), ("/b2", BEFORE)])
    b = bench(tmp_path, first, second)
    put_stock(b, {("uy", OUTLET): 2_400_000})
    state = b.run()
    assert len(paths(b, OUTLET)) == 2 and "a9" not in paths(b, OUTLET)
    assert sorted(paths(b, OTHER_OUTLET)) == ["b1", "b2"]
    assert state["adaptive"]["coverage"]["uy"]["level"] == "SURPLUS"


def test_without_a_stock_collection_goes_on_carefully_and_says_so(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [(f"/a{k}", BEFORE) for k in range(20)])
    serve(second, OTHER_WWW, "b", [(f"/b{k}", BEFORE) for k in range(20)])
    b = bench(tmp_path, first, second, requests_per_window=960)          # 38 an hour with a fresh stock, 10 without one
    state = b.run()
    a, bb = len(paths(b, OUTLET)), len(paths(b, OTHER_OUTLET))
    assert 0 < a + bb <= 10 and abs(a - bb) <= 1                          # paced, and shared between the countries
    assert state["adaptive"]["stock"]["status"] == exchange.MISSING
    escalations = (b.state_dir / IA.ESCALATIONS_FILE).read_text(encoding="utf-8").splitlines()
    assert json.loads(escalations[0])["status"] == exchange.MISSING
    assert "ESCALATION" in (b.state_dir / I.LOG_FILE).read_text(encoding="utf-8")


def test_a_limit_of_24_hours_is_not_refilled_by_a_new_process_and_what_it_refuses_stays_in_the_account(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [(f"/a{k}", NEW) for k in range(12)])
    serve(second, OTHER_WWW, "b", [("/b1", NEW)])
    dying = bench(tmp_path, first, second, duration_seconds=2 * 3600 + 120, transport_requests_per_outlet=6)
    put_stock(dying, {})

    def kill():
        if len(dying.items()) >= 3:
            raise Killed()
    dying.environment.still_permitted = kill
    with pytest.raises(Killed):
        dying.run()
    again = bench(tmp_path, first, second, duration_seconds=2 * 3600 + 120, transport_requests_per_outlet=6)
    again.clock = type(dying.clock)(dying.clock())
    again.environment.clock, again.environment.sleep = again.clock, again.clock.sleep
    state = I.run(again.plan, again.state_dir, again.environment)
    used = I.used_from_evidence(again.workspace, state["run_ids"], again.clock())
    assert used["transport_by_outlet"][OUTLET] <= 6
    assert state["adaptive"]["left"][OUTLET]["new"] == 12 - len(paths(again, OUTLET))
    assert [u["run_id"] for u in units(again)] == state["run_ids"]       # the dead process's run is delivered too
    receipt = I.finalize(again.plan, again.state_dir, again.environment)
    assert receipt["verification"]["status"] == "PASS", receipt["verification"]["checks"]
    log = (again.workspace.root / "requests" / "requests.jsonl").read_text(encoding="utf-8")
    assert not [1 for line in log.splitlines() if "intake_budget_exhausted" in line]     # nothing was marked refused


def test_requests_of_an_earlier_run_count_against_the_window(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [(f"/a{k}", NEW) for k in range(12)])
    serve(second, OTHER_WWW, "b", [])
    b = bench(tmp_path, first, second, transport_requests_per_outlet=6)
    put_stock(b, {})
    b.run()
    asked = len(paths(b, OUTLET))
    events = I.used_from_evidence(b.workspace, [], b.clock(), 86400)["events"]          # another intake, hours later
    fetcher = I.IntakeFetcher(budget=b_budget(b), deadline=b.clock() + timedelta(hours=1), used={"events": events},
                              identity=b.environment.identity, gate=None, limits=D.CANARY_LIMITS, clock=b.clock, sleep=b.clock.sleep)
    assert fetcher.window_use(OUTLET) == (asked, 6) and fetcher.total == 0
    assert fetcher.refusal(OUTLET, "item", f"{WWW}/a11") == "intake_budget_exhausted: outlet_transport"
    b.clock.sleep(86400 + 400)
    fetcher.deadline = fetcher.last_decision_at = b.clock() + timedelta(hours=1)
    assert fetcher.refusal(OUTLET, "item", f"{WWW}/a11") is None


def b_budget(b):
    return I.IntakeBudget(**b.plan["budget"])


def test_a_unit_waits_until_its_answers_are_preserved(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [("/a1", NEW)])
    serve(second, OTHER_WWW, "b", [])
    b = bench(tmp_path, first, second)
    put_stock(b, {})

    def away():
        raise StorageRefusal("the share is away")
    b.environment.preservation_root = away
    state = b.run()
    assert paths(b, OUTLET) == ["a1"] and units(b) == [] and state["adaptive"]["unpublished"]
    b.environment.preservation_root = lambda: b.root
    I._finish_open_packs(b.environment, [OUTLET, OTHER_OUTLET], sealed_pending=True)       # what the drain does when the share is back
    receipt = I.finalize(b.plan, b.state_dir, b.environment)
    assert receipt["verification"]["status"] == "PASS", receipt["verification"]["checks"]
    assert sum(len(u["items"]) for u in units(b)) == 1


def test_a_5_plan_states_its_window_and_its_authorisation_the_ceilings_of_24_hours():
    for missing in ("limit_window_seconds", "requests_per_window", "target_body_words_per_country"):
        bad = plan_of(controller=I.CONTROLLER_5, budget=budget(**{missing: 0}))
        with pytest.raises(I.IntakeStopped):
            I.validate_plan(bad, two_outlets(), paced_policy(), {})
    with pytest.raises(I.IntakeStopped, match="no rolling window"):
        I.validate_plan(plan_of(controller=I.CONTROLLER_4, budget=budget()), two_outlets(), paced_policy(), {})
    plan = plan_of(controller=I.CONTROLLER_5, budget=budget())
    assert I.validate_plan(plan, two_outlets(), paced_policy(), {})
    ceilings = {"duration_seconds": 259200, "item_requests_per_outlet": 720, "item_requests_per_outlet_hour": 360,
                "item_requests_per_origin": 800, "total_requests": 60000}
    record = authorization(plan, ceilings)
    with pytest.raises(I.IntakeStopped, match="24 hours"):
        I.check_authorization(record, plan, plan_path="p.json", policy_version=plan["policy_version"], today=T0.date())
    full = {**ceilings, "requests_per_window": 20000, "transport_requests_per_outlet": 900, "transport_requests_per_origin": 1000}
    I.check_authorization(authorization(plan, full), plan, plan_path="p.json", policy_version=plan["policy_version"], today=T0.date())
    with pytest.raises(I.IntakeStopped, match="requests_per_window"):
        I.check_authorization(authorization(plan, {**full, "requests_per_window": 19999}), plan, plan_path="p.json",
                              policy_version=plan["policy_version"], today=T0.date())


def test_the_finalization_waits_while_the_backup_holds_its_lock(tmp_path):
    spec = importlib.util.spec_from_file_location("operator_for_backup", REPO / "scripts" / "intake_operator.py")
    operator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(operator)
    state = tmp_path / "backup" / "state"
    state.mkdir(parents=True)
    assert operator.backup_running({}) is None and operator.backup_running({"BACKUP_STATE": state}) is None
    holder = subprocess.Popen(
        [sys.executable, "-c", "import sys; from coprepan.exclusive import exclusive\n"
                               "with exclusive(sys.argv[1], 'backup run'):\n    print('held', flush=True); sys.stdin.read()", str(state)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env={**os.environ, "PYTHONPATH": str(REPO / "src")})
    try:
        assert holder.stdout.readline().strip() == "held"
        assert "backup is running" in operator.backup_running({"BACKUP_STATE": state})
    finally:
        holder.communicate("", timeout=30)
    assert operator.backup_running({"BACKUP_STATE": state}) is None


def authorization(plan, ceilings):
    from coprepan.canonical import sha256_bytes

    return {"schema": I.AUTHORIZATION_SCHEMA, "authorization_id": "a-test", "kind": I.MODE_DELEGATED_INTAKE, "issued_on": "2026-10-10",
            "issued_by": "operator", "issued_to": "agent", "source": {"commission": "test"}, "valid_until": "2026-10-17",
            "policy_versions": [plan["policy_version"]], "conditions": [],
            "intake": {"intake_id": plan["intake_id"], "plan": "p.json", "plan_sha256": sha256_bytes(record_json(plan)),
                       "ceilings": ceilings, "excluded_outlets": []}}
