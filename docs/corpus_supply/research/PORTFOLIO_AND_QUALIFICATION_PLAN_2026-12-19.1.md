# Source discovery portfolio and qualification program 2026-12-19.1

**Generated** by `scripts/build_discovery_portfolio.py`; do not edit. Status: **RESEARCH_ONLY, NOT_REGISTERED, NOT_ACTIVATED, NOT_LIVE_VALIDATED**. A reading aid over `config/source_discovery/portfolio/`; the JSON files are the records. Nothing here is a registration, an authorization or a measurement of an outlet. Source of the entries: the research files pinned in `config/source_discovery/portfolio/inputs.json` (`docs/corpus_supply/research/`), whose routes are hypotheses taken from passive research. `scope` is the regional orientation (regional, national, not_established): a filterable attribute, not a stratum and not a priority factor; `special profile` lists the other editorial particularities.

## 1. Reconciliation with the repository

39 checks in four groups. Mismatches: none; drift (a pinned evidence file legitimately changed since the research baseline): ['R02', 'R03', 'R06', 'R07', 'R23']; attention: none. Only a mismatch fails the build. FROZEN_BASELINE checks compare a research file's claims with the repository evidence pinned at its baseline; FILE_INTERNAL checks compare each research file with its own declared summary; INVARIANT checks are always true; OBSERVED_NOW lines record what the repository says today.

