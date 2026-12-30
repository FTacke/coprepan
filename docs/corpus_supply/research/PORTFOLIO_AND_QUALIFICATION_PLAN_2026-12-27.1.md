# Source discovery portfolio and qualification program 2026-12-27.1

**Generated** by `scripts/build_discovery_portfolio.py`; do not edit. Status: **RESEARCH_ONLY, NOT_REGISTERED, NOT_ACTIVATED, NOT_LIVE_VALIDATED**. A reading aid over `config/source_discovery/portfolio/`; the JSON files are the records. Nothing here is a registration, an authorization or a measurement of an outlet. Source of the entries: the research files pinned in `config/source_discovery/portfolio/inputs.json` (`docs/corpus_supply/research/`), whose routes are hypotheses taken from passive research. `scope` is the regional orientation (regional, national, not_established): a filterable attribute, not a stratum and not a priority factor; `special profile` lists the other editorial particularities.

## 1. Reconciliation with the repository

54 checks in four groups. Mismatches: none; drift (a pinned evidence file legitimately changed since the research baseline): ['R02', 'R03', 'R06', 'R07', 'R23', 'R24']; attention: ['D06']. Only a mismatch fails the build. FROZEN_BASELINE checks compare a research file's claims with the repository evidence pinned at its baseline; FILE_INTERNAL checks compare each research file with its own declared summary; INVARIANT checks are always true; OBSERVED_NOW lines record what the repository says today.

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
| I1:known_status | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: known_status of each record equals its baseline hypothesis in the same or an earlier file | [] | [] | PASS |
| I1:new_names | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Source_Discovery_2026-12-17.json: no 'new' source has the name of a known hypothesis of its own country | [] | [] | PASS |
| I2:research_records | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: declared 'research_records' equals the records it carries | 160 | 160 | PASS |
| I2:new_outlet_hypotheses | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: declared 'new_outlet_hypotheses' equals the records it carries | 102 | 102 | PASS |
| I2:distinct_countries | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: declared 'distinct_countries' equals the records it carries | 7 | 7 | PASS |
| I2:by_disposition | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: declared 'by_disposition' equals the records it carries | {'rediscovery': 29, 'new_outlet': 102, 'route_expansion': 5, 'defer': 12, 'hold_review': 9, 'scientific_review': 3} | ... | PASS |
| I2:by_priority | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: declared 'by_priority' equals the records it carries | {'P1': 66, 'P0': 43, 'P2': 51} | {'P1': 66, 'P0': 43, 'P2': 51} | PASS |
| I2:route_objects_by_confidence | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: declared 'route_objects_by_confidence' equals the records it carries | {'publisher_indexed': 178, 'registry_only': 124, 'third_party_evidenced': 4} | ... | PASS |
| I2:distinct_exact_route_urls | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: declared 'distinct_exact_route_urls' equals the records it carries | 306 | 306 | PASS |
| I2:candidates_with_route_objects | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: declared 'candidates_with_route_objects' equals the records it carries | 128 | 128 | PASS |
| I2:previously_known_hypotheses_in_research_records | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: declared 'previously_known_hypotheses_in_research_records' equals the records it carries | 46 | 46 | PASS |
| I2:known_status | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: known_status of each record equals its baseline hypothesis in the same or an earlier file | [] | [] | PASS |
| I2:new_names | FILE_INTERNAL | config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json: no 'new' source has the name of a known hypothesis of its own country | [] | [] | PASS |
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
| R24 | FROZEN_BASELINE | no 'new' source shares an origin host with a known hypothesis or registry outlet | [] | (7 items) | DRIFT |
| V01 | INVARIANT | no research record is authorized for requests | 0 | 0 | PASS |
| V02 | INVARIANT | no route is authorized for requests | 0 | 0 | PASS |
| D01 | OBSERVED_NOW | registry outlets now | - | 137 | OBSERVED |
| D02 | OBSERVED_NOW | registered registry outlets now | - | 128 | OBSERVED |
| D03 | OBSERVED_NOW | outlets in the IN5 plan now | - | 77 | OBSERVED |
| D04 | OBSERVED_NOW | stock now: counted BODY words / documents / outlets with words | - | [15397848, 29634, 72] | OBSERVED |
| D05 | OBSERVED_NOW | scientific holds now | - | 2 | OBSERVED |
| D06 | OBSERVED_NOW | a research record without an outlet id now shares its origin host with a registry outlet (reclassify it) | [] | (3 items) | ATTENTION |
| V03 | INVARIANT | every reviewed record of a delivery has exactly one portfolio status | [] | [] | PASS |
| V04 | INVARIANT | every portfolio status belongs to a record of a delivery | [] | [] | PASS |
| V05 | INVARIANT | nothing held, excluded, undecided or already collected is queued for a new qualification | [] | [] | PASS |
| D07 | OBSERVED_NOW | delivery records whose portfolio status does not fit the registry of today (review them) | - | [] | OBSERVED |

Changes since the research baseline (information, not errors): registration_changed 7; plan_membership_changed 0; scientific_hold_changed 0; registry_outlets_unknown_to_the_research 7. The lists are in the inventory JSON.

## 2. Counts

- research records 209: ACCESS_HOLD 12, CHANNEL_ADDITION 19, NEW_SOURCE 123, REDISCOVERY 51, SCIENTIFIC_PROBLEM 4
- qualification state: ACCESS_HOLD_OCTOBER 8, ACCESS_HOLD_SINCE_BASELINE 5, ACCESS_HOLD_WAVE 3, DEFERRED 14, HYPOTHESIS_NOT_IN_REGISTRY 14, NEW_UNREGISTERED 113, POLICY_LIMIT_UNRESOLVED 1, PRODUCTIVE_IN_STOCK 22, PRODUCTIVE_SINCE_BASELINE 6, PROPOSED_IDENTITY_OR_CHANNEL_OPEN 2, REGISTERED_NOT_YET_YIELDING 17, SCIENTIFIC_HOLD_ACTIVE 1, SCIENTIFIC_USABILITY_OPEN 3
- decision: ACTIVE_NO_NEW_QUALIFICATION 13, ADD_ROUTES_CONCENTRATION_LIMITED 3, ADD_ROUTES_TO_PRODUCTIVE_OUTLET 14, DEFERRED_NO_ACQUISITION 17, HOLD_RESPECTED_NO_PROBE 17, OPERATOR_DECISION_FIRST 37, PROPOSE_REGISTRATION_THEN_QUALIFY 90, QUALIFY_CHANNELS_OF_REGISTERED_OUTLET 12, RESOLVE_IDENTITY_THEN_QUALIFY 2, SCIENTIFIC_REVIEW_ON_EXISTING_BYTES 4
- known hypotheses 145: ACCESS_HOLD 21, CLOSED_UNSUITABLE 2, HYPOTHESIS_NO_EVIDENCED_CHANNEL 17, LEGAL_HOLD 1, NO_ORIGIN 2, PRODUCTIVE_WITH_SCIENTIFIC_USABILITY_PROBLEM 9, PROPOSED_OPEN 9, QUALIFIED_PRODUCTIVE 59, REGISTERED_IN_PLAN_NO_ITEMS 3, REGISTERED_NOT_IN_LAST_PLAN 20, SCIENTIFIC_HOLD 2
- routes 397 in 381 distinct url forms: ACTIVE_OUTLET_NO_NEW_ROUTE_WORK 57, ARCHIVE_CANDIDATE_Q4 8, AWAITS_OPERATOR_DECISION 48, BLOCKED_BY_ACCESS_HOLD 49, CHANNEL_QUALIFICATION_CANDIDATE 4, CONFIRM_FIRST_PARTY_ROUTE_FIRST 6, DEFERRED 26, EVIDENCE_ONLY 3, EXISTING_REGISTERED_CHANNEL 41, LISTING_RULE_CANDIDATE 134, NOT_USEFUL_UNTIL_SCIENTIFIC_REQUALIFICATION 12, SELECTIVE_SECONDARY_ROUTE 9

## 3. Countries, weakest first

