# 2026-12-10 — CO.PRE.PAN: adaptive quarterly intake and the 72-hour wave `in5-20261214-72h`

**Status:** `PARTIAL` — the wave ran its 72 hours (started Friday 2026-12-11 09:41:36, deadline Monday 2026-12-14 09:41:36,
Europe/Berlin), was finalised and disarmed cleanly, and respected every limit. The receipt says `PARTIAL` with one failed
check of 8 (section 7.1): a pack of a timed-out fetch, without any body, was still in the outage spool and not on the share.
No body is lost. The permanent-operation assessment (section 11) is **not yet fit**: four named blockers. On 2026-12-11 the
operator moved the start from Monday to that Friday (section 5).

`EXTERNAL_API_USAGE = NONE` (no paid external model API). Publisher requests are made by the authorised wave only. Nothing
in CO.RA.PAN or panhispanic_studies was changed.

```text
run_started_at:      2026-12-10T08:57:05+01:00
run_ended_at:        2026-12-14T19:00:00+01:00
timezone:            Europe/Berlin
```

`run_started_at` is the creation time of this run's worktree.

| Field | Value |
|---|---|
| Kind | diagnosis + implementation + technical validation + production activation of one wave (conditional on the gates) + production proof (the wave) |
| Brief | "Session_D – CO.PRE.PAN_v3: Adaptive Quartalserhebung und 72-Stunden-Produktionsqualifikation" (2026-12-10) |
| Start | `main` = `e8cbf63`, clean; own worktree `worktrees/coprepan/adaptive-intake`, branch `ops/adaptive-intake` |
| Decision | [CPD-0059](../decisions/CPD-0059_adaptive-quarterly-intake-and-parallel-processing.md); processing side: [CPD-0060](../decisions/CPD-0060_continuous-processing-of-closed-runs-stock-and-typed-projection-2.md) (Session_E) |
| Plan and authorisation | `config/intake/plans/in5-20261214-72h.json` (sha256 `b71fd6bf…6498`); `config/intake/authorizations/2026-12-10_72h-adaptive-wave.json` (`DIA-2026-12-10-1`, valid 2026-12-10 to 2026-12-17) |

## 1. Why `in4` gave what it gave (offline, from its evidence)

| Finding | Consequence |
|---|---|
| The backlog budget was 0 in every cycle: the 8,000 requests went to what was listed at the start, counted as new | no backlog was collected, and the total ran out in cycle 16 of 24 |
| Mexico: one newspaper was planned (El Universal), on two lifestyle channels; its news sitemap was not polled. La Jornada is held (bot challenge), Milenio and El Siglo de Torreón are refused by access control, Animal Político is not ready | 16 items; the news sitemap listed 255 current-quarter articles never requested |
| Three newspapers without an item (hn_el_heraldo, pa_el_siglo, py_ultima_hora) have registered sitemaps with dates that were not polled | now in the plan |
| ec_el_comercio: `robots.txt` unreachable (16 of 16) | stays unrequested while that holds |
| py_noticias_cde: the feed had nothing newer than 2026-12-02. pa_panama_america: the feed is stuck in July and states dates in a format that is not parsed | low or no yield is expected again |
| Large undated stocks: pe_elperuano 2,597, uy_ladiaria 2,210, sv_el_diario_de_hoy 2,029 | stay unrequested except for the bounded date clarification |

Candidate date rules found worth testing and **not built**: month-only URL paths; the non-standard feed date format of
pa_panama_america; binding the `datePublished` of pe_el_comercio's listing; filtering home and section addresses. An undated
article is never taken to be of the current quarter.

## 2. What was changed

| Requirement of the brief | Done |
|---|---|
| The start backlog must not consume what later publications need | "new" is what was published since the intake started; the backlog is paced to the daily rate; each outlet keeps a reserve of its daily item limit for new articles; polls and new articles are never held back |
| The estimate of new articles must not be distorted by old stock listed first | no such estimate is used any more |
| Windows `PermissionError` on state files | bounded retry (about 6 s) of the atomic rename |
| Unprocessed candidates complete in the account | a candidate that is refused stays in the queue and in the counts |
| Finalisation must not compete with the backup | the finalisation waits while the backup holds its lock, and reads bodies from copies whose digests match the masters |
| Steering by BODY words per country, newspaper and month | `adaptive-allocation/1` (CPD-0059) |
| No hourly quota without a protective function | the 30 per outlet and hour is lifted (no 429 in the evidence, one 503); the interval of 10 s per origin and all daily ceilings stay |
| Limits per 24 hours that no restart or midnight refills | rolling windows rebuilt from every fetch record of the workspace; 60,000 for the wave |
| Parallel processing | `exchange/v1`: a write-once unit per closed, preserved run; a write-once stock file read by the controller; a start requires a fresh stock |

