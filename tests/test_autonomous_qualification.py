"""CPD-0045: typed editorial text (text-types/1), the reference codebook v2, agent reference annotation (validation, evidence-led
triggers, routing, resolution), BAEA items and answers, source profiles, drift and holds. Synthetic material only."""

import hashlib
import http.client
import json
import threading
from pathlib import Path

import pytest

from coprepan import agent_reference as AR
from coprepan import baea
from coprepan import extraction as E
from coprepan import gold_review as G
from coprepan import source_monitor as M
from coprepan import text_types as T

REPOSITORY = Path(__file__).resolve().parents[1]


def block(i, kind, role, text, reason=None):
    b = {"index": i, "kind": kind, "role": role, "text": text}
    if reason:
        b["selection"] = {"rule": "body-select/1", "decision": "excluded", "reason": reason}
    return b


RECORD = {"blocks": [
    block(0, "unstructured_text", E.ROLE_NON_BODY, "Inicio Deportes"),
    block(1, "title", E.ROLE_TITLE, "El concejo aprueba el plan"),
    block(2, E.KIND_SUBTITLE, E.ROLE_TITLE, "Las obras empiezan en enero en los barrios del sur"),
    block(3, "caption", E.ROLE_NON_BODY, "El alcalde durante la sesión del concejo municipal"),
    block(4, "paragraph", E.ROLE_BODY, "La alcaldía anunció un plan de obras para los barrios del sur de la ciudad."),
    block(5, "heading", E.ROLE_BODY, "Las fechas"),
    block(6, "paragraph", E.ROLE_BODY, "Las obras comenzarán en enero y durarán dos años según el concejo."),
    block(7, "paragraph", E.ROLE_NON_BODY, "Foto: EFE", reason="module_caption"),
    block(8, "caption", E.ROLE_NON_BODY, "El alcalde durante la sesión del concejo municipal"),
    block(9, "paragraph", E.ROLE_BODY, "El presupuesto supera los diez millones de pesos."),
    block(10, "caption", E.ROLE_NON_BODY, "Otra noticia relacionada con fotos del día"),
]}


# --- text types --------------------------------------------------------------------------------------------------------


def test_typed_units_keep_order_types_and_a_conservative_caption_rule():
    typed = T.units(RECORD)
    by = [(u["block_index"], u["text_type"]) for u in typed["units"]]
    assert by == [(1, "title"), (2, "subtitle"), (3, "caption"), (4, "body"), (5, "subheading"), (6, "body"), (9, "body")]
    reasons = {e["block_index"]: e["reason"] for e in typed["excluded_captions"]}
    assert reasons == {7: "too_short", 8: "repeated_caption", 10: "outside_the_article"}
    assert T.words(typed["units"]) == sum(u["words"] for u in typed["units"] if u["text_type"] == "body")
    assert T.words(typed["units"], ("body", "subheading")) == T.words(typed["units"]) + 2
    assert T.text_of(RECORD, typed["units"], ("subheading",)) == "Las fechas"
    assert "Las fechas" not in T.text_of(RECORD, typed["units"])                      # the default population holds no heading
    with pytest.raises(ValueError):
        T.select(typed["units"], ("navigation",))
    assert T.DEFAULT_POPULATION == ("body",) and typed["version"] == "text-types/2"


# --- packages under the reference codebook v2 ------------------------------------------------------------------------


SEGS_HTML = ("<html><body><nav><a>Inicio</a></nav><article><h1>El concejo aprueba el plan</h1>"
             "<p class='dek'>Las obras empiezan en enero en los barrios del sur</p>"
             "<p>La alcaldía anunció un plan de obras para los barrios del sur de la ciudad, con diez millones.</p>"
             "<h2>Las fechas</h2><p>Las obras comenzarán en enero y durarán dos años según el concejo municipal.</p>"
             "<p hidden>El presupuesto supera los diez millones de pesos y se votará la próxima semana en sesión.</p>"
             "</article><footer><p>Pie</p></footer></body></html>")


