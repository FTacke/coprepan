# 2026-12-25 — CO.PRE.PAN: long-term scalability, reading repairs

```text
Status:              PASS. Not claimed: any effect in production (nothing is merged), the new duration of the share rotation,
                     the gain of threaded pack and layer reading on live data, the cause of the unexplained finalizer time, one
                     single foundation suite run without a failure (section 5).
run_started_at:      2026-12-25T19:20:55+01:00 (implementation; creation of the run's checkout)
run_ended_at:        2026-12-25T21:18:41+01:00 (last clock reading before the last commit)
timezone:            Europe/Berlin
wall_clock_seconds:  7066
Kind:                diagnosis + implementation; nothing merged, pushed, published or activated
EXTERNAL_API_USAGE = NONE. No publisher request, no intake, no paid provider, no HPC job, no share access.
```

Part D of a cross-repository scalability audit, run by a sub-agent. A read-only investigation the same day came first; this
report holds its findings and the repairs made after it.

## 1. Where this stands

| State | |
|---|---|
| Committed | yes, branch `perf/scalability-2026-12-25` from `c58e89d`, with `main` merged in up to `ceacf59` (`5954ccb`, `88b1e77`, `ddc8ba0`, no conflict) |
| Published on `main` | no (not ordered) |
| Merged into `main` | no |
| Pushed | no |
| Checkout | `C:\dev\panhispanic_media_corpora\worktrees\coprepan\scalability`, kept |

**The checkout is an ordinary clone, not a linked worktree.** `git worktree add` was refused by a hook of the CO.RA.PAN
project the session runs in, and the tool that hook prescribes serves CO.RA.PAN only. The refused command was not retried by
another route. The branch therefore exists in the clone; `scripts/worktree_closure.py` does not apply to it. To bring it into
the repository: `git -C C:/dev/panhispanic_media_corpora/coprepan fetch <clone> perf/scalability-2026-12-25:perf/scalability-2026-12-25`.

Start state: CO.PRE.PAN `main` `c58e89d`, clean. No file of the main checkout, the workspace, a store or a scheduled task was
changed. Files being changed by other sessions (`content_quality_9.py`, `scripts/cq9_*.py`, `scientific_processing.py`,
`scientific_stock.py`, `adoption.py`, `pipeline_versions.py`, CSD `press*`/`restate`, `scripts/csd_press.py`) were not touched.

## 2. Findings

Marks: **M** measured or read in a log, **D** derived, **H** hypothesis. Growth assumption for D: the record grows with the
words. Stock: 47,091 dataset documents, 29.8M tokens; packs 12,360; layer slots about 184k; runs 219; discovery events 2.82M
rows / 3.0 GB; 2,105 dataset segments, 511 states; verification evidence 839 MB (M).

Verdict: fetching, extraction and NLP work on new data. Several routine operations re-read the whole stock, one grows with
runs x stock, and the first hard limit is memory.

| Operation | Grows with | Before (M) | State after this run |
|---|---|---|---|
| Full audit, recorded heads per run | runs x all record tables (810 GB per audit) | about 1,130 s for 219 runs | **repaired** |
| Full audit, chain check | holds every row (about 9 GB for events) | memory limit at about x3-4 | **repaired** (the candidate check still loads the tables once) |
| Full audit, packs and layer slots | all packs and slots | hours at today's stock (D) | read by four threads; **scope unchanged** (decision 1) |
| Full audit, master re-hash of own packs on the share | new packs | about 4,000 s (H) | open |
| Intake finalizer as a whole | | `recovery_diagnosis` 16,798 s (in9b), 7,828 s (in8) | **at least 6,900 s of in9b unexplained**; now timed per part |
| CSD protection rotation (the 3,574 s task) | all segments, states, evidence | 17,900 file operations for 64 re-read objects | **repaired** (7,314) |
| CSD verification evidence in memory | evidence rows | 0.95-1.15 GB | **repaired** |
| Duplicate search and 304 lookup | all versions | 11 ms; x20: 81 ms and 3.3 s | **repaired** |
| Run close, `evidence.heads()` | all record tables, held whole (about 6 GB transient at 3 GB events) | about 4.5 s per close (D) | **repaired** (3.8) |
| Scientific processing tick and stock | whole processing ledger, parsed several times | 12-13 s, 2.0 GB | open; files owned by another session |
| Start of a reprocess, `AcquisitionContext` | all discovery events (2.86 GB), held whole | 29.7 GB peak commit | **repaired** (3.10) |
| CSD state and binding storage | states x stock | 0.75 to 6.5 MB per state | open (decision 2) |
| Discovery, identity and ledger tables in memory | all rows | 1.2 GB / 0.5 GB / 0.6 GB | open (decision 4) |

## 3. Repairs, with before and after

