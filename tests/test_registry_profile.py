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


def test_the_assignment_record_agrees_with_the_tracked_registry():
    record = json.loads(RECORD.read_text(encoding="utf-8"))
    registry = R.load_registry(REPO / "config" / "outlet_registry.json")
    assert record["schema"] == "coprepan-registry-profile-assignment/v1" and record["gate"] == "O-11" and record["authority"]
    recorded = {}
    for entry in record["assignments"]:
        assert entry["outlet_id"] not in recorded and entry["evidence"]
        assert all(item["claim"] and item["how"] and item["source"] for item in entry["evidence"])
        recorded[entry["outlet_id"]] = entry["profile"]
        assert registry.resolve(entry["outlet_id"])["editorial_profile"] == entry["profile"]
    # no profile outside the record: nothing was assigned without evidence
    assert {i for i, o in registry.outlets.items() if "editorial_profile" in o} == set(recorded)


def test_the_tracked_profiles_state_what_the_qualification_records_decide():
    registry = R.load_registry(REPO / "config" / "outlet_registry.json")
    assert registry.is_regional_general_daily("uy_diario_cambio") is True
    assert registry.is_regional_general_daily("uy_el_telegrafo") is True
    for undecided in ("mx_noroeste", "pr_es_noticia", "mx_chiapas_paralelo"):
        assert registry.is_regional_general_daily(undecided) is None              # frequency / generality not evidenced
    assert registry.outlet_profile("pr_claridad")["weekly_press"] == "yes"
    assert registry.is_regional_general_daily("pr_claridad") is False
    assert registry.outlet_profile("mx_chiapas_paralelo")["admission_condition"] == "own_editorial_material_only"
    for exile in ("cu_cibercuba", "cu_diario_de_cuba", "cu_cubanet"):
        assert registry.outlet_profile(exile)["exile_press"] == "yes"
    others = [i for i, o in registry.outlets.items() if i != "mx_chiapas_paralelo" and o["registration_status"] == "registered"]
    assert all(registry.outlet_profile(i)["admission_condition"] == "none_recorded" for i in others)


def test_the_profile_changes_no_admission_hold_or_ownership_field():
    """The record applies to the registry without touching any other field of any outlet."""
    tool = _tool()
    registry_document = json.loads((REPO / "config" / "outlet_registry.json").read_text(encoding="utf-8"))
    stripped = copy.deepcopy(registry_document)
    for item in stripped["outlets"]:
        item.pop("editorial_profile", None)
    record = json.loads(RECORD.read_text(encoding="utf-8"))
    draft = {k: v for k, v in record.items() if k not in ("reviewed_on", "authority", "registry_sha256_before", "registry_sha256_after")}
    result = tool.apply(draft, stripped, approved_by="A Tester", approved_on="2026-12-19")
    assert result["registry"] == registry_document
    assert result["record"]["registry_sha256_before"] == record["registry_sha256_before"]
    assert result["record"]["registry_sha256_after"] == record["registry_sha256_after"]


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
