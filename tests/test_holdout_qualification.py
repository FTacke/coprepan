"""CPD-0046: the holdout's protection by start time, credits split from captions (text-types/2), the access statements of a
page, the compact agent packet and adjudication bundle (agent-reference-packet/v2), the count of possible BODY losses and the
exclusion audit that looks at them first. Synthetic material only."""

import hashlib
import json
from pathlib import Path

import pytest

from coprepan import agent_reference as AR
from coprepan import extraction as E
from coprepan import gold_review as G
from coprepan import text_types as T
from coprepan import validation_holdout as V

REPOSITORY = Path(__file__).resolve().parents[1]


# --- the holdout register ---------------------------------------------------------------------------------------------


def register(tmp_path, **extra):
    path = tmp_path / V.PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema": V.SCHEMA, "runs": [{"run_id": "acq1-20261101T000000000000Z-aaaa"}], **extra}), encoding="utf-8")
    return V.holdout_runs(tmp_path)


def test_runs_started_after_the_protection_instant_are_holdout_before_they_are_listed(tmp_path):
    plain = register(tmp_path)
    assert "acq1-20261101T000000000000Z-aaaa" in plain and "acq1-20261128T120000000000Z-bbbb" not in plain
    runs = register(tmp_path, protected_from="2026-11-28T11:00:00Z")
    assert "acq1-20261128T120000000000Z-bbbb" in runs                      # after the instant: protected, not listed
    assert "acq1-20261115T092012103473Z-621c41779dc2" not in runs          # a development run of the weekend
    assert "acq1-20261128T110000000000Z-cccc" in runs                      # at the instant
    assert "not-a-run-id" in runs                                          # unreadable start: the conservative reading
    assert frozenset(runs) == {"acq1-20261101T000000000000Z-aaaa"}         # the listing itself is unchanged
    assert V.run_started("acq1-20261115T092012103473Z-x").microsecond == 103473
    with pytest.raises(V.HoldoutError):
        register(tmp_path, protected_from="2026-11-28T11:00:00")           # an instant without a time zone is refused


def test_the_repository_register_protects_everything_from_the_commission_on():
    runs = V.holdout_runs()
    assert runs.protected_from is not None and runs.protected_from.isoformat() >= "2026-11-28"
    assert "acq1-20261115T092012103473Z-621c41779dc2" not in runs          # development stays development


# --- credits are metadata, not caption text ---------------------------------------------------------------------------


@pytest.mark.parametrize("text, caption, credit", [
    ("El alcalde durante la sesión del concejo. Foto: EFE", "El alcalde durante la sesión del concejo.", "Foto: EFE"),
    ("El alcalde durante la sesión del concejo (Foto: AP)", "El alcalde durante la sesión del concejo", "(Foto: AP)"),
    ("Foto: EFE | El alcalde durante la sesión del concejo", "El alcalde durante la sesión del concejo", "Foto: EFE |"),
    ("Manifestantes frente al Congreso en Lima | Crédito: Juan Pérez", "Manifestantes frente al Congreso en Lima", "| Crédito: Juan Pérez"),
    ("Vista del archivo histórico de la ciudad en el centro", "Vista del archivo histórico de la ciudad en el centro", None),
])
def test_split_credit(text, caption, credit):
    (a, b), credits = T.split_credit(text)
    assert text[a:b] == caption
    assert [text[x:y].strip() for x, y in credits] == ([credit] if credit else [])


def b(i, kind, role, text, reason=None):
    out = {"index": i, "kind": kind, "role": role, "text": text}
    if reason:
        out["selection"] = {"rule": "body-select/1", "decision": "excluded", "reason": reason}
    return out


def test_captions_lose_their_credits_and_credits_are_recorded():
    record = {"blocks": [b(0, "title", E.ROLE_TITLE, "El concejo aprueba el plan"),
                         b(1, "caption", E.ROLE_NON_BODY, "El alcalde durante la sesión del concejo. Foto: EFE"),
                         b(2, "paragraph", E.ROLE_BODY, "La alcaldía anunció un plan de obras para los barrios del sur."),
                         b(3, "paragraph", E.ROLE_NON_BODY, "Foto: Archivo / La Prensa", reason="module_caption"),
                         b(4, "paragraph", E.ROLE_BODY, "Las obras comenzarán en enero.")]}
    typed = T.units(record)
    cap = next(u for u in typed["units"] if u["text_type"] == "caption")
    assert T.unit_text(record, cap) == "El alcalde durante la sesión del concejo." and cap["words"] == 7
    assert T.text_of(record, typed["units"], ("caption",)) == "El alcalde durante la sesión del concejo."
    assert {c["block_index"] for c in typed["credits"]} == {1, 3}
    assert typed["version"] == "text-types/2"
    assert "EFE" not in json.dumps(typed)                                   # credits are places, never copied text


# --- the page's own statements ----------------------------------------------------------------------------------------


