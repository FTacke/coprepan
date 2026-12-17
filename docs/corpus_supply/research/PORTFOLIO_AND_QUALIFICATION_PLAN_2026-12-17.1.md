# Source discovery portfolio and qualification program 2026-12-17.1

**Generated** by `scripts/build_discovery_portfolio.py`; do not edit. Status: **RESEARCH_ONLY, NOT_REGISTERED, NOT_ACTIVATED, NOT_LIVE_VALIDATED**. A reading aid over `config/source_discovery/portfolio/`; the JSON files are the records. Nothing here is a registration, an authorization or a measurement of an outlet. Source of the entries: the research file of 2026-12-17 (`docs/corpus_supply/research/`), whose routes are hypotheses taken from passive research.

## 1. Reconciliation with the repository

26 checks, mismatches: none.

| id | claim | result |
|---|---|---|
| R01 | research file lists 145 distinct known hypotheses | PASS |
| R02 | registry holds 126 outlets | PASS |
| R03 | 114 registry outlets are registered | PASS |
| R04 | the dispositions file has one entry per known hypothesis | PASS |
| R05 | baseline disposition of each hypothesis equals the dispositions file | PASS |
| R06 | baseline registration state equals the registry (126 in, 19 not in) | PASS |
| R07 | 19 hypotheses are not in the registry | PASS |
| R08 | IN5 plan lists 77 outlets | PASS |
| R09 | in_wave_plan equals membership in the IN5 plan | PASS |
| R10 | 37 registered outlets are not in the IN5 plan | PASS |
| R11 | stock: counted BODY words | PASS |
| R12 | stock: documents | PASS |
| R13 | stock: outlets with words | PASS |
| R14 | stock: months | PASS |
| R15 | per-outlet counted BODY words equal the stock result | PASS |
| R16 | scientific holds of the baseline equal config/monitoring/source_holds.json | PASS |
| R17 | October access-hold flags equal the hold list of the readiness file, and each held outlet's origin host is a held origin or carries a held URL | PASS |
| R18 | 17 outlets carry an October access hold | PASS |
| R20 | known_status of each research record equals its baseline hypothesis | PASS |
| R21 | 102 research records, 30 'new_outlet', 70 with a baseline hypothesis | PASS |
| R22 | 203 route objects with 203 distinct urls | PASS |
| R23 | registry_url_match of each route equals presence of the url in a registry channel | PASS |
| R24 | no 'new' source shares an origin host with a known hypothesis or registry outlet | PASS |
| R25 | no 'new' source has the name of a known hypothesis of its own country | PASS |
| R26 | no research record is authorized for requests | PASS |
| R27 | no route is authorized for requests | PASS |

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

| seq | id | name | cc | decision | state | balance | profile tags | approvals |
|---|---|---|---|---|---|---|---|---|
| 1 | CR-R01 | La Nación | cr | SCIENTIFIC_REVIEW_ON_EXISTING_BYTES | SCIENTIFIC_HOLD_ACTIVE | RECOVERY_OF_BYTES_ALREADY_HELD | - | G_SCI |
| 2 | UY-R05 | La diaria | uy | SCIENTIFIC_REVIEW_ON_EXISTING_BYTES | SCIENTIFIC_USABILITY_OPEN | RECOVERY_OF_BYTES_ALREADY_HELD | - | G_SCI |
| 3 | UY-R06 | El Observador Uruguay | uy | SCIENTIFIC_REVIEW_ON_EXISTING_BYTES | SCIENTIFIC_USABILITY_OPEN | RECOVERY_OF_BYTES_ALREADY_HELD | - | G_SCI |
| 4 | ES-R02 | El Mundo | es | SCIENTIFIC_REVIEW_ON_EXISTING_BYTES | SCIENTIFIC_USABILITY_OPEN | RECOVERY_OF_BYTES_ALREADY_HELD | - | G_SCI |

### Q1_PANEL_A - Panel A: general-news titles in the five weakest countries (the report's first twelve, kept)

Owner: Session_D. Rule: P0, general daily or digital news, original editorial text, weakest five countries; special profiles excluded from this panel. Entries 12, live candidates 12, proposed cap total 216.

