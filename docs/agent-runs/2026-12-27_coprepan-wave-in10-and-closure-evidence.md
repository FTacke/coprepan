# 2026-12-27 — CO.PRE.PAN: diversification wave `in10`, evidence for the backups, two test problems (Session D)

```text
Status:              PASS
run_started_at:      2026-12-27T10:55:00+01:00 (order received, about)
timezone:            Europe/Berlin
Kind:                operation (armed acquisition under delegated authorisation) + repair + pending evidence
EXTERNAL_API_USAGE = NONE (no paid provider). Publisher requests only by the controller of `in10-20261227-72h` under DIA-2026-12-27-1.
```

Order: the operator's brief of 2026-12-27, "consolidated responsibility", six points. It follows the
[closure run of the same night](2026-12-27_coprepan-operational-closure.md).

## 1. Preflight (measured, before the start)

- Git: `main` equal to `origin/main`, clean. No CO.PRE.PAN process running. 28.9 GB RAM free; 40 GB commit free.
- Access holds derived from every preserved answer: 19 origins, 20 URLs; **none of the seven outlets held**. Plan valid
  against these holds, the registry and policy `canary/2026-10-10.1`. Scientific stock of 2026-Q4 fresh (10:04 UTC). All eight
  earlier intakes finalized. Share reachable.
- The wave plan contradicted itself about the hold check (state block against section 6); corrected.
- HISTORIC: no memory-heavy run planned until 30.12. The Cross-Corpus Audit session was told before the start.

## 2. The wave

| | |
|---|---|
| Intake | `in10-20261227-72h`: `bo_lostiempos`, `cl_cooperativa`, `cl_la_discusion`, `ni_nicaragua_investiga`, `sv_diario_co_latino`, `sv_diario_el_mundo`, `uy_el_telegrafo`; 10 channels |
| Ceilings | 72 h; 3,000 transport requests, 1,500 per 24 h; per outlet and origin as in the plan |
| Authorisation | `config/intake/authorizations/2026-12-27_72h-in10.json` (DIA-2026-12-27-1) |
| Start | **2026-12-27 11:44:47**, deadline **2026-12-30 11:44:47**; preservation mode `DIRECT`, baseline `b49631d0255b8f5d…` |
| Suite on the arming commit | 3,374 passed (baseline) |
| First minutes | preservation worker alive; 16 requests in cycle 1 by 11:53 |

While it runs, `main` may change under `docs/` only: any other change would block the intake (`code_unchanged`).
Result, yield and the first productive incremental closing check (CPD-0077): section 8, measured 30.12.

**Los Tiempos (found 28.12.).** One `robots.txt` request that failed at the start was kept for the life of the intake process, so
the outlet got no request. With the operator's yes the tick process was restarted on 28.12. 08:02; wave, plan and budget are
unchanged. Since then it is polled: 23 item pages in cycle 24, all answered with 200, three more selected in cycle 28. The wave
stood at 387 of 3,000 requests with no hold at 14:30. The repair of the code is on the branch of the year-end order.

## 3. The two test problems

- **Documentation link test:** the link pointed to the report not yet written; passes on the integrated state.
- **Preservation worker lock test:** **a test defect, not a concurrency problem.** Under a virtual environment on Windows the
  started interpreter is a launcher and its child holds the lock. Measured with 40 rounds: under the CSD interpreter the holder
  was another process 40 of 40 times and the lock was still held right after the launcher's end 12 times (at most 8.2 ms);
  under the base interpreter 0 of 40. The lock is free only once the holder has ended, which is the guarantee wanted.
  Repaired: the tests end the holder itself; a deterministic regression builds the launcher chain by hand. Worker and
  crash-recovery modules: 80 passed under each of the two interpreters.

## 4. Verification of the CSD backup: the operator's conditions (CPD-0079, amendment)

