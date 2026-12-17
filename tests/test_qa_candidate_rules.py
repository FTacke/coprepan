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


@pytest.mark.parametrize("outlet_id, origin, articles, navigation", [
    # qa-1 (acq1-20261217T164056479982Z-2a01dde62ab1): links the preserved listing pages of the wave named
    ("cr_delfino_cr", "https://delfino.cr",
     ["/2026/12/nogui-acosta-culpa-a-ambientalistas-por-cierre-de-fincas-bananeras",
      "/2026/12/karen-chan-sanchez-asume-como-viceministra-de-comercio-exterior",
      "/2026/12/tec-publicara-resultados-de-admision-este-17-de-diciembre"],
     ["/", "/hoy", "/hoy?pagina=2", "/hoy?pagina=16", "/opinion", "/sostenibilidad", "/ayuda", "/tema/ambiente", "/tema/nogui-acosta", "/autor/diego",
      "/cultura-colectiva", "/la-jornada", "/super-reporte"]),
    ("cr_el_mundo", "https://elmundo.cr",
     ["/costa-rica/salvador-padilla-entrega-al-oij-pruebas-sobre-presunto-narcogobierno/",
      "/deportes/saprissa-busca-suspender-en-la-mesa-a-washington-ortega/",
      "/economia-y-negocios/banco-popular-impulsa-la-innovacion-en-las-pymes-con-nuevas-soluciones-para-recibir-pagos-y-hacer-crecer-sus-negocios/"],
     ["/", "/costa-rica/", "/costa-rica/page/2/", "/costa-rica/page/5937/", "/costa-rica/feed/", "/feed/", "/author/edmundoai/", "/featured/",
      "/economia-y-negocios/", "/deportes/", "/mundo/", "/opinion/", "/ciencia-de-datos-para-todos/"]),
    ("uy_el_telegrafo", "https://www.eltelegrafo.com",
     ["/2026/12/ministra-de-salud-publica-nunca-pudo-explicar-por-que-rebajo-la-sancion/",
      "/2026/10/fuerza-aerea-prohibe-vuelos-de-drones-durante-la-visita-papal/",
      "/2026/10/que-ver-monica-o-my-darling-en-netflix/"],
     ["/", "/archivo/", "/2017/03/", "/2026/10/", "/2026/10/page/2/", "/2026/11/page/26/", "/wp-json/wp/v2/pages/44156",
      "/categoria/paysandu/55-semana-de-la-cerveza/"]),
])
def test_the_rules_of_qa_1_qualify_the_articles_the_preserved_pages_named_and_none_of_their_navigation(outlet_id, origin, articles, navigation):
    rules = candidate_filter.load_rules()[outlet_id]
    assert [_decide(outlet_id, origin, path) for path in articles] == ["QUALIFIED"] * len(articles)
    assert "QUALIFIED" not in {_decide(outlet_id, origin, path) for path in navigation}
    assert rules["version"] == f"{outlet_id}-candidate-rules/v1" and len(rules["allow_path_patterns"]) == 1


