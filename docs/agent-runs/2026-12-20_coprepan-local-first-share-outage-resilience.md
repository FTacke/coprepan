# CO.PRE.PAN — local-first resilience against NEW_FS outages (CPD-0068)

```text
run_started_at:      2026-12-20T13:51:40+01:00   (first clock reading of the run)
run_ended_at:        2026-12-22T17:45+01:00 (activation checked; documentation afterwards)
timezone:            Europe/Berlin
wall_clock_seconds:  not meaningful (the run waited for the end of in9b)
```

**Status: PASS** for implementation, offline qualification, merge and activation (2026-12-22, section 6). The behaviour in a real outage is **not validated** (section 7).
Kind of run: **implementation, offline qualification and activation**.
This report does **not** claim a real outage, a real reboot or a deferred start in production: none was observed.

`EXTERNAL_API_USAGE = NONE`. No publisher request, no network access beyond the reads of the share's reachability made by the
read-only monitoring of the running wave (`Test-Path`), no model inference.

## 1. Brief

Operator brief of 2026-12-20 (pasted, German): a consistently local, NEW_FS-outage-resilient production architecture after
CO.RA.PAN's DEGRADED_LOCAL principles, adapted to press data. Acquisition and scientific processing independent of the share's
momentary reachability; raw data locally complete, atomic and hash-verified (use of C: and D:, physical independence checked);
asynchronous preservation that catches up by itself; authorised acquisitions may start with the share away when the local safety
state allows; earlier pending preservation must not block the next run; local scientific processing of verified raw data before
preservation with explicit status and provenance separation, the adaptive country balance taken into account; acquisition end,
preservation end, scientific processing and release separated; a finished intake must not stay armed for hours because of the
share; release, deletion approvals and final proofs unchanged; spool bounds re-sized from real data for multi-day outages; reuse
existing indices, receipt optimisations and worker mechanisms; restart after a reboot; no own logon routine (CO.RA.PAN improves
`newfs_recovery`); isolated worktree; resource-aware subagents (Sonnet medium/high); qualify the outage scenarios; no change to the
running `in9b` wave, its checkout or production state; merge, push and activation conditionally authorised after in9b; no new
acquisition.

## 2. Starting state

- Primary checkout `main` = `origin/main` = `141c47e` (baseline of in9b), clean; `in9b-20261220-48h` RUNNING since 11:09 (armed).
- Worktree `C:\dev\panhispanic_media_corpora\worktrees\coprepan\local-resilience`, branch `ops/local-resilience-2026-12-20` from `141c47e`.
- CO.RA.PAN 3.0 (`C:\dev\panhispanic_media_corpora\corapan`) read only (survey by a read-only subagent; nothing run there).

## 3. Survey (what depended on the share)

CO.RA.PAN (read-only): DEGRADED_LOCAL in `docs/architecture/STORAGE_AND_RETENTION_POLICY.md` §13w/§13y, D149, D164, `NEWFS_ACCESS_RECOVERY.md`;
modes NORMAL/DEGRADED_LOCAL/RECOVERING/DEGRADED_BLOCKED; CAPACITY offline policy (outage age a risk signal, local capacity the only
stop); "a local copy is never preservation"; interactive tasks only (a reboot without logon waits).

CO.PRE.PAN (`141c47e`), six places on the critical path: (1) the start (readiness, target marker, preflight; the crash of 01:13
with an uncaught `StorageRootUnreachable` after the local arming commit); (2) the finalizer (read-back and recovery diagnosis on
the share; in8 stayed armed 22:24–00:35 because the disarm followed the finalizer); (3) spool copies never released in the `/6`
path, a non-empty spool refusing the next start; (4) units only when every item is `RAW_PRESERVED`; (5) scientific processing only
on units (stock STALE after 12 h of outage, the adaptive controller pacing down, the next start refused); (6) no worker restart
after a reboot. Spool policies inconsistent (intake 10 GiB / 20 GiB floor; manual drain 50 GiB / 60 GiB floor).

## 4. Measurements (2026-12-20, read-only)

| What | Value | Label |
|---|---|---|
| C: | disk 0, Micron NVMe SSD, 951.6 GB, 138.8 GB free; holds RUNTIME | measured (`Get-Disk`, `Get-Volume`) |
| D: | disk 1, Kingston XS2000 USB SSD, 3,815.4 GB, 2,096.3 GB free; holds SPOOL and BACKUP | measured |
| largest acquisition day so far | 2026-12-12: 1,391 packs, 0.90 GB | measured (pack names, workspace) |
| in8 pack volume | about 0.2 GB for 3,815 requests, about 53 KB per request | measured (packs of 2026-12-19) |
| bytes per day at the ceiling of 20,000 requests / 24 h | about 1.1 GB | estimate |
| workspace packs total | 28,456 files, 4,083 MB | measured |

## 5. Decision and implementation

