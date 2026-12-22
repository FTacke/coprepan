# CSD press: activation guide for the 15-minute operation (PREPARED, NOT ACTIVATED)

**Status:** preparation only. No scheduled task exists, none is created by any code on branch `arch/crosscorpus-dataset`, and
productive activation is not authorised. This guide lists what an operator does to activate, in order, and what each status
of the cycle means. The measured figures are in the closing report
`docs/agent-runs/2026-12-15_coprepan-csd-phase3-closure.md`.

## 0. Clean baseline (cross-corpus decision of 2026-12-15, CPD-0062)

The activation starts from a **clean baseline**: no earlier development release is migrated or preserved, and **`full-1` is a
temporary development stock**, not a predecessor. The binding release history begins **without a predecessor release**.
Scientific processing results (ledger, native stock) stay fully preserved. Storage integration and controlled cleanup are
coordinated separately; nothing is deleted or migrated by this guide or by any tool of this branch. Consequences:

- the first productive store is built fresh from the ledger and native stock; there is no chain to continue from `full-1`;
- the press spec declares `references` (text 4.0, R4.5; `press.REFERENCES`: relations / reuse / `target_document_id` →
  `recompute`) **from the first state**, so its sha never changes later and no `spec_change` is needed;
- D7 (backup) applies to the new store only; the holding copy of `full-1` is not backed up as a release.

## 1. Decisions needed before activation (operator; none is taken here)

| # | Decision | Proposal from this work |
|---|---|---|
| D1 | Activation of the continuous CSD intake | — |
| D2 | Productive store location and its storage class (in CO.PRE.PAN's own namespace; Session D owns storage decisions) | — (open; the interim holding copy of `full-1` is not such a location) |
| D3 | Joint adoption of the contract | **done**: text 3.3 (CPD-0061, CO.RA.PAN D209 `987a87b75`) and text 4.0 (CPD-0062, CO.RA.PAN D211 `3c1c190a6`), both adopted jointly on 2026-12-15, not activated. R4.3 deferred; R4.5 point 1 (legal reach of a withdrawal) open |
| D4 | Compaction thresholds | 64 staging segments, 512 MiB, 168 h, 50,000 PARTIAL rows per (table, layer); one run a day, outside the intake |
| D5 | Lifecycle: the last N working states kept | N = 8, plus releases, pins, recovery states |
| D6 | Seal age for a qualified read | 7 days |
| D7 | Backup rhythm of the (new, baseline) store | one controlled copy (`copy-store`) a day to the backup role, verified there |

## 2. The jobs to schedule (after D1–D7)

| Job | Command | Rhythm | Lock |
|---|---|---|---|
| intake cycle | `csd_press.py cycle --runtime … --ledger … --store … --index … --status-dir …` | every 15 min, offset from Session D's run | the store's writer lock (taken inside the intake) |
| compaction | `csd_press.py compact-due --store … --state <head>` | once a day, at a quiet hour | writer lock, so it never runs during an intake |
| backup | `csd_press.py copy-store --store … --to <backup>/<date>` | once a day | the source's writer lock while copying; the copy is fully verified |
| reconciliation | `csd_press.py reconcile --ledger … --store … --index …` | once a week | none (read only) |
| lifecycle report | `csd_press.py lifecycle --store … --index …` | once a week | none (read only; it removes nothing) |

Session D stays independent: the cycle reads Session D's ledger (append-only) and the native objects, and writes only the CSD
store, its work index and the status directory. It takes no lock Session D uses. An incomplete last ledger line waits for the
next cycle.

## 3. What a cycle does, and its statuses

`csd_cycle_status.json` in the status directory is replaced atomically after every cycle; `csd_cycle_log.jsonl` gets one line
per cycle. Exit codes: 0 `OK`, 1 `FAILED` or `VERIFY_FAILED`, 3 blocked.

| Outcome | Meaning | Who acts |
|---|---|---|
| `OK` | state frozen (incremental freeze; the predecessor's validation carried where proven), verified on this copy, sealed; compaction-due and lifecycle reported | nobody |
| `FAILED` | the intake raised; nothing was committed; the next cycle retries from the same cursor | nobody, unless it repeats |
| `TRANSIENT_FAILED` / `UNKNOWN_FAILED` / `BACKOFF` | (2026-12-22) a reversible (resp. unknown) failure; nothing was committed; the next try waits for `retry_after` (4 h at most resp. 6 h); `episode` and `attention` in the status say how long and what | nobody (exit 3 resp. 1 while it lasts; `CRITICAL` after 72 h resp. 24 h is the cue to look) |
| `BLOCKED_FAILURES` | 3 INTEGRITY failures in a row (cause `INTEGRITY`, error named); the cycle stops trying. Reversible and unknown errors never lead here | a person: fix the cause, then `cycle --reset "<reason>" --by "<name>"` |
| `BLOCKED_LOCK` | the writer lock is held and its owner is not provably gone (a live writer, another host, an old-format lock, an unreadable journal) | a person, if it persists: the status names the blocker |
| `VERIFY_FAILED` | the new state did not verify on this copy | a person: the seal is withdrawn and gated readers refuse the state |

Lock recovery (`lock_recovery.recover`) happens inside the cycle. It takes over a lock only when the owner's process is
provably gone (pid absent, or the pid now belongs to a process with another start time), never because of age. The old lock
is kept (`.writer.lock.stale-*`) and the takeover is logged (`.writer.lock.recovery.jsonl`). A begun intake is then adopted or
redone by the next intake.

Conditions that stop everything and always need a person: `LedgerChanged` (the processed ledger prefix changed), a changed
scope version, the index head not matching the store, more than one begun intake.

## 4. Monitoring

Watch `outcome`, `consecutive_failures`, `blocker` and `at` in the status file. Alert when:
- the last `OK` is older than 1 hour;
- the outcome is any `BLOCKED_*` or `VERIFY_FAILED`;
- `steps.compaction_due.due_pairs` > 0 for longer than a day.
The per-intake figures (`steps.intake`: documents, new rows, seconds, `freeze_validation` with carried/validated entries) are
the trend to watch for corpus growth.

## 5. Deactivation

Disable the scheduled tasks. The store, the work index and every state stay as they are. Nothing needs undoing: a later
cycle continues from the cursor.

## 6. Not prepared here

Release freezes (a release decision binds an existing verified state), external archive transfer, migration of the native
layers (S8), and any productive Studies use, which needs D1–D3.
