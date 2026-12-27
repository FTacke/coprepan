# CPD-0078 — The runtime state that exists only on the workstation gets a second and a third copy

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Status | `ACTIVE` |
| Decided by | the operator, 27.12.2026: secure the processing data that exist only on `C:` in an adequate redundant way; integrate what must be kept into the regular backup; no needless full copies of regenerable data unless their full recovery is proven. Classes and format chosen by the session that runs CO.PRE.PAN, agreed with the CO.RA.PAN storage session (which plans the share) |
| Kind | new operation (`coprepan-state-backup/v1`) · new scheduled task · one added exclusion of the preservation backup |
| Scope | `src/coprepan/state_backup.py`, `scripts/state_backup.py`, `scripts/install_state_backup_task.ps1` (task `COPREPAN_StateBackup`); `primary_backup.PRIMARY_SKIPPED_DIRECTORIES` |
| Does not change | any preserved byte, pack, layer, ledger or release; the preservation backup's inventory (the new directory is left out of it); the CSD backup and preservation; any contract |
| Run report | [`docs/agent-runs/2026-12-27_coprepan-operational-closure.md`](../agent-runs/2026-12-27_coprepan-operational-closure.md) |
| Evidence | `tests/test_state_backup.py`; the run report |

## Context

Workspace on 2026-12-27: 35.9 GB in 643,955 files. Packs (5.4 GB) are preserved on the share and in the preservation backup
(every fetch in every pack is `RAW_PRESERVED` except the failed ones, which carry no body), and the CSD store (3.7 GB) has its
own two copies. The rest had no copy that this repository makes: scientific layers (16.8 GB), record tables of discovery,
ledgers, identity, requests, admission, processing (about 4.3 GB), review and qualification evidence and working folders (about
3.7 GB). `C:` and `D:` are two physical disks of one workstation.

## Decision

1. **Everything in the workspace is taken except what is protected elsewhere or re-made by a proven path:** `packs/`,
   `csd/store/`, `cache/` (re-seeded from preserved manifests), `checks/verified-*.state` (a missing audit state runs the full
   audit), and files in the middle of being written. A new directory is therefore protected without a change.
2. **The layers are taken although they can be rebuilt**, because full recovery is not proven: the answers of old extractor
   versions were not re-derived, and the NLP annotation's byte identity between runs is not proven. Compressed, the cost is small.
   The CSD work index (`csd/index.sqlite`) is rebuilt in principle but no command does it: it is taken as a consistent SQLite
   snapshot, at most once a week.
3. **Format:** content-addressed, zstd-compressed chunks in segment files, one manifest per run (mostly only the changes). A run
   reads only files whose size or modification time changed; an append-only table costs its new tail; an interrupted run keeps
   its finished segments. Nothing in a target is rewritten or deleted.
4. **Targets:** `D:` (beside the other backup roots, `…\coprepan\state_backup`) on every run; the share
   (`<PRESERVATION>\state_backup`) as a file copy of that target, only when a CSD copy may go to the share (no weekend, not in the
   protection or quiet windows, not while CO.RA.PAN reports the share unfit), read back after writing, resumed by the next run.
5. **Verification:** every segment is re-read on each target when it is new and again after 90 days (as CPD-0072), every chunk
   against its digest. Restore is a command (`restore`, with a byte-for-byte comparison against the source for a proof).
6. **Schedule:** daily 13:30, caught up when the machine was off. A deferred or failed run holds nothing.

## Alternatives considered

- **Copy only what cannot be rebuilt.** Rejected for now: "can be rebuilt" is not proven for the largest class, and the
  compressed copy of it is a few GB.
- **A plain mirror of the directories.** Rejected: 644,000 small files make a share copy slow and fragile, and a mirror repeats
  a damaged or deleted source.
- **Extend the preservation backup.** Its objects are immutable and inventoried against the preservation root; appended tables
  and a work index are neither.

## Consequences

- Every run keeps what earlier runs stored; a target grows by the compressed new and changed content. Nothing prunes it; removing
  old runs would need its own decision.
- Losing the workstation with `D:` leaves the share copy, at most one weekday old (longer over a weekend).
- The share copy lies under the PRESERVATION root and is left out of that root's backup: it has its own copy on `D:`.
- Restoring the workspace means: this restore, the packs from preservation, the CSD store from its copies. A full restore takes
  hours: the proof of 27.12. needed 3 h 35 min for 571,628 files (26.5 GB, 0 differences) on the same workstation.

## Rollback

`install_state_backup_task.ps1 -Uninstall`, revert the commits. The two `state_backup` directories stay until someone removes
them; no other data refers to them.

## Not decided here

- Retention of old runs; a copy outside the university share and this workstation.
