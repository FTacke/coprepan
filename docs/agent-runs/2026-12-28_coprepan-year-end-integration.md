# 2026-12-28 — CO.PRE.PAN: year-end integration, audit findings, backup integrity, preparation of 2027-Q1 (Session D)

```text
Status:              PASS
run_started_at:      2026-12-28T12:50:00+01:00 (order received, about; first clock reading of this order 12:54)
timezone:            Europe/Berlin
Kind:                implementation + integration + operation (merge and activation, reprocessing, registration, qualification)
EXTERNAL_API_USAGE = PUBLISHER_REQUESTS  (qualification wave 1 only. Step a, DOA-2026-12-30-1: 43 requests, 62 transport
                     calls, listing pages of 22 outlets. Step b, DOA-2026-12-30-2: 128 requests, 140 transport calls,
                     listing and article pages of 18 outlets of Mexico and Nicaragua)
```

Orders: the operator's brief of 2026-12-28 and, on 2026-12-30, the year-end brief with its addendum. No follow-up wave after
`in10`; integrate the prepared changes and the audit repairs, test fully, merge and push; reprocess El Observador; run the
authorised source qualification for Mexico and Nicaragua; prepare the 2027-Q1 collection from 04.01. (its release is separate).

## 1. State (30.12., 18:45, after step b of the qualification)

| item | state |
|---|---|
| `in10` finalised and checked | done, PASS (wave report of 27.12., section 8) |
| integration of the prepared branches and audit repairs | **merged and pushed** (`14966a2`), active |
| content-quality/12, El Observador reprocessed | done |
| backup: loss detection and second-copy protection | active; state backup proven with it; CSD run of 30.12. 22:20 checked (section 5) |
| graduated retention 14 daily + 8 weekly | **suspended** by the operator on 30.12.; nothing was removed |
| registration of 22 outlets, qualification step a | done; switch disabled again on `origin/main` |
| qualification step b (article pages) | done; 14 of 18 outlets gave dated, readable articles of the quarter |
| 2027-Q1 collection | proposal and runbook written; **not released** |

## 2. `in10` and the scientific stock

`in10-20261227-72h` closed at 11:43 on 30.12. (`COMPLETED`, verification `PASS`, 942 requests, 0 errors); the first productive
incremental closing check passed. It added 316 documents and 144,358 body words. `uy_el_telegrafo` gave 29 of 29 pages with
paywall text. The hold on `nicaraguainvestiga.com` (rate limited) stays.

Stock of 2026-Q4 (snapshot of 30.12. 15:04 UTC): **48,473 documents, 24,724,544 body words**.

| country | attainment | country | attainment | country | attainment | country | attainment |
|---|---|---|---|---|---|---|---|
| ni | 16.2 % | mx | 40.7 % | es | 72.5 % | py | 108.5 % |
| uy | 19.2 % | pr | 40.5 % | hn | 74.6 % | co | 112.0 % |
| cr | 22.9 % | pe | 54.4 % | gt | 77.7 % | do | 112.5 % |
| bo | 27.8 % | cl | 61.6 % | ec | 80.1 % | ar | 114.8 % |
| sv | 30.2 % | pa | 64.5 % | | | | |
| cu | 37.2 % | ve | 68.3 % | | | | |

Nothing is acquired from 30.12. 11:44 until a release for 2027-Q1, apart from the qualification (accepted gap, CPD-0082).

## 3. Integrated and activated

Merge `14966a2`: the audit repairs (quarter turn and closing stock, record files that no longer count as a code change, review
verdicts only by registered reviewers, robots and quiet-poll corrections), accented paths, loss detection of the backups,
explicit UTC publication times in the outlet's local zone (CPD-0088; simulation on the existing data: 0 differences; no
retroactive change), the outlet table, content-quality/12, the gate tool with its new test selection.

Added after the merge: `4f8e812`, the mirror of the state backup never overwrites a file of the second copy (a different size is
reported as a conflict and the run fails); `9d168b3`, the retention suspension in the task installer and the records.

Activation: processing and CSD cycle were paused about 13:36 to 13:49; copies of `processing.jsonl` and the index were taken
first (`activation_backups\2026-12-30_cpd0081`, sha256 equal). Both tasks ran with exit 0 afterwards.

**El Observador:** 903 documents reprocessed, 91 join the stock, 1 held for its publication date, 0 errors, 0 removed; CSD
increment `w-20261230T124616-reprocess` (188,089 new rows), verification PASS; membership 48,380 → 48,471.

## 4. Checks (30.12.)

| run | tree | result |
|---|---|---|
| release gate, full | integration branch | GREEN, 1,172 passed, 0 failed, 0 skipped (release-gate tests only) |
| weekly gate | integration branch | GREEN, 3,907 passed, 0 failed, 18 skipped |
| merge gate | `main` after the merge | GREEN, 259 passed, 0 skipped |
| merge gate | registration commit | GREEN, 1,054 passed, 13 skipped |
| full suite | arming commit of step a | 3,560 passed (preflight of the run) |

The 18 skips of the weekly gate: 7 need the phase-3 extractor extras, which no environment has installed; 1 short file names;
1 symbolic link; 9 proposals or inventories already applied. None is a release-gate or mandatory CSD test. The permission check
of the audit session had refused it the gate run in its clone; this session ran the gate under the operator's order.

## 5. Backup and restore evidence

- **CSD dated copies:** every object of all nine copies read back and hashed: 0 mismatches (30.12. about 10:00).
- **Restores:** the night audit restored release 26.001 from the copy of 29.12.; earlier share restores of the state backup and
  release 3 are in their own reports.