| id | group | claim | expected | observed | result |
|---|---|---|---|---|---|
| I1:research_records | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: declared 'research_records' equals the records it carries | 102 | 102 | PASS |
| I1:new_outlet_hypotheses | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: declared 'new_outlet_hypotheses' equals the records it carries | 30 | 30 | PASS |
| I1:distinct_countries | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: declared 'distinct_countries' equals the records it carries | 20 | 20 | PASS |
| I1:by_disposition | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: declared 'by_disposition' equals the records it carries | {'rediscovery': 37, 'route_expansion': 19, 'new_outlet': 30, 'scientific_review': 4, 'hold_review': 9, 'defer': 3} | ... | PASS |
| I1:by_priority | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: declared 'by_priority' equals the records it carries | {'P1': 53, 'P2': 24, 'P0': 25} | {'P0': 25, 'P1': 53, 'P2': 24} | PASS |
| I1:route_objects_by_confidence | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: declared 'route_objects_by_confidence' equals the records it carries | {'publisher_indexed': 164, 'registry_only': 31, 'third_party_evidenced': 8} | ... | PASS |
| I1:distinct_exact_route_urls | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: declared 'distinct_exact_route_urls' equals the records it carries | 203 | 203 | PASS |
| I1:candidates_with_route_objects | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: declared 'candidates_with_route_objects' equals the records it carries | 99 | 99 | PASS |
| I1:previously_known_hypotheses_in_research_records | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: declared 'previously_known_hypotheses_in_research_records' equals the records it carries | 70 | 70 | PASS |
| I1:known_status | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: known_status of each record equals its baseline hypothesis in the same file | [] | [] | PASS |
| I1:new_names | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: no 'new' source has the name of a known hypothesis of its own country | [] | [] | PASS |
| R01 | FROZEN_BASELINE | known hypotheses of the file | 145 | 145 | PASS |
| R02 | FROZEN_BASELINE | registry outlets at the baseline | 126 | 137 | DRIFT |
| R03 | FROZEN_BASELINE | registered registry outlets at the baseline | 114 | 128 | DRIFT |
| R04 | FROZEN_BASELINE | the dispositions file has one entry per known hypothesis | ['ar_clarin', 'ar_el_tribuno', 'ar_infobae', 'ar_la_nacion', 'ar_pagina12', 'ar_perfil', 'ar_rio_negro', 'bo_brujula_digital', 'bo_correo_del_sur', 'bo_el_deber', 'bo_eldiario', 'bo_la_razon', 'bo_lostiempos', 'bo_opinion', 'bo_pagina_siete', 'cl_biobiochile', 'cl_cooperativa', 'cl_el_mercurio', 'cl_la_discusion', 'cl_la_tercera', 'cl_the_clinic', 'co_diario_del_huila', 'co_el_espectador', 'co_el_nuevo_siglo', 'co_el_tiempo', 'co_elcolombiano', 'co_elpais', 'co_la_silla_vacia', 'co_semana', 'cr_crhoy', 'cr_delfino_cr', 'cr_diario_extra', 'cr_el_observador', 'cr_la_nacion', 'cr_semanario_universidad', 'cu_14ymedio', 'cu_5_de_septiembre', 'cu_cubanet', 'cu_diario_de_cuba', 'cu_granma', 'cu_havanatimes', 'cu_juventud_rebelde', 'cu_periodico26', 'cu_trabajadores', 'do_acento', 'do_diario_libre', 'do_el_caribe', 'do_el_nacional', 'do_hoy', 'do_listin_diario', 'ec_el_comercio', 'ec_el_mercurio', 'ec_el_universo', 'ec_expreso', 'ec_la_republica_ec', 'ec_primicias', 'es_abc', 'es_el_correo', 'es_el_mundo', 'es_el_pais', 'es_eldiario_es', 'es_la_vanguardia', 'gt_elperiodico', 'gt_elsiglo', 'gt_emisoras_unidas', 'gt_lahora', 'gt_nuestrodiario', 'gt_plaza_publica', 'gt_prensa_comunitaria', 'gt_prensa_libre', 'gt_publinews', 'hn_contracorriente', 'hn_criterio', 'hn_diariotiempo', 'hn_el_heraldo', 'hn_hondudiario', 'hn_la_prensa', 'hn_latribuna', 'hn_proceso_digital', 'hn_radio_progreso', 'mx_animal_politico', 'mx_el_siglo_de_torreon', 'mx_el_sol_de_mexico', 'mx_el_universal', 'mx_expansion', 'mx_la_jornada', 'mx_milenio', 'ni_articulo66', 'ni_confidencial', 'ni_despacho_505', 'ni_el_19_digital', 'ni_la_prensa', 'ni_nicaragua_investiga', 'pa_critica', 'pa_diaadia', 'pa_el_siglo', 'pa_la_prensa', 'pa_laestrelladepanama', 'pa_metro_libre', 'pa_midiario', 'pa_panama_24_horas', 'pa_panama_america', 'pa_tvn_noticias', 'pe_diario_los_andes', 'pe_diario_uno', 'pe_diariocorreo', 'pe_el_buho', 'pe_el_comercio', 'pe_elperuano', 'pe_expreso', 'pe_la_republica', 'pe_peru21', 'pr_centro_de_periodismo_investigativo_cpi', 'pr_el_nuevo_dia', 'pr_el_vocero', 'pr_metro_puerto_rico', 'pr_noticel', 'pr_primera_hora', 'py_abc_color', 'py_adn_digital', 'py_diario_hoy', 'py_la_nacion', 'py_noticias_cde', 'py_ultima_hora', 'sv_diario_co_latino', 'sv_diario_el_mundo', 'sv_diario_el_salvador', 'sv_el_diario_de_hoy', 'sv_el_faro', 'sv_la_prensa_grafica', 'uy_busqueda', 'uy_el_observador', 'uy_el_pais', 'uy_el_telegrafo', 'uy_ladiaria', 'uy_larepublica', 'uy_montevideo_portal', 've_analitica', 've_correo_del_caroni', 've_efecto_cocuyo', 've_el_impulso', 've_el_nacional', 've_eldiario', 've_eluniversal', 've_ultimas_noticias'] | (145 items) | PASS |
| R05 | FROZEN_BASELINE | baseline disposition of each hypothesis equals the dispositions file | [] | [] | PASS |
| R06 | FROZEN_BASELINE | baseline registration state equals the registry | [] | (7 items) | DRIFT |
| R07 | FROZEN_BASELINE | hypotheses not in the registry | 19 | 15 | DRIFT |
| R08 | FROZEN_BASELINE | outlets in the IN5 plan | 77 | 77 | PASS |
| R09 | FROZEN_BASELINE | in_wave_plan equals membership in the IN5 plan | [] | [] | PASS |
| R10 | FROZEN_BASELINE | registered hypotheses absent from the IN5 plan (absence in that plan only; earlier plans are not examined) | 37 | 37 | PASS |
| R11 | FROZEN_BASELINE | stock: counted BODY words | 15397848 | 15397848 | PASS |
| R12 | FROZEN_BASELINE | stock: documents | 29634 | 29634 | PASS |
| R13 | FROZEN_BASELINE | stock: outlets with words | 72 | 72 | PASS |
| R14 | FROZEN_BASELINE | stock: months | {'2026-10': 2499248, '2026-11': 3618198, '2026-12': 9280402} | ... | PASS |
| R15 | FROZEN_BASELINE | per-outlet counted BODY words equal the stock result | [] | [] | PASS |
| R16 | FROZEN_BASELINE | scientific holds of the baseline equal config/monitoring/source_holds.json | ['co_el_nuevo_siglo', 'cr_la_nacion'] | ['co_el_nuevo_siglo', 'cr_la_nacion'] | PASS |
| R17 | FROZEN_BASELINE | October access-hold flags equal the hold list of the readiness file, and each held outlet's origin host is a held origin or carries a held URL | [] | [] | PASS |
| R18 | FROZEN_BASELINE | outlets with an October access hold | 17 | 17 | PASS |
| R23 | FROZEN_BASELINE | registry_url_match of each route equals presence of the url in a registry channel | [] | (34 items) | DRIFT |
| R24 | FROZEN_BASELINE | no 'new' source shares an origin host with a known hypothesis or registry outlet | [] | [] | PASS |
| V01 | INVARIANT | no research record is authorized for requests | 0 | 0 | PASS |
| V02 | INVARIANT | no route is authorized for requests | 0 | 0 | PASS |
| D01 | OBSERVED_NOW | registry outlets now | - | 137 | OBSERVED |
| D02 | OBSERVED_NOW | registered registry outlets now | - | 128 | OBSERVED |
| D03 | OBSERVED_NOW | outlets in the IN5 plan now | - | 77 | OBSERVED |
| D04 | OBSERVED_NOW | stock now: counted BODY words / documents / outlets with words | - | [15397848, 29634, 72] | OBSERVED |
| D05 | OBSERVED_NOW | scientific holds now | - | 2 | OBSERVED |
| D06 | OBSERVED_NOW | a research record without an outlet id now shares its origin host with a registry outlet (reclassify it) | [] | [] | PASS |