def package(tmp_path, codebook=G.CODEBOOK, name="pkg", n=2):
    materials, cases = {}, []
    for i in range(n):
        html = SEGS_HTML.replace("plan", f"plan {i}", 1)
        page = {"fetch_id": f"f{i}", "outlet_id": "o", "url": f"https://x.test/{i}", "fetched_at": None,
                "body_sha256": hashlib.sha256(html.encode()).hexdigest()}
        materials[page["fetch_id"]] = G.case_material("", page, html, country_id="uy")
        cases.append({"case_id": f"D{i + 1:02d}", "fetch_id": page["fetch_id"], "component": "diagnostic"})
    G.write_package(tmp_path / name, kind="DIAGNOSTIC", cases=cases, materials=materials, design={}, meta={},
                    repository=REPOSITORY, codebook=codebook)
    return G.Package(tmp_path / name)


def test_codebook_versions_decide_the_labels(tmp_path):
    v2 = package(tmp_path)
    assert v2.codebook == G.CODEBOOK and "subheading" in v2.labels and "standfirst" not in v2.labels
    v1 = package(tmp_path, codebook=G.CODEBOOK_1, name="old")
    assert "standfirst" in v1.labels and "subheading" not in v1.labels
    j = G.Journal(v1)
    with pytest.raises(G.GoldError, match="label"):
        j.append({"kind": "label_range", "case_id": "D01", "payload": {"from": 0, "to": 0, "digest": G._range_digest(v1.cases["D01"], 0, 0),
                                                                      "label": "subheading"}})
    with pytest.raises(G.GoldError, match="codebook"):
        G.write_package(tmp_path / "x", kind="DIAGNOSTIC", cases=[], materials={}, design={}, meta={}, codebook="mine/1")


# --- agent annotations ------------------------------------------------------------------------------------------------


def idx(pkg, cid, start):
    return next(s["i"] for s in pkg.cases[cid]["view"]["segments"] if s["text"].startswith(start))


def annotation(pkg, cid, role, *, heading="subheading", core="yes", doubts=None):
    s = lambda t: idx(pkg, cid, t)  # noqa: E731
    return {"schema": AR.ANNOTATION_SCHEMA, "case_id": cid, "view_sha256": pkg.cases[cid]["view"]["sha256"], "annotator": role,
            "labels": [[s("El concejo"), s("El concejo"), "title"], [s("Las obras empiezan"), s("Las obras empiezan"), "subtitle"],
                       [s("La alcaldía"), s("El presupuesto"), "body"], [s("Las fechas"), s("Las fechas"), heading]],
            "spans": [], "source_state": "complete", "core": {"value": core, "reasons": [] if core == "yes" else ["too_short"], "note": ""},
            "page_types": ["news_report"], "doubts": doubts or [], "note": ""}


def test_annotations_are_checked_against_the_packet(tmp_path):
    pkg = package(tmp_path)
    pk = AR.packet(pkg, "D01")
    text = json.dumps(pk, ensure_ascii=False)
    assert pk["schema"] == AR.PACKET_SCHEMA and "subheading" in pk["labels"]
    for word in ('"role"', '"selection"', "ACCEPT", "extractor", "body_text"):
        assert word not in text
    good = annotation(pkg, "D01", "A")
    assert AR.check_annotation(pkg, good)["annotator"] == "A"
    bad = dict(good, view_sha256="0" * 64, labels=[[0, 999, "body"]], core={"value": "no", "reasons": [], "note": ""})
    with pytest.raises(AR.ReferenceError) as error:
        AR.check_annotation(pkg, bad)
    message = str(error.value)
    assert "view_sha256" in message and "labels[0]" in message and "reason or note" in message
    ok_doubt = dict(good, doubts=[{"segments": [0, 1], "question": "q", "options": ["complete", "not_visible"],
                                   "recommendation": "complete", "why": "w"}])
    assert AR.check_annotation(pkg, ok_doubt)                          # source states are admissible options (trial D05)


