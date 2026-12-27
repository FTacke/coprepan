"""The human check of the rules of 2026-12-25/26: the classification of a page by the change that decided it, the stratified draw
with its inclusion probabilities, the blind population case served by the BODY reviewer (category, note, no machine label while a
case is open), and a scoring that is design-weighted and refuses while an answer is missing. Synthetic pages only.
"""

import hashlib
import http.client
import json
import sys
import threading
from pathlib import Path

import pytest

from coprepan import body_review as R
from coprepan import rules_check as C
from test_body_quality import HEADLINE, TEXT
from test_phase3_metadata import ld

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "scripts"))
import rules_check as S  # noqa: E402


def decision(value, reasons=(), **evidence):
    return {"decision": value, "reasons": list(reasons), "evidence": evidence}


def test_a_page_belongs_to_the_change_that_decided_it():
    accept = decision("ACCEPT")
    assert C.classify(accept, accept, accept) == (C.KEPT, C.KEPT)
    for reasons, evidence, family in (            # removed on 25 December
            (["service_page"], {}, "service_page"), (["not_editorial_page"], {}, "paid_notice"),
            (["sponsored"], {"paid_family": "paid_section"}, "paid_section"), (["sponsored"], {}, "paid_section"),
            (["sponsored"], {"paid_labels": ["ld_brand_author"]}, "paid_label")):
        removed = decision("REJECT", reasons, **evidence)
        assert C.classify(accept, removed, removed) == (C.REMOVED, family)
    for reasons, evidence, family in (            # removed on 26 December: the rules of the 25th still accept the page
            (["reader_contribution"], {}, "reader_contribution"), (["company_release"], {}, "company_release"),
            (["commercial_content"], {}, "commercial_content"),
            (["sponsored"], {"paid_labels": ["semana_supported_content"]}, "semana_support_line")):
        assert C.classify(accept, accept, decision("REJECT", reasons, **evidence)) == (C.REMOVED, family)
    # a removal of the 25th stays one although a rule of the 26th matches the page as well
    paid = decision("REJECT", ["sponsored"])
    both = decision("REJECT", ["sponsored", "commercial_content"], paid_labels=["semana_supported_content"])
    assert C.classify(accept, paid, both) == (C.REMOVED, "paid_section")
    unsure = decision("UNSURE")
    relaxed = decision("ACCEPT", declaration_not_a_restriction="www.semana.com")
    assert C.classify(unsure, relaxed, relaxed) == (C.ADMITTED, "access_relaxation")
    assert C.classify(paid, accept, accept) == (C.ADMITTED, "false_exclusion_corrected")
    # a page both reject was not decided by the changes, whatever reason is new on it
    short = decision("REJECT", ["too_short", "service_page"])
    assert C.classify(decision("REJECT", ["too_short"]), short, short) is None
    assert {f for (d, f) in S.PLAN if d == C.REMOVED} == set(C.FAMILY_CATEGORIES)
    assert all(categories <= set(R.CATEGORIES) for categories in C.FAMILY_CATEGORIES.values())


def units(**outlets):
    return [{"unit": f"{o}:{i:03d}", "outlet_id": o} for o, n in outlets.items() for i in range(n)]