| seq | id | name | cc | decision | state | balance | profile tags | approvals |
|---|---|---|---|---|---|---|---|---|
| 1 | CR-R02 | CRHoy | cr | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | - | G_LIVE, G_RULE |
| 2 | CR-R03 | Delfino.cr | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CR-R04 | El Observador CR | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | CR-R06 | El Mundo CR | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 5 | UY-R01 | El Telégrafo (Paysandú) | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | HIGH | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_BACKFILL, G_RULE |
| 6 | UY-R03 | Diario Cambio | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 7 | NI-R02 | Nicaragua Investiga | ni | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | MEDIUM | PUBLISHER_BASED_ABROAD | G_LIVE, G_RULE |
| 8 | NI-R01 | La Prensa | ni | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | HIGH | DOMAIN_CHANGE_OPEN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | BO-R02 | Los Tiempos | bo | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | HIGH | - | G_LIVE, G_RULE |
| 10 | BO-R01 | La Razón | bo | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | HIGH | DOMAIN_CHANGE_OPEN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 11 | SV-R01 | Diario El Mundo | sv | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | HIGH | - | G_LIVE, G_RULE |
| 12 | SV-R02 | La Prensa Gráfica | sv | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | HIGH | - | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q2_BREADTH_WEAK5 - Breadth and special strata in the five weakest countries

Owner: Session_D. Rule: after Panel A has shown which channels work; special profiles flagged and never counted as general daily news. Entries 20, live candidates 20, proposed cap total 360.

| seq | id | name | cc | decision | state | balance | profile tags | approvals |
|---|---|---|---|---|---|---|---|---|
| 1 | CR-R05 | Semanario Universidad | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | WEEKLY, UNIVERSITY_SUPPORTED | G_IDENT, G_REG, G_LIVE, G_RULE |
| 2 | CR-R07 | AmeliaRueda.com | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | MULTIMEDIA_NEWSROOM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CR-R09 | La Voz de Guanacaste | cr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | BILINGUAL_REGIONAL, REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | UY-R02 | Caras y Caretas | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | NEWS_MAGAZINE | G_IDENT, G_REG, G_LIVE, G_RULE |
| 5 | UY-R04 | Búsqueda | uy | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | WEEKLY | G_IDENT, G_REG, G_LIVE |
| 6 | UY-R09 | Montevideo Portal | uy | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE, G_RULE |
| 7 | NI-R06 | Divergentes | ni | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | INVESTIGATIVE_OR_LONGFORM, CROSS_COUNTRY_NEWSROOM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 8 | NI-R07 | Onda Local | ni | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | NI-R05 | Confidencial | ni | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE, G_RULE |
| 10 | BO-R03 | Brújula Digital | bo | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | HIGH | - | G_LIVE, G_RULE |
| 11 | BO-R04 | Correo del Sur | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | HIGH | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 12 | BO-R05 | La Patria | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 13 | BO-R07 | El Potosí | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 14 | BO-R08 | Urgente.bo | bo | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 15 | SV-R04 | Diario Co Latino | sv | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | MEDIUM | - | G_LIVE, G_RULE |
| 16 | SV-R03 | El Faro | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | INVESTIGATIVE_OR_LONGFORM, CROSS_COUNTRY_NEWSROOM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 17 | SV-R06 | Revista Factum | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | INVESTIGATIVE_OR_LONGFORM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 18 | SV-R07 | Periódico El País (Santa Ana) | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 19 | SV-R08 | Diario La Huella | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | HIGH | OFFICIAL_COMMUNICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 20 | SV-R05 | Diario El Salvador | sv | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | HIGH | OFFICIAL_COMMUNICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q3_PANEL_B - Panel B: Cuba, Mexico, Puerto Rico, P0 entries

Owner: Session_D. Rule: P0 of the three countries of the second weakest class. Entries 10, live candidates 10, proposed cap total 180.

| seq | id | name | cc | decision | state | balance | profile tags | approvals |
|---|---|---|---|---|---|---|---|---|
| 1 | CU-R01 | Diario de Cuba | cu | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | PUBLISHER_BASED_ABROAD | G_IDENT, G_REG, G_LIVE, G_RULE |
| 2 | CU-R02 | CiberCuba | cu | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | PUBLISHER_BASED_ABROAD, AGGREGATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CU-R03 | 14ymedio | cu | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE, G_RULE |
| 4 | MX-R01 | Noroeste | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 5 | MX-R02 | Chiapas Paralelo | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | REGIONAL_PRESS, SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | MX-R04 | El Universal | mx | ADD_ROUTES_CONCENTRATION_LIMITED | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE |
| 7 | PR-R01 | Metro Puerto Rico | pr | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | SYNDICATION_RISK | G_LIVE, G_RULE |
| 8 | PR-R02 | NotiCel | pr | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE, G_RULE |
| 9 | PR-R03 | Claridad | pr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | WEEKLY, MOVEMENT_ALIGNED | G_IDENT, G_REG, G_LIVE, G_RULE |
| 10 | PR-R04 | Es Noticia PR | pr | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q3B_BREADTH_B - Breadth and special strata in Cuba, Mexico, Puerto Rico

