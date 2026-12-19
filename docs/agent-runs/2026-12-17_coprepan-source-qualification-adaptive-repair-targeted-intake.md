# 2026-12-17 — CO.PRE.PAN source qualification, adaptive repair and targeted intake (`in7-20261218-24h`)

```text
Status:              PARTIAL. Qualification, repair, a 24-hour targeted intake, its disarm and its scientific processing are done and
                     measured. PARTIAL because (1) the intake's own verification ended FAIL (one check, a false negative of the finalizer,
                     found and fixed offline, see 6.3), (2) three of its 18 cycles made no item request, (3) 7 of the brief's candidate
                     outlets are blocked or were not admitted, (4) October and November 2026 were hardly opened.
                     It does not claim: that the new outlets are independent or owned as registered (the registration approval is the
                     agent's, to be confirmed by the operator); that qualification articles are in the scientific stock (they are not);
                     that the stock gain is final for the quarter (the quarter runs on); that /6 works (it is offline-tested only).
run_started_at:      first clock reading kept: 2026-12-17T17:40:56+01:00 (qualification canary qa-1, run id); not read at the true start
run_ended_at:        last clock reading before the report: 2026-12-19T03:42:08+01:00 (intake disarmed 03:30:18+01:00)
timezone:            Europe/Berlin
Kind:                implementation + production operation (qualification canaries, one authorised intake) + diagnosis
EXTERNAL_API_USAGE = NONE (no external API). Publisher requests: 224 in three qualification canaries and 7,700 in one intake, all under
                     delegated authorisations (DOA-2026-12-17-1/-2, DIA-2026-12-17-2); no search, no third-party service.
Branch / worktree:   ops/qualification-intake-2026-12-17, worktrees/coprepan/qualify-intake
```

## 1. Operator brief

`CO.PRE.PAN_v3 – Source Qualification, Adaptive Repair & Targeted Intake`: qualify Panel A, Panel B and the four Q6 outlets (26 candidates, regional
general dailies wanted, regional orientation as metadata), prepare registrations within valid approval procedures, repair technical causes and requalify
(no circumvention of access controls, robots, paywalls, rate limits, holds; no extension of scientific criteria to other source types), at most 18 requests
per outlet first and 18 again for one requalification, at most 936 for the 26; then a targeted intake wave of at most 24 h; **whole run at most 8,000 transport
requests including qualification**; target 2,000,000 BODY words per country; frozen plans not manipulated while running; established batch-wise scientific
processing; report on qualified, repaired, blocked and unsuitable sources, requests and yield per outlet, gain per country and month, change in
concentration, remaining deficits, processing status and open decisions. Follow-up order of 2026-12-18: let the wave run unchanged to its end including the
drain, secure complete processing and accounting (word and document gain, country and quarter coverage, waits caused by the synchronous preservation catch-up),
prepare the asynchronous preservation/intake redesign from the measurements without activating it.

## 2. Requests: 7,924 of 8,000

| Part | Transport requests |
|---|---:|
| qualification qa-1 / qa-2 / qr-1 | 48 / 53 / 123 = **224** (of 936) |
| intake `in7-20261218-24h` | **7,700** (5,522 item requests; ceiling 7,700, reached in cycle 18) |
| whole run | **7,924** of 8,000 (measured: request log, receipt) |

## 3. Qualification (offline diagnosis, three canaries)

Full evidence: `docs/intake/qualification/qa_repairs_2026-12-17.md` and the three stored evaluations `qa_evaluation_acq1-…json`.

* **Registered** (agent approval, operator confirmation pending): 14 outlets from the discovery portfolio, one amendment (`bo_lostiempos`), allow rules for 11 outlets,
  14 additional channels of 9 outlets (robots-named sitemaps, first-page listings). 137 outlets in the registry, 128 registered, 9 proposed.
* **Qualified** (existing criteria; dated, extractable Q4 articles in a sample of at most 6 pages): `mx_noroeste`, `sv_diario_el_mundo`, `bo_lostiempos`, `cr_crhoy`,
  `cr_delfino_cr`, `cr_el_mundo`, `uy_el_telegrafo` (day of the OG date unproven), `pr_es_noticia` (sample items were 2025 stock; listing current).
  Listing only, items unverified: `cr_el_observador`, `uy_diario_cambio`.
