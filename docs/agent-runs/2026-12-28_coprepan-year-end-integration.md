# 2026-12-28 — CO.PRE.PAN: year-end integration, audit findings, backup rotation, preparation of 2027-Q1 (Session D)

```text
Status:              IN_PROGRESS
run_started_at:      2026-12-28T12:50:00+01:00 (order received, about; first clock reading of this order 12:54)
timezone:            Europe/Berlin
Kind:                implementation on a branch + operation (two scheduled tasks changed); merge, activation, reprocessing and qualification still to come
EXTERNAL_API_USAGE = NONE. No publisher request by this run; the wave in10 runs under its own authorisation.
```

Order, the operator's brief of 2026-12-28: no follow-up wave after `in10`, document the gap; after `in10` is finalised
integrate all prepared changes and the audit repairs, test fully, merge and push; then reprocess El Observador and run the
authorised source qualification for Mexico and Nicaragua; suspend the removal of older CSD backups and prepare a graduated
retention for decision; repair and validate the three further audit findings at once; prepare the 2027-Q1 collection from
04.01. (its release is separate); coordinate with the audit session.

## 1. State (14:30)

| item of the order | state |
|---|---|
| gap documented | done, on `main` (CPD-0082) |
| removal of older CSD backups suspended | done (both tasks changed, CPD-0083) |
| retention proposal | written, on `main`, nothing decided |
| three audit findings | repaired and tested **on the branch**, not active |
| integration of the prepared branches | done **on the branch** `int/year-end-2026-12`; merge and push of code still to come |
| merge, push, activation | after `in10` is finalised (2026-12-30 11:44) |
| El Observador reprocessing, qualification wave 1 | after the merge; qualification wave 1 prepared offline (section 5a) |
| 2027-Q1 collection | prepared offline (section 5b); release not given |

## 2. Done outside the branch

- **`main` (documents only):** CPD-0082 and CPD-0083, and `docs/storage/DECISION_PAPER_CSD_BACKUP_RETENTION_2026-12-28.md`.
  **The two records as published fail the repository contract test** (missing sections, a status line, rows in the
  architecture index). Repaired on the branch; `main` fails that test until the merge. The wave runs no tests.
- **Scheduled tasks:** `COPREPAN_CSDBackup` and `COPREPAN_CSDPreserve` from `--keep 7` to `--keep 100000`. The former
  definitions are under `<RUNTIME>/csd/status/task_backup_2026-12-28/`. No copy was touched. The share held two dated copies
  at the time, so the preservation run then active (old value) had nothing to remove.

## 3. The branch `int/year-end-2026-12`

Worktree `worktrees/coprepan/integration`, local, not pushed.

- **Merged:** `audit/cross-corpus-2026-12-28`, `sci/rules-validation-sample-2026-12-27`, `sci/source-qualification-2027q1`,
  `audit/cross-corpus-2026-12-28-q1`, and `main` up to the CPD records. Conflicts: the test list and the decision registry,
  both sides kept.
- **Found by the first full run of the merged state and repaired:** the rules review package took the adopted rule set
  (`content-quality/12` after the Q1 merge) where its frozen design is about `/11`.
- **The three findings** (CPD-0084, CPD-0085):
  - record files: review verdicts and profile tables no longer count as a code change for a running intake;
  - quarter turn: the previous quarter's stock is closed in `scientific/stock/closing/` while its backlog drains;
  - gate: a `--suite release_gate` run that skips a gate test for a missing CSD pin fails.
- **Also:** verdicts only by registered reviewers, a person's verdict not overridden by an agent's, atomic write (CPD-0084);
  a `robots.txt` request nobody answered is asked again after an hour and a file after a day; a poll nobody answered no
  longer counts as quiet; new plans leave out channels that name a period before their quarter (`derive_intake_plan.py
  --as-of`); the task installer states `--keep 100000`.
- **One regression of this run, found and repaired:** the first form of the robots change read the clock once more and made
  `test_intake_interleaved` fail under its stepping test clock.

## 4. Checks (measured 28.12.)