def test_triggers_are_evidence_led_and_merged_per_run(tmp_path):
    pkg = package(tmp_path)
    case = pkg.cases["D01"]
    a, b = annotation(pkg, "D01", "A"), annotation(pkg, "D01", "B", heading="body", core="unsure")
    items = AR.triggers(case, a, b)
    kinds = {i["kind"] for i in items}
    assert "disagreement" in kinds and "hidden_body" in kinds and "core" in kinds   # hidden text agreed as body still fires
    dis = next(i for i in items if i["kind"] == "disagreement")
    assert (dis["a"], dis["b"]) == ("subheading", "body") and AR.route(dis) == "conservative_exclusion"   # two words: optional
    assert AR.route(next(i for i in items if i["kind"] == "core")) == "adjudicate"
    assert AR.route(next(i for i in items if i["kind"] == "hidden_body")) == "adjudicate"
    merged = AR._merge([{"kind": "hidden_body", "segments": [3, 3], "a": "body", "b": "body", "words": 20},
                        {"kind": "hidden_body", "segments": [5, 5], "a": "body", "b": "body", "words": 30},
                        {"kind": "hidden_body", "segments": [20, 20], "a": "body", "b": "body", "words": 10}])
    assert [m["segments"] for m in merged] == [[3, 5], [20, 20]] and merged[0]["words"] == 50
    assert AR._fold("hola, mundo.  Bien") in AR._fold("x hola mundo bien y")            # punctuation-blind (trial D06)


def test_resolution_keeps_agreed_types_and_records_every_basis(tmp_path):
    pkg = package(tmp_path)
    case = pkg.cases["D01"]
    a, b = annotation(pkg, "D01", "A"), annotation(pkg, "D01", "B")
    items = AR.triggers(case, a, b)
    hidden = next(i for i in items if i["kind"] == "hidden_body")
    heading = idx(pkg, "D01", "Las fechas")
    hidden_run = dict(hidden, segments=[idx(pkg, "D01", "La alcaldía"), idx(pkg, "D01", "El presupuesto")])
    decisions = {hidden_run["item_id"]: {"decision": "label", "label": "body", "why": "w"}}
    out = AR.resolve(case, a, b, [hidden_run], decisions)
    labels = {}
    for first, last, lab in out["resolved"]["segments"]:
        for k in range(first, last + 1):
            labels[k] = lab
    assert labels[heading] == "subheading"                              # a decision over a run keeps the subheading (trial D01)
    assert out["basis"][idx(pkg, "D01", "El presupuesto")] == "adjudicated" and out["basis"][heading] == "agreed"
    esc = {"kind": "doubt", "segments": hidden_run["segments"], "options": ["complete", "not_visible"], "words": 60, "item_id": "D01-09"}
    out2 = AR.resolve(case, a, b, [esc], {"D01-09": {"decision": "escalate", "recommendation": "not_visible", "alternative": "complete"}})
    assert out2["baea_pending"] == ["D01-09"] and "unsure" not in {r[2] for r in out2["resolved"]["segments"]}   # labels untouched
    disputed = AR.resolve(case, a, annotation(pkg, "D01", "B", heading="body"), [], {})
    assert "conservative_exclusion" in disputed["basis"]
    ref = AR.reference(pkg, {"D01": out}, provenance={"annotator_A": "m"})
    assert ref["not_human_gold"] is True and ref["schema"] == AR.REFERENCE_SCHEMA
    assert "barrios" not in json.dumps(ref, ensure_ascii=False)        # the reference holds no publisher text


def test_the_expert_check_draws_clear_cases_strata_and_an_exclusion_audit():
    refs = {f"C{i}": {"items_routed": 0 if i % 3 else 1, "basis": ["agreed", "conservative_exclusion"] if i % 4 == 0 else ["agreed"]}
            for i in range(30)}
    out = AR.expert_check(refs, n_random=5, seed=1, strata={"recipes": ["C3", "C6", "C9"]}, per_stratum=2, exclusion_audit=3)
    assert len(out["random_clear_cases"]) == 5 and all(refs[c]["items_routed"] == 0 for c in out["random_clear_cases"])
    assert len(out["targeted"]["recipes"]) == 2 and len(out["exclusion_audit"]) == 3
    assert out == AR.expert_check(refs, n_random=5, seed=1, strata={"recipes": ["C3", "C6", "C9"]}, per_stratum=2, exclusion_audit=3)


