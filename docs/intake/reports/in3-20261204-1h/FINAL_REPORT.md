# Intake in3-20261204-1h — final report

Written by the finalizer from the intake's evidence. No number here was typed by hand: each is in `receipt.json` or `measurement.json` beside this file.

## Outcome

- Outcome: **COMPLETED**
- Started 2026-12-04T14:48:51.563684Z, deadline 2026-12-04T15:48:51.563684Z, finalized 2026-12-04T15:56:08.642948Z (UTC)
- Cycles 4, acquisition runs 4, restarts of the controller 0, outlet errors on record 0
- Verification: **PASS**
- Disarming: `external_acquisition` is `disabled` in the file, in HEAD and on origin/main

## Scope and budgets

- Plan: 20 outlets (20 tier A, 0 tier B), 33 channels, 19 countries; policy `canary/2026-10-10.1`
- Requests: 79 of at most 400 (3 item, 76 other)
- Per outlet at most 12 item requests (12 in an hour), per origin 12

## Verification

| Check | Status | Detail |
|---|---|---|
| `nothing_left_open` | PASS | 0 open packs with content |
| `every_answer_is_raw_preserved` | PASS | 71 RAW_PRESERVED of 71 answers with a body |
| `preservation_readback_and_fixity` | PASS | 71 bodies read back from the preservation root; all verify |
| `raw_preserved_matches_verified_bytes` | PASS | 71 of 71 RAW_PRESERVED answers have verified preserved bytes |
| `recovery_diagnosis` | PASS | CLEAN; masters of this intake re-hashed on the root: 20; identity tables: self-consistency (the rebuild against the root is the separate audit) |
| `budget_respected` | PASS | 79 requests of 400; the most for one outlet 1 of 12 |
| `no_request_after_the_deadline` | PASS | 0 requests started at or after 2026-12-04T15:48:51.563684Z |

## What was fetched

- Item pages requested 3, answered 2xx 3, technically usable under the experimental extractor 3
- Of the 2xx pages: 3 first listed during the intake and dated inside its window; 0 first listed in a later poll without a date; the rest is stock or older
- Candidates first listed during the intake, by class: {"first_poll_undated": 153, "new_dated_in_window": 3, "older_than_window": 2526}
- Outlets with at least one 2xx item page: 3 of 20
- Answers by class: {"200": 71}

A URL found for the first time is not thereby an article published during the intake. Only the two classes named above say *new*; see `novelty_classes` in the measurement.

## By country

| Country | Outlets | With 2xx pages | Item requests | 2xx | New, dated in window | New, undated | Technically usable |
|---|---|---|---|---|---|---|---|
| ar | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| bo | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| cl | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| co | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| cr | 1 | 1 | 1 | 1 | 1 | 0 | 1 |
| cu | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| do | 1 | 1 | 1 | 1 | 1 | 0 | 1 |
| ec | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| es | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| gt | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| hn | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| mx | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| ni | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| pa | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| pe | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| py | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| sv | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| uy | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| ve | 1 | 1 | 1 | 1 | 1 | 0 | 1 |

## By outlet

| Outlet | Tier | Item requests | 2xx | New, dated | New, undated | Usable | Median body characters | Without a flag | Held |
|---|---|---|---|---|---|---|---|---|---|
| ar_clarin | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| ar_infobae | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| bo_el_deber | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| cl_la_tercera | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| co_semana | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| cr_la_nacion | A | 1 | 1 | 1 | 0 | 1 | 2737 | 1 |  |
| cu_havanatimes | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| do_listin_diario | A | 1 | 1 | 1 | 0 | 1 | 1961 | 1 |  |
| ec_primicias | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| es_el_mundo | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| gt_prensa_libre | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| hn_criterio (watched) | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| mx_el_universal (watched) | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| ni_confidencial (watched) | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| pa_midiario | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| pe_elperuano (watched) | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| py_ultima_hora | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| sv_el_diario_de_hoy | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| uy_ladiaria | A | 0 | 0 | 0 | 0 | 0 | — | 0 |  |
| ve_el_nacional | A | 1 | 1 | 1 | 0 | 1 | 2292 | 1 |  |

## Automated anomaly flags

Flagger `intake-anomaly-flags/1`: mechanical hints from the URL and the extraction's measurements. A flag is a reason to look, not a judgement; no page was removed.


## Holds that arose

- none

## What this is not

counts of one bounded intake under an experimental extractor; flags are mechanical hints, not labels a person gave; no statement about an outlet's output, about the press of a country or about suitability for a release.
