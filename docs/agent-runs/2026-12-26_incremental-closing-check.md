# 2026-12-26 — CO.PRE.PAN: incremental closing check of an intake, weekly complete integrity check

```text
Status:              PARTIAL: the review's findings are fixed and both full suites have run (section 7). Not claimed: any effect in
                     production (nothing is merged, no finalizer has run it, the weekly task is not installed, no complete
                     check of the real workspace has run); the durations on the real stock (estimated, section 5).
run_started_at:      2026-12-25T23:59:37+01:00
run_ended_at:        2026-12-26T02:11:51+01:00 (last clock reading before the last commit)
timezone:            Europe/Berlin
Kind:                implementation; nothing merged, pushed, published or activated
EXTERNAL_API_USAGE = NONE. No publisher request, no intake, no paid provider, no HPC job, no share access.
```

Run by a sub-agent. Order: the operator's decision of 25.12.2026, decision
[CPD-0077](../decisions/CPD-0077_incremental-closing-check-and-weekly-complete-integrity-check.md). It closes open decision 1 of
[the scalability run](2026-12-25_scalability-coprepan.md). Numbers are marked **M** (measured), **D** (derived) or **H** (hypothesis).

## 1. Where this stands

| State | |
|---|---|
| Committed | yes, branch `perf/finalizer-scope-2026-12-26` from `main` `30ccc25`, `origin/main` merged in up to `b09c8bf` |
| Published on `main` | no (not ordered) |
| Merged into `main` | no |
| Pushed | no |
| Checkout | `C:\dev\panhispanic_media_corpora\worktrees\coprepan\scalability` (an ordinary clone), kept |

Nothing in the main checkout, the workspace, a store or a scheduled task was changed. The real workspace was only listed and
read with plain Python (receipts, directory listings, a sample of packs and layer slots, copied to the session's scratch
space and deleted).

## 2. What changed

| File | Change |
|---|---|
| `src/coprepan/recovery.py` | `diagnose` asks a scope what to re-hash (`ReadEverything` = the full audit, the default) |
| `src/coprepan/incremental_check.py` | the age test of the weekly full audit accepts a recent complete check |
| `src/coprepan/integrity.py` (new) | closing check, complete check, coverage, status |
| `src/coprepan/intake.py`, `intake_report.py` | the finalizer runs the closing check; receipt `verification.scope`, `closing_check`; report paragraph |
| `src/coprepan/pack.py` | the rename that seals a pack is retried (a reader may hold the open file) |
| `scripts/integrity_check.py`, `scripts/install_integrity_task.ps1` (new) | the weekly command; the installer, **not run** |
| `scripts/intake_operator.py`, `scripts/storage_contract.py` | age and result of the last complete check in `status` |
| `tests/test_integrity_check.py` (new, release gate), `tests/test_finalizer_io.py` (docstring) | |
| docs | CPD-0077, registry, architecture index, storage §8 and §21.2, terminology §36, status |

## 3. The closing check's dependencies (derived from the code)

Re-hashed or re-read by an intake's closing check:

1. **Own:** the workspace packs of the intake's runs (by outlet and day, `_packs_of`) and their masters; identity versions of
   its fetches; layer answers named by identity versions and admission labels of its fetches, however old the row.
2. **New or changed:** every pack and layer answer whose files (names, sizes, modification times) are not those last
   verified, including NLP and enrichment layers written by processing since; every open pack.
3. **Named by rows appended since the last check**, in any record table and in `scientific/processing.jsonl`: packs by pack id
   or through a fetch id's ledger row (ledger transitions, requests and their `revalidates`, discovery inputs and events by
   `input_fetch_id`, identity observations and versions, admission labels); layer answers by their 64-digit fingerprint.
4. **Masters on the share:** own packs. Of other intakes: packs that new rows of the preservation ledger name, packs that
   ledger rows report `RAW_PRESERVED` since the last *closing* check (a complete check reads no master and does not move
   that point), and masters that did not verify or could not be read last time; each only once the ledger says
   `RAW_PRESERVED` with no promotion open.