Owner: Session_D. Rule: P1 and P2 entries of the three countries; state, party, exile, movement and non-profit profiles are separate strata. Entries 11, live candidates 11, proposed cap total 198.

| seq | id | name | cc | decision | state | balance | profile tags | approvals |
|---|---|---|---|---|---|---|---|---|
| 1 | CU-R04 | Havana Times en Español | cu | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | COMMUNITY_OR_COLLECTIVE | G_LIVE, G_RULE |
| 2 | CU-R06 | Juventud Rebelde | cu | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | INSTITUTION_LINKED_OPEN | G_LIVE, G_RULE |
| 3 | CU-R05 | Granma | cu | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | MEDIUM | STATE_OR_PARTY_ORGAN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 4 | MX-R08 | Animal Político | mx | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | - | G_LIVE, G_RULE |
| 5 | MX-R03 | El Sol de México | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | MX-R05 | La Jornada Maya | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 7 | MX-R06 | ZonaDocs | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | INVESTIGATIVE_OR_LONGFORM | G_IDENT, G_REG, G_LIVE, G_RULE |
| 8 | MX-R07 | Ríodoce | mx | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | PR-R08 | El Nuevo Día | pr | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE, G_RULE |
| 10 | PR-R05 | Primera Hora | pr | RESOLVE_IDENTITY_THEN_QUALIFY | PROPOSED_IDENTITY_OR_CHANNEL_OPEN | LOW | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 11 | PR-R06 | Centro de Periodismo Investigativo (CPI) | pr | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | NONPROFIT, INVESTIGATIVE_OR_LONGFORM | G_IDENT, G_REG, G_LIVE, G_RULE |

### Q4_DATE_ARCHIVE_C - Date-addressable routes for October and November in the other countries

Owner: Session_D. Rule: entries whose research evidence names a route that carries a date in its address, ordered by the country's October/November deficit; the report's own D3 list also named PA-R01, AR-R01, GT-R01, SV-R01 and PR-R01, whose evidenced routes carry no date, so they stay with their breadth tranches. Entries 3, live candidates 3, proposed cap total 54.

| seq | id | name | cc | decision | state | balance | profile tags | approvals |
|---|---|---|---|---|---|---|---|---|
| 1 | PE-R01 | El Comercio (Peru) | pe | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | - | G_LIVE, G_BACKFILL, G_RULE |
| 2 | EC-R01 | El Comercio (Ecuador) | ec | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | - | G_LIVE, G_BACKFILL, G_RULE |
| 3 | DO-R01 | Diario Libre | do | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE, G_BACKFILL, G_RULE |

### Q5_BREADTH_C - Breadth in the other countries

Owner: Session_D. Rule: remaining entries of the other countries; ordered by country attainment and concentration. Entries 30, live candidates 30, proposed cap total 540.

