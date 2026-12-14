# Intake in5-20261214-72h — final report

Written by the finalizer from the intake's evidence. No number here was typed by hand: each is in `receipt.json` or `measurement.json` beside this file.

## Outcome

- Outcome: **PARTIAL**
- Started 2026-12-11T08:41:36.897879Z, deadline 2026-12-14T08:41:36.897879Z, finalized 2026-12-14T14:10:12.588044Z (UTC)
- Cycles 64, acquisition runs 64, restarts of the controller 0, outlet errors on record 0
- Verification: **FAIL**
- Disarming: `external_acquisition` is `disabled` in the file, in HEAD and on origin/main

## Scope and budgets

- Plan: 77 outlets (75 tier A, 2 tier B), 116 channels, 20 countries; policy `canary/2026-10-10.1`
- Requests: 45017 of at most 60000 (38662 item, 6355 other)
- Per outlet at most 720 item requests (360 in an hour), per origin 800

## Verification

| Check | Status | Detail |
|---|---|---|
| `nothing_left_open` | PASS | 0 open packs with content |
| `every_answer_is_raw_preserved` | PASS | 42828 RAW_PRESERVED of 42828 answers with a body |
| `preservation_readback_and_fixity` | FAIL | 42828 bodies read back from the workspace copies that hash to the root's manifests (the masters are re-hashed on the root by the recovery diagnosis); ['pk1-pe_diario_uno-20261213-001: NotPreserved'] |
| `raw_preserved_matches_verified_bytes` | PASS | 42828 of 42828 RAW_PRESERVED answers have verified preserved bytes |
| `recovery_diagnosis` | PASS | CLEAN; masters of this intake re-hashed on the root: 4221; identity tables: self-consistency (the rebuild against the root is the separate audit) |
| `budget_respected` | PASS | 45017 requests of 60000 in all; the most in any 24 h 17489 of 20000; transport calls of one outlet 750 of 900; transport calls of one origin 750 of 1000; item requests of one outlet 717 of 720; item requests of one origin 717 of 800 |
| `every_run_is_delivered` | PASS | 64 of 64 runs published as units; without one: none |
| `no_request_after_the_deadline` | PASS | 0 requests started at or after 2026-12-14T08:41:36.897879Z |

## What was fetched

- Item pages requested 37481, answered 2xx 37141, technically usable under the experimental extractor 36873
- Of the 2xx pages: 14462 first listed during the intake and dated inside its window; 12 first listed in a later poll without a date; the rest is stock or older
- Candidates first listed during the intake, by class: {"first_poll_undated": 30, "new_dated_in_window": 14897, "new_undated_later_poll": 73, "older_than_window": 47858}
- Outlets with at least one 2xx item page: 74 of 77
- Answers by class: {"200": 42481, "301": 77, "302": 3, "308": 210, "403": 1, "404": 50, "429": 3, "502": 2, "503": 1, "failed:body_limit_exceeded": 21, "failed:connection_error": 1, "failed:redirect_limit_exceeded": 4, "failed:timeout": 30}

A URL found for the first time is not thereby an article published during the intake. Only the two classes named above say *new*; see `novelty_classes` in the measurement.

## By country

| Country | Outlets | With 2xx pages | Item requests | 2xx | New, dated in window | New, undated | Technically usable |
|---|---|---|---|---|---|---|---|
| ar | 6 | 6 | 4784 | 4542 | 3385 | 0 | 4542 |
| bo | 2 | 2 | 631 | 555 | 223 | 0 | 554 |
| cl | 3 | 3 | 1247 | 1247 | 554 | 0 | 1247 |
| co | 5 | 5 | 3059 | 3055 | 1250 | 0 | 3055 |
| cr | 1 | 1 | 847 | 847 | 261 | 0 | 847 |
| cu | 3 | 3 | 606 | 606 | 60 | 0 | 606 |
| do | 4 | 4 | 2720 | 2718 | 940 | 0 | 2718 |
| ec | 5 | 4 | 1738 | 1738 | 612 | 0 | 1738 |
| es | 5 | 5 | 3242 | 3236 | 1362 | 0 | 3235 |
| gt | 5 | 5 | 1922 | 1921 | 377 | 0 | 1921 |
| hn | 5 | 4 | 2568 | 2567 | 356 | 0 | 2384 |
| mx | 1 | 1 | 1048 | 1047 | 540 | 0 | 1043 |
| ni | 3 | 3 | 333 | 333 | 55 | 0 | 333 |
| pa | 7 | 6 | 2336 | 2336 | 635 | 0 | 2274 |
| pe | 6 | 6 | 1722 | 1721 | 622 | 0 | 1721 |
| pr | 3 | 3 | 1337 | 1334 | 349 | 12 | 1334 |
| py | 4 | 4 | 2991 | 2991 | 1882 | 0 | 2974 |
| sv | 2 | 2 | 563 | 562 | 118 | 0 | 562 |
| uy | 3 | 3 | 2197 | 2195 | 416 | 0 | 2195 |
| ve | 4 | 4 | 1590 | 1590 | 465 | 0 | 1590 |