All "before" figures are the code of `c58e89d`; all measurements on copies in the session's scratch space, on the same D: disk
while production was running.

### 3.1 Recorded heads: one pass per table (`evidence.HeadCheck`)

All 219 run records against a copy of the record with the event table cut to 750 MB (a quarter of today's):

| | before (run by run) | after (one pass) |
|---|---|---|
| seconds | 428 | 1.9 |
| peak commit | 1,793 MB | 15 MB |
| answers (219 runs, 182 mismatch lines because of the cut) | `3bedb7ef…` | `3bedb7ef…` |

On today's full tables the old check takes about 1,100 s warm (5.2 s per run, measured read-only during the investigation).

### 3.2 Chain check as a stream; discovery tables loaded once

Same copy (750 MB of events, 717,018 rows):

| | before | after |
|---|---|---|
| chain check of the event table: seconds / peak commit | 6.0 s / 2,361 MB | 3.0 s / 18 MB |
| `candidate_consistency`: seconds / peak commit | 12.5 s / 1,314 MB | 7.4 s / 1,315 MB |
| its answer | `54f5e06d…` | `54f5e06d…` |

Today's table is four times this copy: the old chain check is about 9 GB (D). The candidate check still needs one full load of
the discovery tables.

### 3.3 CSD protection rotation (`csd/store.py`, `verify.py`, `relations.py`, `copying.py`)

One read per parts table (the bytes hashed are the bytes parsed); one header read per `Store`, and the seal takes the hash of
those bytes; one listing per object directory instead of a stat per segment, taken once per verification; headers, parts tables
and release manifests read by four threads in the order of a plain loop.

One rotation of state `base-2` (786 objects) on a copy of the 23.12. backup store:

| | before | after |
|---|---|---|
| file operations | 17,898 | 7,314 |
| seconds, local, warm | 11.1 | 8.1 |
| peak commit | about 3,230 MB | about 2,560 MB |
| seconds, 70 ms added to every operation | 1,279 | 264 |
| result, evidence rows and seal (digest, volatile fields removed) | `ee3dbce3…` | `ee3dbce3…` |

The added-latency figures simulate a share; no share was accessed. The task's real run on the share took 3,574 s, so a real
operation costs more than the 70 ms assumed; the new real duration is **unknown** until the next weekday run. Every check of before is still made against the same store.
One difference, on the stricter side: the seal now records the header hash of the verified bytes, where it hashed the file again
at the end; a header changed during a run is then found by `check_seal`, not sealed. `check_seal` still hashes what is on disk.

### 3.4 Verification evidence: digests only

Loading the store copy's evidence (615,587 content rows): full form 950 MB, compact form before 210 MB, now 158 MB.
`verify_state` and `record_equivalence` used the full form; they read only digests back. The full form remains for callers
that ask for it.

### 3.5 Identity lookups by index (`document_identity.py`)

Copy of today's identity tables (70,399 versions), then inflated:

| | duplicate search, before / after | 304 revalidation, before / after |
|---|---|---|
| today | 11.0 / 6.5 ms | 60 / 6 ms |
| x10 | 48 / 8.6 ms | 1,560 / 18 ms |
| x20 | 81 / 6.5 ms | 3,330 / 19 ms |

Load time and memory unchanged (0.9-1.0 s, 542 MB). The same document is chosen when several match.

### 3.6 Seconds per part of the full audit

`diagnose(part_seconds=...)`; the finalizer receipt gets the new field `recovery_diagnosis_part_seconds` (beside
`stage_seconds`, so that no sum of stages counts it twice), and the intake log gets one line, also for a weekly full audit
inside a running intake. The diagnosis itself is unchanged.

### 3.7 Packs and layer slots read by four threads

Measured on a copied sample (400 packs, 2,100 layer slots). The sample's file cache was purged before each pass by opening every
file unbuffered; that is not a true cold disk read.

| | one thread | four threads |
|---|---|---|
| packs, purged | 1.29-1.52 s | 0.83-0.89 s (about 1.65x) |
| layer slots, purged | 1.83-2.33 s | 1.09-2.42 s (median about 1.7x; one pass of six slower) |
| packs, warm | 1.09-1.20 s | 0.87-0.94 s (1.25x) |
| layer slots, warm | 1.05-1.15 s | 1.15-1.18 s (none) |

**The gain was measured cold only** (purged file cache): it passes the 1.5x condition of the order there and not on warm
data. The threads are kept. The live cost of 19 ms per slot, measured by reading during the investigation, could not be
reproduced on a copy, so the gain in production is **unknown** until the part timers of a finalizer show it. Four concurrent reads run beside production on the same disk. Setting the thread number to 1
(`ordered_threads.READ_WORKERS`) restores the plain loop.

### 3.8 Heads at a close, request log, 304 lookup (second round)

| | before | after | same answer |
|---|---|---|---|
| `evidence.heads()`, copy of 1.57 GB of record (750 MB of events), two passes each | 2.0-2.5 s, 1,622 MB peak commit | 0.7-0.9 s, 23 MB | `48fc740e…` (6 tables, 1,742,869 rows) |
| request-log block of the full audit, real log of 179,041 rows | 7.4 s | 2.8 s | 0 pending, one intent repeated later |
| pack of the fetch a 304 names, real ledger of 536,373 records | 3.4 s per 304 (whole ledger) | 2.8 s once per ledger object, then 0.5 µs | all 89,511 subjects |
| `versions_of`, copy of the real identity tables (70,399 versions) | 4.2 ms per call | 1.5 µs | all 70,334 documents |

`heads()` now streams, as the head check does. The request log is read once instead of three times and the end of an
address is looked up instead of searched. `Ledger.pack_named_on` replays the ledger at the first question and is extended
by what the object appends or reads. One thing changes there: a later 304 no longer re-reads the file, so a record edited
behind the writer's back is found by the ledger cache's periodic replay and by the finalization, not by the next 304.
`versions_of` answers from an index by document.

### 3.9 A segment retired during a verification (found by independent review)

The relation and reference passes of `verify_state` were given the object listing made at the start of the verification
(3.3). A segment that another process retired since then, being the newest location of a part that an older segment also
holds, was still resolved to and raised `FileNotFoundError`; before, those passes listed again. `relations.column_values`
now lists again on that error and resolves the segment's parts once more. The test reproduces the failure without the fix.
The same review found no case up to `cc780bc` where the new code reports OK for something the old code reported.

### 3.10 The acquisition context held every discovery event (`scientific_processing.AcquisitionContext`)

A targeted reprocess started the same evening showed a peak commit of 29.7 GB (M) and 7.5-8 GB afterwards; the workstation ran short of
memory at 21:07, when a dry run with the same start peak met several test runs. Cause by code reading: the context read
`discovery/events.jsonl` (2.86 GB) as one text and held every row, to keep a small map of stated dates. It is built whenever
a document of a legacy pack is processed. The rows are now read one at a time (`d9a6206`, agreed with the session that owns the file).

| | before | after |
|---|---|---|
| context from the whole table | 29.7 GB peak of the whole process (live run; not repeated, for lack of memory) | 9.5 s, 0.05 GB peak |
| three slices of 150 MB (start, middle, end) | same map, same order | same map, same order |

The new test holds the memory below an eighth of the table; it fails against the code before.

## 4. Equality, damage, interruption

| Proof | Cases | Result |
|---|---|---|
| `recovery.diagnose`, old against new, two synthetic workspaces; torn tail, changed row, cut rows, missing table, broken ledger chain, broken run record, truncated and flipped packs, ten bad packs, missing index and manifest, flipped and missing layer payloads, missing marker, two answers, identity rows, several at once | 42 (8 more not applicable to a world) | equal, including the order of every list |
| CSD store with declared references: full, incremental, interrupted and continued, rotation; truncated, flipped and missing objects, missing object directory, changed, broken and missing headers, flipped, truncated and missing parts tables, changed manifest and members, broken registry chain, two damages at once | 19 x 4 = 76 | equal results, refusals, evidence rows and seals |
| identity operations, random, with reopening | 6 x 1,500 | tables and answers byte-identical |

Removed from the CSD comparison: times, chain hashes, the random copy id and the modification times of damaged files.

Interruption: a verification stopped by its budget gives the same answer and continues the same way (above). A catalogue read
that fails leaves no partial cache (tested). The head check remembers only completed scans. `diagnose` writes nothing.

## 5. Tests

New module `tests/test_scalability_reads.py` (15 tests, in `tests/suites/release_gate.txt`). They count reads, calls and held
memory, not seconds. Of the first 11, 8 fail against the code of `c58e89d`; the 3 of the second round (heads, request
log, ledger lookup) and the test of the retired segment fail against the commit before them.

| Run | Result |
|---|---|
| release gate, first | 1 failed, 1,034 passed: the new timing field broke "a finalization is repeatable" |
| fix | the part timers of the finalizer use the intake's own clock, as `stage_seconds` does |
| release gate, second | **1,035 passed**, 2,454 deselected, 5 min 43 s |
| foundation contract suite | 2,436 passed, 16 skipped, **2 failed**, 16 min 56 s |
| tree `ae8da14` (with `66586a0`): release gate / foundation | 1,039 passed / 2,464 passed, 17 skipped, **1 failed** |
| **final code tree `88b1e77`** (with `198d082`): release gate, first | 1,037 passed, **2 failed** with `MemoryError` |
| **final code tree `88b1e77`: release gate, repeated** | **1,039 passed**, 2,482 deselected, 6 min 39 s |
| **final code tree `88b1e77`: foundation, two halves in parallel** | 2,462 passed, 16 skipped, **3 failed, 1 error** (11 min 45 s and 6 min 49 s) |
| the 3 failures again, with the base Python 3.12 (their two files, whole) | 23 passed |
| the error again (`test_observatory_export_csd.py`, whole) | 5 passed |
| **merged tree `d9a6206`** (with `ceacf59`): release gate | **1,040 passed**, 2,493 deselected, 7 min 4 s |
| **merged tree `d9a6206`: foundation in two halves, with `test_incremental_check.py`** | 2,507 passed, 16 skipped, **1 failed** (the same lock race) |
| its file with the base Python 3.12, twice | 15 passed, 15 passed |

**The three failures are the test environment, not a defect and not the live supervisor or its stop file** (the tests use
temporary workspaces): `envs\corapan_csd_v1\Scripts\python.exe` is a launcher, so a test's `kill()` ends the launcher while
the real interpreter still holds the lock for a few milliseconds. They are two tests of
`test_preservation_worker_supervisor.py` (which fail the same way against the source of `c58e89d`) and one of
`test_preservation_worker_operations.py`; which of them fail varies from run to run.

**The `MemoryError`s** (both gate failures and the foundation error) were failed allocations of about 1 MB in two of the
three test processes running side by side on `88b1e77`. Those processes held below 1 GB each when sampled and 28 GiB of
commit were free a minute after their start and 31.5 GiB at their end. The machine's commit charge was probably at its
limit for a moment through other processes (production and another session's test run); this was not observed directly, and
no resource-exhaustion event is in the System log. All affected tests passed on repetition.

## 6. Commands

Tests: `python -m pytest --suite release_gate tests` from the clone, `PYTHONPATH` = the clone's `src`, `--basetemp` below the
user's temp folder, Python of `envs\corapan_csd_v1`. The foundation halves are the lines of
`tests/suites/foundation_contract.txt` taken alternately. This run changed no switch. `external_acquisition` is `disabled`
in the final tree (`198d082`); the runs on `ae8da14` had CQ9's `enabled` file, in temporary workspaces and with the test
suite's network guard.

Changed under `src/coprepan/`: `evidence.py`, `recovery.py`, `http_acquisition.py`, `incremental_check.py`, `intake.py`,
`document_identity.py`, `ledger.py`, `core_pipeline.py`, `scientific_processing.py`, `csd/{store,verify,relations,copying}.py`; new: `ordered_threads.py`. Tests: new
`tests/test_scalability_reads.py`, one line in `tests/suites/release_gate.txt`. Documentation: this report. No format, schema
version, verification scope or verifier identity was changed; no dependency was added.

Moved, deleted or overwritten: nothing in the repository, the workspace or a store. Temporary copies in the session's scratch
space were deleted at the end.

## 7. Open decisions, with recommendation

1. **Must every finalizer re-hash every layer and pack of the whole stock?** CPD-0033 narrowed only the masters. Recommendation:
   decide after the next finalizer's part timers; if layers and packs are a large part, check the intake's own there and the
   whole stock in the weekly audit. It changes the verification scope, so it is the operator's.
2. **Working states and their bindings** (CPD-0070 open). Recommendation: decide retirement before 50M words; a delta binding
   is a format change to be decided before 100M.
3. **Store only changed discovery listings** (91 % of events are no first listing). It changes the evidence contract.
   Recommendation: decide before 100M, not now.
4. **On-disk indexes** for discovery, identity and ledger tables. Recommendation: before 100M; trigger: a process above 4 GB.
5. **Rotation from seal or local copy.** Recommendation: no; it changes what is proven.

## 8. Gates, working tree, next run

Gates: the release gate above, on `d9a6206`; the commits after it change this report only. No production gate was opened or passed; nothing is activated. Scheduled tasks run from the main
checkout, so a merge takes effect at their next run; a running intake controller keeps the old code, so merge between intakes.

Working tree of the clone at the end: clean. Main checkout: untouched.

**Recommended next run:** review and merge between two intakes, then read `recovery_diagnosis_part_seconds` of the next
finalizer and decide decision 1 from it.

## 9. Operator report

The press corpus handles new articles in time proportional to the new articles, but several routine checks read the whole
stock again, some once per past run. On a copy, the check of recorded run heads drops from 428 s to 2 s, the memory of the chain
check from 2.4 GB to 18 MB, and the daily share rotation from 17,900 to 7,300 file operations (21 to 4.4 minutes with a simulated
slow share). Nothing is active yet: the branch waits for review and merge. Why the last large intake finalizer spent 4.7 hours in
its audit is only partly explained; the next finalizer records the time of each part. Three decisions are yours: whether every
finalizer must re-hash the whole stock of layers and packs, when to retire old working states, and whether discovery should
store only changed listings.