def test_the_draw_is_stratified_by_outlet_seeded_and_states_every_probability():
    members = units(big=80, mid=30, tiny=2, one=1)
    cases, strata = C.draw_family(members, 12, label="reader_contribution", domain=C.REMOVED, family="reader_contribution", seed=5)
    assert sum(s["N"] for s in strata.values()) == len(members) and len(cases) == 12
    assert set(strata) == {"reader_contribution|big", "reader_contribution|mid", "reader_contribution|otros"}
    assert strata["reader_contribution|otros"]["N"] == 3 and all(s["n"] >= 2 for s in strata.values())
    assert all(c["inclusion_probability"] == strata[c["stratum"]]["n"] / strata[c["stratum"]]["N"] for c in cases)
    again, _ = C.draw_family(list(reversed(members)), 12, label="reader_contribution", domain=C.REMOVED,
                             family="reader_contribution", seed=5)
    assert sorted(c["unit"] for c in again) == sorted(c["unit"] for c in cases)        # the order of the frame does not matter
    other, _ = C.draw_family(members, 12, label="reader_contribution", domain=C.REMOVED, family="reader_contribution", seed=6)
    assert sorted(c["unit"] for c in other) != sorted(c["unit"] for c in cases)
    all_of_them, strata = C.draw_family(units(a=3, b=2), 20, label="x", domain=C.REMOVED, family="x", seed=1)
    assert len(all_of_them) == 5 and all(s["n"] == s["N"] for s in strata.values())
    assert C.allocate({"a": 10, "b": 1, "c": 30}, 10) == {"a": 2, "b": 1, "c": 7}
    with pytest.raises(C.CheckError, match="without a draw"):
        C.draw_family(units(a=3, b=3), 3, label="x", domain=C.REMOVED, family="x", seed=1, strata={"x|a": units(a=3), "x|b": units(b=3)},
                      per_stratum={"x|a": 3, "x|b": 0})


def row(case_id, stratum, N, n, core, *, domain=C.REMOVED, family="service_page", category="other_non_editorial", complete=True):
    return {"case_id": case_id, "domain": domain, "family": family, "stratum": stratum, "N": N, "n": n, "core": core,
            "category": category, "complete": complete, "blind": True}


def test_the_estimates_are_weighted_by_the_design():
    # 2 of a stratum of 90 (both wrongly removed) and 2 of a stratum of 10 (neither): 90 %, not the sample's 50 %
    rows = [row("P1", "a", 90, 2, "yes"), row("P2", "a", 90, 2, "yes"), row("P3", "b", 10, 2, "no"), row("P4", "b", 10, 2, "no")]
    result = C.score_population(rows)
    wrong = result["domains"][C.REMOVED]["all"]["wrongly_removed (CORE ja)"]
    assert (wrong["sample_yes"], wrong["sample_n"], wrong["frame_documents"]) == (2, 4, 100)
    assert wrong["estimate"] == pytest.approx(0.9) and wrong["estimated_documents"] == 90
    assert wrong["interval_95"][0] < 0.9 < wrong["interval_95"][1]
    assert result["strata"]["a"] == {"N": 90, "n": 2, "judged": 2, "core": {"yes": 2}, "category": {"other_non_editorial": 2}}
    assert C.wilson_upper(20) == pytest.approx(0.161, abs=0.001)


def test_the_extraction_change_is_measured_block_by_block():
    def block(human, new, old, words=10):
        return {"human": human, "new": new, "old": old, "words": words}

    rows = [{"case_id": "B1", "family": "changed", "stratum": "changed", "N": 20, "n": 2, "complete": True,
             "blocks": [block("article", True, False, 40), block("article", True, True)]},
            {"case_id": "B2", "family": "changed", "stratum": "changed", "N": 20, "n": 2, "complete": True,
             "blocks": [block("foreign", True, False, 7), block("article", False, True, 5)]}]
    result = C.score_body(rows)
    cases = result["cases_with"]["changed"]
    assert cases["added_block_is_foreign (false positive of the change)"]["sample_yes"] == 1
    assert cases["added_block_is_article (what the change recovers)"]["sample_yes"] == 1
    assert cases["removed_by_the_change_but_article"]["sample_yes"] == 1
    assert result["words"]["changed"] == {"added_article": 40, "added_foreign": 7, "removed_article": 5}


# --- the packages ------------------------------------------------------------------------------------------------------------


