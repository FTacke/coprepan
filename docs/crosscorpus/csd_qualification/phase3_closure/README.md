# CSD phase III closure: incremental freeze qualification evidence (2026-12-15)

Outputs of the freeze qualification chain, copied from session scratch. They contain no workstation paths. The stores
themselves are not durable and not here. The interpretation is in
`docs/agent-runs/2026-12-15_coprepan-csd-phase3-closure.md`, section 2.

Two copies of the same start state, the phase III fine chain at replay head 42996, took the same 14 steps `q0`–`q13`:

- copy **X** ran the incremental freeze;
- copy **Y** ran with `--reference-freeze`, the full re-validation.

| File | What |
|---|---|
| `freeze_chain_summary.jsonl` | one row per step and copy: mode (`full`, `incremental` or `adopted`), entries carried and entries validated, the reason a carry was refused (`why_not`), total and freeze seconds, read and written MB, peak private memory, inserted bind rows; the last two rows are the reconcile of each copy after `q13` |
| `freeze_chain_comparisons.jsonl` | X against Y per step: the binding files are byte-identical, the manifest fields are equal apart from `frozen_utc`, `seconds` and `registry_head`, and the members, binding and groups are equal |

The ledger rows behind the steps are SYNTHETIC: the pin plus one or two invented rows (holds, lifts, a withdrawal) in
scratch ledger copies, never in a real ledger. `q6` tampers with one bind row of the index on purpose. `q8` and `q12`
crash after the freeze, and `q11` aborts hard before it. The details are in the report.
