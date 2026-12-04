# 2026-12-04 — CO.PRE.PAN storage decoupling, preservation backlog and the one-hour intake

**Status:** `PASS` within the brief's scope. The storage path is decoupled and verified, the backlog is preserved and backed up,
and the one-hour intake ran and was finalised and disarmed. The larger wave is prepared, not authorised (§9).
`EXTERNAL_API_USAGE = NONE`.

| Field | Value |
|---|---|
| Brief | "Session_D – CO.PRE.PAN_v3: Storage-Entkopplung, Preservation und autonomer Intake" (2026-12-04) |
| Start | `main` = `origin/main` = `423c242`, clean; worktree `worktrees/coprepan/storage-decoupling`, branch `ops/storage-decoupling` |
| Parallel | Session_E (scientific pipeline; CPD-0048–0050, 0052–0053), coordinated by message: numbers, files, holds semantics, canary handover |
| Decision | [CPD-0051](../decisions/CPD-0051_storage-decoupling-slow-share-and-spool-on-d.md) |
| Evidence | [`docs/intake/reports/in3-20261204-1h/`](../intake/reports/in3-20261204-1h/FINAL_REPORT.md), [handoff to CO.RA.PAN](../crosscorpus/HANDOFF_CORAPAN_SHARE_SLOW_2026-12-04.md), [preparation of the larger wave](../intake/wave/in3-24h-wave_PREPARATION_2026-12-04.md), [storage §22](../storage/INDEX.md) |

## 1. Preflight

- **Repository:** `main` clean; the switch `disabled`.
- **Roots:**
  - RUNTIME `C:\…\coprepan_workspace`;
  - SPOOL `C:\…\coprepan_storage` (empty);
  - PRESERVATION the institutional share (NEW_FS);
  - BACKUP `D:\projects\…\coprepan\backup`.
- **Devices:** C: is internal NVMe (200 GB free); D: is a Kingston XS2000 on USB (1,356 GB free). They are different physical
  devices.
- **CO.RA.PAN:** busy (live captures, reservoir workers, its preservation and backup reconcile). Its advisory read `SHARE_SLOW`,
  `NORMAL`/`CONTINUE`, probe 1.5 s.
- **Backlog:** 190 packs `PRESERVATION_PENDING` (110 from the weekend of 14/15 Nov, 80 from the holdout of 28 Nov), single copy on C:.

## 2. The cause of the permanent `SHARE_SLOW` (evidence)

- **The rule** (CO.RA.PAN, `preservation_mode.py:320`, read only): a probe is slow above max(3 × best, best + 0.5 s), and two in a
  row set the flag. With the best probe at 0.375 s, the threshold is **1.125 s**. The probes of the day were 0.4–1.5 s.
- **The flag is relative, not a statement that the share is unusable.** In CO.RA.PAN's own use it routes verdict reads to the
  replica (mode `NORMAL`, decision `CONTINUE`), and CO.RA.PAN writes under it.
- **The blockage was CO.PRE.PAN's reading** (CPD-0035: every `SHARE_SLOW` holds all maintenance). The result: ten deferred
  weekday backups (16 Nov–27 Nov) and no promotion.
- **Not observed:** a degraded share, an outage, an authentication problem, a mutual lock. NEW_FS answered every CO.PRE.PAN
  request of the day in 0.03–0.7 s.
- **CO.RA.PAN side:** a precise handoff with three concrete suggestions (an absolute floor, documented hysteresis, a stated
  meaning for other readers): [handoff](../crosscorpus/HANDOFF_CORAPAN_SHARE_SLOW_2026-12-04.md). Nothing in CO.RA.PAN was
  changed.

## 3. Storage architecture and roles now

| Role | Root | Device | Function |
|---|---|---|---|
| RUNTIME | `C:\dev\…\coprepan_workspace` | C: NVMe | acquisition, sealed packs, ledgers, caches |
| SPOOL (new root, CPD-0051) | `D:\projects\…\coprepan\spool` | D: USB | verified write-ahead copy of a pending pack while the primary is held; released only after verification on the primary |
| PRESERVATION | NEW_FS (institutional share) | network | the only authority for preserved objects |
| BACKUP | `D:\projects\…\coprepan\backup` | D: USB | second verified copy of the primary |