| # | country | class | BODY words | attainment | Oct+Nov share | top outlet (share %) | records | new | tranches |
|---|---|---|---|---|---|---|---|---|---|
| 1 | cr | A | 0 | 0.0% | - | - (-) | 20 | 13 | A:3, E0:1, H:2, N3:4, N4:6, O:1, X:3 |
| 2 | uy | A | 178,244 | 8.9% | 27.7% | uy_montevideo_portal (98) | 21 | 13 | E0:2, H:1, N2:6, N4:7, Q1:2, Q2:1, X:2 |
| 3 | ni | A | 248,934 | 12.4% | 54.1% | ni_confidencial (78.8) | 19 | 13 | A:2, H:4, O:12, X:1 |
| 4 | bo | A | 331,149 | 16.6% | 35.8% | bo_el_deber (78.8) | 22 | 14 | A:2, H:2, N2:8, N4:5, O:2, X:3 |
| 5 | sv | A | 349,846 | 17.5% | 42.8% | sv_el_diario_de_hoy (85.7) | 18 | 12 | A:2, H:1, N2:4, O:10, Q2:1 |
| 6 | cu | B | 477,994 | 23.9% | 59.7% | cu_14ymedio (54.7) | 8 | 2 | H:1, Q3B:3, Q3:3, X:1 |
| 7 | mx | B | 540,537 | 27.0% | 18.9% | mx_el_universal (100) | 39 | 30 | H:3, N1:10, N4:13, O:8, Q3:1, X:4 |
| 8 | pr | B | 580,407 | 29.0% | 40.7% | pr_el_nuevo_dia (50) | 8 | 2 | H:1, Q3B:3, Q3:4 |
| 9 | pe | C | 710,429 | 35.5% | 37.8% | pe_diariocorreo (52.5) | 3 | 1 | Q4:1, Q5:2 |
| 10 | cl | C | 726,058 | 36.3% | 31.9% | cl_la_tercera (87.3) | 21 | 15 | A:3, H:1, N2:8, N4:4, O:4, X:1 |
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

Owner: Session_D. Rule: P0, general daily or digital news, original editorial text, weakest five countries; regional general dailies are included (regional orientation is a filterable attribute, not a profile); titles of a separate editorial stratum (weekly, broadcast origin, party or state organ, movement, non-profit, community) are excluded; identity flags such as a domain change or a publisher abroad do not exclude. Entries 2, live candidates 0, proposed cap total 0.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | UY-R01 | El Telégrafo (Paysandú) | uy | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_SINCE_BASELINE | MEDIUM | regional | - |  |
| 2 | UY-R03 | Diario Cambio | uy | DEFERRED_NO_ACQUISITION | REGISTERED_NOT_YET_YIELDING | NONE_WHILE_BLOCKED | regional | - |  |

### N1_2027Q1_MX - Priority 1, Mexico: newsrooms to qualify first

Owner: Session_D. Rule: operator priority 1 (order of 2026-12-27): regional and national general-news newsrooms with no shared owner in the delivery; independence is not verified; registration comes first for unregistered ones. Entries 10, live candidates 10, proposed cap total 180.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | MX-R08 | Animal Político | mx | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_RULE |
| 2 | MX-R10 | Diario de Yucatán | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | MX-R11 | El Debate | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | MX-R12 | El Diario de Juárez | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 5 | MX-R13 | El Imparcial | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | MX-R14 | El Informador | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 7 | MX-R15 | Imagen del Golfo | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 8 | MX-R16 | NVI Noticias | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | MX-R17 | Pulso Diario de San Luis | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 10 | MX-R18 | Vanguardia | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |

### N2_2027Q1_PRIORITY2 - Priority 2: Chile, Uruguay, El Salvador, Bolivia

Owner: Session_D. Rule: operator priority 2; Nicaragua has no entry here: what remains of it waits for a population decision or is held. Entries 26, live candidates 26, proposed cap total 468.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | UY-R02 | Caras y Caretas | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | NEWS_MAGAZINE | G_IDENT, G_REG, G_LIVE, G_RULE |
| 2 | UY-R10 | Diario Atlas | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | UY-R11 | Diario Crónicas (Mercedes) | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | UY-R12 | El Acontecer | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE |
| 5 | UY-R13 | Hoy Canelones | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | UY-R14 | La Prensa | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 7 | BO-R03 | Brújula Digital | bo | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | HIGH | not_established | - | G_LIVE, G_RULE |
| 8 | BO-R09 | El País (Tarija) | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE |
| 9 | BO-R10 | La Palabra del Beni | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE |
| 10 | BO-R11 | Visión 360 | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | national | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 11 | BO-R04 | Correo del Sur | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 12 | BO-R05 | La Patria | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 13 | BO-R07 | El Potosí | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 14 | BO-R08 | Urgente.bo | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | not_established | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 15 | SV-R07 | Periódico El País (Santa Ana) | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 16 | SV-R09 | ContraPunto | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | national | OFFICIAL_COMMUNICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 17 | SV-R11 | El Salvador Times | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | national | - | G_IDENT, G_REG, G_LIVE |
| 18 | SV-R12 | TCS Ahora | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 19 | CL-R01 | BioBioChile | cl | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | BROADCAST_ORIGIN | G_LIVE |
| 20 | CL-R04 | Diario Chañarcillo | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 21 | CL-R05 | Diario Concepción | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | UNIVERSITY_SUPPORTED | G_IDENT, G_REG, G_LIVE, G_RULE |
| 22 | CL-R06 | El Día | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE |
| 23 | CL-R07 | El Observador (Quillota) | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE |
| 24 | CL-R08 | El Pingüino | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 25 | CL-R09 | El Rancagüino | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 26 | CL-R03 | El Mostrador | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |

### N3_2027Q1_CR - Priority 3: Costa Rica

Owner: Session_D. Rule: operator priority 3. Entries 4, live candidates 4, proposed cap total 72.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CR-R10 | Monumental | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 2 | CR-R07 | AmeliaRueda.com | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | MULTIMEDIA_NEWSROOM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CR-R12 | Guana Noticias | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | CR-R16 | PZ Actual | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q2_BREADTH_WEAK5 - Breadth and special strata in the five weakest countries

Owner: Session_D. Rule: after Panel A has shown which channels work; special profiles flagged and never counted as general daily news. Entries 2, live candidates 2, proposed cap total 36.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | UY-R09 | Montevideo Portal | uy | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 2 | SV-R04 | Diario Co Latino | sv | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | MEDIUM | not_established | - | G_LIVE, G_RULE |

### Q3_PANEL_B - Panel B: Cuba, Mexico, Puerto Rico, P0 entries

Owner: Session_D. Rule: P0 of the three countries of the second weakest class. Entries 8, live candidates 8, proposed cap total 144.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CU-R01 | Diario de Cuba | cu | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | PUBLISHER_BASED_ABROAD | G_IDENT, G_REG, G_LIVE, G_RULE |
| 2 | CU-R02 | CiberCuba | cu | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | PUBLISHER_BASED_ABROAD, AGGREGATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CU-R03 | 14ymedio | cu | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 4 | MX-R04 | El Universal | mx | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE |
| 5 | PR-R01 | Metro Puerto Rico | pr | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | SYNDICATION_RISK | G_LIVE, G_RULE |
| 6 | PR-R02 | NotiCel | pr | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 7 | PR-R03 | Claridad | pr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | WEEKLY, MOVEMENT_ALIGNED | G_IDENT, G_REG, G_LIVE, G_RULE |
| 8 | PR-R04 | Es Noticia PR | pr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q3B_BREADTH_B - Breadth and special strata in Cuba, Mexico, Puerto Rico

Owner: Session_D. Rule: P1 and P2 entries of the three countries; state, party, exile, movement and non-profit profiles are separate strata. Entries 6, live candidates 6, proposed cap total 108.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CU-R04 | Havana Times en Español | cu | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | COMMUNITY_OR_COLLECTIVE | G_LIVE, G_RULE |
| 2 | CU-R06 | Juventud Rebelde | cu | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | INSTITUTION_LINKED_OPEN | G_LIVE, G_RULE |
| 3 | CU-R05 | Granma | cu | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | MEDIUM | not_established | STATE_OR_PARTY_ORGAN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | PR-R08 | El Nuevo Día | pr | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 5 | PR-R05 | Primera Hora | pr | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | LOW | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | PR-R06 | Centro de Periodismo Investigativo (CPI) | pr | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | NONPROFIT, INVESTIGATIVE_OR_LONGFORM | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q4_DATE_ARCHIVE_C - Date-addressable routes for October and November in the other countries

Owner: Session_D. Rule: entries whose research evidence names a route that carries a date in its address, ordered by the country's October/November deficit; the report's own D3 list also named PA-R01, AR-R01, GT-R01, SV-R01 and PR-R01, whose evidenced routes carry no date, so they stay with their breadth tranches. Entries 3, live candidates 3, proposed cap total 54.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | PE-R01 | El Comercio (Peru) | pe | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_BACKFILL, G_RULE |
| 2 | EC-R01 | El Comercio (Ecuador) | ec | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_BACKFILL, G_RULE |
| 3 | DO-R01 | Diario Libre | do | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_BACKFILL, G_RULE |