5. **Gone:** a pack or layer answer verified earlier and no longer there is reported as `EVIDENCE LOST`, until a complete
   check has named it in its receipt.

The record tables (torn tails, chains, run heads, ledger, requests, identity, candidates, other tables) are checked in full,
as before. The pack index and manifest of every pack are still read (which fetch is where). Not listed any more: leftovers on the preservation root (they decide no classification).

## 4. Proofs

`tests/test_integrity_check.py`. Damage keeps size and modification time, so only a read finds it.

| Proof | Cases | Result |
|---|---|---|
| closing check finds damage in what the intake wrote, although verified before | own pack, own master, own layer answer, record table | found |
| closing check finds damage in what new rows refer to | older pack and layer answers through labels rows; layer answer through a processing row; master of a newly preserved pack, also with a complete check in between; a failed master again | found |
| verified object gone | pack, layer answer | `EVIDENCE LOST` |
| old, unaffected object damaged | pack and layer answer | closing check: `CLEAN`; complete check: both found, status `FAILED`; the next closing check reads and reports them |
| complete check against the full audit | nothing, pack, layer, record table, torn tail | same classification, `damaged`, `needs_repair`, `resumable` |
| full audit, `30ccc25` against this code (one-off script, not in the suite) | 15 damages, each with preservation root, without, and with a master scope; and the complete check against `30ccc25` | **0 differences** (M) |
| interruption | complete check stopped after 3 slots and continued (nothing read twice); attempt older than 72 h starts again; closing check stopped, repeated, equal to an uninterrupted one | pass |
| reads follow the new data | stock of 4 and of 25 older packs, one new pack | 1 pack, 1 layer answer, 1 master, 1 relation in both |
| beside a writer | half line in a table, object changing while read, open pack being written, reader holding the open pack | no false finding; sealing waits |
| finalizer, report, status | a two-run intake with five older packs | 5 packs not re-read, `PASS`, repeatable; damaged own master `FAIL` |

## 5. Durations

Real stock: 12,360 workspace packs (5.35 GB, M), about 184,000 layer slots (scalability report).

| Measured (M), 2026-12-26, beside production | |
|---|---|
| listing all packs, real directory | 0.31 s |
| listing layer slots with file sizes and times, real sample of 7,338 | 368 µs per slot (an earlier warmer sample: 96-190 µs) |
| first read of the files, real sample, one thread | 17.1 ms per slot (600), 3.0 ms per pack (200) |
| the library's check on copies, warm, 2 threads | 0.55 ms per slot (1,500), 2.3 ms per pack (400) |
| the finalizer's diagnosis as it was (receipts of `in8`, `in9b`) | 7,828 s, 16,798 s |

| Estimate (D) | |
|---|---|
| **complete check** | about 40-70 min: layer answers about 30-55 min, packs 1-4 min, record tables and their copy (about 3.7 GB) 2-3 min. Beside a busy production it can take a multiple; the task's limit is 12 h |
| **closing check**, unchanged part | listing 20-70 s plus the record tables, a few minutes |
| closing check, new part | at most about 17 ms per new layer answer (10,000 answers: 3 min), about 20 ms per new pack; the masters on the share as before |
| peak commit of either | about 5 GB, from the discovery tables in the candidate check (as before) |

No finalizer or complete check was run on the real stock.

**Check state without weekly rebases** (M, the real `verified-3.state` of 2026-12-22 read, and replayed on a copy): 145.9 MB,
of which the full row 95.1 MB and the delta rows 50.8 MB; only 2.4 MB (1.6 %) repeat what an earlier row said; replay 1.4 s.
A rebase would not make it smaller, so none was added. `checks/` holds four such files, 281 MB, one per full audit.

## 6. Detection delay of a silent change (size and time unchanged)