def stored_page(n, url, extra=""):
    html = (f'<html lang="es"><head>{ld(headline=HEADLINE + f" {n}")}</head><body><nav><a href="/">Inicio</a></nav><main><article>'
            f'<h1>{HEADLINE} {n}</h1><div class="cuerpo">{TEXT}<p>Párrafo propio número {n} del artículo con texto suficiente '
            f'para ser un bloque.</p>{extra}</div></article></main></body></html>')
    body = html.encode("utf-8")
    stored = {"body_sha256": hashlib.sha256(body).hexdigest(), "fetch_started_at": "2026-12-20T10:00:00Z",
              "request": {"requested_url": url},
              "response": {"status": 200, "content_type": "text/html", "headers": [], "content_encoding": "identity"}}
    return stored, body


def drawn(case_id, domain, family, n, outlet="cl_la_tercera"):
    return {"case_id": case_id, "fetch_id": f"fet_{n:02d}" + "0" * 20, "outlet_id": outlet, "domain": domain, "family": family,
            "extractor": "article_html/0.4.2", "stratum": f"{family}|{outlet}", "N": 10, "inclusion_probability": 0.2}


def packages(tmp_path):
    check = tmp_path / "check"
    plan = {"core": [(drawn("P001", C.REMOVED, "reader_contribution", 1), "https://www.latercera.com/cartas-al-director/noticia/x/"),
                     (drawn("P002", C.KEPT, C.KEPT, 2), "https://www.latercera.com/nacional/noticia/y/")],
            "body": [(drawn("B01", "body", "unchanged", 3, "co_el_espectador"), "https://www.elespectador.com/bogota/z/")]}
    for part, entries in plan.items():
        materials, sealed, strata = {}, [], {}
        for case, url in entries:
            stored, body = stored_page(int(case["case_id"][1:]), url)
            build = S.population_material if part == "core" else S.body_material
            materials[case["fetch_id"]] = build(case, stored, body, "cl")
            sealed.append(S._sealed(case))
            strata[case["stratum"]] = {"domain": case["domain"], "family": case["family"], "N": 10, "n": 2 if part == "core" else 1}
        meta = {"task": C.TASK_POPULATION if part == "core" else C.TASK_BODY, "reveal": R.REVEAL_AFTER_ALL, "strata": strata,
                "versions": {"extractor": "per case"}}
        R.write_package(check / part, cases=sealed, materials=materials, meta=meta, repository=REPOSITORY)
    return check


def answer(journal, case_id, category="editorial", core="yes", note=""):
    case = journal.package.cases[case_id]
    events = [("category", {"value": category})] if case.get("questions") else []
    events += [("label_block", {"index": b["index"], "text_sha256": b["text_sha256"], "label": "article"}) for b in case["blocks"]]
    events += [("title", {"label": "correct"})] if case["title_blocks"] else []
    events += [("completeness", {"values": ["complete"]}), ("core", {"value": core, "reason": note}), ("finalize", {})]
    for kind, payload in events:
        journal.append({"kind": kind, "case_id": case_id, "payload": payload})


def test_a_population_case_shows_no_decision_and_asks_category_completeness_and_core(tmp_path):
    check = packages(tmp_path)
    package = R.Package(check / "core")
    text = json.dumps(package.cases["P001"], ensure_ascii=False)
    for word in ("reader_contribution", "content-quality", "REJECT", "ACCEPT", "stratum", "cartas-al-director", '"domain"'):
        assert word not in text, word
    case = package.cases["P001"]
    assert case["blocks"] == [] and case["title_blocks"] == [] and case["url"].startswith("https://www.latercera.com/ …")
    assert any("Párrafo propio número 1" in b["text"] for b in case["page_text"])
    key = package.key()
    assert key["P001"]["machine"]["core"] == {"ruleset": "content-quality/11", "decision": "REJECT", "reasons": ["reader_contribution"]}
    assert key["P001"]["machine"]["earlier"]["decision"] == "ACCEPT" and key["P002"]["machine"]["core"]["decision"] == "ACCEPT"

    journal = R.Journal(package)
    assert journal.state["P001"]["open_items"] == ["category", "completeness", "core"]
    for kind, payload in (("category", {"value": "reader_contribution"}), ("completeness", {"values": ["complete"]}),
                          ("core", {"value": "yes", "reason": ""})):
        journal.append({"kind": kind, "case_id": "P001", "payload": payload})
    assert journal.state["P001"]["open_items"] == ["core_reason"]          # a note unless editorial and CORE
    with pytest.raises(R.ReviewError, match="not a category"):
        journal.append({"kind": "category", "case_id": "P001", "payload": {"value": "advert"}})
    body = R.Journal(R.Package(check / "body"))
    with pytest.raises(R.ReviewError, match="asks no category"):
        body.append({"kind": "category", "case_id": "B01", "payload": {"value": "editorial"}})