### Q5_BREADTH_C - Breadth in the other countries

Owner: Session_D. Rule: remaining entries of the other countries; ordered by country attainment and concentration. Entries 27, live candidates 27, proposed cap total 486.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | PE-R02 | La República | pe | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 2 | PE-R03 | RPP Noticias | pe | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | PA-R01 | Panamá América | pa | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | not_established | - | G_LIVE, G_RULE |
| 4 | PA-R02 | La Estrella de Panamá | pa | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | not_established | - | G_LIVE, G_RULE |
| 5 | PA-R03 | TVN Noticias | pa | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | LOW | not_established | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | CO-R01 | El Colombiano | co | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | regional | - | G_LIVE, G_RULE |
| 7 | CO-R02 | El Heraldo (Barranquilla) | co | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | LOW | regional | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 8 | CO-R03 | Vanguardia (Santander) | co | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | LOW | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | EC-R02 | Expreso | ec | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_RULE |
| 10 | EC-R03 | La Hora | ec | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 11 | VE-R01 | Efecto Cocuyo | ve | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE, G_RULE |
| 12 | VE-R04 | El Universal (Venezuela) | ve | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | not_established | - | G_LIVE |
| 13 | VE-R02 | El Pitazo | ve | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 14 | VE-R03 | TalCual | ve | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | OPINION_MIXED | G_IDENT, G_REG, G_LIVE |
| 15 | HN-R01 | La Prensa | hn | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | not_established | - | G_LIVE, G_RULE |
| 16 | HN-R03 | El Heraldo | hn | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 17 | ES-R01 | La Voz de Galicia | es | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | BILINGUAL_EDITIONS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 18 | GT-R03 | La Hora | gt | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE, G_RULE |
| 19 | GT-R01 | Plaza Pública | gt | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | INVESTIGATIVE_OR_LONGFORM, INSTITUTION_LINKED_OPEN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 20 | GT-R02 | Prensa Comunitaria | gt | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | regional | COMMUNITY_OR_COLLECTIVE | G_IDENT, G_REG, G_LIVE, G_RULE |
| 21 | PY-R03 | ABC Color | py | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | not_established | - | G_LIVE |
| 22 | PY-R01 | El Nacional | py | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | LOW | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 23 | PY-R02 | Diario HOY | py | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | LOW | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 24 | DO-R02 | Acento | do | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | LOW | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 25 | AR-R01 | Página/12 | ar | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | not_established | - | G_LIVE, G_RULE |
| 26 | AR-R02 | Diario Río Negro | ar | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | regional | - | G_LIVE, G_RULE |
| 27 | AR-R03 | El Tribuno (Salta) | ar | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | regional | - | G_LIVE, G_RULE |

### N4_2027Q1_RESERVE - Reserve of the delivery of 2026-12-27

Owner: Session_D. Rule: new or known candidates of the seven countries that are not on the shortlist; taken up when a shortlisted one fails. Entries 35, live candidates 35, proposed cap total 630.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CR-R11 | El Guardián | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 2 | CR-R13 | La Región | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | not_established | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CR-R14 | La República | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | CR-R15 | Noticias Repretel | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 5 | CR-R17 | San Carlos Digital | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | CR-R18 | Teletica | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE |
| 7 | UY-R04 | Búsqueda | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | WEEKLY | G_IDENT, G_REG, G_LIVE, G_RULE |
| 8 | UY-R15 | Correo de Punta del Este | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | UY-R16 | Diario La Noticia | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 10 | UY-R17 | Diario Norte | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 11 | UY-R18 | El Pueblo | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE |
| 12 | UY-R19 | Subrayado | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 13 | UY-R20 | Telenoche | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 14 | BO-R12 | El Alteño | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 15 | BO-R14 | El Día | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | regional | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 16 | BO-R15 | ERBOL | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 17 | BO-R16 | Red Uno | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE |
| 18 | BO-R17 | Unitel | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 19 | MX-R09 | Aristegui Noticias | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 20 | MX-R03 | El Sol de México | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | not_established | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 21 | MX-R05 | La Jornada Maya | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | BILINGUAL_EDITIONS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 22 | MX-R07 | Ríodoce | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 23 | MX-R19 | AM | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 24 | MX-R20 | El Diario de Chihuahua | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 25 | MX-R21 | El Heraldo de México | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | - | G_IDENT, G_REG, G_LIVE |
| 26 | MX-R22 | Excélsior | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 27 | MX-R23 | La Silla Rota | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | - | G_IDENT, G_REG, G_LIVE |
| 28 | MX-R24 | Por Esto! | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 29 | MX-R25 | Proceso | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | WEEKLY | G_IDENT, G_REG, G_LIVE |
| 30 | MX-R26 | SinEmbargo | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | - | G_IDENT, G_REG, G_LIVE |
| 31 | MX-R27 | ZETA | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | WEEKLY | G_IDENT, G_REG, G_LIVE, G_RULE |
| 32 | CL-R10 | ADN Radio | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 33 | CL-R12 | El Desconcierto | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | national | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 34 | CL-R13 | El Divisadero | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE |
| 35 | CL-R15 | La Prensa Austral | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | regional | - | G_IDENT, G_REG, G_LIVE, G_RULE |

### A_ACTIVE - Outlets already collected

Owner: Session_D. Rule: nothing to qualify; no new route work is proposed here. Entries 12, live candidates 0, proposed cap total 0.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CR-R02 | CRHoy | cr | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_SINCE_BASELINE | MEDIUM | not_established | - |  |
| 2 | CR-R03 | Delfino.cr | cr | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_SINCE_BASELINE | MEDIUM | not_established | - |  |
| 3 | CR-R04 | El Observador CR | cr | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_SINCE_BASELINE | MEDIUM | not_established | - |  |
| 4 | NI-R02 | Nicaragua Investiga | ni | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_IN_STOCK | MEDIUM | not_established | PUBLISHER_BASED_ABROAD |  |
| 5 | NI-R05 | Confidencial | ni | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_IN_STOCK | LOW | not_established | - |  |
| 6 | BO-R02 | Los Tiempos | bo | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_SINCE_BASELINE | MEDIUM | regional | - |  |
| 7 | BO-R13 | El Deber | bo | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_IN_STOCK | LOW | not_established | - |  |
| 8 | SV-R01 | Diario El Mundo | sv | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_SINCE_BASELINE | MEDIUM | not_established | - |  |
| 9 | SV-R10 | El Diario de Hoy | sv | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_IN_STOCK | LOW | not_established | - |  |
| 10 | CL-R11 | Cooperativa | cl | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_IN_STOCK | LOW | not_established | - |  |
| 11 | CL-R14 | La Discusión | cl | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_IN_STOCK | LOW | not_established | - |  |
| 12 | CL-R16 | La Tercera | cl | ACTIVE_NO_NEW_QUALIFICATION | PRODUCTIVE_IN_STOCK | LOW | not_established | - |  |

### O_OPERATOR_DECISION - Special populations and admissions awaiting an operator decision