| seq | id | name | cc | decision | state | balance | profile tags | approvals |
|---|---|---|---|---|---|---|---|---|
| 1 | PE-R02 | La República | pe | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE, G_RULE |
| 2 | PE-R03 | RPP Noticias | pe | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 3 | CL-R01 | BioBioChile | cl | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | BROADCAST_ORIGIN | G_LIVE |
| 4 | CL-R02 | The Clinic | cl | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | - | G_LIVE, G_RULE |
| 5 | CL-R03 | El Mostrador | cl | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 6 | PA-R01 | Panamá América | pa | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | - | G_LIVE, G_RULE |
| 7 | PA-R02 | La Estrella de Panamá | pa | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | - | G_LIVE, G_RULE |
| 8 | PA-R03 | TVN Noticias | pa | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | LOW | BROADCAST_ORIGIN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 9 | CO-R01 | El Colombiano | co | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | REGIONAL_PRESS | G_LIVE, G_RULE |
| 10 | CO-R02 | El Heraldo (Barranquilla) | co | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | LOW | REGIONAL_PRESS, SYNDICATION_RISK | G_IDENT, G_REG, G_LIVE, G_RULE |
| 11 | CO-R03 | Vanguardia (Santander) | co | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | LOW | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 12 | EC-R02 | Expreso | ec | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | - | G_LIVE, G_RULE |
| 13 | EC-R03 | La Hora | ec | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 14 | VE-R01 | Efecto Cocuyo | ve | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | - | G_LIVE, G_RULE |
| 15 | VE-R04 | El Universal (Venezuela) | ve | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | MEDIUM | - | G_LIVE |
| 16 | VE-R02 | El Pitazo | ve | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 17 | VE-R03 | TalCual | ve | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | OPINION_MIXED | G_IDENT, G_REG, G_LIVE |
| 18 | HN-R01 | La Prensa | hn | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | - | G_LIVE, G_RULE |
| 19 | HN-R03 | El Heraldo | hn | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE, G_RULE |
| 20 | ES-R01 | La Voz de Galicia | es | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | MEDIUM | REGIONAL_PRESS | G_IDENT, G_REG, G_LIVE, G_RULE |
| 21 | GT-R03 | La Hora | gt | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE, G_RULE |
| 22 | GT-R01 | Plaza Pública | gt | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | INVESTIGATIVE_OR_LONGFORM, INSTITUTION_LINKED_OPEN | G_IDENT, G_REG, G_LIVE, G_RULE |
| 23 | GT-R02 | Prensa Comunitaria | gt | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | MEDIUM | COMMUNITY_OR_COLLECTIVE | G_IDENT, G_REG, G_LIVE, G_RULE |
| 24 | PY-R03 | ABC Color | py | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | - | G_LIVE |
| 25 | PY-R01 | El Nacional | py | PROPOSE_REGISTRATION_THEN_QUALIFY | NEW_UNREGISTERED | LOW | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 26 | PY-R02 | Diario HOY | py | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | LOW | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 27 | DO-R02 | Acento | do | PROPOSE_REGISTRATION_THEN_QUALIFY | HYPOTHESIS_NOT_IN_REGISTRY | LOW | - | G_IDENT, G_REG, G_LIVE, G_RULE |
| 28 | AR-R01 | Página/12 | ar | QUALIFY_CHANNELS_OF_REGISTERED_OUTLET | REGISTERED_NOT_YET_YIELDING | LOW | - | G_LIVE, G_RULE |
| 29 | AR-R02 | Diario Río Negro | ar | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | REGIONAL_PRESS | G_LIVE, G_RULE |
| 30 | AR-R03 | El Tribuno (Salta) | ar | ADD_ROUTES_TO_PRODUCTIVE_OUTLET | PRODUCTIVE_IN_STOCK | LOW | REGIONAL_PRESS | G_LIVE, G_RULE |

### H_HOLD_RESPECT - Entries under an access hold or an unresolved policy limit

Owner: hold owner. Rule: no probe; the question goes to the hold owner; the research evidence never lifts a hold. Entries 9, live candidates 0, proposed cap total 0.

| seq | id | name | cc | decision | state | balance | profile tags | approvals |
|---|---|---|---|---|---|---|---|---|
| 1 | CR-R08 | Diario Extra | cr | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | TABLOID | G_HOLD |
| 2 | UY-R07 | El País Uruguay | uy | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | - | G_HOLD |
| 3 | NI-R03 | Artículo 66 | ni | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | SYNDICATION_RISK | G_HOLD |
| 4 | NI-R04 | Despacho 505 | ni | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_WAVE | NONE_WHILE_BLOCKED | - | G_HOLD |
| 5 | NI-R08 | El 19 Digital | ni | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | OFFICIAL_COMMUNICATION_PORTAL | G_HOLD |
| 6 | BO-R06 | Opinión | bo | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_WAVE | NONE_WHILE_BLOCKED | SYNDICATION_RISK | G_HOLD |
| 7 | CU-R07 | CubaNet | cu | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_OCTOBER | NONE_WHILE_BLOCKED | PUBLISHER_BASED_ABROAD, NONPROFIT | G_HOLD |
| 8 | PR-R07 | El Vocero | pr | HOLD_RESPECTED_NO_PROBE | POLICY_LIMIT_UNRESOLVED | NONE_WHILE_BLOCKED | - | G_HOLD |
| 9 | HN-R02 | Criterio.hn | hn | HOLD_RESPECTED_NO_PROBE | ACCESS_HOLD_WAVE | NONE_WHILE_BLOCKED | - | G_HOLD |

### X_DEFER - Deferred hypotheses

Owner: operator. Rule: no acquisition; reasons recorded; reopened only by new evidence. Entries 3, live candidates 0, proposed cap total 0.

| seq | id | name | cc | decision | state | balance | profile tags | approvals |
|---|---|---|---|---|---|---|---|---|
| 1 | UY-R08 | LARED21 / La República | uy | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | TITLE_CONTINUITY_OPEN |  |
| 2 | CU-R08 | elTOQUE | cu | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | PUBLISHER_BASED_ABROAD |  |
| 3 | ES-R03 | 20minutos | es | DEFERRED_NO_ACQUISITION | DEFERRED | NONE_WHILE_BLOCKED | - |  |

### Q6_REGISTERED_NOT_RESEARCHED - Registered outlets that were never in a wave plan and are not in the research records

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

