# CPD-0086 — One test runner: a change runs the tests it can affect, everything runs weekly and before a release

| Field | Value |
|---|---|
| Date | 2026-12-28 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | once merged |
| Decided by | the operator's audit order of 28.12.2026, section 5.3 (test architecture of all three repositories); the form is the agent's. Brought to the state of 30.12. for the follow-up order of 30.12.2026 |
| Kind | change of a gate |
| Scope | `scripts/gate_v1.py`, `tests/_gate/`, `config/gate_policy_v1.json`, `tests/test_gate_v1.py`, `tests/test_gate_structure_v1.py`, the pin-skip guard in `tests/conftest.py`; the same tool as in CO.RA.PAN (its decision D231) |
| Evidence | the two test modules; reliability proof and measurements in the CO.RA.PAN run reports `2026-12-28_cross-corpus-consistency-reliability-architecture-audit.md` and `2026-12-29_gate-performance-engineering-d231.md`; run report [night audit](../agent-runs/2026-12-30_night-audit-coprepan.md) |

## Context

- The release gate took 339 to 425 s in one process (measured 28.12.) and was run again in full after every merge, whatever had
  changed. The other suite (about 2,600 tests) was run by hand, at the start of an intake or not at all.
- A first adaptation (branch `audit/gate-tool-2026-12-28`, not merged) was overtaken: CO.RA.PAN rebuilt the selection on 29.12.
  after an independent review had found cases in which it could report GREEN although a dependent module failed.

## Decision

1. `python scripts/gate_v1.py dev` while working, `merge` before and after a merge, `weekly` for everything, `full` for the whole
   release gate, `plan` to see the scope, `structure` for a report on the tests themselves. The runner takes the CSD interpreter by
   itself and is red when it is missing.
2. Every test module runs in a process of its own. Each run records the functions it executed, the files, folders and git answers it
   read and what its child processes did. A module is left out only when all of that is unchanged since a passing run in the same
   environment. Without a usable record it runs. A failure is never passed by.
3. A change of the test infrastructure runs the whole release gate. `config/gate_policy_v1.json` names this class and the check that
   always runs; a class of changes that proves hard to delimit is added there.
4. `full` takes over a result only when it passed completely (nothing skipped), within seven days, on this very checkout,
   environment and machine. `weekly` takes over nothing.
5. A release-gate module that skips something for a missing CSD pin fails in a run of this tool too, not only under
   `--suite release_gate` ([CPD-0084](CPD-0084_release-gate-fails-on-pin-skips-and-record-paths.md)).
6. Before a release, and to arm an intake, the complete release gate stays required.
7. Once a week CO.RA.PAN's `CORAPAN_RepositoryHealth` run also runs `weekly` for this repository, in a temporary clone of `main`,
   as soon as `scripts/gate_v1.py` is on `main`. It reports; it stops nothing. `COPREPAN_WorkspaceIntegrity` keeps its own task: it
   checks data, not code.
8. The rules for writing tests and the orientation of five minutes for a small change stand in `AGENTS.md` §15.

## Differences from the CO.RA.PAN copy

Suite names, the policy file, the evidence folder (`.git/project-gate` of the main checkout), the variables kept from the tests
(`COPREPAN_*` as well) and the change classes (test infrastructure only). Nothing in how a test is selected.

## Alternatives considered

- Choosing tests by file or folder names: misses constants, data files and child processes.
- A fixed smaller gate: faster, but blind for everything outside it.

## Consequences

- The records lie in `.git/project-gate` of the main checkout and are not versioned. Losing them costs one complete run.
- Temporary files of a run lie in `gt` two levels above the main checkout; folders a killed run left go after two days.
- A test that depends on something outside the record (the clock, free memory, a running program) can change its result without a
  change of its inputs; the weekly run finds that.
- A scientific judgement is not a test: a green run says nothing about new sources or rules.

## Not decided here

Whether arming an intake may use this runner instead of the single process.