Changes since the research baseline (information, not errors): registration_changed 7; plan_membership_changed 0; scientific_hold_changed 0; registry_outlets_unknown_to_the_research 7. The lists are in the inventory JSON.

## 2. Counts

- research records 102: ACCESS_HOLD 9, CHANNEL_ADDITION 19, NEW_SOURCE 32, REDISCOVERY 38, SCIENTIFIC_PROBLEM 4
- qualification state: ACCESS_HOLD_OCTOBER 5, ACCESS_HOLD_WAVE 3, DEFERRED 3, HYPOTHESIS_NOT_IN_REGISTRY 16, NEW_UNREGISTERED 30, POLICY_LIMIT_UNRESOLVED 1, PRODUCTIVE_IN_STOCK 17, PROPOSED_IDENTITY_OR_CHANNEL_OPEN 5, REGISTERED_NOT_YET_YIELDING 18, SCIENTIFIC_HOLD_ACTIVE 1, SCIENTIFIC_USABILITY_OPEN 3
- decision: ADD_ROUTES_CONCENTRATION_LIMITED 4, ADD_ROUTES_TO_PRODUCTIVE_OUTLET 15, DEFERRED_NO_ACQUISITION 3, HOLD_RESPECTED_NO_PROBE 9, PROPOSE_REGISTRATION_THEN_QUALIFY 46, QUALIFY_CHANNELS_OF_REGISTERED_OUTLET 16, RESOLVE_IDENTITY_THEN_QUALIFY 5, SCIENTIFIC_REVIEW_ON_EXISTING_BYTES 4
- known hypotheses 145: ACCESS_HOLD 21, CLOSED_UNSUITABLE 2, HYPOTHESIS_NO_EVIDENCED_CHANNEL 17, LEGAL_HOLD 1, NO_ORIGIN 2, PRODUCTIVE_WITH_SCIENTIFIC_USABILITY_PROBLEM 9, PROPOSED_OPEN 9, QUALIFIED_PRODUCTIVE 59, REGISTERED_IN_PLAN_NO_ITEMS 3, REGISTERED_NOT_IN_LAST_PLAN 20, SCIENTIFIC_HOLD 2
- routes 203 in 192 distinct url forms: ARCHIVE_CANDIDATE_Q4 10, BLOCKED_BY_ACCESS_HOLD 10, CHANNEL_QUALIFICATION_CANDIDATE 7, CONFIRM_FIRST_PARTY_ROUTE_FIRST 8, DEFERRED 3, EVIDENCE_ONLY 2, EXISTING_REGISTERED_CHANNEL 22, LISTING_RULE_CANDIDATE 124, NOT_USEFUL_UNTIL_SCIENTIFIC_REQUALIFICATION 7, SELECTIVE_SECONDARY_ROUTE 10

