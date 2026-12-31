"""The allow rules of 2026-12-31 for Peru, Guatemala, Puerto Rico, Honduras and El Salvador (wave q1-w5), written from preserved listing pages.

The addresses are ones the listing pages of run acq1-20261231T063017398747Z-7482107b27aa named. The test reads no runtime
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
    ('gt_agencia_ocote',
     ['/blog/2019/03/15/metodo-factica/', '/blog/2025/12/27/libros-sobre-mujeres-protagonistas/', '/blog/2026/07/01/mujeres-que-regresaron-del-exilio-para-sembrar-la-tierra-los-derechos-y-la-memoria/', '/blog/2026/08/28/de-la-resistencia-a-la-propuesta-la-construccion-de-hidroelectricas-comunitarias-en-san-marcos/', '/blog/2026/10/26/elecciones-brasil-fraude/'],
     ['/', '/agenda-cultural/', '/blog/author/capx/', '/blog/author/edgarzamora/', '/blog/author/jimenapons/', '/blog/author/lourdesalvareznajera/', '/blog/author/mongabay/', '/blog/category/ambiente/', '/blog/category/ambiente/page/3/', '/blog/category/casa-ocote/', '/blog/category/factica/page/4/', '/blog/category/guatemala-leaks/', '/blog/category/podcast/saberes/']),
    ('gt_concriterio',
     ['/100profugos-casos-cooptacion-y-cooperacha/', '/expatrulleros-se-convierten-en-ong-y-consiguen-q2-5-millones-del-presupuesto-2027/', '/intoxicaciones-masivas-con-pavo-los-riesgos-detras-de-las-cenas-navidenas/', '/necios-e-impenitentes-juan-luis-font/', '/propiedad-y-fuentes-de-financiamiento/'],
     ['/', '/actualidad/', '/actualidad/investigacion/', '/actualidad/page/3/', '/author/henryb/', '/category/actualidad/', '/datos-ranking-de-colegios-2017/', '/datos-ranking-de-colegios-mini-2017/', '/especiales/', '/negocios/', '/politica-de-privacidad/', '/quienes-somos/', '/ranking-de-colegios/2017/']),
    ('gt_republica',
     ['/actualidad/david-lopez-los-adultos-deberian-aprender-de-los-ninos-que-no-todo-es-trabajo-20269278046', '/actualidad/mp-pide-retirar-inmunidad-al-juez-fredy-orellana-20261229190700', '/actualidad/tse-recibe-mas-de-gtq-2000m-para-las-elecciones-de-2027-20261230162200', '/economia/camara-de-industria-cuestiona-el-aumento-del-8-al-salario-minimo-de-2027-2026122212410', '/politica/ee-uu-advierte-que-lista-de-politicos-sin-visa-podria-ampliarse-20261224130047'],
     ['/', '/actualidad', '/buscar', '/economia', '/economia/macroeconomia', '/inmobiliaria/el-metro-cuadrado-capitalino-alcanza-los-usd-2333-20261228115200', '/inmobiliaria/proyectos', '/internacional/america-latina', '/login', '/politica/elecciones-generales-2027', '/tag/antejuicio', '/tag/elecciones-2027', '/tag/internacional']),
    ('gt_stereo_100',
     ['/2026/20-ninos-participan-en-la-orquesta-de-san-juan-ostuncalco/', '/2026/anuncian-cierre-vehicular-parcial-en-la-zona-3-por-trabajos-de-drenaje/', '/2026/clausuran-academia-de-futbol-y-escuela-de-vacaciones-en-el-parque-el-calvario/', '/2026/instalan-lamparas-led-en-el-sector-de-quinta-olga/', '/2026/persona-arrollada-en-colomba-costa-cuca-quetzaltenango/'],
     ['/', '/2026/11/', '/2026/12/03/', '/2026/12/06/', '/2026/12/09/', '/2026/12/12/', '/2026/12/15/', '/2026/12/18/', '/2026/12/23/', '/2026/12/26/', '/2026/12/29/', '/category/clima/', '/category/internacionales/']),
    ('hn_expediente_publico',
     ['/2026-un-ano-de-autoritarismos-y-crimen-organizado-en-centroamerica/', '/delcy-afirma-destinar-el-petroleo-a-salarios-pero-crecen-las-protestas/', '/la-cruzada-haitiana-de-bukele-quien-manda-quien-paga-y-que-puede-salir-mal/', '/rosario-murillo-controla-la-transicion-post-ortega/', '/thelma-aldana-no-descarta-una-candidatura-electoral/'],
     ['/']),
    ('hn_hch',
     ['/a-audiencia-inicial-cabecilla-de-la-rumba-por-lavado-de-mas-de-l1000-millones/', '/bancada-libre-condena-ataque-eeuu-cuba/', '/estafa-albanil-cobro-50-mil-nacaome/', '/madre-asesinada-en-cortes-hijas-heridas/', '/protesta-despido-de-mapaches-exigen-bases-nacionalistas-frente-al-centro-civico/'],
     ['/', '/app/', '/deportes/otros-deportes/', '/economia/energia/', '/entretenimiento/curiosidades/', '/hch-felicita/', '/internacionales/espana/', '/internacionales/mexico-y-canada/', '/nacionales/comunidad/', '/nacionales/page/2/', '/nota-destacada/', '/quienes-somos/', '/sucesos/page/2/']),
    ('hn_radio_hrn',
     ['/alertas-masa-de-aire-frio-copeco-prorroga-estas-son-zonas-afectadas-2026-12-29', '/cortes-de-energia-miercoles-30-de-diciembre-en-honduras-horarios-y-zonas-afectadas-2026-12-29', '/frentes-frios-honduras-hasta-cuando-habra-advierten-2027-fenomenos-extremos-2026-12-28', '/licencia-de-conducir-primera-vez-renovar-en-honduras-durante-2026-12-29', '/prestamo-rapifacil-del-rap-quienes-pueden-solicitarlo-y-cuales-son-los-requisitos-2026-12-29'],
     ['/', '/contactanos', '/hrn-live', '/mapadelsitio', '/politicasdeprivacidad', '/programacion', '/programas', '/rss', '/rss/deportes.xml', '/rss/internacionales.xml', '/rss/nacionales.xml', '/rss/negocios-y-finanzas.xml', '/rss/tendencias.xml']),
    ('hn_reporteros_de_investigacion',
     ['/2026/07/21/por-que-bancos-internacionales-y-un-ente-estatal-de-noruega-estimulan-la-privatizacion-de-la-enee/', '/2026/08/14/una-defensora-de-derechos-de-las-mujeres-trans-en-la-secretaria-de-dd-hh/', '/2026/08/25/cerd-onu-pide-al-estado-parar-desalojos-forzosos-de-pueblo-indigenas-y-afrohondurenos-y-revisar-la-ley-de-proteccion-del-sector-agroindustrial/', '/2026/09/19/dilema-frenar-o-impulsar-inteligencia-artificial/', '/2026/11/09/indulto-joh-resoluciones-democratas-investigacion/'],
     ['/', '/acerca-de-2/', '/category/actualidad/comunicadores-institucionales/', '/category/actualidad/internacionales/', '/category/actualidad/politica/', '/category/investigaciones/', '/category/investigaciones/el-crimen-contra-el-zar-antidrogas/', '/category/investigaciones/elecciones-honduras-2025/', '/category/investigaciones/narcomilitares/', '/category/investigaciones/notas-investigativas/', '/category/investigaciones/page/4/', '/category/investigaciones/trata/', '/narcomilitares-4/']),
    ('pe_diario_sin_fronteras',
     ['/2025/12/25/puno-sabina-luque-recordada-por-pedir-ayuda-durante-la-pandemia-murio-atropellada-mientras-empujaba-su-triciclo-video/', '/2026/12/08/piden-inhabilitar-a-roberto-sanchez-por-10-anos-por-presunta-autoria-del-mensaje-de-castillo-que-anuncio-el-cierre-del-congreso/', '/2026/12/20/tini-stoessel-y-rodrigo-de-paul-celebran-su-boda-en-argentina-con-lionel-messi-entre-los-invitados/', '/2026/12/28/tacna-quebrada-destruye-parte-de-la-pista-y-obliga-al-cierre-de-la-carretera-costanera-en-ite/', '/2026/12/30/eudes-rigoberto-apaza-estano-como-presidente-de-emsapuno-tras-la-renuncia-de-lucio-avila-rojas/'],
     ['/', '/author/redaccionarequipa/', '/author/redaccionarequipa2/', '/author/redaccionpuno/', '/author/redacciontacna/', '/category/arequipa/', '/category/deportes/', '/category/diariosf/', '/category/economia/', '/category/espectaculos/', '/category/moquegua/', '/category/mundo/', '/category/nacional/']),
    ('pe_el_tiempo_piura',
     ['/local/belaunde-descarta-por-ahora-declarar-emergencia-de-nivel-5-en-piura-pese-a-pedido-de-la-camco-hoy-no-hemos-llegado-a-ese-punto/', '/local/ejecutivo-evalua-elevar-la-emergencia-al-nivel-5-en-piura-segun-diputado-eduardo-castillo/', '/local/familia-se-salva-de-ser-arrastrada-por-el-rio-piura-en-su-paso-por-morropon/', '/local/manuel-asmat-el-senor-sheput-debe-venir-a-piura-y-mirar-lo-que-esta-pasando/', '/local/senamhi-advierte-que-el-caudal-del-rio-piura-podria-superar-el-umbral-rojo-de-peligro-los-ultimos-dias-del-ano/'],
     ['/']),
    ('pe_huanca_york_times',
     ['/acolla-policia-usa-gases-lacrimogenos-para-despejar-via-bloqueada-por-obra-paralizada/', '/comensales-aumentan-y-en-historico-comedor-de-huancayo-ya-sirven-hasta-rascar-las-ollas/', '/huancayo-necesita-s-971-millones-para-modernizar-su-transporte-publico-segun-el-plan-de-movilidad-urbana/', '/medico-cubano-en-huancayo-no-quiero-la-guerra-quiero-que-mi-pais-sea-libre/', '/serfor-advierte-que-habra-mas-incendios-forestales-y-junin-no-esta-preparado/'],
     ['/', '/about/', '/author/percy-salome/', '/category/ambiental', '/category/ciudadanos-a-la-obra/', '/category/educacion/', '/category/hytimes-data/', '/category/local/', '/category/pabellondeletras', '/category/politica/', '/category/red-de-medios-regionales/', '/category/sociedad/page/2/', '/category/travel/']),
    ('pe_pro_y_contra',
     ['/noticias/armando-era-el-camino-el-apra-era-el-camino-moises-panduro-aparece-en-la-foto', '/noticias/edicto-matrimonial-artemio-fababa-rodriguez', '/noticias/era-rector-de-la-unap-el-2013-antonio-pasquel', '/noticias/la-lucidez-del-delirio-en-delirium-tremens-de-javier-vasquez', '/noticias/roger-rumrrill-garcia-escritor-amazonico'],
     ['/', '/categoria/actualidad', '/categoria/destacadas', '/categoria/edictos', '/categoria/institucionales', '/categoria/noticias', '/categoria/recuerdos-culturales', '/categoria/recuerdos-politicos', '/categoria/tierra-nueva', '/cdn-cgi/l/email-protection', '/columnistas', '/columnistas/gerald-rodriguez', '/columnistas/jaime-vasquez']),
    ('pr_radio_isla',
     ['/aaa-descarta-racionamiento-inmediato-para-abonados-del-embalse-la-plata-pero-prepara-plan-de-interrupciones/', '/claro-y-de-frente-podcast/', '/investigan-asesinato-de-hombre-baleado-frente-a-restaurante-en-barranquitas/', '/monsanto-pagara-hasta-79-millones-a-puerto-rico-por-contaminacion-con-quimicos-toxicos/', '/queremos-agua-rechaza-plan-para-desviar-agua-del-superacueducto-hacia-bayamon/'],
     ['/', '/488761-2/', '/category/noticias/gobierno/', '/category/noticias/opinion/', '/category/noticias/page/3/', '/category/noticias/seguridad/', '/nosotros/', '/podcast-agenda-propia/', '/podcast-el-calenton/', '/podcast-hora-exacta/', '/podcast-pegaos-en-la-manana/', '/podcast-seguros-y-finanzas/', '/podcast-urbital/']),
    ('pr_semanario_vision',
     ['/20-actividades-navidenas-para-estimular-a-las-personas-mayores/', '/convocan-a-medicos-de-plan-vital-a-adiestramiento-sobre-restablecimiento-de-metricas-que-salvan-vidas/', '/el-turismo-en-aguadilla-va-mas-alla-de-sus-playas-el-nuevo-director-de-turismo-ofrece-detalles/', '/joven-de-camuy-transforma-su-pasion-por-los-autos/', '/personas-con-autismo-identifican-sus-hogares-con-bombillas-azules-esta-despedida-de-ano/'],
     ['/', '/author/semavision/', '/categoria/deportes/', '/categoria/deportes/baloncesto/', '/categoria/deportes/beisbol/', '/categoria/deportes/ciclismo/', '/categoria/deportes/futbol/', '/categoria/deportes/voleibol/', '/categoria/edicion-impresa/', '/categoria/in-up/', '/categoria/internacionales/', '/categoria/nacionales/', '/categoria/negocios/']),
    ('pr_sin_comillas',
     ['/apoyo-el-sistema-de-acueductos-comunitarios/', '/eeuu-y-china-extienden-la-tregua-comercial-seis-meses/', '/icse-solicita-al-apelativo-que-reconozca-su-derecho-a-retar-el-aumento-en-la-tarifa-electrica/', '/la-poblacion-de-puerto-rico-se-redujo-0-3/', '/se-crean-7700-empleos-en-noviembre/'],
     ['/', '/categoria/banca/', '/categoria/economia/autos/', '/categoria/economia/comunicaciones/', '/categoria/economia/cooperativas-economia/', '/categoria/economia/energias-renovables/', '/categoria/economia/finanzas/', '/categoria/economia/literatura/', '/categoria/economia/organizaciones-fines-de-lucro/', '/categoria/economia/page/3/', '/categoria/economia/seguros/', '/categoria/economia/transporte/', '/categoria/tecnologia/']),
    ('pr_todas',
     ['/342-nombres-feminicidios-capitolio-25n/', '/criminalizadas-900-personas-embarazos-caida-roe/', '/federacion-lgbtq-tratamientos-trans-plan-vital/', '/libros-feministas-puerto-rico/', '/senadora-propone-definir-la-violencia-en-el-noviazgo-y-el-acoso-cibernetico-en-la-ley-54/'],
     ['/', '/blog/', '/category/actualidad/activismo/', '/category/actualidad/page/2/', '/category/actualidad/page/4/', '/category/cambia-ya/', '/category/cambia-ya/noticias-de-cambia-ya/', '/category/colaboraciones/en-primera-persona/', '/category/cultura-pop/', '/category/equilatera/', '/category/justicia-reproductiva/', '/category/sexualidad/', '/category/videos/']),
    ('pr_wapa',
     ['/noticias/entretenimiento/equipo-de-noticentro-celebra-la-navidad-entre-uni-n-familiar-y-agradecimiento-al-p-blico/article_e128191a-4d74-41f0-b617-7719dc4f7c92.html', '/noticias/locales/daco-realiza-operativo-de-pirotecnia-y-aclara-cu-les-artefactos-son-ilegales/article_ca603509-eace-42eb-9cce-acc46a73ada0.html', '/noticias/locales/guardia-nacional-de-puerto-rico-realiza-marcha-en-apoyo-al-hospital-del-ni-o/article_0ae1461e-5c79-4008-83a4-55aa24ea2e66.html', '/noticias/locales/lo-que-se-propon-a-lo-lograba-amiga-describe-a-mujer-polic-a-hallada-muerta/article_f5590fa6-06df-48e5-b070-2fa50a1803e0.html', '/noticias/locales/sin-fecha-a-n-env-o-de-gas-natural-de-nfe-a-puerto-rico/article_3b4efc01-626d-4f77-8a4b-94a8ea01efe5.html'],
     ['/', '/app/files/FCC%20Applications.pdf', '/envivo/', '/galerias/noticias/las-10-fotos-a-trav-s-del-lente-de-josian-bruno/collection_91fbc175-c0b3-41be-89a0-d791271b81a6.html', '/newsletter', '/noticias/eltiempo/', '/noticias/internacionales/', '/noticias/salud/', '/programas/clicknlike/', '/programas/lacombi/', '/programas/solosalud/', '/site/privacy.html', '/tiempo/']),
    ('sv_alharaca',
     ['/democracia/cartas-del-exilio-feminista-a-mi-amiga/', '/democracia/el-lado-b-del-centro-historico/', '/democracia/la-resistencia-de-los-limpiabotas/', '/economia-feminista/el-espino-la-economia-es-en-femenino/', '/medio-ambiente/el-rio-que-brilla-de-veneno-la-historia-del-abuelo-sebastian/'],
     ['/', '/audio/', '/author/kellysportillo/', '/category/economia-feminista/', '/category/soluciones-comunitarias/', '/comic/', '/derechos-de-las-mujeres/', '/elementor-30916/', '/foto/', '/historia/', '/las-utopias-si-existen/', '/medio-ambiente/', '/mujeres-que-hacen-alharaca/']),
    ('sv_univo_news',
     ['/bomberos-inspeccionan-puntos-de-venta-de-productos-pirotecnicos-en-la-union/', '/incendios-aumentan-42-en-el-salvador-durante-2026/', '/puerto-de-la-union-recibe-dos-gruas-capaces-de-movilizar-hasta-150-toneladas/', '/san-miguel-tendra-temperaturas-de-hasta-36-grados-antes-de-la-llegada-de-vientos-nortes/', '/univo-impone-gabachas-a-32-estudiantes-del-doctorado-en-medicina-previo-al-inicio-de-su-internado/'],
     ['/', '/author/ariel/', '/category/editorial/', '/category/noticias/espectaculos/', '/category/noticias/page/3/', '/category/noticias/reportajes/', '/category/publicaciones/deportes/', '/quienes-somos/', '/tag/covid-19/', '/tag/educacion/', '/tag/investigacion/', '/tag/madeinunivo/', '/tag/noticias/']),
    ('sv_ysuca',
     ['/2026/12/campo-preve-deficit-de-mas-de-7-millones-de-quintales-de-frijol-para-2027/', '/2026/12/crisis-de-convivencia/', '/2026/12/el-precio-de-los-alimentos-golpeo-el-bolsillo-de-las-familias-salvadorenas-en-2026/', '/2026/12/idea-internacional-analiza-los-desafios-para-la-integridad-electoral-en-el-salvador/', '/2026/12/ola-de-calor-en-el-norte-de-argentina-se-cobra-al-menos-37-muertos/'],
     ['/']),
])
def test_the_rule_admits_the_articles_and_no_other_link(outlet_id, articles, others):
    assert [p for p in articles if _decide(outlet_id, p) != "QUALIFIED"] == []
    assert [p for p in others if _decide(outlet_id, p) == "QUALIFIED"] == []