Channels: the panel of `in4` (77 newspapers, 20 countries) plus seven channels already registered for them. No source was
registered.

## 3. Validation

| Check | Result |
|---|---|
| Full suite, this run's branch before integration | 2,517 passed, 15 skipped, 0 failed |
| Full suite, merged state with Session_E's `93b9d35` | 2,545 passed, 15 skipped, 0 failed |
| Handover, offline | processing admits every unit the controller writes and finds every item in its sealed pack while the intake is unfinished |
| Cases covered by tests | priority of new publications; balance between countries and months; target reached and surplus; missing and old stock; limits across restarts and earlier runs; a unit waits for preservation; finalisation waits for the backup; quarter scope (unchanged tests of `/4`) |
| Old against new allocation, offline simulation | [numbers](../intake/wave/in5_ALLOCATION_SIMULATION_2026-12-10.json): after 5,000 backlog documents the Gini coefficient between countries is 0.132 (adaptive) against 0.341 (round of the newspapers), the weakest country 104,120 against 39,520 expected words; after all 24,247 it is 0.418 both |

The simulation allots only the backlog, with expected words, and does not simulate new publications, pacing or robots rules.

**What the numbers already say about the target:** about 24,300 current-quarter articles were open on 2026-12-10. Allotted
completely, no country reaches 2,000,000 words from them (the largest, Argentina, about 1.98 million expected). The limit for
the thin countries (El Salvador, Nicaragua, Cuba, Mexico, Bolivia) is what their newspapers list, not the request budget.

No test made a publisher request.

### Found by running the start gates ahead of time

After the push, the read-only gates of the start were run against the real workspace. All passed but one: the workspace was
`DAMAGED`. The only reason was a working file of Session_E with Windows line endings
(`work/session_e_wave_proof_2026-12-09/date_census.jsonl`, written after `in4` had ended); packs, ledger, chains, layers and
identity tables were sound.

The same check runs between the cycles of an intake and in its finalisation, and it read **every** line file of the
workspace. With processing appending to `scientific/` at the same time, a line caught half-written would have been classed as
needing repair: the repair cuts it off, in a file the acquisition does not own, or the wave stops.

Fixed: the check and the repair cover the acquisition's record only, not `scientific/`, `work/` or `review/`; and a layer
answer renamed into place between two looks is no longer read as invalid. A test reproduces the case. No file of Session_E
was changed.

With the correction: full suite 2,546 passed, 15 skipped, 0 failed; the real workspace is `CLEAN`. The other read-only gates
passed before it: no earlier start of this intake, no unfinished intake, spool empty, 25 access holds in force, the plan
runnable under them, a `FRESH` stock.

## 4. Activation state

| | State |
|---|---|
| `intake-controller/5`, `adaptive-allocation/1`, `exchange/v1` | running against publishers since 2026-12-11 09:43 |
| `scientific-processing/3` and the stock (Session_E) | active every 15 minutes since 2026-12-10; the stock was `FRESH` with 2,023,473 BODY words of 2026-Q4 (Mexico 9,008) |
| Wave `in5-20261214-72h` | **running** since 2026-12-11 09:41:36, deadline 2026-12-14 09:41:36 |
| Start | done; the one-shot task `CoPrepan-StartWave-in5` is removed |
| Controller | Windows task `coprepan-intake-in5-20261214-72h`, every 5 minutes; it resumes, finalizes, disarms and removes itself |
| External acquisition | `enabled` for this wave only |
| Permanent acquisition | not activated, not authorised |

## 5. Start moved from Monday 14 to Friday 11 December

**Operator decision, 2026-12-11:** "die bereits vorbereitete 72-Stunden-Welle nicht erst am Montag, 14.12.2026, sondern
**heute, Freitag, 11.12.2026, zum frühestmöglichen sicheren Zeitpunkt** zu starten", to use the weekend and to decide on
Monday about autonomous permanent operation. All other decisions and limits unchanged; no additional wave, no permanent
activation.

