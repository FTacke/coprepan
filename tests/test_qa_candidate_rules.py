"""The allow rules of 2026-12-17 (sv_diario_el_mundo, bo_lostiempos), written from preserved listing pages.

The article and navigation paths below are links the preserved listing pages named (packs
pk1-sv_diario_el_mundo-20261009-000 / -20261114-000, fetches ft1:ce320a409c85d341, ft1:23422cc4b73dd8f8, ft1:95c159aa67d38b33,
ft1:003ebf005dec9947, ft1:92014e44461e3f5e, ft1:b6abc803cd43029e; pk1-bo_lostiempos-20261009-000 / -20261114-000, fetches
ft1:f6048434e10ef6d1, ft1:8ad437b9a71db3a0). The test reads no runtime workspace.
"""
from __future__ import annotations

import pytest

from coprepan import candidate_filter

SV = "https://diario.elmundo.sv"
BO = "https://www.lostiempos.com"


def _decide(outlet_id: str, origin: str, path: str) -> str:
    rules = candidate_filter.load_rules()[outlet_id]
    channel = f"{outlet_id}:ch:section_page_r001"
    return candidate_filter.qualify({"candidate_id": f"{outlet_id}:cand:x", "outlet_id": outlet_id, "url_key": origin + path,
                                     "first_channel_id": channel}, outlet_rules=rules, listing_channel_ids=frozenset({channel}))["decision"]


@pytest.mark.parametrize("outlet_id, origin, articles, navigation", [
    ("sv_diario_el_mundo", SV,
     ["/nacionales/arrestan-a-dos-jovenes-con-marihuana-y-metanfetamina-en-san-juan-opico",
      "/nacionales/fuerte-sismo-sacude-a-el-salvador-la-manana-de-este-martes",
      "/economia/con-5-7-por-hora-trabajada-el-salvador-se-ubica-entre-los-paises-con-menor-productividad-laboral-de-latinoamerica",
      "/el-mundo/muere-poderoso-jefe-pandillero-durante-operativo-con-drones-en-haiti",
      "/politica/tse-declara-sin-efecto-credenciales-de-diputados-del-parlacen-para-el-periodo-2026-2031-y-les-ordena-devolverlas"],
     ["/", "/nacionales", "/economia", "/el-mundo", "/politica", "/deportes", "/editorial", "/empresarial", "/escena", "/inteligencia-artificial",
      "/opinion", "/salud", "/tecnomundo", "/search", "/codigo-etico.html", "/diversidad-e-inclusion.html", "/nosotros/historia.html",
      "/nacionales?page=1", "/nacionales?page=2"]),
    ("bo_lostiempos", BO,
     ["/actualidad/cochabamba/20261009/cochabamba-reclama-despidos-casi-50-profesionales-salud-exige-nuevos",
      "/actualidad/mundo/20261009/huracan-simon-sumerge-caos-acapulco-calles-convertidas-rios-autos-varados",
      "/actualidad/pais/20261008/gobierno-afirma-que-mariaca-tenia-legisladores-policias-jueces-vinculados",
      "/actualidad/seguridad/20261009/eeuu-dona-equipos-proteccion-policia",
      "/doble-click/cultura/20261009/anne-carson-es-decimonovena-mujer-ganar-nobel-literatura"],
     ["/", "/actualidad", "/actualidad/cochabamba", "/actualidad/economia", "/actualidad/pais", "/deportes", "/deportes/futbol", "/doble-click",
      "/doble-click/cine", "/etiqueta/pagina-siete", "/hemeroteca", "/necrologicos", "/oh/tendencias", "/rss/portada", "/servicios/clima",
      "/contenido/suscripcion", "/contacto", "/staff", "/ultimas-noticias", "/taxonomy/term/40586/tema/cierre-31393",
      "/taxonomy/term/40586/seccion/actualidad-1", "/oh/economia-creativa-evolucion-cochabamba"]),
])
def test_the_rules_qualify_the_articles_the_preserved_pages_named_and_none_of_their_navigation(outlet_id, origin, articles, navigation):
    rules = candidate_filter.load_rules()[outlet_id]
    assert [_decide(outlet_id, origin, path) for path in articles] == ["QUALIFIED"] * len(articles)
    assert "QUALIFIED" not in {_decide(outlet_id, origin, path) for path in navigation}
    assert rules["version"] == f"{outlet_id}-candidate-rules/v1" and len(rules["allow_path_patterns"]) == 1


def test_the_rules_of_2026_12_17_leave_the_two_earlier_entries_as_they_were():
    rules = candidate_filter.load_rules()
    assert {"hn_criterio", "pr_noticel", "sv_diario_el_mundo", "bo_lostiempos"} <= set(rules)
    assert rules["pr_noticel"]["allow_path_patterns"] == ["^/ultima-hora/[0-9]{8}/[a-z0-9-]+/?$"]
    assert rules["hn_criterio"]["allow_path_patterns"] == ["^/[a-z0-9]+(-[a-z0-9]+){3,}/?$"]