Owner: operator. Rule: exile media, state or state-controlled media, thematic and institution-published outlets, and Chiapas Paralelo (admission): no tranche that leads to regular collection until the operator decides (CPD-0019, CPD-0064). Entries 37, live candidates 0, proposed cap total 0.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CR-R05 | Semanario Universidad | cr | OPERATOR_DECISION_FIRST | HYPOTHESIS_NOT_IN_REGISTRY | NONE_WHILE_BLOCKED | not_established | WEEKLY, UNIVERSITY_SUPPORTED | G_POP |
| 2 | NI-R06 | Divergentes | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | not_established | INVESTIGATIVE_OR_LONGFORM, CROSS_COUNTRY_NEWSROOM | G_POP |
| 3 | NI-R09 | Mosaico CSI | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | regional | - | G_POP |
| 4 | NI-R07 | Onda Local | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | regional | BROADCAST_ORIGIN | G_POP |
| 5 | NI-R10 | 100% Noticias | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | PUBLISHER_BASED_ABROAD, BROADCAST_ORIGIN | G_POP |
| 6 | NI-R11 | Agenda Propia Nicaragua | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | regional | PUBLISHER_BASED_ABROAD | G_POP |
| 7 | NI-R12 | Canal 4 | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | STATE_OR_PARTY_ORGAN, BROADCAST_ORIGIN | G_POP |
| 8 | NI-R13 | Darío Medios Internacional | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | not_established | PUBLISHER_BASED_ABROAD, BROADCAST_ORIGIN | G_POP |
| 9 | NI-R14 | La Lupa Feminista | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | PUBLISHER_BASED_ABROAD | G_POP |
| 10 | NI-R15 | La Mesa Redonda | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | PUBLISHER_BASED_ABROAD | G_POP |
| 11 | NI-R16 | Nicaragua Actual | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | PUBLISHER_BASED_ABROAD | G_POP |
| 12 | NI-R17 | Radio Vos | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | regional | COMMUNITY_OR_COLLECTIVE, BROADCAST_ORIGIN | G_POP |
| 13 | NI-R18 | TN8 | ni | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | STATE_OR_PARTY_ORGAN, BROADCAST_ORIGIN | G_POP |
| 14 | BO-R18 | Agencia de Noticias Fides (ANF) | bo | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | SYNDICATION_RISK | G_POP |
| 15 | BO-R19 | Revista Nómadas | bo | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | INVESTIGATIVE_OR_LONGFORM, WEEKLY | G_POP |
| 16 | SV-R03 | El Faro | sv | OPERATOR_DECISION_FIRST | HYPOTHESIS_NOT_IN_REGISTRY | NONE_WHILE_BLOCKED | not_established | INVESTIGATIVE_OR_LONGFORM, CROSS_COUNTRY_NEWSROOM | G_POP |
| 17 | SV-R06 | Revista Factum | sv | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | not_established | INVESTIGATIVE_OR_LONGFORM | G_POP |
| 18 | SV-R08 | Diario La Huella | sv | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | not_established | OFFICIAL_COMMUNICATION_RISK | G_POP |
| 19 | SV-R05 | Diario El Salvador | sv | OPERATOR_DECISION_FIRST | HYPOTHESIS_NOT_IN_REGISTRY | NONE_WHILE_BLOCKED | not_established | OFFICIAL_COMMUNICATION_RISK | G_POP |
| 20 | SV-R13 | ARPAS | sv | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | COMMUNITY_OR_COLLECTIVE, BROADCAST_ORIGIN | G_POP |
| 21 | SV-R14 | Diario La Página | sv | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | OFFICIAL_COMMUNICATION_RISK | G_POP |
| 22 | SV-R15 | Disruptiva | sv | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | UNIVERSITY_SUPPORTED, WEEKLY | G_POP |
| 23 | SV-R16 | FOCOS | sv | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | PUBLISHER_BASED_ABROAD | G_POP |
| 24 | SV-R17 | GatoEncerrado | sv | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | NONPROFIT, INVESTIGATIVE_OR_LONGFORM, WEEKLY | G_POP |
| 25 | SV-R18 | Voz Pública | sv | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | - | G_POP |
| 26 | MX-R02 | Chiapas Paralelo | mx | OPERATOR_DECISION_FIRST | REGISTERED_NOT_YET_YIELDING | NONE_WHILE_BLOCKED | regional | SYNDICATION_RISK | G_POP |
| 27 | MX-R06 | ZonaDocs | mx | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | not_established | INVESTIGATIVE_OR_LONGFORM | G_POP |
| 28 | MX-R28 | Amapola | mx | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | regional | - | G_POP |
| 29 | MX-R29 | El Economista | mx | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | - | G_POP |
| 30 | MX-R30 | El Financiero | mx | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | - | G_POP |
| 31 | MX-R31 | Expansión México | mx | OPERATOR_DECISION_FIRST | HYPOTHESIS_NOT_IN_REGISTRY | NONE_WHILE_BLOCKED | not_established | - | G_POP |
| 32 | MX-R32 | Perimetral | mx | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | regional | WEEKLY | G_POP |
| 33 | MX-R33 | Pie de Página | mx | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | SYNDICATION_RISK | G_POP |
| 34 | CL-R17 | 24 Horas (TVN) | cl | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | BROADCAST_ORIGIN | G_POP |
| 35 | CL-R18 | CIPER | cl | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | INVESTIGATIVE_OR_LONGFORM | G_POP |
| 36 | CL-R19 | El Morrocotudo | cl | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | regional | - | G_POP |
| 37 | CL-R20 | Interferencia | cl | OPERATOR_DECISION_FIRST | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | national | INVESTIGATIVE_OR_LONGFORM | G_POP |

### H_HOLD_RESPECT - Entries under an access hold or an unresolved policy limit

Owner: hold owner. Rule: no probe; the question goes to the hold owner; the research evidence never lifts a hold. Entries 17, live candidates 0, proposed cap total 0.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CR-R06 | El Mundo CR | cr | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_SINCE_BASELINE | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 2 | CR-R08 | Diario Extra | cr | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | TABLOID | G_HOLD |
| 3 | UY-R07 | El País Uruguay | uy | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 4 | NI-R01 | La Prensa | ni | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_SINCE_BASELINE | NONE_WHILE_BLOCKED | national | DOMAIN_CHANGE_OPEN | G_HOLD |
| 5 | NI-R03 | Artículo 66 | ni | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | SYNDICATION_RISK | G_HOLD |
| 6 | NI-R04 | Despacho 505 | ni | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_WAVE | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 7 | NI-R08 | El 19 Digital | ni | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | OFFICIAL_COMMUNICATION_PORTAL | G_HOLD |
| 8 | BO-R01 | La Razón | bo | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_SINCE_BASELINE | NONE_WHILE_BLOCKED | not_established | DOMAIN_CHANGE_OPEN | G_HOLD |
| 9 | BO-R06 | Opinión | bo | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_WAVE | NONE_WHILE_BLOCKED | regional | SYNDICATION_RISK | G_HOLD |
| 10 | SV-R02 | La Prensa Gráfica | sv | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_SINCE_BASELINE | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 11 | CU-R07 | CubaNet | cu | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | PUBLISHER_BASED_ABROAD, NONPROFIT | G_HOLD |
| 12 | MX-R35 | El Siglo de Torreon | mx | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 13 | MX-R37 | La Jornada | mx | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 14 | MX-R38 | Milenio | mx | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 15 | PR-R07 | El Vocero | pr | HOLD_RESPECTED_NO_PROBE | POLICY_LIMIT_UNRESOLVED | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 16 | CL-R02 | The Clinic | cl | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_SINCE_BASELINE | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |
| 17 | HN-R02 | Criterio.hn | hn | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_WAVE | NONE_WHILE_BLOCKED | not_established | - | G_HOLD |

### X_DEFER - Deferred hypotheses

Owner: operator. Rule: no acquisition; reasons recorded; reopened only by new evidence. Entries 16, live candidates 0, proposed cap total 0.

| seq | id | name | cc | decision | state | balance | scope | special profile | approvals |
|---|---|---|---|---|---|---|---|---|---|
| 1 | CR-R09 | La Voz de Guanacaste | cr | DEFERRED_NO_ACQUISITION | NEW_UNREGISTERED | NONE_WHILE_BLOCKED | regional | BILINGUAL_EDITIONS |  |
| 2 | CR-R19 | El Financiero | cr | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | national | - |  |
| 3 | CR-R20 | PZ Noticias | cr | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | regional | - |  |
| 4 | UY-R08 | LARED21 / La República | uy | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | not_established | TITLE_CONTINUITY_OPEN |  |
| 5 | UY-R21 | La Mañana | uy | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | national | WEEKLY |  |
| 6 | NI-R19 | República 18 | ni | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | national | PUBLISHER_BASED_ABROAD |  |
| 7 | BO-R20 | Ahora El Pueblo | bo | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | national | STATE_OR_PARTY_ORGAN |  |
| 8 | BO-R21 | El Diario | bo | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | not_established | - |  |
| 9 | BO-R22 | Página Siete | bo | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | not_established | - |  |
| 10 | CU-R08 | elTOQUE | cu | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | not_established | PUBLISHER_BASED_ABROAD |  |
| 11 | MX-R01 | Noroeste | mx | DEFERRED_NO_ACQUISITION | REGISTERED_NOT_YET_YIELDING | NONE_WHILE_BLOCKED | regional | - |  |
| 12 | MX-R34 | El Norte | mx | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | regional | - |  |
| 13 | MX-R36 | El Sur de Acapulco | mx | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | regional | - |  |
| 14 | MX-R39 | Reforma | mx | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | not_established | - |  |
| 15 | CL-R21 | El Mercurio | cl | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | not_established | - |  |
| 16 | ES-R03 | 20minutos | es | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | not_established | - |  |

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
| G_POP | an operator decision on a special population (exile, state or state-controlled, thematic or institution-published) or an admission, before any qualification (CPD-0019, CPD-0064) |

## 6. Continuing without repeating the research

