# Receipt throughput of the intake controller /6 (2026-12-19)

**Status: implemented and qualified offline on the branch `perf/receipt-throughput-2026-12-19`; not merged, not activated.** Written while `in8-20261219-72h`
runs; nothing of it touches that wave (the wave's task reads the primary checkout, which this work never changed).

## 1. The problem, from the production run

`in8-20261219-72h` is the first production run of the asynchronous preservation worker. The worker is fast enough (it had receipted every pack handed over, `to_do` 0,
at every look). The controller was not: it applies a worker's receipts only at the start of a cycle (45 s) and in the idle tail, and the cycles are filled by requests
(about 65 minutes, no idle tail). Measured in the wave (state file, `pre_cycle_seconds`, worker pass):

| cycle end (Z) | packs applied in the start pass | pass seconds | pack backlog after it |
|---|---|---|---|
| 16:05 | 2 | 39.6 | 57 |
| 17:10 | 10 | 91.2 | 120 |
| 18:11 | 10 | 96.4 | 181 |

About 60 packs were made per cycle and 10 applied: the backlog grew by about 60 a cycle, so no `in8` unit reached scientific processing and the end of the wave would have
needed hours of drain. Raising the block limit (`PRE_CYCLE_SECONDS`, `APPLY_CHUNK`) would only have moved the point at which a cycle waits too long before its first request.

## 2. Where the time goes (profiled, isolated copy)

Method: [`scripts/measure_receipt_throughput.py`](../../scripts/measure_receipt_throughput.py). A copy of the production ledger (412,268 records, 190 MB), identity tables
(4 files, 127 MB) and admission labels (58 MB) in a temporary directory; the 24 oldest pending packs copied read-only; their receipts made by the real worker against a
local stand-in root; one full controller pass timed. cProfile of the baseline (`main`, 24 packs, 118 s):

| what | calls | seconds | share |
|---|---|---|---|
| `Ledger.__init__` (full replay: JSON, chain SHA-256 and machine check of every record) | 26 | 76.3 | 65 % |
| `IdentityTables.__init__` (four tables read and checked) | 48 | 41.5 | 35 % (overlaps) |
| admission label table (58 MB chained table) | 24 | about 0.7 s per pack | |
| `apply_receipts` itself (ledger append with fsync, manifest and digest checks) | 2 | 6.9 | 6 % |
| deriving (identity, extraction, labels) apart from the above | 24 | about 1 | 1 % |

So the cost is not the receipt, the manifest check or the derivation: it is **re-reading the same append-only files for every pack**. Per pack the controller replayed the
whole ledger five times (apply, identify, pending packs twice, sealing), read the identity tables twice, the label table once, and resolved the target's manifest cache twice
(one read of the identity marker on the share each time: not visible in a local measurement, 2 reads at about 0.26 s each on the share). Sealing a pack at the end of
a cycle replayed the ledger too: the cost of the cycle's 60 seals is not in the table (it is in the controller's own cycle time, not in the 45 s start pass).
The cost grows with the workspace: 3.85 s a pack at 412,000 records, 5.78 s at 824,000 and 9.56 s at 1,650,000 (the later waves).

## 3. What was reused, what was added

Already established in this repository and reused unchanged in principle:

* **`Ledger.refresh()`** (the writer extends its replayed view by what was appended, each record checked against the one before it and against the machine) and
  **`http_acquisition.RequestLog`**, **`quarter_intake.DateIndex`** (incremental, authenticated, append-only reading by the one writer, CPD-0037). The controller already held
  `loaded["ledger"]` and the request log this way; apply, seal, derive and publish did not.
* The CSD work index's cursor with block digests and rotating prefix verification (`csd/work_index.py`) was considered and **not** used: it persists a cursor in SQLite
  for a *process that restarts* each time. The controller is one long process; the in-process view needs no second store and no new migration. A restart costs one replay
  (3 s, once). The principle it shows -- re-verify the processed prefix from time to time and always by a full check -- is applied (below).
* CO.RA.PAN's incremental index code was not read (read-only reference repository; the same principle is already present here).

Added (small, all optional parameters that default to the old behaviour; the older controllers /1 to /5 and every other caller read exactly as before):

1. `Ledger(..., track_state=)` and `Ledger.tracked()`: the subjects in `PRESERVATION_PENDING` with the pack their transition named, kept as the replay runs.
   `canary_driver.pending_pack_ids(ledger=)` is a lookup (it was a second pass over all records, 1.9 s, twice per controller pass).
