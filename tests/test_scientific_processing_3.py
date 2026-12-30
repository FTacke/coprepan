"""scientific-processing/3 (CPD-0060): closed acquisition runs (``exchange/v1`` units) are processed while their intake still runs;
a unit that is not whole, not authorised or not the bytes it names is refused and asks for a person; the earlier scope's terminal
rows stand; nothing reads an open pack, the request log or the preservation ledger of a running intake; the stock counts a
document once, keeps everything that is not qualified beside it and is written once per state. Synthetic data only."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from coprepan import core_pipeline, exchange as X, scientific_processing as SP, scientific_stock as ST
from coprepan.canonical import sha256_bytes
from coprepan.validation_holdout import HoldoutRuns

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
RUN = "acq1-20261214T110000000000Z-abc"
PACK = "pk1-uy_x-20261214-000"
SCOPE = SP.Scope(version="scientific-processing/3", status="ACTIVE", fetched_from="2026-12-04T00:00:00Z", allow_runs=frozenset(),
                 max_documents=500, threads=1, max_attempts=3, respect_pause=True, respect_quiet=False, admit_completed_intakes=True,
                 admit_units=True, carries=frozenset({"scientific-processing/2"}))


def _holdout(*listed):
    register = HoldoutRuns(listed)
    register.protected_from = datetime(2026, 11, 28, 11, tzinfo=timezone.utc)
    return register


def _unit(run=RUN, intake="in5-test", pack_bytes=b"pack", items=1, **changes):
    listed = [{"fetch_id": f"ft1:{run[-3:]}{i:061d}", "pack_id": PACK, "outlet_id": "uy_x", "requested_url": f"https://x.example/{run}/{i}",
               "fetch_started_at": "2026-12-14T11:00:00Z", "status": 200, "candidate_id": None, "feed_published": ["2026-12-14T09:00:00Z"],
               "selection": None} for i in range(items)]
    unit = {"schema": X.UNIT_SCHEMA, "intake_id": intake, "run_id": run, "authorization_id": "DIA-x", "plan_sha256": "b" * 64,
            "closed_at": "2026-12-14T12:00:00Z", "quarter_scope": {"rule": "quarter-scope/1", "at": "2026-12-14T11:00:00Z"},
            "holdout": False, "verification": {"status": "PASS", "method": X.VERIFICATION_METHOD}, "backup_state": "NOT_YET",
            "counts": {"item_fetches": items, "items_2xx": items, "raw_preserved": items},
            "packs": [{"pack_id": PACK, "sha256": sha256_bytes(pack_bytes), "bytes": len(pack_bytes)}], "items": listed}
    unit.update(changes)
    return unit


@pytest.fixture
def ws(tmp_path, monkeypatch):
    workspace = core_pipeline.Workspace(tmp_path / "ws")
    workspace.packs.mkdir(parents=True)
    (workspace.packs / f"{PACK}.warc.gz").write_bytes(b"pack")
    (workspace.packs / "pk1-uy_x-20261214-001.warc.gz.open").write_bytes(b"being written")
    folder = workspace.root / "intake" / "in5-test"
    (folder / X.UNITS_DIRECTORY).mkdir(parents=True)
    (folder / "state.json").write_text(json.dumps({"intake_id": "in5-test", "status": "RUNNING"}), encoding="utf-8")
    monkeypatch.setattr(SP, "intake_authorizations", lambda root=None: {"in5-test": "DIA-x"})
    monkeypatch.setattr(SP.reservations, "load", lambda: [])
    monkeypatch.setattr(core_pipeline.Workspace, "ledger", lambda self: (_ for _ in ()).throw(AssertionError("preservation ledger read")))
    monkeypatch.setattr(SP, "acquisition_context", lambda w: (_ for _ in ()).throw(AssertionError("request log read")))
    real_scan = SP.pack.scan

    def scan(path, identifier):
        assert not str(path).endswith(".open"), "an open pack was read"
        return real_scan(path, identifier)
    monkeypatch.setattr(SP.pack, "scan", scan)
    return workspace


def test_a_running_unit_intake_does_not_block_and_its_closed_runs_are_due(ws):
    X.write_unit(ws.root, _unit(items=2))
    assert SP.intake_running(ws.root) is None and SP.stale_intake(ws.root, now=NOW.timestamp() + 10**6) is None
    planned = SP.plan(ws, SCOPE, records=[], holdout=_holdout())
    assert planned["units"] == {"admitted": 1, "refused": [], "unchecked": 0}
    assert [r["_pack_id"] for r in planned["due"]] == [PACK, PACK] and planned["due"][0]["_delivery"]["run_id"] == RUN
    assert planned["due"][0]["_acquired"] == {"scope_at": "2026-12-14T11:00:00Z", "feed_published": ["2026-12-14T09:00:00Z"]}


def test_an_unauthorised_a_changed_or_a_listed_holdout_unit_is_refused_or_never_admitted(ws, monkeypatch):
    X.write_unit(ws.root, _unit(run="acq1-20261214T110000000000Z-bad", pack_bytes=b"other"))
    X.write_unit(ws.root, _unit(run="acq1-20261214T120000000000Z-nau", authorization_id="DIA-other"))
    X.write_unit(ws.root, _unit(run="acq1-20261214T130000000000Z-hol"))
    planned = SP.plan(ws, SCOPE, records=[], holdout=_holdout("acq1-20261214T130000000000Z-hol"))
    reasons = sorted(r["reason"][:20] for r in planned["units"]["refused"])
    assert reasons == ["intake in5-test is n", "packs differ from th"] and planned["due"] == []
    # the pack check is made once per unit file and remembered
    monkeypatch.setattr(X, "pack_mismatches", lambda unit, packs: (_ for _ in ()).throw(AssertionError("checked twice")))
    assert len(SP.plan(ws, SCOPE, records=[], holdout=_holdout())["units"]["refused"]) == 2


def test_a_unit_intake_is_read_from_its_units_only_and_a_legacy_pack_that_a_unit_names_is_not_legacy(ws):
    X.write_unit(ws.root, _unit())
    named = SP.unit_admissions(ws)["named_packs"]
    assert SP.legacy_records(ws, named) == [] and named == {PACK}


def test_terminal_rows_of_the_carried_scope_stand_and_a_failure_is_due_again(ws):
    X.write_unit(ws.root, _unit(items=3))
    ids = [r["fetch_id"] for r in SP.plan(ws, SCOPE, records=[], holdout=_holdout())["due"]]
    ledger = SP.ledger_path(ws)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    rows = [{"fetch_id": ids[0], "scope_version": "scientific-processing/2", "state": "DONE_ANNOTATED", "run_id": RUN, "outlet_id": "uy_x"},
            {"fetch_id": ids[1], "scope_version": "scientific-processing/3", "state": "FAILED", "run_id": RUN, "outlet_id": "uy_x"},
            {"fetch_id": ids[2], "scope_version": "scientific-processing/1", "state": "DONE_ANNOTATED", "run_id": RUN, "outlet_id": "uy_x"}]
    ledger.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert [r["fetch_id"] for r in SP.plan(ws, SCOPE, records=[], holdout=_holdout())["due"]] == ids[1:]


def test_a_run_takes_a_unit_item_from_its_pack_with_the_units_date_context_and_records_its_delivery(ws, monkeypatch):
    X.write_unit(ws.root, _unit(items=2))
    planned = SP.plan(ws, SCOPE, records=[], holdout=_holdout())
    entries = [type("E", (), {"fetch_id": r["fetch_id"]})() for r in planned["due"]]
    monkeypatch.setattr(SP.pack, "scan", lambda path, identifier: entries if identifier == PACK else [])
    monkeypatch.setattr(SP, "plan", lambda *a, **k: planned)
    seen = []

    def process(record, path, entry, **kw):
        seen.append((path.name, kw["acquired"]))
        return {"fetch_id": record["fetch_id"], "outlet_id": "uy_x", "run_id": record["run_id"], "state": "DONE_NOT_CORE"}
    monkeypatch.setattr(SP, "process_document", process)
    monkeypatch.setattr(__import__("coprepan.editorial_metadata", fromlist=["x"]), "load_section_map", lambda *a: None)
    monkeypatch.setattr(SP.source_monitor, "holds", lambda root=None: [])
    result = SP.run(ws, SCOPE, store_root=ws.root / "layers", regular=True, annotator=object())
    assert result["processed"] == 2 and result["not_found_in_sealed_packs"] == []
    assert seen[0] == (f"{PACK}.warc.gz", planned["due"][0]["_acquired"])
    rows = SP.ledger_rows(ws)
    assert rows[0]["delivery"]["run_id"] == RUN and rows[0]["fetch_started_at"] == "2026-12-14T11:00:00Z"


def test_a_pause_stops_a_run_and_its_documents_stay_due(ws, monkeypatch):
    from coprepan import resource_policy as RP

    X.write_unit(ws.root, _unit(items=2))
    planned = SP.plan(ws, SCOPE, records=[], holdout=_holdout())
    monkeypatch.setattr(SP, "plan", lambda *a, **k: planned)
    monkeypatch.setattr(SP.pack, "scan", lambda path, identifier: [type("E", (), {"fetch_id": r["fetch_id"]})() for r in planned["due"]])
    monkeypatch.setattr(__import__("coprepan.editorial_metadata", fromlist=["x"]), "load_section_map", lambda *a: None)
    monkeypatch.setattr(SP.source_monitor, "holds", lambda root=None: [])
    calls = []

    def process(record, *a, **kw):
        calls.append(record["fetch_id"])
        pause = RP.pause_path(ws.root)
        pause.parent.mkdir(parents=True, exist_ok=True)
        pause.write_text("CO.RA.PAN first", encoding="utf-8")
        return {"fetch_id": record["fetch_id"], "outlet_id": "uy_x", "run_id": record["run_id"], "state": "DONE_NOT_CORE"}
    monkeypatch.setattr(SP, "process_document", process)
    result = SP.run(ws, SCOPE, store_root=ws.root / "layers", regular=True, annotator=object())
    assert result["processed"] == 1 and result["paused"] is True and len(SP.ledger_rows(ws)) == 1


# --- the ledger, parsed once per tick ----------------------------------------------------------------------------------------


def _write_ledger(ws, rows, *, mode="ab", tail=b""):
    path = SP.ledger_path(ws)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open(mode) as out:
        out.write(b"".join((json.dumps(r, sort_keys=True) + "\n").encode("utf-8") for r in rows) + tail)
    return path


def test_a_view_sees_what_was_appended_parses_each_line_once_and_leaves_out_what_no_tick_step_reads(ws, monkeypatch):
    view = SP.LedgerView(SP.ledger_path(ws))
    assert view.rows() == [] and view.sha256 is None
    full = {**_row("a"), "metadata": {"fingerprint": "f"}, "publication_date": {"date": "2026-12-09", "statements": [{"v": "x"}]}}
    path = _write_ledger(ws, [full])
    parsed, real = [], json.loads
    monkeypatch.setattr(SP.json, "loads", lambda text, *a, **k: parsed.append(1) or real(text, *a, **k))
    first = view.rows()
    assert first == [_row("a")] and view.sha256 == sha256_bytes(path.read_bytes())
    _write_ledger(ws, [_row("b")])                                                           # appended by anybody, at any time
    assert [r["fetch_id"] for r in view.rows()] == ["a", "b"] and len(first) == 1 and view.sha256 == sha256_bytes(path.read_bytes())
    assert len(view.rows()) == 2 and len(parsed) == 2
    monkeypatch.undo()
    assert SP.ledger_rows(ws)[0] == full                                                     # the ledger and ledger_rows are unchanged


def test_a_view_reads_a_replaced_or_shortened_ledger_again(ws):
    view = SP.LedgerView(SP.ledger_path(ws))
    _write_ledger(ws, [_row("a"), _row("b")])
    assert len(view.rows()) == 2
    path = _write_ledger(ws, [_row("c")], mode="wb")
    assert [r["fetch_id"] for r in view.rows()] == ["c"] and view.sha256 == sha256_bytes(path.read_bytes())
    _write_ledger(ws, [_row("d"), _row("e"), _row("f")], mode="wb")                          # longer, but not a continuation
    assert [r["fetch_id"] for r in view.rows()] == ["d", "e", "f"]
    path.unlink()
    assert view.rows() == [] and view.sha256 is None


def test_an_incomplete_last_row_raises_every_time_and_is_read_once_it_is_whole(ws):
    view = SP.LedgerView(SP.ledger_path(ws))
    whole = json.dumps(_row("b"), sort_keys=True).encode("utf-8") + b"\n"
    path = _write_ledger(ws, [_row("a")], tail=whole[:20])
    for read in (view.rows, view.rows, lambda: SP.ledger_rows(ws)):
        with pytest.raises(ValueError):
            read()
    with path.open("ab") as out:
        out.write(whole[20:])
    assert [r["fetch_id"] for r in view.rows()] == ["a", "b"] and view.sha256 == sha256_bytes(path.read_bytes())


def test_a_tick_parses_each_ledger_row_once_and_its_stock_holds_the_rows_it_wrote(ws, monkeypatch):
    earlier = [_row(f"old{i}") for i in range(5)]
    _write_ledger(ws, earlier)
    X.write_unit(ws.root, _unit(items=2))
    planned = SP.plan(ws, SCOPE, records=[], holdout=_holdout())
    monkeypatch.setattr(SP, "plan", _planned_from(planned))
    monkeypatch.setattr(SP, "blocked", lambda *a, **k: None)
    monkeypatch.setattr(SP.pack, "scan", lambda path, identifier: [type("E", (), {"fetch_id": r["fetch_id"]})() for r in planned["due"]])
    monkeypatch.setattr(__import__("coprepan.editorial_metadata", fromlist=["x"]), "load_section_map", lambda *a: None)
    monkeypatch.setattr(SP.source_monitor, "holds", lambda root=None: [])
    monkeypatch.setattr(SP, "process_document", lambda record, *a, **k: {
        "fetch_id": record["fetch_id"], "outlet_id": "uy_x", "run_id": record["run_id"], "state": "DONE_NOT_CORE"})
    parsed, real = [], json.loads

    def loads(text, *a, **k):
        if '"fetch_id"' in str(text) and '"scope_version"' in str(text):       # a processing ledger row, not a unit file
            parsed.append(1)
        return real(text, *a, **k)
    monkeypatch.setattr(SP.json, "loads", loads)
    outcome = SP.tick(ws, SCOPE, store_root=ws.root / "layers", annotator=object())
    monkeypatch.undo()
    assert outcome["state"] == "RAN" and outcome["processed"] == 2 and "error" not in outcome["stock"], outcome
    assert len(parsed) == len(earlier) + 2
    stock = json.loads(next(X.stock_directory(ws.root).glob("*.json")).read_text(encoding="utf-8"))
    assert stock["ledger"] == {"rows": 7, "sha256": sha256_bytes(SP.ledger_path(ws).read_bytes())}


def _planned_from(planned):
    """``plan`` with its ledger read kept and the eligibility of the synthetic unit fixed."""
    def plan(workspace, scope, *, ledger=None, view=None, **kwargs):
        rows = view.rows() if view is not None else SP.ledger_rows(workspace, ledger)
        done = SP.last_state(rows, SP.versions_of(scope))
        due = [r for r in planned["due"] if r["fetch_id"] not in done]
        return {**planned, "due": due, "backlog": len(due), "escalated": []}
    return plan


# --- stock ------------------------------------------------------------------------------------------------------------------


def _row(fid, state="DONE_ANNOTATED", outlet="uy_montevideo_portal", doc=None, at="2026-12-10T10:00:00Z", words=500, date="2026-12-09",
         body=None, decision="ACCEPT"):
    return {"fetch_id": fid, "scope_version": "scientific-processing/3", "state": state, "outlet_id": outlet, "run_id": "acq1-r",
            "document_id": doc or f"doc:{fid}", "fetch_started_at": at, "processed_at": "2026-12-10T11:00:00Z",
            "body_canonical_sha256": body, "core": {"decision": decision},
            "publication_date": {"date": date}, "nlp": {"parser_words_by_text_type": {"body": words, "headline": 9}}}


def _planned(due=()):
    return {"due": list(due), "backlog": len(due), "units": {"admitted": 1, "refused": [], "unchecked": 0}, "escalated": []}


def test_the_stock_counts_a_document_once_keeps_the_unqualified_beside_it_and_shows_exact_reuse(ws, monkeypatch):
    rows = [_row("a", doc="d1", at="2026-12-10T09:00:00Z", words=400), _row("b", doc="d1", at="2026-12-11T09:00:00Z", words=450),
            _row("c", body="X"), _row("d", outlet="uy_el_pais", body="X", words=300),
            _row("e", state="DONE_NOT_CORE", decision="UNSURE"), _row("f", state="DONE_NOT_CORE", decision="REJECT"),
            _row("g", outlet="uy_held"), _row("h", date="2026-09-30"), _row("i", state="HELD_PUBLICATION_DATE")]
    holds = [{"outlet_id": "uy_held", "from": "2026-12-01T00:00:00Z"}]
    doc = ST.compute(ws, SCOPE, now=NOW, rows=rows, holds=holds, planned=_planned([{"outlet_id": "uy_el_pais", "run_id": "acq1-s"}] * 3))
    X.validate_stock({**doc, "generated_at": "2026-12-14T12:00:00Z"})
    words = {(r["outlet_id"], r["month"]): (r["body_words"], r["documents"]) for r in doc["rows"]}
    assert words[("uy_montevideo_portal", "2026-12")] == (450 + 500, 2) and words[("uy_el_pais", "2026-12")] == (300, 1)
    side = doc["beside_the_stock"]
    assert side["technical_duplicates"] == 1 and side["held_now"] == 1 and side["held_publication_date"] == 1
    assert side["annotated_published_outside_the_quarter"] == 1 and side["core_decisions"]["UNSURE"] == 1
    assert doc["text_reuse"]["groups"] == 1 and doc["text_reuse"]["cross_outlet_groups"] == 1 and doc["text_reuse"]["subtracted"] is False
    country = {c["country_id"]: c for c in doc["countries"]}
    assert country["uy"]["body_words"] == 1250 and country["uy"]["attainment"] == round(1250 / 2_000_000, 4)
    # CPD-0092: the later of the two copies is named per country (the target leaves it out, the ceiling does not); 2026-Q4
    # keeps its target and has no ceiling
    assert country["uy"]["exact_copy_words"] == 300 and doc["target_body_words_per_country"] == 2_000_000
    assert "ceiling_body_words_per_country" not in doc
    assert X.validate_stock({**doc, "generated_at": "2026-12-14T12:00:00Z"}).exact_copy_words == {"uy": 300}
    pending = {o["outlet_id"]: o for o in doc["outlets"]}["uy_el_pais"]
    assert pending["pending_documents"] == 3 and pending["estimate_flag"] in ("country_fallback", "panel_lower_quartile", "none")
    assert doc["pending"]["documents"] == 3 and "acq1-s" in doc["runs_accounted"]


def test_a_new_quarters_stock_expects_nothing_of_what_was_fetched_before_it(ws):
    """2027-01-01: what was fetched in December and is not processed yet can only count in 2026-Q4, never toward 2027-Q1."""
    now = datetime(2027, 1, 1, 9, 0, tzinfo=timezone.utc)
    due = [{"outlet_id": "uy_el_pais", "run_id": "acq1-old", "fetch_started_at": "2026-12-31T09:00:00.000000Z"},
           {"outlet_id": "uy_el_pais", "run_id": "acq1-new", "fetch_started_at": "2027-01-01T08:00:00.000000Z"},
           # 2026 in UTC and already 2027 where the clock is furthest ahead: still expected
           {"outlet_id": "uy_el_pais", "run_id": "acq1-edge", "fetch_started_at": "2026-12-31T23:30:00.000000Z"}]
    doc = ST.compute(ws, SCOPE, now=now, rows=[], holds=[], planned=_planned(due))
    assert doc["quarter"] == "2027-Q1" and doc["pending"]["documents"] == 2
    assert doc["target_body_words_per_country"] == 2_500_000 and doc["ceiling_body_words_per_country"] == 3_000_000
    assert {o["outlet_id"]: o["pending_documents"] for o in doc["outlets"]} == {"uy_el_pais": 2}
    assert {"acq1-old", "acq1-new", "acq1-edge"} <= set(doc["runs_accounted"])          # none is counted again by a controller


def test_the_previous_quarter_is_closed_while_its_backlog_drains(ws, monkeypatch):
    """What was fetched in December and processed in January counts in the closing snapshot of 2026-Q4, never in the history."""
    december = datetime(2026, 12, 31, 20, tzinfo=timezone.utc)
    january = datetime(2027, 1, 2, 9, tzinfo=timezone.utc)
    due = [{"fetch_id": "ft1:late", "outlet_id": "uy_montevideo_portal", "run_id": "r1", "fetch_started_at": "2026-12-30T10:00:00Z"},
           {"fetch_id": "ft1:new", "outlet_id": "uy_montevideo_portal", "run_id": "r2", "fetch_started_at": "2027-01-02T08:00:00Z"}]
    monkeypatch.setattr(SP, "plan", _planned_from(_planned(due)))
    _write_ledger(ws, [_row("ft1:a", date="2026-12-09")])
    assert ST.write_closing(ws, SCOPE, now=january)["reason"] == "no stock of the previous quarter"
    ST.write(ws, SCOPE, now=december)
    written = ST.write_closing(ws, SCOPE, now=january)
    assert written["quarter"] == "2026-Q4" and written["pending"]["documents"] == 1          # not the January fetch
    closing = ST.closing_directory(ws.root, "2026-Q4")
    assert [p.parent for p in closing.glob("*.json")] == [closing]
    assert X.read_latest_stock(ws.root, "2026-Q4", now=january)[2].startswith("20261231")   # history untouched
    monkeypatch.setattr(SP, "plan", _planned_from(_planned()))
    drained = ST.write_closing(ws, SCOPE, now=january + timedelta(hours=1))
    assert drained["pending"]["documents"] == 0
    assert ST.write_closing(ws, SCOPE, now=january + timedelta(hours=2))["reason"] == "drained"


def test_an_outlet_with_thirty_processed_documents_has_its_own_yield(ws):
    rows = [_row(f"a{i}", words=600 if i % 2 else 0, state="DONE_ANNOTATED" if i % 2 else "DONE_NOT_CORE") for i in range(40)]
    doc = ST.compute(ws, SCOPE, now=NOW, rows=rows, holds=[], planned=_planned([{"outlet_id": "uy_montevideo_portal", "run_id": "r"}] * 10))
    outlet = doc["outlets"][0]
    assert outlet["estimate_flag"] == "outlet" and outlet["yield_body_words_per_fetched_document"] == 300.0
    assert outlet["expected_additional_body_words"] == 3000


def test_the_stock_is_written_once_per_state_and_read_back_by_acquisition(ws, monkeypatch):
    rows = [_row("a")]
    monkeypatch.setattr(ST, "compute", _fixed(ws, rows))
    first = ST.write(ws, SCOPE, now=NOW)
    assert first["written"] and ST.write(ws, SCOPE, now=NOW + timedelta(minutes=10))["written"] is None
    assert ST.write(ws, SCOPE, now=NOW + timedelta(minutes=61))["written"]
    rows.append(_row("b"))
    assert ST.write(ws, SCOPE, now=NOW + timedelta(minutes=62))["written"]
    stock, status, _ = X.read_latest_stock(ws.root, "2026-Q4", now=NOW + timedelta(minutes=63))
    assert status == X.FRESH and stock.words[("uy", "uy_montevideo_portal", "2026-12")] == 1000
    assert len(list(X.stock_directory(ws.root).glob("*.json"))) == 3


def _fixed(ws, rows):
    real = ST.compute

    def compute(workspace, scope, now=None, planned=None, view=None):
        return real(ws, SCOPE, now=now, rows=list(rows), holds=[], planned=_planned())
    return compute


def test_a_refused_unit_asks_for_a_person_and_the_stock_is_written_only_after_a_run(ws, monkeypatch):
    calls = []
    monkeypatch.setattr(ST, "write", lambda *a, **k: calls.append(1) or {"written": "x"})
    refused = {"admitted": 0, "refused": [{"unit": "u", "reason": "packs differ"}], "unchecked": 0}
    monkeypatch.setattr(SP, "run", lambda *a, **k: {"started": True, "processed": 0, "states": {}, "backlog_before": 0, "seconds": 0.0,
                                                   "units": refused})
    outcome = SP.tick(ws, SCOPE, store_root=ws.root / "layers")
    assert outcome["needs_a_person"] and calls == [1]
    monkeypatch.setattr(SP, "run", lambda *a, **k: {"started": False, "reason": "PAUSE_IO"})
    assert SP.tick(ws, SCOPE, store_root=ws.root / "layers")["state"] == "BLOCKED" and calls == [1]
    monkeypatch.setattr(SP, "run", lambda *a, **k: {"started": True, "processed": 0, "states": {}, "backlog_before": 0, "seconds": 0.0,
                                                   "units": {"admitted": 1, "refused": [], "unchecked": 0}})
    assert not SP.tick(ws, SCOPE, store_root=ws.root / "layers")["needs_a_person"] and calls == [1, 1]
