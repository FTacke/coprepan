# 2026-12-26 — CO.PRE.PAN: incremental closing check of an intake, weekly complete integrity check

```text
Status:              PARTIAL: the two full suites are still due on the final tree (section 7). The implementation and its
                     targeted proofs pass. Not claimed: any effect in production (nothing is
                     merged, no finalizer has run it, the weekly task is not installed, no complete check of the real
                     workspace has run); the durations on the real stock (estimated, section 5).
run_started_at:      2026-12-25T23:59:37+01:00
run_ended_at:        2026-12-26T00:43:00+01:00 (last clock reading before the last commit)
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
| Committed | yes, branch `perf/finalizer-scope-2026-12-26` from `main` `30ccc25`, `origin/main` merged in up to `00bd91a` |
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
| `src/coprepan/integrity.py` (new) | closing check, complete check, coverage, status |
| `src/coprepan/intake.py`, `intake_report.py` | the finalizer runs the closing check; receipt `verification.scope`, `closing_check`; report paragraph |
| `src/coprepan/pack.py` | the rename that seals a pack is retried (a reader may hold the open file) |
| `scripts/integrity_check.py`, `scripts/install_integrity_task.ps1` (new) | the weekly command; the installer, **not run** |
| `scripts/intake_operator.py`, `scripts/storage_contract.py` | age and result of the last complete check in `status` |
| `tests/test_integrity_check.py` (new, release gate), `tests/test_finalizer_io.py` (docstring) | |
| docs | CPD-0077, registry, architecture index, storage §8 and §21.2, terminology §36, status |

`incremental_check.py` is unchanged.

## 3. The closing check's dependencies (derived from the code)

Re-hashed or re-read by an intake's closing check:

1. **Own:** the workspace packs of the intake's runs (by outlet and day, `_packs_of`) and their masters; identity versions of
   its fetches; layer answers named by identity versions and admission labels of its fetches, however old the row.
2. **New or changed:** every pack and layer answer whose files (names, sizes, modification times) are not those last
   verified, including NLP and enrichment layers written by processing since; every open pack.
3. **Named by rows appended since the last check**, in any record table and in `scientific/processing.jsonl`: packs by pack id
   or through a fetch id's ledger row (ledger transitions, requests and their `revalidates`, discovery inputs and events by
   `input_fetch_id`, identity observations and versions, admission labels); layer answers by their 64-digit fingerprint.
4. **Masters on the share:** own packs; packs that new rows of the acquisition record name (not the processing ledger); packs
   that ledger rows report `RAW_PRESERVED` since the last *closing* check (a complete check reads no master and does not move
   that point); masters that did not verify last time.
5. **Gone:** a pack or layer answer verified earlier and no longer there is reported as `EVIDENCE LOST`.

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

## 6. Detection delay of a silent change (size and time unchanged)

| Object class | With the weekly task | Without it |
|---|---|---|
| record tables, run records | next intake end; at most 7 days | next intake |
| **workspace pack copies not of the running intake** | about 8 days | **nobody regularly** (only the controller's weekly full audit while intakes run, or the next reader) |
| **layer answers not of the running intake** | about 8 days | **nobody regularly**, as above. No backup rotation reads them; they are in no backup |
| preserved masters, raw index, manifests | 90 days (backup fixity rotation, CPD-0072), unchanged | 90 days |

"About 8 days" = 7 days to the slot plus the run; each day the machine is off or busy at 10:00 adds one.

**Checked:** no existing job re-reads all layers and packs. `CSDReconcile` and `CSDLifecycle` are CSD only; the preservation
backup reads the preservation primary and its backup, not the workspace; press building reads layers of the documents it
presses.

## 7. Tests and commits

Python of `envs\corapan_csd_v1`, `PYTHONPATH` = the clone's `src`, one pytest process at a time, 39 GiB free commit or more.

| Run | Tree | Result (M) |
|---|---|---|
| `tests/test_integrity_check.py` (new, release gate) | final | 36 tests, all passing |
| release gate, whole | `6f5964a` (before the merge) | 1,075 passed, **1 failed**: the deletion ratchet did not name the new module's own removals; named in `0bb9c64` |
| 9 modules around the changes, after the merge | merge of `ee559d2` | 530 passed, **1 failed**: a heading of the decision record; fixed |
| 6 modules (contract, CQ10, CSD vectors, integrity, preservation, processing) | `c5ebe07` | 302 passed |
| contract, CQ10, integrity | `df1f4ad` | 224 passed |

**Still due on the final tree: the whole `release_gate` suite and the whole `foundation_contract` suite.** Session D
reprocesses documents and cuts a release; until then only targeted modules were ordered. The foundation suite was not run
at all on this branch.

Commits: `7d51a68` (scope in the audit), `1b99eeb` (finalizer), `d56accd` (command, installer), `c8605c1` (tests), `ac036b9`
(nothing between two checks, no writer disturbed), `030b832` (processing rows), `e2f92d1` (CPD-0077 and documents),
`4fb06f3` (leftovers), `6f5964a` (this report), `0bb9c64` (ratchet), `c5ebe07` and `df1f4ad` (merges of `origin/main`;
registry conflicts resolved in number order, CPD-0077 was free).

## 8. Open

- **Install the task** (`scripts/install_integrity_task.ps1 -Install`, from the main checkout; the interpreter it expects is
  `.venv\Scripts\pythonw.exe` or `-Pythonw`) and **run one complete check after the merge**: the first closing check without
  any coverage reads everything, as before.
- **Merge between two intakes**: a running controller keeps the old code.
- The controller's weekly full audit (`incremental-check/1`) is unchanged: an intake starting more than 7 days after the last
  one still reads everything once. Recommendation: let a recent `OK` complete check count, after the first real runs.
- Saturday 10:00 against the weekend: CPD-0035 excludes maintenance on the share at weekends; this check reads the local disk
  only, but CO.RA.PAN often processes large holdings then. The check runs below normal priority with 2 readers.
- The finalizer's part timers of the next intake show what the record tables cost; they still grow with the record.
- Layer answers have no second copy. Whether that matters is the operator's (extraction can be replayed, NLP repeated).
- The complete check's receipts and the closing checks' caches accumulate under `<RUNTIME>/checks/integrity/`; nothing prunes
  them.