* **Technically qualified but kept out of the wave** (exile-founded, weekly, movement-aligned or syndication risk; CPD-0019 makes admission an operator judgement):
  `cu_cibercuba`, `mx_chiapas_paralelo`, `pr_claridad`; `cu_diario_de_cuba` blocked by a Cloudflare challenge.
* **Blocked by access controls, not worked around**: `bo_la_razon`, `ni_la_prensa` (bot challenge on the robots address; the second domains `la-razon.com`, `laprensa.com.ni` were
  deliberately not used), `sv_la_prensa_grafica` (WAF 403, Disallow). **Never asked** (offline diagnosis): `cu_5_de_septiembre`, `cu_periodico26` (robots address returns
  HTML), `pa_panama_24_horas` (client-side gate), `ve_analitica` (Cloudflare, Art. 4 reservation).
* **Productive without qualification**: `cu_14ymedio`, `ni_nicaragua_investiga`, `pr_metro_puerto_rico`, `pr_noticel`, `mx_el_universal`.

## 4. Repairs: cause and result

| # | Cause (evidence) | Repair | Result |
|---|---|---|---|
| 1 | A dead feed registered first hid the working sitemaps (`cr_crhoy`: the canary's 8 non-item requests per outlet were spent) | channel disabled in `acquisition_policy.json` | sitemap read in qr-1, `cr_crhoy` qualified, 270 item requests, 77,643 words in the wave |
| 2 | Deep listing pages return the first page again (`cr_el_observador`, `pr_claridad`, `pr_es_noticia`, `uy_diario_cambio`) | deep pages disabled, robots-named sitemaps registered | duplicates stopped; but see 6.4 |
| 3 | No allow rule: listings requested nothing | allow rules from preserved listing bytes, each tested against every same-host link | items requested for 8 outlets |
| 4 | `reject_path_prefixes` match whole path segments only (`/blog-page`) | exact path | rule test green |
| 5 | Plan `in6` listed four held outlets (bot challenge, rate limited) | the start gate stopped before any request; plan `in7` without them | no request to a held origin |
| 6 | An authorisation record is written once | new record `DIA-2026-12-17-2`, `in6` records restored | start possible |
| 7 | Recovery read the CSD cycle log (CRLF, another writer) as damage: workspace DAMAGED | `csd` added to `NOT_THE_ACQUISITIONS` (like `scientific`, `work`, `review`), test extended | start gate CLEAN |
| 8 | The start gate's full diagnosis took 50 to 61 minutes | gate uses `incremental_check.checkpoint` | **no gain this time**: it fell back to the full diagnosis (`Workspace check: CLEAN (full)`), because the last full audit was due; measured |
| 9 | Finalizer reported FAIL for two packs that hold only a FETCH_FAILED answer (never promoted to the root) | offline fix `_holds_no_body` in the worktree, test | not in force for `in7`; receipt stays PARTIAL (see 6.3) |

## 5. The intake `in7-20261218-24h`

Plan: 81 outlets, 128 channels, 20 countries; derived from `in5` plus the 10 qualified outlets, minus `cr_la_nacion`, `co_el_nuevo_siglo` (scientific holds) and the four held
outlets. Started 2026-12-18T00:23:03+01:00 (gates: holds, clean workspace, fresh stock, spool empty, full tests on the arming commit, baseline frozen), deadline
2026-12-19T00:23, last cycle 00:27, finalized 2026-12-19T03:28+01:00, disarmed 03:30 (switch `disabled` in the file, HEAD `790576e` and origin/main; task removed; tree clean).

* 18 cycles, 7,700 transport requests, 5,522 item requests, 5,244 item pages answered 200, 7,212 fetch records, 76 of 81 outlets with item requests,
  1 error (preservation of one pack of `uy_el_observador`: share answered "invalid signature"; retried), 0 restarts, **no hold arose**; response classes 200: 7,128,
  403: 1, 404: 6, 508: 1. The most for one outlet: 417 transport (ceiling 500), 371 item (400); for one origin 405 (550) and 371 (450). Window maximum 7,700 of 8,000.
* Item requests per cycle: 0 (cycle 1, polls) 396, 228, 232, 183, 246, 248, 247, **0, 0, 0**, 1,144, 692, 474, 374, 313, 315, 204. Table with times: `docs/intake/wave_in7-20261218-24h_accounting_2026-12-19.md`.

## 6. Findings

### 6.1 The synchronous catch-up cost three cycles (measured)

At the start of every cycle `/5` preserves up to 200 backlog packs (CPD-0035) and the cycle's hour is counted from before it. The CO.RA.PAN night window (01:15 to 07:45) held
all transfers, a backlog of 512 packs built up and was worked off in front of the requests:

| cycle | catch-up packs | wait before first request | item requests |
|---|---|---:|---:|
| 9 | 144 (143 preserved, one `io_error`) | 5,083 s | 0 |
| 10 | 200 | 5,874 s | 0 |
| 11 | 169 | 4,751 s | 0 |

15,708 s (4.4 h of 24) lost to waiting, about 28 to 35 s a pack. The three cycles polled channels (117, 158, 130 requests) and made no item request because their hour was spent.
**What the loss was not**: the wave still spent its whole budget (cycle 12 made 1,144 item requests). The ceiling, not the time, ended the wave; the delay moved requests to later
and cost freshness of listings and time for processing, not volume. Whether it cost yield cannot be shown from these data.

### 6.2 Gain (measured; `intake_wave_accounting.py`, stock `20261217T231930Z` before, `20261218T233653Z` after, backlog 0, all items processed)

All 18 units are published; the 14 in the stock are those with documents, the four missing runs (cycle 1, 9, 10, 11) hold 0 items.

* **All countries: 15,397,848 → 17,248,117 BODY words (+1,850,269, +12.0 %); documents 29,634 → 33,469 (+3,835).** 43.1 % of the 40,000,000 target (38.5 % before).
  About 335 BODY words per item request (measured, whole wave).
* By publication month of the gain: 2026-10: 0 words; 2026-11: 18,622 words / 29 documents; 2026-12: 1,831,647 / 3,806. **October and November were not opened in a meaningful way**
  (the quarter-scope selector takes the backlog by month, but the reachable archives of the outlets hold little of them).

| country | words before | words after | gain | documents gain | attainment of 2,000,000 |
|---|---:|---:|---:|---:|---:|
| ar | 1,941,292 | 2,071,596 | 130,304 | 234 | 1.036 |
| bo | 331,149 | 378,432 | 47,283 | 109 | 0.189 |
| cl | 726,058 | 815,217 | 89,159 | 174 | 0.408 |
| co | 833,050 | 937,650 | 104,600 | 186 | 0.469 |
| cr | 0 | 214,650 | 214,650 | 424 | 0.107 |
| cu | 477,994 | 514,703 | 36,709 | 39 | 0.257 |
| do | 1,430,576 | 1,591,828 | 161,252 | 335 | 0.796 |
| ec | 907,791 | 1,017,118 | 109,327 | 232 | 0.509 |
| es | 995,576 | 1,108,915 | 113,339 | 199 | 0.554 |
| gt | 1,103,097 | 1,168,932 | 65,835 | 131 | 0.584 |
| hn | 990,089 | 1,054,475 | 64,386 | 140 | 0.527 |
| mx | 540,537 | 624,929 | 84,392 | 186 | 0.312 |
| ni | 248,934 | 259,719 | 10,785 | 20 | 0.130 |
| pa | 803,989 | 888,688 | 84,699 | 212 | 0.444 |
| pe | 710,429 | 767,170 | 56,741 | 141 | 0.384 |
| pr | 580,407 | 619,352 | 38,945 | 85 | 0.310 |
| py | 1,333,449 | 1,635,028 | 301,579 | 711 | 0.818 |
| sv | 349,846 | 382,813 | 32,967 | 59 | 0.191 |
| uy | 178,244 | 211,689 | 33,445 | 76 | 0.106 |
| ve | 915,341 | 985,213 | 69,872 | 142 | 0.493 |

Remaining deficits (attainment): only `ar` is at its target; the largest gaps are `uy` 0.106, `cr` 0.107, `ni` 0.130, `bo` 0.189, `sv` 0.191, `cu` 0.257, `pr` 0.310, `mx` 0.312.
`py` gained most (301,579 words, `py_abc_color` 143,537), Costa Rica came from 0 to 214,650 words with four outlets.

**New outlets** (item requests; words and documents gained): `cr_delfino_cr` 188; 122,054 / 174 · `cr_crhoy` 270; 77,643 / 222 · `bo_lostiempos` 43; 12,645 / 37 ·
`cr_el_observador` 13; 8,040 / 13 · `cr_el_mundo` 15; 6,913 / 15 · `sv_diario_el_mundo` 3; 984 / 3 · `mx_noroeste` 21; 657 / 1 · `uy_diario_cambio` 4; none counted ·
`uy_el_telegrafo` 0 and `pr_es_noticia` 0 item requests (listing only; the cause was not examined beyond the quarter-scope rule, unknown).
Planned outlets without gain: `es_el_mundo` (53 item requests, 0 words), `uy_ladiaria` (120, 0): cause not examined; four outlets dropped for holds had no request.

**Source concentration** (largest outlet's share of a country's BODY words, before → after): `cr` none → 0.569 (four outlets), `mx` 1.000 → 0.999 (second outlet `mx_noroeste`, 657 words only),
`bo` 0.788 → 0.781 (three outlets), `sv` 0.857 → 0.846 (three outlets), `cl` 0.873 → 0.865, `uy` 0.980 → 0.983 (still two outlets: no relief), `pe`, `pa`, `es`, `py` up by 0.001 to 0.009.
The wave reduced concentration slightly where outlets were added (`cr`, `bo`, `sv`, `mx`); it did not for `uy`. Full values: accounting file.

**Quarter coverage**: the stock counts 2026-Q4 only; the share of the quarter's words in December is 99 % of the gain (see months above).

### 6.3 The verification FAIL (cause, effect)

Receipt `intake/in7-20261218-24h/receipt.json`: outcome PARTIAL, verification FAIL. Seven checks PASS (nothing open, 7,171 of 7,171 answers RAW_PRESERVED, bytes verified, recovery diagnosis CLEAN with
1,227 masters re-hashed on the root, budget, 18 of 18 runs published, no request after the deadline), one FAIL: *preservation_readback_and_fixity* named `pk1-cu_trabajadores-20261218-002` and
`pk1-ec_el_comercio-20261217-000` "NotPreserved". Both packs (1.2 KB, one entry each) hold only a FETCH_FAILED answer, which has no body and is never promoted to the root. 7,274 bodies were read back and verify.
Cause: the finalizer opens every pack of the intake on the root. Repair: `_holds_no_body` (worktree, test `test_a_pack_of_failed_answers_has_no_body_to_read_back_and_is_not_a_failure`). The receipt is frozen evidence and is **not** rewritten.

### 6.4 Other measurements

* The finalizer ran from 00:27 to 03:28 (three hours: the recovery diagnosis with master re-hash on the share; during the CO.RA.PAN night window).
* The controller process held up to 8.3 GB of working memory during the wave (measured at 09:33).
* The incremental start gate fell back to the full diagnosis (about one hour).
* Preservation now: 70 fetches `PRESERVATION_PENDING` (oldest 2026-12-17T16:52Z, qualification packs of outlets outside the plan) and 131 MB in the spool (oldest 2026-12-18T00:21Z);
  backup receipt `BACKUP_VERIFIED`; promotion is for a weekday outside the quiet windows (`canary_driver preserve-deferred`; 2026-12-19 is a Saturday: no maintenance).
* **Qualification articles are not in the scientific stock**: the regular processing admits closed runs of authorised intakes only. They are preserved and are not fetched again; an import path is a Session E decision.

Tests on the final branch (full suite, 2026-12-19 03:5x to 04:04, measured): 2,637 passed, 20 skipped, **1 failed**: `tests/test_deferred_preservation.py::test_the_promotion_preserves_what_was_pending_once_every_gate_permits`. The test fixes `now` to a Monday but the run fell inside the CO.RA.PAN night window (01:15 to 07:45) and the gate answered with the quiet window: a dependence on the real time of day, in a file and in code this run did not touch. It passed in every daytime run of this session; it was not re-run after 07:45 (unknown whether it passes then).

## 7. The redesign (prepared, not activated)

`docs/intake/preservation_async_design_2026-12-18.md`; code in `src/coprepan/intake.py` (`intake-controller/6`: the cycle starts at once, at its start the catch-up only counts, the backlog is
preserved in the idle tail until the next cycle is due, one pack at a time while that time lasts), `tests/test_intake_tail_catch_up.py` (5 tests), the finalizer fix of 6.3 and
`scripts/intake_wave_accounting.py`. No plan names `/6`; `/5` plans run unchanged; no frozen configuration, running state or authorisation was changed. Stage 2 (a preservation lane in a second process)
is described with its risks and not implemented.

## 8. Open decisions and blockers (none decided by this run)

1. Confirm the agent's registration approval of the 14 outlets (ownership, independence unverified).
2. Special strata: `cu_cibercuba`, `cu_diario_de_cuba`, `mx_chiapas_paralelo`, `pr_claridad` (CPD-0019).
3. Access controls: `bo_la_razon`, `ni_la_prensa`, `sv_la_prensa_grafica`; the alternative domains were not used; `robots.on_parse_error` for `cu_5_de_septiembre`, `cu_periodico26`; `ve_analitica`; `pa_panama_24_horas`.
4. Scientific holds `cr_la_nacion`, `co_el_nuevo_siglo` (Session E); an import path for qualification articles into the stock (Session E).
5. Activate `/6` (new plan with the controller named, new authorisation) and whether stage 2 is worth building; the start gate's incremental check needs a valid full audit younger than seven days.
6. October and November 2026: what archive routes exist (sitemaps with dated backlog) per outlet is open.

## 9. Files, gates, tree

Created or changed (all in the branch, merged into main): registration and amendment records, allow rules, policy `disabled_channels`, `DOA-2026-12-17-1/-2`, `DIA-2026-12-17-2` (and the superseded `DIA-2026-12-17-1`, `in6`, never started),
plan `in7-20261218-24h`, `scripts/derive_intake_plan.py`, `scripts/intake_wave_accounting.py`, `scripts/intake_operator.py` (incremental gate; adaptive controllers), `src/coprepan/recovery.py` (`csd`),
`src/coprepan/intake.py` (`/6`, finalizer fix), tests, `docs/intake/qualification/*`, `docs/intake/wave_in7-…_accounting_*`, `docs/intake/preservation_async_design_2026-12-18.md`.
Nothing deleted, moved or overwritten except by additive commits; no history rewritten; reference repositories untouched; no legacy test run; no hold lifted; no access control worked around.
Gates: `external_acquisition` `disabled` (file, HEAD, origin/main), scheduled task removed, spool and runtime roles available at the last check, backup verified.
Session E's areas (scientific processing, stock, CSD working state) were read, never written.

## 10. Recommended next run (one)

A second targeted wave under `intake-controller/6`: derive `in8` from `in7` (add a `--controller` option to `derive_intake_plan.py`), a new `DIA`, with the finalizer fix merged, aimed at the countries furthest from target
(`uy`, `cr`, `ni`, `bo`, `sv`) and at the October/November backlog; accept it only if no cycle waits above 120 s before its first request.

## Operator report

* **Result:** qualification done (224 requests): 8 outlets qualified, 2 listing-only, 3 technically qualified but kept out, 4 blocked by access controls (`bo_la_razon`, `ni_la_prensa`, `sv_la_prensa_grafica`, `cu_diario_de_cuba`), 4 never asked. The 24-hour intake ran 7,700 requests with no hold and no restart:
  **+1,850,269 BODY words (+12.0 %) and +3,835 documents**, all countries 38.5 % → 43.1 % of the target, Costa Rica from 0 to 214,650 words.
* **Status PARTIAL**: the intake's verification is FAIL on one check (false negative, fixed offline), three cycles made no item request because the synchronous catch-up used their hour (15,708 s), October/November are hardly opened.
* **Consequence:** `ar` is at target; `uy`, `cr`, `ni`, `bo`, `sv` remain below 0.2. The catch-up design is the main efficiency loss found; a fix is ready and tested offline.
* **Next run:** a `/6` wave as in section 10, after the decisions of section 8.
* **Changed:** see section 9. **Untouched:** reference repositories, legacy databases, holds, access controls, Session E's stock and processing, storage contract, frozen plans.
* `EXTERNAL_API_USAGE = NONE`; publisher requests 7,924 (224 + 7,700), all inside the authorisations and the 8,000 ceiling.