## 3. Countries, weakest first

| # | country | class | BODY words | attainment | Oct+Nov share | top outlet (share %) | records | new | tranches |
|---|---|---|---|---|---|---|---|---|---|
| 1 | cr | A | 0 | 0.0% | - | - (-) | 9 | 3 | E0:1, H:1, Q1:4, Q2:3 |
| 2 | uy | A | 178,244 | 8.9% | 27.7% | uy_montevideo_portal (98) | 9 | 2 | E0:2, H:1, Q1:2, Q2:3, X:1 |
| 3 | ni | A | 248,934 | 12.4% | 54.1% | ni_confidencial (78.8) | 8 | 2 | H:3, Q1:2, Q2:3 |
| 4 | bo | A | 331,149 | 16.6% | 35.8% | bo_el_deber (78.8) | 8 | 3 | H:1, Q1:2, Q2:5 |
| 5 | sv | A | 349,846 | 17.5% | 42.8% | sv_el_diario_de_hoy (85.7) | 8 | 3 | Q1:2, Q2:6 |
| 6 | cu | B | 477,994 | 23.9% | 59.7% | cu_14ymedio (54.7) | 8 | 2 | H:1, Q3B:3, Q3:3, X:1 |
| 7 | mx | B | 540,537 | 27.0% | 18.9% | mx_el_universal (100) | 8 | 5 | Q3B:5, Q3:3 |
| 8 | pr | B | 580,407 | 29.0% | 40.7% | pr_el_nuevo_dia (50) | 8 | 2 | H:1, Q3B:3, Q3:4 |
| 9 | pe | C | 710,429 | 35.5% | 37.8% | pe_diariocorreo (52.5) | 3 | 1 | Q4:1, Q5:2 |
| 10 | cl | C | 726,058 | 36.3% | 31.9% | cl_la_tercera (87.3) | 3 | 1 | Q5:3 |
| 11 | pa | C | 803,989 | 40.2% | 41.0% | pa_metro_libre (32.1) | 3 | 0 | Q5:3 |
| 12 | co | C | 833,050 | 41.6% | 35.7% | co_semana (31.1) | 3 | 2 | Q5:3 |
| 13 | ec | C | 907,791 | 45.4% | 35.2% | ec_primicias (50.9) | 3 | 1 | Q4:1, Q5:2 |
| 14 | ve | C | 915,341 | 45.8% | 35.5% | ve_el_nacional (69.4) | 4 | 2 | Q5:4 |
| 15 | hn | C | 990,089 | 49.5% | 75.8% | hn_hondudiario (63.4) | 3 | 0 | H:1, Q5:2 |
| 16 | es | C | 995,576 | 49.8% | 49.7% | es_la_vanguardia (62.9) | 3 | 2 | E0:1, Q5:1, X:1 |
| 17 | gt | C | 1,103,097 | 55.1% | 54.6% | gt_prensa_libre (53.3) | 3 | 0 | Q5:3 |
| 18 | py | C | 1,333,449 | 66.7% | 26.0% | py_abc_color (43.2) | 3 | 1 | Q5:3 |
| 19 | do | C | 1,430,576 | 71.5% | 48.4% | do_diario_libre (35.2) | 2 | 0 | Q4:1, Q5:1 |
| 20 | ar | C | 1,941,292 | 97.1% | 19.7% | ar_clarin (36.4) | 3 | 0 | Q5:3 |

