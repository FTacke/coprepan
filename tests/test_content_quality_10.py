"""``content-quality/10``: the publisher-bound population rules of codebook/4; the archive mark rejects nothing."""

from __future__ import annotations

import pytest

from coprepan import content_quality as Q
from coprepan import content_quality_10 as Q10

FEATURES = {"version": Q.FEATURES_VERSION, "http_status": 200, "words": 400, "function_word_share": 0.4, "frame_hits": 0,
            "paywall_hits": 0, "machine_text_hits": 0, "sponsored_hits": 0, "timestamp_led_share": 0.0, "title_text": "Un título",
            "declares_live_blog": False, "body_characters": 2400, "stated_body_characters": 0, "stated_body_text_characters": 0,
            "distinct_5gram_ratio": 0.99, "repeated_block_share": 0.0, "body_text_sha256": "a"}
ARTICLE = ('<html><head><script type="application/ld+json">{"@type":"NewsArticle","isAccessibleForFree":true}</script></head>'
           "<body><p>Texto.</p></body></html>")


def decide(url: str, html: str = ARTICLE):
    return Q10.assess(dict(FEATURES), url=url, access=Q10.access_features(html, url=url))


@pytest.mark.parametrize("url, reason", [
    ("https://www.latercera.com/cartas-al-director/noticia/una-carta/", "reader_contribution"),
    ("https://eluniverso.com/opinion/cartas-al-director/una-carta-nota/", "reader_contribution"),
    ("https://www.lavanguardia.com/participacion/retos/20261218/1/reto.html", "reader_contribution"),
    ("https://www.abc.com.py/empresariales/2026/12/18/una-empresa/", "company_release"),
    ("https://www.lavanguardia.com/comprar/moda-belleza/20261009/1/chaquetas-mkt-tohi.html", "commercial_content"),
    ("https://www.lavanguardia.com/vida/formacion/20261222/1/curso-mkt-esic.html", "commercial_content"),
    ("https://www.abc.es/favorito/moviles-rebajados-20261222091100-nt.html", "commercial_content"),
])
def test_a_publisher_section_excludes(url: str, reason: str) -> None:
    decision = decide(url)
    assert decision["decision"] == Q.REJECT and decision["reasons"] == [reason] and decision["ruleset"] == Q10.RULESET_10


@pytest.mark.parametrize("url", [
    "https://www.clarin.com/economia/una-empresa-presenta-su-balance_0_x.html",   # business journalism
    "https://www.lavanguardia.com/economia/20261222/1/comprar-vivienda.html",     # a word in the slug excludes nothing
    "https://www.example.com/cartas-al-director/una-carta/",                      # the rule binds one publisher
    "https://www.elcomercio.com/actualidad/negocios/empresas-exportadoras/",
    "https://www.eldiario.es/consumoclaro/una-comparativa_1_1.html",
])
def test_nothing_beyond_the_named_publisher_and_section(url: str) -> None:
    assert decide(url)["decision"] == Q.ACCEPT


def test_archive_material_is_marked_and_keeps_its_verdict() -> None:
    url = "https://www.elnacional.com/hemeroteca/2026/11/alerta-en-venezuela/"
    decision = decide(url)
    assert decision["decision"] == Q.ACCEPT and decision["evidence"]["mark"] == "archive_material"
    assert Q10.archive_mark(url) == "archive_material" and Q10.archive_mark("https://www.elnacional.com/2026/11/x/") is None


def test_the_semana_support_line_is_a_paid_label() -> None:
    html = ARTICLE.replace("<p>Texto.</p>", "<p>Texto.</p><p>*Contenido elaborado con el apoyo de la Alcaldía de Cali.</p>")
    decision = decide("https://www.semana.com/mejor-colombia/articulo/x/202612/", html)
    assert decision["decision"] == Q.REJECT and "sponsored" in decision["reasons"]
    assert decide("https://www.semana.com/mejor-colombia/articulo/x/202612/")["decision"] == Q.ACCEPT
    assert decide("https://www.clarin.com/x_0_y.html", html)["decision"] == Q.ACCEPT


def test_a_dropped_rule_decides_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    url = "https://www.latercera.com/cartas-al-director/noticia/una-carta/"
    monkeypatch.setattr(Q10, "DROPPED_FAMILIES", frozenset({"letters_latercera"}))
    assert decide(url)["decision"] == Q.ACCEPT


def test_every_reason_is_declared() -> None:
    assert {reason for _, reason, _, _ in Q10.SECTION_RULES} == set(Q10.REASONS_10)
    assert len({name for name, _, _, _ in Q10.SECTION_RULES}) == len(Q10.SECTION_RULES)


def test_what_the_qualification_failed_is_off() -> None:
    assert {"branded_elespectador", "branded_lavanguardia", "company_publinews_gt", "letters_elheraldo_hn",
            "releases_prensa_pa", "vanguardia_offered_by", "endi_presented_by"} == Q10.DROPPED_FAMILIES
    assert Q10.section_rules("https://www.publinews.gt/business/2026/11/02/x/") == []
    page = "<html><body><p>PRESENTADO POR</p></body></html>"
    assert "endi_presented_by" not in Q10.access_features(page, None, "https://www.elnuevodia.com/noticias/x/")["paid_labels"]
