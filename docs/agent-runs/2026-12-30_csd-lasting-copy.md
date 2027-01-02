# One lasting CSD copy per medium, one working state a day (30.12.2026)

```text
run_started_at:      2026-12-30T16:26:00+01:00   (order received; first clock reading of the work: 16:38)
run_ended_at:        2027-01-01T16:00:00+01:00
timezone:            Europe/Berlin
```

Status: COMPLETE
EXTERNAL_API_USAGE = NONE

Kind of run: implementation, technical qualification and production switch. The three tasks are switched, the share is restore-proven, the first incremental transfer to it passed and the redundant dated copies are removed.
Order: project lead, 30.12.2026 (`corapan_workspace/work/operator_orders/2026-12-30_H_daily-state-and-incremental-backup.md`). Session "Cross-Corpus Audit" (CO.RA.PAN), agreed with
Coprepan_Session D. Decision: [CPD-0089](../decisions/CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md).

## Repository state

Built on an archive copy of `c711d82` outside the repository; applied to branch `ops/csd-lasting-copy-2026-12-30`, worktree `worktrees/coprepan/csd-lasting-copy`, created
17:03 from `main` 5d3ac48 with the project lead's explicit permission. 5d3ac48 is the arming commit of qualification wave 1, step b: `main` is merged in again
after Session D has disarmed, before the gate that counts.

## What changed

See the scope in CPD-0089. No dated copy was moved, deleted or overwritten in a store, a backup or on the share. The scheduled tasks were switched as listed below.

## Checks

| Check | Result |
|---|---|
| new tests `tests/test_csd_lasting.py` | 37 passed |
| existing modules around backup, preservation, retention, cycle, export | 238 passed |
| trial gate of the branch, 17:32 | 1,824 passed, 2 failed: the form of the header of CPD-0089; corrected, module 195 passed |
| gate on the branch with `main` 76677a7, 18:40 | GREEN: 846 passed, 0 failed, 5 skipped (126 modules with an earlier PASS) |
| qualification on real data | passed: [figures](../storage/CSD_LASTING_COPY_QUALIFICATION_2026-12-30.md) |

## Merge and switch

| When | What |
|---|---|
| 30.12. 23:32 | branch merged into `main` (f56417a) |
| 30.12. 23:56 | tasks `COPREPAN_CSDCycle` and `COPREPAN_CSDBackup` switched; earlier definitions kept |
| 31.12. 17:55 | task `COPREPAN_CSDPreserve` switched. The project lead authorised this on 31.12.: the partial transfer of 29.12. is not finished separately, provided the new procedure transfers and verifies everything in it that is worth keeping |

Before the switch of the share task: the lasting copy on D: contains the dated copies of 29.12. and 30.12. completely (0 missing, 0 different).

## Transfer to the share

| Run (31.12.) | Result |
|---|---|
| 17:55 to 18:04 | stopped, `SHARE_UNAVAILABLE`: the share held a file for a moment at its rename (WinError 32), 104 files transferred |
| 18:09 to 18:14 | stopped the same way, 228 files in total |
| 18:24 to 19:55 | `STOPPED_TIME_BUDGET` (90 min), no error: 5,782 files, 1.69 GB on the share, 8,166 files open |
| 19:59 to about 21:30 | `STOPPED_TIME_BUDGET`: 11,578 files, 2.07 GB on the share, 2,370 files open |
| 31.12. 21:31 to 01.01. about 00:36 | **`PRESERVED`**: 13,948 files, 3,903,907,368 bytes (the state of D: verified 30.12., 23:42); verification on the share PASS, no conflict, no damaged or missing file |

The first verification on the share took 2 h 7 min and has no time budget for the required states. It verified the 8 required states (releases, bases,
head; 1,594 objects sealed, 1,731 hashed on the share). The 559 historical working states are listed as not verified and claimed nowhere
(`verification_complete: false`), as the policy prescribes. The 16 files added by the 22:20 backup follow with the 12:00 run of 01.01.

The project lead's condition for not finishing the partial transfer of 29.12. is met by this: the lasting copy on D: contained the dated copy of 29.12.
completely, and the share now holds that lasting copy completely.

Repair of the two stops: a held file is moved again after a short wait, for at most about 19 s; a refusal that stays still stops the run.
Commit 0b7c1c5 (branch gate GREEN, 487 passed, 0 failed), merge 40a15e3 (gate in `main` GREEN, 215 passed, 0 failed), pushed.