## 4. Qualification program

Precedent cap per outlet: 18 requests, 8 article requests (config/operator_authorizations/2026-11-14_weekend-qualification.json (DOA-2026-11-14-2), 'normale Live-Stichproben'). Stages and gates: see the program JSON.

### E0_EXISTING_BYTES - Scientific review on bytes already preserved

Owner: Session_E. Rule: disposition scientific_review of the research file; no new publisher request; a hold stays until a documented requalification. Entries 4, live candidates 0, proposed cap total 0.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CR-R01 | La Nación | cr | SCIENTIFIC_REVIEW_ON_EXISTING_BYTES | SCIENTIFIC_HOLD_ACTIVE | RECOVERY_OF_BYTES_ALREADY_HELD | national | - | G_SCI |
| 2 | UY-R05 | La diaria | uy | SCIENTIFIC_REVIEW_ON_EXISTING_BYTES | SCIENTIFIC_USABILITY_OPEN | RECOVERY_OF_BYTES_ALREADY_HELD | national | - | G_SCI |
| 3 | UY-R06 | El Observador Uruguay | uy | SCIENTIFIC_REVIEW_ON_EXISTING_BYTES | SCIENTIFIC_USABILITY_OPEN | RECOVERY_OF_BYTES_ALREADY_HELD | not_established | - | G_SCI |
| 4 | ES-R02 | El Mundo | es | SCIENTIFIC_REVIEW_ON_EXISTING_BYTES | SCIENTIFIC_USABILITY_OPEN | RECOVERY_OF_BYTES_ALREADY_HELD | national | - | G_SCI |

### Q1_PANEL_A - Panel A: general-news titles in the five weakest countries (the report's first twelve, kept)

Owner: Session_D. Rule: P0, general daily or digital news, original editorial text, weakest five countries; regional general dailies are included (regional orientation is a filterable attribute, not a profile); titles of a separate editorial stratum (weekly, broadcast origin, party or state organ, movement, non-profit, community) are excluded; identity flags such as a domain change or a publisher abroad do not exclude. Entries 12, live candidates 12, proposed cap total 216.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CR-R02 | CRHoy | cr | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_RULE |
| 2 | CR-R03 | Delfino.cr | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CR-R04 | El Observador CR | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | CR-R06 | El Mundo CR | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 5 | UY-R01 | El Telégrafo (Paysandú) | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_BACKFILL, G_RULE |
| 6 | UY-R03 | Diario Cambio | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 7 | NI-R02 | Nicaragua Investiga | ni | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | MEDIUM | not_established | PUBLISHER_BASED_ABROAD | G_LIVE, G_RULE |
| 8 | NI-R01 | La Prensa | ni | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | HIGH | national | DOMAIN_CHANGE_OPEN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | BO-R02 | Los Tiempos | bo | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | HIGH | regional | - | G_LIVE, G_RULE |
| 10 | BO-R01 | La Razón | bo | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | HIGH | not_established | DOMAIN_CHANGE_OPEN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 11 | SV-R01 | Diario El Mundo | sv | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | HIGH | not_established | - | G_LIVE, G_RULE |
| 12 | SV-R02 | La Prensa Gráfica | sv | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | HIGH | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q2_BREADTH_WEAK5 - Breadth and special strata in the five weakest countries