PAYWALLED = ('<html><head><script type="application/ld+json">{"@type":"NewsArticle","headline":"Uno","isAccessibleForFree":false,'
             '"hasPart":{"@type":"WebPageElement","isAccessibleForFree":"False","cssSelector":".paywall"},'
             '"articleBody":"' + " ".join(["palabra"] * 300) + '"}</script></head><body></body></html>')


def test_the_access_statements_are_read_from_json_ld():
    st = G.stated(PAYWALLED)
    assert st["is_accessible_for_free"] == ["false"] and st["not_free_parts"] == [".paywall"]
    assert G.stated("<html></html>")["is_accessible_for_free"] == []


# --- the compact packet -------------------------------------------------------------------------------------------------


BODY = ("La alcaldía anunció un plan de obras para los barrios del sur de la ciudad con un presupuesto de diez millones. " * 3).strip()
HTML = ("<html><head><script type='application/ld+json'>{\"@type\":\"NewsArticle\",\"headline\":\"El concejo aprueba el plan\","
        "\"isAccessibleForFree\":true,\"articleBody\":\"" + BODY + " " + " ".join(["oculto"] * 120) + " " + BODY + "\"}</script></head>"
        "<body><nav><a>Inicio</a></nav><article><h1>El concejo aprueba el plan</h1>"
        "<p>" + BODY + "</p><p>Suscríbete a nuestro boletín de noticias para recibir las novedades del día en tu correo.</p>"
        "<p>" + BODY + "</p></article></body></html>")


def package(tmp_path):
    page = {"fetch_id": "f1", "outlet_id": "o", "url": "https://x.test/1", "fetched_at": None,
            "body_sha256": hashlib.sha256(HTML.encode()).hexdigest()}
    materials = {"f1": G.case_material("", page, HTML, country_id="uy")}
    G.write_package(tmp_path / "pkg", kind="DIAGNOSTIC", cases=[{"case_id": "D01", "fetch_id": "f1", "component": "diagnostic"}],
                    materials=materials, design={}, meta={}, repository=REPOSITORY)
    return G.Package(tmp_path / "pkg")


def test_the_compact_packet_replaces_the_stated_body_by_marks(tmp_path):
    pkg = package(tmp_path)
    case = pkg.cases["D01"]
    ev = AR.stated_evidence(case)
    segs = case["view"]["segments"]
    marks = {s["text"][:12]: m for s, m in zip(segs, ev["marks"])}
    assert marks["La alcaldía "] == "+" and marks["Suscríbete a"] == "-"
    assert ev["words_in_no_segment"] == 120 and ev["is_accessible_for_free"] == ["true"]
    text = AR.packet_text(pkg, "D01")
    assert text.startswith(f"# packet {AR.PACKET_SCHEMA_2}\ncase_id: D01\nview_sha256: {case['view']['sha256']}")
    assert "120 are in no segment" in text and text.count("oculto") == 0      # the stated body itself is not in the packet
    assert len(text.splitlines()) == 13 + len(segs)
    for word in ("role", "selection", "ACCEPT", "extractor", "body_text"):
        assert word not in text
    full = AR.annotator_input(pkg, "D01", instructions="INSTR", codebook="CODE")
    assert full.index("INSTR") < full.index("CODE") < full.index("# packet")
    assert len(text.encode()) < len(json.dumps(AR.packet(pkg, "D01"), ensure_ascii=False).encode())


def test_the_adjudication_bundle_shows_both_readings_around_the_items(tmp_path):
    pkg = package(tmp_path)
    case = pkg.cases["D01"]
    n = len(case["view"]["segments"])
    k = next(i for i, s in enumerate(case["view"]["segments"]) if s["text"].startswith("Suscríbete"))
    a = {"labels": [[1, n - 1, "body"]], "spans": [], "source_state": "complete", "core": {"value": "yes"}}
    bb = {"labels": [[1, n - 1, "body"], [k, k, "foreign"]], "spans": [], "source_state": "complete", "core": {"value": "yes"}}
    items = [i for i in AR.triggers(case, a, bb) if AR.route(i) == "adjudicate"]
    assert items and items[0]["kind"] == "disagreement"
    text = AR.adjudication_text(pkg, "D01", a, bb, items, context=0)
    assert f"{k}|p||0|-|body|foreign|Suscríbete" in text and "…" in text and items[0]["item_id"] in text


# --- possible BODY losses -----------------------------------------------------------------------------------------------


def test_possible_body_loss_is_counted_and_audited_first(tmp_path):
    pkg = package(tmp_path)
    case = pkg.cases["D01"]
    n = len(case["view"]["segments"])
    a = {"labels": [[1, n - 1, "body"]], "source_state": "complete", "core": {"value": "yes"}}
    bb = {"labels": [[1, n - 2, "body"]], "source_state": "complete", "core": {"value": "yes"}}
    out = AR.resolve(case, a, bb, [], {})                                  # a disagreement no item covered: excluded
    assert out["possible_body_loss"]["segments"] == [n - 1] and out["possible_body_loss"]["words"] > 0
    refs = {f"C{i}": {"items_routed": 1, "basis": ["agreed", "conservative_exclusion", "conservative_exclusion"],
                      "possible_body_loss": {"segments": [2] if i < 3 else [], "words": 9}} for i in range(10)}
    chosen = AR.expert_check(refs, n_random=0, seed=3, exclusion_audit=4)
    assert chosen["exclusion_audit_possible_body_loss"] == 2 and chosen["possible_body_loss_total"] == 3
    assert all(c in ("C0", "C1", "C2") and k == 2 for c, k in chosen["exclusion_audit"][:2])
    assert len(chosen["exclusion_audit"]) == 4 and len({tuple(x) for x in chosen["exclusion_audit"]}) == 4


