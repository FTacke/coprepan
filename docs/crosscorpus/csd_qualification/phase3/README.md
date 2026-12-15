# CSD phase III qualification evidence (2026-12-15)

Outputs of the phase III runs, copied from session scratch and scrubbed of workstation paths. The stores themselves are not
durable and not here. The interpretation is in `docs/agent-runs/2026-12-15_coprepan-csd-phase3-scalable-operation.md`.

| Folder | What |
|---|---|
| `replay_chain/` | incremental chain over the 8 Phase II replay cuts: `new-N.json` (costs, timings, receipt), `cmp-N.json` (comparison with Phase II's `replay-N`) |
| `fine_chain/` | from scratch at 42900, then intakes of 0–47 documents, with `io_by_step`; `cmp-full1-vs-fine2-42996.json` compares with Phase II's from-scratch `full-1` |
| `final_state_controls/` | on `inc-42996`: sizes, `compaction-due`, `reconcile`, full and incremental verify, the gated reader before and after verify |
| `restart/` | dev store: an uninterrupted intake (A), a crash after the freeze and its rerun (B1, B2), their comparison; C is the first synthetic late decision, before the fix |
| `synthetic_late_decision/` | SYNTHETIC: a member held and then annotated again, incremental vs from scratch |
| `copy_binding/` | a byte copy of the verified final state: the reader refuses it; verify replaces the inherited copy id |
| `fault_matrix/` | 14 damage cases on copies of the trial store: gated reader, opt-in reader, verify |

The synthetic rows carry a `synthetic` field in the scratch ledger copies they were appended to (those copies are not
included). None of them was written to a real ledger.