Owner: Session_D. Rule: after Panel A has shown which channels work; special profiles flagged and never counted as general daily news. Entries 20, live candidates 20, proposed cap total 360.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CR-R05 | Semanario Universidad | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | WEEKLY, UNIVERSITY_SUPPORTED | G_IDENT, G_REG, G_LIVE, G_RULE |
| 2 | CR-R07 | AmeliaRueda.com | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | MULTIMEDIA_NEWSROOM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CR-R09 | La Voz de Guanacaste | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | BILINGUAL_EDITIONS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | UY-R02 | Caras y Caretas | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | NEWS_MAGAZINE | G_IDENT, G_REG, G_LIVE, G_RULE |
| 5 | UY-R04 | Búsqueda | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | WEEKLY | G_IDENT, G_REG, G_LIVE |
| 6 | UY-R09 | Montevideo Portal | uy | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 7 | NI-R06 | Divergentes | ni | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | INVESTIGATIVE_OR_LONGFORM, CROSS_COUNTRY_NEWSROOM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 8 | NI-R07 | Onda Local | ni | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | NI-R05 | Confidencial | ni | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 10 | BO-R03 | Brújula Digital | bo | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | HIGH | not_established | - | G_LIVE, G_RULE |
| 11 | BO-R04 | Correo del Sur | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 12 | BO-R05 | La Patria | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 13 | BO-R07 | El Potosí | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 14 | BO-R08 | Urgente.bo | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | not_established | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 15 | SV-R04 | Diario Co Latino | sv | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | MEDIUM | not_established | - | G_LIVE, G_RULE |
| 16 | SV-R03 | El Faro | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | INVESTIGATIVE_OR_LONGFORM, CROSS_COUNTRY_NEWSROOM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 17 | SV-R06 | Revista Factum | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | INVESTIGATIVE_OR_LONGFORM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 18 | SV-R07 | Periódico El País (Santa Ana) | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 19 | SV-R08 | Diario La Huella | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | not_established | OFFICIAL_COMMUNICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 20 | SV-R05 | Diario El Salvador | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | HIGH | not_established | OFFICIAL_COMMUNICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q3_PANEL_B - Panel B: Cuba, Mexico, Puerto Rico, P0 entries

Owner: Session_D. Rule: P0 of the three countries of the second weakest class. Entries 10, live candidates 10, proposed cap total 180.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CU-R01 | Diario de Cuba | cu | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | PUBLISHER_BASED_ABROAD | G_IDENT, G_REG, G_LIVE, G_RULE |
| 2 | CU-R02 | CiberCuba | cu | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | PUBLISHER_BASED_ABROAD, AGGREGATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CU-R03 | 14ymedio | cu | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 4 | MX-R01 | Noroeste | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 5 | MX-R02 | Chiapas Paralelo | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | MX-R04 | El Universal | mx | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE |
| 7 | PR-R01 | Metro Puerto Rico | pr | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | SYNDICATION_RISK | G_LIVE, G_RULE |
| 8 | PR-R02 | NotiCel | pr | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 9 | PR-R03 | Claridad | pr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | WEEKLY, MOVEMENT_ALIGNED | G_IDENT, G_REG, G_LIVE, G_RULE |
| 10 | PR-R04 | Es Noticia PR | pr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q3B_BREADTH_B - Breadth and special strata in Cuba, Mexico, Puerto Rico

