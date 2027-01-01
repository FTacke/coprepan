# CPD-0083 — The automatic removal of older CSD backup copies is suspended

> **2027-01-01:** superseded in its code by [CPD-0089](CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md), addendum: no code makes or
> removes a dated copy any more. The record stays as written; the dated directories that exist await a separate release.

| Field | Value |
|---|---|
| Date | 2026-12-28 |
| Status | `SUPERSEDED` |
| Decided by | the operator, 28.12.2026: suspend the automatic deletion of older CSD backups for now without affecting the backups themselves, and prepare a graduated retention strategy for decision |
| Kind | change of two scheduled tasks; provisional until a retention rule is adopted |
| Scope | `COPREPAN_CSDBackup` (copies on the second volume) and `COPREPAN_CSDPreserve` (copies on the share) |
| Does not change | the code, the times of the tasks, any existing copy, the verification of a copy, any release |

## Context

Both tasks ran with `--keep 7` and removed verified dated copies beyond the newest seven (retention as D7). The order of
27.12. says that no old CSD state or backup is deleted; on 28.12. 00:30 the seven copies then held on the second volume
were marked with `KEEP_BY_ORDER_2026-12-27.txt`, which keeps each of them back. Newer copies were not marked.

## Decision

Both tasks run with `--keep 100000` from 28.12.2026 (changed about 13:00). No copy is removed by rotation. The marker
files stay. The definitions before the change are saved as XML under
`<RUNTIME>/csd/status/task_backup_2026-12-28/`.

The preservation run that was active during the change (started 12:00) still carries `--keep 7`; the share held two dated
copies at that moment, so it had nothing to remove.

## Alternatives considered

- Marking every new copy with a keep file: has to be repeated after every run and fails silently when forgotten.
- Changing the code of the rotation: not possible while a wave holds `main`, and not needed for a suspension.

## Consequences

- The dated copies accumulate, each a full copy. Disk use grows with every run.
- `scripts/install_csd_tasks.ps1` still states `--keep 7` on `main`; **re-installing the tasks from `main` would restore
  the rotation.** The script's value follows with the integration after `in10`.

## Superseded in part (2026-12-30)

The retention rule adopted on 30.12.2026 is [CPD-0087](CPD-0087_csd-backup-retention-daily-and-weekly.md). It replaces this
suspension for `COPREPAN_CSDBackup` once its conditions are met; until then this record stands. `COPREPAN_CSDPreserve` stays at
`--keep 100000`.

That rule was itself suspended on the same day and never active. Its successor is
[CPD-0089](CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md): no further dated copies once the lasting copy is verified. The dated copies that exist stay; this record
keeps protecting them until a separate release.

## Not decided here

The retention rule that replaces the suspension: which copies are kept how long, and whether anything is ever removed.
