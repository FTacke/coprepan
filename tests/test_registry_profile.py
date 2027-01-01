"""CPD-0064: the structural editorial profile of an outlet (offline; synthetic outlets and the tracked registry)."""

import copy
import importlib.util
import json
from pathlib import Path

import pytest

from coprepan import analysis_export as AE
from coprepan import registry as R

REPO = Path(__file__).resolve().parents[1]
RECORD = REPO / "config" / "registry_review" / "cpd0064_profile_assignment_2026-12-19.json"
RECORD_0080 = REPO / "config" / "registry_review" / "cpd0080_profile_assignment_2026-12-27.json"
RECORD_FIRST_PARTY = REPO / "config" / "registry_review" / "cpd0080_first_party_profile_assignment_2026-12-27.json"
RECORD_TRADE_UNION = REPO / "config" / "registry_review" / "cpd0080_trade_union_profile_assignment_2026-12-27.json"
RECORDS = (RECORD, RECORD_0080, RECORD_FIRST_PARTY, RECORD_TRADE_UNION)           # in the order they were applied
#: Applied after the Q1 registrations, to an outlet they added: not part of the rebuild of the earlier registry below.
LATER_RECORDS = (REPO / "config" / "registry_review" / "cpd0081_amapola_profile_assignment_2027-01-01.json",)