| run | state of the branch | result |
|---|---|---|
| full suite, 3 processes + CSD modules under the CSD interpreter | merged, before the repairs | 1 failure (the rules check) |
| the same | `6a6d093` | 9 failures (8 record form, 1 the regression above) |
| the same | `ba71210` | 3,840 passed, 37 skipped, 0 failed |
| the same | `9741cf3` (with wave 1 prepared) | **3,848 passed, 37 skipped, 0 failed** |
| the same with the clock at 2027-01-04 | `55121db` | 3,847 passed, 37 skipped, 1 failure of the simulation (below) |

The gate rule was tried both ways: collecting the gate under the shared interpreter ends with a failure, under the CSD
interpreter with success (1,133 tests against 998).

The clock run moves `datetime.now` and `date.today` in every test interpreter, not the system time. Its first form collided with
libraries that derive their own date classes (CSD modules crashed, one test failed); those parts were run again with the
libraries loaded first. The one remaining failure, `test_an_open_pack_that_is_being_written_is_not_opened`, sets a file time from
the moved clock while the code compares it with the system time (`integrity.py`, `time.time()`); on a really moved clock the two
agree. No dependence on the quarter was found in the tests; SQLite and system time were not moved.

## 5a. Qualification wave 1, prepared offline (commits 5496d24, 17caeeb)

Registration proposal for 23 new outlets with 27 channels (`config/registry_review/q1_mx_ni_proposal_2026-12-28.json`), draft of
the authorisation record and runbook (`docs/intake/wave/QUALIFICATION_WAVE1_*_2026-12-30.*`). Dry run of 22 outlets (without El
Informador, terms first): 26 channels, nothing refused, nothing written. Animal Político is left out: the other host rests on
third-party research only. Identity and imprint are established for **no** outlet; publisher and ownership are third-party claims.
Planned: step a, channels only, 132 transport requests; step b, articles, second record, at most 264 and 88 articles. Nothing was
registered, issued, armed or requested. Seven tests that pin registry counts now add what a registration record states; with no
record they check what they checked before (affected modules: 349 passed, 1 skipped, the subagent run).

## 5b. First collection window of 2027-Q1, prepared offline (commit 55121db)

Runbook and unsigned record template (`docs/intake/wave/Q1_2027_WINDOW1_*`). Dry run of the plan derivation into a scratch
directory (base `in8`, as of 04.01.): 75 outlets, 114 channels, valid against the holds of 27.12.; three held outlets dropped
(`cr_el_mundo`, `gt_lahora`, `uy_diario_cambio`). The start needs a fresh scientific stock of 2027-Q1, which the processing task
writes once the computer runs after 01.01. The budget in the template (72 hours, 40,000 requests, 20,000 in 24 hours) is a
proposal from earlier records. No plan is committed and nothing is authorised.

## 5. Open

- **Before the registration:** the operator says whether outlets are registered on third-party research, with identity checked
  from the preserved pages of the first qualification request (as on 2026-12-17), or identity first.
- **Q1 collection:** its release and budget (per window or for the quarter).
- **Reviewer register is empty:** no own-material verdict can be recorded until the operator names reviewers.
- **From the retention reading, code only, not tried:** a missing working-state directory would probably not be noticed by
  the backup verification (no comparison with the registry).
- **Audit session:** its test-selection gate branch is announced for 28./29.12.; integrated if tested by the merge,
  otherwise afterwards.
- **For the operator:** the seven questions of the retention proposal; the copies accumulate, and by the proposal's estimate
  D: would be full between April and July 2027.
- **Not proven:** nothing of the branch has run in production.

## 6. Next steps

1. Today and 29.12.: the follow-up checks of the wave report; take in the audit session's gate branch if it arrives tested.
2. 30.12. after 11:44: finalise `in10` and its closing check; merge `main` into the branch, full suite, merge into `main`,
   push; activate by `docs/extraction/VERSION_ACTIVATION_RUNBOOK.md`; reprocess the named documents.
3. 30.–31.12.: registrations and qualification wave 1 (Mexico, Nicaragua; at most 24 outlets, 432 requests, 192 articles).
