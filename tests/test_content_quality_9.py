"""``content-quality/9``: each added family, the three corrected false exclusions and the host rule (CPD-0073)."""

from __future__ import annotations

import pytest

from coprepan import content_quality as Q
from coprepan import content_quality_8 as Q8
from coprepan import content_quality_9 as Q9

FEATURES = {"version": Q.FEATURES_VERSION, "http_status": 200, "words": 400, "function_word_share": 0.4, "frame_hits": 0,
            "paywall_hits": 0, "machine_text_hits": 0, "sponsored_hits": 0, "timestamp_led_share": 0.0, "title_text": "Un título",
            "declares_live_blog": False, "body_characters": 2400, "stated_body_characters": 0, "stated_body_text_characters": 0,
            "distinct_5gram_ratio": 0.99, "repeated_block_share": 0.0, "body_text_sha256": "a"}


def ld(body: str) -> str:
    return f'<html><head><script type="application/ld+json">{body}</script></head><body><p>Texto.</p></body></html>'


ARTICLE = ld('{"@type":"NewsArticle","isAccessibleForFree":true}')
NOT_FREE = ld('{"@type":"NewsArticle","isAccessibleForFree":false}')


def decide(url: str, html: str = ARTICLE, **features):
    f = {**FEATURES, **features}
    return Q9.assess(f, url=url, access=Q9.access_features(html, url=url))


def test_an_ordinary_article_is_accepted() -> None:
    assert decide("https://www.clarin.com/politica/una-nota_0_x.html")["decision"] == Q.ACCEPT


@pytest.mark.parametrize("url, reason", [
    ("https://www.eldiario.es/edcreativo/una-nota_1_1.html", "sponsored"),
    ("https://www.14ymedio.com/blogs/juegos/una-nota", "sponsored"),
    ("https://www.semana.com/hablan-las-marcas/articulo/x/202612/", "sponsored"),
    ("https://www.lanacion.com.ar/avisos/funebres/x", "not_editorial_page"),
    ("https://www.clarin.com/loterias/quiniela-hoy_0_x.html", "service_page"),
    ("https://www.abc.es/horoscopo/leo-20261225-nt.html", "service_page"),
    ("https://www.clarin.com/economia/dolar-blue-hoy-precio-25-diciembre_0_x.html", "service_page"),
    ("https://www.clarin.com/sociedad/clima-hoy-rosario-pronostico_0_x.html", "service_page"),
])
def test_the_added_families_are_rejected(url: str, reason: str) -> None:
    decision = decide(url)
    assert decision["decision"] == Q.REJECT and reason in decision["reasons"]


@pytest.mark.parametrize("url", [
    "https://www.lavanguardia.com/loterias/20261222/el-gordo-cayo-en-un-pueblo.html",   # news about a lottery
    "https://www.eldiario.es/economia/acuerdo-comercial-ue-mercosur_1_1.html",
    "https://www.elpais.com.uy/negocios/marcas-blancas-en-el-supermercado",
    "https://www.elheraldo.hn/honduras/vivo-de-milagro-tras-el-accidente-AB1",
])
def test_a_word_in_the_address_alone_excludes_nothing(url: str) -> None:
    assert decide(url)["decision"] == Q.ACCEPT


def test_the_false_matches_were_rejections_before() -> None:
    url = "https://www.eldiario.es/economia/acuerdo-comercial-ue-mercosur_1_1.html"
    eight = Q8.assess(FEATURES, url=url, access=Q8.access_features(ARTICLE))
    assert eight["reasons"] == ["sponsored"]


def test_a_real_live_address_and_a_sponsor_mark_stay_rejected() -> None:
    assert "live_coverage" in decide("https://www.clarin.com/deportes/en-vivo-partido_0_x.html")["reasons"]
    assert "sponsored" in decide("https://www.clarin.com/x/acuerdo-comercial-x", sponsored_hits=1)["reasons"]


def test_the_article_list_of_diariocorreo_is_not_an_index_page() -> None:
    html = ld('{"@type":"ItemList","itemListElement":[]}')
    url = "https://diariocorreo.pe/politica/una-nota-noticia/"
    assert decide(url, html)["decision"] == Q.ACCEPT
    assert "index_page" in decide("https://diariocorreo.pe/politica/", html)["reasons"]
    assert "index_page" in decide("https://www.clarin.com/politica/una-nota-noticia/", html)["reasons"]


@pytest.mark.parametrize("html, url, label", [
    (ld('{"@type":"AdvertiserContentArticle"}'), "https://www.clarin.com/x/nota", "ld_advertiser_article"),
    (ld('{"@type":"NewsArticle","author":{"name":"Brand Studio"}}'), "https://www.clarin.com/x/nota", "ld_brand_author"),
    ("<p>Redactor Branded Content</p>", "https://www.eluniversal.com.mx/x/nota", "universal_branded_byline"),
    ("<span>Ofrecido por Alguien</span>", "https://www.lavanguardia.com/x/nota.html", "vanguardia_offered_by"),
])
def test_paid_labels(html: str, url: str, label: str) -> None:
    decision = decide(url, html)
    assert label in Q9.paid_labels(html, url) and "sponsored" in decision["reasons"]


def test_a_label_binds_only_its_host_and_running_text_is_not_a_label() -> None:
    assert Q9.paid_labels("<p>Redactor Branded Content</p>", "https://www.clarin.com/x") == []
    assert Q9.paid_labels("<p>El proyecto fue presentado por el diputado.</p>", "https://www.elnuevodia.com/x") == []
    assert Q9.paid_labels('<script>var a = "<p>PRESENTADO POR</p>";</script>', "https://www.elnuevodia.com/x") == []


@pytest.mark.parametrize("url, decision", [
    ("https://www.semana.com/nacion/articulo/x/202612/", Q.ACCEPT),
    ("https://www.perfil.com/noticias/x", Q.UNSURE),
    ("https://www.lanacion.com.ar/politica/x-nid1/", Q.UNSURE),
    ("https://www.abc.es/espana/x.html", Q.UNSURE),
])
def test_the_declaration_alone_holds_back_only_on_unverified_hosts(url: str, decision: str) -> None:
    assert decide(url, NOT_FREE)["decision"] == decision


def test_a_shown_wall_still_rejects_on_a_verified_host() -> None:
    html = NOT_FREE.replace("<p>Texto.</p>", "<p>Contenido exclusivo para suscriptores</p>")
    assert decide("https://www.semana.com/nacion/articulo/x/202612/", html)["decision"] == Q.REJECT


def test_the_failed_families_decide_nothing() -> None:
    commercial = '<meta name="cXenseParse:esp-tipo_de_contenido" content="Comercial">'
    assert decide("https://www.elespectador.com/x/nota", commercial)["decision"] == Q.ACCEPT
    hidden = ARTICLE.replace("<p>Texto.</p>", "<div hidden>Contenido exclusivo para suscriptores</div><p>Texto.</p>")
    url = "https://www.elobservador.com.uy/nacional/x-n1"
    assert Q9.access_features(hidden, url=url)["paywall_prompt_hits"] == Q.access_features(hidden)["paywall_prompt_hits"] > 0
    assert decide(url, hidden)["decision"] == Q.UNSURE


def test_older_access_features_are_refused() -> None:
    with pytest.raises(ValueError):
        Q9.assess(FEATURES, url="https://www.perfil.com/x", access=Q8.access_features(ARTICLE))
