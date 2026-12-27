# 2026-12-27 — CO.PRE.PAN: the operational points left after release 3 (Session D)

```text
Status:              PARTIAL
run_started_at:      2026-12-27T01:00:00+01:00 (order received, about)
run_ended_at:        2026-12-27T06:30:00+01:00 (about)
timezone:            Europe/Berlin
Kind:                implementation + installation of two tasks + internal distribution + documentation
EXTERNAL_API_USAGE = NONE. No acquisition, no publisher request, no paid provider, no HPC job.
```

Order: the operator's brief of 2026-12-27, seven points. `PARTIAL`: three things lie after this run — the first copy of the new
backup and of release 3 to the share (weekend), the first run of the fixity plan (28 December), and a productive intake with the
incremental closing check (no intake is authorised).

## 1. Results per point of the order

| point | result |
|---|---|
| 1. data only on `C:` | backed up to `D:` with a restore proof; share copy due 28.12. ([CPD-0078](../decisions/CPD-0078_backup-of-the-workstation-only-state.md)); section 2 |
| 2. release 3 | `D:` copy verified; share copy due 28.12.; offered for internal research, imported by Studies; section 3 |
| 3. weekly complete check | installed and qualified; section 4 |
| 4. CSD verification | incremental and resumable, merged; first production run 27.12. 22:20 ([CPD-0079](../decisions/CPD-0079_csd-backup-incremental-verification-and-state-plan-dependencies.md)); section 5 |
| 5. older working states | plan corrected; nothing moved or deleted; section 6 |
| 6. fixity 28.12., first productive intake | **open**: the check is scheduled in this session for 28.12. 16:07; no intake has run |
| 7. diversification wave | decision-ready, not armed; section 7 |

## 2. The workstation-only state

Measured, workspace on 27.12.: 35.9 GB, 643,955 files.

| class | size | second copy before | now |
|---|---|---|---|
| scientific layers (NLP 14.2, extraction 2.2, enrichment 0.5 GB) | 16.8 GB | none | taken: they can be rebuilt locally, but full recovery is not proven |
| record tables: discovery, ledgers, requests, identity, admission, processing | about 4.3 GB | none | taken |
| evidence and working folders: review, qualification, intake, checks, `work/` | about 3.9 GB | none | taken |
| CSD work index | 1.5 GB | none | snapshot, at most weekly (rebuild has no command) |
| packs | 5.4 GB | share and `D:` | left out: every fetch in the 12,360 packs is `RAW_PRESERVED`, except 231 failed fetches without a body |
| CSD store | 3.7 GB | `D:` and share | left out |
| manifest cache, audit states | 0.3 GB | — | left out: re-made by a tested path |
| files being written (`.tmp`, `.part`, SQLite journals) | — | — | left out |

First run: 571,628 files, 26.5 GB, **3.0 GB stored**, 0 errors, 4,696 s; all 12 segments re-read. Second run (the installed task,
started once by hand): 3 files read, 124 KB stored, 82 s; the share copy was deferred by the weekend rule, as intended.

**Restore proof:** the first run was restored in full into an empty folder on `D:` (27.12. 02:49–06:24, 3 h 35 min): 571,628
files, 26.5 GB, 0 failures; compared with the workspace, 571,621 equal, 7 changed there since the run, **0 different**. The
proof copy was removed afterwards.

The task `COPREPAN_StateBackup` runs daily at 13:30. The two copies are on two physical disks of one workstation until the share
copy exists.

## 3. Release `coprepan-csd-2026-12-26.001`

- **Copies:** the `D:` backup of 26.12. verified it (849 s). The share has no copy of it yet: no CSD copy goes to the share at a
  weekend; `COPREPAN_CSDPreserve` runs Monday 12:00. Not overridden.
- **Distribution:** offered 27.12. 01:30, scope `INTERNAL_RESEARCH`, `holding: PRESS`, four supplements (code book, limitations),
  one added limitation (no human validation of the rules of 25/26.12.). Archive 872,181,760 bytes, sha256
  `762c6f1731680406fd1cbe3f482795a03c1cadff10893b2a5883e23749c7822d`; package `1a95fac3170c`, verification `PASS`. Release 2's
  files were not touched.
- **Studies** (its report): import `PASS`, 48,064 documents, supplements intact; on its `main` (`ae6825a`). Noted by Studies: the
  release's CORE decisions come from `content-quality/5` and `/9`; the newer rule sets only removed documents.

## 4. Weekly complete check

`COPREPAN_WorkspaceIntegrity` installed (daily trigger 10:00, weekly slot Saturday, base Python). **One defect found before
installing:** the check of 26.12. began at 07:45, before that day's 10:00 slot, so the task would have repeated it the same
morning. A check started at most 24 hours before a slot now counts for it (CPD-0077, amendment). Qualification: the task run
once ended with result 0, wrote no line and no receipt; `status` reports `OK`, not due. Next due: 2027-01-02. The 80 tests of the
check pass with the interpreter the task uses.

## 5. CSD backup verification

The foreseen headroom was smaller than reported: the 5,400 s budget counts from the start, release tier included; on 26.12. about
1,465 s were left, roughly two acquisition days. Now: release, base and head states and whatever is new or changed are verified on
each copy; unchanged states rest on a full verification at most **30 days** old and are listed as `carried`; an unfinished
verification is continued; preservation accepts such a copy. **Two choices made by this run**, to change if unwanted: the 30
days, and that carried states count as complete. Derived, not observed: about 30 minutes instead of 66 from the second run. The
first run (27.12. 22:20) has no earlier fingerprints and verifies everything.

## 6. Older CSD working states

The plan listed `base-1`, a chain start, as removable. It now keeps chain starts, restatements and every state a release names,
and names no candidate when a release record cannot be read. Read-only on the real store: 517 states, 13 kept, **504 candidates,
969 MB** (252 older than 7 days: 212 MB). Nothing was moved or deleted; no retention rule is in force. States that a study or
report cites are not pinned: they would have to be named before a rule.

## 7. Diversification wave (not armed)

[Plan document](../intake/wave/next_wave_diversification_2026-12-26.md), validated again against registry, policy and the holds
derived on 27.12. Seven outlets, 72 h, at most 3,000 requests; expected about 276 documents and 121,000 words (estimate from
`in9b`); concentration falls 1 to 4 points, nothing for Mexico. **Full 72 hours inside the quarter only with a start by Monday
28.12., about midnight.**

## 8. Tests

| run | result |
|---|---|
| full suite, merged state `63df673`, base Python | 3,373 passed, 36 skipped, 1 failed: `test_relative_links_resolve`, the link to this report |
| CSD and pyarrow modules, same state, CSD interpreter | 385 passed |
| release gate, CSD branch (subagent) | 1,130 passed, 1 failed: a process-lock test of the preservation worker that this run did not change; it passed once and failed twice in three reruns there |

One subagent (Sonnet, high) built points 4 and 5; the diff was read here before the merge.

## 9. Coordination

HISTORIC: no exclusive window needed; kept sequential, below 8 GB, nothing to the share. Storage session: took the classes and
sizes into its capacity plan. Studies and CO.RA.PAN distribution: packing in turn.

## 10. Open, operator

1. **Arm the wave or not** — the full window closes Monday night.
2. A retention rule for working states, if wanted (and the cited states to pin first).
3. Whether 30 days and `carried` as complete are right (CPD-0079).
4. Human review of the rules of 25 and 26 December (unchanged).

## 11. What is not proven

No share copy of the workstation-only state yet; no production run of the new CSD verification; no restore from the share; no
productive incremental closing check; no fixity run with the plan seen.