The transfer runs at about one file a second, far below the 2 MB/s limit. An interrupted run keeps what it transferred; the next one carries on.

## First incremental run to D: (31.12., 22:20)

Passed: task result 0, `SUPPLEMENTED`, 16 new files (43.6 MB), 13,962 files / 3.94 GB held, no conflict, no damaged or missing file, verification ok at
22:27. Exactly one working state was made after 21:00 (21:12, `w-20261231T201201`). The Observatory export of 22:47 shows that backup. One cycle tick at
22:27 found the store locked by the backup; the next tick at 22:42 passed.

## Restore proof from the share (01.01., 01:02 to 04:14)

**Passed.** `copy-store` restored the share's lasting copy into an empty scratch directory and verified it there: 13,948 files, 3,903,907,368
bytes copied (2 h 25 min), then **all 567 states verified, none failed, none left out**: the 6 releases, the base, the head and the 559
historical working states that the share run itself does not verify (47 min; 1,648 objects hashed). So every state worth keeping can be restored
from the share. The restored scratch copy was removed afterwards; the result file is kept as
`coprepan_workspace/work/storage_consolidation_2027-01-01/restore_proof_share_result.json`.

## Full-copy code retired (order of the project lead, 01.01.)

Commit 18cc6c7: the dated `backup` and `preserve`, their thinning and retention options, `backup-retention` and `backup-coverage` are removed.
`copy-store` stays as the restore and relocation tool; old dated directories stay readable; the raw-data primary backup is untouched. A test
(`tests/test_csd_no_full_copies.py`) and a rule in `AGENTS.md` keep it so. Branch gate GREEN: 943 passed, 0 failed, 1 skipped.

## First incremental run to the share (01.01., 11:33 to 12:48)

Passed: `PRESERVED`, task result 0. 16 new files (43,630,140 bytes), 2 new working states; the share's lasting copy holds 13,962 files /
3,944,052,958 bytes; 816 files reread, no conflict, no damaged, missing or repaired file; file fixity PASS. This run verified the 8 required
states; 560 other states were not re-verified in it (`verification_complete: false`, as above; all states restored from the share were verified
in the restore proof of the same night).

## Older dated copies removed (release of the project lead, 01.01.)

The project lead authorised the removal after the first incremental run and a content check, keeping the newest verified dated copy of each medium.

| Medium | Removed | Payload proof before removal | Net freed | Kept as fallback |
|---|---|---|---|---|
| D: (`csd_backup`) | nine copies (17.12., 22. to 29.12.), 88,688 files, 27,365,977,944 bytes | every payload file in the D: lasting copy (digests of the fixity ledger) | **26,080,086,447 bytes** | 30.12. |
| share (`csd`) | 17.12., 23.12. and the unfinished `.staging-2026-12-29-6f0759fd`, 21,915 files, 7,263,383,172 bytes | content-addressed objects by name; 16,523 other files (3.32 GB) by SHA-256 against the share's lasting copy, none missing | **7,175,407,432 bytes** | 27.12. |

Together **33,255,493,879 bytes** net. "Net" is the removed size minus the evidence kept: each removed copy's records, seals, markers, manifest and
file list are in `<root>/lasting/retired_copies/<name>/` on the same medium. The free space of D: rose by 26.32 GB. The share reports the same
free space to the byte before and after (1,645,601,619,968 bytes), so the gain there is not visible from the drive figure (delayed accounting or
server snapshots; not verifiable from this machine).

Checked afterwards, read-only: D: lists the verified copies `lasting` and `2026-12-30`; the retention proof takes the lasting copy as its reference
(preserved); the Observatory protection logic rates all three releases `VERIFIED` on BACKUP and PRESERVATION; the cycle ticks after the removal on
D: report no attention.

Evidence: `coprepan_workspace/work/storage_consolidation_2027-01-01/` (`containment_proof.py`, `containment_D.json`, `containment_share.json`,
`content_check_share.json`, `remove_dated.py`, `removed_d.json`, `removed_share.json`, deletion lists).

## Open

1. The two fallback copies (D: 30.12., share 27.12.) stay, by the project lead's decision.
2. The gain on the share is not confirmed by the drive's free-space figure.

Recommended next run: none for this task.

## Worktree

`csd-lasting-copy`, closed after the merge of this record.
