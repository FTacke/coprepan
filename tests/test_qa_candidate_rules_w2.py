"""The allow rules of 2026-12-31 for Uruguay, Bolivia and El Salvador (wave q1-w2), written from preserved listing pages.

The addresses are ones the listing pages of run acq1-20261231T034525359062Z-42b62da943a3 named. The test reads no runtime
workspace.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from coprepan import candidate_filter, identity, registry

REGISTRY = Path(__file__).resolve().parents[1] / "config" / "outlet_registry.json"


@pytest.mark.parametrize("outlet_id, url, key", [
    ("uy_agesor", "https://www.agesor.com.uy/noticia.php?id=89030", "https://agesor.com.uy/noticia.php?id=89030"),
    ("uy_diario_cronicas_mercedes", "https://www.diariocronicas.com.uy/?id_prod=68560&id_cat=9",
     "https://www.diariocronicas.com.uy/?id_prod=68560"),
])
def test_the_article_parameter_is_part_of_the_url_key(outlet_id, url, key):
    rules = registry.load_registry(REGISTRY).url_rules(outlet_id)
    assert identity.canonical_url_key(rules, requested_url=url).key == key


def _decide(outlet_id: str, path: str) -> str:
    rules = candidate_filter.load_rules()[outlet_id]
    channel = f"{outlet_id}:ch:section_page_r001"
    return candidate_filter.qualify({"candidate_id": f"{outlet_id}:cand:x", "outlet_id": outlet_id,
                                     "url_key": "https://example.org" + path, "first_channel_id": channel},
                                    outlet_rules=rules, listing_channel_ids=frozenset({channel}))["decision"]


@pytest.mark.parametrize("outlet_id, articles, others", [
    ('bo_el_alteno',
     ['/accion/20261123/bolivia-vence-sudan-gana-su-grupo-y-avanza-invicta-cuartos-del-mundial-de-talla', '/bolivia/20261230/bcb-proyecta-reservas-de-us-7200-millones-para-2027', '/ciudad/20261229/evismo-confirma-movilizaciones-para-el-3-de-enero-y-declara-alerta-en-defensa-de', '/seguridad/20261228/agrupacion-hiru-hichu-sufre-accidente-en-la-ruta-la-paz-desaguadero', '/sociedad/20261226/lara-activa-una-campana-de-ayuda-para-las-familias-afectadas-en-tipuani'],
     ['/', '/accion', '/ciudad', '/contact', '/index.php/', '/index.php/accion/20261202/strongest-asegura-su-boleto-la-copa-libertadores', '/index.php/bolivia/20261224/lara-cuestiona-propuesta-de-regular-las-redes-sociales-y-alerta-sobre-sus-efectos', '/index.php/ciudad/20261223/declaran-10-dias-de-duelo-en-sorata-por-cuatro-muertes-y-afectaciones-tras-riada', '/index.php/ea-videos', '/index.php/farandula/20261201/fallece-michael-caine-el-actor-que-gano-dos-oscar-y-dio-vida-alfred-en-batman', '/index.php/mundo', '/index.php/sociedad', '/mundo']),
    ('bo_la_patria',
     ['/deportes/futbol/villegas-no-esta-preocupado-fallo-tribunal-etica/', '/enfoque-nacional/denuncia/escasez-agua-potosi-afecta-ocho-municipios/', '/enfoque-nacional/denuncia/solo-dos-cada-diez-vehiculos-publicos-usan-diesel/', '/enfoque-nacional/gestion/gobierno-ratifica-no-habra-incremento-precio-gaso/', '/enfoque-nacional/gestion/sedes-amdeor-acuerdan-nueva-distribucion-items/'],
     ['/', '/author/redaccionlp/', '/categoria/avisos/necrologicos/', '/categoria/cultura-viva/eventos/', '/categoria/deportes/futbol/', '/categoria/dinero-negocios/', '/categoria/economia/', '/categoria/enfoque-nacional/gestion/', '/categoria/enfoque-nacional/page/4/', '/categoria/enfoque-nacional/regiones/', '/categoria/estilo-de-vida/gastronomia/', '/categoria/global/', '/categoria/global/sociedad-global/']),
    ('bo_urgente_bo',
     ['/noticia/alicorp-capacito-restaurantes-sobre-buenas-practicas-en-fritura-y-descarte-de-aceite', '/noticia/cerca-de-60-periodistas-participaron-en-el-taller-de-periodismo-en-alimentacion-y-nutricion', '/noticia/documentos-urgentes-este-es-el-texto-del-decreto-5516-fruto-del-acuerdo-entre-el-gobierno-y', '/noticia/esperaremos-los-ultimos-caseros-comerciantes-recibiran-el-2027-trabajando-en-sus-puestos-de', '/noticia/mas-de-100-vias-afectadas-por-las-lluvias-en-el-norte-paceno-comunidades-recurren-botes-para'],
     ['/', '/HmqetDHNxN8', '/contactanos', '/deportes', '/el-rey-de-espa%C3%B1a-vino-impulsar-la-relaci%C3%B3n-econ%C3%B3mica-y-se-lleva-el-afecto-de-la-gente', '/files/energym-diciembre-jpg', '/gente', '/negocios', '/opinion', '/rss.xml', '/samsung-celebra-el-dia-del-fotografo-con-una-mirada-al-folklore-boliviano', '/t%C3%A9rminos-y-condiciones', '/transfondo']),
    ('bo_vision_360',
     ['/noticias/2025/04/22/23724-deportistas-9-requisitos-y-3-pasos-para-acceder-a-vuelos-internacionales-gratis', '/noticias/2026/11/09/76511-ciudadania-digital-tres-tramites-que-puedes-realizar-en-linea-para-evitar-filas-y-papeleos', '/noticias/2026/12/30/83766-bolivia-en-el-nuevo-mundo', '/noticias/2026/12/30/83856-ataques-rusos-contra-region-de-kiev-y-capital-antes-de-tregua-causa-un-muerto-y-9-heridos', '/noticias/2026/12/30/83889-cubanos-que-se-atreven-a-volar-a-la-habana-pese-al-ataque-aqui-naci-y-aqui-voy-a-estar'],
     ['/', '/actualidad', '/autor/62-carlos-marin-penaranda', '/contacto', '/emprendedores', '/futbol-boliviano', '/la-paz/', '/matices/', '/notificationstatus', '/paginas/p4-codigo-de-etica', '/patrocinadas', '/politica/', '/sociedad']),
    ('sv_contrapunto',
     ['/2027-genio-y-figura-hasta-la-sepultura/', '/como-comprar-una-buena-conciencia-en-navidad/', '/el-salvador-recibe-369-1-millones-en-cooperacion-no-reembolsable/', '/investigan-a-inquilino-por-explosion-mortal-de-edificio-en-alemania/', '/manuel-montes-rivas-los-perros-se-comunican-piensan-y-sienten-pero-no-como-un-humano-lo-hacen-como-un-canino/'],
     ['/', '/Econom%C3%ADa/Contenido%20Patrocinado/', '/author/ctv/', '/author/gotero/', '/author/macantarero/', '/author/rcontrapunto/', '/contrapuntotv/allan-mcdonald/', '/contrapuntotv/los-de-abajo/', '/cultura/critica-literaria/', '/deportes/acontecerdeportivo/', '/economia/turismo/', '/internacionales/estados-unidos/', '/opinion/analisis-de-coyuntura/']),
    ('sv_diario_el_salvador',
     ['/decultura/embajada-de-mexico-invita-a-participar-en-eventos-del-dia-de-muertos/870083', '/depais/condenan-a-tres-personas-por-posesion-y-tenencia-de-marihuana/868084', '/depais/en-guatemala-es-capturado-pandillero-de-la-18/869339', '/depais/inauguran-el-mejoramiento-del-sistema-de-agua-potable-en-chilanga-morazan/870598', '/depais/presentan-en-juzgado-a-extraditado-por-feminicidio-de-fernanda-najera/870303'],
     ['/', '/acerca-de-nosotros', '/carnaval-de-san-miguel', '/decoop', '/palco-360', '/seccion/decomercio', '/seccion/dedeportes', '/seccion/dediversion', '/seccion/depais', '/seccion/deplaneta', '/tema/clima', '/tema/el-salvador', '/tema/futbol-playa']),
    ('sv_diario_la_huella',
     ['/ano-escolar-2027-iniciara-el-lunes-25-de-enero/', '/detienen-a-hombre-que-golpeo-y-amenazo-de-muerte-a-su-vecino/', '/el-salvador-experimentara-presencia-de-vientos-nortes-a-partir-de-este-24-de-diciembre/', '/juntas-electorales-departamentales-trabajaran-sin-interrupciones-durante-fiestas-de-fin-de-ano-2/', '/mas-de-100-familias-recibieron-apoyo-navideno-en-santiago-nonualco-la-paz/'],
     ['/']),
    ('sv_diario_la_pagina',
     ['/deportes/cristiano-ronaldo-llega-a-los-992-goles-y-conquista-la-supercopa-de-arabia-saudita/', '/general/feriados-2027-en-el-salvador-marzo-mayo-y-agosto-tendran-fines-de-semana-largos-para-viajar/', '/general/tse-recibe-hasta-este-lunes-las-excusas-de-ciudadanos-seleccionados-para-integrar-las-jrv/', '/nacionales/detienen-a-hombre-que-golpeo-y-amenazo-de-muerte-a-su-vecino/', '/nacionales/fiscalia-aclara-ley-antiapodos-no-existe/'],
     ['/', '/2017/08/', '/2018/09/', '/2019/09/', '/2020/09/', '/2021/09/', '/2022/09/', '/2023/09/', '/2024/09/', '/2025/09/', '/2026/09/', '/author/redaccion/', '/seccion/gaming/']),
    ('sv_focos',
     ['/afirmaciones-falsas-felix-ulloa-educacion-prensa/', '/bukele-inscripcion-tercer-periodo-2027/', '/elecciones-2027-el-salvador-oposicion-democracia/', '/hector-dada-hirezi-dictadura-familiar-bukele-el-salvador/', '/propuestas-para-un-desarrollo-territorial-con-participacion-ciudadana-y-transparencia/'],
     ['/', '/actualidad/', '/actualidad/page/25/', '/actualidad/page/3/', '/category/archivo/', '/investigacion/', '/noiz/', '/sobre-focos/', '/tag/covid-19/', '/tag/el-salvador/', '/tag/estados-unidos/', '/tag/nayib-bukele/', '/tag/regimen-de-excepcion/']),
    ('sv_gatoencerrado',
     ['/2025/11/25/feministas-piden-justicia-para-yesica-solis-y-denuncian-violencia-estructural-en-el-salvador/', '/2026/09/30/jornadas-laborales-de-11-horas-amenazan-la-salud-de-las-mujeres/', '/2026/11/17/sensunapan-memoria-y-vida-que-se-protege-en-colectivo/', '/2026/12/06/marcos-otro-mundo-es-posible-documental-resena/', '/2026/12/14/represion-el-bosque-el-salvador-podcast-elementos/'],
     ['/', '/2025/11/25/', '/2026/08/18/', '/2026/11/05/', '/2026/11/20/', '/2026/12/07/', '/2026/12/17/', '/category/ambiente/', '/category/cine/', '/category/economia-sv/', '/category/falso/', '/category/justiciometro/', '/category/podcast/']),
    ('sv_periodico_el_pais_santa_ana',
     ['/aes-el-salvador-suma-10-transformadores-de-potencia-para-atender-la-demanda-de-energia-de-2027/', '/el-rey-de-copas-sello-su-boleto-a-las-semifinales-del-apertura-2026/', '/inter-santa-tecla-da-la-sorpresa-derrota-al-fas-en-penales-y-se-corona-campeon-del-apertura-2026/', '/licda-lilian-duarte-recibe-el-reconocimiento-mujer-autentica-por-su-trayectoria-empresarial/', '/trump-ordena-acelerar-la-revision-de-cuatro-pesticidas-e-impulsar-la-agricultura-regenerativa-en-estados-unidos/'],
     ['/']),
    ('uy_caras_y_caretas',
     ['/deportes/nacional-acelera-busca-cerrar-mallo-y-aguarda-renato-sanches-y-maxi-gonzalez-n102294', '/politica/consejo-ministros-prohiben-exportar-cobre-y-analizan-apoyos-las-ffaa-seguridad-n102186', '/politica/el-senado-sanciono-la-ley-competitividad-y-reduccion-del-costo-vida-n101982', '/politica/miguel-palumbo-asumio-como-director-aduanas-la-renuncia-joaquin-serra-n102045', '/politica/polemica-ong-israeli-anep-niega-autorizacion-pero-resolvio-no-iniciar-investigaciones-n102209'],
     ['/', '//contenidos/usuario.html', '/carlos-negro-a41464', '/cdn-cgi/l/email-protection', '/columnistas', '/contenidos/login.html', '/contenidos/suscripcion_newsletter.html', '/deportes', '/frente-amplio-a20579', '/like', '/planes', '/politica', '/politica/2']),
    ('uy_correo_de_punta_del_este',
     ['/adhocfotos-llega-a-punta-colorada-con-libros-y-una-muestra-de-12-fotografos-uruguayos/', '/diciembre-cultural-feria-navidena-milongas-y-musica-en-vivo/', '/este-jueves-comienza-euforia-del-libro-2026/', '/la-muestra-colectiva-naturalezas-hibridas-desembarca-en-galeria-azur-manantiales/', '/noviembre-cultural-musica-fotografia-y-arte-para-disfrutar-el-fin-de-semana/'],
     ['/', '/author/editor/', '/category/breves/', '/category/culturales/', '/category/culturales/page/184/', '/category/culturales/page/2/', '/category/culturales/page/3/', '/category/culturales/page/4/', '/category/deportes/', '/category/empresariales/', '/category/locales/', '/category/nacionales/', '/category/opinion/']),
    ('uy_diario_atlas',
     ['/accesos-cerro-su-edicion-2026-con-190-participantes-en-cerro-largo/', '/dos-ministros-llegan-a-cerro-largo-con-actividades-oficiales/', '/habilitan-a-los-comercios-a-exhibir-mercaderia-en-las-veredas-hasta-el-6-de-enero/', '/la-semana-busca-su-voz-tuvo-su-primera-gala-en-el-auditorio-melo/', '/orsi-respaldo-a-sus-ministros-y-respondio-a-la-oposicion-en-melo/'],
     ['/', '/author/diario-atlas/', '/category/actualidad/', '/category/agro/', '/category/deportes/', '/category/junta-departamental/', '/category/melo/', '/category/melo/page/2/', '/category/melo/page/3/', '/category/melo/page/4/', '/category/municipios/', '/category/policiales/', '/category/politica/']),
    ('uy_diario_cronicas_mercedes',
     ['/?id_prod=116', '/?id_prod=61933', '/?id_prod=67536%C2%ACicia=', '/?id_prod=68016', '/?id_prod=68324'],
     ['/']),
    ('uy_diario_la_noticia',
     ['/contenido/10055/emperadores-de-la-zona-sur-celebra-sus-30-anos-y-prepara-una-edicion-especial-de', '/contenido/10067/liceo-departamental-comenzo-las-inscripciones-para-el-ano-lectivo-2027', '/contenido/10088/mides-cerro-los-programas-sociolaborales-en-artigas-y-trabaja-en-la-preparacion-', '/contenido/10099/suplemento-destino-uruguay-aguas-dulces-rocha-correspondiente-al-lunes-28-de-dic', '/contenido/10110/el-regimiento-de-guayabos-trabajo-mas-de-24-horas-en-evacuaciones-y-mantuvo-el-p'],
     ['/', '/a_default/user/login', '/categoria/13/galerias', '/categoria/16/necrologicas', '/categoria/2/curiosidades', '/categoria/26/noticias-presidencia', '/categoria/32/suplementos', '/categoria/6/politica', '/categoria/9/opinion', '/contenido/10066/edicion-impresa-del-diario-a-papel-correspondiente-al-dia-24-12-2026', '/contenido/10111/edicion-impresa-del-diario-a-papel-correspondiente-al-dia-30-12-2026', '/newsletter', '/usuario/19/mario-viola-jimenez']),
    ('uy_diario_norte',
     ['/cultura/anfiteatro-de-la-plaza-de-los-dragones-nombrado-washington-pereira-un-guitarrista-diferente-79631.html', '/deportes/regresa-el-historico-confraternidad-deportiva-un-torneo-nacido-en-la-redaccion-de-norte-79027.html', '/policiales/sintesis-policial-cinco-personas-formalizadas-en-el-marco-de-la-operacion-amalgama-78929.html', '/sociedad/afe-arrendara-inmuebles-en-rivera-y-tacuarembo-para-recuperar-espacios-y-generar-ingresos-78597.html', '/sociedad/intendencia-de-rivera-prepara-un-operativo-especial-de-transito-para-la-noche-magica-79588.html'],
     ['/', '/contactanos', '/cotizacion', '/covid-coronavirus', '/cultura', '/deportes', '/destacados', '/destacados/pagina/153', '/destacados/pagina/2', '/destacados/pagina/3', '/destacados/pagina/4', '/destacados/pagina/5', '/destacados/pagina/6']),
    ('uy_la_prensa',
     ['/informaci%C3%B3n/deportes/confederacion-del-litoral-norte-salto-debutara-con-artigas-y-cierra-ante-paysandu', '/informaci%C3%B3n/editorial/esta-ahi-casi-que-lo-podemos-tocar', '/informaci%C3%B3n/locales/pit-cnt-salto-realizo-una-pintada-de-muro-en-solidaridad-con-el-pueblo-cubano', '/informaci%C3%B3n/mundo/en-espana-felipe-vi-propone-a-alberto-nunez-feijoo-para-formar-gobierno', '/informaci%C3%B3n/policiales/cuando-de-iniciaba-el-gran-temporal-guardia-femenina-impidio-robo-en-comercio-de-viana-y-paiva'],
     ['/', '/archivo/ediciones-anteriores', '/component/banners/click/212', '/component/banners/click/28', '/component/banners/click/75', '/informaci%C3%B3n/deportes', '/informaci%C3%B3n/locales/cuba', '/informaci%C3%B3n/politica/sintesis-politica-251', '/institucional/institucional', '/servicios/profesionales', '/suplementos/punto-y-aparte/febrero-tambien-es-de-margarita', '/suplementos/salud-y-bienestar/cuando-el-trabajo-duele-nueva-enfermedad-laboral-en-la-era-de-la-inteligencia-artificial', '/suplementos/ser-mujer/bocaditos-de-muzzarella']),
    ('uy_subrayado',
     ['/agradecimiento-respeto-y-admiracion-daniel-rojas-despidio-blanca-rodriguez-nombre-los-corresponsales-n954057', '/con-mucha-alegria-les-doy-la-bienvenida-asi-comenzo-blanca-rodriguez-su-ultimo-subrayado-n954043', '/encadenados-asi-tenian-algunos-internos-la-casa-clausurada-tacuarembo-hay-8-detenidos-n979035', '/la-despedida-nole-marrone-danilo-tegaldo-y-nano-folle-subrayado-tarde-blanca-rodriguez-n954050', '/subrayado-celebro-los-70-anos-canal-10-un-viaje-la-historia-la-television-uruguaya-revivi-el-programa-completo-n1026617'],
     ['/', '/-a26', '/-a28', '/contenidos/rss.html', '/curiosidades', '/economia', '/estadisticas', '/futbol-uruguayo', '/nacional', '/politica', '/show', '/subrayado-a6228/1', '/subrayado-a6228/3']),
    ('uy_telenoche',
     ['/economia/cuando-se-cobra-el-aguinaldo-diciembre-y-cuanto-corresponde-recibir-n5408285', '/nacionales/cosse-dijo-que-no-hay-problemas-el-rumbo-del-gobierno-pero-pidio-trabajar-mas-el-ritmo-gestion-n5408705', '/nacionales/el-gobierno-dispuso-que-partir-del-1-enero-los-ciudadanos-chinos-podran-ingresar-al-pais-visa-n5409001', '/nacionales/el-presidente-valoro-inversiones-pero-apunto-que-la-tarea-del-gobierno-es-pensar-el-dia-despues-n5408193', '/nacionales/gobierno-suspendio-un-ano-la-exportacion-cobre-combatir-el-robo-cables-n5409020'],
     ['/', '/canal4', '/cdn-cgi/l/email-protection', '/ciencia-tecnologia', '/deportes', '/economia', '/empresariales', '/especiales', '/espectaculos', '/gobierno-a136', '/gobierno-a136/1', '/gobierno-a136/2', '/gobierno-a136/3']),
])
def test_the_rule_admits_the_articles_and_no_other_link(outlet_id, articles, others):
    assert [p for p in articles if _decide(outlet_id, p) != "QUALIFIED"] == []
    assert [p for p in others if _decide(outlet_id, p) == "QUALIFIED"] == []