@pytest.mark.parametrize("outlet_id, origin, articles, navigation", [
    # qa-2 (acq1-20261217T172142133931Z-0ee900555b11): links the preserved listing pages of the wave named
    ("cr_el_observador", "https://observador.cr",
     ["/por-que-cuando-los-derechos-funcionan-no-se-ven/", "/cierre-total-de-ruta-32-y-vias-paralelas-provoca-largas-presas/",
      "/costa-rica-no-necesita-una-computadora-cuantica-para-hacer-computacion-cuantica/"],
     ["/", "/feed/", "/comments/feed/", "/newsletter/", "/seccion/actualidad/", "/seccion/actualidad/todo-politica/",
      "/seccion/actualidad/todo-politica/page/625/", "/author/mercedes-aguero/", "/seccion/elobservadorcr/lente-comercial/"]),
    ("cu_cibercuba", "https://www.cibercuba.com",
     ["/noticias/2026-10-03-u1-e209363-s27061-nid341778-habana-cadaver-al-sol-basura-abandono-rodean",
      "/noticias/2026-11-01-u1-e13-s27061-nid344461-habana-reporta-168-circuitos-afectados-apagones-al"],
     ["/", "/archivo/2026/", "/archivo/2026/10/03/", "/tags/apagones-en-la-habana", "/s/cocinacubana/recetas"]),
    ("mx_chiapas_paralelo", "https://www.chiapasparalelo.com",
     ["/noticias/chiapas/2026/12/familias-desplazadas-de-nueva-palestina-ocosingo-dan-un-voto-de-confianza-al-gobierno-de-chiapas/",
      "/noticias/2026/10/desarrollo-para-quien-lanzan-campana-en-oaxaca-por-una-reflexion-colectiva-por-la-llegada-de-megaproyectos-a-co/",
      "/noticias/nacional/2026/11/organizaciones-denuncian-ante-la-cidh-impunidad-en-el-96-de-los-casos/"],
     ["/", "/chiapas/", "/chiapas/page/2/", "/secciones/noticias/page/4/", "/acerca-de-chiapas-paralelo/"]),
    ("pr_claridad", "https://claridadpuertorico.com",
     ["/municipios-en-manos-de-ice/", "/en-camino-a-los-100-de-juan-mari-bras/", "/la-doctrina-mari-bras-y-el-nuevo-proyecto-de-autodeterminacion-de-velazquez-y-ocasio-cortez/"],
     ["/", "/category/nacion/noticias/", "/category/nacion/noticias/page/2/", "/category/nacion/ultimasnoticas/", "/blog-page-restro-2/", "/en-lucha-2/",
      "/author/redaccion-de-claridad/", "/privacy-policy/", "/anunciate-en-claridad/", "/suscribete/", "/deportes-2/", "/wp-json/wp/v2/categories/9"]),
    ("pr_es_noticia", "https://esnoticiapr.com",
     ["/asesinan-hombre-con-multiples-balazos/", "/todo-listo-en-ponce-para-el-salsa-fest/",
      "/gobernadora-firma-medidas-para-combatir-el-rezago-academico-y-dar-continuidad-a-servicios-municipales/"],
     ["/", "/blog/", "/category/blog/", "/category/blog/page/2/", "/category/ponce-bajo-la-lupa/", "/category/blog/feed/", "/feed/", "/comments/feed/",
      "/llms.txt", "/author/alex-david/"]),
    ("uy_diario_cambio", "https://diariocambio.com.uy",
     ["/latidos-purificador-de-agua-oscuras-y-mas", "/baby-futbol-la-16a-fecha-en-categoria-13-anos", "/jefatura-de-policia-salto-tendra-un-nuevo-sub-jefe"],
     ["/", "/locales", "/rurales", "/policiales", "/politica", "/contacto", "/funebres", "/search", "/index.php/rurales",
      "/index.php/la-chn-inicia-la-semana-con-fuerte-dinamismo-comercial"]),
])
def test_the_rules_of_qa_2_qualify_the_articles_the_preserved_pages_named_and_none_of_their_navigation(outlet_id, origin, articles, navigation):
    rules = candidate_filter.load_rules()[outlet_id]
    assert [_decide(outlet_id, origin, path) for path in articles] == ["QUALIFIED"] * len(articles)
    assert "QUALIFIED" not in {_decide(outlet_id, origin, path) for path in navigation}
    assert rules["version"] == f"{outlet_id}-candidate-rules/v1" and len(rules["allow_path_patterns"]) == 1


def test_the_rules_of_2026_12_17_leave_the_two_earlier_entries_as_they_were():
    rules = candidate_filter.load_rules()
    assert {"hn_criterio", "pr_noticel", "sv_diario_el_mundo", "bo_lostiempos"} <= set(rules)
    assert rules["pr_noticel"]["allow_path_patterns"] == ["^/ultima-hora/[0-9]{8}/[a-z0-9-]+/?$"]
    assert rules["hn_criterio"]["allow_path_patterns"] == ["^/[a-z0-9]+(-[a-z0-9]+){3,}/?$"]
