"""autonomous-reference-control/1: material errors, gates and the mechanical observations, on invented data."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import autonomous_control as C  # noqa: E402


def _refs():
    core = {"cases": {"R001": {"core": "yes", "reasons": [], "basis": "agreed"}, "R002": {"core": "no", "reasons": ["too_short"], "basis": "adjudicated"}}}
    meta = {"m1": {"topic::x": {"class": "correct", "correction": None, "basis": "agreed"}},
            "m2": {"H001": {"answers": {"Q-SEC": ["deportes"], "Q-TYPE": ["NewsArticle"], "Q-GENRE": "none", "Q-AI": ["none_declared", []],
                                        "Q-AGENCY": []}, "basis": {q: "agreed" for q in ("Q-SEC", "Q-TYPE", "Q-GENRE", "Q-AI", "Q-AGENCY")}}},
            "m3": {"P001": {"class": "exact", "same_text": "yes", "basis": "agreed"}}}
    return core, meta


def _row(item, component, key, part, questions):
    return {"item": item, "component": component, "key": key, "part": part, "differs": questions, "observations": [], "adjudicate": questions}


def test_an_item_without_a_difference_is_confirmed_and_every_gate_passes():
    core, meta = _refs()
    record = C.apply_decisions([_row("CORE_R001", "CORE", "R001", "random_control", [])], {}, core, meta)
    assert record["items"][0]["result"] == "confirmed" and set(record["gates"].values()) == {"PASSED"}


def test_a_corrected_core_value_in_the_random_part_fails_the_gate():
    core, meta = _refs()
    rows = [_row("CORE_R001", "CORE", "R001", "random_control", ["CORE"])]
    record = C.apply_decisions(rows, {"CORE_R001": {"decisions": {"CORE": {"value": "no", "reasons": ["too_short"]}}}}, core, meta)
    assert record["gates"]["CORE"].startswith("FAILED") and core["cases"]["R001"]["core"] == "no"


def test_a_correction_in_the_targeted_part_is_applied_and_does_not_decide_the_gate():
    core, meta = _refs()
    rows = [_row("CORE_R002", "CORE", "R002", "targeted_audit", ["CORE"])]
    record = C.apply_decisions(rows, {"CORE_R002": {"decisions": {"CORE": {"value": "unresolvable"}}}}, core, meta)
    assert record["gates"]["CORE"] == "PASSED" and core["cases"]["R002"]["core"] == "unsure"


def test_an_unresolvable_metadata_question_is_left_out_not_forced():
    core, meta = _refs()
    rows = [_row("M2_H001", "M2", "H001", "targeted_audit", ["Q-SEC"])]
    C.apply_decisions(rows, {"M2_H001": {"decisions": {"Q-SEC": {"value": "unresolvable"}}}}, core, meta)
    assert meta["m2"]["H001"]["unresolved"] == ["Q-SEC"] and meta["m2"]["H001"]["answers"]["Q-SEC"] == ["deportes"]


@pytest.mark.parametrize("question,value,material", [("Q-TYPE", ["Article"], False), ("Q-AI", ["assisted", []], True)])
def test_only_section_ai_and_agency_corrections_are_material_for_m2(question, value, material):
    core, meta = _refs()
    rows = [_row("M2_H001", "M2", "H001", "random_control", [question])]
    record = C.apply_decisions(rows, {"M2_H001": {"decisions": {question: {"value": value}}}}, core, meta)
    assert (record["gates"]["M2"] != "PASSED") is material


def test_a_pair_that_stays_same_text_is_no_material_error_and_a_correct_entry_made_incorrect_is():
    core, meta = _refs()
    rows = [_row("M3_P001", "M3", "P001", "random_control", ["class"]), _row("M1_topic-x", "M1", "topic::x", "random_control", ["class"])]
    record = C.apply_decisions(rows, {"M3_P001": {"decisions": {"class": {"value": {"class": "near_identical", "same_text": "yes"}}}},
                                      "M1_topic-x": {"decisions": {"class": {"value": {"class": "incorrect"}}}}}, core, meta)
    assert record["gates"]["M3"] == "PASSED" and record["gates"]["M1"].startswith("FAILED")


def test_a_missing_adjudication_stops_the_seal():
    core, meta = _refs()
    with pytest.raises(SystemExit):
        C.apply_decisions([_row("CORE_R001", "CORE", "R001", "random_control", ["CORE"])], {}, core, meta)


def test_the_word_alignment_observation():
    text = "## first text — a\n\n{}\n\n## second text — b\n\n{}\n"
    same = " ".join(f"palabra{i}" for i in range(100))
    assert C.check_m3(text.format(same, same), {"class": "exact", "same_text": "yes"}) == []
    assert C.check_m3(text.format(same, same), {"class": "unrelated", "same_text": "no"})
    assert C.check_m3(text.format(same, "otra cosa distinta " * 30), {"class": "contained", "same_text": "yes"})


def test_a_stated_value_that_the_packet_lacks_is_observed():
    answers = {"Q-SEC": ["política"], "Q-TYPE": ["NewsArticle"], "Q-AI": ["none_declared", []], "Q-AGENCY": [["efe", "credited", "not_stated"]]}
    assert C.check_m2('{"@type": "NewsArticle", "articleSection": "Politica"} EFE', answers) == []
    found = C.check_m2("nada. Texto generado con inteligencia artificial", answers)
    assert {f.split(":")[0] for f in found} == {"Q-SEC", "Q-TYPE", "Q-AGENCY", "Q-AI"}