[CPD-0068](../decisions/CPD-0068_local-first-operation-against-share-outages.md); storage index §23; resource policy `2026-12-20.1`
(`local_first`). Commits on the branch: `6b02fe8` (foundation), `6e83dd6` (lifecycle, worker/spool, science), `45b8731` (record,
scenarios, controller-side spool release), `a98363d` (first review's fixes), `f8aea5f` (second review's fixes), `b809f47` (third
review's fixes).

### 5.1 What the decision changes

- **Copy states.** A pending pack is `DUAL` when a verified spool copy of pack and index lies on a volume other than RUNTIME's, else
  `SINGLE`. Single-copy packs keep the unchanged `pending` bounds (5,000 packs / 5 GiB / 72 h). Dual-copy packs are bounded by
  `local_first.dual_copy`: 15,000 packs / 16 GiB / 336 h, a risk signal from 72 h, and a SPOOL floor of 60 GiB. One spool ceiling
  (32 GiB) applies to every writer: the controller, the worker and the manual drain.
- **Start without the share** (`DEFERRED_LOCAL`). The start uses the cached last verified target identity
  (`state/preservation_target_identity.json`, `CACHED_LAST_VERIFIED`). Every refusal after the arming ends in a clean disarm.
  Earlier pending preservation is a bounded *debt*, not a stop; the new plan's own unhanded packs count as managed.
- **Lifecycle separation.**
  - Disarm at the end of acquisition, before drain and finalization.
  - A **local close-out** follows without the share. It seals the intake's own open packs and hands them over, reconciles, closes
    unfinished runs, applies receipts and publishes units. It stands only when every own pending pack has an inbox entry.
  - Finalization (read-back on the share) waits while another intake runs or is not closed out.
  - A ledger-writer lock serialises run, drain, finalize and close-out.
  - A running controller publishes the units of intakes that are already closed out.
- **Worker and spool.**
  - The spool copy is released only after a receipt plus a verified master; the controller side covers packs preserved inline.
  - The supervisor's `ensure` is called by every tick, so a reboot plus logon restarts the worker.
  - A `gave_up` marker stops endless restarts; an operator `start` or a stable child clears it.
- **Local scientific processing.**
  - Local units (`coprepan-exchange-local-unit/v1`, `raw_basis = LOCAL_VERIFIED`, write-once) admit verified local raw data to
    scientific processing and to the adaptive country balance.
  - The regular unit pins feed and selection to the local one.
  - Export, CSD, release and deletion approvals exclude `LOCAL_VERIFIED` (`PRESERVATION_PENDING_LOCAL`) until `RAW_PRESERVED`.
  - The exception is written into AGENTS.md §10.
- **Unchanged.** Fixity, holds, scientific criteria, publisher limits, release and deletion approvals, and the final proofs. Without a
  `local_first` section in the resource policy, every path behaves as before.

### 5.2 How it was built

Sub-agents (Sonnet, medium/high) worked in this worktree on disjoint files. A: lifecycle and start. B: worker, spool, supervisor.
C: science, exchange, CSD. D: scenario qualification. F1–F5: review fixes. Three independent reviews (Opus) were run against the
branch diff.

| Review | Findings | Fixed in | Most important |
|---|---|---|---|
| 1 | 15 | `a98363d` | close-out completeness, coexistence of two intakes, performance of the copy-state split, CSD gate on local units |
| 2 | 9 | `f8aea5f` | unpreservable foreign packs (e.g. the deferred qualification packs of 2026-12-17) would have livelocked starts and controllers; now only handed-over packs count; locked state merges |
| 3 | 6 | `b809f47` | close-out without inbox entries, worker-refused foreign packs, broken legacy spool records, finalize narrowing gated on `local_first`, reconcile retry, start debt of own outlets |

No review found a violation of the core invariants (fixity, "a local copy is never preservation", holds, publisher limits).

### 5.3 Qualification

Scenario tests (`tests/test_local_first_scenarios.py`, S1–S10, offline with a simulated share) cover:

- an outage before the start and during acquisition;
- a restart with pending preservation;
- local processing during the outage;
- the reconnection;
- repeated outages;
- an idempotent catch-up.

Further tests: `test_local_first_lifecycle`, `_spool`, `_science`, `_coexistence` and `_followup`, all in
`tests/suites/foundation_contract.txt`.

| Run | Result |
|---|---|
| full suite on `a98363d` | 2,986 passed, 20 skipped, 0 failed |
| full suite on `f8aea5f` | 3,002 passed, 20 skipped, 0 failed |
| full suite on `b809f47` | **3,014 passed, 20 skipped, 0 failed** (16 min 56 s) |
| CSD tests + local-first science, CSD interpreter (pyarrow 26.0.1) on `b809f47` | **206 passed** |

### 5.4 Limits that remain

- Independence is checked by volume (`st_dev`) in code. That C: and D: are different physical disks was measured once with
  `Get-Disk`. The BACKUP shares the spool's USB disk, so a loss of disk 1 takes both.
- A damaged spool copy is found only by the full verification before a local unit, not continuously.
- The finalizer holds the ledger-writer lock for its run (about 2 h in8). A closed-out intake therefore finalizes only between
  waves.
- The tasks are interactive: after a reboot nothing runs until the operator logs on (same as CO.RA.PAN). There is no own logon
  routine; share recovery stays CO.RA.PAN's `newfs_recovery`.
- Handed-over packs the worker refused for their content hold their own intake's acquisition until the operator clears them.
  Foreign ones are only reported.
- **Not proven in production:** a real outage, a reboot during a wave and a deferred start. They are qualified offline only.

### 5.5 Added before activation (operator brief of 2026-12-20, evening)

The operator asked for four further points before the already authorised merge. Commits `3e17d46`, `d44a141`, `e3bdc4c`.

| Point | Finding | Change |
|---|---|---|
| Task lifetime against the 14-day debt | the intake task repeated for 10 days only | repeats without end, also at logon; removes itself when the intake is finalized, reported and cleanly disarmed |
| Back-to-back acquisitions | an ended intake could be overtaken wave after wave | one later intake may overtake it; a further start waits while the finalization can run (share there, no hold, no backup), at most 72 h from the first refusal |
| Restart after logon outside an acquisition | only the tick of an unfinalized intake ensured the worker | permanent task `coprepan-preservation-watch` (at logon, every 15 minutes); never resumes an acquisition, never touches older intakes |
| Session E and the NEW_FS routine | see below | none needed |

The two tasks' PowerShell was checked on this machine with a throwaway task (both triggers, no repetition end, `Interactive`, removed
again). An independent review (Sonnet) found that the overtaking gate could block every start for good when a finalization cannot
finish, and that a watch failing under `pythonw` left no trace; both fixed in `e3bdc4c`. It also noted that a clean `stop` of the worker
removes its own STOP file, so the watch starts it again: `stop --keep-stop` keeps it down (runbook §12).

