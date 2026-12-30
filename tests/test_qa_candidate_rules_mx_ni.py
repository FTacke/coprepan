"""The allow rules of 2026-12-30 (Mexico and Nicaragua, qualification wave 1), written from preserved listing pages.

The paths below are links the preserved listing pages of run acq1-20261230T135005001865Z-1efd8e12b67e named; each rule was
held against every same-host link of its outlet's listing pages. The test reads no runtime workspace.
"""
from __future__ import annotations

import pytest

from coprepan import candidate_filter


def _decide(outlet_id: str, origin: str, path: str) -> str:
    rules = candidate_filter.load_rules()[outlet_id]
    channel = f"{outlet_id}:ch:section_page_r001"
    return candidate_filter.qualify({"candidate_id": f"{outlet_id}:cand:x", "outlet_id": outlet_id, "url_key": origin + path,
                                     "first_channel_id": channel}, outlet_rules=rules,
                                    listing_channel_ids=frozenset({channel}))["decision"]


@pytest.mark.parametrize("outlet_id, origin, articles, navigation", [
    ("mx_am", "https://www.am.com.mx",
     ["/opinion/2026/12/30/cuba-es-una-carcel-1882533.html", "/opinion/2026/12/30/la-pobreza-de-cuba-1882530.html", "/opinion/2026/12/30/licencia-pendiente-1882485.html", "/superdeportivo/2026/12/30/bravos-de-leon-miguel-tejada-continuara-como-manager-para-la-temporada-2027-1882380.html", "/superdeportivo/2026/12/30/f1-sergio-checo-perez-tuvo-un-2026-de-aprendizaje-con-cadillac-y-tambien-aparecio-en-emily-en-paris-1882360.html"],
     ["/", "/author/antonio-lascurain-huerta", "/author/catalina-reyes-colin", "/author/dulce-munoz-barajas", "/author/javier-bravo", "/author/juan-pacheco", "/author/leopoldo-medina", "/author/luz-maria-villegas-perez", "/author/mariana", "/author/martha-silva", "/author/redaccion-am", "/author/regina", "/author/victoria-ponce", "/aviso-de-privacidad", "/bienes-raices"]),
    ("mx_amapola", "https://amapolaperiodismo.com",
     ["/2025/04/21/el-grabado/", "/2026/09/21/las-tortugas-pueden-volar-43/", "/2026/10/01/donde-estan/", "/2026/11/04/puertas-adentro-realidades-del-trabajo-domestico-de-planta-en-mexico/", "/2026/11/06/organizaciones-denuncian-ante-la-cidh-impunidad-en-el-96-de-los-casos-de-asesinatos-y-desapariciones-de-personas-defensoras-en-mexico/"],
     ["/", "/ayotzinapa/", "/ciudad-es/", "/contacto/", "/covid/", "/directorio/", "/el-topo/", "/las-tortugas-no-pueden-volar/", "/micrositios/", "/micrositios/guerrero-2024-eleccion-sin-decision/", "/multimedia/", "/naturaleza/", "/otredad/", "/page/1/", "/page/2/"]),
    ("mx_aristegui_noticias", "https://www.aristeguinoticias.com",
     ["/0712/opinion/bazofia-politica-por-hector-tajonar/", "/2912/kiosko/conoce-a-max-el-pequeno-chow-chow-de-leon-xiv/", "/3011/kiosko/gta-vi-hace-historia-en-el-billboard-200/", "/3012/mexico/trabajadores-de-plataformas-deberan-ganar-mas-en-2027-para-acceder-a-la-seguridad-social-unta/", "/3012/mundo/papa-leon-xiv-pide-dialogo-entre-cuba-y-estados-unidos/"],
     ["/", "/aviso-de-privacidad/", "/canales-rss-en-aristegui-noticias/", "/contacto/", "/cultura/", "/deportes/", "/dinero-y-economia/", "/investigaciones-especiales/", "/kiosko/", "/mexico/", "/mundo/", "/naturaleza/", "/opinion/", "/ultima-hora-reforma/", "/videos/"]),
    ("mx_diario_de_yucatan", "https://www.yucatan.com.mx",
     ["/deportes/2026/12/28/muere-esposa-julian-quinones-ana-gabriela-amato.html", "/merida/2026/12/29/decomisan-arsenal-navideno-50-kilos-de-bombitas.html", "/obituarios/2026/12/29/obituario-armando-de-jesus-rihani-vales.html", "/yucatan/2026/12/29/inauguran-el-centro-de-acopio-de-miel-zona-izamal-primero-de-tres-programados.html", "/yucatan/2026/12/29/tras-detonacion-hallan-sin-vida-a-un-hombre-de-36-anos-en-un-domicilio-en-sahe.html"],
     ["/", "/aviso-de-privacidad", "/carlos-r-menendez-losa", "/carlos-r-menendez-navarrete", "/club-suscriptor", "/contacto", "/directorio", "/esquelas", "/etiqueta/destacada", "/etiqueta/la-semana-hace-50-anos", "/etiqueta/suplementos", "/juegos", "/landing-suscripciones", "/mas-leidas", "/mi-cuenta/"]),
    ("mx_el_imparcial", "https://www.elimparcial.com",
     ["/son/nogales/2026/12/26/desde-los-5-anos-jorge-moreno-buscaba-piezas-entre-rios-y-cerros-de-mascarenas-y-hoy-su-casa-en-nogales-parece-un-museo-con-hachas-de-piedra-molcajetes-y-fosiles/", "/son/sonora/2026/12/29/sonora-cerrara-el-ano-con-bajas-temperaturas-y-recibira-2027-con-un-nuevo-frente-frio-que-traera-lluvias-fuertes-vientos-y-posibles-nevadas-en-la-sierra/", "/son/sonora/2026/12/29/tras-desviar-mas-de-8-millones-de-pesos-a-una-cuenta-a-su-nombre-exgerente-de-un-establecimiento-comercial-en-agua-prieta-enfrenta-proceso-por-fraude/"],
     ["/", "/boletin-whatsapp/", "/boletines/", "/columnas/", "/deporte/", "/dinero/", "/espectaculos/", "/estilos/", "/galerias/", "/juegos/", "/locurioso/", "/mexicali/esquelas/", "/mexicali/site/garitas/", "/mexico/", "/mundo/"]),
    ("mx_imagen_del_golfo", "https://imagendelgolfo.mx",
     ["/opinion/2027-ya-arranco-la-carrera-20261230-0003.html", "/opinion/diciembre-las-otras-cifras-del-cierre-de-ano-20261230-0004.html", "/opinion/morena-rumbo-a-las-elecciones-de-2027-20261230-0001.html", "/xalapa/clima-en-xalapa-como-estara-hoy-miercoles-30-de-diciembre-20261230-0010.html", "/xalapa/la-misteriosa-casa-de-los-duendes-el-rincon-de-cuento-que-intriga-a-los-xalapenos-en-las-animas-20261229-0072.html"],
     ["/", "/autor/carolinapalma", "/autor/ericrodriguezlugo", "/autor/filibertovargas", "/autor/isidrocanoluna", "/autor/joselenriquez", "/autor/luisferrer", "/autor/luisrivera", "/autor/luisromero", "/autor/magdazayas", "/autor/sofiagarcia", "/buscar", "/liveblogs/lo-mejor-de-la-conferencia-mananera-de-claudia-sheinbaum-hoy-30-de-diciembre-lb202612300001.html", "/pages/aviso.html", "/pages/directorio.html"]),
    ("mx_nvi_noticias", "https://www.nvinoticias.com",
     ["/deportes/apagaron-los-motores-de-sus-motocicletas/198107", "/deportes/lo-mejor-del-deporte-oaxaqueno-en-2026/198249", "/vida/espectaculos/habria-santiago-campos-quedado-fuera-de-la-vida-de-belinda/198055", "/vida/gente/feliz-navidad/198095"],
     ["/", "/arte", "/cdn-cgi/l/email-protection", "/contacto", "/cultura", "/cultura/agenda", "/cultura/artesanias", "/cultura/cine", "/cultura/guelaguetza", "/cultura/historia", "/cultura/musica", "/deportes", "/deportes/basquetbol", "/deportes/beisbol", "/deportes/boxeo"]),
    ("mx_pulso_diario_de_san_luis", "https://pulsoslp.com.mx",
     ["/meta/nuevo-refuerzo-para-el-adsl/2123805", "/mundo/angustia-futuro-a-cubanos/2123850", "/opinion/familia-y-escuela/2123840", "/slp/uaslp-analiza-reforma-articulo-57-constitucion-estatal/2123879", "/status/una-tarde-de-sorpresas-en-el-depor/2122024"],
     ["/", "/aviso", "/camerino", "/cienciaytecnologia", "/cultura", "/derecho-de-replica", "/directorio", "/estado", "/expresion", "/meta", "/motor", "/multimedia", "/mundo", "/nacional", "/pulso-industrial"]),
    ("mx_vanguardia", "https://vanguardia.com.mx",
     ["/opinion/cartones/lagrimas-GO25811142", "/opinion/manganitas-afa-CO25810310", "/opinion/mirador-30-12-2026-JO25810328", "/opinion/vivir-es-recordar-y-viceversa-FO25810401", "/show/artes/de-la-opacidad-del-parteco-al-orgullo-coahuilense-recuento-2026-de-artes-escenicas-en-saltillo-JP25809415"],
     ["/", "/autores", "/aviso-de-privacidad", "/coahuila", "/coahuila/derechos-humanos", "/coahuila/educacion", "/coahuila/mas-municipios", "/coahuila/medio-ambiente", "/coahuila/monclova", "/coahuila/nearshoring", "/coahuila/piedras-negras", "/coahuila/saltillo", "/coahuila/saltillo/buenas-noticias", "/coahuila/saltillo/colonias", "/coahuila/saltillo/desarrollo-urbano"]),
    ("mx_zeta", "https://zetatijuana.com",
     ["/2026/12/el-malapaga/", "/2026/12/escondido/", "/2026/12/fatherland/", "/2026/12/violento-reacomodo-del-cds/", "/2026/12/y-si-le-seguimos/"],
     ["/", "/author/adela-navarro/", "/author/anakaren/", "/author/antonio-t/", "/author/arat-castillo/", "/author/carlos/", "/author/dayana-ayala-lopez/", "/author/eduardo-villa/", "/author/ernestoeslava/", "/author/ernestov/", "/author/gilbertosantiesteban/", "/author/investigaciones/", "/author/luis-c/", "/author/rafael/", "/author/ruben-v/"]),
    ("ni_100_noticias", "https://100noticias.tv",
     ["/migracion/150892-benita-escalante-juicio-migratorio-ayuda/", "/opinion/150884-ortega-murillo-alianzas-china-rusia-iran/", "/politica/150968-sandinistas-fabrica-drones-nicaragua/", "/politica/150972-pelotero-cubano-baja-liga-nicaragua-cuba-libre/", "/politica/150973-asamblea-nacional-aprueba-reforma-fomav-nicaragua/"],
     ["/", "/actualidad/", "/alerta/", "/audios/", "/contacto", "/contacto/", "/cultura/", "/curiosidades/", "/deportes/", "/economia/", "/en-vivo/", "/especiales/", "/farandula/", "/galerias/", "/internacionales/"]),
    ("ni_agenda_propia_nicaragua", "https://agendapropianicaragua.press",
     ["/elecciones-en-ee-uu-impacto-y-claves-para-nicaragua/", "/migracion-dignidad-y-memoria/", "/senales-el-libro-de-narrativa-que-retrata-el-poder-y-el-exilio-nicaraguense/", "/uriel-pineda-rosario-murillo-solo-necesita-sobrevivir/"],
     ["/", "/2026/11/", "/2026/12/", "/author/agendapropianicaraguapress/", "/author/tamara-morales/", "/carrito/", "/category/en-voz-alta/", "/category/la-opinion-de-patricia-orozco/", "/category/nicaraguarte/", "/category/noticias/page/2/", "/category/noticias/page/280/", "/category/noticias/page/3/", "/category/noticias/page/4/", "/category/podcast/", "/category/reportajes/"]),
    ("ni_dario_medios_internacional", "https://dariomedios.com",
     ["/el-golpe-a-cuba-retumba-en-el-carmen", "/murio-el-dictador-daniel-ortega", "/ortega-y-murillo-ya-tienen-la-soga-al-cuello", "/trump-advierte-a-cuba-nuestra-paciencia-no-es-ilimitada", "/trump-confirma-la-destruccion-de-bases-de-drones-en-cuba"],
     ["/", "/buscador", "/documentales", "/economia", "/escenario-nacional", "/migracion", "/mundo", "/nacion-noticias-de-nicaragua", "/politica", "/quienes-somos", "/reportajes", "/variedad"]),
    ("ni_divergentes", "https://www.divergentes.com",
     ["/nicaragua-mas-policias-medicos-maestros/", "/ortega-murillo-nicaragua-parlacen-retiro/", "/rezago-expediente-medico-digital-nicaragua/", "/ultimas-elecciones-que-pudieron-ser-y-no-fueron-en-nicaragua/", "/vulnerabilidad-nicaragua-cambio-climatico-aumenta-riesgos-dengue-habitantes/"],
     ["/", "/analisis/", "/c/", "/caricaturas/", "/cdn-cgi/l/email-protection", "/centroamerica/", "/centroamerica/costa-rica/", "/centroamerica/el-salvador/", "/centroamerica/guatemala/", "/centroamerica/honduras/", "/centroamerica/nicaragua/page/2/", "/centroamerica/nicaragua/page/3/", "/centroamerica/nicaragua/page/4/", "/centroamerica/nicaragua/page/5/", "/centroamerica/nicaragua/page/74/"]),
    ("ni_la_lupa_feminista", "https://lalupafeminista.com",
     ["/castigar-a-una-disciplinar-a-otras/", "/ecuarunari-territorio-agua-y-resistencia/", "/el-genero-como-arma-de-represion/", "/tres-mujeres-victimas-de-la-violencia-machista-en-nicaragua-en-diciembre/", "/violencia-politica-de-genero-limita-la-participacion-de-las-mujeres-en-nicaragua/"],
     ["/", "/author/la-lupa-nicaragua/", "/author/maryoritguevara/", "/categoria/contexto/", "/categoria/diversas/", "/categoria/entrevistas/", "/categoria/la-nota/", "/categoria/portada/", "/categoria/series/", "/derechodefamilia/", "/english/", "/escribenos/", "/especiales/", "/femicidios-en-nicaragua/", "/periodismo-colaborativo/"]),
    ("ni_nicaragua_actual", "https://nicaraguaactual.tv",
     ["/migracion/106493-ice-detiene-excarcelados-222/", "/migracion/106571-fianza-luis-galeano-ice/", "/nacionales/107402-virgen-pueblo-griteria-baez/", "/sucesos/107490-capturan-presuntos-pistoleros-managua/", "/sucesos/107499-nicaraguense-asesinada-vecino-estados-unidos/"],
     ["/", "/audios/", "/contacto/", "/costa-rica/", "/deportes/", "/derechos-humanos/", "/donar/", "/economia/", "/entretenimiento/", "/especiales/", "/imagenes/", "/internacionales/", "/live/", "/migracion/", "/multimedia/"]),
    ("ni_onda_local", "https://ondalocalni.com",
     ["/deportes/3166-cristiano-ronaldo-portugal-futbol/", "/opinion/201-nicaragua-historias-maternidad-exilio/", "/opinion/202-maternar-movimiento-historias-maternidad-exilio-parte-3/", "/opinion/203-independencia-nicaragua-muskitia-autodeterminacion/"],
     ["/", "/contacto/", "/deportes/", "/elecciones-2021/", "/galeria/audios/ediciones/", "/galeria/audios/el-aguijon/", "/galeria/audios/el-aguijon/1068-escoba-chayo-bruja-mayor-nicaragua/", "/galeria/audios/el-aguijon/1069-chiste-daniel-el-cartero/", "/galeria/audios/el-aguijon/1070-el-gallo-ennavajado-2026-nanel-ortega/", "/galeria/audios/el-aguijon/1071-organizaciones-civiles-nicaragua-peligro-extincion/", "/galeria/audios/podcast/", "/galeria/audios/podcast/1123-metodos-no-selectivo-de-pesca-sostenible/", "/galeria/audios/podcast/1124-sobreexplotacion-fauna-marina-politicas-regulaciones/", "/galeria/audios/podcast/1125-rentabilidad-economica-modos-de-subsistencia-alternativo/", "/galeria/audios/podcast/1126-podcast-defensoras-derechos-humanos-nicaragua/"]),
    ("ni_radio_vos", "https://laradiovos.com",
     ["/noticias/13026-femicidio-atencion-emocional-violencia/", "/noticias/13781-clases-colegios-matagalpa-pandemia/", "/noticias/18154-comunidades-rurales-y-el-desafio-del-agua-potable-en-nicaragua/", "/noticias/18159-lideresas-comunitarias-sensibilizacion-para-la-prevencion-de-la-violencia/"],
     ["/", "/audio/cuales-son-las-dificultades-de-las-mujeres-para-trabajar-la-tierra/", "/audio/nuevo-golpe-contra-la-libertad-de-expresion-y-la-libertad-de-prensa-en-nicaragua/", "/audio/partida-nacimiento-matagalpa-ninos/", "/audio/pension-alimenticia-demanda-matagalpa/", "/contactanos/", "/nosotras/", "/noticias/"]),
])
def test_the_rules_qualify_the_named_articles_and_none_of_the_named_navigation(outlet_id, origin, articles, navigation):
    rules = candidate_filter.load_rules()[outlet_id]
    assert [_decide(outlet_id, origin, path) for path in articles] == ["QUALIFIED"] * len(articles)
    assert "QUALIFIED" not in {_decide(outlet_id, origin, path) for path in navigation}
    assert rules["version"] == f"{outlet_id}-candidate-rules/v1" and len(rules["allow_path_patterns"]) == 1
