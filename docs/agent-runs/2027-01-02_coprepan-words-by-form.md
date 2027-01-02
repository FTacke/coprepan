# 2027-01-02 — CO.PRE.PAN: the second word count `words_by_form`, built and switched off

```text
Status:              PASS
run_started_at:      2027-01-02T11:14:58+01:00 (first clock reading of the session)
run_ended_at:        2027-01-02T11:48:28+01:00 (last clock reading before the commit)
timezone:            Europe/Berlin
wall_clock_seconds:  2010
Kind:                implementation (no production activation)
EXTERNAL_API_USAGE = NONE
```

The status does not claim an activation, a backfill, a release, a changed stored value or a scientific validation of the count.

## 1. Brief

The project lead approved implementation, tests, documentation, commit and push of the press side of a second, named word count
`words_by_form` (rule `phs-word-count/v1`, contract `contracts/WORD_COUNT.md` in `panhispanic_studies`). Not approved: activation,
release, backfill, any change to stored data, sealed releases or the sealed annotation bundle; nothing is merged into `main`.

## 2. States and inputs

- This repository: branch `feat/words-by-form`, worktree of its own, based on `feat/lemma-l1-1.4.0` at `34bd1f9`. No foreign changes.
- Read only: `panhispanic_studies` at `6c3a231` (`feat/cd-guard-words-by-form`): the contract and the two R files that compare the
  column; the CSD store, release `coprepan-csd-2026-12-26.001`.

## 3. What changed

- `shared_annotation.words_by_form()`: BODY tokens for which the bundle's `word_count.counts_as_word()` says yes. The rule is not
  written a second time and the bundle is unchanged.
- `linguistic_layers`: layer `words_by_form`, one stand-off column `documents.words_by_form`, stated for **every** document (new
  layer attributes `every_document` and `unit_reads`). Switch: `words_by_form` in `config/scientific/linguistic_layers.json`; all
  three uses are `null`.
- `csd/linguistic.py`: backfill and the completeness check read the units beside the tokens and include documents without tokens.
  The row states no input digest, so the release check computes every stated value again from the bound parts, and journal entries
  name the parts they rest on (`basis`).
- `csd/press_incremental.py`: a layer part of a retaken document is dropped when what it read **or what it anchors on** changed.
- `csd/release.py`: wording of the reason of a specification change for a layer without a table.
- `observatory_export.py` (composer 3): the composition states `words_by_form` beside the existing fields, which are unchanged.
- Documentation: `docs/nlp/MORPH_POST_LAYER.md` section 11, the export contract section 4, one row of the architecture index,
  one clause of `docs/STATUS.md`.

A release carries the column for every document or not at all. A document taken over without a value leaves the column out and
the release says so (`readings.linguistic_layers.words_by_form`). Releases without the column are read as before.

Nothing was moved or deleted. Nothing in a store was written.

## 4. Checks

- Rule vectors of the bundle pass through the press's own function.
- With the switch off, the state of an intake (binding, specification, types) equals that of the code without the layer (test).
- Backfill and intake give the same parts; a value the bound tokens do not give stops a release; a retaken document drops its part.
- Focused tests while working: `test_csd_linguistic_layers.py`, `test_observatory_export_csd.py`, `test_observatory_export.py`,
  `test_shared_annotation.py`. A first run with the new tests had 2 failures, both in the new tests' own set-up (a removed layer
  still named by the committed switch file; two states written to one export folder); repaired, 38 of 38 in the two files changed.
- `gate_v1.py full`: `GREEN full 34bd1f9444 tree 2ff9ec4d8d87ed3d in 353.1 s` (1188 passed, 0 failed, 0 skipped, 21 modules).
- `gate_v1.py merge`, after the documentation was complete, against `origin/main`:
  `GREEN merge 34bd1f9444 tree f4502d46efb5e7a5 in 349.5 s` (756 passed, 0 failed, 0 skipped, 30 modules run, 141 with a
  valid earlier PASS).

## 5. Measured

Read only, computed in memory from the bound parts of `coprepan-csd-2026-12-26.001` (manifest `8215bae1…`, equal to the pin):
48,064 documents, all accepted, all with a value, none 0, none failed; `words_by_form` **24,234,860**, `tokens_counted`
24,539,136; 41.3 s. This is the figure of the contract.

## 6. Limits and open points

- `press_build` (full rebuild) knows no layers and writes no column.
- A release computes the values twice (selection and freeze), about 40 s each at today's size (estimated from the one pass measured).
- The row states no input digest. The intake is the one path that replaces token parts and it drops the words part; if another path
  ever replaced them, the release check would find the stale value, and the remedy is `remove` then `backfill`.
- Observed, not changed: the export reuses a composition file by a key of segments, so two states with the same members and segments
  share one file.
- While working, scratch scripts were first written with shell heredocs, against AGENTS.md; then with the file tool. They are
  outside the repository.
- Not decided: whether and when the column goes into a release, and its use as a base of rates (OD-26 in Studies).
- The page that reads the export on the radio side is the calling session's work.

## 7. Delivery

- Published on `main`: **no** — the brief excludes writing to the main checkout; `publish_run_report.py` was not run.
- Committed: branch `feat/words-by-form` (this report is part of the commit).
- Merged into `main`: no.
- Pushed: branch `feat/words-by-form`, after the commit; `main` not pushed.
- Worktree: kept (the branch is not merged).

## 8. Recommended next run

Publish this report on `main` and integrate `feat/words-by-form` together with its base `feat/lemma-l1-1.4.0`, every switch still
off. Switching the layer on is a later, separate decision of the project lead.

## 9. Operator report

The press side of the second word count is built and off; the computed sum over the release of 26.12. equals the contract's figure.
Nothing in production changed.
