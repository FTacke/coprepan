# 2026-12-10 — CO.PRE.PAN: adaptive quarterly intake and the 72-hour wave `in5-20261214-72h`

**Status:** `IN_PROGRESS` — **the wave is running**: started Friday 2026-12-11 09:41:36, deadline Monday 2026-12-14 09:41:36
(Europe/Berlin). On 2026-12-11 the operator moved the start from Monday to that Friday (section 5). This report is completed
after the wave.

`EXTERNAL_API_USAGE = NONE` (no paid external model API). Publisher requests are made by the authorised wave only. Nothing
in CO.RA.PAN or panhispanic_studies was changed.

```text
run_started_at:      2026-12-10T08:57:05+01:00
run_ended_at:        (open)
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
`main` (`9685db7`, `df30194`) and pushed before the start.