# --- BAEA ----------------------------------------------------------------------------------------------------------------


def request(port, method, path, body=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request(method, path, body=None if body is None else json.dumps(body), headers={"Host": f"127.0.0.1:{port}", "Content-Type": "application/json"})
    r = c.getresponse()
    data = r.read()
    c.close()
    return r.status, json.loads(data) if data.startswith(b"{") else data


def test_baea_serves_prepared_items_and_records_answers(tmp_path):
    pkg = package(tmp_path)
    case = pkg.cases["D01"]
    item = AR.baea_item(case, {"item_id": "D01-01", "kind": "doubt", "segments": [2, 3]},
                        {"question": "Visible or not?", "recommendation": "not_visible", "alternative": "complete", "why": "hidden by markup"})
    (pkg.directory / "agent").mkdir()
    (pkg.directory / "agent" / "baea_items.json").write_text(json.dumps({"schema": "baea-items/v1", "package_id": pkg.package_id,
                                                                          "reference_sha256": "r" * 64, "items": [item]}), encoding="utf-8")
    server = baea.make_server(pkg, None, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    try:
        status, items = request(port, "GET", "/api/items")
        assert status == 200 and items["items"][0]["item_id"] == "D01-01"
        status, view = request(port, "GET", "/api/item/D01-01")
        assert view["passage"][0]["i"] == view["context"][0] and any(p["disputed"] for p in view["passage"])
        assert request(port, "POST", "/api/decision", {"item_id": "D01-01", "action": "discuss", "note": ""})[0] == 409
        assert request(port, "POST", "/api/decision", {"item_id": "D01-01", "action": "correct", "value": "boring"})[0] == 409
        status, out = request(port, "POST", "/api/decision", {"item_id": "D01-01", "action": "confirm", "value": "not_visible"})
        assert status == 200 and out["state"]["D01-01"]["closed"] and out["event"]["reference_sha256"] == "r" * 64
    finally:
        server.shutdown()
        server.server_close()
    events = (pkg.directory / "agent" / "baea_events.jsonl").read_text(encoding="utf-8")
    assert "barrios" not in events                                    # no publisher text in the answers


# --- monitoring --------------------------------------------------------------------------------------------------------------


def rows(n, **fixed):
    base = {k: False for k in M.SHARES}
    return [{**base, "body_words": 400 + i, **fixed} for i in range(n)]


def test_profiles_and_drift_flag_shifts_and_respect_small_windows():
    a, b = M.profile(rows(30, title=True)), M.profile(rows(20, title=False))
    d = M.drift(a, b)
    assert d["state"] == "ANOMALY" and {x["metric"] for x in d["anomalies"]} == {"title"}
    assert M.drift(a, M.profile(rows(30, title=True)))["state"] == "OK"
    assert M.drift(a, M.profile(rows(3)))["state"] == "INSUFFICIENT_DATA"
    long = [{**r, "body_words": 2000 + i} for i, r in enumerate(rows(20, title=True))]
    assert any(x["metric"] == "body_words" for x in M.drift(a, M.profile(long))["anomalies"])
    assert M.section_of("https://x.test/deportes/futbol/a-1") == "deportes" and M.section_of("https://x.test/") == "_other"


def test_holds_are_a_label_read_at_selection_time():
    # empty until CPD-0048 (2026-12-04) added its two scientific deferrals; no diagnostic hold is open
    assert sorted((h["outlet_id"], h["kind"], h["decision"]) for h in M.holds()) == [
        ("co_el_nuevo_siglo", "scientific_deferral", "CPD-0048"), ("cr_la_nacion", "scientific_deferral", "CPD-0048")]
    register = [{"outlet_id": "o", "from": "2026-11-01", "to": "2026-11-10", "reason": "template change"}]
    assert M.is_held("o", "2026-11-05T10:00", register) and not M.is_held("o", "2026-11-12", register)
    assert not M.is_held("p", "2026-11-05", register)
    assert M.is_held("o", "2027-01-01", [{"outlet_id": "o", "from": "2026-12-01"}])          # open while unset