| | |
|---|---|
| Plan and authorisation | **unchanged.** `DIA-2026-12-10-1` permits the one start on any day from 2026-12-10 to 2026-12-17. `20261214` in the intake id is a name; it binds nothing |
| Superseded | the Monday date existed only as the time trigger of the Windows task `CoPrepan-StartWave-in5`. The task is registered anew without any trigger and started once by hand, so nothing is left that could start on Monday. The start command also refuses a second start of the same intake |
| Checked before the start (about 09:00 local) | `main` clean and equal to `origin/main` (`df30194`); scientific processing ticking every 15 minutes with no backlog and nothing needing a person; stock of 07:49 local (limit 12 hours); spool empty; preservation backup of 08:00 ended with result 0; CO.RA.PAN advisory `SHARE_NORMAL`; no pause marker; no reboot pending, Windows updates paused to 2027-01-01; no standby on mains; C: 164 GB and D: 1,239 GB free; Session_E confirmed that nothing of its own stands against the start |
| Gates | all gates of `intake_operator.py start`, none switched off |

### Runtime evidence of the start

| Evidence | Value |
|---|---|
| Start command | run by Task Scheduler 09:02 to 09:41, exit 0, all gates passed; 25 access holds in force |
| Arming commit, baseline | `1cb3e57`; baseline `d7cbbadc…3595` frozen in `377faa7`, pushed (`main` = `origin/main` = `377faa7` at the start) |
| Intake state | started `2026-12-11T08:41:36Z`, deadline `2026-12-14T08:41:36Z` |
| Controller | `controller started: cycle 0, 0 requests used` at 09:43:08; `scientific stock FRESH: 20261211T080424Z.json` |
| First publisher requests | channel documents from 09:43:10, answered and recorded in the request log |
| Independent of VS Code and Claude Code | the controller process is a child of the Windows Task Scheduler service (`svchost.exe`) |
| No second start possible | the one-shot start task is removed; the start command refuses an intake that has a state or a baseline |
| Parallel processing | the first unit was published at 10:50:37; the tick of 11:04 admitted it and processed its 319 items; none refused, nothing needing a person |
| First cycle | done at 11:17:45 with 581 requests in all; the second cycle started right after |

**27 minutes without a request after the first cycle (once).** The check between cycles ran as a full audit (10:50 to
11:17) instead of an incremental one. The check state left by `in4` covered 33 tables under `scientific/`, `work/` and
`review/`, which the correction of section 3 no longer reads; this makes the saved state not fit, which the check answers with
a full audit. The audit passed and wrote a new verified point without those tables. After the second cycle the check took
33 seconds (unit published 12:18:23, `cycle 2 done` 12:18:56). The second cycle made 791 requests (1,372 in all, 1,007 of
them item requests).

### Found during the wave: the allocation does not know the scientific source holds

Two outlets are under a standing scientific hold of every document (CPD-0048, `config/monitoring/source_holds.json`):
`cr_la_nacion` (SH-2026-12-04-2) and `co_el_nuevo_siglo` (SH-2026-12-04-1). Processed documents of theirs count 0 BODY words.
`cr_la_nacion` is the only newspaper of Costa Rica in the plan, so Costa Rica is missing from the stock and stays the country
furthest behind however much is fetched. On Friday about 17:15, `cr_la_nacion` had received 590 of the wave's 4,337 item
requests, the most of any newspaper.

- Bounded by the daily limit of the outlet (720 item requests in any 24 hours); publisher protection is not affected.
- The material is preserved and can be processed when the hold is decided.
- Not changed: code and processing scope are frozen during the wave. **To be corrected before any permanent operation.**
- The rise of `HELD_SCIENTIFIC` in the wave (632 documents until about 16:50) is exactly these two holds (checked read-only
  by Session_E). Session_E also noted 33 documents without any readable date statement, mostly `hn_el_heraldo` and
  `pa_metro_libre`; to be looked at after the disarm.

### Found during the wave: one document processing cannot read (Session_E's scope)

On Saturday 2026-12-12 at 08:35Z scientific processing escalated one document (`pe_elperuano`, run
`acq1-20261212T063927175702Z-6d9a9ec30917`, "rige-feriado-en-las-obras") after three failures with `OverflowError: date value
out of range`. The page states its modification time as `0001-01-01T00:00:00-05:00`, a CMS placeholder; the date reading raises
instead of recording an unreadable statement. Its publication date (2026-10-20) is fine. One document only; no unit was refused,
no backlog, operations unaffected (`needs_a_person` is true for this one document). Fix after the disarm: record an
out-of-range statement as a problem like an unreadable one, add a regression test, reprocess the document from its pack. Nothing
is changed during the wave.

### Found during the wave: the catch-up after an outage of the preservation target takes the item phase of the cycles

The preservation target (the share) was not reachable from about 23:19 on Friday to about 07:40 on Saturday (local time). As
designed, the packs were kept in the local spool (664 packs, 332 MB, nothing lost; 5,000 packs, 5 GB and 72 hours are the
bounds before requests are held). Every cycle first preserves the oldest pending packs, at most 200 per hour (CPD-0035), and
only then polls and fetches. That step took about 40 minutes of the cycle with the share this slow, and the item phase
(`items_end`, fixed from the start of the cycle) was over when it was reached:

