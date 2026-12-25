# Activating a new extractor or CORE version, with targeted reprocessing

**Status: MECHANISM IN USE (CPD-0073, CPD-0076).** This runbook activates nothing by itself. What is in force is stated in `adoption.py` and `STATUS.md`; at the time of writing it was
`article_html/0.4.2` and `content-quality/5`. Activation needs a recorded decision (`CPD`, with the change-decision fields of
[AGENTS.md](../../AGENTS.md) §11) and the qualification the versions concerned still lack.

## 1. How it works

| Thing | Where |
|---|---|
| Which code a version name stands for (unknown names are refused) | `src/coprepan/pipeline_versions.py` |
| Which versions new processing takes: `EXTRACTOR`, `EXTRACTOR_BY_OUTLET`, `CORE` | `src/coprepan/adoption.py` |
| Replay (export, CSD increment, identity backfill): the extractor **the ledger row names** | `scientific_processing.replay_extractor` |
| Named documents processed once more (`reprocess`) | `scripts/scientific_processing.py reprocess` |
| CSD layers `extraction` and `block`: version per document (provenance column `extractor`) | `csd/press.py` |
| Restatement of a store frozen under the former constant; no part written | `scripts/csd_press.py restate-versions` |

- An activation alone reprocesses nothing: processed documents stay terminal.
- A new CORE version (for example `content-quality/9`) with the interface of `content_quality_8` is one line in
  `pipeline_versions.RULESETS`; a new extractor is one entry in `pipeline_versions.EXTRACTORS`.
- The **processing scope keeps its version** (`scientific-processing/3`). Each row names its extractor and rule set, a reprocessing row
  supersedes the earlier row of the same fetch under the same scope, and a new scope version would either make everything due again or
  (with `carry_over_from`) make the CSD increment ask for an index rebuild.

## 2. Before the window

1. The decision record exists and names the versions, the outlets and the documents' selection rule.
2. Build the list of fetch ids with a **dry run** (writes nothing; may name versions that are not adopted yet). Run it on a broad list,
   then keep the documents whose `before` and `after` differ (state, `core_decision`, `body_canonical_sha256`). Every listed document
   that is not at the target gets a new row, also one whose outcome is unchanged (with 0.4.4 it is annotated again).

   ```
   python scripts/scientific_processing.py reprocess --runtime <ws> --store <ws>\layers --only ids.txt --core content-quality/8 ^
       --expect co_el_espectador=article_html/0.4.4 --expect co_semana=article_html/0.4.2 --dry-run
   ```
3. A release to be cut from a working state **older than the restatement** is cut before the merge: with the new code `csd_press.py
   freeze` refuses a source state frozen under the former specification.

## 3. Activation order

Scheduled tasks run from the primary checkout: **a merge there is activation of the code.** Choose a time outside the CSD daily jobs
(compact 20:50, backup 22:20 to 01:10, preserve Mon-Fri 12:00) and the quiet windows.

1. Disable the two 15-minute tasks: `Disable-ScheduledTask -TaskName CoPrepan-ScientificProcessing` and `... COPREPAN_CSDCycle`.
2. Confirm nothing runs: both tasks `Ready`/`Disabled` (not `Running`), no `scientific_processing.py` or `csd_press.py` process, and
   `scripts/csd_press.py recover-lock --store <ws>\csd\store` says `FREE`.
3. Back up, to a new dated directory outside the workspace: `scientific\processing.jsonl` and `csd\index.sqlite` with its `-wal` and
   `-shm`. The CSD store is append-only; check that the day's CSD backup is there.
4. Merge in the primary checkout.
5. Restate the working store (CSD environment):

   ```
   python scripts/csd_press.py restate-versions --store <ws>\csd\store --index <ws>\csd\index.sqlite --state w-<utc>-versions ^
       --layer extraction --layer block --decision CPD-xxxx
   python scripts/csd_press.py verify --store <ws>\csd\store --state w-<utc>-versions
   ```
   Expect `parts_rebound: 0`. A refusal leaves the head where it was. If the ledger holds rows the CSD has not taken in, run one
   `increment` now, so that the increment of step 9 carries the reprocessing alone.
6. Flip the constants in `adoption.py` (`EXTRACTOR_BY_OUTLET`, `CORE`, `CORE_DECISION`, `CORE_QUALIFIED_ON`); in the same commit update
   the `pipeline` description of `config/scientific/processing_scope.json`, `docs/STATUS.md` and the tests that state the values in force
   (`test_content_quality_8.py`, `test_extraction_gate.py`, `test_scientific_processing_2.py`); run the release gate.
7. Dry run again, now with the list file: `adopted: true`, `errors: {}`, the counts expected from section 2.
8. The targeted run (processing interpreter, the one with the annotator):

   ```
   python scripts/scientific_processing.py reprocess --runtime <ws> --store <ws>\layers --only ids.txt --core content-quality/8 ^
       --expect co_el_espectador=article_html/0.4.4 --expect co_semana=article_html/0.4.2 --decision CPD-xxxx --threads 3 > reprocess.json
   ```
   A document that fails leaves no row; repeating the command processes only what is not at the target yet. `PAUSE_IO` stops it.
9. One increment: `scripts/csd_press.py increment --runtime <ws> --ledger <ws>\scientific\processing.jsonl --store <ws>\csd\store
   --index <ws>\csd\index.sqlite --state w-<utc>-reprocess`, then `verify` of that state.
10. Verify the membership difference (`DOCUMENTS.parquet` of both states) against `reprocess.json`: `removed` = the `LEAVES` documents plus the `STAYS` documents whose BODY
    or extracted text changed (a new document version); `added` = the `JOINS` documents plus the same changed ones. Exceptions that
    are not errors: several fetches of one work, a hold, a supersession (the increment's `left_out` and `exclusions` say why).
11. Enable the two tasks; check one processing tick (`scientific\ticks.jsonl`) and one cycle (`csd\status`).

## 4. Going back

Set the constants back: new documents take the former versions. Documents already reprocessed go back by another `reprocess` with the
former target (a decision of its own); the ledger is append-only and the increment follows. **Do not put the former code back** once rows
with a new extractor exist or the store is restated: the former code refuses both.

## 5. Rehearsal, 2026-12-25 (copies only)

Copies of the ledger, the unit files, the work index, the CSD store and some packs; candidates `article_html/0.4.4` for
`co_el_espectador` and `content-quality/8`, adopted in the rehearsal process only. Times are of that machine with other work running.

| Step | Result |
|---|---|
| `restate-versions` of the head (47,091 documents) | 28 s; 615,068 parts unchanged, 0 rebound; `verify` PASS (37 s) |
| dry run, 560 documents of the two outlets | 47 s; no error; 5 of 49 annotated `co_semana` documents would leave, none would join |
| targeted run, 18 of them picked to cover the outcomes | 18 rows in 40 s; the same command again: 0 rows |
| one increment | 15 s; 47,091 to 47,089 documents (2 left, 2 replaced by a new version under 0.4.4); `verify` PASS |

The 18 were picked to show each kind of change, so the counts say nothing about how often a change occurs. A sample of newest packs
is not a measurement of the outlets.
