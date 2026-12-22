# CPD-0068: read-only review of the interfaces to scientific processing

```text
run_started_at:      not recorded (first clock reading of the run: 2026-12-20T20:09:16+01:00, taken after the review itself)
run_ended_at:        2026-12-20T20:09:19+01:00 (last clock reading, taken before this report was written)
timezone:            Europe/Berlin
wall_clock_seconds:  unknown
```

Status: PASS

`PASS` means: reading the code found no contradiction to the four interface statements put to this run. It does **not**
claim that CPD-0068 works, that its tests pass (none were run), that it may be merged, or anything about the
acquisition side of the change.

Kind of run: diagnosis (read-only review). `EXTERNAL_API_USAGE = NONE`.

## Objective and brief

The session that implements CPD-0068 ("Session D") asked the scientific-processing session to check the interface
changes of branch `ops/local-resilience-2026-12-20` before its merge, reading only. The request reached a session that
is not the original scientific-processing session ("Session E"); it first answered so, and the operator then assigned
it the review.

The four statements to check:

1. New local units `coprepan-exchange-local-unit/v1` under `intake/<id>/units_local/<run>.json`, basis
   `LOCAL_VERIFIED`, write-once; the regular unit pins feed and selection of the local one.
2. Processing admits local units; rows and `delivery` carry `raw_basis` (`current_raw_basis`).
3. Export and the cross-corpus dataset exclude `LOCAL_VERIFIED` as `PRESERVATION_PENDING_LOCAL` until `RAW_PRESERVED`.
4. Stock: optional `countries[].local_basis`; `scripts/scientific_processing.py status` shows `documents_local_basis`.

## State at the review

- Reviewed: `ops/local-resilience-2026-12-20` @ `e3bdc4c` (not merged).
- `main` @ `5d504de`, checkout clean. The intake `in9b-20261220-48h` had its arming and baseline commits on `main`.
- `sci/in8-production-proof-2026-12-20` @ `0634824` (documentation only, not merged).
- No reference repository was read or touched.

## Inputs inspected

`AGENTS.md`; the CPD-0068 record on the branch; the branch diff of `src/coprepan/exchange.py`,
`scientific_processing.py`, `scientific_stock.py`, `local_first.py`, `csd/press_build.py`, `csd/press_incremental.py`,
`csd/work_index.py` and `scripts/scientific_processing.py`; `csd/cycle.py`; the unit publication in
`intake_adaptive.py`; the callers of the processing ledger under `src/` and `scripts/`.

## Result

No contradiction to statements 1-4.

- A run that has a regular unit file never uses its local unit (`unit_admissions`).
- `_pin_to_local_unit` carries `feed_published` and `selection` from the local into the regular unit.
- Export (`exportable`), the full dataset build (`press_build.build_state`) and the incremental one
  (`press_incremental._gate_local`) exclude a document whose current basis is not `RAW_PRESERVED`.
- The incremental build has no early return without new ledger lines, so held rows are released once the regular unit
  is admitted.
- `countries[].local_basis` is additive and validated by `exchange.validate_stock`.
- `git merge-tree` of each of the two branches with `main` @ `5d504de` reported no conflict.
- `integ/csd-clean-baseline-2026-12-17`, `perf/preservation-worker-2026-12-18` and the in8 proof branch change
  nothing under `src/`, `scripts/` or `config/` relative to their merge base with `main`.

Notes, none blocking:

1. **One name, two populations.** `documents_local_basis` in `scripts/scientific_processing.py status` counts every
   document of the processing ledger with a local basis, in any state. The stock's
   `completeness.documents_local_basis` (`scientific_stock.compute`) counts only the counted `DONE_ANNOTATED` ones.
2. **`delivery.raw_basis` is history, not state.** Every new row from a unit carries it (also `RAW_PRESERVED`), and it
   is copied into the dataset column `decisions.delivery` (`csd/press.py`). It can read `LOCAL_VERIFIED` for a document
   that has since been preserved. The current basis comes only from `current_raw_basis` / `row_raw_basis`.
3. **`exportable(..., pending_local=())`** takes local documents when the argument is omitted. The one caller in the
   repository, `export_candidates`, passes it.
4. **Timing.** The basis changes only after a processing tick has checked the packs of the regular unit; while
   processing does not run (quiet window, `PAUSE_IO`), documents stay excluded.
5. **Edge case (from reading, not reproduced).** A dataset intake that aborts between freeze and commit, followed by
   the admission of a regular unit before its rerun, recomputes a different state; `press_incremental._adopt` then
   refuses and a person has to decide.

## Communication

The result went to Session D (`SendMessage`). Session D confirmed receipt: it records notes 1, 2, 4 and 5 as known
limits in the CPD-0068 report, leaves note 3 as it is, and merges after `in9b` has ended (from 2026-12-22).

## Not reviewed, not run

Intake, operator, worker, spool, preservation target and resource-policy changes of the branch; its tests; any
execution of the code.

## Files, gates, working tree

- Created: this report. Nothing was moved, deleted or overwritten.
- Gates: none touched. `in9b` was not touched; no code, configuration or policy changed.
- Delivery: committed on `docs/cpd0068-science-interface-review`; published on `main` by
  `scripts/publish_run_report.py` (documentation only). Not merged, not pushed.
- Worktree `worktrees/coprepan/cpd0068-science-review`: **kept**, because `worktree_closure.py` removes it only when
  its HEAD is in `main` and in a remote-tracking ref, and this run neither merges nor pushes.

## Recommended next run

The merge of CPD-0068 after `in9b-20261220-48h` is finalized and disarmed, as the decision record states it, with the
regression tests run on the merged tree.

## Operator report

1. No contradiction to the four interface statements; five non-blocking notes.
2. `PASS` for a code-reading review; no claim on tests, execution or the acquisition side.
3. From this review nothing stands against the planned merge after `in9b`.
4. Next run: the CPD-0068 merge with its regression tests.
5. One file created (this report); nothing moved, deleted or overwritten.
6. Reference repositories untouched; no network or external API use; `main` changed only by the report publication.