## By outlet

| Outlet | Tier | Item requests | 2xx | New, dated | New, undated | Usable | Median body characters | Without a flag | Held |
|---|---|---|---|---|---|---|---|---|---|
| ar_clarin | A | 1060 | 1060 | 942 | 0 | 1060 | 2902 | 934 |  |
| ar_el_tribuno | A | 348 | 348 | 152 | 0 | 348 | 3200 | 348 |  |
| ar_infobae | A | 622 | 622 | 84 | 0 | 622 | 6073 | 622 |  |
| ar_la_nacion | A | 1470 | 1470 | 1470 | 0 | 1470 | 425 | 214 |  |
| ar_perfil | A | 797 | 555 | 375 | 0 | 555 | 4819 | 508 |  |
| ar_rio_negro | A | 487 | 487 | 362 | 0 | 487 | 5931 | 485 |  |
| bo_el_deber | A | 460 | 385 | 184 | 0 | 384 | 2904 | 380 |  |
| bo_opinion | A | 171 | 170 | 39 | 0 | 170 | 2375 | 169 | an origin of the outlet is held |
| cl_cooperativa | A | 131 | 131 | 88 | 0 | 131 | 1734 | 131 |  |
| cl_la_discusion | A | 71 | 71 | 53 | 0 | 71 | 2510 | 71 |  |
| cl_la_tercera | A | 1045 | 1045 | 413 | 0 | 1045 | 7454 | 1016 |  |
| co_diario_del_huila | A | 78 | 78 | 57 | 0 | 78 | 1484 | 73 |  |
| co_el_espectador | A | 814 | 812 | 374 | 0 | 812 | 4423 | 746 |  |
| co_el_nuevo_siglo | A | 292 | 292 | 84 | 0 | 292 | 3103 | 292 |  |
| co_elpais | A | 443 | 443 | 184 | 0 | 443 | 4984 | 405 |  |
| co_semana | A | 1432 | 1430 | 551 | 0 | 1430 | 1175 | 1287 |  |
| cr_la_nacion | A | 847 | 847 | 261 | 0 | 847 | 2612 | 833 |  |
| cu_14ymedio (watched) | A | 377 | 377 | 43 | 0 | 377 | 725 | 104 |  |
| cu_havanatimes | A | 207 | 207 | 17 | 0 | 207 | 4612 | 207 |  |
| cu_trabajadores | A | 22 | 22 | 0 | 0 | 22 | 3384 | 0 |  |
| do_diario_libre | A | 841 | 841 | 261 | 0 | 841 | 3139 | 820 |  |
| do_el_nacional | A | 460 | 459 | 213 | 0 | 459 | 3176 | 459 |  |
| do_hoy | A | 564 | 563 | 210 | 0 | 563 | 3128 | 559 |  |
| do_listin_diario | A | 855 | 855 | 256 | 0 | 855 | 2738 | 787 |  |
| ec_el_comercio | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| ec_el_mercurio | A | 82 | 82 | 62 | 0 | 82 | 1331 | 21 |  |
| ec_el_universo | B | 713 | 713 | 347 | 0 | 713 | 3016 | 680 |  |
| ec_la_republica_ec | A | 59 | 59 | 37 | 0 | 59 | 2675 | 59 |  |
| ec_primicias | A | 884 | 884 | 166 | 0 | 884 | 3322 | 872 |  |
| es_abc | A | 393 | 390 | 262 | 0 | 390 | 5422 | 389 |  |
| es_el_correo | A | 736 | 735 | 264 | 0 | 735 | 4298 | 731 |  |
| es_el_mundo | A | 299 | 297 | 163 | 0 | 297 | 5065 | 294 |  |
| es_eldiario_es | A | 733 | 733 | 235 | 0 | 733 | 5810 | 721 |  |
| es_la_vanguardia | A | 1081 | 1081 | 438 | 0 | 1080 | 4328 | 1065 |  |
| gt_elsiglo | A | 286 | 286 | 10 | 0 | 286 | 5076 | 286 |  |
| gt_emisoras_unidas | A | 96 | 96 | 39 | 0 | 96 | 4426 | 96 |  |
| gt_lahora | A | 163 | 163 | 132 | 0 | 163 | 3681 | 163 |  |
| gt_prensa_libre | A | 1002 | 1001 | 126 | 0 | 1001 | 4374 | 973 |  |
| gt_publinews | A | 375 | 375 | 70 | 0 | 375 | 1858 | 375 |  |
| hn_contracorriente | A | 28 | 28 | 2 | 0 | 28 | 340 | 2 |  |
| hn_criterio (watched) | A | 0 | 0 | 0 | 0 | 0 | — | 0 | an origin of the outlet is held |
| hn_el_heraldo | A | 1002 | 1001 | 260 | 0 | 818 | 1072 | 404 |  |
| hn_hondudiario | A | 1512 | 1512 | 90 | 0 | 1512 | 3670 | 1512 |  |
| hn_radio_progreso | A | 26 | 26 | 4 | 0 | 26 | 3382 | 23 |  |
| mx_el_universal (watched) | A | 1048 | 1047 | 540 | 0 | 1043 | 163 | 4 |  |
| ni_confidencial (watched) | A | 244 | 244 | 15 | 0 | 244 | 882 | 220 |  |
| ni_despacho_505 | A | 39 | 39 | 21 | 0 | 39 | 3023 | 39 | an origin of the outlet is held |
| ni_nicaragua_investiga | A | 50 | 50 | 19 | 0 | 50 | 5216 | 50 |  |
| pa_critica | A | 330 | 330 | 145 | 0 | 330 | 3654 | 330 |  |
| pa_diaadia (watched) | A | 58 | 58 | 34 | 0 | 0 | 0 | 0 |  |
| pa_el_siglo | A | 325 | 325 | 80 | 0 | 325 | 1206 | 280 |  |
| pa_la_prensa | A | 476 | 476 | 137 | 0 | 476 | 4267 | 468 |  |
| pa_metro_libre (watched) | A | 754 | 754 | 157 | 0 | 750 | 32 | 0 |  |
| pa_midiario | A | 393 | 393 | 82 | 0 | 393 | 2003 | 386 |  |
| pa_panama_america | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| pe_diario_los_andes | A | 50 | 50 | 28 | 0 | 50 | 3648 | 50 |  |
| pe_diario_uno | A | 86 | 86 | 68 | 0 | 86 | 2463 | 86 |  |
| pe_diariocorreo | A | 1061 | 1061 | 327 | 0 | 1061 | 2635 | 1057 |  |
| pe_el_buho | A | 103 | 103 | 53 | 0 | 103 | 4140 | 103 |  |
| pe_elperuano (watched) | A | 377 | 376 | 133 | 0 | 376 | 112 | 0 |  |
| pe_la_republica | A | 45 | 45 | 13 | 0 | 45 | 7910 | 45 |  |
| pr_el_nuevo_dia | A | 692 | 689 | 217 | 0 | 689 | 1341 | 656 |  |
| pr_metro_puerto_rico | A | 586 | 586 | 132 | 0 | 586 | 2414 | 586 |  |
| pr_noticel | A | 59 | 59 | 0 | 12 | 59 | 6973 | 59 |  |
| py_abc_color | A | 1341 | 1341 | 1281 | 0 | 1325 | 2233 | 1304 |  |
| py_la_nacion | A | 770 | 770 | 364 | 0 | 770 | 2323 | 760 |  |
| py_noticias_cde | A | 5 | 5 | 5 | 0 | 5 | 2633 | 5 | an origin of the outlet is held |
| py_ultima_hora | A | 875 | 875 | 232 | 0 | 874 | 2699 | 861 |  |
| sv_diario_co_latino | A | 51 | 51 | 33 | 0 | 51 | 4658 | 50 |  |
| sv_el_diario_de_hoy | A | 512 | 511 | 85 | 0 | 511 | 4396 | 498 |  |
| uy_el_observador | A | 728 | 728 | 127 | 0 | 728 | 5547 | 707 |  |
| uy_ladiaria | A | 1144 | 1144 | 112 | 0 | 1144 | 5358 | 1143 |  |
| uy_montevideo_portal | B | 325 | 323 | 177 | 0 | 323 | 2654 | 206 |  |
| ve_correo_del_caroni | A | 71 | 71 | 52 | 0 | 71 | 933 | 69 |  |
| ve_el_nacional | A | 1109 | 1109 | 188 | 0 | 1109 | 2494 | 1075 |  |
| ve_eldiario | A | 192 | 192 | 47 | 0 | 192 | 3950 | 192 |  |
| ve_ultimas_noticias | A | 218 | 218 | 178 | 0 | 218 | 2487 | 213 |  |

## Automated anomaly flags

Flagger `intake-anomaly-flags/1`: mechanical hints from the URL and the extraction's measurements. A flag is a reason to look, not a judgement; no page was removed.

- `author_page_url`: 114
- `duplicate_body_of_other_document`: 2594
- `empty_extraction`: 268
- `front_or_top_level_page_url`: 52
- `gallery_or_video_url`: 468
- `publication_date_unknown`: 410
- `section_or_listing_url`: 1
- `sponsored_url`: 102
- `very_short_text`: 3793

## Holds that arose

- `bo_opinion`: an origin of the outlet is held
- `hn_criterio`: an origin of the outlet is held
- `https://criterio.hn`: rate_limited
- `https://despacho505.com`: rate_limited
- `https://noticiascde.com.py`: rate_limited
- `https://www.opinion.com.bo`: bot_challenge
- `ni_despacho_505`: an origin of the outlet is held
- `py_noticias_cde`: an origin of the outlet is held

## What this is not

counts of one bounded intake under an experimental extractor; flags are mechanical hints, not labels a person gave; no statement about an outlet's output, about the press of a country or about suitability for a release.
