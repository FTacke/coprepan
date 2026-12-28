# CPD-0084 — Three repairs of audit findings: a gate that cannot pass on skips, record files beside a running intake, verdicts only by registered reviewers

| Field | Value |
|---|---|
| Date | 2026-12-28 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | once merged; nothing is activated before (the running intake `in10-20261227-72h` uses the code of `main`) |
| Decided by | the operator's order of 28.12.2026 to repair the audit findings on `config` writes, the quarter turn and the green gate at once; the form of each repair is the agent's |
| Kind | change of two gates · change of a register |
| Scope | `tests/conftest.py`, `scripts/intake_operator.py` (`code_unchanged`), `coprepan.own_material`, `scripts/record_own_material_verdict.py` |
| Evidence | `tests/test_release_gate_rule.py`, `tests/test_intake_operator.py`, `tests/test_own_material.py`; findings CP28-06, CP28-10 and CP28-12 of the cross-corpus audit of 28.12. |

The quarter turn of the scientific stock (CP28-08) is [CPD-0085](CPD-0085_closing-stock-of-the-previous-quarter.md).

## Context

- The documented gate command ran under an interpreter without `pyarrow` and `duckdb`, skipped the CSD modules of the gate
  and was green (998 tests collected, against 1,133 under the CSD interpreter, measured 28.12.).
- A running intake is blocked by any change below `config` (`code_unchanged`). Two routine records are written there:
  review verdicts and outlet-profile side tables.
- `reviewed_by` of a verdict was free text, the latest entry held, and the register was rewritten without atomic replace.

## Decision

1. **Gate.** A `--suite release_gate` run fails if a test of the suite is skipped because a CSD pin is not installed. The
   gate is run with the CSD interpreter. Runs without `--suite` are unchanged.
2. **Record files.** `code_unchanged` does not count `config/validation/own_material_verdicts.json` and
   `config/outlet_profiles/coprepan-outlet-profile-v1_<sha256>.json`. No intake reads either. Exactly these two patterns;
   every other file below `config`, the reviewer register included, still counts.
3. **Reviewers.** `config/validation/reviewers.json` names who may give a verdict, each `human` or `agent`. A verdict by
   anyone else is refused when it is recorded and when the register is read. A person's verdict is not overridden by an
   agent's. The verdict register is replaced atomically.

## Alternatives considered

- Not recording verdicts while an intake runs: works only as long as everyone remembers it.
- Moving the verdicts into the runtime workspace: they are versioned evidence and stay in the repository.

## Consequences

- **The reviewer register is empty.** No verdict can be recorded until a reviewer is entered; who reviews is the
  operator's to name. Until then no document of Chiapas Paralelo counts, as before.
- Arming a new intake still requires a clean tree: a recorded verdict is committed before the next start.

## Not decided here

Who the reviewers are.