def request(port, method, path, body=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    connection.request(method, path, body=None if body is None else json.dumps(body),
                       headers={"Host": f"127.0.0.1:{port}", "Content-Type": "application/json"})
    response = connection.getresponse()
    data = response.read()
    connection.close()
    return response.status, data


def test_no_machine_label_is_served_while_any_case_is_open(tmp_path):
    package = R.Package(packages(tmp_path) / "core")
    server = R.make_server(package, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        answer(server.journal, "P001", "reader_contribution", "no", "Leserbrief")
        assert request(port, "GET", "/api/case/P001/machine")[0] == 403          # closed, but another case is open
        assert json.loads(request(port, "GET", "/api/package")[1])["task"] == C.TASK_POPULATION
        answer(server.journal, "P002")
        status, data = request(port, "GET", "/api/case/P001/machine")
        assert status == 200 and json.loads(data)["machine"]["core"]["decision"] == "REJECT"
    finally:
        server.shutdown()
        server.server_close()


def score(check, out, *extra):
    return S.main(["score", "--check", str(check), "--reviewer", "Probeperson", "--out", str(out), *extra])


def test_the_score_is_refused_until_every_case_of_both_packages_is_answered_blind(tmp_path, capsys):
    check, out = packages(tmp_path), tmp_path / "result.json"
    core, body = R.Journal(R.Package(check / "core")), R.Journal(R.Package(check / "body"))
    assert score(check, out) == 2 and not out.exists()
    answer(core, "P001", "editorial", "yes")
    assert score(check, out) == 2
    assert "1 of 2 cases are not closed" in capsys.readouterr().err and not out.exists()
    answer(core, "P002")
    assert score(check, out) == 2 and not out.exists()                            # the extraction package is still open
    answer(body, "B01")
    assert score(check, out) == 0
    result = json.loads(out.read_text(encoding="utf-8"))
    wrong = result["rules"]["domains"][C.REMOVED]["all"]["wrongly_removed (CORE ja)"]
    assert (wrong["sample_yes"], wrong["sample_n"], wrong["estimated_documents"]) == (1, 1, 10)
    assert result["reviewer_as_stated"] == "Probeperson" and result["packages"]["core"]["cases"] == 2
    assert result["extraction_change"]["cases_with"]["unchanged"]["0_4_4_keeps_foreign"]["sample_n"] == 1
    assert score(check, out) == 2                                                 # written once
    with pytest.raises(R.ReviewError, match="rules_check"):
        package = R.Package(check / "core")
        R.score(package, R.export(package, R.Journal(package)))


def test_an_answer_changed_after_the_labels_were_shown_is_not_blind(tmp_path):
    check, out = packages(tmp_path), tmp_path / "result.json"
    core, body = R.Journal(R.Package(check / "core")), R.Journal(R.Package(check / "body"))
    answer(core, "P001", "editorial", "yes")
    answer(core, "P002")
    answer(body, "B01")
    for kind, payload in (("reveal", {}), ("reopen", {}), ("core", {"value": "no", "reason": "nachher"}), ("finalize", {})):
        core.append({"kind": kind, "case_id": "P001", "payload": payload})
    assert score(check, out) == 2 and not out.exists()
    assert score(check, out, "--include-not-blind") == 0
    assert json.loads(out.read_text(encoding="utf-8"))["packages"]["core"]["not_blind"] == 1
