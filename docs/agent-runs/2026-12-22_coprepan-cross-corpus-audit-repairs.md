# 2026-12-22 — CO.PRE.PAN: repairs of the cross-corpus consistency, architecture and autonomy audit

Status: COMPLETE. Merged into `main` as `699871c` (22.12. 18:02), active, and proven by the regular tasks. The sections below the closure describe the state before the merge.

**Leading report:** CO.RA.PAN `docs/agent-runs/2026-12-21_cross-corpus-consistency-architecture-autonomy-audit.md` (findings, decisions, verdicts for all three repositories; the
area findings are in its evidence folder). This page holds only what concerns this repository. Branch `audit/cross-corpus-2026-12-21`. No provider call, no fetch, no change of live data.

## Closure (22.12., evening)

Order: CO.RA.PAN `docs/plans/2026-12-22_cross-corpus-audit-closure-operator-brief.md`; leading closure report: CO.RA.PAN `docs/agent-runs/2026-12-22_cross-corpus-audit-closure.md`.

| Point | Result |
|---|---|
| Temporary errors | no lasting stop any more: reversible errors are retried at most every 4 h, unknown ones at most every 6 h, both end with the first success; integrity errors still stop after the third in a row |
| Retention | `retention-plan`, `-execute`, `-restore` in `scripts/csd_press.py`; no default period, execution only with a recorded decision; [`CSD_PRESS_RETENTION_2026-12-22.md`](../crosscorpus/CSD_PRESS_RETENTION_2026-12-22.md) |
| 395 documents with more NLP tokens than token rows (release 1) | no error: annotated module captions are not projected; documented and checked for every new document |
| Gates on `d7e930b` | release_gate 890, CSD modules 282, foundation_contract 2,223; 0 failed |
| Idle cycle, live | first at 18:12: `IDLE`, no new state; later ones take 1 to 14 s |
| Backup, live | 22.12. 22:20 to 23:32: `verification_complete` true, 510 of 510 states |
| Unfinished backups 18. to 21.12. | `backup-coverage --deep`: all four COVERED by the copy of 22.12.; not deleted, the operator decides |
| Refused documents | 2, an empty lemma each (`analysis_contract_violation`); visible now, justified exclusions of release 2 |

EXTERNAL_API_USAGE = NONE.

## What changed

| Commit | Finding | Change |
|---|---|---|
| `21ba274` | LTD-2 | `discovery/events.jsonl` (2.9 GB) is streamed once and indexed instead of held in memory; the chain is verified as before; answers and errors equal the old reader (differential test). LTD-4: `release_gate` holds 16 modules and is never empty |
| `ded6b31` | OPS-1/2/3/4/10, CSD-3/4 | the daily CSD backup reads each distinct object once; idle cycles create no state; transient errors back off, integrity errors stay sticky; refused documents are reported; protection copies are re-read in a bounded rotation; a year-1 placeholder date reaches `HELD_PUBLICATION_DATE`; CPD-0069 records the activation of 2026-12-17 |
| `1015323` | independent review | the next release does not put the whole history beyond the backup's time budget; retention keeps the newest completely verified copy |
| `7b12191` | -- | CPD-0068 (`f596e1c`) merged in advance; the conflicts were unions of both sides |

## Validation

- `release_gate` 890 passed; `foundation_contract` 2,217 passed, 21 skipped; CSD modules in the CSD environment 215 passed; 0 failed (22.12. 02:53).
- **Backup at full size** (scratch copy of the payload of 21.12.): 432 of 432 states verified in 58 min, peak memory 6.2 GiB. Task limit 2 h 50 min.
- **Memory** measured on the first 200 MB of the real table: 636 to 60 MiB resident. The figure for the whole table (about 9 GB to under 1 GB) is an extrapolation.

## Open

- **Merge** after intake in9b is finalised and Session D has merged CPD-0068; then merge main, repeat the gate.
- **First runs to watch:** the nightly backup must write `BACKUP_VERIFIED.json`; a cycle without new data must end `IDLE`; the running time of the protection rotation on the share is unmeasured.
- **Operator:** removal of the four unfinished copies `csd_backup/2026-12-18` to `2026-12-21` (no proof of ownership, so no tool removes them); retention of the working states; the escalated document (retry or acknowledge with
  `scripts/scientific_processing.py escalation`); the sentence "no run may fetch" in `AGENTS.md`.
- **NLP:** two documents are refused because spaCy gives an empty lemma for a lone token `s`; the annotations were not changed.
