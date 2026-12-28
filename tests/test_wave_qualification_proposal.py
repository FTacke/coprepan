"""The registration proposal and the authorisation drafts of source qualification wave 1 (Mexico and Nicaragua).

Held here: the committed proposal is what its script builds; it names no held address and only addresses on an outlet's own
host; every time zone has a stated basis; applied in memory it validates and changes neither the policy nor the candidate
rules; the draft authorisation covers exactly the canary the operator tool would pin, within the caps of the plan over both
steps. Nothing is written outside ``tmp_path``; the tests that need an unregistered wave skip once it has been applied.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from coprepan import delegation
from coprepan.canonical import sha256_bytes

REPO = Path(__file__).resolve().parents[1]
PROPOSAL = "config/registry_review/q1_mx_ni_proposal_2026-12-28.json"
DRAFT = "docs/intake/wave/QUALIFICATION_WAVE1_AUTHORIZATION_DRAFT_2026-12-30.json"
HOLDS = "config/source_discovery/access_holds_2026-12-27.json"


def load(relative: str, root: Path = REPO):
    return json.loads((root / relative).read_text(encoding="utf-8"))


def script(name: str):
    spec = importlib.util.spec_from_file_location(f"{name}_wave1", REPO / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def host(address: str) -> str:
    name = (urlsplit(address).hostname or "").lower()
    return name[4:] if name.startswith("www.") else name


def unapplied() -> bool:
    registered = {outlet["outlet_id"] for outlet in load("config/outlet_registry.json")["outlets"]}
    return not registered & {entry["outlet_id"] for entry in load(PROPOSAL)["new_outlets"]}


def applied_documents(only):
    documents = [load(f"config/{name}") for name in ("outlet_registry.json", "candidate_rules.json", "acquisition_policy.json")]
    result = script("apply_registration_proposal").apply(load(PROPOSAL), *documents, approved_by="a test", approved_on="2026-12-30", only=only)
    return documents, result


def checkout(tmp_path: Path, only) -> Path:
    """A minimal checkout in which the wave is registered."""
    for relative in ("config/outlet_registry.json", "config/candidate_rules.json", "config/acquisition_policy.json",
                     "config/monitoring/source_holds.json", PROPOSAL, HOLDS):
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / relative, tmp_path / relative)
    _, result = applied_documents(only)
    for name, key in (("outlet_registry.json", "registry"), ("candidate_rules.json", "candidate_rules"), ("acquisition_policy.json", "policy")):
        (tmp_path / "config" / name).write_text(json.dumps(result[key], ensure_ascii=False), encoding="utf-8", newline="\n")
    (tmp_path / "config" / "operator_authorizations").mkdir()
    (tmp_path / "docs" / "canary").mkdir(parents=True)
    return tmp_path


def test_the_committed_proposal_is_what_the_script_builds():
    if not unapplied():
        pytest.skip("the proposal has been applied")
    built = script("build_wave_qualification_proposal").build_proposal(REPO, "2026-12-28")
    committed = load(PROPOSAL)
    for document in (built, committed):
        document["inputs"].pop("registry_sha256_before")            # another registration may land first
        document.pop("policy_version_after")
    assert built == committed


def test_addresses_are_evidenced_https_own_host_and_not_held_and_every_time_zone_has_a_basis():
    proposal = load(PROPOSAL)
    assert proposal["schema"] == "coprepan-registry-registration-proposal/v1" and proposal["gate"] == "O-11" and proposal["proposed"] == []
    entries = proposal["new_outlets"]
    assert len(entries) == 23 and len({entry["outlet_id"] for entry in entries}) == 23
    assert [item["research_id"] for item in proposal["left_out"]] == ["MX-R08"]
    holds = load(HOLDS)
    held_hosts = {host(origin) for origin in holds["held_origins"]}
    for entry in entries:
        origins = {origin.lower() for origin in entry["web_origins"]}
        assert not ({host(origin) for origin in origins} & held_hosts)
        for channel in entry["new_channels"]:
            parts = urlsplit(channel["url"])
            assert f"{parts.scheme}://{parts.netloc.lower()}" in origins and parts.scheme == "https", channel
            assert channel["url"] not in holds["held_urls"]
        assert entry["attributes_set"]["timezone"] != "unknown"
        assert any(item["claim"] == f"time zone {entry['attributes_set']['timezone']}" and item["how"] for item in entry["evidence"])
        assert all(item["source"] and item["how"] for item in entry["evidence"]) and entry["judgements_for_the_reviewer"]
        assert set(entry["attributes_set"]) <= {"same_outlet_basis", "timezone", "scope", "region"}
        assert not (set(entry["attributes_set"]) & set(entry["attributes_left_unknown"]))


def test_a_region_without_a_stated_time_zone_stops_the_build():
    module = script("build_wave_qualification_proposal")
    record = {"research_id": "XX-R01", "delivery": {"geographic_scope": "regional", "region": "Quintana Roo"}}
    with pytest.raises(module.Refused):
        module.time_zone("mx", record)


def test_applied_in_memory_the_proposal_changes_neither_policy_nor_rules():
    if not unapplied():
        pytest.skip("the proposal has been applied")
    only = load(DRAFT)["waves"][0]["registration"]["only"]
    documents, result = applied_documents(only)
    assert {entry["outlet_id"] for entry in result["record"]["registered"]} == set(only) and len(only) == 22
    assert result["candidate_rules"] == documents[1] and result["policy"] == documents[2]
    assert "mx_el_informador" not in {outlet["outlet_id"] for outlet in result["registry"]["outlets"]}


def test_the_draft_record_is_valid_and_names_this_proposal():
    record = load(DRAFT)
    delegation.validate(record)
    wave = record["waves"][0]
    assert wave["registration"]["proposal"] == PROPOSAL
    assert wave["registration"]["proposal_sha256"] == sha256_bytes((REPO / PROPOSAL).read_bytes())
    assert wave["registration"]["only"] == wave["outlets"] and "mx_el_informador" not in wave["outlets"]
    assert wave["limits"]["item_requests_total"] == 0 and wave["limits"]["other_requests_per_outlet"] == 6
    assert not (REPO / "config" / "operator_authorizations" / Path(DRAFT).name).exists()        # a draft is not a record


def test_the_draft_covers_exactly_the_canary_the_operator_tool_would_pin(tmp_path):
    if not unapplied():
        pytest.skip("the proposal has been applied")
    record = load(DRAFT)
    wave = record["waves"][0]
    root = checkout(tmp_path, wave["registration"]["only"])
    target = root / "config" / "operator_authorizations" / "record.json"
    target.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    scope = script("canary_operator").scope_summary(root, list(wave["outlets"]), dict(wave["limits"]))
    block = delegation.block_for(target, wave["label"], repository=root, outlets=scope["outlets"], budget=scope["budget"],
                                 total_requests_ceiling=scope["total_request_ceiling"], policy_version=scope["policy_version"],
                                 today=date(2026, 12, 30))
    assert block["mode"] == delegation.MODE_DELEGATED and scope["budget"]["item_requests_total"] == 0
    assert all(1 <= len(channels) <= 2 for channels in scope["channels"].values())
    with pytest.raises(delegation.AuthorizationError):                  # out of date after its last day
        delegation.block_for(target, wave["label"], repository=root, outlets=scope["outlets"], budget=scope["budget"],
                             total_requests_ceiling=scope["total_request_ceiling"], policy_version=scope["policy_version"],
                             today=date(2027, 1, 1))


def test_the_item_step_needs_allow_rules_and_stays_within_the_caps_of_the_plan(tmp_path):
    if not unapplied():
        pytest.skip("the proposal has been applied")
    module = script("build_wave_qualification_proposal")
    first = load(DRAFT)["waves"][0]
    root = checkout(tmp_path, first["registration"]["only"])
    ask = dict(repository=root, proposal_file=root / PROPOSAL, step="items", authorization_id="DOA-TEST-2", label="q1-mxni-b",
               issued_on="2026-12-30", valid_until="2026-12-31", issued_to="a test", holds_file=root / HOLDS)
    with pytest.raises(module.Refused):
        module.build_authorization(outlets=first["outlets"], **ask)
    rules = json.loads((root / "config" / "candidate_rules.json").read_text(encoding="utf-8"))
    for identifier in first["outlets"]:
        rules["outlets"][identifier] = {"version": f"{identifier}-candidate-rules/v1", "reject_path_prefixes": [],
                                        "reject_path_patterns": [], "allow_path_patterns": ["^/test/"]}
    (root / "config" / "candidate_rules.json").write_text(json.dumps(rules), encoding="utf-8")
    second = module.build_authorization(outlets=first["outlets"], **ask)["waves"][0]
    per_outlet = second["limits"]["item_requests_per_outlet"]
    assert per_outlet == 4 and per_outlet <= 8                          # 22 outlets under the driver's 100 item requests
    assert first["limits"]["other_requests_per_outlet"] + per_outlet + second["limits"]["other_requests_per_outlet"] <= 18
    assert second["registration"] is None and second["limits"]["total_requests_ceiling"] <= 432
    scope = script("canary_operator").scope_summary(root, list(second["outlets"]), dict(second["limits"]))
    assert scope["budget"]["item_requests_total"] == 88 and scope["total_request_ceiling"] == second["limits"]["total_requests_ceiling"]


def test_a_held_origin_refuses_the_record(tmp_path):
    module = script("build_wave_qualification_proposal")
    for relative in (PROPOSAL, "config/monitoring/source_holds.json", "config/acquisition_policy.json"):
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / relative, tmp_path / relative)
    holds = load(HOLDS)
    holds["held_origins"]["https://www.vanguardia.com.mx"] = "bot_challenge"
    (tmp_path / "holds.json").write_text(json.dumps(holds), encoding="utf-8")
    ask = dict(repository=tmp_path, proposal_file=tmp_path / PROPOSAL, step="read", authorization_id="DOA-TEST-1", label="q1-mxni-a",
               issued_on="2026-12-30", valid_until="2026-12-31", issued_to="a test", holds_file=tmp_path / "holds.json")
    with pytest.raises(module.Refused):
        module.build_authorization(**ask)
    wave = module.build_authorization(exclude=["mx_vanguardia"], **ask)["waves"][0]
    assert "mx_vanguardia" not in wave["outlets"] and len(wave["outlets"]) == 21