2. `core_pipeline.LedgerCache`: one ledger view per controller process, extended by `refresh()`. **Fixity is not weakened:** every appended record is checked as at opening;
   a file shorter than the view or not continuing its chain is refused (it resyncs only to what a *fresh full replay accepts*, e.g. after `recovery.repair` cut a torn tail);
   a torn tail raises; **every `verify_every_seconds` (600) the whole file is replayed from scratch and compared with the view** (record count, chain head, size); a changed earlier
   record raises `LedgerViewChanged` (same-size edit: detected by that replay's chain check). The finalizer opens a fresh ledger as before.
3. `canary_driver.DerivationSession`: one pass reads the ledger view, the identity tables, the label table and the target's manifest cache once for all its packs
   (`identify_and_extract(ledger=, tables=, manifest_cache=)`, `label_pack(tables=, table=, manifest_cache=)`). The tables are append-only and written only through these objects
   under the writer lock; a session lives one pass; a failed derivation resets the held tables (`reset_after_failure`).
4. `apply_receipts(ledger=)`, `seal_for_worker(ledger=)`, `_seal_and_mark_pending(ledger=)`: the same view, no replay per pack.
5. `_apply_and_derive`: returns at once when no receipt and no derive backlog waits (no replay, no table read); the derive loop now honours the pass's time budget
   (a pack not reached goes to `derive_backlog`, as a failed one did).
6. `publish_units`: the candidate map (one walk over the whole request log) is built only when a unit is actually written, and the ledger view is used instead of a full replay.

7. **The pacing waits do the local work** (`intake.pause`, `Environment.idle_work`, set by `run` for /6 with a resource policy). The controller waits for the origins'
   pacing most of a cycle. A wait of at least 2 s now first applies and derives the receipts that stand (`_apply_and_derive` with `until` = end of the wait minus 1 s: a
   pack is begun only while time is left, so at most one pack's duration, about 0.5 s, can lie past the wait; the origin intervals are minimums, never shortened).
   The fetcher's sleep and the three pacing waits of the adaptive cycle use `pause`; every other controller has `idle_work = None` and sleeps as before. Counters in the
   state: `idle_work` (`calls`, `applied`, `derived_late`, `seconds`). A trouble of a pack is on record and retried (`derive_errors`, `derive_backlog`); a trouble of the ledger itself raises.

Not changed: preservation, fixity and backup rules, the receipt format, the scientific stage E, the exchange units, `PRE_CYCLE_SECONDS`, `APPLY_CHUNK`, any request or
protection limit, the plan, the policy.

## 4. Measurement (isolated copy, 24 packs, wall seconds of one full pass)

Method repeatable with `python scripts/measure_receipt_throughput.py compare --source-workspace <workspace> --work-dir <temp dir> --baseline-src <other checkout>/src`
(baseline = `main` at `9ba4869`; candidate = this branch). Real packs, the real worker, the real ledger copy; the machine was shared with the running wave.

| ledger records | baseline, one full pass of 24 packs | candidate | baseline, pass with nothing waiting | candidate |
|---|---|---|---|---|
| 412,268 (now) | 92.5 s (3.85 s a pack) | **5.6 s** (0.23) | 4.75 s | 0.0 s |
| 824,537 (x2, synthetic) | 138.7 s (5.78) | **7.0 s** (0.29) | 9.3 s | 0.0 s |
| 1,649,075 (x4, synthetic) | 229.5 s (9.56) | **10.1 s** (0.42) | 18.4 s | 0.0 s |
| 412,268, 72 packs (361 articles) | 277.4 s (3.85) | **32.6 s** (0.45; 43.7 s in a second run under heavier load of the wave, 0.61) | 4.7 s | 0.0 s |

The candidate replays the ledger once per process (3.3 s at 416,000 records, in the profile) and refreshes it afterwards. What is left in its profile is the derivation itself
(identity, extraction, labels: about 0.1 s an article, mostly the durable appends, 7.8 ms each, and the HTML parse), which is the scientific stage E, unchanged.

**Throughput reserve.** The start pass of a cycle is bounded (45 s): at 0.45 s a pack it takes about 90 packs, the cycle makes 60 to 65: 1.4 times. That alone is thin and
is not the reserve. The reserve is the waits: from the request log of `in8` (read only), the gaps of at least 2 s between one request's end and the next one's start sum to
1,985 s, 1,660 s, 1,660 s of the 3,100 s of the request phase of cycles 2, 3, 4 (53 to 62 %; an upper bound for the usable wait, it includes the controller's own work between
requests) against the 29 to 39 s the 60 to 65 packs of a cycle need to be derived: more than 40 times. In production this is **not measured yet**: it is what the first run
under the new code must show (criterion: backlog at every cycle start below one cycle's packs; `pre_cycle_seconds` below 20 s).

## 5. Equivalence, recovery, idempotency

`tests/test_receipt_throughput.py` (30 tests): the new path writes **byte-identical** ledger, identity tables, label table, layer store and applied receipts as the old per-pack path;
`tracked()` equals the old scan; the cache sees appends by other ledger objects, cut and torn files, a changed earlier record; one pass makes at most one replay and one read of each
table; a derivation that is out of time or fails is kept in `derive_backlog` and the final state equals the failure-free run; a second pass changes nothing.

## 6. Activation prerequisites and remaining limits

* Merge and activation only after `in8-20261219-72h` is finalised and disarmed (the running task executes the primary checkout; main must not change before then).
* A new intake needs its own plan and authorisation (the controller id stays `intake-controller/6`; the behaviour of a pass is equal, its cost is not).
* Qualification used a stand-in local root: the share's real latency of the manifest cache's marker read is accounted by count (2 fewer reads a pack), not by measurement.
* The identity and label tables were not grown synthetically (only the ledger was, to 2x and 4x); they are read once per pass and their cost grows linearly (0.6 s and 0.7 s now).
* Memory: the controller process already holds about 8 GB (measured in `in7` and `in8`); the ledger view adds one state per subject and one entry per pending subject. Its size was **not measured**; check the working set in the first production run.
* The first pass after a restart replays the ledger once (about 3 s now, about 10 s at 1.65 million records).
* The sealing at the end of a cycle (60 seals) is now free of replays; it was not measured separately in production.
* The `_holds_body` path for a revalidated 304 still reads the ledger records once per 304; not on the hot path of an acquisition of new articles.
