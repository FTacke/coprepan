# One lasting CSD copy per medium, one working state a day (30.12.2026)

```text
run_started_at:      2026-12-30T16:26:00+01:00   (order received; first clock reading of the work: 16:38)
run_ended_at:        open
timezone:            Europe/Berlin
```

Status: PARTIAL
EXTERNAL_API_USAGE = NONE

Kind of run: implementation and technical qualification; production activation follows. PARTIAL does not claim that any task has been switched.
Order: project lead, 30.12.2026 (`corapan_workspace/work/operator_orders/2026-12-30_H_daily-state-and-incremental-backup.md`). Session "Cross-Corpus Audit" (CO.RA.PAN), agreed with
Coprepan_Session D. Decision: [CPD-0089](../decisions/CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md).

## Repository state

Built on an archive copy of `c711d82` outside the repository; applied to branch `ops/csd-lasting-copy-2026-12-30`, worktree `worktrees/coprepan/csd-lasting-copy`, created
17:03 from `main` 5d3ac48 with the project lead's explicit permission. 5d3ac48 is the arming commit of qualification wave 1, step b: `main` is merged in again
after Session D has disarmed, before the gate that counts.

## What changed

See the scope in CPD-0089. Nothing was moved, deleted or overwritten in a store, a backup or on the share. No scheduled task was changed.

## Checks

| Check | Result |
|---|---|
| new tests `tests/test_csd_lasting.py` | 37 passed |
| existing modules around backup, preservation, retention, cycle, export | 238 passed |
| trial gate of the branch, 17:32 | 1,824 passed, 2 failed: the form of the header of CPD-0089; corrected, module 195 passed |
| gate on the branch with `main` 76677a7, 18:40 | GREEN: 846 passed, 0 failed, 5 skipped (126 modules with an earlier PASS) |
| qualification on real data | passed: [figures](../storage/CSD_LASTING_COPY_QUALIFICATION_2026-12-30.md) |

## Open

1. Merge after "disarmed" and a green gate; gate in `main`; push.
2. Switch of the three tasks: cycle and backup after the backup of 30.12., 22:20, is confirmed; preserve after the partial transfer of 29.12. is finished.
3. First complete and verified lasting copy, first incremental run, first state of the evening, Observatory in operation.
4. List of the older dated copies for a separate release.

Recommended next run: the switch (steps 2 and 3).

## Worktree

`csd-lasting-copy`, open until the switch is proven.