**Spool and backup on D: are kept apart:**
- They are sibling directories (contract S1/S2) with their own records: `preservation-spool/v1` and backup receipts.
- Their lifecycles differ: the spool deletes only its own copy after the drain has verified the object on the primary (P7); the
  backup is never cleaned by the spool code.
- They share the free-space floor of D: and the spool's ceiling of 50 GiB.

A file on D: alone is never called a second copy of the primary. The joint storage contract is unchanged; `storage_contract.py
check` reports no problem with the new SPOOL root.

**Workflow:** acquisition (C:) → sealed pack → direct promotion when the gate is open; otherwise a verified spool copy (D:) →
throttled, verified drain to NEW_FS → incremental backup to D:.

## 4. Changes to the resource control (CPD-0051, policy `2026-12-04.1`)

- **Slow but usable:** a `SHARE_SLOW` observation counts as slow but usable when all of these hold: CO.RA.PAN is
  `NORMAL`/`CONTINUE`, the share is reachable, and the probe is ≤ 5 s.
  - It permits maintenance and new transfers **throttled only**: 20 packs a step, a backup run of at most 30 minutes, the hold
    re-checked between objects.
  - Held exactly as before: degraded, recovering, stale, a slower or unmeasured probe, `PAUSE_IO`, calendar, quiet windows.
- **Quiet windows:** new preservation transfers also wait in CO.RA.PAN's quiet windows. The acquisition goes on into the spool.
- **Escalation** (`scripts/storage_spool.py status`) when:
  - the backup was deferred three times in a row;
  - a pending pack has only one copy.
- **Fixed windows or opportunistic transfers:** both, combined. The calendar and the windows are the frame. Inside it,
  opportunistic throttled steps run while the share is usable. No full inventory and no unbounded catch-up.
- **Repair found during the run:** the spool's drain promoted without the target's manifest cache. Each object therefore made
  `preservation.promote` read every manifest of the area on the share, a full inventory per object.
  - The first real drain was stopped after 8 minutes, before anything was released (nothing lost; promotion is idempotent).
  - The fix: every drain promotion now gets the cache, which was filled from the verified backup in 38 s with local reads only. A
    cold cache refuses, and the drain script refuses to run without a cache.

## 5. Preservation and backup balance

| Step | Result |
|---|---|
| Spool copy of the backlog on D: | 190 packs = 380 objects (85.7 MB) copied and verified (380/380 re-hashed) in 82 s; the primary was not contacted |
| Drain to NEW_FS | 2 + 188 packs in 11 throttled steps (`TRICKLE`): 20 packs in 281–339 s (about 7 s per object); every master verified on the primary before the spool copy was released; ledger `RAW_PRESERVED`; 0 pending, spool empty |
| Backup 1 (incremental, throttled) | `BACKUP_VERIFIED`: 760 new objects copied, 9,576 in all, 0 problems, fixity slice of 300 re-read on both roots, 279 s |
| Backup 2 (after the intake) | `BACKUP_VERIFIED`: 80 new objects, 9,656 in all, 0 problems, 88 s |
| Earlier today | the scheduled backup of 07:00Z was verified (it was the first since 13 Nov) |

**Single-copy risk: none remains.** Every pack is on NEW_FS, in the backup on D:, and in the workspace on C:. The holdout data,
reference and review answers are protected as before; the reserve was not opened.

## 6. The one-hour intake `in3-20261204-1h` (DIA-2026-12-04-1)

