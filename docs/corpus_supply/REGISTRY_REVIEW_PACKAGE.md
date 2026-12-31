# Registry review package

**Status: GENERATED — a recommendation for human review. It registers nothing.** Produced by
`python -m coprepan.registry_review` from `config/outlet_registry.json`
(SHA-256 `18357a26d8d46a5ea3bd3dc2138c34d8bfed5ee2f4dab20eec93fd0e2fdc54e4`); a test fails if this page and the registry drift apart.
What the reviewer decides: [`INDEX.md`](INDEX.md) §16–§17. Full data per outlet and channel:
[`config/registry_review/outlet_review_package.json`](../../config/registry_review/outlet_review_package.json).

## Summary

| Quantity | Value |
|---|---|
| outlets / channels | 257 / 703 |
| ids that change under the proposed convention | 39 |
| cases that need a judgement | 1 |
| action `CHECK_CHANNEL_ATTRIBUTION` | 5 |
| action `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | 247 |
| action `FIND_CHANNELS_OR_LEAVE_UNREGISTERED` | 5 |

Id convention proposed: `{country_id}_{ASCII slug of the display name, words separated by '_'}`.

## Warnings

| Warning | Outlets |
|---|---|
| `channels_of_unknown_type` | 5 |
| `channels_on_hosts_that_are_not_the_outlet` | 4 |
| `channels_on_the_origin_of_another_outlet` | 1 |
| `display_name_shared_across_countries` | 29 |
| `id_spelling_differs_from_the_convention` | 39 |
| `legacy_code_is_not_ascii` | 6 |
| `no_channel` | 5 |
| `no_channel_was_active_in_legacy` | 222 |
| `origin_is_plain_http` | 1 |

## Cases that need a judgement

| Case | Outlets | Question |
|---|---|---|
| `channels_on_the_origin_of_another_outlet` | `pr_el_nuevo_dia`, `pr_primera_hora` | Are these one publisher's outlets sharing infrastructure, or were the channels attributed to the wrong outlet? |

## Legacy name → recommended id

| Legacy | Imported id | Recommended id | Changed |
|---|---|---|---|
| `ARG/clarin` | `ar_clarin` | `ar_clarin` |  |
| `ARG/la_nacion` | `ar_la_nacion` | `ar_la_nacion` |  |
| `ARG/pagina12` | `ar_pagina12` | `ar_pagina_12` | yes |
| `BOL/el_deber` | `bo_el_deber` | `bo_el_deber` |  |
| `BOL/eldiario` | `bo_eldiario` | `bo_el_diario` | yes |
| `BOL/la_razon` | `bo_la_razon` | `bo_la_razon` |  |
| `BOL/lostiempos` | `bo_lostiempos` | `bo_los_tiempos` | yes |
| `BOL/pagina_siete` | `bo_pagina_siete` | `bo_pagina_siete` |  |
| `CHL/biobiochile` | `cl_biobiochile` | `cl_biobiochile` |  |
| `CHL/el_mercurio` | `cl_el_mercurio` | `cl_el_mercurio` |  |
| `CHL/la_tercera` | `cl_la_tercera` | `cl_la_tercera` |  |
| `COL/el_espectador` | `co_el_espectador` | `co_el_espectador` |  |
| `COL/el_tiempo` | `co_el_tiempo` | `co_el_tiempo` |  |
| `COL/elcolombiano` | `co_elcolombiano` | `co_el_colombiano` | yes |
| `COL/elpaís` | `co_elpais` | `co_el_pais` | yes |
| `COL/semana` | `co_semana` | `co_semana` |  |
| `CRI/crhoy` | `cr_crhoy` | `cr_crhoy` |  |
| `CRI/diario_extra` | `cr_diario_extra` | `cr_diario_extra` |  |
| `CRI/la_nacion` | `cr_la_nacion` | `cr_la_nacion` |  |
| `CUB/granma` | `cu_granma` | `cu_granma` |  |
| `CUB/havanatimes` | `cu_havanatimes` | `cu_havana_times` | yes |
| `CUB/juventud_rebelde` | `cu_juventud_rebelde` | `cu_juventud_rebelde` |  |
| `CUB/periódico26` | `cu_periodico26` | `cu_periodico_26` | yes |
| `CUB/trabajadores` | `cu_trabajadores` | `cu_trabajadores` |  |
| `DOM/diario_libre` | `do_diario_libre` | `do_diario_libre` |  |
| `DOM/el_caribe` | `do_el_caribe` | `do_el_caribe` |  |
| `DOM/listin_diario` | `do_listin_diario` | `do_listin_diario` |  |
| `ECU/el_comercio` | `ec_el_comercio` | `ec_el_comercio` |  |
| `ECU/el_universo` | `ec_el_universo` | `ec_el_universo` |  |
| `ECU/primicias` | `ec_primicias` | `ec_primicias` |  |
| `ESP/el_mundo` | `es_el_mundo` | `es_el_mundo` |  |
| `ESP/el_pais` | `es_el_pais` | `es_el_pais` |  |
| `ESP/la_vanguardia` | `es_la_vanguardia` | `es_la_vanguardia` |  |
| `GTM/elperiodico` | `gt_elperiodico` | `gt_elperiodico` |  |
| `GTM/elsiglo` | `gt_elsiglo` | `gt_el_siglo` | yes |
| `GTM/lahora` | `gt_lahora` | `gt_la_hora` | yes |
| `GTM/nuestrodiario` | `gt_nuestrodiario` | `gt_nuestro_diario` | yes |
| `GTM/prensa_libre` | `gt_prensa_libre` | `gt_prensa_libre` |  |
| `GTM/publinews` | `gt_publinews` | `gt_publinews` |  |
| `HND/diariotiempo` | `hn_diariotiempo` | `hn_diario_tiempo` | yes |
| `HND/el_heraldo` | `hn_el_heraldo` | `hn_el_heraldo` |  |
| `HND/hondudiario` | `hn_hondudiario` | `hn_hondudiario` |  |
| `HND/la_prensa` | `hn_la_prensa` | `hn_la_prensa` |  |
| `HND/latribuna` | `hn_latribuna` | `hn_la_tribuna` | yes |
| `HND/proceso_digital` | `hn_proceso_digital` | `hn_proceso_digital` |  |
| `MEX/el_universal` | `mx_el_universal` | `mx_el_universal` |  |
| `MEX/la_jornada` | `mx_la_jornada` | `mx_la_jornada` |  |
| `MEX/milenio` | `mx_milenio` | `mx_milenio` |  |
| `NIC/confidencial` | `ni_confidencial` | `ni_confidencial` |  |
| `NIC/el_19_digital` | `ni_el_19_digital` | `ni_el_19_digital` |  |
| `NIC/la_prensa` | `ni_la_prensa` | `ni_la_prensa` |  |
| `PAN/crítica` | `pa_critica` | `pa_critica` |  |
| `PAN/díaadía` | `pa_diaadia` | `pa_dia_a_dia` | yes |
| `PAN/el_siglo` | `pa_el_siglo` | `pa_el_siglo` |  |
| `PAN/la_prensa` | `pa_la_prensa` | `pa_la_prensa` |  |
| `PAN/laestrelladepanamá` | `pa_laestrelladepanama` | `pa_la_estrella_de_panama` | yes |
| `PAN/metro_libre` | `pa_metro_libre` | `pa_metro_libre` |  |
| `PAN/midiario` | `pa_midiario` | `pa_mi_diario` | yes |
| `PER/diariocorreo` | `pe_diariocorreo` | `pe_diario_correo` | yes |
| `PER/el_comercio` | `pe_el_comercio` | `pe_el_comercio` |  |
| `PER/elperuano` | `pe_elperuano` | `pe_el_peruano` | yes |
| `PER/expreso` | `pe_expreso` | `pe_expreso` |  |
| `PER/la_republica` | `pe_la_republica` | `pe_la_republica` |  |
| `PER/peru21` | `pe_peru21` | `pe_peru21` |  |
| `PRI/el_nuevo_dia` | `pr_el_nuevo_dia` | `pr_el_nuevo_dia` |  |
| `PRI/metro_puerto_rico` | `pr_metro_puerto_rico` | `pr_metro_puerto_rico` |  |
| `PRI/primera_hora` | `pr_primera_hora` | `pr_primera_hora` |  |
| `PRY/abc_color` | `py_abc_color` | `py_abc_color` |  |
| `PRY/la_nacion` | `py_la_nacion` | `py_la_nacion` |  |
| `PRY/ultima_hora` | `py_ultima_hora` | `py_ultima_hora` |  |
| `SLV/diario_el_mundo` | `sv_diario_el_mundo` | `sv_diario_el_mundo` |  |
| `SLV/el_diario_de_hoy` | `sv_el_diario_de_hoy` | `sv_el_diario_de_hoy` |  |
| `SLV/la_prensa_grafica` | `sv_la_prensa_grafica` | `sv_la_prensa_grafica` |  |
| `URY/el_observador` | `uy_el_observador` | `uy_el_observador` |  |
| `URY/el_pais` | `uy_el_pais` | `uy_el_pais` |  |
| `URY/ladiaria` | `uy_ladiaria` | `uy_la_diaria` | yes |
| `URY/larepública` | `uy_larepublica` | `uy_la_republica` | yes |
| `VEN/efecto_cocuyo` | `ve_efecto_cocuyo` | `ve_efecto_cocuyo` |  |
| `VEN/el_nacional` | `ve_el_nacional` | `ve_el_nacional` |  |
| `VEN/eldiario` | `ve_eldiario` | `ve_el_diario` | yes |
| `VEN/eluniversal` | `ve_eluniversal` | `ve_el_universal` | yes |
| `VEN/ultimas_noticias` | `ve_ultimas_noticias` | `ve_ultimas_noticias` |  |

## Outlets

| Recommended id | Name | Origins | Channels | Action | Warnings |
|---|---|---|---|---|---|
| `ar_clarin` | Clarín | https://www.clarin.com | 2 rss, 1 sitemap, 3 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `ar_el_tribuno` | El Tribuno | https://www.eltribuno.com | 2 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ar_infobae` | Infobae | https://www.infobae.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ar_la_nacion` | La Nación | https://www.lanacion.com.ar | 2 rss, 3 sitemap, 3 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `ar_pagina_12` | Página/12 | https://www.pagina12.com.ar | 1 rss, 2 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `ar_perfil` | Perfil | https://www.perfil.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ar_rio_negro` | Río Negro | https://www.rionegro.com.ar | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_brujula_digital` | Brújula Digital | https://brujuladigital.net | 1 rss, 1 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_correo_del_sur` | Correo del Sur | https://correodelsur.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_el_alteno` | El Alteño | https://www.elalteno.com.bo<br>https://elalteno.com.bo | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_el_deber` | El Deber | https://eldeber.com.bo | 1 rss, 5 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `bo_el_dia` | El Día | https://www.eldia.com.bo<br>https://eldia.com.bo | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_el_potosi` | El Potosí | https://elpotosi.net | 1 archive, 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_el_diario` | El Diario | https://www.eldiario.net | none | `FIND_CHANNELS_OR_LEAVE_UNREGISTERED` | `id_spelling_differs_from_the_convention`<br>`no_channel` |
| `bo_erbol` | ERBOL | https://www.erbol.com.bo<br>https://erbol.com.bo | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_la_patria` | La Patria | https://lapatria.bo | 4 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_la_razon` | La Razón | https://www.la-razon.com<br>https://larazon.bo | 4 rss, 2 section_page, 3 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_los_tiempos` | Los Tiempos | https://www.lostiempos.com<br>https://lostiempos.com | 1 rss, 2 section_page, 1 sitemap, 1 unknown | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy`<br>`channels_of_unknown_type` |
| `bo_opinion` | Opinión | https://www.opinion.com.bo | 2 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_pagina_siete` | Página Siete | https://www.paginasiete.bo<br>+ https://paginasiete.bo | 6 rss, 1 sitemap, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_unitel` | Unitel | https://unitel.bo | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_urgente_bo` | Urgente.bo | https://www.urgente.bo | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `bo_vision_360` | Visión 360 | https://www.vision360.bo<br>https://vision360.bo | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_adn_radio` | ADN Radio | https://www.adnradio.cl<br>https://adnradio.cl | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_biobiochile` | BioBioChile | https://www.biobiochile.cl<br>? feeds.feedburner.com | 1 rss, 1 sitemap, 2 sitemap_index | `CHECK_CHANNEL_ATTRIBUTION` | `channels_on_hosts_that_are_not_the_outlet` |
| `cl_ciper` | CIPER | https://www.ciperchile.cl<br>https://ciperchile.cl | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_cooperativa` | Cooperativa | https://www.cooperativa.cl | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_diario_chanarcillo` | Diario Chañarcillo | https://www.chanarcillo.cl<br>https://chanarcillo.cl | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_diario_concepcion` | Diario Concepción | https://www.diarioconcepcion.cl<br>https://diarioconcepcion.cl | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_el_desconcierto` | El Desconcierto | https://eldesconcierto.cl | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_el_mercurio` | El Mercurio | https://www.emol.com | 3 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_el_mostrador` | El Mostrador | https://www.elmostrador.cl | 4 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_el_pinguino` | El Pingüino | https://www.elpinguino.com<br>https://elpinguino.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_el_rancaguino` | El Rancagüino | https://www.elrancaguino.cl<br>https://elrancaguino.cl | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_la_discusion` | La Discusión | https://ladiscusion.cl | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_la_prensa_austral` | La Prensa Austral | https://www.lpa.cl<br>https://lpa.cl | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cl_la_tercera` | La Tercera | https://www.latercera.com | 2 rss, 1 sitemap, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `cl_the_clinic` | The Clinic | https://www.theclinic.cl | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `co_diario_del_huila` | Diario del Huila | https://diariodelhuila.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `co_el_espectador` | El Espectador | https://www.elespectador.com | 1 rss, 5 sitemap, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `co_el_nuevo_siglo` | El Nuevo Siglo | https://www.elnuevosiglo.com.co | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `co_el_tiempo` | El Tiempo | https://www.eltiempo.com | none | `FIND_CHANNELS_OR_LEAVE_UNREGISTERED` | `no_channel` |
| `co_el_colombiano` | El Colombiano | https://www.elcolombiano.com | 1 section_page, 1 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `co_el_pais` | El País | https://www.elpais.com.co | 16 rss, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`legacy_code_is_not_ascii` |
| `co_semana` | Semana | https://www.semana.com | 1 rss, 1 sitemap, 4 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_ameliarueda_com` | AmeliaRueda.com | https://ameliarueda.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_crhoy` | CRHoy | https://www.crhoy.com<br>https://crhoy.com | 1 rss, 1 sitemap, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_delfino_cr` | Delfino.cr | https://delfino.cr | 3 section_page, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_diario_extra` | Diario Extra | https://www.diarioextra.com | 2 rss, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `cr_el_guardian` | El Guardián | https://elguardian.cr | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_el_mundo_cr` | El Mundo CR | https://elmundo.cr | 1 section_page, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `cr_el_observador_cr` | El Observador CR | https://observador.cr | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `cr_guana_noticias` | Guana Noticias | https://guananoticias.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_la_nacion` | La Nación | https://www.nacion.com | 2 rss, 2 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `cr_la_region` | La Región | https://laregion.cr | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_la_republica` | La República | https://www.larepublica.net<br>https://larepublica.net | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_monumental` | Monumental | https://www.monumental.co.cr<br>https://monumental.co.cr | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_noticias_repretel` | Noticias Repretel | https://www.repretel.com<br>https://repretel.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_pz_actual` | PZ Actual | https://pzactual.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_san_carlos_digital` | San Carlos Digital | https://sancarlosdigital.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cr_semanario_universidad` | Semanario Universidad | https://semanariouniversidad.com | 4 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cu_14ymedio` | 14ymedio | https://www.14ymedio.com | 1 rss, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cu_5_de_septiembre` | 5 de Septiembre | https://www.5septiembre.cu<br>https://5septiembre.cu | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cu_cibercuba` | CiberCuba | https://www.cibercuba.com | 3 archive, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cu_cubanet` | CubaNet | https://www.cubanet.org | 1 archive, 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cu_diario_de_cuba` | Diario de Cuba | https://diariodecuba.com | 1 section_page, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cu_giron` | Girón | https://giron.cu | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cu_granma` | Granma | https://www.granma.cu | 1 rss, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cu_havana_times` | Havana Times | https://havanatimesenespanol.org | 4 rss, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `cu_juventud_rebelde` | Juventud Rebelde | https://www.juventudrebelde.cu | 1 rss, 1 section_page, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cu_oncubanews` | OnCubaNews | https://oncubanews.com | 1 rss, 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `cu_periodico_26` | Periódico 26 | http://www.periodico26.cu<br>http://periodico26.cu<br>https://www.periodico26.cu | 1 atom, 2 rss, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`legacy_code_is_not_ascii`<br>`origin_is_plain_http`<br>`no_channel_was_active_in_legacy` |
| `cu_trabajadores` | Trabajadores | https://www.trabajadores.cu<br>+ http://www.trabajadores.cu | 4 rss, 3 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `cu_tribuna_de_la_habana` | Tribuna de La Habana | https://www.tribuna.cu | 1 rss, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `cu_vanguardia` | Vanguardia | https://www.vanguardia.cu | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `do_diario_libre` | Diario Libre | https://www.diariolibre.com | 8 rss, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `do_el_caribe` | El Caribe | https://www.elcaribe.com.do | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `do_el_nacional` | El Nacional | https://elnacional.com.do | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `do_hoy` | Hoy | https://hoy.com.do | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `do_listin_diario` | Listín Diario | https://listindiario.com | 1 rss, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `ec_el_comercio` | El Comercio | https://www.elcomercio.com | 3 rss, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `ec_el_mercurio` | El Mercurio | https://elmercurio.com.ec | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ec_el_universo` | El Universo | https://www.eluniverso.com<br>https://eluniverso.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ec_expreso` | Expreso | https://www.expreso.ec | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ec_la_republica_ec` | La Republica (EC) | https://www.larepublica.ec | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ec_primicias` | Primicias | https://www.primicias.ec | 1 rss, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `es_abc` | ABC | https://www.abc.es | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `es_el_correo` | El Correo | https://www.elcorreo.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `es_el_mundo` | El Mundo | https://www.elmundo.es<br>? e00-elmundo.uecdn.es | 1 rss | `CHECK_CHANNEL_ATTRIBUTION` | `no_channel_was_active_in_legacy`<br>`channels_on_hosts_that_are_not_the_outlet` |
| `es_el_pais` | El País | https://elpais.com<br>? feeds.elpais.com | 1 rss | `CHECK_CHANNEL_ATTRIBUTION` | `channels_on_hosts_that_are_not_the_outlet` |
| `es_eldiario_es` | elDiario.es | https://www.eldiario.es | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `es_la_vanguardia` | La Vanguardia | https://www.lavanguardia.com | 2 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `gt_agencia_ocote` | Agencia Ocote | https://www.agenciaocote.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `gt_concriterio` | ConCriterio | https://concriterio.gt | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `gt_elperiodico` | elPeriódico | https://elperiodico.com.gt | none | `FIND_CHANNELS_OR_LEAVE_UNREGISTERED` | `no_channel` |
| `gt_el_siglo` | El Siglo | https://elsiglo.com.gt<br>+ https://www.elsiglo.com.gt | 4 rss, 1 section_page, 1 sitemap, 3 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `gt_emisoras_unidas` | Emisoras Unidas | https://emisorasunidas.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `gt_la_voz_de_xela` | La Voz de Xela | https://www.lavozdexela.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `gt_la_hora` | La Hora | https://lahora.gt | 3 rss, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `gt_nuestro_diario` | Nuestro Diario | https://www.nuestrodiario.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `gt_prensa_libre` | Prensa Libre | https://www.prensalibre.com | 5 rss, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `gt_publinews` | Publinews | https://www.publinews.gt | 4 rss, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `gt_republica` | República | https://republica.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `gt_stereo_100` | Stereo 100 | https://stereo100.com.gt | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `hn_contracorriente` | Contracorriente | https://contracorriente.red | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `hn_criterio_hn` | Criterio.hn | https://criterio.hn | 1 rss, 1 section_page, 1 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `hn_diario_tiempo` | Diario Tiempo | https://tiempo.hn | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `hn_el_heraldo` | El Heraldo | https://www.elheraldo.hn | 1 section_page, 2 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `hn_expediente_publico` | Expediente Público | https://www.expedientepublico.org | 1 rss, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `hn_hch_television_digital` | HCH Televisión Digital | https://hch.tv | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `hn_hondudiario` | Hondudiario | https://www.hondudiario.com | 5 rss, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `hn_la_prensa` | La Prensa | https://www.laprensa.hn | 1 section_page, 2 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `hn_la_tribuna` | La Tribuna | https://www.latribuna.hn | none | `FIND_CHANNELS_OR_LEAVE_UNREGISTERED` | `id_spelling_differs_from_the_convention`<br>`no_channel` |
| `hn_proceso_digital` | Proceso Digital | https://proceso.hn | 4 rss, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `hn_radio_hrn` | Radio HRN | https://www.radiohrn.hn | 1 rss, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `hn_radio_progreso` | Radio Progreso | https://radioprogresohn.net<br>https://www.radioprogresohn.net | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `hn_reporteros_de_investigacion` | Reporteros de Investigación | https://reporterosdeinvestigacion.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `hn_tu_nota` | Tu Nota | https://www.tunota.com<br>https://tunota.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `mx_am` | AM | https://www.am.com.mx<br>https://am.com.mx | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_amapola` | Amapola | https://amapolaperiodismo.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_animal_politico` | Animal Politico | https://www.animalpolitico.com<br>https://animalpolitico.com<br>+ http://www.animalpolitico.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_aristegui_noticias` | Aristegui Noticias | https://www.aristeguinoticias.com<br>https://aristeguinoticias.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_chiapas_paralelo` | Chiapas Paralelo | https://www.chiapasparalelo.com | 3 section_page, 1 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_diario_de_yucatan` | Diario de Yucatán | https://www.yucatan.com.mx<br>https://yucatan.com.mx | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_el_debate` | El Debate | https://www.debate.com.mx<br>https://debate.com.mx | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_el_diario_de_juarez` | El Diario de Juárez | https://eldiariodejuarez.mx | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_el_financiero` | El Financiero | https://www.elfinanciero.com.mx<br>https://elfinanciero.com.mx | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_el_imparcial` | El Imparcial | https://www.elimparcial.com<br>https://elimparcial.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_el_siglo_de_torreon` | El Siglo de Torreon | https://www.elsiglodetorreon.com.mx | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_el_sol_de_mexico` | El Sol de México | https://oem.com.mx | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_el_universal` | El Universal | https://www.eluniversal.com.mx | 5 rss, 15 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `mx_excelsior` | Excélsior | https://www.excelsior.com.mx<br>https://excelsior.com.mx | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_imagen_del_golfo` | Imagen del Golfo | https://imagendelgolfo.mx | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_la_jornada` | La Jornada | https://www.jornada.com.mx | 2 atom, 3 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_milenio` | Milenio | https://www.milenio.com | 1 rss, 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_noroeste` | Noroeste | https://www.noroeste.com.mx | 3 rss, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_nvi_noticias` | NVI Noticias | https://www.nvinoticias.com<br>https://nvinoticias.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_perimetral` | Perimetral | https://perimetral.net | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_por_esto` | Por Esto! | https://www.poresto.com<br>https://poresto.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_pulso_diario_de_san_luis` | Pulso Diario de San Luis | https://pulsoslp.com.mx<br>https://www.pulsoslp.com.mx | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_riodoce` | Ríodoce | https://riodoce.mx | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_vanguardia` | Vanguardia | https://vanguardia.com.mx | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_zeta` | ZETA | https://zetatijuana.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `mx_zonadocs` | ZonaDocs | https://www.zonadocs.mx | 1 archive, 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_100_noticias` | 100% Noticias | https://100noticias.tv | 1 archive, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_agenda_propia_nicaragua` | Agenda Propia Nicaragua | https://agendapropianicaragua.press | 1 rss, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_articulo_66` | Artículo 66 | https://www.articulo66.com | 1 archive, 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `ni_diario_barricada` | Diario Barricada | https://diariobarricada.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `ni_canal_4` | Canal 4 | https://www.canal4.com.ni | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_confidencial` | Confidencial | https://www.confidencial.digital<br>https://confidencial.digital | 3 rss, 1 sitemap, 1 sitemap_index, 1 unknown | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy`<br>`channels_of_unknown_type` |
| `ni_dario_medios_internacional` | Darío Medios Internacional | https://dariomedios.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_despacho_505` | Despacho 505 | https://despacho505.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_divergentes` | Divergentes | https://www.divergentes.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_el_19_digital` | El 19 Digital | https://www.el19digital.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_la_lupa_feminista` | La Lupa Feminista | https://lalupafeminista.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_la_mesa_redonda` | La Mesa Redonda | https://www.lamesaredonda.net<br>https://lamesaredonda.net | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_la_prensa` | La Prensa | https://www.laprensa.com.ni<br>https://www.laprensani.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_mosaico_csi` | Mosaico CSI | https://mosaicocsi.com | 4 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_nicaragua_actual` | Nicaragua Actual | https://nicaraguaactual.tv | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_nicaragua_investiga` | Nicaragua Investiga | https://nicaraguainvestiga.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_noticias_de_bluefields` | Noticias de Bluefields | https://noticiasbluefields.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `ni_la_nueva_radio_ya` | La Nueva Radio YA | https://nuevaya.com.ni | 5 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `ni_onda_local` | Onda Local | https://ondalocalni.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_radio_nicaragua` | Radio Nicaragua | https://radionicaragua.com.ni | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_radio_vos` | Radio Vos | https://laradiovos.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ni_viva_nicaragua_canal_13` | Viva Nicaragua (Canal 13) | https://www.vivanicaragua.com.ni | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `ni_vos_tv` | VOS TV | https://vostv.com.ni | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pa_critica` | CRÍTICA | https://www.critica.com.pa | 1 rss, 2 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `legacy_code_is_not_ascii` |
| `pa_dia_a_dia` | Día a Día | https://www.diaadia.com.pa | 1 rss, 1 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`legacy_code_is_not_ascii`<br>`no_channel_was_active_in_legacy` |
| `pa_el_siglo` | El Siglo | https://elsiglo.com.pa | 2 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pa_la_prensa` | La Prensa | https://www.prensa.com | 1 section_page, 3 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `pa_la_estrella_de_panama` | La Estrella de Panamá | https://www.laestrella.com.pa | 2 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`legacy_code_is_not_ascii`<br>`no_channel_was_active_in_legacy` |
| `pa_metro_libre` | Metro Libre | https://www.metrolibre.com | 2 sitemap, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pa_mi_diario` | Mi Diario | https://www.midiario.com | 2 sitemap, 1 unknown | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`channels_of_unknown_type` |
| `pa_panama_24_horas` | Panama 24 Horas | https://www.panama24horas.com.pa | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pa_panama_america` | Panama America | https://www.panamaamerica.com.pa | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_diario_los_andes` | Diario Los Andes | https://losandes.com.pe | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_diario_sin_fronteras` | Diario Sin Fronteras | https://diariosinfronteras.com.pe | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_diario_uno` | Diario UNO | https://diariouno.pe | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_diario_correo` | Diario Correo | https://diariocorreo.pe | 9 rss, 9 sitemap, 1 sitemap_index, 1 unknown | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`channels_of_unknown_type` |
| `pe_el_buho` | El Buho | https://elbuho.pe | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_el_comercio` | El Comercio | https://elcomercio.pe | 1 section_page, 1 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_el_tiempo_piura` | El Tiempo (Piura) | https://eltiempo.pe | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_el_peruano` | El Peruano | https://elperuano.pe | 1 section_page, 23 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `pe_expreso` | Expreso | https://www.expreso.com.pe | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_huanca_york_times` | Huanca York Times | https://hytimes.pe | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_la_republica` | La República | https://larepublica.pe | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_peru21` | Perú21 | https://peru21.pe | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pe_diario_pro_contra` | Diario Pro & Contra | https://proycontra.com.pe | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `pe_rpp_noticias` | RPP Noticias | https://rpp.pe | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `pr_claridad` | Claridad | https://claridadpuertorico.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pr_el_nuevo_dia` | El Nuevo Día | https://www.elnuevodia.com | 3 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pr_es_noticia_pr` | Es Noticia PR | https://esnoticiapr.com | 2 section_page, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `pr_la_semana` | La Semana | https://lasemanapr.com<br>https://www.lasemanapr.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pr_metro_puerto_rico` | Metro Puerto Rico | https://www.metro.pr | 4 rss, 1 section_page, 1 sitemap, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pr_noticel` | NotiCel | https://noticel.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pr_primera_hora` | Primera Hora | https://www.primerahora.com | 3 sitemap_index | `CHECK_CHANNEL_ATTRIBUTION` | `no_channel_was_active_in_legacy`<br>`channels_on_the_origin_of_another_outlet` |
| `pr_radio_isla` | Radio Isla | https://radioisla.tv | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pr_semanario_vision` | Semanario Visión | https://periodicovision.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pr_sin_comillas` | Sin Comillas | https://sincomillas.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pr_todas` | Todas | https://todaspr.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `pr_wapa_noticentro` | WAPA (Noticentro) | https://wapa.tv | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `py_abc_color` | ABC Color | https://www.abc.com.py<br>? api.diarioabc.com.py | 8 rss, 10 sitemap, 2 sitemap_index | `CHECK_CHANNEL_ATTRIBUTION` | `channels_on_hosts_that_are_not_the_outlet` |
| `py_adn_digital` | ADN Digital | https://www.adndigital.com.py | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `py_la_nacion` | La Nación | https://www.lanacion.com.py | 1 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `py_noticias_cde` | Noticias CDE | https://noticiascde.com.py | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `py_ultima_hora` | Última Hora | https://www.ultimahora.com | 1 section_page, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_alharaca` | Alharaca | https://www.alharaca.sv | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_contrapunto` | ContraPunto | https://www.contrapunto.com.sv<br>https://contrapunto.com.sv | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_diario_co_latino` | Diario Co Latino | https://www.diariocolatino.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_diario_el_mundo` | Diario El Mundo | https://diario.elmundo.sv | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_diario_el_salvador` | Diario El Salvador | https://diarioelsalvador.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_diario_la_huella` | Diario La Huella | https://diariolahuella.com | 1 rss, 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_diario_la_pagina` | Diario La Página | https://lapagina.com.sv | 1 archive, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_el_diario_de_hoy` | El Diario de Hoy | https://www.elsalvador.com | 3 rss, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `sv_el_faro` | El Faro | https://elfaro.net | 1 archive, 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_focos` | FOCOS | https://focostv.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_gatoencerrado` | GatoEncerrado | https://gatoencerrado.news | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_la_prensa_grafica` | La Prensa Gráfica | https://www.laprensagrafica.com | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_periodico_el_pais_santa_ana` | Periódico El País (Santa Ana) | https://elpais.com.sv | 1 rss, 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_revista_factum` | Revista Factum | https://www.revistafactum.com | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_tcs_ahora` | TCS Ahora | https://www.tcsahora.com<br>https://tcsahora.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_univo_news` | UNIVO News | https://univonews.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `sv_radio_ysuca` | Radio YSUCA | https://ysuca.org.sv | 1 rss, 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `uy_agesor` | AGESOR | https://agesor.com.uy<br>https://www.agesor.com.uy | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_caras_y_caretas` | Caras y Caretas | https://www.carasycaretas.com.uy | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_correo_de_punta_del_este` | Correo de Punta del Este | https://correopuntadeleste.com | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_diario_atlas` | Diario Atlas | https://atlasdiario.com.uy | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_diario_cambio` | Diario Cambio | https://diariocambio.com.uy | 5 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_diario_cronicas_mercedes` | Diario Crónicas (Mercedes) | https://www.diariocronicas.com.uy<br>https://diariocronicas.com.uy | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_diario_la_noticia` | Diario La Noticia | https://diariolanoticia.com.uy | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_diario_norte` | Diario Norte | https://diarionorte.com.uy | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_el_acontecer` | El Acontecer | https://elacontecer.com.uy | 4 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_el_observador` | El Observador | https://www.elobservador.com.uy | 1 section_page, 3 sitemap, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_el_pais` | El País | https://www.elpais.com.uy | 1 rss, 2 sitemap_index, 3 unknown | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy`<br>`channels_of_unknown_type` |
| `uy_el_pueblo_salto` | El Pueblo (Salto) | https://elpueblodigital.uy | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_el_telegrafo_paysandu` | El Telégrafo (Paysandú) | https://www.eltelegrafo.com | 3 archive, 1 section_page, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `uy_florida_noticias` | Florida Noticias | https://floridanoticias.com.uy | 1 archive, 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_fm_gente` | FM Gente | https://www.fmgente.com.uy | 2 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_hoy_canelones` | Hoy Canelones | https://hoycanelones.com.uy | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_inforocha` | InfoRocha | https://inforocha.uy | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_la_prensa` | La Prensa | https://laprensa.com.uy<br>https://www.laprensa.com.uy | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_la_diaria` | La diaria | https://ladiaria.com.uy | 1 rss, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `uy_la_republica` | La República | https://www.lr21.com.uy | none | `FIND_CHANNELS_OR_LEAVE_UNREGISTERED` | `id_spelling_differs_from_the_convention`<br>`legacy_code_is_not_ascii`<br>`no_channel` |
| `uy_montevideo_portal` | Montevideo Portal | https://www.montevideo.com.uy | 2 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_radio_montecarlo` | Radio Montecarlo | https://www.radiomontecarlo.com.uy | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_subrayado` | Subrayado | https://www.subrayado.com.uy<br>https://subrayado.com.uy | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `uy_telemundo_teledoce` | Telemundo (Teledoce) | https://www.teledoce.com | 3 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `uy_telenoche` | Telenoche | https://www.telenoche.com.uy<br>https://telenoche.com.uy | 1 section_page | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ve_analitica` | Analitica | https://www.analitica.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ve_correo_del_caroni` | Correo del Caroni | https://correodelcaroni.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ve_efecto_cocuyo` | Efecto Cocuyo | https://efectococuyo.com | 4 rss, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `ve_el_impulso` | El Impulso | https://www.elimpulso.com | 1 rss | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `no_channel_was_active_in_legacy` |
| `ve_el_nacional` | El Nacional | https://www.elnacional.com | 3 rss, 2 sitemap, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |
| `ve_el_diario` | El Diario | https://eldiario.com | 17 rss, 1 sitemap, 2 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention` |
| `ve_el_universal` | El Universal | https://www.eluniversal.com | 1 sitemap | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` | `id_spelling_differs_from_the_convention`<br>`no_channel_was_active_in_legacy` |
| `ve_ultimas_noticias` | Últimas Noticias | https://ultimasnoticias.com.ve | 4 rss, 1 sitemap_index | `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES` |  |

`+` an origin seen on the outlet's own channels that is not yet a registered origin; `?` a host of a
channel that is not the outlet's. Unknown for every outlet: `outlet_type`, `outlet_group`, `city`, `region`, `scope`, `access_model`, `medium`, `timezone`, `same_outlet_basis`; URL rules are placeholders.
