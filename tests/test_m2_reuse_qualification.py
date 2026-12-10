"""The second metadata control M2 and the text-reuse classes (METADATA2_AND_REUSE_DESIGN sections 3-5): the pure parts --
population, sampling order and caps, candidates and a blind packet, pair classes, references, control and score rules."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location("m2_reuse_qualification",
                                               Path(__file__).resolve().parents[1] / "scripts" / "m2_reuse_qualification.py")
Q = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(Q)

REGISTER = [{"reservation_id": "RSV-T", "status": "OPEN", "salt": "s", "fetched_from": "2026-12-08T00:00:00Z",
             "fetched_before": "2026-12-12T00:00:00Z", "strata": [{"stratum": "all", "outlets": "*", "share": 1.0}]}]


def _record(fid, *, run="r1", status=200, kind="item", at="2026-12-08T10:00:00Z", outlet="o1"):
    return {"fetch_id": fid, "run_id": run, "fetch_kind": kind, "outcome": "FETCHED", "response": {"status": status},
            "fetch_started_at": at, "outlet_id": outlet, "request": {"requested_url": f"https://x.test/{fid}"}}


def test_wave_items_keep_preserved_2xx_items_of_the_wave_and_name_the_reservation():
    records = [_record("a"), _record("b", run="other"), _record("c", status=404), _record("d", kind="channel_document"),
               _record("e"), _record("f", at="2026-12-13T00:00:00Z")]
    preserved = {f: "RAW_PRESERVED" for f in "abcdf"}
    got = Q.wave_items(records, preserved, frozenset({"r1"}), REGISTER)
    assert [(r["fetch_id"], h) for r, h in got] == [("a", ("RSV-T", "all")), ("f", None)]


def _items(n_per_outlet: dict[str, int]):
    return [{"fetch_id": f"{o}-{k}", "outlet_id": o, "url": f"https://{o}.test/{k}", "fetched_at": "2026-12-08T00:00:00Z"}
            for o, n in n_per_outlet.items() for k in range(n)]


def test_m2_cases_follow_the_salted_address_order_with_the_outlet_and_total_caps():
    items = _items({"a": 10, "b": 10, "c": 1})
    chosen = Q.m2_choose(items, salt="t", per_outlet=3, total=120)
    assert len(chosen) == 7 and max(sum(c["outlet_id"] == o for c in chosen) for o in "abc") == 3
    positions = [c["position"] for c in chosen]
    assert positions == sorted(positions)
    # the outlet cap skips an item, never reorders: the chosen ones are the first three per outlet in position order
    for outlet in "ab":
        own = sorted((i for i in items if i["outlet_id"] == outlet), key=lambda i: Q.reservations.position("t", i["url"]))
        assert [c["fetch_id"] for c in chosen if c["outlet_id"] == outlet] == [i["fetch_id"] for i in own[:3]]
    # the total cap stops in that order; another salt draws another order; the draw is reproducible
    assert [c["fetch_id"] for c in Q.m2_choose(items, salt="t", per_outlet=3, total=4)] == [c["fetch_id"] for c in chosen[:4]]
    assert Q.m2_choose(items, salt="t") == Q.m2_choose(list(reversed(items)), salt="t")
    assert [c["fetch_id"] for c in Q.m2_choose(items, salt="u")] != [c["fetch_id"] for c in chosen]


def test_m2_takes_one_fetch_per_address():
    items = _items({"a": 1})
    items.append({**items[0], "fetch_id": "a-0-again", "fetched_at": "2026-12-09T00:00:00Z"})
    assert [c["fetch_id"] for c in Q.m2_choose(items)] == ["a-0"]


PAGE = ('<html><head><meta property="article:section" content="Deportes"><meta name="section" content="futbol">'
        '<script type="application/ld+json">{"@graph": [{"@type": "NewsArticle", "articleSection": "Deportes", "articleBody": "x y"},'
        ' {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 2, "item": {"name": "Fútbol"}},'
        ' {"@type": "ListItem", "position": 1, "name": "Inicio"}]}]}</script></head><body><h1>Un titular</h1><p>Texto.</p></body></html>')


def test_candidates_name_each_stated_value_once_with_every_place_and_the_breadcrumb_in_position_order():
    st = Q.page_statements(PAGE)
    assert st["breadcrumb"] == ["Inicio", "Fútbol"]
    assert [(c["id"], c["value"]) for c in st["candidates"]] == [("C1", "Deportes"), ("C2", "futbol"), ("C3", "Inicio"), ("C4", "Fútbol")]
    assert st["candidates"][0]["places"] == ["JSON-LD articleSection", "meta article:section"]


def test_the_packet_is_blind_and_lists_the_candidates():
    from coprepan import docview

    st = Q.page_statements(PAGE)
    case = {"case_id": "M001", "outlet_id": "o1", "url": "https://x.test/deportes/a", "view": {"segments": docview.segments(PAGE)}}
    text = Q.packet_v2(case, PAGE, st)
    assert "agent-reference-metadata-packet/v2" in text and "C1 | Deportes | JSON-LD articleSection; meta article:section" in text
    assert "[article body removed]" in text and "x y" not in text
    assert "Inicio > Fútbol" in text
    for layer_word in ("ai-disclosure", "agency-credit", "publisher-metadata", "value_state"):
        assert layer_word not in text


def test_declared_differences_are_put_down_to_a_cause_only_where_the_page_shows_it():
    from coprepan import publisher_metadata

    page = PAGE.replace('"articleSection": "Deportes"', '"articleSection": "Deportes", "genre": "cr\tnica"').replace(
        "</script>", '</script><script type="application/ld+json">{"@type": "NewsArticle", "articleSection": "Ca\tsa"}</script>', 1)
    harvest = publisher_metadata.harvest(page, url="https://x.test/a")
    found = Q.D.differences(page, "https://x.test/a")
    assert found["sections"]["only_layer"] == ["futbol"]
    assert Q.classify_difference("sections", "only_layer", "futbol", [], html=page, harvest=harvest)[0] == "second_parser"
    assert Q.classify_difference("sections", "only_second_reading", "Ca sa", [], html=page, harvest=harvest)[0] == "page"
    assert Q.classify_difference("breadcrumb", "only_second_reading", "A &amp; B", ["A & B"], html=page, harvest=harvest)[0] == "second_parser"
    assert Q.classify_difference("genre", "only_second_reading", "unexplained", [], html=page, harvest=harvest) == ("to_examine", "")


def test_below_threshold_pairs_exclude_detected_ones_and_count_missed_ones():
    sh = {"a": set(range(100)), "b": set(range(50, 150)), "c": set(range(0, 95)), "d": set(range(1000, 1010)), "e": set()}
    pairs, missed = Q.below_threshold(sh, detected=set())
    assert ("a", "b", 0.5) in pairs and missed == 1                  # a/c: 95 of c's 95 shingles in a -> at the threshold
    pairs, missed = Q.below_threshold(sh, detected={frozenset(("a", "c"))})
    assert missed == 0 and all("d" not in p[:2] and "e" not in p[:2] for p in pairs)


def _rel(a, b, match):
    return {"document_id": a, "target_document_id": b, "text_match": match, "containment": [0.95, 0.99]}


def test_pair_selection_caps_each_class_in_a_fixed_salted_order_and_ranks_below_threshold_by_containment():
    relations = [_rel(f"n{k}", f"m{k}", "near_identical") for k in range(15)] + [_rel(f"c{k}", f"d{k}", "contained") for k in range(3)] \
        + [_rel("e1", "e2", "exact")]
    below = [(f"b{k}", f"z{k}", k / 100) for k in range(30)]
    chosen = Q.select_pairs(relations, below, n=10, salt="s")
    by = {cls: [p for p in chosen if p["class"] == cls] for cls in ("near_identical", "contained", "below_threshold")}
    assert [len(by[c]) for c in by] == [10, 3, 10] and not any(p["machine"] == "exact" for p in chosen)
    orders = [p["order"] for p in by["near_identical"]]
    assert orders == sorted(sorted(Q.pair_order(f"n{k}", f"m{k}", "s") for k in range(15)))[:10]
    assert [p["containment"][0] for p in by["below_threshold"]] == [k / 100 for k in range(29, 19, -1)]
    assert Q.pair_order("a", "b") == Q.pair_order("b", "a") and Q.select_pairs(relations, below, salt="t") != chosen


def _m2(sections, ai="none_declared", agencies=(), missing=(), who="A"):
    return {"schema": "agent-reference-metadata/v2", "case_id": "M001", "annotator": who, "sections": sections, "missing": list(missing),
            "ai": {"value": ai, "components": [], "keyword_hint": False, "evidence": []},
            "agencies": [{"agency": a, "role": r, "use": u, "evidence": []} for a, r, u in agencies], "doubts": [], "note": ""}


def test_answer_schema_follows_the_annotator_instructions():
    assert Q.check_m2(_m2({"C1": "section"}), ["C1"]) == []
    assert "sections" in Q.check_m2(_m2({"C1": "section"}), ["C1", "C2"])
    assert "sections" in Q.check_m2(_m2({"C1": "maybe"}), ["C1"])
    assert "ai" in Q.check_m2(_m2({}, ai="human"), [])
    assert Q.check_m3({"schema": "agent-reference-reuse/v1", "class": "contained", "same_text": "yes"}) == []
    assert Q.check_m3({"schema": "agent-reference-reuse/v1", "class": "topical_only", "same_text": "yes"}) == ["same_text"]


def test_reference_takes_agreement_or_the_adjudication_and_names_a_missing_one():
    a = _m2({"C1": "section", "C2": "not_a_section"}, agencies=[("EFE", "credited", "not_stated")])
    b = _m2({"C1": "section", "C2": "section"}, agencies=[("efe", "credited", "not_stated")], who="B")
    ref = Q.m2_reference_case(a, b, None)
    assert ref["basis"]["Q-SEC"] == "missing_adjudication" and ref["basis"]["Q-AGENCY"] == "agreed"
    decided = Q.m2_reference_case(a, b, {"answers": {"sections": {"C1": "section", "C2": "not_a_section"}, "missing": []}})
    assert decided["basis"]["Q-SEC"] == "adjudicated" and decided["answers"]["Q-SEC"]["sections"]["C2"] == "not_a_section"
    # keyword_hint is no value: two answers that differ only there agree
    b2 = _m2({"C1": "section", "C2": "not_a_section"}, agencies=[("efe", "credited", "not_stated")], who="B")
    b2["ai"]["keyword_hint"] = True
    assert Q.m2_reference_case(a, b2, None)["basis"]["Q-AI"] == "agreed"
    assert Q.reuse_reference_pair({"class": "contained"}, {"class": "near_identical"}, None)["basis"] == "missing_adjudication"
    assert Q.reuse_reference_pair({"class": "contained"}, {"class": "near_identical"}, {"class": "topical_only"})["same_text"] == "no"


def test_control_corrections_and_unresolved_questions_and_a_seal_with_a_gap_is_refused():
    ref = {"m2": {"M001": Q.m2_reference_case(_m2({"C1": "section"}), _m2({"C1": "section"}, who="B"), None)},
           "m3": {"P001": Q.reuse_reference_pair({"class": "contained"}, {"class": "contained"}, None)}}
    state = Q.apply_control(ref, {"M2": {"state": Q.SEALED, "corrections": {"M001": {"Q-AI": {"value": "assisted", "components": []}}},
                                         "unresolved": {"M001": ["Q-AGENCY"]}}}, "M2")
    assert state == Q.SEALED and ref["m2"]["M001"]["answers"]["Q-AI"] == ["assisted", []] and ref["m2"]["M001"]["unresolved"] == ["Q-AGENCY"]
    assert Q.apply_control(ref, None, "M3") == "NOT_CONTROLLED"
    gap = {"m2": {"M002": {"answers": {}, "basis": {"Q-SEC": "missing_adjudication"}}}, "m3": {}}
    with pytest.raises(SystemExit):
        Q.apply_control(gap, {"M2": {"state": Q.SEALED}}, "M2")


def _key(published, ai=None, agencies=None):
    return {"candidates": [{"id": "C1", "value": "Deportes"}, {"id": "C2", "value": "Inicio"}],
            "layers": {"publisher-metadata/1": {"published": published},
                       "ai-disclosure/1": ai or {"value": None, "value_state": "unknown", "attributes": {}},
                       "agency-credit/3": agencies or {"value": None, "value_state": "unknown"}}}


def test_layer_comparison_per_question():
    ref = Q.m2_reference_case(_m2({"C1": "section", "C2": "not_a_section"}, agencies=[("efe", "credited", "not_stated")]),
                              _m2({"C1": "section", "C2": "not_a_section"}, agencies=[("efe", "credited", "not_stated")], who="B"), None)
    good = Q.compare_m2_case(ref, _key([{"basis": "json_ld_articleSection", "value": "Deportes"}, {"basis": "url_path", "value": "deportes"}],
                                       agencies={"value": ["efe"], "value_state": "known"}))
    assert good["Q-SEC"]["status"] == "agree" and good["Q-SEC-address"]["correct"] and good["Q-AGENCY"]["status"] == "agree"
    assert good["Q-AI"]["status"] == "agree_none"
    bad = Q.compare_m2_case(ref, _key([{"basis": "breadcrumb", "value": "Inicio > Deportes"}],
                                      ai={"value": "generated", "value_state": "known", "attributes": {}}))
    assert bad["Q-SEC"]["status"] == "disagree" and bad["Q-AI"]["status"] == "ref_none" and bad["Q-AGENCY"]["status"] == "layer_none"


def test_acceptance_needs_a_seal_and_no_cause_behind_three_errors():
    rows = {f"M{k:03d}": {"Q-AI": {"status": "disagree" if k < 4 else "agree", "given": True, "correct": k >= 4, "ref_has": True}}
            for k in range(10)}
    assert Q.acceptance(rows, "Q-AI", sealed=False, causes={})["verdict"] == "NOT_SEALED"
    assert Q.acceptance(rows, "Q-AI", sealed=True, causes={})["verdict"] == "PENDING_CAUSES"
    three = {f"M{k:03d}": {"Q-AI": {"cause": "layer", "error_class": "site notice"}} for k in range(3)}
    three["M003"] = {"Q-AI": {"cause": "layer", "error_class": "other"}}
    got = Q.acceptance(rows, "Q-AI", sealed=True, causes=three)
    assert got["verdict"] == "NOT_USABLE_SYSTEMATIC_ERROR" and got["causes_with_three_or_more"] == ["layer: site notice"]
    spread = {f"M{k:03d}": {"Q-AI": {"cause": "layer" if k < 2 else "reference", "error_class": "x"}} for k in range(4)}
    got = Q.acceptance(rows, "Q-AI", sealed=True, causes=spread)
    assert got["verdict"] == "USABLE_AS_SELECTION_BASIS" and got["known_values"]["share"] == 0.6
    few = {k: v for k, v in list(rows.items())[:4]}
    assert Q.acceptance(few, "Q-AI", sealed=True, causes=three)["known_values"]["share"] == "cases only"


def test_score_writes_the_reference_and_refuses_a_comparison_before_it_is_sealed_and_committed(tmp_path):
    import json

    pkg = tmp_path / "pkg"
    (pkg / "sealed").mkdir(parents=True)
    (pkg / "sealed" / "key.json").write_text(json.dumps({"M001": _key([{"basis": "json_ld_articleSection", "value": "Deportes"}])}))
    (pkg / "sealed" / "reuse_key.json").write_text(json.dumps({"P001": {"class_drawn": "contained", "machine": "contained"}}))
    for who in "AB":
        (pkg / "answers").mkdir(exist_ok=True)
        (pkg / "answers" / f"M001_{who}.json").write_text(json.dumps(_m2({"C1": "section", "C2": "not_a_section"}, who=who)))
        (pkg / "reuse_answers").mkdir(exist_ok=True)
        (pkg / "reuse_answers" / f"P001_{who}.json").write_text(json.dumps(
            {"schema": "agent-reference-reuse/v1", "pair_id": "P001", "annotator": who, "class": "contained", "same_text": "yes"}))
    control = tmp_path / "control.json"
    control.write_text(json.dumps({"M2": {"state": Q.SEALED}, "M3": {"state": Q.SEALED}}))
    args = ["score", "--out-dir", str(pkg), "--reference", str(tmp_path / "ref.json"), "--out", str(tmp_path / "result.json")]
    assert Q.main(args + ["--control", str(control)]) == 0
    result = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert result["state"] == "REFERENCE_WRITTEN_COMPARISON_REFUSED" and result["m2"]["comparison"] == "REFUSED"
    assert result["m2"]["Q-SEC"]["verdict"] == "REFERENCE_NOT_COMMITTED" and "m2_rows" not in result
    assert json.loads((tmp_path / "ref.json").read_text(encoding="utf-8"))["m2"]["M001"]["basis"]["Q-SEC"] == "agreed"
    (pkg / "reuse_answers" / "P001_B.json").unlink()
    assert Q.main(args) == 1
    assert json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))["answers_missing"] == ["P001_B"]


def test_reuse_precision_needs_five_pairs_all_the_same_text():
    def pairs(cls, same):
        return {f"{cls}{k}": {"class_drawn": cls, "same_text": s, "reference": "contained" if s == "yes" else "topical_only"}
                for k, s in enumerate(same)}
    got = Q.reuse_precision({**pairs("near_identical", ["yes"] * 5), **pairs("contained", ["yes"] * 4),
                             **pairs("below_threshold", ["yes", "no"])})
    assert got["near_identical"]["verdict"] == "QUALIFIED_FOR_PRECISION"
    assert got["contained"]["verdict"] == "CASES_ONLY"
    assert "verdict" not in got["below_threshold"] and got["below_threshold"]["same_text"] == 1
    got = Q.reuse_precision(pairs("near_identical", ["yes"] * 5 + ["no"]))
    assert got["near_identical"]["verdict"] == "NOT_QUALIFIED" and got["near_identical"]["not_same_text"] == ["near_identical5"]