Accepted by the operator: 30 days and the `carried` status, if unchanged states are really verified again after that time and a
missing or invalid proof never counts. Read in the code and tested. **One gap closed:** the retention proof accepted a carried
state of a complete copy however old the copy had become; it now refuses a full verification older than the record's limit at
the time of asking. Tests added for unreadable, not-ok and incomplete records. CSD modules and repository contract: 521
passed (CSD interpreter).

## 5. Human validation of the changed rules

Prepared, **not reviewed**; no model judgment is in it. 199 pages for the quality rules (38 outlets; removed, newly admitted,
kept, doubtful, too short) and 18 cases for extraction `0.4.4`, seeded and stratified, with the inclusion probability of every
case; blind until a part is closed; the scoring refuses while answers are missing. Effort, estimated: 6–12 hours.
Package: `<RUNTIME>/review/rules_check_2026-12-27`. Tooling and operator guide are on branch
`sci/rules-validation-sample-2026-12-27` (pushed), **not merged**: it waits for the end of the wave. Until then the review is
started from its worktree (`docs/intake/validation/README.md` §5 there). With no error found, the 95 % upper bound would still be
about 5 % for the removed pages and 14 % for the kept ones (small samples).

## 6. Backups and integrity: evidence still to come

| evidence | due | state |
|---|---|---|
| first regular CSD backup with incremental verification | 27.12. 22:20 | ran: verified, 10,534 files, 3.0 GB, 1,357 objects hashed, 459,842 reused, nothing unverified; **states carried: 0**, so carrying is not yet shown (check of the run of 28.12.) |
| fixity run | 28.12. 08:00 | passed: incremental, 49,730 objects (337 new), 1,477 re-read on both roots, sample restore 10 of 10, no problem |
| release 3 on the share | 28.12. 12:00 | **not met**: the copy of 27.12. stopped at its 90-minute budget (task result 3) with 8,558 files, 2.92 GB in staging. The seven files of release 3 are there and equal to the local copy (SHA-256); the copy is neither complete nor verified. The next run (29.12. 12:00) carries it on |
| share copy of the workstation-only state | 28.12. 13:30 | passed (ended 15:10): complete, 34 files, 3.15 GB, none left; 15 of 15 segments read back from the share, none damaged |
| restore from the share (state backup) | 28.12. afternoon | passed (16:08 to 22:26): 573,717 files, 26.6 GB, restored from the share copy into a new folder outside the repository, 0 failures; compared byte by byte with the workspace: 573,687 equal, 30 changed since the backup run, **0 different**. The comparison was paused 16:27 to 16:48 and then ran at the lowest priority, because CO.RA.PAN processing on `D:` had priority |
| release 3 on the share, carried on | 29.12. 12:00 | **met** (task result 0, ended about 15:24): the begun staging was carried on (1,976 files, 86 MB), proven equal to the backup copy and verified on the share; published 14:49 as `2026-12-27`: 10,534 files, 3.0 GB, file fixity PASS, the 8 required states PASS, among them the three releases (26.12. is release 3). The 520 other working states are **not** verified on this copy. Nothing removed (`--keep 100000`) |
| restore from the share (release 3) | 29.12. afternoon | **passed** (15:26 to 17:36, lowest priority): `copy-store` from the share copy into a new folder outside the repository, 10,534 files, 3.0 GB; release 3 verified on the restored copy (1,048 objects, 801 MB hashed, nothing failed); its 7 release files equal to the local backup (SHA-256). Verified for release 3 only, not for the other states of the copy. The share copy's writer lock is released |
| weekly complete check | next 2027-01-02 | installed, `OK` of 26.12. |
| CSD backup of 28.12., carrying of unchanged states | 28.12. 22:20 | passed (ended 23:19, task result 0): copied 3.35 GB and complete; 24 states verified on this copy, **521 carried**; 2,528 objects hashed, 27,767 reused; nothing failed or left unverified. Carrying is shown |
| older CSD copies kept (order of 28.12., `--keep 100000`) | 29.12. 09:17 | passed: nothing removed; the seven copies with `KEEP_BY_ORDER_2026-12-27.txt` are present, as is the copy of 28.12. |
| state of the wave | 29.12. 09:14 | running, cycle 47, 633 of 3,000 requests, 272 item requests, no errors; **one hold, see below** |