| Cycle | Started (UTC) | Requests | Item requests |
|---|---|---|---|
| 22 | 06:39 | 791 | 712 |
| 23 | 08:00 | 114 (channel polls only) | 0 |

In cycle 23, 185 new articles were queued and none was requested; 23,130 backlog and 9,080 clarification candidates were
queued: the supply is not exhausted. The units of six runs waited for their packs and were published later; the 24-hour window
used 17,084 of 20,000 requests and no outlet limit was near (the highest: one outlet at 697 of 720 item requests). Expected: a
few cycles with few or no item requests until the spool is drained, then the normal pace (checked on the same day).
Not changed: the order of the steps is frozen with the code. **To be corrected before any permanent operation:** the
catch-up must not take the time of the item phase (run it after the items, or count `items_end` from its end), and new articles
must never wait for it, which the brief of this wave demands.

### State on Friday afternoon

Six cycles done by 16:23 with 4,536 requests (3,809 item requests), no error, no hold of the controller, no restart; all six
units admitted by processing, no backlog. Stock of 16:50: 3,075,214 BODY words of 2026-Q4, against 2,023,473 before the
start. Mexico 9,008 → 118,723, Nicaragua 22,847 → 124,972; every country in the stock has at least 114,847.

During the wave:

1. The machine must be on and the user logged in until the finalisation, expected Monday 2026-12-14 around midday.
2. From the arming commit to the disarm nothing is pushed to `main` and only `docs/` may change in the primary checkout.
3. The preservation backup runs on weekdays only: what the wave preserves from Friday 08:00 on is first backed up on Monday.
   The wave ends around the time of the Monday backup; its finalisation waits for that backup (CPD-0059).

## 6. Git