- **State backup with the new code** (30.12. 14:00): 0 errors, 0 lost, no conflict, both copies without a damaged file.
- **Negative tests:** missing working-state directory, vanished register, lost expected file, damaged file, interrupted run
  (isolated test directories; the CSD backup and retention tests: 63 passed).
- **First productive CSD backup with the new code** (30.12. 22:20, checked 23:25): `COPIED`, task result 0, copy and
  verification complete (37 states verified on this copy, 530 carried, 0 not verified), retention removed nothing.
- **Restore probe from that copy** (isolated scratch directory, removed afterwards): 13,948 files, 3,903,907,368 bytes;
  release `coprepan-csd-2026-12-17.001` and working state `w-20261230T125702` verified, 0 failed, 0 not verified.
- `COPREPAN_CSDPreserve` at 12:00 ended with exit 3: its 90-minute budget for the share was used up; it continues on its next run.

## 6. Retention and storage

The 14 + 8 rotation was suspended on the day it was confirmed; the tasks keep `--keep 100000` and **no storage is saved**. Nine
copies, 27.4 GB, none removed. The 28.12. estimate stands: without removal the CSD copies fill D: between April and July 2027
(D: about 1.5 TB free on 30.12.). The audit session designs an incremental form under the operator's order; it is not active, and
a migration, a new format or any removal needs its own release. A further disk of 22 or 24 TB is planned by the operator.

Later on 30.12. (after 16:26), by the audit session's verbatim record of the operator's order
(`corapan_workspace/work/operator_orders/2026-12-30_H_daily-state-and-incremental-backup.md`): one regular CSD working state a
day, and the direct switch to an incremental CSD backup after its technical qualification, the last fully verified old copy kept
and any further removal put forward for release. That work is the audit session's, on its own branch; this run changed nothing
for it. Last fully verified copy on the share at that time: 2026-12-27.

## 7. Qualification wave 1 (Mexico, Nicaragua)

22 outlets registered with 26 channels (`3e459b4`). Identity and imprint are established for **none**; publisher and ownership
are third-party claims.

Step a, run `acq1-20261230T135005001865Z-1efd8e12b67e`: 43 requests (62 transport calls), verification PASS, switch disabled
again (`c711d82`). 18 outlets have readable listing pages. No rule and no step b for: `ni_la_mesa_redonda` (access control
observed, origin held), `mx_el_debate` and `mx_el_sol_de_mexico` (held addresses), `mx_el_diario_de_juarez` (robots.txt not
reachable). No held path is requested again. Allow rules for the 18 were written from the preserved listing pages (`3b50e02`).

Step b, run `acq1-20261230T160827277770Z-218e2a89d82d`: 128 requests (140 transport calls, ceiling 216), verification PASS,
switch disabled again at 18:07 (`76677a7`), 3,578 tests passed on the disarmed tree. All 29 pending packs of both steps were
promoted to the preservation share by 18:38 (`preserve-deferred`, nothing still pending).

Publication dates were read from the preserved pages with `publication_date.decide` (79 successful article pages);
extraction with the experimental baseline extractor.

| result | outlets |
|---|---|
| dated articles of 2026-Q4 with body text | Mexico: am, amapola, aristegui_noticias, diario_de_yucatan, el_imparcial, nvi_noticias, pulso_diario_de_san_luis, vanguardia, zeta. Nicaragua: 100_noticias, dario_medios_internacional (4 of 5), divergentes, la_lupa_feminista, onda_local |
| access refused | `mx_imagen_del_golfo` (403, origin held) |
| server error on every article | `ni_nicaragua_actual` (500 five times) |
| no publication date found | `ni_agenda_propia_nicaragua` |
| only old articles listed | `ni_radio_vos` (2020 to 2024) |

This is the technical result only. No outlet is admitted to an intake: that is the operator's judgement (CPD-0019), and
several of the Nicaraguan outlets are exile media. The sample of `mx_amapola` ends on 06.11.; its listing should be looked at
before a plan counts on it. `ni_la_mesa_redonda`, `mx_el_debate`, `mx_el_sol_de_mexico` and `mx_el_diario_de_juarez` had no
step b.

## 8. 2027-Q1

`docs/intake/wave/Q1_2027_WINDOW1_PROPOSAL_2026-12-30.md` and `..._RUNBOOK_2027-01-04.md`: start on Monday 04.01. at the
earliest, 72 hours, 75 outlets in 20 countries, about 4.4 to 8.9 million words, proposed budget 40,000 requests (20,000 in
24 hours). The start needs the operator's release and a scientific stock of 2027-Q1, which the processing task writes once the
computer runs after 01.01.

## 9. Decisions for the operator

Release and budget of the 2027-Q1 window; confirmation of the identity of the 22 registrations; which of the 14 technically
qualified outlets join the plan; qualification waves 2 to 4; the
use of `uy_el_telegrafo` (paywall); the use of `uy_diario_cambio`; further sources for Nicaragua and Uruguay; reviewers for
`config/validation/reviewers.json` (empty, so no own-material verdict of Chiapas Paralelo can be recorded); the size of the
review control group (40, proposed about 120); El Informador's terms; the Windows update pause ends on 10.01.; the release of an
incremental backup migration.

Reported by the NLP morphology session (30.12.), not checked here: about 300,000 SYM tokens (typographic quotation marks and
the like) count as words under the cross-corpus denominator in the press, 0 to 2.9 % by outlet. Changing the rule is a
cross-corpus decision; nothing was changed.

## 10. Next checks

| when | check | success |
|---|---|---|
| 02.01. | weekly complete recovery check | PASS |
| 04.01., before any start | stock of 2027-Q1 exists, share reachable | runbook preconditions |