**Hold in the running wave (found 29.12. 09:17).** `https://nicaraguainvestiga.com` answered the feed request of 29.12. 05:13:52
(local) with HTTP 429 and no `Retry-After`. The run held the whole origin and has requested nothing from it since; it is the
only answer of this kind from this host in the request log. It was the only Nicaraguan outlet of the wave, so Nicaragua gets
nothing more from in10. A hold read from the evidence applies to later runs as well. Nothing was retried or changed.

The follow-ups are scheduled in the running session (28.12. 00:13 and 16:07, 29.12. 09:17, 30.12. 13:37). They exist only as
long as that session is open; the wave itself runs on its own scheduled task.

## 7. Changes

Merged to `main` and pushed before the arming (`aa008dd`): tests of the writer lock, `csd/retention.py`, CPD-0079. Then plan,
authorisation, arming and baseline commits. Nothing was moved or deleted; no CSD state or backup was removed; release 3 is
unchanged.

## 8. Result of the wave (measured 30.12.)

**Outcome `COMPLETED`, verification `PASS`, disarmed cleanly.** The acquisition closed at 11:43 local, the finalization ran from
11:43:32 to 12:10:37, the task removed itself. 73 cycles, 0 errors, 0 restarts of the controller; 942 of 3,000 requests (395 item,
547 other), most in 24 hours 365 of 1,500; answers: 887 with 200, two 404, one 429, one connection error. 890 of 890 answers with a
body preserved and verified. The one hold that arose (`https://nicaraguainvestiga.com`, rate limited) stays in force for later runs.

**First productive incremental closing check (CPD-0077): passed.** Read again: 294 packs, 1,106 layer answers, 293 masters on the
root. Not read again, as the method states: 12,360 packs, 185,223 layer answers, 12,315 masters; their state rests on the complete
check of 26.12. (next weekly: 02.01.). Recovery diagnosis 1,112 s of the 27 minutes.

**Scientific stock of 2026-Q4: +316 documents, +144,358 body words** (all with a publication date in December; difference between
the stock of 27.12. 10:34 UTC and of 30.12. 10:49 UTC; backlog 0). The other 79 item pages were rejected by the adopted rule set.

| country | added documents | added words | stock words now | attainment of the country target |
|---|---|---|---|---|
| Bolivia | 87 | 40,595 | 555,528 | 27.8 % |
| Chile | 132 | 58,157 | 1,231,540 | 61.6 % |
| Nicaragua | 30 | 11,816 | 323,174 | 16.2 % |
| El Salvador | 67 | 33,790 | 604,800 | 30.2 % |
| Uruguay | 0 | 0 | 344,257 | 17.2 % |

| outlet | item pages | added documents | added words | rejected |
|---|---|---|---|---|
| `bo_lostiempos` | 98 | 87 | 40,595 | 11 (10 too short, 1 not running prose) |
| `cl_cooperativa` | 114 | 85 | 30,226 | 29 too short |
| `cl_la_discusion` | 50 | 47 | 27,931 | 3 too short |
| `ni_nicaragua_investiga` | 31 | 30 | 11,816 | 1 live coverage |
| `sv_diario_co_latino` | 43 | 41 | 25,275 | 2 |
| `sv_diario_el_mundo` | 30 | 26 | 8,515 | 4 too short |
| `uy_el_telegrafo` | 29 | 0 | 0 | **29 paywall text** (5 also too short) |

**Finding for later plans:** El Telégrafo gave only pages with paywall text in this wave. In December before the wave, 95 of its
153 processed documents were accepted and 54 were rejected as paywall text. A later wave should not count on this outlet without a
look at it first. No page behind the paywall was tried to be reached.

**Accepted gap:** no follow-up wave; from 30.12. 11:44 to the release of the 2027-Q1 collection nothing is acquired (CPD-0082).