Owner: Session_D. Rule: P1 and P2 entries of the three countries; state, party, exile, movement and non-profit profiles are separate strata. Entries 11, live candidates 11, proposed cap total 198.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CU-R04 | Havana Times en Español | cu | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | COMMUNITY_OR_COLLECTIVE | G_LIVE, G_RULE |
| 2 | CU-R06 | Juventud Rebelde | cu | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | INSTITUTION_LINKED_OPEN | G_LIVE, G_RULE |
| 3 | CU-R05 | Granma | cu | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | MEDIUM | not_established | STATE_OR_PARTY_ORGAN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | MX-R08 | Animal Político | mx | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_RULE |
| 5 | MX-R03 | El Sol de México | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | MX-R05 | La Jornada Maya | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | BILINGUAL_EDITIONS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 7 | MX-R06 | ZonaDocs | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | INVESTIGATIVE_OR_LONGFORM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 8 | MX-R07 | Ríodoce | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | PR-R08 | El Nuevo Día | pr | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 10 | PR-R05 | Primera Hora | pr | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | LOW | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 11 | PR-R06 | Centro de Periodismo Investigativo (CPI) | pr | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | NONPROFIT, INVESTIGATIVE_OR_LONGFORM | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q4_DATE_ARCHIVE_C - Date-addressable routes for October and November in the other countries

Owner: Session_D. Rule: entries whose research evidence names a route that carries a date in its address, ordered by the country's October/November deficit; the report's own D3 list also named PA-R01, AR-R01, GT-R01, SV-R01 and PR-R01, whose evidenced routes carry no date, so they stay with their breadth tranches. Entries 3, live candidates 3, proposed cap total 54.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | PE-R01 | El Comercio (Peru) | pe | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_BACKFILL, G_RULE |
| 2 | EC-R01 | El Comercio (Ecuador) | ec | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_BACKFILL, G_RULE |
| 3 | DO-R01 | Diario Libre | do | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_BACKFILL, G_RULE |

### Q5_BREADTH_C - Breadth in the other countries

Owner: Session_D. Rule: remaining entries of the other countries; ordered by country attainment and concentration. Entries 30, live candidates 30, proposed cap total 540.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | PE-R02 | La República | pe | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 2 | PE-R03 | RPP Noticias | pe | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CL-R01 | BioBioChile | cl | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | BROADCAST_ORIGIN | G_LIVE |
| 4 | CL-R02 | The Clinic | cl | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_RULE |
| 5 | CL-R03 | El Mostrador | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | PA-R01 | Panamá América | pa | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | not_established | - | G_LIVE, G_RULE |
| 7 | PA-R02 | La Estrella de Panamá | pa | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | not_established | - | G_LIVE, G_RULE |
| 8 | PA-R03 | TVN Noticias | pa | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | LOW | not_established | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | CO-R01 | El Colombiano | co | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | regional | - | G_LIVE, G_RULE |
| 10 | CO-R02 | El Heraldo (Barranquilla) | co | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | LOW | regional | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 11 | CO-R03 | Vanguardia (Santander) | co | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | LOW | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 12 | EC-R02 | Expreso | ec | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_RULE |
| 13 | EC-R03 | La Hora | ec | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 14 | VE-R01 | Efecto Cocuyo | ve | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_RULE |
| 15 | VE-R04 | El Universal (Venezuela) | ve | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE |
| 16 | VE-R02 | El Pitazo | ve | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 17 | VE-R03 | TalCual | ve | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | OPINION_MIXED | G_IDENT, G_REG, G_LIVE |
| 18 | HN-R01 | La Prensa | hn | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | not_established | - | G_LIVE, G_RULE |
| 19 | HN-R03 | El Heraldo | hn | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 20 | ES-R01 | La Voz de Galicia | es | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | BILINGUAL_EDITIONS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 21 | GT-R03 | La Hora | gt | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 22 | GT-R01 | Plaza Pública | gt | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | INVESTIGATIVE_OR_LONGFORM, INSTITUTION_LINKED_OPEN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 23 | GT-R02 | Prensa Comunitaria | gt | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | regional | COMMUNITY_OR_COLLECTIVE | G_IDENT, G_REG, G_LIVE, G_RULE |
| 24 | PY-R03 | ABC Color | py | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE |
| 25 | PY-R01 | El Nacional | py | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | LOW | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 26 | PY-R02 | Diario HOY | py | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | LOW | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 27 | DO-R02 | Acento | do | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | LOW | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 28 | AR-R01 | Página/12 | ar | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | not_established | - | G_LIVE, G_RULE |
| 29 | AR-R02 | Diario Río Negro | ar | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | regional | - | G_LIVE, G_RULE |
| 30 | AR-R03 | El Tribuno (Salta) | ar | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | regional | - | G_LIVE, G_RULE |

