# One scientific tick parses the processing ledger once (2026-12-26)

Measurement and change note; on branch `perf/tick-ledger-2026-12-26`, not activated by being written.

## What was repeated

One `scientific_processing.tick` parsed `<workspace>/scientific/processing.jsonl` in full **four** times when nothing was due and
**five** times when documents were due: the plan of the run, the failure counts of the run (only with due documents), the
escalations at the end of the tick, the stock, and the stock's own plan. The stock also read the whole file once more as bytes for
its digest, and held one parsed copy while the second was made.

## Change

`scientific_processing.LedgerView` parses the file once and then reads only what follows the last line it took. The tick hands one
view to the run, to its own escalation step and to the stock (which hands it to its plan). Every call looks at the file again, so
rows appended during the tick are seen as before. It does not rest on the writer lock, which a tick does not hold between its
steps; it rests on the ledger being append-only (a replaced or shortened file, or a changed last line, is read again from the
start). The view's rows omit `metadata` and `publication_date.statements`, which no step of a tick reads; the ledger,
`ledger_rows`, the export and the reprocessing are unchanged. The stock's ledger digest is computed line by line.

## Measured

Workstation, 2026-12-26, on a scratch copy of the production inputs: a ledger of 68,342 rows, 195,936,388 bytes; fixed clock;
peak = the process's peak commit. One run each unless stated.

| tick | before | after |
|---|---|---|
| nothing due: ledger rows parsed | 273,368 (4 x) | 68,342 (1 x) |
| nothing due: wall seconds | 17.2, 17.4 | 7.2, 8.2, 7.6 |
| nothing due: peak commit, GB | 2.84 | 0.78 |
| 150 documents due: ledger rows parsed | 341,410 (5 x) | 68,342 (1 x) |
| 150 documents due: wall seconds | 115.9 | 116.0 (annotation dominates) |
| 150 documents due: peak commit, GB | 5.22 | 4.75 |

The rows held by a view took 381 MB (`tracemalloc`), against 720 MB for one `ledger_rows` list. In a tick with due documents the
view is held while they are processed; the earlier code held no ledger rows during that time.

## Equivalence

Same inputs, the tree of commit `30ccc25` against the changed tree:

- nothing due: the stock file byte-identical; the tick row and `attention.json` differ only in time, seconds and directory name;
- 150 documents due (the last 150 single-row documents removed from the copied ledger, real annotator, clock and annotation
  seconds fixed): the processing ledger (68,342 rows) and the stock file byte-identical; in the layer store all 264 payloads
  identical, the manifests different only in `stored_at` and `annotation_seconds` (and the `PROMOTED` marks that name them).

Not covered by the real-data comparison: legacy (non-unit) documents, failures and retries, an open escalation, a local-basis row.
The test suite covers those paths.

## What remains in a tick with nothing due (profile, not changed)

The plan still runs twice (in the run and in the stock, deliberately: units may arrive during a run). In each, the holdout check
parses a run's start time per record (`validation_holdout.run_started`, about 2 s of the profiled tick in total), and the unit files
and `legacy_packs.json` are read again.