Append a new research file to `config/source_discovery/portfolio/inputs.json` (sha256 pinned), run `python scripts/build_discovery_portfolio.py --write`, and `--delta <previous inventory>` to list added, changed and removed entries by `entry_key`. Entries with an unchanged `entry_hash` keep their review; changed ones are reviewed again; hand-written judgements live in the review layer, keyed by research id.

## 7. The delivery of 2026-12-27 against the repository

160 candidates, each with one portfolio status.

| status | bo | cl | cr | mx | ni | sv | uy | total |
|---|---|---|---|---|---|---|---|---|
| ACTIVE | 2 | 3 | 3 | 1 | 2 | 3 | 2 | 16 |
| QUALIFIED_NOT_ADMITTED | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| REGISTERED_TECHNICAL_PROBLEM | 1 | 1 | 0 | 1 | 0 | 0 | 2 | 5 |
| KNOWN_UNQUALIFIED | 5 | 2 | 1 | 3 | 0 | 1 | 2 | 14 |
| NEW | 8 | 10 | 9 | 19 | 0 | 3 | 11 | 60 |
| HELD_OR_EXCLUDED | 4 | 1 | 6 | 7 | 5 | 1 | 4 | 28 |
| OPERATOR_DECISION | 2 | 4 | 1 | 7 | 12 | 10 | 0 | 36 |
| total | 22 | 21 | 20 | 39 | 19 | 18 | 21 | 160 |

