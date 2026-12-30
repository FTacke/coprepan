"""The registration proposals and authorisation records of the source qualification waves (wave 1: Mexico and Nicaragua; later waves
from programme compositions and candidate files).

Held here: wave 1 is built byte for byte as issued; every later wave quotes the order of 2026-12-30; a candidate file is taken only
where it says ``qualify`` and only on evidenced routes and zones of the country. For wave 1:
the committed proposal is what its script builds; it names no held address and only addresses on an outlet's own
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
from coprepan.canonical import record_json, sha256_bytes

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


# --- wave 1 stays what was issued; later waves -----------------------------------------------------------------------

ISSUED = ("config/operator_authorizations/2026-12-30_source-qualification-mx-ni.json",
          "config/operator_authorizations/2026-12-30_source-qualification-mx-ni-items.json")
ORDER_30 = (
    "Ich autorisiere mit diesem Auftrag die hierfür erforderlichen wissenschaftlichen und technischen Discovery- und "
    "Qualifikationsprüfungen einschließlich der notwendigen verhältnismäßigen Probeabrufe, der Registrierung geeigneter "
    "Kandidaten sowie der Entwicklung und Prüfung entsprechender Extraktionsregeln.",
    "Keine Umgehung verbindlicher Zugangsbeschränkungen.",
    "Dieser Auftrag ist keine Autorisierung einer außerplanmäßigen Massenerhebung.")
COMPOSITION = "docs/intake/wave/q1_2027/q1_wave2_proposal_2026-12-30.json"
WAVE2 = "config/registry_review/q1_w2_proposal_2026-12-30.json"
INPUTS = ("config/outlet_registry.json", "config/candidate_rules.json", "config/acquisition_policy.json", "config/monitoring/source_holds.json",
          "config/source_discovery/portfolio/qualification_program_2026-12-27.2.json",
          "config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json")


def copied(tmp_path: Path, *relatives: str) -> Path:
    for relative in relatives:
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / relative, tmp_path / relative)
    return tmp_path


def without(root: Path, proposal: str) -> None:
    """The registry of root as it was before the outlets of a proposal were registered."""
    path = root / "config" / "outlet_registry.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    gone = {entry["outlet_id"] for entry in load(proposal)["new_outlets"]}
    document["outlets"] = [outlet for outlet in document["outlets"] if outlet["outlet_id"] not in gone]
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8", newline="\n")


def test_wave_one_proposal_is_built_byte_for_byte_as_committed(tmp_path):
    root = copied(tmp_path, *INPUTS)
    without(root, PROPOSAL)
    built = script("build_wave_qualification_proposal").build_proposal(root, "2026-12-28")
    committed = load(PROPOSAL)
    built["inputs"]["registry_sha256_before"] = committed["inputs"]["registry_sha256_before"]      # later registrations move it
    built["policy_version_after"] = committed["policy_version_after"]
    assert record_json(built) == (REPO / PROPOSAL).read_bytes()


@pytest.mark.parametrize("issued", ISSUED)
def test_the_issued_records_of_wave_one_are_built_byte_for_byte(tmp_path, issued):
    record = load(issued)
    wave = record["waves"][0]
    holds = record["holds_in_force"][0].rsplit("checked before issue against ", 1)[1]
    root = copied(tmp_path, "config/candidate_rules.json", "config/monitoring/source_holds.json", PROPOSAL, holds)
    (root / "config" / "acquisition_policy.json").write_text(json.dumps({"policy_version": record["policy_versions"][0]}), encoding="utf-8")
    step = "read" if wave["registration"] else "items"
    built = script("build_wave_qualification_proposal").build_authorization(
        root, root / PROPOSAL, step=step, authorization_id=record["authorization_id"], label=wave["label"], issued_on=record["issued_on"],
        valid_until=record["valid_until"], holds_file=root / holds, outlets=() if step == "read" else wave["outlets"],
        exclude=sorted(set(entry["outlet_id"] for entry in load(PROPOSAL)["new_outlets"]) - set(wave["outlets"])) if step == "read" else ())
    assert (json.dumps(built, indent=2, ensure_ascii=False) + "\n").encode("utf-8") == (REPO / issued).read_bytes()


def test_the_committed_wave_two_proposal_is_what_the_script_builds(tmp_path):
    root = copied(tmp_path, *INPUTS, COMPOSITION)
    without(root, WAVE2)
    module = script("build_wave_qualification_proposal")
    built = module.build_proposal(root, "2026-12-30", wave=2, composition=root / COMPOSITION)
    committed = load(WAVE2)
    built["inputs"]["registry_sha256_before"] = committed["inputs"]["registry_sha256_before"]
    built["policy_version_after"] = committed["policy_version_after"]
    assert record_json(built) == (REPO / WAVE2).read_bytes()
    assert built["record_stem"] == "q1_w2" and len(built["new_outlets"]) == 24
    assert {entry["outlet_id"] for entry in built["new_outlets"]} == {entry["outlet_id"] for entry in load(COMPOSITION)["new_outlets"]}


def test_wave_two_records_quote_the_order_of_the_30th_and_stay_within_a_canary(tmp_path):
    module = script("build_wave_qualification_proposal")
    root = copied(tmp_path, *INPUTS, WAVE2, HOLDS)
    without(root, WAVE2)
    ids = [entry["outlet_id"] for entry in load(WAVE2)["new_outlets"]]
    ask = dict(repository=root, proposal_file=root / WAVE2, issued_on="2026-12-31", valid_until="2027-01-03", holds_file=root / HOLDS)
    first = module.build_authorization(step="read", authorization_id="DOA-TEST-1", label="q1-w2-a", **ask)
    delegation.validate(first)
    assert first["source"]["authorising_clauses"] == list(ORDER_30) and "2026-12-28" not in json.dumps(first, ensure_ascii=False)
    wave = first["waves"][0]
    assert sorted(ids) == wave["outlets"] == wave["registration"]["only"] and wave["limits"]["total_requests_ceiling"] == 144
    assert wave["limits"]["item_requests_total"] == 0 and "Bolivia, El Salvador, Uruguay" in wave["note"]

    documents = [json.loads((root / f"config/{name}").read_text(encoding="utf-8"))
                 for name in ("outlet_registry.json", "candidate_rules.json", "acquisition_policy.json")]
    result = script("apply_registration_proposal").apply(load(WAVE2), *documents, approved_by="a test", approved_on="2026-12-31")
    assert result["policy"] == documents[2] and result["candidate_rules"] == documents[1]
    rules = result["candidate_rules"]
    for identifier in ids:
        rules["outlets"][identifier] = {"version": f"{identifier}-candidate-rules/v1", "reject_path_prefixes": [],
                                        "reject_path_patterns": [], "allow_path_patterns": ["^/test/"]}
    (root / "config" / "outlet_registry.json").write_text(json.dumps(result["registry"], ensure_ascii=False), encoding="utf-8")
    (root / "config" / "candidate_rules.json").write_text(json.dumps(rules, ensure_ascii=False), encoding="utf-8")
    operator = script("canary_operator")
    assert operator.scope_summary(root, list(wave["outlets"]), dict(wave["limits"]))["budget"]["item_requests_total"] == 0

    second = module.build_authorization(step="items", authorization_id="DOA-TEST-2", label="q1-w2-b", outlets=ids, **ask)
    delegation.validate(second)
    assert second["source"]["authorising_clauses"] == list(ORDER_30)
    limits = second["waves"][0]["limits"]
    assert limits["item_requests_total"] == 96 and limits["item_requests_per_outlet"] == 4 and limits["total_requests_ceiling"] == 288
    assert operator.scope_summary(root, sorted(ids), dict(limits))["total_request_ceiling"] == 288


def candidate(research_id: str, outlet_id: str, origin: str, **changes) -> dict:
    values = {"research_id": research_id, "country_id": outlet_id[:2], "name": outlet_id, "outlet_id": outlet_id, "status": "new",
              "origin": origin, "geographic_scope": "national", "region": None, "timezone": "America/Havana", "recommendation": "qualify",
              "tier": 1, "reason": "r", "profile": "p", "sources": [{"url": origin, "what_it_supports": "identity"}], "exile": "yes",
              "routes": [{"url": origin + "noticias/", "kind": "section_listing", "confidence": "publisher_page_observed",
                          "evidence_url": origin, "evidence_note": "n"}]}
    return {**values, **changes}


def test_a_candidate_file_is_proposed_only_where_it_says_qualify_on_evidenced_ground(tmp_path):
    module = script("build_wave_qualification_proposal")
    root = copied(tmp_path, "config/outlet_registry.json", "config/acquisition_policy.json")
    taken = load("config/outlet_registry.json")["outlets"][0]
    found = [
        candidate("XX-N01", "cu_medio_nuevo", "https://medio-nuevo.example/"),
        candidate("XX-N02", "cu_en_espera", "https://en-espera.example/", recommendation="hold"),
        candidate("XX-N03", "cu_sin_ruta", "https://sin-ruta.example/", routes=[]),
        candidate("XX-N04", "cu_otra_zona", "https://otra-zona.example/", exile="no", timezone="Europe/Madrid"),
        candidate("XX-N05", "cu_mismo_host", taken["web_origins"][0] + "/"),
        candidate("XX-N06", "cu_de_la_ola", "https://de-la-ola.example/", status="wave3")]
    file = root / "candidates_xx.json"
    file.write_text(json.dumps({"prepared_on": "2026-12-30", "region": "xx", "candidates": found}), encoding="utf-8")
    built = module.build_proposal(root, "2026-12-30", wave=5, candidate_files=[file])
    assert built["record_stem"] == "q1_w5" and [entry["outlet_id"] for entry in built["new_outlets"]] == ["cu_medio_nuevo"]
    assert [item["research_id"] for item in built["left_out"]] == ["XX-N02", "XX-N03", "XX-N04", "XX-N05", "XX-N06"]
    assert built["inputs"]["candidates"] == [{"file": "candidates_xx.json", "sha256": sha256_bytes(file.read_bytes())}]
    documents = [load(f"config/{name}") for name in ("outlet_registry.json", "candidate_rules.json", "acquisition_policy.json")]
    result = script("apply_registration_proposal").apply(built, *documents, approved_by="a test", approved_on="2026-12-31")
    assert [entry["outlet_id"] for entry in result["record"]["registered"]] == ["cu_medio_nuevo"]
    named = module.build_proposal(root, "2026-12-30", wave=5, candidate_files=[file], research_ids=["XX-N06"])
    assert [entry["outlet_id"] for entry in named["new_outlets"]] == ["cu_de_la_ola"]
    with pytest.raises(module.Refused):                                  # wave 1 is the order of the 28th
        module.build_proposal(root, "2026-12-30", candidate_files=[file])


def test_a_wave_of_more_than_24_outlets_is_refused(tmp_path):
    module = script("build_wave_qualification_proposal")
    root = copied(tmp_path, "config/outlet_registry.json", "config/acquisition_policy.json")
    found = [candidate(f"XX-N{n:02d}", f"cu_medio_{n:02d}", f"https://medio-{n:02d}.example/") for n in range(25)]
    file = root / "candidates_xx.json"
    file.write_text(json.dumps({"prepared_on": "2026-12-30", "region": "xx", "candidates": found}), encoding="utf-8")
    with pytest.raises(module.Refused, match="at most 24"):
        module.build_proposal(root, "2026-12-30", wave=5, candidate_files=[file])


def test_a_proposed_row_is_registered_and_a_registered_outlet_gets_channels_by_amendment(tmp_path):
    module = script("build_wave_qualification_proposal")
    root = copied(tmp_path, "config/candidate_rules.json", "config/acquisition_policy.json", "config/monitoring/source_holds.json", HOLDS)

    def row(outlet_id, status, origin, channels, timezone):
        return {"outlet_id": outlet_id, "country_id": "cu", "registration_status": status,
                "display_names": [{"name": outlet_id, "valid_from": "unknown", "valid_to": "unknown"}], "outlet_type": "unknown",
                "outlet_group": "unknown", "city": "unknown", "region": "unknown", "scope": "unknown", "access_model": "unknown", "medium": "unknown",
                "editions": [], "web_origins": [origin], "timezone": timezone,
                "same_outlet_basis": "unknown" if status == "proposed" else "not_applicable",
                "url_rules": {"version": "proposed" if status == "proposed" else f"{outlet_id}-url-rules/v1", "significant_query_params": [],
                              "strip_path_prefixes": [], "strip_path_suffixes": []},
                "channels": channels, "legacy_aliases": [], "legacy_observed": {}, "review_notes": []}

    old = {"channel_id": "cu_antiguo:ch:rss_001", "kind": "rss", "legacy_observed": {},
           "url_history": [{"url": "http://antiguo.example/feed", "valid_from": "unknown"}]}
    registry_document = load("config/outlet_registry.json")
    registry_document["outlets"] = [row("cu_antiguo", "registered", "http://antiguo.example", [old], "America/Havana"),
                                   row("cu_propuesto", "proposed", "https://propuesto.example", [], "unknown")]
    (root / "config" / "outlet_registry.json").write_text(json.dumps(registry_document), encoding="utf-8")
    file = root / "candidates_xx.json"
    file.write_text(json.dumps({"prepared_on": "2026-12-30", "region": "xx", "candidates": [
        candidate("XX-N01", "cu_propuesto", "https://propuesto.example/", status="known_registered"),
        candidate("XX-N02", "cu_antiguo", "https://antiguo.example/", status="known_registered")]}), encoding="utf-8")
    ask = dict(wave=5, record_stem="q1_p1", candidate_files=[file], research_ids=["XX-N01", "XX-N02"])
    proposal = module.build_proposal(root, "2026-12-30", **ask)
    assert [e["outlet_id"] for e in proposal["proposed"]] == ["cu_propuesto"] and proposal["new_outlets"] == []
    amendment = module.build_amendment(root, "2026-12-30", **ask)
    change = amendment["amendments"][0]
    assert change["outlet_id"] == "cu_antiguo" and change["add_web_origins"] == ["https://antiguo.example"]
    assert [c["channel_id"] for c in change["add_channels"]] == ["cu_antiguo:ch:section_page_q001"]
    assert any("cu_antiguo:ch:section_page_q001" in item["claim"] for item in change["evidence"])

    registered = script("apply_registration_proposal").apply(
        proposal, registry_document, load("config/candidate_rules.json"), load("config/acquisition_policy.json"),
        approved_by="a test", approved_on="2026-12-31")
    amended = script("amend_registration").apply(amendment, registered["registry"], approved_by="a test", approved_on="2026-12-31")
    (root / "proposal.json").write_bytes(record_json(proposal))
    (root / "channels.json").write_bytes(record_json(amendment))
    record = module.build_authorization(
        root, root / "proposal.json", step="read", authorization_id="DOA-TEST-1", label="q1-p1-a", issued_on="2026-12-31",
        valid_until="2027-01-03", holds_file=root / HOLDS, amendment_files=[root / "channels.json"], channels=4)
    delegation.validate(record)
    wave = record["waves"][0]
    assert wave["outlets"] == ["cu_antiguo", "cu_propuesto"] and wave["registration"]["only"] == ["cu_propuesto"]
    assert wave["limits"]["channels_per_outlet"] == 4 and wave["limits"]["other_requests_per_outlet"] == 6
    assert any("channels.json" in action and "cu_antiguo" in action for action in record["actions_authorized"])
    (root / "config" / "outlet_registry.json").write_text(json.dumps(amended["registry"]), encoding="utf-8")
    scope = script("canary_operator").scope_summary(root, list(wave["outlets"]), dict(wave["limits"]))
    assert scope["total_request_ceiling"] == 12 and len(scope["channels"]["cu_antiguo"]) == 2
