"""The allow rule of mx_noroeste (2026-12-19) and the guards that keep uy_diario_cambio held.

Article addresses: the six item URLs of qa-1 (docs/intake/qualification/qa_evaluation_acq1-20261217T164056479982Z-2a01dde62ab1.json,
measured) and the three of config/registry_review/qa_registration_2026-12-17.json (sourced). The test reads no workspace.
"""
from __future__ import annotations

import pytest

from coprepan import candidate_filter, publication_date as P

NOROESTE = "https://www.noroeste.com.mx"
ARTICLES = [
    "/mazatlan/suena-dhana-con-ser-doctora-y-pide-a-los-reyes-magos-que-su-tio-vuelva-a-casa-RO1272224",
    "/mazatlan/espera-sector-restaurantero-mejorar-sus-ventas-durante-diciembre-tras-un-ano-complicado-IR1272198",
    "/mazatlan/arranca-la-temporada-de-avistamiento-de-ballenas-jorobadas-en-mazatlan-GZ1272194",
    "/culiacan/envivo-este-miercoles-a-detalle-privan-de-la-libertad-a-trabajador-de-almacen-del-imss-en-culiacan-MY1272195",
    "/mazatlan/entregan-al-comedor-san-francisco-de-asis-el-reconocimiento-ernesto-galarza-2026-IO1272193",
    "/mazatlan/inauguraran-este-viernes-la-villa-navidena-2026-en-el-parque-central-de-mazatlan-KG1272175",
    "/entretenimiento/gente/noroeste-celebra-53-anos-y-mira-hacia-el-futuro-BH25552571",
    "/culiacan/ofrecen-reconstruccion-mamaria-gratuita-a-sobrevivientes-de-cancer-en-sinaloa-OO26821528",
    "/culiacan/presas-de-sinaloa-estan-al-55-esperan-mas-lluvias-para-su-recuperacion-BM27184603",
]
NOT_ARTICLES = ["/", "/culiacan", "/mazatlan", "/entretenimiento/gente", "/rss/culiacan.xml", "/rss/mazatlan.xml", "/canales-rss",
                "/culiacan/sin-identificador-de-articulo", "/culiacan/slug-en-minusculas-ro1272224", "/wp-json/wp/v2/posts/12345678",
                "/culiacan?page=2", "/a/b/c/d/slug-de-cuatro-niveles-RO1272224"]
LISTING = "mx_noroeste:ch:section_page_r001"


def _decide(path: str, channel: str = LISTING) -> str:
    rules = candidate_filter.load_rules()["mx_noroeste"]
    return candidate_filter.qualify({"candidate_id": "mx_noroeste:cand:x", "outlet_id": "mx_noroeste", "url_key": NOROESTE + path,
                                     "first_channel_id": channel}, outlet_rules=rules,
                                    listing_channel_ids=frozenset({LISTING}))["decision"]


def test_the_articles_the_evidence_names_are_qualified_from_the_section_listing():
    assert [_decide(path) for path in ARTICLES] == ["QUALIFIED"] * len(ARTICLES)


def test_navigation_feeds_and_shapes_without_the_article_id_are_not_qualified():
    assert "QUALIFIED" not in {_decide(path) for path in NOT_ARTICLES}


def test_the_rule_is_one_versioned_allow_pattern_and_does_not_narrow_a_feed():
    rules = candidate_filter.load_rules()["mx_noroeste"]
    assert rules["version"] == "mx_noroeste-candidate-rules/v1" and len(rules["allow_path_patterns"]) == 1
    # an item named by a feed is not narrowed by the listing rule (candidate-filter-generic/3)
    assert _decide("/culiacan/sin-identificador-de-articulo", channel="mx_noroeste:ch:rss_r001") == "QUALIFIED"
    # the feed documents themselves stay rejected
    assert _decide("/rss/culiacan.xml", channel="mx_noroeste:ch:rss_r001") == "REJECTED"


def test_uy_diario_cambio_stays_as_it_was_index_php_twins_are_not_allowed():
    rules = candidate_filter.load_rules()["uy_diario_cambio"]
    assert rules["version"] == "uy_diario_cambio-candidate-rules/v1" and "/index.php" in rules["reject_path_prefixes"]
    channel = "uy_diario_cambio:ch:section_page_q001"
    row = {"candidate_id": "uy_diario_cambio:cand:x", "outlet_id": "uy_diario_cambio", "first_channel_id": channel,
           "url_key": "https://diariocambio.com.uy/index.php/la-chn-inicia-la-semana-con-fuerte-dinamismo-comercial"}
    assert candidate_filter.qualify(row, outlet_rules=rules, listing_channel_ids=frozenset({channel}))["decision"] == "REJECTED"


PAGE = "<html><body><div class='fecha'>18 de diciembre</div><p>texto</p></body></html>"
DIARIO = "https://diariocambio.com.uy/jefatura-de-policia-salto-tendra-un-nuevo-sub-jefe"


def _date(html, feed=()):
    return P.decide(html=html, url=DIARIO, timezone_name="America/Montevideo", retrieved_at="2026-12-18T15:00:00Z",
                    scope_at="2026-12-18T15:00:00Z", feed_published=feed)


def test_a_visible_widget_date_and_a_modification_date_decide_nothing():
    assert _date(PAGE)["verdict"] == P.UNKNOWN
    modified = "<html><head><meta property='article:modified_time' content='2026-12-18T10:00:00-03:00'></head><body></body></html>"
    record = _date(modified)
    assert record["verdict"] == P.UNKNOWN and record["date"] is None


def test_a_feed_publication_date_of_the_same_address_would_decide():
    record = _date(PAGE, feed=["Fri, 18 Dec 2026 10:00:00 -0300"])
    assert record["verdict"] == P.IN_QUARTER and record["basis"] == "feed"
