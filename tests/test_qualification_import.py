"""The admission of closed qualification runs into regular scientific processing (``coprepan.qualification_import``, PROPOSED): which
fetches a unit may name, and that nothing else gets through. Synthetic data under ``tmp_path`` only: no network, no workspace, no
production ledger. Every gate of the design has a test that fails when the gate is removed."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from coprepan import core_pipeline, exchange as X, qualification_import as Q, scientific_processing as SP
from coprepan.canonical import sha256_bytes
from coprepan.validation_holdout import HoldoutRuns

REPO = Path(__file__).resolve().parents[1]
RUN = "acq1-20261217T164056479982Z-aaaaaaaaaaaa"
OTHER_RUN = "acq1-20261217T172142133931Z-bbbbbbbbbbbb"
PACK = "pk1-uy_x-20261217-000"
PACK_BYTES = b"sealed pack bytes of the synthetic qualification"
PACK_SHA = sha256_bytes(PACK_BYTES)
DOA, DIA, INTAKE = "DOA-2026-12-17-1", "DIA-2026-12-19-9", "qi9-20261219-qualification"
FROM = "2026-12-08T00:00:00Z"


def _fid(n: int, run: str = RUN) -> str:
    return f"ft1:{run[-4:]}{n:060d}"


def _fetch(n: int, *, run=RUN, kind="item", outcome="FETCHED", status=200, outlet="uy_x", at="2026-12-17T16:50:00Z") -> Q.FetchFact:
    return Q.FetchFact(_fid(n, run), run, outlet, kind, outcome, status, f"https://x.example/{run[-4:]}/{n}", at, f"{outlet}:cand:{n}",
                       ("2026-12-17T09:00:00Z",))


def _kept(n: int, *, run=RUN, pack=PACK, sha=PACK_SHA, state="RAW_PRESERVED") -> Q.PreservationFact:
    return Q.PreservationFact(state, pack, "preservation/raw/uy/uy_x/" + pack + ".warc.gz" if state == "RAW_PRESERVED" else None, sha)


def _pack(pack=PACK, *, states=("RAW_PRESERVED",), runs=(RUN,), sealed=True, sha=PACK_SHA, size=len(PACK_BYTES)) -> Q.PackFact:
    return Q.PackFact(pack, frozenset(states), frozenset(runs), sealed, sha if sealed else None, size if sealed else None)


def _run(run=RUN, status="COMPLETED", doa=DOA, baseline="c" * 64) -> Q.RunSpec:
    return Q.RunSpec(run, "qa-9", doa, baseline, status, "2026-12-17T16:57:54Z")


def _view(fetches, preservation=None, packs=None, **changes) -> Q.View:
    preservation = preservation if preservation is not None else {f.fetch_id: _kept(0) for f in fetches if f.fetch_kind == "item"}
    base = dict(fetches=tuple(fetches), preservation=preservation, packs=packs if packs is not None else {PACK: _pack()}, processed={},
                holdout_listed=frozenset(), reserved=lambda fetch: None, holds=(), fetched_from=FROM)
    base.update(changes)
    return Q.View(**base)


def _plan(view, run=None, **kw):
    return Q.classify([run or _run()], view, **kw)[0]


def _reasons(plan):
    return {c.fetch.fetch_id: c.reason for c in plan.items}


RECORDED = {INTAKE: DIA}
NAMED = {DIA: frozenset({DOA})}


def _auth(plans, **kw):
    args = dict(intake_id=INTAKE, authorization_id=DIA, recorded=RECORDED, adopted_by=NAMED, adopt=[DOA])
    args.update(kw)
    return Q.check_authorization(plans, **args)


def _write(plans, view, out, **kw):
    args = dict(intake_id=INTAKE, authorization_id=DIA, checked_at="2026-12-19T10:00:00Z", forbidden=[])
    args.update(kw)
    return Q.write_units(plans, view, out, **args)


# --- gate 1: only fully preserved and verified raw data ------------------------------------------------------------------------


def test_a_pending_item_is_never_delivered_and_blocks_the_whole_run_unit(tmp_path):
    fetches = [_fetch(1), _fetch(2)]
    pending = _kept(2, state="PRESERVATION_PENDING", pack="pk1-uy_x-20261217-001")
    view = _view(fetches, {_fid(1): _kept(1), _fid(2): pending}, {PACK: _pack(), "pk1-uy_x-20261217-001": _pack("pk1-uy_x-20261217-001", states=("PRESERVATION_PENDING",), sealed=False)})
    plan = _plan(view)
    assert _reasons(plan) == {_fid(1): Q.CANDIDATE, _fid(2): Q.PENDING}
    assert plan.problems == ("run_has_unverified_items",) and not plan.unit_ready and plan.admissible == ()
    results = _write([plan], view, tmp_path / "out")
    assert results[0]["state"] == "NOT_READY" and not (tmp_path / "out").exists()      # the preserved sibling waits: a unit is write-once
    assert Q.census([plan])["totals"]["waiting_for_run"] == 1


@pytest.mark.parametrize("state", ["FETCHED", "RAW_VERIFIED", "PRESERVATION_PENDING"])
def test_every_unfinished_preservation_state_is_pending(state):
    plan = _plan(_view([_fetch(1)], {_fid(1): _kept(1, state=state)}))
    assert _reasons(plan) == {_fid(1): Q.PENDING}


def test_a_pack_holding_a_pending_fetch_is_not_trusted_even_for_its_preserved_items():
    view = _view([_fetch(1)], packs={PACK: _pack(states=("RAW_PRESERVED", "PRESERVATION_PENDING"))})
    assert _reasons(_plan(view)) == {_fid(1): Q.PACK_NOT_FULLY_PRESERVED}


def test_the_sealed_pack_must_be_the_one_the_ledger_verified():
    assert _reasons(_plan(_view([_fetch(1)], packs={PACK: _pack(sha="d" * 64)}))) == {_fid(1): Q.PACK_DIGEST}
    assert _reasons(_plan(_view([_fetch(1)], packs={PACK: _pack(sealed=False)}))) == {_fid(1): Q.PACK_NOT_SEALED}
    assert _reasons(_plan(_view([_fetch(1)], packs={}))) == {_fid(1): Q.PACK_UNKNOWN}


def test_a_pack_shared_with_another_run_is_refused():
    assert _reasons(_plan(_view([_fetch(1)], packs={PACK: _pack(runs=(RUN, OTHER_RUN))}))) == {_fid(1): Q.PACK_SHARED}


def test_raw_preserved_without_a_promotion_record_is_not_enough():
    bare = Q.PreservationFact("RAW_PRESERVED", PACK, None, PACK_SHA)
    assert _reasons(_plan(_view([_fetch(1)], {_fid(1): bare}))) == {_fid(1): Q.RECORD_INCOMPLETE}


def test_a_run_that_did_not_complete_or_has_no_frozen_baseline_gets_no_unit():
    view = _view([_fetch(1)])
    assert _plan(view, _run(status="FAILED")).problems == ("run_not_completed",)
    assert _plan(view, _run(baseline=None)).problems == ("run_without_frozen_baseline",)


# --- gate 3 and 6: what is not an item, a 2xx, new intake, or a document of the regular path ------------------------------------


def test_only_item_2xx_fetched_documents_are_candidates_and_the_rest_is_counted_by_reason():
    fetches = [_fetch(1), _fetch(2, kind="channel_document"), _fetch(3, status=404), _fetch(4, status=None), _fetch(5, outcome="DENIED"),
               _fetch(6, status=299), _fetch(7, status=300)]
    assert _reasons(_plan(_view(fetches))) == {
        _fid(1): Q.CANDIDATE, _fid(2): Q.NOT_ITEM, _fid(3): Q.NON_2XX, _fid(4): Q.NON_2XX, _fid(5): Q.NOT_FETCHED, _fid(6): Q.CANDIDATE,
        _fid(7): Q.NON_2XX}


def test_no_backfill_before_the_scopes_fetched_from():
    assert _reasons(_plan(_view([_fetch(1, at="2026-12-07T23:59:59Z"), _fetch(2), _fetch(3, at="2026-12-08T00:00:00Z")]))) == {
        _fid(1): Q.BEFORE_SCOPE, _fid(2): Q.CANDIDATE, _fid(3): Q.CANDIDATE}


def test_a_reserved_document_is_delivered_flagged_because_the_regular_plan_applies_the_reservation_itself():
    plan = _plan(_view([_fetch(1), _fetch(2)], reserved=lambda f: ("R-1", "*") if f.fetch_id == _fid(2) else None))
    assert _reasons(plan) == {_fid(1): Q.CANDIDATE, _fid(2): Q.CANDIDATE} and [c.reserved for c in plan.items] == [None, "R-1"]
    assert Q.census([plan])["totals"]["of_which_reserved_now"] == 1


def test_a_listed_holdout_run_is_never_delivered():
    plan = _plan(_view([_fetch(1), _fetch(2, kind="channel_document")], holdout_listed=frozenset({RUN})))
    assert set(_reasons(plan).values()) == {Q.HOLDOUT_LISTED} and not plan.unit_ready


def test_the_census_puts_every_fetch_in_exactly_one_bucket():
    fetches = [_fetch(1), _fetch(2), _fetch(3, kind="channel_document"), _fetch(4, status=500), _fetch(5)]
    pres = {_fid(1): _kept(1), _fid(2): _kept(2), _fid(4): _kept(4), _fid(5): _kept(5, state="PRESERVATION_PENDING")}
    plans = Q.classify([_run()], _view(fetches, pres, processed={_fid(2): "DONE_ANNOTATED"}))
    report = Q.census(plans)
    t = report["totals"]
    left = sum(v for k, v in t.items() if k.startswith("left_out:"))
    assert t["fetches"] == 5 == t.get("deliverable_now", 0) + t.get("waiting_for_run", 0) + left
    assert t["waiting_for_run"] == 1 and t["left_out:pending_preservation"] == 1 and t["left_out:already_in_scientific_ledger"] == 1
    assert sum(sum(v for k, v in o.items() if k != "fetches") for o in report["outlets"].values()) == 5


# --- gate 4: no double processing, idempotence ---------------------------------------------------------------------------------


@pytest.mark.parametrize("state", ["DONE_ANNOTATED", "DONE_NOT_CORE", "HELD_SCIENTIFIC", "HELD_PUBLICATION_DATE", "FAILED", "ESCALATED"])
def test_a_fetch_with_any_row_in_the_scientific_ledger_is_never_delivered(state):
    plan = _plan(_view([_fetch(1), _fetch(2)], processed={_fid(1): state}))
    assert _reasons(plan) == {_fid(1): Q.ALREADY_PROCESSED, _fid(2): Q.CANDIDATE}


def test_a_run_whose_every_item_is_processed_has_nothing_to_deliver(tmp_path):
    view = _view([_fetch(1)], processed={_fid(1): "DONE_NOT_CORE"})
    plan = _plan(view)
    assert not plan.unit_ready and _write([plan], view, tmp_path / "out")[0]["state"] == "NOTHING_TO_DELIVER"
    assert not (tmp_path / "out").exists()


def test_building_twice_writes_one_unit_and_the_second_build_changes_nothing(tmp_path):
    view = _view([_fetch(1), _fetch(2)])
    plan = _plan(view)
    out = tmp_path / "out"
    first = _write([plan], view, out)
    path = Path(first[0]["path"])
    before = path.read_bytes()
    second = _write([plan], view, out, checked_at="2026-12-20T08:00:00Z")           # another instant of checking
    assert (first[0]["state"], second[0]["state"]) == ("WRITTEN", "UNCHANGED") and path.read_bytes() == before
    assert sorted(p.name for p in path.parent.iterdir()) == [f"{RUN}.json"]


def test_a_unit_that_exists_with_other_content_is_a_conflict_and_is_not_rewritten(tmp_path):
    out = tmp_path / "out"
    first = _write([_plan(_view([_fetch(1)]))], _view([_fetch(1)]), out)
    path = Path(first[0]["path"])
    before = path.read_bytes()
    bigger = _view([_fetch(1), _fetch(2)])
    again = _write([_plan(bigger)], bigger, out)
    assert again[0]["state"] == "CONFLICT" and path.read_bytes() == before


# --- gate 2: authorised origin -------------------------------------------------------------------------------------------------


def test_an_intake_authorisation_that_is_not_recorded_refuses_the_batch_before_a_byte_is_written(tmp_path):
    view = _view([_fetch(1)])
    plans = [_plan(view)]
    for recorded in ({}, {INTAKE: "DIA-other"}, {"other-intake": DIA}):
        auth = _auth(plans, recorded=recorded)
        assert auth["unit"], recorded
        with pytest.raises(Q.ImportRefused, match="authorisation"):
            _write(plans, view, tmp_path / "out", authorization=auth)
    assert not (tmp_path / "out").exists()


def test_the_record_must_name_every_adopted_operator_authorisation_and_every_run_must_be_one_of_them(tmp_path):
    view = _view([_fetch(1)])
    plans = [_plan(view, _run(doa="DOA-2026-12-17-2"))]
    assert _auth(plans, adopted_by={DIA: frozenset()})["unit"] == [f"{DOA} is not named in the record {DIA}"]
    assert _auth(plans, adopt=[])["unit"] == ["no operator authorisation (DOA-*) is named as adopted"]
    auth = _auth(plans)                                    # the record names DOA-1; this run was made under DOA-2
    assert auth["unit"] == [] and auth["runs"][RUN] == ["operator authorisation 'DOA-2026-12-17-2' is not adopted"]
    results = _write(plans, view, tmp_path / "out", authorization=auth)
    assert results[0]["state"] == "REFUSED" and not (tmp_path / "out").exists()


def test_an_intake_id_that_is_no_directory_name_is_refused():
    assert _auth([_plan(_view([_fetch(1)]))], intake_id="../x", recorded={"../x": DIA})["unit"][0].startswith("intake id not usable")


# --- held outlets ---------------------------------------------------------------------------------------------------------------


HOLD = [{"hold_id": "SH-t", "outlet_id": "uy_x", "from": "2000-01-01T00:00:00Z", "to": None, "kind": "scientific_deferral"}]


def test_a_held_outlet_is_delivered_for_the_regular_tick_to_label_unless_it_is_asked_to_leave_it_out():
    view = _view([_fetch(1), _fetch(2, outlet="uy_y")], holds=tuple(HOLD))
    plan = _plan(view)
    assert _reasons(plan) == {_fid(1): Q.CANDIDATE, _fid(2): Q.CANDIDATE} and [c.held for c in plan.items] == ["SH-t", None]
    assert Q.census([plan])["runs"][0]["of_which_held_label"] == 1
    kept = _plan(view, exclude_held=True)
    assert _reasons(kept) == {_fid(1): Q.HELD, _fid(2): Q.CANDIDATE} and kept.unit_ready and len(kept.candidates) == 1


# --- the unit ------------------------------------------------------------------------------------------------------------------


def test_the_rendered_unit_is_exactly_the_exchange_v1_contract(tmp_path):
    fetches = [_fetch(1), _fetch(2), _fetch(3, kind="channel_document"), _fetch(4, status=404)]
    view = _view(fetches)
    unit = Q.render_unit(_plan(view), view, intake_id=INTAKE, authorization_id=DIA, checked_at="2026-12-19T10:00:00Z")
    assert set(unit) == set(X.UNIT_KEYS) and all(set(i) == set(X.ITEM_KEYS) for i in unit["items"])
    assert unit["counts"] == {"item_fetches": 3, "items_2xx": 2, "raw_preserved": 2}       # three item fetches, two delivered
    assert unit["packs"] == [{"pack_id": PACK, "sha256": PACK_SHA, "bytes": len(PACK_BYTES)}]
    assert unit["plan_sha256"] == "c" * 64 and unit["closed_at"] == "2026-12-17T16:57:54Z" and unit["holdout"] is False
    assert unit["verification"] == {"status": "PASS", "method": X.VERIFICATION_METHOD, "checked_at": "2026-12-19T10:00:00Z"}
    X.validate_unit(unit)
    written = Path(_write([_plan(view)], view, tmp_path / "out")[0]["path"])
    assert X.read_unit(written) == unit and written == tmp_path / "out" / "intake" / INTAKE / "units" / f"{RUN}.json"


def test_a_run_that_is_not_unit_ready_cannot_be_rendered():
    view = _view([_fetch(1)], {_fid(1): _kept(1, state="PRESERVATION_PENDING")})
    with pytest.raises(Q.ImportRefused, match="not unit-ready"):
        Q.render_unit(_plan(view), view, intake_id=INTAKE, authorization_id=DIA, checked_at="2026-12-19T10:00:00Z")


def test_the_unit_is_admitted_by_regular_processing_exactly_as_every_other_unit(tmp_path, monkeypatch):
    """The proposed unit, copied into a synthetic workspace, goes through ``scientific_processing.plan`` -- the holdout protection by
    start time, which keeps the run out today, is lifted by the unit and by nothing else; a processed fetch is not due again."""
    workspace = core_pipeline.Workspace(tmp_path / "ws")
    workspace.packs.mkdir(parents=True)
    (workspace.packs / f"{PACK}.warc.gz").write_bytes(PACK_BYTES)
    view = _view([_fetch(1), _fetch(2)])
    out = tmp_path / "out"
    _write([_plan(view)], view, out)
    scope = SP.Scope(version="scientific-processing/3", status="ACTIVE", fetched_from=FROM, allow_runs=frozenset(), max_documents=500,
                     threads=1, max_attempts=3, respect_pause=True, respect_quiet=False, admit_completed_intakes=True, admit_units=True,
                     carries=frozenset({"scientific-processing/2"}))
    holdout = HoldoutRuns(())
    from datetime import datetime, timezone
    holdout.protected_from = datetime(2026, 11, 28, 11, tzinfo=timezone.utc)
    monkeypatch.setattr(SP.reservations, "load", lambda *a: [])
    monkeypatch.setattr(SP, "intake_authorizations", lambda root=None: dict(RECORDED))
    plain = SP.plan(workspace, scope, records=[], holdout=holdout)
    assert plain["due"] == [] and plain["units"]["admitted"] == 0                      # nothing is admitted without the unit
    (workspace.root / "intake" / INTAKE / "units").mkdir(parents=True)
    source = out / "intake" / INTAKE / "units" / f"{RUN}.json"
    (workspace.root / "intake" / INTAKE / "units" / source.name).write_bytes(source.read_bytes())
    planned = SP.plan(workspace, scope, records=[], holdout=holdout)
    assert planned["units"] == {"admitted": 1, "refused": [], "unchecked": 0}
    assert [r["fetch_id"] for r in planned["due"]] == [_fid(1), _fid(2)] and planned["due"][0]["_pack_id"] == PACK
    # a different authorisation in the repository: the unit is refused, as for any unit
    monkeypatch.setattr(SP, "intake_authorizations", lambda root=None: {INTAKE: "DIA-other"})
    assert SP.plan(workspace, scope, records=[], holdout=holdout)["units"]["refused"][0]["reason"].startswith("intake ")
    # once a fetch has a row it is not due, and a new build delivers nothing for it
    monkeypatch.setattr(SP, "intake_authorizations", lambda root=None: dict(RECORDED))
    ledger = SP.ledger_path(workspace)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(json.dumps({"fetch_id": _fid(1), "scope_version": "scientific-processing/3", "state": "DONE_ANNOTATED", "run_id": RUN,
                                  "outlet_id": "uy_x"}) + "\n", encoding="utf-8")
    assert [r["fetch_id"] for r in SP.plan(workspace, scope, records=[], holdout=holdout)["due"]] == [_fid(2)]
    rebuilt = _plan(_view([_fetch(1), _fetch(2)], processed={_fid(1): "DONE_ANNOTATED"}))
    assert [c.fetch.fetch_id for c in rebuilt.candidates] == [_fid(2)]


# --- nothing is written into the workspace or the repository ---------------------------------------------------------------------


def test_an_output_directory_inside_the_workspace_or_the_repository_is_refused(tmp_path):
    workspace = tmp_path / "ws"
    workspace.mkdir()
    repository = tmp_path / "repo"
    repository.mkdir()
    view = _view([_fetch(1)])
    plans = [_plan(view)]
    for bad in (workspace, workspace / "intake" / "x", workspace / ".." / "ws" / "units", repository / "tmp"):
        with pytest.raises(Q.ImportRefused, match="outside the workspace"):
            _write(plans, view, bad, forbidden=[workspace, repository])
    assert list(workspace.iterdir()) == [] and list(repository.iterdir()) == []
    assert _write(plans, view, tmp_path / "elsewhere", forbidden=[workspace, repository])[0]["state"] == "WRITTEN"


def test_the_command_refuses_an_output_inside_the_workspace_and_a_missing_workspace(tmp_path, capsys):
    spec = importlib.util.spec_from_file_location("qualification_import_under_test", REPO / "scripts" / "qualification_import.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    workspace = tmp_path / "ws"
    workspace.mkdir()
    args = ["build-unit", "--runtime", str(workspace), "--out", str(workspace / "units"), "--intake-id", INTAKE, "--authorization-id", DIA,
            "--adopt-doa", DOA]
    assert module.main(args) == 3 and "outside the workspace" in capsys.readouterr().err
    assert list(workspace.iterdir()) == []
    assert module.main(["census", "--runtime", str(tmp_path / "nope")]) == 1


# --- the loader reads, never opens a pending pack, never writes ------------------------------------------------------------------


def test_the_loader_opens_only_fully_preserved_sealed_packs_and_writes_nothing(tmp_path, monkeypatch):
    from coprepan import http_acquisition, pack as pack_module, reservations, source_monitor

    workspace = core_pipeline.Workspace(tmp_path / "ws")
    workspace.packs.mkdir(parents=True)
    good, bad = "pk1-uy_x-20261217-000", "pk1-uy_x-20261217-001"
    (workspace.packs / f"{good}.warc.gz").write_bytes(PACK_BYTES)
    (workspace.packs / f"{bad}.warc.gz").write_bytes(b"never to be read")
    ledger = workspace.ledger()
    for n, (pack, final) in enumerate([(good, "RAW_PRESERVED"), (bad, "PRESERVATION_PENDING")], start=1):
        subject = _fid(n)
        ledger.transition(subject, "DISCOVERED", details={"channel_id": "uy_x:ch:rss_001", "run_id": RUN})
        ledger.transition(subject, "FETCH_PLANNED", details={"run_id": RUN})
        ledger.transition(subject, "FETCHED", details={"pack_id": pack, "failure_reason": "not_applicable"})
        ledger.transition(subject, "RAW_VERIFIED", details={"pack_id": pack, "pack_sha256": PACK_SHA if pack == good else "e" * 64})
        ledger.transition(subject, "PRESERVATION_PENDING", details={"pack_id": pack})
        if final == "RAW_PRESERVED":
            ledger.transition(subject, "RAW_PRESERVED", details={"pack_id": pack, "master": "preservation/raw/x.warc.gz"})
    rows = [{"event": "FINISHED", "run_id": RUN, "fetch_ids": [_fid(n)], "fetch_kind": "item", "final": "FETCHED", "url": f"https://x.example/{n}",
             "result": {"status": 200}, "candidate_id": f"uy_x:cand:{n}"} for n in (1, 2)]
    monkeypatch.setattr(http_acquisition, "request_rows", lambda w: rows)
    opened = []
    real_sha = Q.sha256_file
    monkeypatch.setattr(Q, "sha256_file", lambda path: (opened.append(Path(path).name), real_sha(path))[1])
    monkeypatch.setattr(pack_module, "scan", lambda path, identifier: [type("E", (), {"fetch_id": _fid(1)})()])
    monkeypatch.setattr(pack_module, "read_fetch_record", lambda path, entry: {"fetch_started_at": "2026-12-17T16:50:00Z"})
    monkeypatch.setattr(reservations, "load", lambda root=None: [])
    monkeypatch.setattr(source_monitor, "holds", lambda root=None: [])
    monkeypatch.setattr(SP, "load_scope", lambda root=None: type("S", (), {"fetched_from": FROM})())
    monkeypatch.setattr("coprepan.validation_holdout.holdout_runs", lambda root=None: HoldoutRuns(()))
    before = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*"))
    view = Q.load_view(workspace.root, tmp_path, [_run()])
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*")) == before        # nothing written
    assert opened == [f"{good}.warc.gz"]                                                           # the pending pack was never opened
    plan = _plan(view)
    assert _reasons(plan) == {_fid(1): Q.CANDIDATE, _fid(2): Q.PENDING} and view.fetches[0].outlet_id == "uy_x"
    assert view.packs[bad].sha256 is None and view.packs[bad].states == {"PRESERVATION_PENDING"}


def test_the_module_names_no_workstation_path_and_never_touches_the_network():
    import re

    for name in ("src/coprepan/qualification_import.py", "scripts/qualification_import.py"):
        text = (REPO / name).read_text(encoding="utf-8")
        imports = "\n".join(line for line in text.splitlines() if re.match(r"\s*(import|from)\s", line))
        assert not re.search(r"\b(socket|urllib|http|requests|httpx|ssl)\b", imports), name
        assert not re.search(r"[A-Za-z]:[\\/]", text), name
