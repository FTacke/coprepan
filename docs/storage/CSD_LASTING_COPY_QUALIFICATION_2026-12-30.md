# Qualification of the lasting CSD copy on real data (30.12.2026)

Result: **passed** in every step required by the order ([CPD-0089](../decisions/CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md)). Isolated folders on `D:`; the input was read from the existing
dated backup copies of 28.12. and 29.12.; no store, backup or share was written to. All figures are measured. Run 16:39 to 18:36, partly beside other test runs, so times are upper values.

| Step | Result |
|---|---|
| First copy killed in the middle | 3,498 files there; nothing reads as a verified copy |
| Next run completes it | the remaining 7,914 files copied (1.80 GB); 11,409 files, 3.35 GB; all 545 states verified, 0 failed; 1 h 5 min, 1 h 3 min of it the first verification |
| Run without a change | **0 files, 0 bytes**; comparison 2 s, confirmation 20 s |
| Supplement with the store of 29.12. | 2,219 files, **402 MB** (a dated copy writes 3.75 GB); copying 29 s, verification 18 min (127 new or changed states) |
| Compared with the dated full copy of 29.12. | **13,626 of 13,626 files byte for byte equal**, nothing more, nothing less |
| One byte changed, one file deleted, one file shortened | all three found by the re-reading and repaired from the source; copy equal again |
| Second medium, transfer stopped once | 1,562 files kept, no claim of protection |
| Second medium completed | 12,064 files; content verified on this copy; protection `FULL` |
| Second medium without a change | 0 files, 0 bytes, 2 s |
| Restored from the second medium | all 13,626 files byte for byte equal to the dated copy of 29.12.; the 8 required states verified on the restored copy |

## What this does not show

- **The second medium was a folder on the same disk.** Speed, windows and failures of the university share are covered by the tests and by the first productive transfer only.
- On the restored copy the 552 other working states were not verified one by one within the 10 minutes allowed; all their files are proven equal by digest.
- Damage was repaired while the source still held the right bytes. If both have lost them, the run reports a conflict and touches nothing (tested on synthetic stores); the bytes then come from the other medium by a person's act.

Script and raw figures: `corapan_workspace/work/backup_architecture_2026-12-30/impl/qualify.py`, `QUALIFICATION.json`.