def _tool():
    spec = importlib.util.spec_from_file_location("assign_outlet_profiles", REPO / "scripts" / "assign_outlet_profiles.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def outlet(**overrides):
    base = {
        "outlet_id": "uy_el_pais", "country_id": "uy", "registration_status": "registered",
        "display_names": [{"name": "El Pais", "valid_from": "unknown", "valid_to": "unknown"}],
        "outlet_type": "unknown", "outlet_group": "unknown", "city": "unknown", "region": "unknown", "scope": "unknown",
        "access_model": "unknown", "medium": "unknown", "editions": [], "web_origins": ["https://www.example-diario.test"],
        "timezone": "America/Montevideo", "same_outlet_basis": "not_applicable",
        "url_rules": {"version": "uy_el_pais-url-rules/v1", "significant_query_params": [], "strip_path_prefixes": [], "strip_path_suffixes": []},
        "channels": [], "legacy_aliases": [], "legacy_observed": {}, "review_notes": [],
    }
    return {**copy.deepcopy(base), **overrides}


def doc(*outlets):
    return {"schema": "coprepan-outlet-registry/v1", "outlets": list(outlets)}


def profile(**overrides):
    return {**R.DEFAULT_PROFILE, **overrides}


@pytest.mark.parametrize("field", R.PROFILE_FLAG_FIELDS)
@pytest.mark.parametrize("value", ["yes", "no", "unverified"])
def test_each_flag_value_is_accepted_and_read_back(field, value):
    registry = R.validate_registry(doc(outlet(editorial_profile=profile(**{field: value}))))
    assert registry.outlet_profile("uy_el_pais")[field] == value


@pytest.mark.parametrize("value", ["none_recorded", "own_editorial_material_only"])
def test_each_admission_condition_is_accepted(value):
    registry = R.validate_registry(doc(outlet(editorial_profile=profile(admission_condition=value))))
    assert registry.outlet_profile("uy_el_pais")["admission_condition"] == value


def test_an_absent_profile_is_unverified_and_none_recorded():
    registry = R.validate_registry(doc(outlet()))
    assert registry.outlet_profile("uy_el_pais") == R.DEFAULT_PROFILE
    assert registry.is_regional_general_daily("uy_el_pais") is None


def test_regional_general_daily_is_tri_state():
    for value, expected in (("yes", True), ("no", False), ("unverified", None)):
        registry = R.validate_registry(doc(outlet(editorial_profile=profile(regional_general_daily=value))))
        assert registry.is_regional_general_daily("uy_el_pais") is expected


@pytest.mark.parametrize("bad", [
    profile(regional_general_daily="maybe"), profile(exile_press="true"), profile(weekly_press=True), profile(weekly_press=["yes"]),
    profile(admission_condition="admitted"), profile(admission_condition="unverified"),
    {**R.DEFAULT_PROFILE, "extra": "yes"}, {k: v for k, v in R.DEFAULT_PROFILE.items() if k != "exile_press"}, "yes", None, [],
])
def test_an_unknown_value_or_shape_is_refused(bad):
    with pytest.raises(R.RegistryError):
        R.validate_registry(doc(outlet(editorial_profile=bad)))


def test_the_profile_is_read_for_registered_outlets_only():
    registry = R.validate_registry(doc(outlet(registration_status="proposed")))
    with pytest.raises(R.UnregisteredOutlet):
        registry.outlet_profile("uy_el_pais")


def test_the_pinned_export_row_does_not_change_with_a_profile():
    plain = AE.outlet_row(outlet())
    profiled = AE.outlet_row(outlet(editorial_profile=profile(regional_general_daily="yes", exile_press="yes")))
    assert plain == profiled and not (set(plain) & set(R.DEFAULT_PROFILE))
    assert R.profile_row(outlet())["outlet_id"] == "uy_el_pais"


# --- the tracked registry and its record -------------------------------------------------------------------------------


def test_the_assignment_records_agree_with_the_tracked_registry():
    registry = R.load_registry(REPO / "config" / "outlet_registry.json")
    recorded: dict[str, dict] = {}
    for path in (*RECORDS, *LATER_RECORDS):
        record = json.loads(path.read_text(encoding="utf-8"))
        assert record["schema"] == "coprepan-registry-profile-assignment/v1" and record["gate"] == "O-11" and record["authority"]
        seen = set()
        for entry in record["assignments"]:
            assert entry["outlet_id"] not in seen and entry["evidence"]
            seen.add(entry["outlet_id"])
            assert all(item["claim"] and item["how"] and item["source"] for item in entry["evidence"])
            recorded.setdefault(entry["outlet_id"], {}).update(entry["profile"])
    assert {i for i, o in registry.outlets.items() if "editorial_profile" in o} == set(recorded)
    # no value outside the records: nothing was assigned without evidence
    for identifier, values in recorded.items():
        held = registry.outlet_profile(identifier)
        assert held == {**R.DEFAULT_PROFILE, **values}


def test_the_tracked_profiles_state_what_the_qualification_records_decide():
    registry = R.load_registry(REPO / "config" / "outlet_registry.json")
    assert registry.is_regional_general_daily("uy_diario_cambio") is True
    assert registry.is_regional_general_daily("uy_el_telegrafo") is True
    for undecided in ("mx_noroeste", "pr_es_noticia", "mx_chiapas_paralelo"):
        assert registry.is_regional_general_daily(undecided) is None              # frequency / generality not evidenced
    assert registry.outlet_profile("pr_claridad")["weekly_press"] == "yes"
    assert registry.is_regional_general_daily("pr_claridad") is False
    conditioned = ("mx_amapola", "mx_chiapas_paralelo")
    assert all(registry.outlet_profile(i)["admission_condition"] == "own_editorial_material_only" for i in conditioned)
    for exile in ("cu_cibercuba", "cu_diario_de_cuba", "cu_cubanet"):
        assert registry.outlet_profile(exile)["exile_press"] == "yes"
    others = [i for i, o in registry.outlets.items() if i not in conditioned and o["registration_status"] == "registered"]
    assert all(registry.outlet_profile(i)["admission_condition"] == "none_recorded" for i in others)


def test_the_profile_changes_no_admission_hold_or_ownership_field():
    """The records apply in order to the registry without touching any other field of any outlet."""
    tool = _tool()
    registry_document = json.loads((REPO / "config" / "outlet_registry.json").read_text(encoding="utf-8"))
    # what the Q1 qualification waves did after the last assignment was not in the registry the records pin: their new outlets,
    # the rows they took from proposed to registered and the channels and origins of their amendments are taken back here
    review = REPO / "config" / "registry_review"
    registered = [entry for path in review.glob("q1_*_registration_*.json") for entry in json.loads(path.read_text(encoding="utf-8"))["registered"]]
    later = {entry["outlet_id"] for entry in registered if entry.get("new_outlet")}
    registry_document["outlets"] = [item for item in registry_document["outlets"] if item["outlet_id"] not in later]
    rows = {item["outlet_id"]: item for item in registry_document["outlets"]}
    for path in review.glob("q1_*_amendment_*.json"):
        for entry in json.loads(path.read_text(encoding="utf-8"))["amendments"]:
            if entry["outlet_id"] in later:                                     # its whole row is taken back already
                continue
            row, added = rows[entry["outlet_id"]], {channel["channel_id"] for channel in entry["add_channels"]}
            row["channels"] = [channel for channel in row["channels"] if channel["channel_id"] not in added]
            row["web_origins"] = [origin for origin in row["web_origins"] if origin not in entry["add_web_origins"]]
    for entry in (entry for entry in registered if not entry.get("new_outlet")):
        row, added = rows[entry["outlet_id"]], {channel["channel_id"] for channel in entry["new_channels"]}
        row["channels"] = [channel for channel in row["channels"] if channel["channel_id"] not in added]
        row.update(dict.fromkeys(entry["attributes_set"], "unknown"), registration_status="proposed", review_notes=entry["review_notes_cleared"],
                   url_rules={"version": "proposed", "significant_query_params": [], "strip_path_prefixes": [], "strip_path_suffixes": []})
    state = copy.deepcopy(registry_document)
    for item in state["outlets"]:
        item.pop("editorial_profile", None)
    for path in RECORDS:
        record = json.loads(path.read_text(encoding="utf-8"))
        draft = {k: v for k, v in record.items() if k not in ("reviewed_on", "authority", "registry_sha256_before", "registry_sha256_after")}
        result = tool.apply(draft, state, approved_by="A Tester", approved_on=record["reviewed_on"])
        assert result["record"]["registry_sha256_before"] == record["registry_sha256_before"]
        assert result["record"]["registry_sha256_after"] == record["registry_sha256_after"]
        state = result["registry"]
    assert state == registry_document


def test_the_tool_refuses_unknown_values_unregistered_outlets_and_repeats():
    tool = _tool()
    base = doc(outlet(), outlet(outlet_id="uy_otro", registration_status="proposed"))
    evidence = [{"claim": "c", "how": "h", "source": "s"}]

    def make(*entries):
        return {"schema": tool.ASSIGNMENT_SCHEMA, "gate": "O-11", "prepared_on": "2026-12-19", "assignments": list(entries)}

    ok = {"outlet_id": "uy_el_pais", "profile": profile(exile_press="yes"), "evidence": evidence}
    assert tool.apply(make(ok), base, approved_by="A", approved_on="2026-12-19")["registry"]["outlets"][0]["editorial_profile"]["exile_press"] == "yes"
    with pytest.raises(R.RegistryError):
        tool.apply(make({**ok, "profile": profile(exile_press="exile")}), base, approved_by="A", approved_on="2026-12-19")
    with pytest.raises(tool.AssignmentError):
        tool.apply(make({**ok, "outlet_id": "uy_otro"}), base, approved_by="A", approved_on="2026-12-19")     # proposed
    with pytest.raises(tool.AssignmentError):
        tool.apply(make(ok, ok), base, approved_by="A", approved_on="2026-12-19")
    with pytest.raises(tool.AssignmentError):
        tool.apply(make({**ok, "evidence": []}), base, approved_by="A", approved_on="2026-12-19")


# --- CPD-0080: further dimensions, filling, news agencies, the side table ----------------------------------------------


@pytest.mark.parametrize("field", sorted(R.PROFILE_DIMENSIONS))
def test_every_value_of_a_new_dimension_is_accepted_and_others_are_refused(field):
    for value in R.PROFILE_DIMENSIONS[field]:
        registry = R.validate_registry(doc(outlet(editorial_profile=profile(**{field: value}))))
        assert registry.outlet_profile("uy_el_pais")[field] == value
    for bad in ("unknown", "yes", None, True):
        with pytest.raises(R.RegistryError):
            R.validate_registry(doc(outlet(editorial_profile=profile(**{field: bad}))))


def test_a_profile_without_the_new_dimensions_stays_valid_and_reads_unverified():
    old = {key: R.DEFAULT_PROFILE[key] for key in (*R.PROFILE_FLAG_FIELDS, "admission_condition")}
    registry = R.validate_registry(doc(outlet(editorial_profile=old)))
    assert all(registry.outlet_profile("uy_el_pais")[field] == "unverified" for field in R.PROFILE_DIMENSIONS)


def _assignment(tool, values, identifier="uy_el_pais"):
    return {"schema": tool.ASSIGNMENT_SCHEMA, "gate": "O-11", "prepared_on": "2026-12-27", "decision": "CPD-0080",
            "assignments": [{"outlet_id": identifier, "profile": values, "evidence": [{"claim": "c", "how": "h", "source": "s"}]}]}


def test_an_assignment_fills_unset_values_and_never_changes_a_set_one():
    tool = _tool()
    base = doc(outlet(editorial_profile=profile(exile_press="yes", media_type="newspaper", admission_condition="own_editorial_material_only")))

    def apply(values, document=base):
        return tool.apply(_assignment(tool, values), document, approved_by="A", approved_on="2026-12-27")["registry"]["outlets"][0]["editorial_profile"]

    filled = apply({"publication_rhythm": "daily", "weekly_press": "no", "exile_press": "yes"})
    assert (filled["publication_rhythm"], filled["weekly_press"], filled["exile_press"], filled["media_type"]) == ("daily", "no", "yes", "newspaper")
    for conflicting in ({"exile_press": "no"}, {"exile_press": "unverified"}, {"media_type": "digital_native"},
                        {"admission_condition": "none_recorded"}):
        with pytest.raises(tool.AssignmentError):
            apply(conflicting)
    with pytest.raises(tool.AssignmentError):
        apply({"exile_press": "yes"})                                            # fills nothing
    with pytest.raises(R.RegistryError):
        apply({"colour": "red"}, doc(outlet()))


AGENCY = [{"outlet_type": "news_agency"}, {"editorial_profile": {**R.DEFAULT_PROFILE, "media_type": "news_agency"}}]


@pytest.mark.parametrize("overrides", AGENCY)
def test_a_news_agency_is_excluded_with_a_named_reason(overrides):
    assert R.collection_exclusion(outlet(**overrides)) == R.NEWS_AGENCY_NOT_COLLECTED
    assert R.collection_exclusion(outlet()) is None


@pytest.mark.parametrize("attributes", AGENCY)
def test_registration_refuses_a_news_agency(attributes):
    spec = importlib.util.spec_from_file_location("apply_registration_proposal", REPO / "scripts" / "apply_registration_proposal.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    entry = {"outlet_id": "uy_agencia", "country_id": "uy", "display_name": "Agencia", "attributes_set": attributes, "attributes_left_unknown": [],
             "web_origins": ["https://agencia.example.test"], "url_rules": {"version": "uy_agencia-url-rules/v1"},
             "new_channels": [{"channel_id": "uy_agencia:ch:rss_001", "kind": "rss", "url": "https://agencia.example.test/feed", "valid_from": "unknown"}],
             "channel_order": ["uy_agencia:ch:rss_001"], "channels_disabled_for_the_canary": [], "judgements_for_the_reviewer": [], "evidence": []}
    proposal = {"schema": tool.PROPOSAL_SCHEMA, "gate": "O-11", "new_outlets": [entry]}
    documents = [json.loads((REPO / "config" / name).read_text(encoding="utf-8")) for name in ("candidate_rules.json", "acquisition_policy.json")]
    with pytest.raises(tool.ProposalError, match="NEWS_AGENCY_NOT_COLLECTED"):
        tool.apply(proposal, doc(), *documents, approved_by="A", approved_on="2026-12-27")


def test_intake_derivation_leaves_an_agency_out_with_the_reason():
    spec = importlib.util.spec_from_file_location("derive_intake_plan", REPO / "scripts" / "derive_intake_plan.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    loaded = R.validate_registry(doc(outlet(outlet_type="news_agency"), outlet(outlet_id="uy_otro", outlet_type="news_agency")))
    budget = {"duration_seconds": 3600, "cycle_seconds": 600, "total_requests": 100, "item_requests_per_outlet": 10, "item_requests_per_outlet_hour": 5,
              "item_requests_per_origin": 10, "items_per_outlet_cycle": 2, "backlog_items_per_outlet_cycle": 1}
    base = {"budget": budget, "controller": "intake-controller/5", "outlets": [{"outlet_id": "uy_el_pais", "allowance": {}}]}
    plan = tool.derive(base, base_path="base.json", intake_id="x", evaluations=[], add=["uy_otro"], drop=[], overrides={}, registry_document=loaded,
                       policy={"policy_version": "p", "disabled_channels": []}, rules={}, registry_sha256="0", base_sha256="0")
    assert plan["outlets"] == [] and set(plan["left_out"]) == {"uy_el_pais", "uy_otro"}
    assert all(reason == R.NEWS_AGENCY_NOT_COLLECTED for reason in plan["left_out"].values())


def test_no_registered_outlet_is_recorded_as_an_agency():
    registry = R.load_registry(REPO / "config" / "outlet_registry.json")
    assert not [i for i, o in registry.outlets.items() if R.collection_exclusion(o)]


def _export():
    spec = importlib.util.spec_from_file_location("export_outlet_profiles", REPO / "scripts" / "export_outlet_profiles.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_side_table_states_every_dimension_of_every_registered_outlet(tmp_path):
    from coprepan import outlet_profile as OP
    from coprepan.canonical import sha256_bytes

    tool = _export()
    registry_path = REPO / "config" / "outlet_registry.json"
    digest = sha256_bytes(registry_path.read_bytes())
    out = tmp_path / f"coprepan-outlet-profile-v1_{digest}.json"
    assert tool.main(["--out-dir", str(tmp_path)]) == 0
    first = out.read_bytes()
    assert tool.main(["--out-dir", str(tmp_path)]) == 0 and out.read_bytes() == first          # identical: left as it is
    out.write_bytes(first + b" ")
    assert tool.main(["--out-dir", str(tmp_path)]) == 2 and out.read_bytes() == first + b" "   # never replaced
    table = json.loads(first)
    registered = [i for i, o in R.load_registry(registry_path).outlets.items() if o["registration_status"] == "registered"]
    assert table["schema"] == "coprepan-outlet-profile/v1" and table["join_key"] == "outlet_id" and table["registry_sha256"] == digest
    assert [row["outlet_id"] for row in table["rows"]] == registered
    assert all(set(row) == set(OP.COLUMNS) == set(table["columns"]) and all(row.values()) for row in table["rows"])
    for row in table["rows"]:
        for field in OP.VALUE_FIELDS:
            assert row[f"{field}_basis"] in OP.BASES
            unset = row[field] in ("unverified", "unknown", "none_recorded")
            assert (row[f"{field}_basis"] == "not_documented") is unset is (row[f"{field}_assigned_on"] == OP.NOT_ASSIGNED)
    rows = {row["outlet_id"]: row for row in table["rows"]}
    assert rows["sv_diario_co_latino"]["institutional_control_basis"] == "preserved_page"
    assert rows["bo_el_deber"]["media_type_basis"] == "search_result"
    assert rows["mx_chiapas_paralelo"]["admission_condition_basis"] == "operator_statement"
    assert (rows["pr_claridad"]["weekly_press_basis"], rows["pr_claridad"]["weekly_press_assigned_on"]) == ("third_party_research", "2026-12-19")


def test_the_side_table_fails_closed_on_a_missing_outlet(tmp_path):
    tool = _export()
    wanted = tmp_path / "ids.txt"
    wanted.write_text("outlet_id\nbo_el_deber\nzz_gone\n", encoding="utf-8")
    assert tool.main(["--out-dir", str(tmp_path / "out"), "--require", str(wanted)]) == 1 and not (tmp_path / "out").exists()
    wanted.write_text("bo_el_deber\n", encoding="utf-8")
    assert tool.main(["--out-dir", str(tmp_path / "out"), "--require", str(wanted)]) == 0


def test_a_registry_value_without_a_record_refuses_the_side_table(tmp_path):
    from coprepan import outlet_profile as OP

    path = tmp_path / "outlet_registry.json"
    path.write_text(json.dumps(doc(outlet(editorial_profile=profile(media_type="newspaper")))), encoding="utf-8")
    with pytest.raises(OP.OutletProfileError, match="no record assigns it"):
        OP.build(path)


def test_a_later_record_that_corrects_a_value_supersedes_the_earlier_one(tmp_path):
    from coprepan import outlet_profile as OP

    path = tmp_path / "outlet_registry.json"
    path.write_text(json.dumps(doc(outlet(editorial_profile=profile(media_type="digital_native")))), encoding="utf-8")
    records = tmp_path / "registry_review"
    records.mkdir()

    def record(name, day, value):
        (records / f"{name}_profile_assignment_{day}.json").write_text(json.dumps({"reviewed_on": day, "assignments": [
            {"outlet_id": "uy_el_pais", "profile": {"media_type": value},
             "evidence": [{"claim": "c", "how": "h", "source": "s", "basis": "preserved_page"}]}]}), encoding="utf-8")

    record("a", "2026-12-27", "newspaper")
    record("b", "2027-01-05", "digital_native")
    record("c", "2027-02-01", "digital_native")                # a restatement keeps the date the value was first recorded
    row = OP.build(path)["rows"][0]
    assert (row["media_type"], row["media_type_assigned_on"]) == ("digital_native", "2027-01-05")


def test_every_tracked_side_table_is_named_by_its_registry_digest():
    files = list((REPO / "config" / "outlet_profiles").glob("coprepan-outlet-profile-v1_*.json"))
    assert files
    for path in files:
        assert path.name == f"coprepan-outlet-profile-v1_{json.loads(path.read_text(encoding='utf-8'))['registry_sha256']}.json"
