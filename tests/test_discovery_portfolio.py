"""The discovery portfolio of 2026-12-17: complete, derived, incrementally extendable, claiming nothing it has not been given.

Held here: the transferred research files are byte-identical to their pinned hashes; the committed outputs are what the
builder gives; every known hypothesis, research record and route of the pinned research files is carried once with a
disposition, a next step and its approvals; a hold, a scientific review and a deferral are never given a live route; no
entry is authorised for a request; a second research file with new and updated records is really processed (joined by key,
only the changed entries differ, new records wait for a tranche); a legitimate change of an evidence file is reported as
drift and does not fail the build, while a wrong claim against unchanged evidence does; regional orientation is a
filterable attribute and neither a special profile nor a reason for a lower priority. Of the delivery of 2026-12-27:
the delivered files are unchanged, the research file is their conversion, every candidate is carried once with one
portfolio status, and nothing held, excluded, admitted or already collected and no news agency is queued for a new
qualification. Of CPD-0080: no candidate is held for a population profile alone, recorded properties are claims of a
closed vocabulary, and the qualification plan stays within its wave size and request caps, puts Mexico and Nicaragua
first and leaves out every outlet on a held address.
The builder reads files only. It is run here on the tracked evidence and on synthetic files in ``tmp_path``.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import importlib.util
import io
import json
import re
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PORTFOLIO = REPO / "config" / "source_discovery" / "portfolio"
INPUTS = PORTFOLIO / "inputs.json"
BUILDER = REPO / "scripts" / "build_discovery_portfolio.py"
CONVERTER = REPO / "scripts" / "convert_deep_discovery_2026_12_27.py"
OUT = "config/source_discovery/portfolio/"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def version() -> str:
    return load(INPUTS)["output_version"]


def inventory_path() -> Path:
    return PORTFOLIO / f"portfolio_inventory_{version()}.json"


def program_path() -> Path:
    return PORTFOLIO / f"qualification_program_{version()}.json"


def builder():
    spec = importlib.util.spec_from_file_location("build_discovery_portfolio_under_test", BUILDER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def raw_research():
    """records, hypotheses and the number of route objects as the pinned research files carry them (later file wins per id)."""
    records, hyps = {}, {}
    for spec in load(INPUTS)["research_files"]:
        doc = load(REPO / spec["file"])
        for c in doc["countries"]:
            for b in c["baseline_outlets"]:
                hyps[b["outlet_id"]] = b
            for r in c["research_candidates"]:
                records[r["research_id"]] = r
    return records, hyps, sum(len(r["route_candidates"]) for r in records.values())


def test_transferred_research_files_are_byte_identical_to_their_pins():
    for spec in load(INPUTS)["research_files"]:
        assert hashlib.sha256((REPO / spec["file"]).read_bytes()).hexdigest() == spec["sha256"]
        assert hashlib.sha256((REPO / spec["companion"]).read_bytes()).hexdigest() == spec["companion_sha256"]


def test_committed_outputs_are_what_the_builder_gives():
    recorded = load(inventory_path())["meta"]["inputs"]
    now = {k: hashlib.sha256((REPO / v["file"]).read_bytes()).hexdigest() for k, v in recorded["repository_evidence"].items()}
    if any(now[k] != v["sha256"] for k, v in recorded["repository_evidence"].items()):
        pytest.skip("an evidence file has changed since this inventory version was built: the inventory is rebuilt, "
                    "with --write, when the repository changes legitimately")
    out = builder().produce()
    assert out, "the builder wrote nothing"
    for rel, text in out.items():
        assert (REPO / rel).read_bytes() == text.encode("utf-8"), f"{rel} differs from a rebuild"


def test_reconciliation_has_no_mismatch_and_separates_frozen_from_dynamic_checks():
    inv = load(inventory_path())
    recon = inv["reconciliation"]
    assert recon["mismatches"] == []
    assert {c["group"] for c in recon["checks"]} == {"FILE_INTERNAL", "FROZEN_BASELINE", "INVARIANT", "OBSERVED_NOW"}
    files = {m["file"] for m in inv["meta"]["inputs"]["research"]}
    for c in recon["checks"]:
        if c["group"] in ("FROZEN_BASELINE", "FILE_INTERNAL"):
            assert c["source"] in files
        if c["group"] == "OBSERVED_NOW" and c["id"] != "D06":
            assert c["expected"] is None and c["result"] == "OBSERVED"
    # no frozen number lives in the builder code: the expectations are in inputs.json
    assert set(load(INPUTS)["frozen_baselines"][0]["expected"]) >= {"hypotheses", "registry_outlets", "wave_plan_outlets"}
    source = BUILDER.read_text(encoding="utf-8")
    body = source[source.index("def reconcile"):source.index("# --- classification")]
    assert not re.search(r"\b(145|126|114|77|37|203|102)\b", body)


def test_every_hypothesis_record_and_route_is_carried_once():
    inv = load(inventory_path())
    records, hyps, n_routes = raw_research()
    assert len(inv["hypotheses"]) == len(hyps) == len({x["outlet_id"] for x in inv["hypotheses"]})
    assert len(inv["research_records"]) == len(records) == len({x["research_id"] for x in inv["research_records"]})
    assert len(inv["routes"]) == n_routes == len({x["entry_key"] for x in inv["routes"]})
    keys = [e["entry_key"] for sec in ("hypotheses", "research_records", "routes") for e in inv[sec]]
    assert len(keys) == len(set(keys))
    assert sum(Counter(x["finding_class"] for x in inv["research_records"]).values()) == len(records)
    for x in inv["research_records"]:
        assert x["decision"] and x["next_step"] and x["tranche"] and x["qualification_state"] and x["balance"]["value"]
        assert isinstance(x["approvals_needed"], list)
        assert x["profile_proposal"]["status"] == "PROPOSAL_FROM_RESEARCH_NOT_A_REGISTRY_RECORD"
        assert x["balance"]["words_expected"] == "NOT_YET_MEASURABLE"
        assert x["review_state"] in ("REVIEWED_RULE_DERIVED", "REVIEWED_RULES_PLUS_MANUAL_NOTE")
    for x in inv["hypotheses"]:
        assert x["ledger_status"] and x["next"] and x["program_ref"]
    rids = {x["research_id"] for x in inv["research_records"]}
    assert all(r["research_id"] in rids for r in inv["routes"])
    assert sum(len(x["route_keys"]) for x in inv["research_records"]) == n_routes


def test_nothing_is_authorised_probed_or_lifted():
    inv = load(inventory_path())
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
    inv, prog = load(inventory_path()), load(program_path())
    in_program = [e["research_id"] for t in prog["tranches"] for e in t["entries"] if "research_id" in e]
    assert sorted(in_program) == sorted(x["research_id"] for x in inv["research_records"])
    assert [t["tranche"] for t in prog["tranches"]][:2] == ["E0_EXISTING_BYTES", "Q1_PANEL_A"]
    for t in prog["tranches"]:
        assert [e["sequence_in_tranche"] for e in t["entries"]] == sorted(e["sequence_in_tranche"] for e in t["entries"])
    seqs = [e["program_seq"] for t in prog["tranches"] for e in t["entries"]]
    assert seqs == sorted(seqs) and len(seqs) == len(set(seqs))
    for t in prog["tranches"]:
        if t["tranche"] in ("E0_EXISTING_BYTES", "H_HOLD_RESPECT", "X_DEFER"):
            assert t["live_candidates"] == 0 and t["request_cap_total_proposed"] == 0
    by_id = {x["research_id"]: x for x in inv["research_records"]}
    routes_of = {}
    for r in inv["routes"]:
        routes_of.setdefault(r["research_id"], []).append(r)
    for e in next(t for t in prog["tranches"] if t["tranche"] == "Q4_DATE_ARCHIVE_C")["entries"]:
        assert any(r["use"] == "ARCHIVE_CANDIDATE_Q4" for r in routes_of[e["research_id"]]), e["research_id"]
    assert by_id["CR-R01"]["tranche"] == "E0_EXISTING_BYTES"
    q6 = next(t for t in prog["tranches"] if t["tranche"] == "Q6_REGISTERED_NOT_RESEARCHED")
    assert "never" not in q6["title"].lower() and "IN5" in q6["title"]   # absence from the IN5 plan is what is evidenced


def test_the_program_claims_no_authorisation_and_no_invented_number():
    prog = load(program_path())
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
    inv = load(inventory_path())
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


# --- regional orientation ---------------------------------------------------------------------------------
def test_regional_orientation_is_a_filterable_attribute_not_a_profile_a_stratum_or_a_penalty():
    inv, prog = load(inventory_path()), load(program_path())
    review = load(PORTFOLIO / "reviews_2026-12-17.json")
    vocab = inv["meta"]["vocabularies"]
    assert not [k for k in vocab["special_profile"] if "REGIONAL" in k]
    assert not [t for tags in review["special_profiles"].values() for t in tags if "REGIONAL" in t]
    assert vocab["regional_orientation"]["values"] == ["REGIONAL", "NATIONAL", "NOT_ESTABLISHED"]
    assert "NOT a special profile" in vocab["regional_orientation"]["rule"] and "no priority penalty" in vocab["regional_orientation"]["rule"]
    scopes = Counter()
    for x in inv["research_records"]:
        ro = x["profile_proposal"]["regional_orientation"]
        scopes[ro["scope"]] += 1
        assert ro["scope"] in ("REGIONAL", "NATIONAL", "NOT_ESTABLISHED")
        assert ro["separate_stratum"] is False
        assert set(ro["proposed_registry_attributes"]) == {"scope", "region"}
        if ro["scope"] == "NOT_ESTABLISHED":
            assert ro["proposed_registry_attributes"] == {"scope": None, "region": None}
        else:
            assert ro["proposed_registry_attributes"]["scope"] == ro["scope"].lower()
        assert "regional" not in " ".join(x["profile_proposal"]["special_profile"]).lower()
    assert scopes["REGIONAL"] >= 20 and scopes["NATIONAL"] >= 1
    # the structured attribute is on every program entry as well, so a statistic can filter by it
    entries = [e for t in prog["tranches"] for e in t["entries"] if "research_id" in e]
    assert entries and all(e["regional_scope"] in ("REGIONAL", "NATIONAL", "NOT_ESTABLISHED") for e in entries)
    by_id = {x["research_id"]: x for x in inv["research_records"]}
    # regional general dailies are ordinary candidates: in Panel A, not supplementary, no separate profile
    for rid in ("UY-R01", "UY-R03", "CO-R01", "MX-R01"):
        x = by_id[rid]
        assert x["profile_proposal"]["regional_orientation"]["scope"] == "REGIONAL"
        assert x["profile_proposal"]["special_profile"] in ([], ["SYNDICATION_RISK"])
    assert by_id["UY-R01"]["tranche"] == "Q1_PANEL_A" and by_id["UY-R03"]["tranche"] == "Q1_PANEL_A"
    assert by_id["BO-R04"]["profile_proposal"]["regional_orientation"]["geographic_base"].startswith("Sucre")
    # other editorial particularities stay flagged
    assert by_id["CR-R09"]["profile_proposal"]["special_profile"] == ["BILINGUAL_EDITIONS"]
    assert "WEEKLY" in by_id["CR-R05"]["profile_proposal"]["special_profile"]


# --- a second research file, really processed ---------------------------------------------------------------
def _second_file(tmp_path: Path, declared_wrong: bool = False) -> Path:
    """a later research file: the latest one re-issued with one updated record and one new record."""
    doc = copy.deepcopy(load(REPO / load(INPUTS)["research_files"][-1]["file"]))
    doc["date"] = "2026-12-18"
    updated = False
    uy = None
    for c in doc["countries"]:
        for r in c["research_candidates"]:
            if not updated and r["research_id"] == "CR-R02" and r["route_candidates"]:
                updated = True
                r["reason"] = r["reason"] + " (second research file)"
                extra = copy.deepcopy(r["route_candidates"][0])
                extra.update({"url": extra["url"].rstrip("/") + "/second-file-feed", "registry_url_match": False,
                              "confidence": "publisher_indexed", "kind": "rss", "request_authorized": False})
                r["route_candidates"].append(extra)
        if c["country_id"] == "uy":
            uy = c
    assert updated and uy is not None
    template = next(r for r in uy["research_candidates"] if r["disposition"] == "new_outlet")
    new = copy.deepcopy(template)
    new.update({"research_id": "UY-R90", "name": "Diario Sintetico de Prueba", "origin": "https://prueba-sintetica.example.uy",
                "existing_outlet_id": None, "baseline_ref": None, "known_status": None, "request_authorized": False})
    route = copy.deepcopy(template["route_candidates"][0])
    route.update({"url": "https://prueba-sintetica.example.uy/rss", "kind": "rss", "confidence": "publisher_indexed",
                  "registry_url_match": False, "request_authorized": False})
    new["route_candidates"] = [route]
    uy["research_candidates"].append(new)
    records = [r for c in doc["countries"] for r in c["research_candidates"]]
    doc["research_summary"] = {
        "research_records": len(records) + (1 if declared_wrong else 0),
        "new_outlet_hypotheses": sum(1 for r in records if r["disposition"] == "new_outlet"),
        "distinct_exact_route_urls": len({t["url"] for r in records for t in r["route_candidates"]})}
    name = "second_wrong" if declared_wrong else "second"
    path = tmp_path / f"{name}.json"
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    inputs = load(INPUTS)
    inputs["research_files"].append({"file": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    inputs["output_version"] = "test.1"
    ipath = tmp_path / f"inputs_{name}.json"
    ipath.write_text(json.dumps(inputs), encoding="utf-8")
    return ipath


def test_a_second_research_file_with_new_and_updated_records_is_processed(tmp_path):
    # compared with a build of today's evidence without that file, so that a later registration is not read as the file's doing
    base = json.loads(builder().produce()[OUT + f"portfolio_inventory_{version()}.json"])
    out = builder().produce(str(_second_file(tmp_path)))
    inv = json.loads(out[OUT + "portfolio_inventory_test.1.json"])
    prog = json.loads(out[OUT + "qualification_program_test.1.json"])
    assert inv["reconciliation"]["mismatches"] == []                       # no frozen number breaks the build
    checks = inv["reconciliation"]["checks"]
    n = len(load(INPUTS)["research_files"]) + 1                             # the number of the appended file
    assert any(c["id"].startswith(f"I{n}:") and c["result"] == "PASS" for c in checks)   # the second file against its own summary
    assert all(c["source"].endswith("Discovery_2026-12-17.json") for c in checks if c["group"] == "FROZEN_BASELINE")
    old = {e["entry_key"]: e["entry_hash"] for sec in ("hypotheses", "research_records", "routes") for e in base[sec]}
    new = {e["entry_key"]: e["entry_hash"] for sec in ("hypotheses", "research_records", "routes") for e in inv[sec]}
    added_routes = [k for k in new if k.startswith("route:") and k not in old]
    assert {k for k in new if k not in old} == {"research:UY-R90"} | set(added_routes)
    assert len(added_routes) == 2                                           # the new record's route and the added route
    assert {k for k in old if old[k] != new[k]} == {"research:CR-R02"}      # only the updated record is reviewed again
    assert not [k for k in old if k not in new]
    by_id = {x["research_id"]: x for x in inv["research_records"]}
    fresh = by_id["UY-R90"]
    assert fresh["finding_class"] == "NEW_SOURCE" and fresh["tranche"] == "U_NEW_RESEARCH_UNASSIGNED"
    assert fresh["review_state"] == "NEEDS_TRANCHE_REVIEW"
    assert fresh["profile_proposal"]["regional_orientation"]["scope"] == "NOT_ESTABLISHED"
    assert len(by_id["CR-R02"]["research_revisions"]) == n and len(fresh["research_revisions"]) == 1
    assert all(r["probe_status"] == "NOT_PROBED" and r["request_authorized"] is False for r in inv["routes"])
    unassigned = next(t for t in prog["tranches"] if t["tranche"] == "U_NEW_RESEARCH_UNASSIGNED")
    assert [e["research_id"] for e in unassigned["entries"]] == ["UY-R90"]
    assert unassigned["live_candidates"] == 0 and unassigned["request_cap_total_proposed"] == 0
    assert len(inv["research_records"]) == len(base["research_records"]) + 1


def test_a_research_file_that_misstates_its_own_summary_is_caught(tmp_path):
    out = builder().produce(str(_second_file(tmp_path, declared_wrong=True)))
    inv = json.loads(out[OUT + "portfolio_inventory_test.1.json"])
    assert inv["reconciliation"]["mismatches"] == [f"I{len(load(INPUTS)['research_files']) + 1}:research_records"]


# --- legitimate repository change versus a wrong claim -----------------------------------------------------
def test_a_legitimate_registry_change_is_drift_and_a_wrong_claim_against_unchanged_evidence_is_a_mismatch(tmp_path):
    inputs = load(INPUTS)
    registry = load(REPO / inputs["repository_evidence"]["registry"])
    changed = next(o for o in registry["outlets"] if o.get("registration_status") == "registered")
    changed["registration_status"] = "proposed"
    clone = copy.deepcopy(next(o for o in registry["outlets"] if o["outlet_id"] != changed["outlet_id"]))
    clone["outlet_id"] = "zz_added_by_test"
    registry["outlets"].append(clone)
    rpath = tmp_path / "registry.json"
    rpath.write_text(json.dumps(registry), encoding="utf-8")
    inputs["repository_evidence"]["registry"] = str(rpath)
    inputs["output_version"] = "test.2"
    ipath = tmp_path / "inputs_registry.json"
    ipath.write_text(json.dumps(inputs), encoding="utf-8")
    recon = json.loads(builder().produce(str(ipath))[OUT + "portfolio_inventory_test.2.json"])["reconciliation"]
    assert recon["mismatches"] == []
    assert {"R02", "R06"} <= set(recon["drift"])                     # a changed registry: reported, not an error
    assert changed["outlet_id"] in recon["drift_since_baseline"]["registration_changed"]
    assert "zz_added_by_test" in recon["drift_since_baseline"]["registry_outlets_unknown_to_the_research"]
    assert {c["id"]: c["observed"] for c in recon["checks"]}["D01"] == len(registry["outlets"])
    # a wrong claim against evidence that has NOT changed is a mismatch
    inputs2 = load(INPUTS)
    inputs2["frozen_baselines"][0]["expected"]["wave_plan_outlets"] += 1
    inputs2["output_version"] = "test.3"
    ipath2 = tmp_path / "inputs_claim.json"
    ipath2.write_text(json.dumps(inputs2), encoding="utf-8")
    recon2 = json.loads(builder().produce(str(ipath2))[OUT + "portfolio_inventory_test.3.json"])["reconciliation"]
    assert recon2["mismatches"] == ["R08"]


def test_a_later_research_file_joins_by_key_without_repeating_the_work(tmp_path):
    inv = load(inventory_path())
    keys = {e["entry_key"] for sec in ("hypotheses", "research_records", "routes") for e in inv[sec]}
    path = tmp_path / "older.json"
    older = json.loads(json.dumps(inv))
    older["research_records"] = older["research_records"][:-1]
    changed = older["research_records"][0]
    changed["entry_hash"] = "0" * 16
    path.write_text(json.dumps(older), encoding="utf-8")
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        builder().delta(str(path), json.dumps(inv))
    assert "added 1, changed 1, removed 0" in buf.getvalue()
    assert changed["entry_key"] in keys


def test_no_absolute_workstation_path_and_no_network_in_the_builder_or_the_outputs():
    source = BUILDER.read_text(encoding="utf-8")
    for module in ("socket", "requests", "urllib.request", "http.client", "httpx", "subprocess"):
        assert not re.search(rf"^\s*(import|from)\s+{re.escape(module)}\b", source, re.MULTILINE), module
    research = [REPO / spec["file"] for spec in load(INPUTS)["research_files"]]
    reviews = [REPO / f for f in load(INPUTS)["review_layers"]]
    holds = REPO / load(INPUTS)["repository_evidence"]["access_holds_current"]
    for path in (BUILDER, CONVERTER, INPUTS, holds, inventory_path(), program_path(), *research, *reviews):
        assert not re.search(r"(?<![A-Za-z])[A-Za-z]:[\\/]", path.read_text(encoding="utf-8")), path.name


# --- the delivery of 2026-12-27 ------------------------------------------------------------------------------
DELIVERY = REPO / "docs" / "corpus_supply" / "research" / "external_2026-12-27"


def converter():
    spec = importlib.util.spec_from_file_location("convert_deep_discovery_under_test", CONVERTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def delivered_candidates() -> dict[str, dict]:
    raw = (DELIVERY / "CO.PRE.PAN_Deep_Discovery_2026-12-27_Kandidaten.csv").read_bytes().decode("utf-8-sig")
    return {row["outlet_id"]: row for row in csv.DictReader(io.StringIO(raw))}


def test_the_delivered_files_are_unchanged_and_the_research_file_is_their_conversion():
    module = converter()
    for rel, pin in module.PINS.items():
        assert hashlib.sha256((REPO / rel).read_bytes()).hexdigest() == pin, rel
    assert (REPO / module.OUT).read_bytes() == module.convert().encode("utf-8")
    doc = load(REPO / module.OUT)
    records = [r for c in doc["countries"] for r in c["research_candidates"]]
    assert not [r["research_id"] for r in records if r["request_authorized"]]
    assert not [t["url"] for r in records for t in r["route_candidates"] if t["request_authorized"]]
    # a proposed identifier of an outlet nobody knew is not adopted
    new = [r for r in records if r["delivery"]["discovery_status"] == "NEW_DISCOVERY"]
    assert new and all(r["existing_outlet_id"] is None for r in new)


def delivered_records() -> dict[str, dict]:
    return {x["delivery"]["delivery_outlet_id"]: x for x in load(inventory_path())["research_records"] if "delivery" in x}


def test_every_delivered_candidate_has_one_status_and_nothing_held_or_collected_is_queued():
    prog = load(program_path())
    candidates, delivered = delivered_candidates(), delivered_records()
    assert sorted(delivered) == sorted(candidates)
    b = builder()
    assert all(x["portfolio_status"] in b.PORTFOLIO_STATUSES and x["portfolio_status_reason"] for x in delivered.values())
    live = {e["research_id"] for t in prog["tranches"] for e in t["entries"] if "research_id" in e and e["live_candidate"]}
    for oid, x in delivered.items():
        if x["portfolio_status"] in ("HELD_OR_EXCLUDED", "NEWS_AGENCY_NOT_COLLECTED", "ADMITTED_NOT_YET_COLLECTED"):
            assert x["research_id"] not in live, oid
            assert not set(x["approvals_needed"]) & {"G_LIVE", "G_REG", "G_BACKFILL"}, oid
        if x["portfolio_status"] == "HELD_OR_EXCLUDED":
            assert x["portfolio_status_reason_kind"] in b.HOLD_REASON_KINDS, oid
        if x["portfolio_status"] == "NEW":
            assert x["registry_status_now"] == "not_in_registry" and x["existing_outlet_id"] is None, oid
        if x["portfolio_status"] in ("ACTIVE", "ADMITTED_NOT_YET_COLLECTED", "REGISTERED_TECHNICAL_PROBLEM"):
            assert x["registry_status_now"] == "registered", oid


def test_cpd0080_no_candidate_is_held_for_a_population_profile_and_other_holds_stay():
    candidates, delivered = delivered_candidates(), delivered_records()
    status = {oid: x["portfolio_status"] for oid, x in delivered.items()}
    # exile, business, university-published, state, investigative and weekly titles are candidates like any other
    for oid in ("ni_100_noticias", "ni_dario_medios_internacional", "mx_el_financiero", "cr_semanario_universidad",
                "sv_diario_el_salvador", "cl_ciper", "sv_gatoencerrado"):
        assert status[oid] in ("NEW", "KNOWN_UNQUALIFIED") and delivered[oid]["qualification_plan"]["tier"], oid
    # news agencies are a named status of their own; Chiapas Paralelo is admitted, not queued again
    assert status["bo_agencia_de_noticias_fides_anf"] == "NEWS_AGENCY_NOT_COLLECTED"
    assert status["mx_chiapas_paralelo"] == "ADMITTED_NOT_YET_COLLECTED"
    assert delivered["mx_chiapas_paralelo"]["decision"] == "ADMITTED_AWAITS_COLLECTION_PLAN"
    # what was held for another reason stays held
    kinds = {oid: x["portfolio_status_reason_kind"] for oid, x in delivered.items() if x["portfolio_status"] == "HELD_OR_EXCLUDED"}
    assert kinds["cl_el_morrocotudo"] == "OWN_PRODUCTION_NOT_PROFESSIONAL"
    assert kinds["sv_arpas"] == "WRITTEN_ARTICLES_NOT_EVIDENCED"
    assert kinds["ni_tn8"] == kinds["ni_canal_4"] == "INDEPENDENCE_AND_WRITTEN_TEXT_OPEN"
    assert kinds["ni_el_19_digital"] == "ACCESS_HOLD" and kinds["mx_la_jornada"] == "ACCESS_HOLD"
    assert not [oid for oid, row in candidates.items() if row["priority_class"] == "D" and status[oid] in ("NEW", "KNOWN_UNQUALIFIED")
                and delivered[oid]["qualification_plan"]["tier"]]


def test_recorded_properties_are_claims_of_a_closed_vocabulary():
    inv = load(inventory_path())
    b = builder()
    delivered = delivered_records()
    for oid, x in delivered.items():
        props = x["recorded_properties"]
        assert set(props) == set(b.PROPERTIES), oid
        for key, p in props.items():
            assert p["value"] in b.PROPERTIES[key] and p["basis"], (oid, key)
            assert p["status"] in b.PROPERTY_STATUSES, (oid, key)
            assert (p["value"] == "unverified") == (p["status"] == "not_established"), (oid, key)
            assert p["status"] != "documented", (oid, key)     # nothing was checked on a publisher's own pages
    assert delivered["ni_100_noticias"]["recorded_properties"]["exile_press"]["value"] == "yes"
    assert delivered["sv_el_faro"]["recorded_properties"]["exile_press"]["value"] == "unverified"
    assert inv["meta"]["vocabularies"]["recorded_properties"]["values"]["media_type"]


def test_the_qualification_plan_keeps_its_bounds_and_gives_every_candidate_a_tier_and_a_reason():
    inv, prog = load(inventory_path()), load(program_path())
    plan = prog["qualification_plan"]
    delivered = [x for x in inv["research_records"] if "delivery" in x]
    by_id = {x["research_id"]: x for x in delivered}
    routes = {(r["research_id"], r["url"]) for r in inv["routes"]}
    assert all(x["qualification_plan"]["reason"] for x in delivered)
    in_waves = [e["research_id"] for w in plan["waves"] for e in w["outlets"]]
    waiting = [e["research_id"] for e in plan["waiting"]]
    assert len(in_waves + waiting) == len(set(in_waves + waiting))
    assert set(in_waves + waiting) == {x["research_id"] for x in delivered if x["qualification_plan"]["tier"]}
    for w in plan["waves"]:
        assert 0 < w["outlet_count"] == len(w["outlets"]) <= 24
        assert w["transport_request_cap"] == 18 * w["outlet_count"] and w["article_request_cap"] == 8 * w["outlet_count"]
        for e in w["outlets"]:
            assert e["request_authorized"] is False and e["routes"], e["research_id"]
            assert all((e["research_id"], t["url"]) in routes for t in e["routes"]), e["research_id"]
            assert not e["hold_check"]["blocked_by"] and not e["identity_check"]["host_collisions"], e["research_id"]
            assert by_id[e["research_id"]]["portfolio_status"] in ("NEW", "KNOWN_UNQUALIFIED", "REGISTERED_TECHNICAL_PROBLEM")
    first = plan["waves"][0]
    assert set(first["by_country"]) == {"mx", "ni"}
    # every Nicaraguan candidate that is clear to be asked is in the first wave
    assert {e["research_id"] for w in plan["waves"] for e in w["outlets"] if e["country_id"] == "ni"} == {
        e["research_id"] for e in first["outlets"] if e["country_id"] == "ni"}
    draft = prog["first_live_authorization_draft"]
    assert draft["outlets_at_most"] == first["outlet_count"]
    assert draft["request_cap_total_upper_bound"] == first["transport_request_cap"]


def test_a_candidate_on_a_held_origin_or_address_leaves_the_waves(tmp_path):
    plan = load(program_path())["qualification_plan"]
    first, second = plan["waves"][0]["outlets"][0], plan["waves"][0]["outlets"][1]
    inputs = load(INPUTS)
    holds = load(REPO / inputs["repository_evidence"]["access_holds_current"])
    holds["held_origins"][first["origin"]] = "bot_challenge"
    holds["held_urls"][second["routes"][0]["url"]] = "forbidden"
    hpath = tmp_path / "holds.json"
    hpath.write_text(json.dumps(holds), encoding="utf-8")
    inputs["repository_evidence"]["access_holds_current"] = str(hpath)
    inputs["output_version"] = "test.4"
    ipath = tmp_path / "inputs_holds.json"
    ipath.write_text(json.dumps(inputs), encoding="utf-8")
    out = builder().produce(str(ipath))
    new = json.loads(out[OUT + "qualification_program_test.4.json"])["qualification_plan"]
    in_waves = {e["research_id"] for w in new["waves"] for e in w["outlets"]}
    waiting = {e["research_id"]: e for e in new["waiting"]}
    for e in (first, second):
        assert e["research_id"] not in in_waves
        assert waiting[e["research_id"]]["hold_check"]["blocked_by"]
    assert json.loads(out[OUT + "portfolio_inventory_test.4.json"])["reconciliation"]["mismatches"] == []