# --- the expert check in BAEA -----------------------------------------------------------------------------------------


def test_a_case_check_is_confirmed_only_after_the_outside_was_checked_and_the_original_is_served(tmp_path):
    import http.client
    import threading

    from coprepan import baea

    pkg = package(tmp_path)
    n = len(pkg.cases["D01"]["view"]["segments"])
    item = {"schema": AR.BAEA_ITEM_SCHEMA, "item_id": "D01-check", "case_id": "D01", "kind": "case_check", "segments": [1, n - 2],
            "context": [0, n - 1], "part": "random_control", "question": "case check", "recommendation": None, "alternative": None,
            "rationale": "", "evidence": "random clear case"}
    (pkg.directory / "agent").mkdir()
    (pkg.directory / "agent" / "baea_items.json").write_text(json.dumps({"schema": "baea-items/v1", "package_id": pkg.package_id,
                                                                          "reference_sha256": "r" * 64, "items": [item]}), encoding="utf-8")
    server = baea.make_server(pkg, None, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]

    def call(method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        c.request(method, path, body=None if body is None else json.dumps(body), headers={"Host": f"127.0.0.1:{port}"})
        r = c.getresponse()
        data = r.read()
        csp = r.getheader("Content-Security-Policy")
        c.close()
        return r.status, data, csp

    try:
        status, data, _ = call("GET", "/api/items")
        assert json.loads(data)["items"][0]["part"] == "random_control"
        view = json.loads(call("GET", "/api/item/D01-check")[1])
        assert len(view["passage"]) == n                                    # the whole view, outside the region too
        assert call("POST", "/api/decision", {"item_id": "D01-check", "action": "confirm"})[0] == 409
        status, data, _ = call("POST", "/api/decision", {"item_id": "D01-check", "action": "confirm", "outside_checked": True})
        assert status == 200 and json.loads(data)["event"]["outside_checked"] is True
        status, data, csp = call("GET", "/source/D01")
        assert status == 200 and "script-src" not in csp and b"<script" not in data.lower()
        assert call("GET", "/source/D99")[0] == 404
        assert call("GET", "/app.css")[0] == 200
    finally:
        server.shutdown()
        server.server_close()


# --- the final reference after the expert check ------------------------------------------------------------------------


def test_finalize_applies_only_the_answered_corrections_and_records_each(tmp_path):
    pkg = package(tmp_path)
    case = pkg.cases["D01"]
    n = len(case["view"]["segments"])
    a = {"labels": [[1, n - 1, "body"]], "source_state": "complete", "core": {"value": "yes"}}
    res = AR.resolve(case, a, a, [], {})
    ref = AR.reference(pkg, {"D01": {**res, "items_routed": 0}}, provenance={})
    items = {"reference_sha256": "r" * 64, "items": [
        {"item_id": "D01-check", "case_id": "D01", "kind": "case_check", "part": "random_control", "segments": [1, n - 1], "context": [0, n - 1]},
        {"item_id": "D01-x000", "case_id": "D01", "kind": "exclusion_audit", "part": "exclusion_audit", "segments": [0, 0], "context": [0, 2]}]}
    ev = lambda iid, action, **kw: {"event_id": iid + action, "package_id": pkg.package_id, "reference_sha256": "r" * 64,
                                    "item_id": iid, "action": action, "value": kw.get("value"), "segments": kw.get("segments", [])}
    events = [ev("D01-check", "discuss"), ev("D01-check", "correct", value="unsure", segments=[{"i": 1, "label": "title"}]),
              ev("D01-x000", "alternative", value="body")]
    out = AR.finalize(ref, items, events, gate={"result": "PASSED"})
    fixed = {c["segment"]: (c["from"], c["to"]) for c in out["expert_check"]["corrections"]}
    assert fixed == {1: ("body", "title"), 0: ("foreign", "body")}
    final = out["cases"][0]
    assert final["basis"][0] == final["basis"][1] == AR.FINAL_BASIS and final["basis"][2] == "agreed"
    assert final["resolved"]["segments"][0] == [0, 0, "body"] and final["resolved"]["segments"][1] == [1, 1, "title"]
    assert ref["cases"][0]["basis"][0] == "agreed"                          # the checked reference itself is unchanged
    with pytest.raises(AR.ReferenceError, match="not complete"):
        AR.finalize(ref, items, events[:2], gate={"result": "PASSED"})
    with pytest.raises(AR.ReferenceError, match="not an answer"):
        AR.finalize(ref, items, [dict(events[1], reference_sha256="x" * 64), events[2]], gate={"result": "PASSED"})
