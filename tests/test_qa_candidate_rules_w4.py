"""The allow rules of 2026-12-31 for Costa Rica (wave q1-w4), written from preserved listing pages.

The addresses are ones the listing pages of run acq1-20261231T150446266920Z-87ad5756f3fc named. The test reads no runtime
workspace.
"""
from __future__ import annotations

import pytest

from coprepan import candidate_filter


def _decide(outlet_id: str, path: str) -> str:
    rules = candidate_filter.load_rules()[outlet_id]
    channel = f"{outlet_id}:ch:section_page_r001"
    return candidate_filter.qualify({"candidate_id": f"{outlet_id}:cand:x", "outlet_id": outlet_id,
                                     "url_key": "https://example.org" + path, "first_channel_id": channel},
                                    outlet_rules=rules, listing_channel_ids=frozenset({channel}))["decision"]


@pytest.mark.parametrize("outlet_id, articles, others", [
    ('cr_el_guardian',
     ['/ccss-anuncia-calendario-de-pago-de-pensiones/', '/la-razon-hacienda-busca-despedir-a-36-funcionarios/', '/muerte-nino-baleado-presidente-investigar-traslado/', '/oficial-de-seguridad-despedida-bailongo-ebais-limon/', '/puente-une-la-fortuna-y-monteverde-50-anos-de-espera/'],
     ['/', '/acerca-de/', '/author/elguardiancr/', '/aviso-legal/', '/contacto/', '/deportes/', '/economia/', '/entretenimiento/', '/mundo/', '/nacionales/', '/opinion/', '/tecnologia/', '/turismo/']),
    ('cr_la_region',
     ['/35-productores-de-la-zona-norte-reciben-bandera-azul-ecologica-agropecuaria/', '/bcr-prepara-a-las-pymes-turisticas-para-la-temporada-alta-y-resistir-al-cambio-climatico-2/', '/documentos-estarian-vinculando-chino-detenidopor-lavado-y-narcotrafico-como-financista-de-campana-de-chaves/', '/hasta-una-hora-para-llegar-a-ciudad-quesada-caos-vial-se-agrava-en-san-juan-calle-lapas-y-el-campo/', '/poder-judicial-nos-hemos-convertido-en-el-cobrador-de-10-grandes-empresas/'],
     ['/', '/categorias/agricultura/', '/categorias/asamblea-legislativa/', '/categorias/economia/', '/categorias/educacion/', '/categorias/fiscalia-general-de-la-republica/', '/categorias/guatuso/', '/categorias/infraestructura/', '/categorias/los-chiles/', '/categorias/nacionales/', '/categorias/ninez-y-adolescencia/', '/categorias/noticias-costa-rica/', '/categorias/noticias-costa-rica/page/2/']),
    ('cr_la_republica',
     ['/2027-trae-cinco-desafios-tributarios-importantes-para-contribuyentes/', '/770-personas-le-seguiran-la-pista-a-la-extraccion-ilegal-de-flora-y-fauna-a-final-de-ano/', '/china-en-costa-rica/', '/conozca-las-4-tendencias-que-marcaran-las-finanzas-empresariales-en-2027/', '/fotomultas-se-atrasan-hasta-2028-todo-lo-que-debe-saber/'],
     ['/', '/5g-2678839894/', '/acnur/', '/autor/brenda-camarillo', '/autor/melissa-gonzalez', '/brecha-salarial/', '/caja-de-ande-2678828954/', '/comunicados-digitales/', '/editorial/especiales-landing-page/', '/foro-de-los-lectores/', '/magazine/', '/mas-leidas/', '/mediakit/']),
    ('cr_monumental',
     ['/2026/12/03/avanza-plan-de-cero-ocio-para-facilitar-el-trabajo-y-estudio-en-las-carceles-del-pais/', '/2026/12/08/reclamos-por-mociones-y-comentarios-sobre-edad-de-diputada-desatan-nuevo-zafarrancho-en-el-congreso/', '/2026/12/10/que-nota-le-ponen-los-ticos-a-la-gestion-de-la-presidente-fernandez-en-primeros-7-meses-esto-revelo-encuesta/', '/2026/12/17/congreso-concluyo-ultima-sesion-del-ano-aprobando-proyecto-sobre-asociaciones-criminales-de-que-se-trata/', '/2026/12/30/el-papa-leon-xiv-llamo-a-un-dialogo-constructivo-entre-estados-unidos-y-cuba/'],
     ['/', '/2023/12/14/reglamentos/', '/category/deportes/', '/category/internacionales/', '/category/nacionales/', '/category/nacionales/ambiente/', '/category/nacionales/coronavirus/', '/category/nacionales/judiciales/', '/category/nacionales/politica/', '/category/nacionales/politica/page/1/', '/category/nacionales/politica/page/2/', '/category/nacionales/politica/page/3/', '/category/nacionales/politica/page/4/']),
    ('cr_semanario_universidad',
     ['/cultura/ninas-y-adolescentes-agentes-de-cambio-a-todo-volumen/', '/mundo/las-terribles-cifras-socioeconomicas-del-brutal-asedio-de-eeuu-contra-cuba/', '/pais/bccr-sobre-cierre-de-del-monte-problemas-en-actividad-bananera-son-previas-a-la-baja-del-tipo-de-cambio/', '/pais/experto-del-tec-considera-que-costa-rica-deberia-migrar-lo-mas-rapido-posible-a-la-criptografia-poscuantica/', '/pais/padres-de-menores-gravemente-enfermos-preocupados-por-falta-de-recursos-para-pagos-de-licencias-de-cuido-defensoria-pide-cuentas/'],
     ['/', '/author/adrianzr07/', '/author/amurillo/', '/author/laura-martinez/', '/author/maria-nunezchacon/', '/author/semanario/', '/cultura/', '/mundo/', '/opinion/', '/pais/page/48/', '/pais/page/51/', '/sin-categoria/junta-del-liceo-de-costa-rica-reclama-compensacion-por-terreno-de-10-000-metros-cuadrados-que-se-quiere-para-ciudad-gobierno/', '/suplementos/inteligencias/']),
])
def test_the_rule_admits_the_articles_and_no_other_link(outlet_id, articles, others):
    assert [p for p in articles if _decide(outlet_id, p) != "QUALIFIED"] == []
    assert [p for p in others if _decide(outlet_id, p) == "QUALIFIED"] == []
