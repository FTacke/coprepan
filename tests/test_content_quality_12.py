"""``content-quality/12`` (CPD-0081): the publisher-bound rules of El Observador. Synthetic pages, every sentence invented."""

from __future__ import annotations

import json

from coprepan import content_quality as Q
from coprepan import content_quality_11 as Q11
from coprepan import content_quality_12 as Q12
from coprepan import extraction as E
from coprepan import pipeline_versions as V

URL = "https://www.elobservador.com.uy/nacional/las-obras-del-barrio-n1"
OTHER = "https://www.example.com.uy/nacional/las-obras-del-barrio-n1"
SENTENCE = "La junta aprobó anoche las obras del barrio y explicó que el trabajo empezará cuando termine el invierno en la ciudad."
WALL = '<div class="article-body stopper"{hidden}><p>Esta nota es exclusiva para suscriptores.</p></div>'
FEATURES = {"version": Q.FEATURES_VERSION, "http_status": 200, "words": 400, "function_word_share": 0.4, "frame_hits": 0,
            "paywall_hits": 0, "machine_text_hits": 0, "sponsored_hits": 0, "timestamp_led_share": 0.0, "title_text": "Un título",
            "declares_live_blog": False, "body_characters": 2400, "stated_body_characters": 0, "stated_body_text_characters": 0,
            "distinct_5gram_ratio": 0.99, "repeated_block_share": 0.0, "body_text_sha256": "a"}


def page(*, free: bool | None = True, classes: str = "content-free-true article-body content-protected-false",
         object_type: str = "Nota Free", section: str = "Nacional", hidden: str = " hidden", after: str = "") -> str:
    ld = {"@type": "NewsArticle", "headline": "Las obras", "articleSection": section}
    if free is not None:
        ld["isAccessibleForFree"] = free
    return (f'<html><head><script type="application/ld+json">{json.dumps(ld)}</script>'
            f'<script>window.objectType = "{object_type}";</script><script>window.objectType = "nostopper";</script></head>'
            f'<body><article class="{classes}"><p>{SENTENCE}</p></article>{WALL.format(hidden=hidden)}{after}</body></html>')


def record(paragraphs: int = 20, items: int = 0) -> dict:
    blocks = [{"role": E.ROLE_BODY, "kind": "paragraph", "text": SENTENCE} for _ in range(paragraphs)]
    blocks += [{"role": E.ROLE_BODY, "kind": "list_item", "text": "Zona afectada: el centro"} for _ in range(items)]
    return {"blocks": blocks}


def decide(module, html: str, *, url: str = URL, body: dict | None = None):
    body = record() if body is None else body
    return module.assess(dict(FEATURES), url=url, access=module.access_features(html, body, url))


def test_a_hidden_wall_template_is_no_shown_wall_and_a_free_article_is_accepted() -> None:
    assert decide(Q11, page())["decision"] == Q.UNSURE                              # what /11 makes of the template
    twelve = decide(Q12, page())
    assert twelve["decision"] == Q.ACCEPT and twelve["reasons"] == [] and twelve["ruleset"] == Q12.RULESET_12
    assert twelve["evidence"]["access"]["hidden_paywall_prompt_hits"] == 1


def test_a_shown_wall_stays() -> None:
    assert decide(Q12, page(hidden=""))["unsure"] == ["access_unclear"]


def test_public_access_needs_every_positive_statement() -> None:
    for html in (page(free=False, classes="content-free-false article-body content-protected-false"),
                 page(free=False), page(free=None), page(classes="article-body"),
                 page(classes="content-free-false article-body"), page(classes="content-free-true article-body content-protected-true")):
        decision = decide(Q12, html)
        assert decision["decision"] != Q.ACCEPT and "access_unclear" in decision["unsure"], html


def test_the_publisher_s_advertorial_type_and_brand_section_are_sponsored() -> None:
    for html in (page(object_type="PubliNota"), page(section="Brand Studio")):
        decision = decide(Q12, html)
        assert decision["decision"] == Q.REJECT and decision["reasons"] == ["sponsored"]


def test_a_sponsored_widget_of_the_page_frame_marks_nothing() -> None:
    widget = '<ul><li><span>CONTENIDO PATROCINADO</span><a href="/brand-studio/otra">Otra nota</a></li></ul>'
    assert decide(Q12, page(after=widget))["decision"] == Q.ACCEPT


def test_a_list_dominated_body_with_little_prose_is_a_service_listing() -> None:
    decision = decide(Q12, page(), body=record(paragraphs=5, items=15))
    assert decision["reasons"] == ["service_page"] and decision["evidence"]["publisher"]["service_listing"]["list_share"] == 0.75


def test_lists_in_an_article_with_prose_and_listing_words_alone_exclude_nothing() -> None:
    assert decide(Q12, page(), body=record(paragraphs=20, items=30))["decision"] == Q.ACCEPT        # 420 words of prose
    assert decide(Q12, page(), body=record(paragraphs=20, items=4))["decision"] == Q.ACCEPT
    lottery = "https://www.elobservador.com.uy/nacional/sorteo-resultados-cortes-n2"
    assert decide(Q12, page(), url=lottery)["decision"] == Q.ACCEPT


def test_no_other_publisher_s_decision_changes() -> None:
    cases = [page(), page(hidden=""), page(free=False), page(object_type="PubliNota"), page(section="Brand Studio")]
    for html in cases:
        for body in (record(), record(paragraphs=2, items=20)):
            eleven = decide(Q11, html, url=OTHER, body=body)
            twelve = decide(Q12, html, url=OTHER, body=body)
            assert {k: v for k, v in twelve.items() if k != "ruleset"} == {k: v for k, v in eleven.items() if k != "ruleset"}


def test_the_corpus_form_decides_as_the_page_form() -> None:
    pages = [{"fetch_id": name, "outlet_id": "uy_el_observador", "url": URL + name, "fetched_at": "2026-12-10T00:00:00Z",
              "extracted": True, "features": dict(FEATURES, body_text_sha256=name),
              "access": Q12.access_features(html, record(), URL)} for name, html in (("ok", page()), ("ad", page(object_type="PubliNota")))]
    decided = Q12.assess_corpus(pages)
    assert (decided["ok"]["decision"], decided["ad"]["decision"]) == (Q.ACCEPT, Q.REJECT)


def test_the_version_is_registered_and_older_ones_stay() -> None:
    assert V.ruleset("content-quality/12").name == Q12.RULESET_12 and V.ruleset("content-quality/11").name == Q11.RULESET_11