| Object class | With the weekly task | Without it |
|---|---|---|
| record tables, run records | next intake end; at most 7 days | next intake |
| **workspace pack copies not of the running intake** | about 8 days | **nobody regularly** (only the controller's weekly full audit while intakes run, or the next reader) |
| **layer answers not of the running intake** | about 8 days | **nobody regularly**, as above. No backup rotation reads them; no second copy of an answer exists (below) |
| preserved masters, raw index, manifests | 90 days (backup fixity rotation, CPD-0072), unchanged | 90 days |

"About 8 days" = 7 days to the slot plus the run; each day the machine is off or busy at 10:00 adds one.

**Second copies of the layer answers** (checked in the code; table in CPD-0077): the answers of `extraction`,
`nlp_annotation` and `enrichment` exist only in `<RUNTIME>/layers`. The preservation backup copies the PRESERVATION root
(`scripts/preservation_backup.py` `_primary`, `primary_backup.py` `PRIMARY_SKIPPED_DIRECTORIES`), which holds no layer. The
CSD store and its BACKUP and PRESERVATION copies hold tables derived from them for released documents only
(`csd/press.py`: block texts, unit texts, sentences, tokens, publisher metadata), from which an answer cannot be put back.
All three can be rebuilt locally without a paid call (extraction from the preserved packs with the extractor version in the
code; NLP with the pinned local spaCy instrument, computing time, byte identity not proven; enrichment as a pure derivation).

**Checked:** no existing job re-reads all layers and packs. `CSDReconcile` and `CSDLifecycle` are CSD only; the preservation
backup reads the preservation primary and its backup, not the workspace; press building reads layers of the documents it
presses.

## 7. Tests and commits

Python of `envs\corapan_csd_v1`, `PYTHONPATH` = the clone's `src`.

| Run | Tree | Result (M) |
|---|---|---|
| release gate, whole | `479da33` (merge of `origin/main` `4d34f7f`) | 1,116 passed, 0 failed (375 s) |
| foundation contract, whole, two halves in parallel | same | 2,546 passed, 4 failed, 16 skipped (124 modules plus `test_incremental_check.py`; 661 s for the longer half) |

The 4 failures, followed up: three are the known lock races of `test_preservation_worker_supervisor.py` and
`test_preservation_worker_operations.py` (both files with the base Python 3.12: 23 passed). The fourth,
`test_relative_links_resolve`, was `main`'s own state at `4d34f7f`: `docs/STATUS.md` linked a run report that was
published only afterwards. `origin/main` up to `b09c8bf` (that report and its index line, docs only) was merged
(`e62f4ac`); `tests/test_repository_contract.py` there: 171 passed.

Both suites ran side by side with other sessions' test runs on the machine; 35.8 GiB of commit were free at the
start. Earlier targeted runs (trees before the review) are in the history of this file.

After the re-review, on `30984fe` (code `b54ae6c`; `origin/main` is still `b09c8bf`, already merged), 2026-12-26 01:44-02:00,
at most three test runs on the machine at a time, at least 44 GiB of commit free (M):

| Run | Result |
|---|---|
| repository contract, integrity, content quality 10, incremental check | 300 passed (51 s) |
| release gate, whole | 1,122 passed, 1 failed (339 s) |
| foundation contract, two halves (124 modules plus `test_incremental_check.py`) | 2,548 passed, 2 failed, 16 skipped (589 s for the longer half) |
| the three `test_preservation_worker*.py` files again, base Python 3.12 | 32 passed |

The 3 failures are process-lock tests, in files this branch does not change:
`test_preservation_worker.py::test_a_second_worker_process_is_refused_at_once` and two of
`test_preservation_worker_supervisor.py`. Each found a lock still held that the test expected to be free. Probable cause
(not proven): the virtual environment's `python.exe` is a launcher, and killing it does not wait for the child that holds
the lock.

Commits: `7d51a68` (scope in the audit), `1b99eeb` (finalizer), `d56accd` (command, installer), `c8605c1` (tests), `ac036b9`
(nothing between two checks, no writer disturbed), `030b832` (processing rows), `e2f92d1` (CPD-0077 and documents),
`4fb06f3` (leftovers), `6f5964a` (report), `0bb9c64` (ratchet), `c5ebe07` and `df1f4ad` (merges), `255da0d` (report),
`f77e8b3` (review findings), `adc559b` (age test), `479da33` (merge of `4d34f7f`), `e62f4ac` (merge of `b09c8bf`), then
the reports after it, `b54ae6c` (the re-review's changes), `30984fe` and `74f1b25` (report), `945813f` (self-healing), `456ac84` (what
vanished), `d46b5e2` (report), then this update.

### The independent review of `255da0d`

Each test named below is in `tests/test_integrity_check.py` and fails on `255da0d`, unless marked otherwise.

| Finding | Fixed how | Test |
|---|---|---|
| H1: a closing check beside the complete check overrode its finding | the coverage carries what could not be verified and where the complete check ended; only a check that started after that restores it | `test_a_closing_check_beside_the_complete_check_does_not_override_what_it_finds` |
| M1: another intake's half-recorded promotion failed this intake | another intake's pack is read on the root only once the ledger says `RAW_PRESERVED` with no promotion open | `test_another_intakes_promotion_without_its_last_row_is_no_finding_here` |
| M2: a failed master was forgotten after a complete check | failed masters are taken from the latest closing record; one that could not be read is carried over too | `test_a_failed_master_is_not_forgotten_by_a_complete_check`, `test_a_master_that_could_not_be_read_is_read_by_a_later_check` |
| M3: a vanished object failed every later intake | reported until a complete check's receipt names it | `test_what_is_gone_is_reported_until_a_complete_check_has_reported_it` |
| M4: a damaged cache made findings or raised | every `.state` file carries a SHA-256; wrong shapes mean reading more (see N2 below); an unusable receipt is `FAILED` | `test_a_damaged_cache_file_means_reading_more_and_never_a_finding` (the `not_json` case also passed before), `test_a_receipt_that_cannot_be_used_is_a_failed_check_and_stops_nothing` |
| M5: the tests dated closing checks before the complete check | one injected clock for both | all tests of the module |
| L1: killed between receipt and coverage hid the findings | coverage before receipt; what is gone is forgotten only once the receipt exists | `test_a_complete_check_killed_between_its_two_writes_hides_nothing` |
| L2: a progress file that was not resumed still counted | nothing of it is kept | `test_a_damaged_line_of_the_progress_file_resumes_nothing` |
| L3: a relabelling read the masters of the stock | masters of other intakes are named by preservation ledger rows only | `test_rows_of_a_reprocessing_read_no_master_on_the_share` |
| L4: document | CPD-0077, Consequences (the wording is the re-review's, below) | none |
| L5: a clock set back reordered the checks | a sequence number beside `at` | `test_a_clock_set_back_does_not_reorder_the_checks`, `test_a_check_dated_before_the_complete_check_but_made_after_it_counts` |
| L6: stray `found ={` | corrected | - |
| not noticed by the tests: `failed` missing, `masters_failed` forgotten, resume ignoring signatures | tests added (they pass on `255da0d`, which did not have these faults); nine mutations of the fixed module are each caught | `test_damage_a_closing_check_found_is_reported_by_the_next_one_too`, `test_what_a_check_found_between_two_attempts_of_a_complete_check_stays_found`, `test_a_failed_master_is_not_forgotten_by_a_complete_check`, `test_an_object_that_changed_between_two_attempts_is_read_by_the_second` |

The operator's age rule (separate commit): `tests/test_incremental_check.py`,
`test_a_recent_complete_check_stands_in_for_a_full_audit_due_by_age`, `test_a_complete_check_stands_in_for_nothing_else`
(eight cases), `test_a_pack_left_in_flight_does_not_stop_a_complete_check_from_standing_in`.

### The re-review of `2104a96` (mergeable; four small changes, `b54ae6c`)

On `2104a96` the new tests give 6 failed, 1 passed; the one that passes guards the clause "unless a later check verified
them" and fails when that clause is removed. Five mutations of the new code are each caught.

| Finding | Fixed how | Test |
|---|---|---|
| N1: a closing record no newer than the complete check, or the running intake's own, was ignored with what it could not verify | those objects stay off the list unless a later check verified them | `test_a_finding_of_a_closing_check_that_started_before_the_complete_check_stays`, `test_a_finalization_run_again_still_reads_what_it_could_not_verify`, `test_a_finding_that_a_later_check_cleared_is_not_read_again_after_a_complete_check` |
| N2: an unusable coverage file let the other files vouch, or report as gone what was already reported | nothing counts as verified while it is there, the check says so (healing: below) | `test_an_unusable_cache_file_does_not_let_the_others_vouch_for_a_damaged_object` (two cases), `test_an_unusable_cache_file_reports_nothing_as_gone_that_was_reported_before` |
| Gap: a complete check killed between coverage and receipt left an older receipt standing in for the full audit | no receipt stands in while the readable coverage names another one | `test_an_older_receipt_does_not_stand_in_after_a_complete_check_that_was_stopped_before_its_own` |
| L4: age of a resumed check | CPD-0077, Consequences | none |

### Self-healing of an unusable cache file (ordered before the merge)

A finished complete check, whatever its result, moves the unusable coverage files that were there when it started to
`<name>.damaged` (CPD-0077, point 4). Tests: `test_a_finished_complete_check_moves_an_unusable_row_aside_and_the_next_closing_check_reads_its_own_again`,
`test_an_unusable_file_that_is_new_or_changed_since_the_complete_check_started_stays`,
`test_a_file_that_appeared_between_two_attempts_of_a_complete_check_stays`,
`test_a_file_that_cannot_be_moved_aside_is_only_reported`,
`test_a_complete_check_with_findings_moves_the_file_aside_and_its_findings_stay_reported`,
`test_a_failed_master_of_another_intake_stays_reported_after_its_damaged_row_was_moved_aside`; all fail without the change.

Found while checking what the move loses (M, one-off experiments, not in the suite):

- A failed master of another intake stays reported when an older closing record is readable. With no readable one before the
  unreadable record, the next closing check no longer reads it, with or without the healing. Not changed: the alternative is
  a read of masters on the share because a cache is missing.
- Since `b54ae6c` a complete check that ran while a closing record was unusable reported nothing as gone: a verified layer
  answer removed meanwhile gave `OK` and was forgotten. Fixed in the commit after the healing:
  `test_the_complete_check_reports_what_vanished_although_a_closing_record_is_unusable`. Left: with the complete check's own
  coverage unusable, what vanished since is not reported from the list.

On `d46b5e2` (M), at most two test processes of this run, beside another session's gate: repository contract, integrity,
incremental check and content quality 10: 308 passed (before the two commits, same content); release gate in two halves:
1,131 passed, 0 failed (231 s for the longer half). The foundation contract was not repeated: since its run only
`integrity.py`, its tests (release gate), CPD-0077 and this report changed.

## 8. Open

- **Install the task** (`scripts/install_integrity_task.ps1 -Install`, from the main checkout; the interpreter it expects is
  `.venv\Scripts\pythonw.exe` or `-Pythonw`) and **run one complete check after the merge**: the first closing check without
  any coverage reads everything, as before.
- **Merge between two intakes**: a running controller keeps the old code.
- Saturday 10:00 against the weekend: CPD-0035 excludes maintenance on the share at weekends; this check reads the local disk
  only, but CO.RA.PAN often processes large holdings then. The check runs below normal priority with 2 readers.
- The finalizer's part timers of the next intake show what the record tables cost; they still grow with the record.
- Layer answers have no second copy. Whether that matters is the operator's (all three kinds can be rebuilt locally).
- The complete check's receipts and the closing checks' caches accumulate under `<RUNTIME>/checks/integrity/`; nothing prunes
  them.
- An unusable cache file there makes every closing check read the whole stock until the next finished complete check (at
  most about a week); the closing check's `basis` names the file. `*.damaged` files are kept and nothing prunes them (one per
  name).
