"""The discovery portfolio of 2026-12-17: complete, derived, and claiming nothing it has not been given.

Held here: the transferred research files are byte-identical to their pinned hashes; the committed outputs are what the
builder gives; every one of the 145 known hypotheses, 102 research records and 203 routes is carried once with a
disposition, a next step and its approvals; a hold, a scientific review and a deferral are never given a live
route; no entry is authorised for a request; and a later research file joins by key instead of repeating the work.
The builder reads files only. It is run here on the tracked evidence and writes nothing outside ``tmp_path``.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PORTFOLIO = REPO / "config" / "source_discovery" / "portfolio"
INVENTORY = PORTFOLIO / "portfolio_inventory_2026-12-17.1.json"
PROGRAM = PORTFOLIO / "qualification_program_2026-12-17.1.json"
INPUTS = PORTFOLIO / "inputs.json"
BUILDER = REPO / "scripts" / "build_discovery_portfolio.py"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def builder():
    spec = importlib.util.spec_from_file_location("build_discovery_portfolio_under_test", BUILDER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_transferred_research_files_are_byte_identical_to_their_pins():
    for spec in load(INPUTS)["research_files"]:
        assert hashlib.sha256((REPO / spec["file"]).read_bytes()).hexdigest() == spec["sha256"]
        assert hashlib.sha256((REPO / spec["companion"]).read_bytes()).hexdigest() == spec["companion_sha256"]


def test_committed_outputs_are_what_the_builder_gives():
    recorded = load(INVENTORY)["meta"]["inputs"]
    now = {k: hashlib.sha256((REPO / v["file"]).read_bytes()).hexdigest() for k, v in recorded["repository_evidence"].items()}
    if any(now[k] != v["sha256"] for k, v in recorded["repository_evidence"].items()):
        import pytest
        pytest.skip("an evidence file has changed since this inventory version was built: a version is rebuilt only from its own inputs")
    out = builder().produce()
    assert out, "the builder wrote nothing"
    for rel, text in out.items():
        assert (REPO / rel).read_bytes() == text.encode("utf-8"), f"{rel} differs from a rebuild"


def test_the_reconciliation_with_the_repository_has_no_mismatch():
    inv = load(INVENTORY)
    assert inv["reconciliation"]["mismatches"] == []
    assert len(inv["reconciliation"]["checks"]) >= 26


def test_every_hypothesis_record_and_route_is_carried_once():
    inv = load(INVENTORY)
    assert len(inv["hypotheses"]) == 145 and len({x["outlet_id"] for x in inv["hypotheses"]}) == 145
    assert len(inv["research_records"]) == 102 and len({x["research_id"] for x in inv["research_records"]}) == 102
    assert len(inv["routes"]) == 203 and len({x["url"] for x in inv["routes"]}) == 203
    keys = [e["entry_key"] for sec in ("hypotheses", "research_records", "routes") for e in inv[sec]]
    assert len(keys) == len(set(keys))
    assert Counter(x["finding_class"] for x in inv["research_records"]) == {
        "NEW_SOURCE": 32, "REDISCOVERY": 38, "CHANNEL_ADDITION": 19, "SCIENTIFIC_PROBLEM": 4, "ACCESS_HOLD": 9}
    for x in inv["research_records"]:
        assert x["decision"] and x["next_step"] and x["tranche"] and x["qualification_state"] and x["balance"]["value"]
        assert isinstance(x["approvals_needed"], list)
        assert x["profile_proposal"]["status"] == "PROPOSAL_FROM_RESEARCH_NOT_A_REGISTRY_RECORD"
        assert x["balance"]["words_expected"] == "NOT_YET_MEASURABLE"
    for x in inv["hypotheses"]:
        assert x["ledger_status"] and x["next"] and x["program_ref"]
    rids = {x["research_id"] for x in inv["research_records"]}
    assert all(r["research_id"] in rids for r in inv["routes"])
    assert all(len(x["route_keys"]) >= 0 for x in inv["research_records"])
    assert sum(len(x["route_keys"]) for x in inv["research_records"]) == 203


def test_nothing_is_authorised_probed_or_lifted():
    inv = load(INVENTORY)
    assert all(r["request_authorized"] is False and r["probe_status"] == "NOT_PROBED" for r in inv["routes"])
    blocked = {"HOLD_RESPECTED_NO_PROBE": "BLOCKED_BY_ACCESS_HOLD",
               "SCIENTIFIC_REVIEW_ON_EXISTING_BYTES": "NOT_USEFUL_UNTIL_SCIENTIFIC_REQUALIFICATION",
               "DEFERRED_NO_ACQUISITION": "DEFERRED"}
    by_id = {x["research_id"]: x for x in inv["research_records"]}
    for r in inv["routes"]:
        decision = by_id[r["research_id"]]["decision"]
        if decision in blocked:
            assert r["use"] == blocked[decision]
    assert "G_HOLD" in [g for x in inv["research_records"] if x["decision"] == "HOLD_RESPECTED_NO_PROBE" for g in x["approvals_needed"]]
    for x in inv["research_records"]:
        if x["decision"] in blocked:
            assert not (set(x["approvals_needed"]) & {"G_LIVE", "G_REG", "G_BACKFILL"})
    for h in inv["hypotheses"]:
        if h["ledger_status"] in ("ACCESS_HOLD", "SCIENTIFIC_HOLD", "LEGAL_HOLD"):
            assert h["program_ref"] in ("H_HOLD_RESPECT", "E0_EXISTING_BYTES", "Q1_PANEL_A", "Q2_BREADTH_WEAK5", "Q3_PANEL_B",
                                        "Q3B_BREADTH_B", "Q4_DATE_ARCHIVE_C", "Q5_BREADTH_C"), h["outlet_id"]


def test_every_record_sits_in_exactly_one_tranche_and_the_program_covers_them():
    inv, prog = load(INVENTORY), load(PROGRAM)
    in_program = [e["research_id"] for t in prog["tranches"] for e in t["entries"] if "research_id" in e]
    assert sorted(in_program) == sorted(x["research_id"] for x in inv["research_records"])
    assert [t["tranche"] for t in prog["tranches"]][:2] == ["E0_EXISTING_BYTES", "Q1_PANEL_A"]
    for t in prog["tranches"]:
        assert [e["sequence_in_tranche"] for e in t["entries"]] == sorted(e["sequence_in_tranche"] for e in t["entries"])
    seqs = [e["program_seq"] for t in prog["tranches"] for e in t["entries"]]
    assert seqs == sorted(seqs) and len(seqs) == len(set(seqs))
    # a live candidate never sits under a hold, a scientific review or a deferral
    for t in prog["tranches"]:
        if t["tranche"] in ("E0_EXISTING_BYTES", "H_HOLD_RESPECT", "X_DEFER"):
            assert t["live_candidates"] == 0 and t["request_cap_total_proposed"] == 0
    # the Q4 archive tranche holds only entries with a route that carries a date in its address
    by_id = {x["research_id"]: x for x in inv["research_records"]}
    routes_of = {}
    for r in inv["routes"]:
        routes_of.setdefault(r["research_id"], []).append(r)
    for e in next(t for t in prog["tranches"] if t["tranche"] == "Q4_DATE_ARCHIVE_C")["entries"]:
        assert any(r["use"] == "ARCHIVE_CANDIDATE_Q4" for r in routes_of[e["research_id"]]), e["research_id"]
    assert by_id["CR-R01"]["tranche"] == "E0_EXISTING_BYTES"


def test_the_program_claims_no_authorisation_and_no_invented_number():
    prog = load(PROGRAM)
    assert prog["status"].startswith("PROPOSAL")
    cap = prog["request_cap_precedent"]
    assert cap["requests_per_outlet_incl_robots_and_redirects"] == 18 and cap["article_requests_per_outlet"] == 8
    assert "DOA-2026-11-14-2" in cap["source"]
    for t in prog["tranches"]:
        assert t["request_cap_total_proposed"] == sum(e["request_cap_proposed"] for e in t["entries"])
        assert all(e["request_cap_proposed"] in (0, 18) for e in t["entries"])
    first = prog["first_live_authorization_draft"]
    assert first["request_cap_total_upper_bound"] == 18 * first["outlets_at_most"]
    stages = {s["stage"]: s for s in prog["stage_ladder"]}
    assert [s for s, v in stages.items() if v["network"]] == ["S2", "S3"]


def test_balance_reading_is_ordinal_and_grounded():
    inv = load(INVENTORY)
    for x in inv["research_records"]:
        assert x["balance"]["value"] in ("HIGH", "MEDIUM", "LOW", "NONE_WHILE_BLOCKED", "RECOVERY_OF_BYTES_ALREADY_HELD")
    by_id = {x["research_id"]: x for x in inv["research_records"]}
    assert by_id["MX-R04"]["decision"] == "ADD_ROUTES_CONCENTRATION_LIMITED"   # 100 % of the Mexican stock
    assert by_id["UY-R09"]["decision"] == "ADD_ROUTES_CONCENTRATION_LIMITED"   # 98 % of the Uruguayan stock
    assert by_id["BO-R04"]["profile_proposal"]["publisher_group"] == by_id["BO-R07"]["profile_proposal"]["publisher_group"]
    assert by_id["PR-R05"]["profile_proposal"]["publisher_group"] == by_id["PR-R08"]["profile_proposal"]["publisher_group"]
    assert by_id["HN-R01"]["profile_proposal"]["publisher_group"] == by_id["HN-R03"]["profile_proposal"]["publisher_group"]
    weak = [c["country_id"] for c in inv["country_balance"]][:5]
    assert weak == ["cr", "uy", "ni", "bo", "sv"]


def test_a_later_research_file_joins_by_key_without_repeating_the_work(tmp_path):
    inv = load(INVENTORY)
    keys = {e["entry_key"] for sec in ("hypotheses", "research_records", "routes") for e in inv[sec]}
    path = tmp_path / "older.json"
    older = json.loads(json.dumps(inv))
    older["research_records"] = older["research_records"][:-1]
    changed = older["research_records"][0]
    changed["entry_hash"] = "0" * 16
    path.write_text(json.dumps(older), encoding="utf-8")
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        builder().delta(str(path), json.dumps(inv))
    text = buf.getvalue()
    assert "added 1, changed 1, removed 0" in text
    assert changed["entry_key"] in keys


def test_no_absolute_workstation_path_and_no_network_in_the_builder_or_the_outputs():
    source = BUILDER.read_text(encoding="utf-8")
    for module in ("socket", "requests", "urllib.request", "http.client", "httpx", "subprocess"):
        assert not re.search(rf"^\s*(import|from)\s+{re.escape(module)}\b", source, re.MULTILINE), module
    for path in (BUILDER, INPUTS, INVENTORY, PROGRAM, PORTFOLIO / "reviews_2026-12-17.json"):
        assert not re.search(r"(?<![A-Za-z])[A-Za-z]:[\\/]", path.read_text(encoding="utf-8")), path.name
