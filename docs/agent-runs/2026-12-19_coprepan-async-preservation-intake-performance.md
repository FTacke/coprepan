# 2026-12-19 — CO.PRE.PAN asynchronous preservation and intake performance consolidation

```text
Status:              PASS for the offline scope; production proof NOT made (by the brief). The architecture is implemented and qualified
                     offline (tests on real code, a calibrated model); it is not activated.
                     It does not claim: that the worker works on the real share; that the 24-hour comparison is a measurement (it is a model);
                     that the finalizer's 3 h of in7 are explained (they are not: the next receipt carries per-stage seconds); that D-F1 (the
                     finalizer's local audit) is decided; that the 14 sources are scientifically admitted or independent (CPD-0064).
run_started_at:      first clock reading kept: 2026-12-19 (morning, Europe/Berlin); not read at the true start
run_ended_at:        last clock reading before the report: 2026-12-19, see the merge commit
timezone:            Europe/Berlin
Kind:                implementation + offline qualification + documentation
EXTERNAL_API_USAGE = NONE (no external API). Publisher requests: NONE. PRESERVATION share: not read, not written. No worker process
                     was started on the workspace store; no scheduled task registered; no backfill, migration or quiet-window circumvention.
Branch / worktree:   ops/async-preservation-2026-12-19, worktrees/coprepan/async-preservation
```

## 1. Brief

`CO.PRE.PAN_v3 – Asynchronous Preservation & Intake Performance Consolidation`: decouple acquisition from preservation (worker, receipts,
bounded hand-over), cut the finalizer's I/O, fix the time-of-day test, check the body-less finalizer fix, clarify the 70 qualification
fetches, record the operator's source decisions, qualify offline under in7 conditions, integrate, prepare (not start) the next proof.
Today offline only.

## 2. Result

* **Architecture** ([design](../intake/preservation_async_design_2026-12-19.md), [CPD-0065](../decisions/CPD-0065_asynchronous-preservation-worker-and-finalizer-reads.md)):
  a preservation worker (`src/coprepan/preservation_worker.py`, `scripts/preservation_worker.py`) preserves handed-over sealed packs and
  writes receipts after re-reading both masters past the cache; it never writes the ledger or takes the workspace lock. The controller
  (`intake-controller/6`) stays the ledger's only writer, applies receipts by a local check and derives; it makes **no share transfer** when
  handing over (0 promotions in the tests at start, in cycles and at finalization), spends at most 45 s before the first request, lifts the
  pending-bound stall (worker, or bounded inline fallback if none is alive) and publishes units after each apply step.
  The adopted design is the sister session's option B (`COPREPAN_Dataset_Korrespondenz`), reworked: ownership table, apply-moves of inbox
  entries, retry on Windows open races, never-replacing moves.
* **Defects found by the two-process test and fixed:** endless re-preservation (inbox entry stayed), a fresh receipt refused as unreadable,
  a move that could overwrite a filed record.
* **Finalizer:** one scoped record scan (fall back and say so), one ledger replay, one resolved cache, units for the intake's packs only,
  `stage_seconds` and `records_scope` in the receipt. The master read-back stays. The local audit of all packs (`diagnose`) is unchanged: D-F1
  is an operator decision (CPD-0037).
* **Body-less packs:** six cases tested; mixed, pending, removed-master and missing-index cases behave correctly. One residual: a *damaged*
  all-failed pack makes `finalize` raise `PackTornTail` naming the pack (loud, not silent, but no structured FAIL receipt).
* **Time-of-day test:** `preserve_deferred` built its share gate on the wall clock; one-line fix plus a new test pinning the quiet window
  and a weekday by injected clocks; run at fake clocks 03:00 and 12:00 (the unfixed code failed at 03:00).
* **Model comparison** (slow share, in7 conditions; `scripts/simulate_preservation_modes.py`, a model): longest wait before a first request
  `/5` 6,000 s (measured 5,083 to 5,874 s), previous `/6` 0 s, worker ≤ 45 s; acquisition lost `/5` 1,800 of 20,700 s, others 0; pending below 50
  from 12.3 h / 13.0 h / 11.0 h. The worker's gain is that acquisition never waits and the backlog is worked off while the gate is open, not a
  faster pack. Full table and assumptions: design §5.2. **Pending production proof.**
* **70 qualification fetches:** stay on `preserve-deferred` (weekday, CPD-0036); the worker does not take them; then per-run units to Session E
  (no unit written; Session E builds the builder, schema and authorisation field; `DOA-2026-12-17-1/-2` vs DIA matching unverified). No re-fetch.
* **Operator decisions of the brief** recorded as [CPD-0064](../decisions/CPD-0064_operator-decisions-on-the-fourteen-new-sources-and-source-profiles.md)
  (registration of 14 confirmed, no admission/independence claim; regional dailies flagged; Chiapas Paralelo conditional; exile-Cuban press and
  weeklies distinguishable; holds untouched). The structural flag and profile separation are **not implemented**.
* **Next proof prepared, not started:** `derive_intake_plan.py --controller` added (tested; no plan written); acceptance criteria in design §9.

## 3. Verification

| check | result |
|---|---|
| new tests: worker 9, controller+worker 14, finalizer I/O 4, body-less 6, CLI 3, model 4, derive `--controller` 1, deferred time-of-day 1 | all pass |
| regression: `test_intake*`, `test_adaptive_intake`, `test_deferred_preservation` and the rest | all pass |
| full suite (before the last test and doc edit) | **2,683 passed, 20 skipped** (the baseline skips), 0 failed, 714.9 s |
| `test_repository_contract.py` after the registry, index and manifest changes | 146 passed |
| fake-clock runs of the deferred-preservation tests at 03:00 and 12:00 | 15 passed each |

## 4. Remaining

1. Operator: activate (or not) `intake-controller/6` with the worker for a new intake (`in8`), D-W5 scheduling, D-F1.
2. A weekday: `preserve-deferred` for the 70 qualification fetches; Session E's unit builder; the authorisation question.
3. Implement CPD-0064's structural flag and profile separation (a registry/profile run naming it).
4. Optional: make a damaged all-failed pack a FAIL receipt instead of an exception.
5. Unexplained: the finalizer's 3 h in in7 (measure with `stage_seconds`).

## 5. Next run (exactly one)

The operator-started production proof `in8` under `intake-controller/6` with the worker (plan derived with `--controller`, new DIA record,
worker started by the operator, Session E's reader run on a copy first), on a weekday window the operator chooses.

## 6. Collaboration

Session E answered (per-run units, no unit yet, no objection to the layout, hash semantics unchanged; to be told at the first transition
with the new keys). The sister session was told its design is adopted and not to merge its branch in parallel. Subagents (Sonnet): the
finalizer I/O analysis, the deferred-test fix, the body-less matrix; no double reviews.

## 7. Files

Added: `src/coprepan/preservation_worker.py`, `scripts/preservation_worker.py`, `scripts/simulate_preservation_modes.py`, six test files,
the design, CPD-0064, CPD-0065. Changed: `src/coprepan/intake.py`, `intake_adaptive.py`, `canary_driver.py`, `core_pipeline.py`,
`scripts/intake_operator.py`, `scripts/derive_intake_plan.py`, `tests/test_deferred_preservation.py`, `tests/test_derive_intake_plan.py`,
`tests/suites/foundation_contract.txt`, `docs/STATUS.md`, `docs/architecture/INDEX.md`, `docs/decisions/README.md`, the 2026-12-18 design (pointer).
Untouched: every hold, access protection, rights reservation, the registry, the policy, all plans and authorisations, the reference
repositories, the sister session's worktree.
