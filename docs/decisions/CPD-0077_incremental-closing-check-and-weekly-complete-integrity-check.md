# CPD-0077 — The closing check of an intake reads what is new or affected; the whole stock is checked weekly on its own

| Field | Value |
|---|---|
| Date | 2026-12-26 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Decided by | the operator, 25.12.2026: the closing check of an intake concentrates on new and changed data and on the dependencies they affect; a complete integrity check of the whole stock stays regular, weekly in particular. Number and terms agreed with the session that runs CO.PRE.PAN |
| Kind | change of a verification scope · new operation (`complete-check/1`) · change of when the controller's full audit is due |
| Scope | the finalizer of an intake (`src/coprepan/intake.py`); `src/coprepan/integrity.py`; `scripts/integrity_check.py` and its task installer; the age test of `incremental_check.checkpoint` |
| Builds on / amends / supersedes | amends the finalizer scope of CPD-0033 §"finalizer" and CPD-0037 (the finalizer's audit; D-F1 of `preservation_async_design_2026-12-19.md`, closed by this); builds on CPD-0009, CPD-0010, CPD-0065 |
| Does not change | any preserved byte, pack, layer, ledger row or manifest; the preservation contracts; the backup and its fixity rotation; `recovery.diagnose` without a scope (the full audit); what `incremental-check/1` checks (only when its weekly full audit is due, point 8); any receipt written before |
| Run report | [`docs/agent-runs/2026-12-26_incremental-closing-check.md`](../agent-runs/2026-12-26_incremental-closing-check.md) |
| Evidence | `tests/test_integrity_check.py`, `tests/test_incremental_check.py`; the run report |

## Context

The finalizer of an intake ran the full audit: every record table, all 12,360 workspace packs and about 184,000 layer
slots, every identity version against its extraction layer. In `in8` and `in9b` the diagnosis took 7,828 s and 16,798 s
(part timers did not exist yet). Its work grew with the stock, not with the intake. CPD-0033 had narrowed only the masters.

## Decision

1. **The closing check (`closing-check/1`)** is the finalizer's audit. The record tables are checked in full, as before:
   torn tails, chains and recorded run heads, ledger replay and its relation to the packs, requests, identity tables,
   candidates, every other table. **Re-hashed or re-read** are:
   - the workspace packs of the intake's runs (by outlet and day) and their preserved masters;
   - every workspace pack and layer answer that is new, or whose files have another name, size or modification time than
     when it was last verified (this includes layers written by processing since);
   - every open pack;
   - every pack and layer answer that a row appended since the last check names: a pack by the ledger or by a fetch id
     in any table (requests and their revalidations, discovery inputs and events, identity observations and versions,
     admission labels), a layer answer by its fingerprint; and the layer answers named by identity versions and admission
     labels of the intake's own fetches, however old the row. New rows of the ledger of scientific processing
     (`scientific/processing.jsonl`), which is no part of the acquisition record and is not checked here, pull in the packs
     and layer answers they name in the same way (never a master);
   - on the share, besides the intake's own: the masters of packs that rows of the **preservation ledger** appended since
     the last check name, or that were preserved since the last *closing* check, and every master that did not verify, or
     could not be read (damaged workspace pack, unreadable ledger), last time. Another intake's pack is read only once the
     ledger calls it `RAW_PRESERVED` with no promotion still open; its later row brings it in. Rows of other tables (a
     relabelling of the stock) read no master;
   - every identity version whose row is new or changed, belongs to the intake's fetches, or whose layer answer was read.
2. **An object verified earlier and now gone is damage** (`EVIDENCE LOST`), reported by every closing check until a
   complete check has named it in its receipt; then it leaves the list of verified objects. What the record still needs
   stays reported by the ledger and identity relations. There is no acknowledgement command.
3. **The complete check (`complete-check/1`)** re-reads every workspace pack and layer answer and the whole record, on its
   own (`scripts/integrity_check.py complete`). It takes no writer lock; the record tables are read from a copy cut at
   their last complete line at the start; an object that changes while it is read is read again and, if it keeps changing,
   listed as in flight, never as damage; an open pack written within the last hour is not opened. An interrupted run
   carries on within 72 hours. It writes a receipt (start, end, scope, counts, findings, code version, record heads).
4. **What was verified** is kept under `<RUNTIME>/checks/integrity/` with the signature of each object's files. These are
   caches: each carries the SHA-256 of its content. While one that is there is unreadable or does not fit, **nothing counts as
   verified**: the closing check reads everything, says so and names the file, and reports nothing as gone on the strength
   of the other files. **The next finished complete check heals this by itself**, whatever its result: after its coverage and
   its receipt it moves every coverage file that cannot be read, and is still as listed when the check started (name, size,
   time; for a check carried on, the start of its first attempt), to `<name>.damaged` (kept, one generation, read by
   nothing). A file that is new or changed since stays for the following check, a readable one is not touched, and a move
   that fails is no error: the same run adds what was moved and what was not to its receipt (`unusable_cache_files`). What
   such a file held is older than the check's start, so the check has read those objects itself. It reads no master: a
   failed master of another intake is derived again from an older readable closing record (that record's failed masters and
   the ledger rows since); if the unreadable record had no readable one before it, no later closing check reads that master
   (the intake that found it has it in its receipt; the backup's fixity rotation covers masters). Nobody removes single
   coverage files by hand: a removed one would let older records vouch again. What vanished cannot be read again, so the
   complete check reports it from the readable files although a closing record is unusable; only when its own earlier
   coverage is the unusable file can it not, and what vanished before it is then reported by no check from this list. A
   receipt that cannot be used counts as
   `FAILED`. Checks are ordered by a sequence number (`sequence.state`), not by the
   clock. What a complete check could not verify stays off the list until a check that **started after it ended** has
   verified it (a closing check that ran beside it does not override its finding). What a closing check could not verify
   stays off the list too when its record is older than the complete check or is the running intake's own earlier one,
   unless a later check verified it. The complete check writes its coverage before its receipt.
5. **The intake's receipt** states `verification.scope = "closing-check/1"` and a `closing_check` block: what was read,
   how many packs, layer answers, relations and masters were **not** read, and state, date and result of the last complete
   check. A missing, older than 8 days or failed complete check is shown in the intake report,
   `intake_operator.py status` and `storage_contract.py status`. **It is no hold, no gate and no approval step.**
6. **Weekly schedule:** Saturday 10:00, `scripts/install_integrity_task.ps1` (task `COPREPAN_WorkspaceIntegrity`, triggered
   daily with `--if-due`, so a run missed because the computer was off or busy is caught up). The installer was not run.
   *Amendment 2026-12-27 (before the installation):* a check that started at most 24 hours before a slot counts for that
   slot. The first production check began on Saturday 26.12. at 07:45, before the 10:00 slot, and the task would have repeated
   it the same day. The longest distance between two starts stays about 8 days, the age from which a state is shown. The task
   was installed on 2026-12-27 (run report of that day).
7. **No controller version and no receipt schema version changes.** A controller version governs what a plan requests; this
   changes only what a finalization re-reads, for whatever plan is finalized by this code. The receipt's new fields are
   additions; a receipt **without** `closing_check` was written by an audit that re-hashed the whole workspace.
8. **The controller's weekly full audit** (`incremental-check/1`, at an intake start more than 7 days after the last one)
   is not due while a complete check stands in for it: the newest receipt, of the expected schema and version, result `OK`,
   started not after now and at most 8 days ago, with no layer answer left in flight, and the complete check's coverage,
   where readable, names that receipt (else a later complete check was stopped before writing its own). This concerns the age alone: a
   missing, broken or invalidated check state and every incremental finding run the full audit as before. No rebase of the
   check state is added: on the real state of 2026-12-22 (145.9 MB) only 1.6 % of it repeats what an earlier row said, and
   a replay takes 1.4 s (measured on a copy).

## Before and after

| Object class | Finalizer before | Closing check now | Complete check |
|---|---|---|---|
| record tables, chains, run heads, ledger | all | all | all |
| workspace packs | all | this intake's, new or changed, named by new rows, open | all |
| layer answers (extraction, NLP, enrichment) | all | new or changed, named by new rows | all |
| identity version against its layer | all | new, changed, own, or layer read | all |
| preserved masters (on the share) | this intake's packs | also: named by new ledger rows, preserved since the last closing check, failed or unread before | none |
| leftovers on the preservation root (staging files) | listed | not listed (they decide no classification) | not listed |

Each closing check still reads every pack's index and manifest (which fetch is where) and lists every pack and layer
slot; what it leaves out is the pack bytes and the stored answers.

## What a damaged old object means now

"Old" = verified before, not touched by the intake. A change that alters size, name or modification time, and a deletion,
is found by the next closing check. A change that alters none of them (bit rot) is found as follows. With the weekly task
installed the longest delay is **7 days until the slot, plus the run** (up to 12 h by the task's limit); each day the
machine is off or busy at 10:00 adds one day. A state older than 8 days is shown.

| Object | Found by | Longest delay with the task | **Without the task** |
|---|---|---|---|
| record table, run record | every closing check; the complete check | next intake end, at most 7 days | at the next intake (controller checks and finalizer) |
| workspace pack (not of the intake) | complete check | about 8 days | **nobody regularly**: only the controller's weekly full audit, which runs only while intakes run, or the next reader |
| layer answer (not of the intake) | complete check; its next reader (the layer store hashes at every read) | about 8 days | **nobody regularly**, as above. No second copy of the answer exists (table below) |
| preserved master, raw index, preservation manifest (both roots) | the backup's fixity rotation (CPD-0072), unchanged | 90 days | 90 days |

**The installation of the weekly task is therefore part of this decision's effect.** A workspace pack has a preserved
master with the same bytes (≤ 90 days by the rotation).

### Second copies of the layer answers (checked 2026-12-26 in the code)

The layer answers live in `<RUNTIME>/layers` only. The preservation backup copies the **PRESERVATION root**
(`scripts/preservation_backup.py`, `_primary`; `primary_backup.py` additionally leaves out its `csd/` directory), and no code of this repository
copies the workspace's layers there or anywhere else. The CSD store holds tables **derived** from them for the documents of
a release (block texts, normalised unit texts, sentences, tokens, publisher metadata: `csd/press.py`), with its own BACKUP and
PRESERVATION copies (`csd/backup.py`, `csd/preserve.py`); it is not the answer and cannot put it back, and it holds nothing
of documents outside a release.

| Layer (`layers/…`) | Second copy of the answer | Content elsewhere | Rebuilt locally, without a paid call |
|---|---|---|---|
| `extraction` | none | released documents: block texts in the CSD store | yes: from the preserved pack bodies with the extractor version the identity row names (the versions are in the code, their templates in `config/extraction/`). Not re-proven here for every old version |
| `nlp_annotation` | none | released documents: unit texts, sentences, tokens in the CSD store | yes: the pinned local instrument (`es_dep_news_trf` and `es_core_news_lg` 3.8.0, spaCy 3.8.15, CPU); costs computing time; byte identity between runs is not proven |
| `enrichment` | none | released documents: publisher metadata in the CSD store | yes: a pure derivation from the page, its extraction record and the section map (`enrichment.derive`) |

No module of `src/coprepan` calls a paid provider for any of the three. Backups of the machine made outside this repository
were not checked.

## Alternatives considered

- **Keep the full audit in the finalizer.** Rejected by the operator.
- **A sample of old objects in the closing check.** Not asked for; a sample proves little and the weekly check reads all.
- **The complete check under the writer lock.** Simple, and it would stop intakes and processing for hours. Rejected.

## Consequences

- The finalizer's work follows the intake and what was processed since the last check, plus the unchanged checks on the
  record tables (which still grow with the record) and one listing of all packs and slots.
- The first closing check without any complete check and without an earlier closing check reads everything, as before.
  **Run `scripts/integrity_check.py complete` once after the merge.**
- The complete check loads the discovery tables once, like the audit before it (about 5 GB of commit at today's stock,
  derived from 1.3 GB on a quarter of the events).
- What a complete check found damaged is no longer taken as verified: the next closing checks read it again and report
  it in their verification, as the full audit did, until it is repaired.
- It reads beside production at below-normal priority with 2 reader threads. It defers under `PAUSE_IO`, in a quiet window
  of the resource policy and below 8 GiB free commit. The weekend rule of CPD-0035 concerns maintenance on the share; this
  check reads the local disk only, but CO.RA.PAN often processes large holdings at the weekend.
- `pack.seal` retries its rename when a reader holds the open pack, for about 6 s in all; a reader that holds it longer
  still fails the seal, which is then repeated.
- A complete check carried on after an interruption counts what the earlier attempt read; it may be resumed up to 72 h
  after its start, so its evidence for an object can be older than its end by 72 h plus the resumed run (at most 12 h by
  the task's limit). A row appended between the first attempt's read of an object and the second attempt's copy of the
  tables does not make a later closing check read that object again; a silent change in between is found by the next
  complete check. `started_at` (of the first attempt) is what the age test uses.
- An unusable cache file makes every closing check read the whole stock until the next finished complete check has moved it
  aside (point 4). While it is there closing checks report nothing as gone from the list; what the record needs stays
  reported by the ledger and identity relations.
- Another intake's pack whose promotion stays half-recorded is read on the share by no closing check until the
  preservation worker has finished it.

## Rollback

Revert the commits of this decision (the finalizer's call of `recovery.diagnose` with `master_scope`). The files under
`checks/integrity/` are ignored by the earlier code; receipts with a `closing_check` block stay readable. Remove the task
with `install_integrity_task.ps1 -Uninstall`, if it was installed. No data migration.

## Not decided here

- A second copy of layers; an on-disk index for the discovery tables (open in the scalability report).