| id | name | cc | status | registry | tranche | why |
|---|---|---|---|---|---|---|
| BO-R13 | El Deber | bo | ACTIVE | registered | A | in the plan of in9b (2026-12-20); no later finding against it |
| BO-R02 | Los Tiempos | bo | ACTIVE | registered | A | in the running wave in10-20261227-72h |
| BO-R03 | Brújula Digital | bo | REGISTERED_TECHNICAL_PROBLEM | registered | N2 | channels current on 2026-11-14, the three article requests answered HTTP 500 |
| BO-R04 | Correo del Sur | bo | KNOWN_UNQUALIFIED | not_in_registry | N2 | portfolio candidate of 2026-12-17, not registered, never probed |
| BO-R21 | El Diario | bo | KNOWN_UNQUALIFIED | proposed | X | proposed registry entry: no evidenced channel |
| BO-R07 | El Potosí | bo | KNOWN_UNQUALIFIED | not_in_registry | N2 | portfolio candidate of 2026-12-17, not registered, never probed |
| BO-R05 | La Patria | bo | KNOWN_UNQUALIFIED | not_in_registry | N2 | portfolio candidate of 2026-12-17, not registered, never probed |
| BO-R08 | Urgente.bo | bo | KNOWN_UNQUALIFIED | not_in_registry | N2 | portfolio candidate of 2026-12-17, not registered, never probed |
| BO-R15 | ERBOL | bo | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| BO-R12 | El Alteño | bo | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| BO-R14 | El Día | bo | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| BO-R09 | El País (Tarija) | bo | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| BO-R10 | La Palabra del Beni | bo | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| BO-R16 | Red Uno | bo | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| BO-R17 | Unitel | bo | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| BO-R11 | Visión 360 | bo | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| BO-R20 | Ahora El Pueblo | bo | HELD_OR_EXCLUDED | not_in_registry | X | delivery: state paper; current official domain and identity open |
| BO-R01 | La Razón | bo | HELD_OR_EXCLUDED | registered | H | delivery access_status: Domainwechsel und Bot-Challenge; keine Probes |
| BO-R06 | Opinión | bo | HELD_OR_EXCLUDED | registered | H | delivery access_status: Bot-Challenge; keine Probes |
| BO-R22 | Página Siete | bo | HELD_OR_EXCLUDED | proposed | X | delivery access_status: Geschlossen; keine Probes |
| BO-R18 | Agencia de Noticias Fides (ANF) | bo | OPERATOR_DECISION | not_in_registry | O | delivery class C, Nachrichtenagentur: Nachrichtenagentur: mögliche Quelle mehrfach übernommener Texte; nicht unbesehen gleichwertig mit Einzelzeitung |
| BO-R19 | Revista Nómadas | bo | OPERATOR_DECISION | not_in_registry | O | delivery class C, Wochenzeitung / Magazin: Umwelt-/Investigativprofil und datierter Artikel; nicht mit Nómada News verwechseln |
| CL-R11 | Cooperativa | cl | ACTIVE | registered | A | in the running wave in10-20261227-72h |
| CL-R14 | La Discusión | cl | ACTIVE | registered | A | in the running wave in10-20261227-72h |
| CL-R16 | La Tercera | cl | ACTIVE | registered | A | in the plan of in9b (2026-12-20); no later finding against it |
| CL-R01 | BioBioChile | cl | REGISTERED_TECHNICAL_PROBLEM | registered | N2 | registered news sitemap stale (newest entry 2025-07-22); the registered feed is on another host and was never requested |
| CL-R21 | El Mercurio | cl | KNOWN_UNQUALIFIED | proposed | X | proposed registry entry: identity open (Emol is not El Mercurio by assumption) |
| CL-R03 | El Mostrador | cl | KNOWN_UNQUALIFIED | not_in_registry | N2 | portfolio candidate of 2026-12-17, not registered, never probed |
| CL-R10 | ADN Radio | cl | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| CL-R04 | Diario Chañarcillo | cl | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| CL-R05 | Diario Concepción | cl | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| CL-R12 | El Desconcierto | cl | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| CL-R13 | El Divisadero | cl | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| CL-R06 | El Día | cl | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| CL-R07 | El Observador (Quillota) | cl | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| CL-R08 | El Pingüino | cl | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| CL-R09 | El Rancagüino | cl | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| CL-R15 | La Prensa Austral | cl | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| CL-R02 | The Clinic | cl | HELD_OR_EXCLUDED | registered | H | delivery access_status: Bot-Challenge seit 28.11; keine Probes |
| CL-R17 | 24 Horas (TVN) | cl | OPERATOR_DECISION | not_in_registry | O | delivery class C, TV-Webredaktion: Öffentliches TV-Angebot; Video-/Interviewtexte nur bei eigenständigem redaktionellem BODY |
| CL-R18 | CIPER | cl | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Investigatives Langformat, Mitgliederangebot; nicht repräsentativ für tägliche Nachrichten |
| CL-R19 | El Morrocotudo | cl | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Mi Voz; Bürgerbeiträge professionell redigiert, aber Verfasserpopulation gesondert beurteilen |
| CL-R20 | Interferencia | cl | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Investigativ und analyseorientiert; aktive Subskriptionskampagne; Zugangsprüfung |
| CR-R02 | CRHoy | cr | ACTIVE | registered | A | in the plan of in9b (2026-12-20); no later finding against it |
| CR-R03 | Delfino.cr | cr | ACTIVE | registered | A | in the plan of in9b (2026-12-20); no later finding against it |
| CR-R04 | El Observador CR | cr | ACTIVE | registered | A | in the plan of in9b (2026-12-20); no later finding against it |
| CR-R07 | AmeliaRueda.com | cr | KNOWN_UNQUALIFIED | not_in_registry | N3 | portfolio candidate of 2026-12-17, not registered, never probed |
| CR-R11 | El Guardián | cr | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| CR-R12 | Guana Noticias | cr | NEW | not_in_registry | N3 | no registry entry and no portfolio record before this delivery |
| CR-R13 | La Región | cr | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| CR-R14 | La República | cr | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| CR-R10 | Monumental | cr | NEW | not_in_registry | N3 | no registry entry and no portfolio record before this delivery |
| CR-R15 | Noticias Repretel | cr | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| CR-R16 | PZ Actual | cr | NEW | not_in_registry | N3 | no registry entry and no portfolio record before this delivery |
| CR-R17 | San Carlos Digital | cr | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| CR-R18 | Teletica | cr | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| CR-R08 | Diario Extra | cr | HELD_OR_EXCLUDED | registered | H | delivery access_status: Access Hold respektieren; aktuell nicht in produktiver Gruppe |
| CR-R19 | El Financiero | cr | HELD_OR_EXCLUDED | not_in_registry | X | delivery: subscription with unrestricted access, free share unknown |
| CR-R06 | El Mundo CR | cr | HELD_OR_EXCLUDED | registered | H | delivery access_status: 403 Hold; keine Probes |
| CR-R01 | La Nación | cr | HELD_OR_EXCLUDED | registered | E0 | delivery access_status: SH-2026-12-04-2; Registrierung/Abonnement; keine Probes |
| CR-R09 | La Voz de Guanacaste | cr | HELD_OR_EXCLUDED | not_in_registry | X | delivery: the research tool met a challenge on direct opening; not a hold of this project; a portfolio candidate of 2026-12-17 that is set back |
| CR-R20 | PZ Noticias | cr | HELD_OR_EXCLUDED | not_in_registry | X | delivery: no own current website confirmed; not to be counted twice with PZ Actual |
| CR-R05 | Semanario Universidad | cr | OPERATOR_DECISION | not_in_registry | O | published by the University of Costa Rica: an institution-published outlet (reviewer's judgement; the delivery ranks it A) |
| MX-R04 | El Universal | mx | ACTIVE | registered | Q3 | in the plan of in9b (2026-12-20); no later finding against it |
| MX-R02 | Chiapas Paralelo | mx | QUALIFIED_NOT_ADMITTED | registered | O | technically qualified 2026-12-17; CPD-0064 section 3: may be admitted on proven own-editorial, suitable material; no plan carries it. Open: the operator's admission step, no new request |
| MX-R08 | Animal Político | mx | REGISTERED_TECHNICAL_PROBLEM | registered | N1 | registered channel (legacy http feed) answers an HTTP error; no other channel qualified |
| MX-R03 | El Sol de México | mx | KNOWN_UNQUALIFIED | not_in_registry | N4 | portfolio candidate of 2026-12-17, not registered, never probed |
| MX-R05 | La Jornada Maya | mx | KNOWN_UNQUALIFIED | not_in_registry | N4 | portfolio candidate of 2026-12-17, not registered, never probed |
| MX-R07 | Ríodoce | mx | KNOWN_UNQUALIFIED | not_in_registry | N4 | portfolio candidate of 2026-12-17, not registered, never probed |
| MX-R19 | AM | mx | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| MX-R09 | Aristegui Noticias | mx | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| MX-R10 | Diario de Yucatán | mx | NEW | not_in_registry | N1 | no registry entry and no portfolio record before this delivery |
| MX-R11 | El Debate | mx | NEW | not_in_registry | N1 | no registry entry and no portfolio record before this delivery |
| MX-R20 | El Diario de Chihuahua | mx | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| MX-R12 | El Diario de Juárez | mx | NEW | not_in_registry | N1 | no registry entry and no portfolio record before this delivery |
| MX-R21 | El Heraldo de México | mx | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| MX-R13 | El Imparcial | mx | NEW | not_in_registry | N1 | no registry entry and no portfolio record before this delivery |
| MX-R14 | El Informador | mx | NEW | not_in_registry | N1 | no registry entry and no portfolio record before this delivery |
| MX-R22 | Excélsior | mx | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| MX-R15 | Imagen del Golfo | mx | NEW | not_in_registry | N1 | no registry entry and no portfolio record before this delivery |
| MX-R23 | La Silla Rota | mx | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| MX-R16 | NVI Noticias | mx | NEW | not_in_registry | N1 | no registry entry and no portfolio record before this delivery |
| MX-R24 | Por Esto! | mx | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| MX-R25 | Proceso | mx | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| MX-R17 | Pulso Diario de San Luis | mx | NEW | not_in_registry | N1 | no registry entry and no portfolio record before this delivery |
| MX-R26 | SinEmbargo | mx | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| MX-R18 | Vanguardia | mx | NEW | not_in_registry | N1 | no registry entry and no portfolio record before this delivery |
| MX-R27 | ZETA | mx | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| MX-R34 | El Norte | mx | HELD_OR_EXCLUDED | not_in_registry | X | delivery: subscription offer documented, free access not evidenced |
| MX-R35 | El Siglo de Torreon | mx | HELD_OR_EXCLUDED | registered | H | delivery access_status: Bot-Challenge/403; keine Probes |
| MX-R36 | El Sur de Acapulco | mx | HELD_OR_EXCLUDED | not_in_registry | X | delivery: the research tool reports a robots.txt block; not a hold of this project |
| MX-R37 | La Jornada | mx | HELD_OR_EXCLUDED | registered | H | delivery access_status: Bot-Challenge/403; keine Probes |
| MX-R38 | Milenio | mx | HELD_OR_EXCLUDED | registered | H | delivery access_status: Bot-Challenge/403; keine Probes |
| MX-R01 | Noroeste | mx | HELD_OR_EXCLUDED | registered | X | delivery access_status: 18/21 not free; akzeptieren |
| MX-R39 | Reforma | mx | HELD_OR_EXCLUDED | not_in_registry | X | delivery: subscription model, no free sample evidenced |
| MX-R28 | Amapola | mx | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Relevante südliche Redaktion; menschenrechtlicher und sozialer Fokus, Kooperation prüfen |
| MX-R29 | El Economista | mx | OPERATOR_DECISION | not_in_registry | O | delivery class C, Tageszeitung / Zeitung: Wirtschaftsprofil; Fachregister getrennt, Zugangsmodell prüfen |
| MX-R30 | El Financiero | mx | OPERATOR_DECISION | not_in_registry | O | delivery class C, Tageszeitung / Zeitung: Wirtschaftsprofil, nationale Politik; als Fach-/Wirtschaftsstratum prüfen |
| MX-R31 | Expansión México | mx | OPERATOR_DECISION | not_in_registry | O | delivery class C, Wirtschaftsmedium: Reserve; fachliche Eignung und aktuellen Origin klären |
| MX-R32 | Perimetral | mx | OPERATOR_DECISION | not_in_registry | O | delivery class C, Wochenzeitung / Magazin: Selbstbeschreibung Wochenmedium mit Gründerfinanzierung; Fokus Menschenrechte/Region und Audio |
| MX-R33 | Pie de Página | mx | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Regionale Netzwerkberichterstattung; Originalität, gemeinsame Autoren und Partnerreprints erfassen |
| MX-R06 | ZonaDocs | mx | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Schon bekannt; investigativ; MediosAliados und Opinion markiert; Jahresarchiv belegt |
| NI-R05 | Confidencial | ni | ACTIVE | registered | A | in the plan of in9b (2026-12-20); no later finding against it |
| NI-R02 | Nicaragua Investiga | ni | ACTIVE | registered | A | in the running wave in10-20261227-72h |
| NI-R03 | Artículo 66 | ni | HELD_OR_EXCLUDED | registered | H | delivery access_status: Bot-Challenge; keine Probes |
| NI-R04 | Despacho 505 | ni | HELD_OR_EXCLUDED | registered | H | delivery access_status: Rate-Limit; keine Probes |
| NI-R08 | El 19 Digital | ni | HELD_OR_EXCLUDED | registered | H | delivery access_status: Bot-Challenge; keine Probes; staatliche Kategorie |
| NI-R01 | La Prensa | ni | HELD_OR_EXCLUDED | registered | H | delivery access_status: Domainwechsel und Bot-Challenge auf robots; keine Probes |
| NI-R19 | República 18 | ni | HELD_OR_EXCLUDED | not_in_registry | X | delivery: current primary activity not found |
| NI-R10 | 100% Noticias | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, TV-Webredaktion: Ehem. TV, heute digitales Exilmedium, Leitung Costa Rica; eigenständige Texte und Domainhistorie prüfen |
| NI-R11 | Agenda Propia Nicaragua | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Transnational; narrative und feministische Redaktion, Eigenproduktion und aktuell belegte Frequenz offen |
| NI-R12 | Canal 4 | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, TV-Webredaktion: RSF dokumentiert Familienkontrolle; keine unabhängige Replikation neben TN8/El 19 Digital |
| NI-R13 | Darío Medios Internacional | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, Radio-Webredaktion: Exil/Transnational; eigener datierter Text-Index, heutiger Redaktionssitz offen |
| NI-R06 | Divergentes | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Bekannt; investigativer Exiljournalismus, Nicaragua-Ressort klar; regionaler Autor-/Sprachfilter |
| NI-R14 | La Lupa Feminista | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Exil und thematisches Genderprofil; datierte Beiträge sichtbar; separates Stratum |
| NI-R15 | La Mesa Redonda | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Exilmedium laut RSF, aktuelle Nachrichten und paginierte nationales-Rubrik; Herkunft und Wiederverwendung prüfen |
| NI-R09 | Mosaico CSI | ni | OPERATOR_DECISION | not_in_registry | O | exile status and location of the newsroom unknown (delivery); Nicaraguan outlet |
| NI-R16 | Nicaragua Actual | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Im Exil 2019 gegründet, kostenlose Inhalte laut Redaktion; Text vs Video; Standort offen |
| NI-R07 | Onda Local | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Bekannt; lokale Perspektive, Umwelt, Gender, indigene/afrodescendente Gruppen; Ursprünge CINCO, heutiger Standort offen |
| NI-R17 | Radio Vos | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, Radio-Webredaktion: Feministische Community-Radio-Texte; professionellen BODY, Autorherkunft und redaktionelle Kontinuität abgrenzen |
| NI-R18 | TN8 | ni | OPERATOR_DECISION | not_in_registry | O | delivery class C, TV-Webredaktion: RSF ordnet Canal 8 Regierung/Familie zu; inländische staatsnahe Sprache getrennt, PR-/Syndikation trennen |
| SV-R04 | Diario Co Latino | sv | ACTIVE | registered | Q2 | in the running wave in10-20261227-72h |
| SV-R01 | Diario El Mundo | sv | ACTIVE | registered | A | in the running wave in10-20261227-72h |
| SV-R10 | El Diario de Hoy | sv | ACTIVE | registered | A | in the plan of in9b (2026-12-20); no later finding against it |
| SV-R07 | Periódico El País (Santa Ana) | sv | KNOWN_UNQUALIFIED | not_in_registry | N2 | portfolio candidate of 2026-12-17, not registered, never probed |
| SV-R09 | ContraPunto | sv | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| SV-R11 | El Salvador Times | sv | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| SV-R12 | TCS Ahora | sv | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| SV-R02 | La Prensa Gráfica | sv | HELD_OR_EXCLUDED | registered | H | delivery access_status: WAF 403 und Disallow; keine Probes |
| SV-R13 | ARPAS | sv | OPERATOR_DECISION | not_in_registry | O | delivery class C, Radio-Webredaktion: Radioverbund; Community-Perspektive, professionelle Textproduktion und Eigenanteil gesondert klären |
| SV-R05 | Diario El Salvador | sv | OPERATOR_DECISION | not_in_registry | O | delivery class C, Tageszeitung / Zeitung: Bekannt; staatliches Tagesmedium (EDN); eigenes institutionelles Stratum, nicht als unabhängige Stimme zählen |
| SV-R08 | Diario La Huella | sv | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Schon im Portfolio; hohe Nähe zu Regierungsmitteilungen als Stichprobenhypothese, Besitz und Eigenproduktion klären |
| SV-R14 | Diario La Página | sv | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Datierte Monatsliste; politisch-institutionelle Verflechtung und PR-Anteile vor Aufnahme klären |
| SV-R15 | Disruptiva | sv | OPERATOR_DECISION | not_in_registry | O | delivery class C, Wochenzeitung / Magazin: Universitätsgebundenes Wissenschaftsmagazin; aktuell journalistische Produktion nicht verifiziert, Fachstratum |
| SV-R03 | El Faro | sv | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Bekannt; 1998 in San Salvador gegründet, Fundación Periódica in CR, zentralamerikanisches Profil; Texte länderspezifisch und monatliche Editionen prüfen |
| SV-R16 | FOCOS | sv | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Redaktion 2025 nach Costa Rica verlagert; regionale Berichterstattung, Artikel-/Videoabgrenzung |
| SV-R17 | GatoEncerrado | sv | OPERATOR_DECISION | not_in_registry | O | delivery class C, Wochenzeitung / Magazin: Unabhängige Nonprofit-Redaktion laut Selbstbeschreibung, Investigativprofil; Kooperationsduplikate/Exil prüfen |
| SV-R06 | Revista Factum | sv | OPERATOR_DECISION | not_in_registry | O | delivery class C, Wochenzeitung / Magazin: Bekannt; investigativer Kollektivjournalismus; aktuelle Kontinuität und Exilstatus klären |
| SV-R18 | Voz Pública | sv | OPERATOR_DECISION | not_in_registry | O | delivery class C, Digitalnachrichten: Fact-checking und marginalisierte Perspektiven; Spezialprofil, aktuelle Frequenz offen |
| UY-R01 | El Telégrafo (Paysandú) | uy | ACTIVE | registered | Q1 | in the running wave in10-20261227-72h |
| UY-R09 | Montevideo Portal | uy | ACTIVE | registered | Q2 | in the plan of in9b (2026-12-20); no later finding against it |
| UY-R03 | Diario Cambio | uy | REGISTERED_TECHNICAL_PROBLEM | registered | Q1 | no date statement on the page: 44 of 44 held in in9b; the wave document of 2026-12-26 drops it from plans until a date source exists |
| UY-R06 | El Observador Uruguay | uy | REGISTERED_TECHNICAL_PROBLEM | registered | E0 | a candidate rule misreads a hidden template; the drafted rule let advertorials through and was not adopted; no request needed |
| UY-R04 | Búsqueda | uy | KNOWN_UNQUALIFIED | not_in_registry | N4 | portfolio candidate of 2026-12-17, not registered, never probed |
| UY-R02 | Caras y Caretas | uy | KNOWN_UNQUALIFIED | not_in_registry | N2 | portfolio candidate of 2026-12-17, not registered, never probed |
| UY-R15 | Correo de Punta del Este | uy | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| UY-R10 | Diario Atlas | uy | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| UY-R11 | Diario Crónicas (Mercedes) | uy | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| UY-R16 | Diario La Noticia | uy | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| UY-R17 | Diario Norte | uy | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| UY-R12 | El Acontecer | uy | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| UY-R18 | El Pueblo | uy | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| UY-R13 | Hoy Canelones | uy | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| UY-R14 | La Prensa | uy | NEW | not_in_registry | N2 | no registry entry and no portfolio record before this delivery |
| UY-R19 | Subrayado | uy | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| UY-R20 | Telenoche | uy | NEW | not_in_registry | N4 | no registry entry and no portfolio record before this delivery |
| UY-R07 | El País Uruguay | uy | HELD_OR_EXCLUDED | registered | H | delivery access_status: Bot-Challenge; keine Probes |
| UY-R08 | LARED21 / La República | uy | HELD_OR_EXCLUDED | proposed | X | delivery access_status: Identität und Kanal offen; kein Abruf |
| UY-R21 | La Mañana | uy | HELD_OR_EXCLUDED | not_in_registry | X | delivery: no current primary evidence of publication |
| UY-R05 | La diaria | uy | HELD_OR_EXCLUDED | registered | E0 | delivery access_status: Registration/Subscriber-Walls; nicht erneut abrufen |

## 8. Qualification shortlist

A proposal for later live qualification. 'first_checks' are route hypotheses, never requested. Nicaragua has no shortlist entry: every remaining Nicaraguan candidate awaits a population decision or is held.

### mx

| # | name | registry | step | first checks | known | risks |
|---|---|---|---|---|---|---|
| 1 | Chiapas Paralelo | registered | ADMISSION_DECISION | no request: operator admission decision on the existing evidence | registered, technically qualified 2026-12-17; 36 listed October/November candidates never requested (wave document 2026-12-26) | special stratum, own-editorial share to be shown per material (CPD-0064) |
| 2 | Diario de Yucatán | not_in_registry | REGISTER_THEN_QUALIFY | section listing; https://www.yucatan.com.mx/noticias | Grupo Megamedia; listing opened by the research tool; Yucatan | two time statements on the list (published / updated); no feed known |
| 3 | El Imparcial | not_in_registry | REGISTER_THEN_QUALIFY | Sonora section listing; https://www.elimparcial.com/son/sonora/ | Impresora y Editorial Hermosillo; Sonora | several regional editions on one host: isolate Sonora; agency and group bylines |
| 4 | NVI Noticias | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://www.nvinoticias.com/ | Editorial Golfo Pacifico; Oaxaca | current control of the group unknown; press releases |
| 5 | Pulso Diario de San Luis | not_in_registry | REGISTER_THEN_QUALIFY | San Luis Potosi section listing; https://pulsoslp.com.mx/slp | Editora Mival; dated articles with authors | ownership group unknown; regional breadth to be shown |
| 6 | Imagen del Golfo | not_in_registry | REGISTER_THEN_QUALIFY | latest-news listing; https://imagendelgolfo.mx/ultimas-noticias | Imagen del Golfo Multimedios; Veracruz | one operator for three hosts; press-release share |
| 7 | El Diario de Juárez | not_in_registry | REGISTER_THEN_QUALIFY | Juarez section listing; https://eldiariodejuarez.mx/seccion/juarez/ | Publicaciones Paso del Norte; named local reporters | diario.mx identity and the Chihuahua interlink to settle first |
| 8 | El Debate | not_in_registry | REGISTER_THEN_QUALIFY | Sinaloa section listing; https://www.debate.com.mx/sinaloa-t640668 | Empresas El Debate; Sinaloa | multiple city editions on one host; possible takeover share; same region as Noroeste |
| 9 | Vanguardia | not_in_registry | REGISTER_THEN_QUALIFY | news listing; https://vanguardia.com.mx/noticias | Grupo Editorial Coahuila; Saltillo | carries Reforma material: separate foreign sources |
| 10 | Animal Político | registered | QUALIFY_REGISTERED | channel replacement: identity of the other host first, then a current feed or listing; https://grupoanimal.mx/noticias; http://www.animalpolitico.com/feed/ | registered; national digital newsroom | legacy http feed fails; the listed route is on grupoanimal.mx |
| 11 | El Informador | not_in_registry | POLICY_CHECK_THEN_REGISTER | terms-of-use review before any request; then RSS overview and hemeroteca; https://www.informador.mx/pages/rss.html; https://hemeroteca.informador.com.mx/ | Union Editorialista; Guadalajara; archive host evidenced | explicit reuse restrictions in the terms (CPD-0017): may end the candidacy |
| 12 (reserve) | Aristegui Noticias | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://www.aristeguinoticias.com/ | national digital newsroom (publisher index only) | separate text from radio/video and agency material |
| 13 (reserve) | El Sol de México | not_in_registry | REGISTER_THEN_QUALIFY | path-scoped tag listings on oem.com.mx; https://oem.com.mx/elsoldemexico/tags/temas/oem | portfolio candidate since 2026-12-17; OEM | shared platform: identity by path; one voice, not the group's editions |

### cl

| # | name | registry | step | first checks | known | risks |
|---|---|---|---|---|---|---|
| 1 | BioBioChile | registered | QUALIFY_REGISTERED | registered sitemap index, then the registered feed after a policy check; https://www.biobiochile.cl/sitemap.xml; https://feeds.feedburner.com/radiobiobio/NNeJ | registered; news sitemap stale | feed on another host; radio origin |
| 2 | El Día | not_in_registry | REGISTER_THEN_QUALIFY | desk: find a listing or feed; the delivery carries none | Antonio Puga y Compania; La Serena; one article readable | BioBioChile cooperation |
| 3 | Diario Concepción | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://www.diarioconcepcion.cl/?lang=es | company of the Universidad de Concepcion; Biobio | institutional ownership: confirm that it is a general daily |
| 4 | El Rancagüino | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://www.elrancaguino.cl/ | Sociedad Informativa Regional; Rancagua; dated article readable | paper and digital offers differ |
| 5 | El Pingüino | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://www.elpinguino.com/ | Patagonica Publicaciones; Punta Arenas | BioBioChile cooperation |
| 6 | El Observador (Quillota) | not_in_registry | REGISTER_THEN_QUALIFY | desk: find a listing or feed; the delivery carries none | Empresa Periodistica El Observador; Quillota | name shared with Costa Rican and Uruguayan titles |
| 7 | Diario Chañarcillo | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://www.chanarcillo.cl/ | Atacama; company change notice of November 2026 | ownership open; press releases |
| 8 | El Mostrador | not_in_registry | REGISTER_THEN_QUALIFY | access first: direct opening failed for the research tool; https://www.elmostrador.cl/noticias/pais/ | portfolio candidate; national digital | cause of the failure unknown; a challenge ends it |

### uy

| # | name | registry | step | first checks | known | risks |
|---|---|---|---|---|---|---|
| 1 | El Acontecer | not_in_registry | REGISTER_THEN_QUALIFY | desk: find a listing or feed; the delivery carries none | Durazno; OPI member; free news by its terms | automation terms and owner open |
| 2 | Diario Atlas | not_in_registry | REGISTER_THEN_QUALIFY | Melo section listing; https://atlasdiario.com.uy/category/melo/ | Cerro Largo; OPI member | owner unknown |
| 3 | Diario Crónicas (Mercedes) | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://www.diariocronicas.com.uy/ | Soriano; daily dated local reports (publisher index) | not the business weekly Cronicas; press releases |
| 4 | La Prensa | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://laprensa.com.uy/ | Salto; OPI member | dates and authors to be seen on articles |
| 5 | Hoy Canelones | not_in_registry | REGISTER_THEN_QUALIFY | paginated category listing; https://hoycanelones.com.uy/?cat=2&page=2 | Canelones; OPI member | owner unknown |
| 6 | Caras y Caretas | not_in_registry | REGISTER_THEN_QUALIFY | section listings; https://www.carasycaretas.com.uy/politica; https://www.carasycaretas.com.uy/interior/ | portfolio candidate; news weekly or magazine | opinion mix; not CARAS lifestyle |
| 7 | El Observador Uruguay | registered | OFFLINE_RULE | offline only: candidate rule from preserved bytes | registered; 141 declared-free pages preserved would pass | the drafted rule leaked advertorials |

### sv

| # | name | registry | step | first checks | known | risks |
|---|---|---|---|---|---|---|
| 1 | Periódico El País (Santa Ana) | not_in_registry | REGISTER_THEN_QUALIFY | category listing; the feed is third-party evidenced and is confirmed first; https://elpais.com.sv/category/actualidad/; https://elpais.com.sv/feed | portfolio candidate; Santa Ana | press-release and event texts |
| 2 | ContraPunto | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://www.contrapunto.com.sv/ | national digital; dated articles | strong share of government notices; independence to be checked |
| 3 | TCS Ahora | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://www.tcsahora.com/ | written news portal of TCS | broadcaster: original written body to be shown |
| 4 | El Salvador Times | not_in_registry | REGISTER_THEN_QUALIFY | desk: find a listing or feed; the delivery carries none | one article seen (AMP) | canonical address and own production open |

### bo

| # | name | registry | step | first checks | known | risks |
|---|---|---|---|---|---|---|
| 1 | El País (Tarija) | not_in_registry | REGISTER_THEN_QUALIFY | desk: find a listing or feed; the delivery carries none | Boqueron Multimedia; dated article with byline | quotes radio and video sources |
| 2 | La Palabra del Beni | not_in_registry | REGISTER_THEN_QUALIFY | desk: find a listing or feed; the delivery carries none | Editorial Tiempos del Beni; own editorial council | volume unknown; syndication open |
| 3 | Correo del Sur | not_in_registry | REGISTER_THEN_QUALIFY | local section page; https://correodelsur.com/local | portfolio candidate; Sucre; readable dated article | Editora del Sur: counts once with El Potosi |
| 4 | La Patria | not_in_registry | REGISTER_THEN_QUALIFY | national-focus section page; https://lapatria.bo/enfoque-nacional/ | portfolio candidate; Oruro | print edition and HTML to keep apart |
| 5 | El Potosí | not_in_registry | REGISTER_THEN_QUALIFY | local section, then the dated hemeroteca (backfill needs its own authorization); https://elpotosi.net/local/; https://elpotosi.net/hemeroteca/local/20260615 | portfolio candidate; dated archive address evidenced | same publisher as Correo del Sur |
| 6 | Brújula Digital | registered | QUALIFY_REGISTERED | bounded recheck of the registered channels, only if authorised; https://brujuladigital.net/rss.xml; https://brujuladigital.net/sitemap-news.xml | registered; channels current 2026-11-14 | article requests answered HTTP 500 |
| 7 | Visión 360 | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://www.vision360.bo/ | Periodismo Digital Visiomun360; national digital | owner unknown; partner content |
| 8 | Urgente.bo | not_in_registry | REGISTER_THEN_QUALIFY | topic section page; https://www.urgente.bo/tendencias | portfolio candidate; supplies Opinion | supplier relation: deduplicate |

### cr

| # | name | registry | step | first checks | known | risks |
|---|---|---|---|---|---|---|
| 1 | Semanario Universidad | not_in_registry | ADMISSION_DECISION | no request: admission decision first (institution-published weekly); then paginated listing; https://semanariouniversidad.com/ultima-hora/ | portfolio candidate; University of Costa Rica; broad weekly | institutional publisher; campus and press texts; weekly volume |
| 2 | AmeliaRueda.com | not_in_registry | REGISTER_THEN_QUALIFY | news listing; https://ameliarueda.com/noticias-costa-rica | portfolio candidate; dated texts | agency items and galleries |
| 3 | Monumental | not_in_registry | REGISTER_THEN_QUALIFY | politics category listing; https://www.monumental.co.cr/category/nacionales/politica/ | Grupo Repretel radio newsroom | count once with Noticias Repretel |
| 4 | PZ Actual | not_in_registry | REGISTER_THEN_QUALIFY | homepage listing; https://pzactual.com/ | Perez Zeledon; small team documented | identity against PZ Noticias; press releases |
| 5 | Guana Noticias | not_in_registry | REGISTER_THEN_QUALIFY | latest-news listing; https://guananoticias.com/latest-news/ | Guanacaste; alternative to La Voz de Guanacaste | promotional mix; newsroom to be identified |