| | |
|---|---|
| Authorisation | delegated record `config/intake/authorizations/2026-12-04_one-hour-intake.json`, plan `in3-20261204-1h` (sha `61a543e0…`), committed once; valid 2026-12-04 |
| Scope | 20 QUALIFIED outlets, 19 countries, 33 channels (rss, sitemap, sitemap index, section page, combinations) |
| Gates | clean tree, HEAD = origin/main, full suite on the arming commit (2,359 passed), baseline frozen, preflight READY, spool empty, 25 access holds |
| Window | acquisition 15:48:51–16:48:51 local; finalised 16:56; disarmed clean 16:56 (file, HEAD, origin/main); the scheduled task removed itself |
| Requests | **79 of 400**; robots, channel and discovery documents 76, items 3; at most 6 per outlet (ceiling 30); none after the deadline |
| Preservation | 71 answers with a body, **all `RAW_PRESERVED` directly on NEW_FS**, read back and re-hashed (`PASS`); then backed up (§5) |
| Verification | all 7 checks `PASS`: nothing open, every answer preserved, read-back and fixity, recovery `CLEAN`, budget, no request after the deadline |
| Errors / restarts | 0 / 0 |
| CO.RA.PAN | advisory unchanged every 5 minutes: `SHARE_SLOW`, 1.5 s, `NORMAL`/`CONTINUE`; no impairment observed |

**Item yield: only 3.** This is a planning limit, not a defect. The plan had `backlog_items_per_outlet_cycle` 0 and channels
polled every 3600 s, so only items listed new between two polls were taken, and the second poll would have fallen after the
deadline. At the first poll 2,526 listed items were older stock, 153 undated, 3 new inside the window.

The run therefore qualifies the real path of controller /3:
- discovery and the interleaving of cycles;
- request accounting, and deduplication at acquisition level (never-fetched candidates only);
- direct preservation with read-back, and recovery;
- finalisation and disarming.

It does **not** qualify item throughput. The 3 pages were handed to Session_E: the run id, the fetch ids, and a declaration that
nothing is a holdout, in a file outside git. Session_E processed them end to end offline (its report):
- 2 `DONE_ANNOTATED`;
- 1 `HELD_SCIENTIFIC` (`cr_la_nacion`, its scientific deferral).

No extractor was activated in production.

## 7. Coexistence with CO.RA.PAN, as measured

- CO.RA.PAN's own advisory never changed during the drain, the two backups or the intake: probe 1.5 s, `NORMAL`/`CONTINUE`.
- CO.PRE.PAN ran at below-normal priority and one request at a time; transfers were throttled.
- CPU and share throughput of CO.RA.PAN were not measured beyond its advisory. That is the limit of this statement.

## 8. Tests and git

**Tests:**
- New `tests/test_storage_decoupling.py`: 17 tests covering the slow-share reading with every hold, the spool on another device
  (verified, idempotent, interrupted and completed, full), the throttled and verified drain, the manifest cache handed to every
  promotion, and the quiet-window transfer hold.
- Full suite on the branch **2,330 passed**, 15 skipped; 2,359 on the arming commit (main with Session_E's work). The final
  integrated state is in the commit message of this report.

**Commits on `main`:**
- `2ec8845` CPD-0051;
- `f3f7f30` the drain repair;
- `eddeedd` the record and plan;
- the intake operator's arm, baseline and disarm (`80aee32`, `9ee8a47`, `9edcf23`);
- this report, the preparation, the handoff, the quiet-window rule and the imported intake report.

The machine configuration (`.env`, gitignored) points `COPREPAN_SPOOL_ROOT` to D:.

## 9. Prepared: the larger intake (not authorised)

[`in3-24h-wave_PREPARATION_2026-12-04.md`](../intake/wave/in3-24h-wave_PREPARATION_2026-12-04.md):
- a 24-hour wave of controller /3 on 77 outlets (the in3 draft minus `cl_the_clinic`, held since 28 Nov);
- backlog 1 instead of 0;
- 8,000 requests at most, per outlet 900, per origin 1,000;
- start on a weekday at 08:00; night transfers spooled on D: and drained in the morning.

Capacity is far from every bound (about 0.25 GB of raw data a day). The draft of the operator's authorisation is in the file.
The alternative is two 12-hour day blocks.

## 10. Remaining blockers and handoffs

- **No technical blocker remains for the larger intake.** It needs the operator's release (a new record) and the plan rebuilt with
  allowances and validated on the day.
- **CO.RA.PAN:** the slowness rule's meaning for other readers is a request to CO.RA.PAN, not a blocker; CO.PRE.PAN works with
  it as it is.
- **Session_E:** the processing of the canary's three pages is in its run.

**The next operator decision is only the release of the larger intake.**
