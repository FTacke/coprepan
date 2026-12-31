"""The allow rules of 2026-12-31 (priority wave q1-p1: Nicaragua, Cuba, Uruguay), written from preserved listing pages.

The paths are links the listing pages of run acq1-20261230T234906344389Z-61f2e6a2b67d named. The test reads no runtime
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
    ('cu_giron',
     ['/2022/06/15/establecen-nuevo-horario-de-afectaciones-electricas-en-matanzas/', '/2026/12/13/hospital-faustino-perez-cierra-su-iii-convencion-con-mas-de-340-investigaciones-y-un-reconocimiento-a-quienes-ensenan/', '/2026/12/15/universidad-e-inotu-unen-saberes-por-matanzas/', '/2026/12/20/autoridades-matanzas-recorren-union-de-reyes/', '/2026/12/25/longevo-vaso-museo-farmaceutico/'],
     ['/', '/author/acn/', '/author/ana-cristina/', '/author/beatriz-mendoza/', '/author/george/', '/author/periodicogiron/', '/category/ciencia/', '/category/de-matanzas/', '/category/de-matanzas/page/3/', '/category/de-matanzas/page/709/', '/category/deportes/', '/category/educacion/', '/category/politica/']),
    ('cu_granma',
     ['/cuba/2014-12-10/titulares-de-granma-en-tu-movil', '/cuba/2026-12-29/jamas-una-medida-diplomatica-podria-considerarse-una-escalada-frente-a-una-agresion-militar-como-la-de-ee-uu-29-12-2026-00-12-45', '/cuba/2026-12-30/la-increible-hazana-que-fue-la-batalla-de-santa-clara-30-12-2026-08-12-40', '/cultura/2026-12-30/una-voz-casi-centenaria-30-12-2026-10-12-04', '/mundo/2026-12-29/sesiono-foro-de-sao-paulo-en-solidaridad-con-cuba-29-12-2026-14-12-27'],
     ['/', '/PlayOff-64SerieNacional', '/blogs', '/cartas/2026-12-01/quien-le-pone-los-precios-al-pan-por-la-libre', '/ciencia', '/cuba', '/cultura', '/discursos-de-diaz-canel', '/discursos-raul/2024-01-02/vamos-a-salir-de-estas-dificultades-como-lo-hemos-hecho-siempre-combatiendo-02-01-2024-02-01-20', '/fidel', '/huracan-melissa-cuba', '/multimedia', '/opinion']),
    ('cu_juventud_rebelde',
     ['/ciencia-tecnica/2008-10-17/concluye-hoy-conferencia-internacional-sobre-ciencia-y-tecnologia-de-los-alimentos', '/cuba/2011-08-22/parque-nacional-de-cuba-sitio-ideal-para-turismo-especializado', '/cuba/2021-01-05/cobertura-en-vivo-tarea-ordenamiento-en-la-habana', '/deportes/2012-02-11/tres-ciclistas-cubanas-a-cuarta-fase-de-copa-mundial', '/internacionales/2013-08-05/recuerdan-a-chavez-a-cinco-meses-de-su-muerte'],
     ['/', '/blog', '/get/rss/suplementos/cocina-con-jr', '/reflexiones/2007-05-15/lo-que-aprendimos-del-vi-encuentro-hemisferico-de-la-habana', '/reflexiones/2007-10-01/las-guerras-ilegales-del-imperio', '/reflexiones/2008-03-16/sed-de-sangre-i', '/reflexiones/2008-09-19/dos-veces-la-misma-mentira', '/reflexiones/2009-03-03/cambios-sanos-en-el-consejo-de-ministros', '/reflexiones/2009-05-07/el-unico-expresidente-norteamericano-que-conoci', '/reflexiones/2009-11-06/la-anexion-de-colombia-a-estados-unidos', '/reflexiones/2010-08-23/estoy-listo-para-seguir-discutiendo', '/reflexiones/2011-01-20/es-hora-ya-de-hacer-algo', '/reflexiones/2012-01-05/la-marcha-hacia-el-abismo']),
    ('cu_oncuba',
     ['/articulos-revista/expertos-de-la-onu-intento-de-imponer-cambio-politico-en-cuba-socava-la-autodeterminacion/', '/cuba-ee-uu/expertos-cuestionan-la-sofisticacion-de-los-drones-cubanos-que-trump-presento-como-amenaza-para-eeuu/', '/cuba/el-kremlin-aclara-que-trump-no-informo-a-putin-respecto-a-sus-planes-de-atacar-cuba/', '/cuba/para-2027-buena-suerte-viviendo/', '/mundo/ee-uu/florida/manifestantes-a-favor-y-en-contra-del-ataque-de-eeuu-a-cuba-se-enfrentan-en-miami/'],
     ['/']),
    ('cu_tribuna_de_la_habana',
     ['/aduana-general-de-la-republica-repudia-agresion-militar-de-estados-unidos-contra-cuba/', '/combatientes-de-la-revolucion-cubana-en-la-habana-repudian-agresion-militar-de-estados-unidos-contra-cuba/', '/evalua-esteban-lazo-abasto-de-agua-en-el-municipio-de-arroyo-naranjo/', '/la-industria-cultural-en-las-nuevas-medidas-para-el-desarrollo-economico-y-social/', '/pacuba-en-pabexpo-sigue-junto-a-la-familia/'],
     ['/', '/2026/12/27/', '/2026/12/29/', '/autor/boris-luis-cabrera/', '/autor/eduardo-douglas-pedroso/', '/autor/mailyn-camilleri-pardinas/', '/autor/raquel-sierra/', '/autor/sheryl-marquez-vega/', '/categoria/capitalinas/page/2/', '/categoria/ciencia-y-tecnologia/', '/categoria/cultura/', '/categoria/opinion/', '/categoria/otras-secciones/salud/']),
    ('ni_barricada',
     ['/destacadas/50-familias-de-trabajadores-de-zona-franca-estrenaran-viviendas-en-el-residencial-nicaragua/', '/destacadas/ejercicio-nacional-nocturno-nicaragua-17-diciembre-2026/', '/destacadas/intur-exoneracion-iva-actividades-turisticas-fin-de-ano/', '/destacadas/nicaragua-saluda-el-dia-nacional-de-qatar/', '/destacadas/todo-listo-para-la-feria-navidena-diciembre-de-alegria-y-paz-este-19-y-20-de-diciembre-en-el-puerto-salvador-allende/'],
     ['/', '/archivo-historia', '/category/analisis', '/category/discursos', '/category/economia', '/category/efemerides', '/category/internacionales', '/category/nacionales', '/category/nacionales/', '/category/nacionales/page/1395/', '/category/nacionales/page/1511/', '/category/nacionales/page/2/', '/category/nacionales/page/3/']),
    ('ni_canal_4',
     ['/atencion-visitantes-se-le-vence-su-estadia-en-nicaragua-esto-debe-hacer-para-extenderla/', '/disminuyen-los-casos-de-dengue-chikungunya-neumonia-e-influenza-en-nicaragua-2/', '/los-leones-de-leon-se-coronan-campeones-del-pomares-u23-2026/', '/nicaragua-cerrara-2026-con-altas-temperaturas-y-fuertes-rafagas-de-viento-segun-ineter/', '/policia-nacional-y-ejercito-de-nicaragua-incautan-721-kilos-de-cocaina-en-puesto-fronterizo-de-rio-san-juan/'],
     ['/', '/author/clark/', '/author/franklingarcia/', '/author/mabelcanales/', '/author/redaccion/', '/author/sevilla/', '/author/ubieta/', '/category/noticias/nicaragua/', '/declaraciones-companera-rosario-murillo-video-30-12-2026/', '/deportes/', '/en-vivo/', '/loviral/', '/nicaragua/page/1/']),
    ('ni_noticias_bluefields',
     ['/blog/20-de-noviembre-dia-universal-de-la-ninez-derechos-e-identidad-en-la-costa-caribe/', '/blog/cidh-mantiene-medidas-de-proteccion-a-comunidades-indigenas-de-nicaragua-ante-violencia-y-desplazamientos/', '/blog/enatrel-anuncia-cortes-por-mora-mientras-usuarios-cuestionan-los-apagones-en-bluefields/', '/blog/margarito-necesita-de-la-solidaridad-de-bluefields/', '/blog/panama-deporta-a-32-nicaraguenses-por-irregularidades-migratorias/'],
     ['/', '/blog/author/salgado-nb/', '/blog/category/costa-caribe/cronicas/', '/blog/category/costa-caribe/page/1/', '/blog/category/costa-caribe/page/2/', '/blog/category/costa-caribe/page/4/', '/blog/category/especiales/', '/blog/category/especiales/cultura/', '/blog/category/locales/economia/', '/blog/category/locales/personajes/', '/blog/category/portada/', '/blog/category/portada/page/2/', '/blog/category/portada/page/4/']),
    ('ni_nueva_radio_ya',
     ['/nacionales/170-turistas-llegan-desde-canada-para-recibir-el-ano-nuevo-2027-en-nicaragua/', '/nacionales/inatec-formara-mas-de-622-mil-protagonistas-en-2027/', '/nacionales/nicaragua-anuncia-calendario-de-campanas-y-vacunacion-para-2027/', '/sucesos/arrestan-a-sujeto-senalado-por-homicidio-en-wiwili-jinotega/', '/sucesos/encuentran-sin-vida-a-hombre-de-63-anos-desaparecido-en-masaya/'],
     ['/', '/acerca-de/', '/cine-ya/', '/curiosas-ya/', '/destacadas/', '/farandula/', '/judiciales-ya/', '/nacionales/', '/nacionales/page/2/', '/nacionales/page/4/', '/politica-de-etica/', '/politicas/', '/sucesos/']),
    ('ni_radio_nicaragua',
     ['/50-familias-reciben-el-ano-nuevo-con-la-alegria-de-tener-una-casa-propia/', '/fuerza-naval-brindo-proteccion-y-seguridad-a-embarcaciones-en-puertos-del-pais/', '/ipsa-ejes-y-lineas-generales-2027/', '/llamado-a-las-familias-a-mantener-las-medidas-de-prevencion/', '/nicaragua-rendira-homenaje-al-heroe-de-la-solidaridad-roberto-clemente/'],
     ['/', '/category/curiosas/', '/category/deportes/', '/category/discurso/', '/category/internacionales/', '/category/nacionales/', '/category/nacionales/page/2/', '/category/nacionales/page/2841/', '/category/nacionales/page/3/', '/category/nacionales/page/4/', '/category/nacionales/page/5/', '/category/opinion/', '/institucional/']),
    ('ni_viva_nicaragua',
     ['/2026/12/28/espectaculos/cinco-detalles-harry-potter-hbo/', '/2026/12/29/politica/asamblea-aprueba-reforma-mti/', '/2026/12/29/sociales/munecos-farandula-nicaragua-anonuevo/', '/2026/12/30/deportes/deporte-cosechas-triunfos-nicaragua/', '/2026/12/30/sociales/inauguración-festival-patria-desnivel/'],
     ['/', '/deportes/', '/espectaculos/', '/noticias/', '/virales/']),
    ('uy_agesor',
     ['/noticia.php'],
     ['/', '/columnistas.php', '/comentarios.php', '/contacto.php', '/humor.php', '/index.php', '/necrologicas.php', '/noticias.php', '/quienes_somos.php', '/videos.php']),
    ('uy_el_acontecer',
     ['/deporte/noche-gala-futbol-durazno-premios-2026/', '/politica/lorena-roqueta-representacion-trabajadores-bps-pit-cnt/', '/politica/valeria-ripoll-somos-durazno-orsi-no-da-la-talla/', '/sociedad/feria-franca-durazno-fin-de-ano-reyes-2027/', '/sociedad/molino-caorsi-durazno-proteccion-arboles-nativos-uni3/'],
     ['/', '/author/aarrua/', '/author/ea-editorial/', '/aviso-legal/', '/cultura/', '/farmacia-de-turno-durazno/', '/mas-leido/', '/politica-de-cookies/', '/politica/page/2/', '/politica/page/4/', '/rio/', '/sociedad/page/2/', '/sociedad/page/45/']),
    ('uy_florida_noticias',
     ['/12-emprendedores-de-florida-recibieron-equipamiento-a-traves-del-programa-de-inversion-productiva/', '/este-jueves-31-no-se-cobrara-estacionamiento-tarifado/', '/hay-un-nuevo-llamado-para-cubrir-tres-cargos-de-guardavidas/', '/la-intendencia-inauguro-nuevas-obras-de-pavimentacion-en-florida/', '/siete-allanamientos-en-florida-incautaron-droga-y-dos-jovenes-fueron-condenados/'],
     ['/', '/blog/', '/blog/page/2/', '/blog/page/3/', '/blog/page/4/', '/blog/page/966/', '/category/cultura/', '/category/deportes/', '/category/deportes/futbol/', '/category/empresariales/', '/category/policiales/', '/category/politica/', '/category/politica/departamental/']),
    ('uy_fm_gente',
     ['/noticias/alumnos-curso-asistente-servicios-aeroportuarios-84632.html', '/noticias/deportivo-maldonado-vuelve-estar-entre-85431.html', '/noticias/inauguraron-nuevo-parque-pista-patinaje-85459.html', '/noticias/maldonado-integra-programa-ofrece-creditos-84623.html', '/noticias/punta-shopping-prepara-festival-chivito-84574.html'],
     ['/', '/banner/click/1', '/banner/click/5', '/entrevistas', '/multimedia/galerias', '/noticias/deportes', '/noticias/espectaculo', '/noticias/interes-general/16', '/noticias/interes-general/2', '/noticias/interes-general/23', '/noticias/medioambiente', '/noticias/sindical', '/online']),
    ('uy_inforocha',
     ['/2026/12/07/policia-comunitaria-participo-de-jornada-sobre-discapacidad-comunidad-y-cultura-sorda/', '/2026/12/15/la-comision-interdepartamental-de-genero-realizo-su-ultima-sesion-ordinaria-del-ano-en-maldonado/', '/2026/12/18/rocha-recuerda-que-rige-la-prohibicion-total-de-pirotecnia-sonora-y-advierte-sobre-fuertes-multas/', '/2026/12/23/la-paloma-inaugura-este-miercoles-las-obras-de-su-nuevo-ingreso-vial/', '/2026/12/27/policia-comunitaria-mantuvo-una-reunion-con-comerciantes-de-la-paloma/'],
     ['/', '/2023/', '/2026/01/', '/2026/04/', '/2026/07/', '/2026/10/', '/actualidad/', '/category/actualidad/page/231/', '/category/actualidad/page/5/', '/category/culturales/', '/category/educacion/', '/category/policiales/', '/category/policiales/page/4/']),
    ('uy_radio_montecarlo',
     ['/2026/11/27/nacionales/taiwan-critico-la-cautela-de-uruguay-para-crear-una-camara-comercial-y-advirtio-que-esa-postura-perjudica-sus-intereses/', '/2026/12/29/nacionales/la-construccion-redujo-de-13-a-4-el-numero-de-accidentes-fatales-este-2026/', '/2026/12/29/nacionales/pablo-abdala-realizo-un-nuevo-pedido-de-informes-a-cancilleria-sobre-una-solicitud-presentada-ante-la-oea-para-habilitar-el-voto-en-el-exterior/', '/2026/12/30/nacionales/alejo-umpierrez-no-recibio-ninguna-comunicacion-oficial-respecto-a-la-decision-de-detener-la-construccion-del-aeropuerto-internacional-de-rocha/', '/2026/12/30/nacionales/dos-personas-murieron-como-consecuencia-de-distintos-episodios-ocurridos-durante-el-temporal-que-afecto-a-salto/'],
     ['/', '/2026/12/30/nacionales/', '/a-sus-ordenes/', '/agro/', '/ciencia-y-tecnologia/', '/deportes/', '/empresas/', '/espectaculos/', '/internacionales/', '/nacionales/', '/podcast/', '/programacion/', '/programacion/domingo/']),
])
def test_the_rule_admits_the_articles_and_no_other_link(outlet_id, articles, others):
    assert [p for p in articles if _decide(outlet_id, p) != "QUALIFIED"] == []
    assert [p for p in others if _decide(outlet_id, p) == "QUALIFIED"] == []