Commits on `ops/adaptive-intake`: `ef1e3f7` (exchange), `68a4089` (controller and repairs), `4aee651` (CPD-0059 and
documents), `e525a51` (merge of Session_E's `3227a2c`, with the joint handover test), `3cdc2e9` (merge of Session_E's
`93b9d35`: M2/reuse qualification and the closed reservation `RSV-2026-12-07-1`, which makes 402 formerly reserved documents of
`in4` due for processing), then plan, authorisation and this report; `3a0a2a0` (the workspace check of section 3). Merged to
`main` (`9685db7`, `df30194`) and pushed before the start. Arming commit `1cb3e57`, frozen baseline `377faa7`
(manifest `d7cbbadc…3595`), disarm commit `2899274` ("Disarm after the intake in5-20261214-72h: external_acquisition
disabled", pushed 2026-12-14 11:19). Later commits of this run: the sections 7 to 12 of this report and the import of the
final report (section 12).

## 7. The result of the wave (from the receipt, `docs/intake/reports/in5-20261214-72h/`)

| Fact | Value |
|---|---|
| Time | started 2026-12-11 08:41:36Z (09:41 local), last request in cycle 64, deadline 2026-12-14 08:41:36Z; no request after the deadline (0) |
| Controller | `intake-controller/5`, 64 cycles, 64 runs, 0 restarts, 0 errors on record; median cycle 63 min, longest 146 min |
| Requests | 45,017 of at most 60,000 (75 %): 38,662 item requests, 6,355 other (channel polls); 42,884 fetch records |
| Answers | 200: 42,481; 301: 77; 302: 3; 308: 210; 403: 1; 404: 50; 429: 3; 502: 2; 503: 1; failed: timeout 30, body limit 21, redirect limit 4, connection 1 |
| Outcome | `PARTIAL`, verification `FAIL` on one check of eight (7.1) |
| Disarm | clean, 2026-12-14 11:19 local; `external_acquisition` disabled in the file, in HEAD and on `origin/main` (`2899274`); task `coprepan-intake-in5-20261214-72h` removed |

### 7.1 The one failed check

`preservation_readback_and_fixity` failed for exactly one pack: `pk1-pe_diario_uno-20261213-001`. It is the pack of one fetch
that timed out (`fetch_count` 1, `fetched_count` 0): it holds **no body**. The share was backing off when it was sealed
(2026-12-13 02:12Z, `ShareBackingOff`), so its two small files stayed in the outage spool and were never promoted to the root,
while every other pack of that outlet and day (000, 002 …) is on the root. The other seven checks pass: nothing left open;
42,828 of 42,828 answers with a body are `RAW_PRESERVED`; the recovery diagnosis is `CLEAN` (4,221 masters of this intake
re-hashed on the root); every limit respected; 64 of 64 runs delivered as units; no request after the deadline. The failure is
therefore a **defect of the check and of the spool path** (a body-less pack must either be promoted like the others or not be
read back as a preservation claim), not a lost body. The drain of the spool and its result are in section 12.

### 7.2 Binding limits and protections

| Limit | Used | Binding? |
|---|---|---|
| 60,000 requests in all | 45,017 | no |
| 20,000 requests in any 24 h | 17,489 (87 %) | no; the controller's own pace (95 % of 791 an hour) was the working limit |
| Transport calls of one outlet / origin per 24 h (900 / 1,000) | 750 / 750 | no |
| Item requests of one outlet / origin per 24 h (720 / 800) | 717 / 717 | **yes, for one outlet**, near the limit but never over |
| Item requests per outlet per hour (360) | not reached | no |
| 72 hours | all used | by design; the last request ended the intake |
| Holds that arose (8) | `bo_opinion` (bot challenge at `opinion.com.bo`), `hn_criterio` (`criterio.hn` rate limited), `ni_despacho_505` (`despacho505.com` rate limited), `py_noticias_cde` (`noticiascde.com.py` rate limited) | yes: these four outlets stopped, correctly (item requests before the hold: `bo_opinion` 171, `hn_criterio` 0, `ni_despacho_505` 39, `py_noticias_cde` 5) |

The controller's own gates (one request at a time, at least 10 s per origin, robots rules, the earlier holds) were not
changed; the receipt's budget check confirms the numeric limits above, and no request started after the deadline. Nothing was read from
the controller's state while it ran except in brief, documented emergency reads (section 5). No source was registered,
nothing was crawled outside the plan, no paid API was used.

## 8. Acquisition: yield by country and newspaper

The numbers below are the receipt's and Session_E's final stock (`20261214T140430Z`, counted BODY words of 2026-Q4; the start is
the stock of 2026-12-11 08:04Z). The per-outlet table (75 outlets with item requests, 2xx, new dated in the window, usable
extractions, median body length, flags) is in `docs/intake/reports/in5-20261214-72h/FINAL_REPORT.md`.

| Country | Outlets | Item requests | New, dated in window | BODY words start → end | % of 2,000,000 |
|---|---|---|---|---|---|
| ar | 6 | 4,784 | 3,385 | 374,712 → 1,941,292 | 97.1 |
| bo | 2 | 631 | 223 | 52,028 → 331,149 | 16.6 |
| cl | 3 | 1,247 | 554 | 100,497 → 726,058 | 36.3 |
| co | 5 | 3,059 | 1,250 | 70,603 → 833,050 | 41.7 |
| cr | 1 | 847 | 261 | 0 → 0 (hold) | 0.0 |
| cu | 3 | 606 | 60 | 42,354 → 477,994 | 23.9 |
| do | 4 | 2,720 | 940 | 273,492 → 1,430,576 | 71.5 |
| ec | 5 | 1,738 | 612 | 165,135 → 907,791 | 45.4 |
| es | 5 | 3,242 | 1,362 | 128,480 → 995,576 | 49.8 |
| gt | 5 | 1,922 | 377 | 120,973 → 1,103,097 | 55.2 |
| hn | 5 | 2,568 | 356 | 43,970 → 990,089 | 49.5 |
| mx | 1 | 1,048 | 540 | 9,008 → 540,537 | 27.0 |
| ni | 3 | 333 | 55 | 22,847 → 248,934 | 12.4 |
| pa | 7 | 2,336 | 635 | 76,029 → 803,989 | 40.2 |
| pe | 6 | 1,722 | 622 | 116,782 → 710,429 | 35.5 |
| pr | 3 | 1,337 | 349 | 75,116 → 580,407 | 29.0 |
| py | 4 | 2,991 | 1,882 | 134,488 → 1,333,449 | 66.7 |
| sv | 2 | 563 | 118 | 54,182 → 349,846 | 17.5 |
| uy | 3 | 2,197 | 416 | 38,721 → 178,244 | 8.9 |
| ve | 4 | 1,590 | 465 | 124,056 → 915,341 | 45.8 |
| **all** | 77 | 37,481 | 14,897 | 2,023,473 → 15,397,848 | 38.5 (of 40,000,000) |

(The per-country item requests are the FINAL_REPORT's and count requested item pages: 37,481 in all. The 38,662 item
requests of the receipt count every item request, redirects and failures included. The column sums to 37,481.)

**Discovered, captured, remaining.** Candidates first listed during the intake: 14,897 new and dated inside the window, 73
new but undated in a later poll, 30 undated in the first poll, 47,858 older than the window. Captured: 37,481 item pages
requested, 37,141 answered 2xx, 36,873 technically usable by the experimental extractor; of the 2xx pages 14,462 were first
listed during the intake and dated inside its window (12 first listed without a date). Not requested at the end (state of
Sunday morning, the last cycle record I read): about 16,000 backlog and 8,500 clarification candidates and no pending new
article except during the stalls below; the supply was not exhausted.

**New-publication yield.** 14,462 new, dated pages of 37,141 (39 %). New articles were requested within the same cycle that
listed them, except in the stalled cycles: 185 waited in cycle 23, 618 in cycle 24 (section 9).

**Date uncertainties.** 410 pages carry the flag `publication_date_unknown`; Session_E holds 194 documents for an unknown date
and found that they are hub, service and video pages (`hn_el_heraldo` 125, `mx_el_universal` 23, `ar_clarin` 22,
`pa_metro_libre` 18), not articles lacking a date: the selection fetched them as items (section 11, blocker 4).

**Why a country is low.** From the evidence, not asserted as the only cause:

- *Costa Rica (0 words):* `cr_la_nacion` is under the scientific source hold `SH-2026-12-04-2`; 847 item requests (2.2 % of all) were
  spent on it, because the allocation did not know the hold (section 5). `co_el_nuevo_siglo` (hold `SH-2026-12-04-1`) received
  292 more. About 3 % of the item budget went to held outlets.
- *Uruguay (8.9 %):* 1,914 of 2,195 documents have no CORE decision (`access_unclear`, `paid_teaser` at `uy_ladiaria` and
  `uy_el_observador`); the acquisition was not the limit (2,197 requests, `uy_ladiaria` near the per-outlet cap) but the
  scientific access rule (Session_E, `content-quality/5`).
- *Nicaragua, Bolivia, El Salvador (12.4, 16.6, 17.5 %):* few pages arrived: `ni_despacho_505` and `bo_opinion` were held by the
  publishers' protections (rate limiting, bot challenge), `ni_nicaragua_investiga` and `sv_diario_co_latino` have 50 and 51
  item requests; they offer few candidates.
- *Mexico (27.0 %, from 9,008 words):* one outlet (`mx_el_universal`, watched); 1,048 item requests, 540 new; its median body is 163
  characters (the pages are largely hub and video pages). Whether more backlog existed for it was not examined.
- *Cuba (23.9 %):* `cu_trabajadores` supplied 22 pages, `cu_14ymedio` and `cu_havanatimes` 377 and 207 with 43 and 17 new.
- *Outlets with 0 pages:* `ec_el_comercio`, `pa_panama_america` (no item request was selected; not examined further) and
  `hn_criterio` (held).

**Backlog of the quarter.** The temporal balance is not achieved (Session_E, section 6.2 of its report: October 16.2 %, November
23.5 %, December 60.3 % of the words); the acquisition collects what is current plus a backlog tier ordered by date and does
not collect October and November. A backfill is outside this run's authority and was not done.

## 9. The effect of the adaptive control

- **Allocation.** Of 37,867 recorded selections, 21,007 (55.5 %) were backlog, 14,812 (39.1 %) new articles and 2,048 (5.4 %)
  clarification of undated candidates; 35,029 were dated `CURRENT`, 2,838 `UNKNOWN_PLAUSIBLE`. All 20 countries and 75
  outlets with candidates received requests; no selection was `EARLIER` than the quarter.
- **Balance, start against end.** Among the 19 countries with words the largest holds 18.5 % of the BODY words at the start
  and 12.6 % at the end; the largest-to-smallest ratio fell from 41.6 (ar 374,712 : mx 9,008) to 10.9 (ar 1,941,292 : uy
  178,244). The countries with the least stock gained most in relative terms (mx ×60, ni ×11, hn ×23, bo ×6.4); total ×7.6. The
  inequality shrank, but no country reached the target (highest ar 97.1 %), so the target is not met anywhere.
- **Reaction to the stock.** The stock was `FRESH` in every cycle record read (at most 7 h old across the quiet window, 12 h limit);
  the allocation ranked countries by their coverage (stock plus expected words of pending captures) and sent the largest
  share of the new-article tier to the countries with most outlets and listings (ar 3,567, py 1,929, es 1,357). Words per item
  request averaged 346 (13,374,375 words gained over 38,662 item requests; arithmetic, not a yield forecast).
- **Imbalance caused by control, and by availability.** *Control:* the allocation did not know the source holds
  (847 + 292 requests), and the catch-up took the item phase (section 9.1). *Availability:* the supply of current pages per
  outlet and the scientific access rule (Uruguay, Costa Rica's single outlet, Mexico's short pages).

### 9.1 Stalled cycles and their causes

| Cycle (end, local) | Duration | Item requests | What is known |
|---|---|---|---|
| 1 (Fri 11:17) | 96 min | 334 | start and the one-time 27-minute full audit (section 5) |
| 22–25 (Sat 09:00–13:29) | 81, 96, 105, 68 min | 712, 0, 0, 201 | the share was unreachable from Fri 23:19 to Sat 07:40; 664 packs were spooled; the catch-up (≤ 200 packs an hour) took the item phase; 185 new articles waited in cycle 23, 618 in cycle 24 |
| 43–44 (Sun 08:47–10:44) | 86, 117 min | 700, 0 | preservation took 1,515 s in cycle 43 (usual 120–160 s); the share gate recorded `io_error: OSError` at 10:40 on Sunday while promoting `pk1-es_eldiario_es-20261213-005` and recovered at 11:26 |
| 46 (Sun 14:11) | 146 min | 0 | share slow, 0 item requests; not examined further |
| 64 (Mon 09:50) | 143 min | 0 | the last cycle; the preservation of the packs of cycle 63 ran into the deadline |
| 60–61 (Mon 04:13, 05:18) | 32, 65 min | 365, 364 | shorter cycles with fewer requests; not examined |

Effect: five cycles without any item request and one with 201 of about 700; about 3,600 item requests (9 % of the item
budget) were not made. The window use never reached 20,000, so no request budget was lost for the day; the loss is the time. No
page was lost: the candidates stayed queued. **Causes that are proven:** the Friday-night outage (the target was not
reachable) and the catch-up order. **Causes not proven:** the slow share on Sunday and Monday. CO.RA.PAN's processes that Session A
named (production drive worker, wave-4 sidecar) wrote 0.14 and 0.52 MB per minute during the Sunday stall, far below what
would explain it; CO.RA.PAN reported two parallel fixity runs for 23 minutes on a day and a clock that does not match any
stalled cycle of mine. I do not attribute the stalls to anyone.

## 10. Operation: parallel processing, preservation, backup, the coexistence

- **Parallel processing** (Session_E's evidence, section 6.5 of its report): 64 units admitted, 0 refused, unit to first
  processing median 10.2 min (90th percentile 38.6), 311 ticks every 15 min with median spacing 15.0 min and no gap over 20, no lock
  refusal, `PAUSE_IO` never held a tick, backlog at most 2,271 documents. One document (`pe_elperuano`, `OverflowError`) was escalated after
  three attempts; the processing went on. 37,143 rows were processed at 0.845 s each (11 % duty). Documents with no date
  statement (194) are hub pages, not articles.
- **Preservation.** 42,828 of 42,828 answers with a body are `RAW_PRESERVED` and verified; recovery diagnosis `CLEAN`; the
  outage spool held 664 packs overnight on Saturday, 332 MB, nothing lost. The spool copies are kept until the final drain
  (spool file count was never a progress measure).
- **Backup.** The preservation backup ran on Monday 08:00–09:30 (incremental: 13,663 objects copied, 13,616 reused by evidence, 0
  problems, restore test 10 of 10 from the backup root). Weekend material was therefore first backed up on Monday. What was
  preserved after 09:30 (the last packs, the drain) needs the next backup; section 12.
- **CO.RA.PAN.** The processing's quiet window (01:15–07:45) held 78 ticks back as designed. CO.RA.PAN's impact on the acquisition and the
  acquisition's impact on CO.RA.PAN were **not measured** by me beyond the facts above; no complaint reached this session. The
  CO.RA.PAN advisory on the share was `SHARE_NORMAL` on Monday afternoon; its storage session announced 25 GB of writes on
  Saturday and kept its fixity slice small in the Monday window on my request.
- **Errors and resume.** 0 restarts, 0 errors. The finalisation: last request Monday 09:50 local; 77 packs were still to be
  preserved (≤ 200 an hour) and were done at 11:22; the disarm followed at 11:19; the finalizer then read back the masters
  from the share: 72 GB by 13:09, with a measured speed of 0.7 MB/s at 12:50 on one 7.5 MB file, then 434 GB by 14:10; it wrote
  its receipt at 15:10 local. The task result `0x800710E0` of the five-minute ticks while an instance runs is normal.
- **Resource need.** The wave used one controller process with the machine otherwise free (C: 179 GB, D: 1.9 TB free at
  Sunday midday); spool 945 MB, workspace packs about 3.6 GB (Session_E's census); the controller process (operating-system counter)
  had read 2.3 TB over the 72 hours; what it read was not examined, and the figure is worth reducing before permanent operation.

## 11. Assessment: is the permanent operation possible, and do 20,000 requests per 24 hours suffice?

**The volume.** Yes, 20,000 requests per 24 hours suffice for a permanent operation of this plan; they are more than it needs.
The wave used at most 17,489 in 24 h at the controller's own pace and made about 4,900 new-article requests a day (14,812
over three days); a steady state needs the new-article flow plus a bounded backlog share, which is well inside the
budget. The binding limit is per outlet (717 of 720 item requests at one outlet), not the total. The 2,000,000 words per
country and quarter are **not** reachable by request volume alone: the wave gained 13.4 million words in 72 hours with
45,017 requests, and 24.6 million words are missing (arithmetic, not a forecast: at the wave's 346 words per request this
would be about 71,000 item requests, but the yield falls with the CORE rule, held outlets and thin supply).

**Not yet fit.** The operator can decide about autonomous permanent operation on this basis; I do not recommend it before four blockers
are fixed (each is small and named; each is a change of frozen code that this run did not make):

1. **Dependence on the speed of the share.** The catch-up of pending packs comes before the item phase and consumes it
   (five cycles with 0 items, one with 201), and the finalizer reads the masters from the share (5 hours on a slow share).
   Required: preservation and promotion to the share run asynchronously in their own task, the item phase never waits for them, and
   the verification is incremental and does not re-read a corpus-wide set at the speed of the slowest share.
2. **Body-less packs in the spool.** A pack of failed fetches that never reached the root makes the finalizer's check fail
   (section 7.1). Required: promote such packs like the others, or do not claim them in the read-back.
3. **Source holds are invisible to the allocation.** Costa Rica attracted 847 requests, and `co_el_nuevo_siglo` 292 (about 3 %). Required:
   the stock names held outlets and zero-count countries (Session_E's T3) and the allocation does not count a held outlet as a gap.
4. **Hub, service and video pages fetched as items** (at least 634 pages flagged by URL shape, 194 held for an unknown date): filter by URL class before the request.

Further conditions from Session_E's assessment: T1 (`OverflowError`, regression test), T4 (resource telemetry in the tick so the
coexistence with CO.RA.PAN can be shown), the CORE access rule (about 5,300 `access_unclear` documents, the largest word loss),
a storage plan for the NLP layers, and the weekday-only preservation backup (the weekend is first backed up on Monday).
The storage proposal P1–P5 of CO.RA.PAN (crosscorpus-storage/v1) is a subject of the storage consolidation after this run:
P5 (one read serves every comparison) and P4 (shared verification evidence) would directly reduce the finalizer's re-reading
(blocker 1); P2 (compact packs) would reduce the number of small files that made the drain take hours. **No contract was
changed, no storage migrated, no new acquisition started and no permanent activation was made.**

## 12. Close-out of the run

- **Spool drain** (`scripts/storage_spool.py drain --steps 80`, throttled and gated, from the primary checkout): 1,412 packs
  (2,824 objects, 945 MB) promoted to the share and re-read there, 70 steps of about 1 to 2 minutes, finished Monday about 18:05
  local; the spool is empty (0 objects, 0 files); the share advisory was `SHARE_NORMAL`. No refusal.
- **The open check.** The pack `pk1-pe_diario_uno-20261213-001` is now on the share and is read back without error (one entry, no
  body, as expected). The receipt of the intake was **not rewritten**: it stays `PARTIAL` / `FAIL` as the finalizer wrote it, and the
  reason is documented in section 7.1. Verified status after the drain: nothing open, nothing in the spool, every answer
  with a body preserved, the one body-less pack on the share. The defect that left it in the spool stays (section 11, blocker 2).
- **Backup**, run again after the drain (Monday 18:23–18:40 local): incremental, 30,516 objects, 3,237 copied and 27,279 reused by
  evidence, `problems: []`, restore test 10 of 10 from the backup root. What the wave preserved after the Monday 08:00 run is
  therefore backed up.
- **Session_E.** Informed at each step; it ran its last tick (15:19 local, backlog 0, 64 of 64 units admitted, 0 refused) and
  published its closing report; it is on local `main` and goes to `origin/main` with the push of this run.
- **Processes.** None of this run is left running: no controller, no task `coprepan-intake-*`, the start task was removed on Friday,
  the start wrapper is removed (its log stays), the scheduled self-checks of this session are deleted.
- **Not done, by design:** no further wave, no permanent activation, no change of code, contract or storage layout, no migration.
