# 2026-12-22 — CO.PRE.PAN: repairs of the cross-corpus consistency, architecture and autonomy audit

Status: PARTIAL (validated on the branch, not merged, not active).

**Leading report:** CO.RA.PAN `docs/agent-runs/2026-12-21_cross-corpus-consistency-architecture-autonomy-audit.md` (findings, decisions, verdicts for all three repositories; the
area findings are in its evidence folder). This page holds only what concerns this repository. Branch `audit/cross-corpus-2026-12-21`. No provider call, no fetch, no change of live data.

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
