"""``content-quality/8`` (a candidate, not adopted): ``/5`` except that a hidden element is no shown wall and that two brand
sections are paid content. Synthetic markup only; every sentence is invented."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from coprepan import adoption, content_quality as Q, content_quality_8 as Q8
from test_content_quality_6 import good

REPOSITORY = Path(__file__).resolve().parents[1]
PAGE = "https://www.elobservador.com.uy/nacional/una-nota-de-prueba"
PROMPT = "Esta nota es exclusiva para suscriptores"


def page(inner, free=None):
    node = {"@type": "NewsArticle", "headline": "Una nota"}
    if free is not None:
        node["isAccessibleForFree"] = free
    return (f'<html><head><script type="application/ld+json">{json.dumps(node)}</script></head><body><article>'
            f"<p>El texto de la nota.</p>{inner}</article></body></html>")


def decide(html, url=PAGE):
    five = Q.assess(good(), url=url, ruleset=Q.RULESET_5, access=Q.access_features(html))
    eight = Q8.assess(good(), url=url, access=Q8.access_features(html))
    return five["decision"], eight["decision"]


def hits(html):
    return Q8.access_features(html)["paywall_prompt_hits"]


def test_a_prompt_inside_a_hidden_element_is_no_wall():
    html = page(f'<div class="stopper" hidden><p>{PROMPT}</p></div>', free=True)
    assert decide(html) == (Q.UNSURE, Q.ACCEPT)
    features = Q8.access_features(html)
    assert features["version"] == "access-features/2" and features["hidden_paywall_prompt_hits"] == 1


def test_the_same_prompt_shown_still_decides_as_before():
    assert decide(page(f"<div><p>{PROMPT}</p></div>", free=True)) == (Q.UNSURE, Q.UNSURE)
    assert decide(page(f"<div><p>{PROMPT}</p></div>", free=False)) == (Q.REJECT, Q.REJECT)


def test_the_declaration_alone_still_holds_a_page_back():
    assert decide(page(f"<div hidden><p>{PROMPT}</p></div>", free=False)) == (Q.REJECT, Q.UNSURE)


@pytest.mark.parametrize("attribute", ['hidden', 'hidden=""', 'style="display:none"', 'style="DISPLAY : none !important;"',
                                       'style="color:red; visibility: hidden"', 'hidden="until-found"'])
def test_the_ways_markup_hides(attribute):
    assert hits(page(f"<div {attribute}><p>{PROMPT}</p></div>")) == 0


@pytest.mark.parametrize("attribute", ['aria-hidden="true"', 'data-hidden="1"', 'class="hidden"', 'style="backface-visibility:hidden"',
                                       'style="display:none; display:block"', 'hidden style="display:flex"',
                                       'data-style="display:none"'])
def test_what_does_not_hide_leaves_the_prompt_counted(attribute):
    assert hits(page(f"<div {attribute}><p>{PROMPT}</p></div>")) == 1


def test_nested_hidden_elements_and_void_elements():
    nested = f'<div hidden><div><img src="x"><br><input type="hidden"><div style="display:none"><p>{PROMPT}</p></div></div></div>'
    assert hits(page(nested)) == 0
    after = page(f'<div hidden><img src="x"><br/></div><p>{PROMPT}</p>')
    assert hits(after) == 1                                   # the element ends where its own end tag stands
    assert hits(page(f'<input hidden><meta style="display:none"><p>{PROMPT}</p>')) == 1      # a void element holds nothing


@pytest.mark.parametrize("inner", [
    f"<div hidden><p>{PROMPT}</p>",                             # never closed
    f"<section><span hidden>x</section><p>{PROMPT}</p></span>",  # ended by the ancestor, its own end tag comes later
    f"<p hidden>aviso<div>{PROMPT}</div></p>",                  # a block ends the paragraph: the prompt is outside it
    f"<ul><li hidden>uno<li>{PROMPT}</li></ul>",                # the next item ends the hidden one
    f'<div style="visibility:hidden"><span style="visibility:visible">{PROMPT}</span></div>',
])
def test_markup_read_conservatively_never_loses_a_shown_wall(inner):
    assert hits(f"<html><body>{inner}</body></html>") == 1


def test_a_hidden_document_is_not_an_empty_page():
    assert hits(f'<html style="visibility:hidden"><body hidden style="display:none"><p>{PROMPT}</p></body></html>') == 1


def test_a_prompt_in_a_script_or_comment_of_a_hidden_element_changes_nothing():
    html = page(f'<div hidden><script>var a = "</div>";</script><!-- </div> --><p>{PROMPT}</p></div><p>Otra frase.</p>')
    assert hits(html) == 0 and "Otra frase." in Q8.without_hidden(html)


def test_a_page_without_hidden_markup_is_read_byte_for_byte():
    html = page(f"<p>{PROMPT}</p>")
    assert Q8.without_hidden(html) == html


def test_the_two_brand_sections_are_paid_content():
    html = page("")
    for url in ("https://www.semana.com/hablan-las-marcas/articulo/una-nota/", "https://www.elobservador.com.uy/brand-studio/una-nota"):
        assert decide(html, url) == (Q.ACCEPT, Q.REJECT)
        assert Q8.assess(good(), url=url, access=Q8.access_features(html))["reasons"] == ["sponsored"]
    for url in ("https://www.semana.com/economia/hablan-las-marcas-de-carros/", "https://www.example.org/brand-studio/una-nota",
                "https://www.elobservador.com.uy/nacional/brand-studio", None):
        assert not Q8.branded_content(url)


def test_the_corpus_rules_are_those_of_the_fifth_set():
    access = Q8.access_features(page(""))
    pages = [{"fetch_id": f"f{i}", "outlet_id": "o", "url": f"{PAGE}-{i}", "fetched_at": f"2026-12-0{i}",
              "features": good(body_text_sha256="same"), "extracted": True, "access": access} for i in (1, 2)]
    decisions = Q8.assess_corpus(pages)
    assert [decisions[k]["decision"] for k in ("f1", "f2")] == [Q.ACCEPT, Q.REJECT]
    assert decisions["f2"]["reasons"] == ["duplicate_of_earlier"] and decisions["f1"]["ruleset"] == "content-quality/8"


def test_the_fifth_sets_access_features_are_refused_and_missing_ones_are_unsure():
    with pytest.raises(ValueError):
        Q8.assess(good(), url=PAGE, access=Q.access_features(page("")))
    assert Q8.assess(good(), url=PAGE)["unsure"] == ["access_unknown"]


def test_the_candidate_is_in_no_default_and_the_frozen_file_is_unchanged():
    assert "content-quality/8" not in Q.RULESETS
    assert adoption.CORE != "content-quality/8" and adoption.EXTRACTOR == "article_html/0.4.2"  # /9 reads /8 (CPD-0073)
    freeze = json.loads((REPOSITORY / "docs/intake/validation/CORE_REQUALIFICATION_FREEZE_2026-12-04.json").read_text(encoding="utf-8"))

    def find(node):
        if isinstance(node, dict):
            if "src/coprepan/content_quality.py" in node:
                return node["src/coprepan/content_quality.py"]
            for value in node.values():
                if (found := find(value)) is not None:
                    return found
        return None

    text = (REPOSITORY / "src/coprepan/content_quality.py").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(text).hexdigest() == find(freeze)