### H_HOLD_RESPECT - Entries under an access hold or an unresolved policy limit

Owner: hold owner. Rule: no probe; the question goes to the hold owner; the research evidence never lifts a hold. Entries 9, live candidates 0, proposed cap total 0.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CR-R08 | Diario Extra | cr | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | TABLOID | G_HOLD |
| 2 | UY-R07 | El País Uruguay | uy | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 3 | NI-R03 | Artículo 66 | ni | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | SYNDICATION_RISK | G_HOLD |
| 4 | NI-R04 | Despacho 505 | ni | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_WAVE | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 5 | NI-R08 | El 19 Digital | ni | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | OFFICIAL_COMMUNICATION_PORTAL | G_HOLD |
| 6 | BO-R06 | Opinión | bo | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_WAVE | NONE_WHILE_BLOCKED | regional | SYNDICATION_RISK | G_HOLD |
| 7 | CU-R07 | CubaNet | cu | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | PUBLISHER_BASED_ABROAD, NONPROFIT | G_HOLD |
| 8 | PR-R07 | El Vocero | pr | HOLD_RESPECTED_NO_PROBE | POLICY_LIMIT_UNRESOLVED | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 9 | HN-R02 | Criterio.hn | hn | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_WAVE | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |

### X_DEFER - Deferred hypotheses

Owner: operator. Rule: no acquisition; reasons recorded; reopened only by new evidence. Entries 3, live candidates 0, proposed cap total 0.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | UY-R08 | LARED21 / La República | uy | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | not_established | TITLE_CONTINUITY_OPEN |  |
| 2 | CU-R08 | elTOQUE | cu | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | not_established | PUBLISHER_BASED_ABROAD |  |
| 3 | ES-R03 | 20minutos | es | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | not_established | - |  |

### Q6_REGISTERED_NOT_RESEARCHED - Registered outlets absent from the IN5 plan (earlier plans were not examined) and not in the research records

Owner: Session_D. Rule: already registered, no access hold, no scientific hold: the cheapest additions to the outlet base; ordered by country attainment; they need an offline desk review (their research gap) before any live step. Entries 4, live candidates 4, proposed cap total 72.

| seq | outlet | country | October reason | approvals |
|---|---|---|---|---|
| 1 | cu_5_de_septiembre | cu | ROBOTS_UNREADABLE | G_IDENT, G_LIVE |
| 2 | cu_periodico26 | cu | ROBOTS_NOT_REACHED | G_IDENT, G_LIVE |
| 3 | pa_panama_24_horas | pa | ROBOTS_UNREADABLE | G_IDENT, G_LIVE |
| 4 | ve_analitica | ve | - | G_IDENT, G_LIVE |

## 5. Gates

| gate | meaning |
|---|---|
| G_REG | registration of the outlet by an applied, operator-reviewed registration proposal (precedent: gate O-11, scripts/apply_registration_proposal.py) |
| G_LIVE | an operator authorization for a named, capped live qualification (precedent: config/operator_authorizations/, config/access_checks/) |
| G_BACKFILL | a separate authorization for archive or backfill acquisition of October and November 2026 |
| G_HOLD | a decision of the hold owner; a research hit never lifts a hold |
| G_SCI | Session_E scientific requalification (a hold stays until a documented requalification) |
| G_RULE | a reviewed candidate rule written from preserved listing bytes (config/candidate_rules.json) |
| G_IDENT | identity, origin and publisher imprint documented against the publisher's own pages (offline desk work) |

## 6. Continuing without repeating the research

Append a new research file to `config/source_discovery/portfolio/inputs.json` (sha256 pinned), run `python scripts/build_discovery_portfolio.py --write`, and `--delta <previous inventory>` to list added, changed and removed entries by `entry_key`. Entries with an unchanged `entry_hash` keep their review; changed ones are reviewed again; hand-written judgements live in the review layer, keyed by research id.