- **NEW_FS recovery (CO.RA.PAN, read-only):** compatible. The routine only adds connections and disconnects none; CO.PRE.PAN reads none
  of its files. CO.RA.PAN's preservation mode still holds CO.PRE.PAN transfers, as before.
- **Science interfaces:** Session E was not reachable. At the operator's request another session reviewed them read-only at
  `e3bdc4c` (code only, no tests): no contradiction, merge with `main` conflict-free. Noted and left as known limits:
  `documents_local_basis` counts different sets in the processing status and in the stock; `delivery.raw_basis` is historical (only
  `current_raw_basis` says what is true now); the basis changes only after a processing tick has checked the regular unit's pack; a CSD
  intake interrupted between freeze and commit, with the regular unit admitted meanwhile, needs a person.

| Run | Result |
|---|---|
| full suite on `e3bdc4c` | **3,028 passed, 20 skipped, 0 failed** (16 min 58 s) |
| CSD tests + local-first science, CSD interpreter, on `e3bdc4c` | 206 passed in eight further runs; **one first run had 1 failure** whose test name was not captured (not reproduced) |

## 6. Merge and activation (2026-12-22)

| Step | Evidence |
|---|---|
| Precondition | `in9b` finalized (17:19, PASS), disarmed, worker drained and stopped, readiness post-disarm READY |
| Gate | on the branch with `main` merged in (3a917b5): full suite 3,029 passed, 19 skipped (16 min 38 s); seven CSD and science modules with the CSD interpreter 206 passed |
| Merge | 1469224 (`--no-ff`), tree identical to the tested one, pushed |
| Policy | `config/resource_policy.json` on `main`: version `2026-12-20.1` with `local_first` |
| Task | `coprepan-preservation-watch` registered from the primary checkout: at logon and every 15 minutes without an end; first run result 0; a run by hand found nothing waiting |
| Live tasks on the new code | scientific processing 17:41 `RAN`, stock snapshot with the new `local_basis` fields (0 local documents); CSD cycle 17:42 `OK` |

The preservation worker is stopped. That is right while nothing waits: the watch or the next intake starts it.

One run of the CSD tests on an earlier commit had failed once without its name being recorded. It did not occur again in eight repetitions or in this gate; its cause is unknown.

## 7. Not validated in production, and limits

- **Never observed:** an outage of several days, a reboot with preservation pending, a start with the share away (`DEFERRED_LOCAL`), local units (`LOCAL_VERIFIED`) and their later replacement, an overtaken finalization.
  The share was away for about half an hour on 2026-12-22, but on the old code and inside a window without transfers.
- The tasks need a logged-on user; the VPN needs a person.
- BACKUP and SPOOL share one USB disk.
- A finalization holds the ledger while it re-hashes the masters on the share; `in9b` needed 4.7 h.
- A refused pack that was handed over holds its own intake until a person decides.
- Interfaces to the science, from the read-only review of 2026-12-20: `documents_local_basis` has two bases (processing status and stock); `delivery.raw_basis` is historical, the present basis comes from
  `current_raw_basis`; `exportable()` without `pending_local` does not exclude local documents (its only caller passes it); a CSD intake interrupted between freeze and commit can need a person.
- The original scientific session was not reachable; another session made that review.
- No new acquisition without a separate authorisation. The first one is also the first production use of these rules.
