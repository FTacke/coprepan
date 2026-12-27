# CPD-0079 — The CSD backup is verified incrementally and resumably; the working-state plan keeps every dependency

| Field | Value |
|---|---|
| Date | 2026-12-27 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | once its branch is merged; nothing is activated before |
| Decided by | the operator's order of 27.12.2026: the daily CSD backup check must not leave backups permanently unverified, incremental and resumable checks preferred; retention of older working states examined with release dependencies, base states, scientific evidence and recovery kept, nothing irreversible without approval; no new permanent blockers or unnecessary hard limits. **The 30 days, and that a carried state counts towards `verification_complete`, are choices of this record that the operator has not confirmed; merging is that confirmation** (confirmed, see the amendment below) |
| Kind | change of a verification scope · change of the backup record · correction of the working-state plan |
| Scope | `src/coprepan/csd/backup.py`, `backup_verify.py` (new), `lifecycle.py`; the readers of the record (`preserve.check_source`, `retention.state_proof`, `protection`); `csd_press.py backup --reverify-days` |
| Builds on / amends / supersedes | amends the BACKUP record of the repair of 2026-12-22 (every state of every copy verified within a time budget) and, for the BACKUP copy only, the reading of CPD-0070 §1; reuses the due-date idea of CPD-0072 |
| Does not change | the contract bundle or its pins, the verification itself (`verify_state`), seals, evidence, any layer or release; the PRESERVATION copy's rules; the scheduled tasks and their times; no state or segment is moved or deleted; no retention rule is adopted |
| Evidence | `tests/test_csd_backup_verify.py`; the measurements below |

## Context

Every dated copy is a new physical copy, and every one of its frozen states was verified again. Measured on the record of 2026-12-26: 517 states, verification 3,935 s (release states 943 s, base 4 s, head 10 s, the other 509 states 2,978 s). The budget of
5,400 s counts from the start of the verification, release states included, so about 1,465 s were left. About 80 states are added per acquisition day, at 4 to 9 s each, rising with the corpus. Once the budget ran out, every new copy read
`verification_complete: false`, started again from nothing the next day, and retention could use none of them.

The working-state plan (`lifecycle`) kept a release and the two states its record names, one step back. It listed `base-1`, the start of the chain, as a candidate (task log of 2026-12-24).

## Decision

1. **What a dated copy gets.** On the copy itself: the release, base and head states (always); then states never verified, states whose verification inputs changed, states a run left out, states past the re-verification age, and a slice of the oldest
   current ones, all within the time budget. Every object any claimed state reads is hashed against its name on this copy.
2. **Carried states.** A state whose inputs are identical to those of a passing full verification on an earlier dated copy, not older than 30 days, is *carried*. Inputs: every file of the state, the catalogues of the segments it binds, the segment each part is
   now read from, the registry's retirement and withdrawal events, the verifier's version. A carried state is listed under `carried`, never under `verified`, gets no seal, and keeps the time of the verification it rests on.
3. **`verification_complete`** is true only when every frozen state of the copy is verified on it or carried.
4. **Resumable.** The record is written once the required states pass and updated as the run goes on. What a run leaves out, the next copy takes up first after the new and changed states; a second run on the same day continues the same copy (`RESUMED`), unless another
   run is still verifying it (`BLOCKED_ACTIVE`).
5. **Failures.** A state that fails, or an object that does not hash to its name, withdraws the record (`BACKUP_VERIFY_FAILED.json`), is logged, and nothing verified before is carried for that state.
6. **Readers of the record.** The preservation step accepts carried states (their manifest must match) and listed unverified states; before, an incomplete copy was refused as `SOURCE_NOT_INTACT`. The retention proof accepts a carried state and says so.
7. **The working-state plan** keeps, besides what it kept: every chain start, every declared restatement and the state it restates, every state a release record names. It names no candidate at all when a manifest cannot be read, a recorded release is missing or
   altered, or a release names a state the store does not hold.

*Amendment 2026-12-27 (operator's order of that day):* the operator accepted in principle "die inkrementelle Verifikation mit
maximal 30 Tage alten erfolgreichen Vollnachweisen und nachvollziehbarem carried-Status", on two conditions: unchanged states are
fully verified again at the latest after that time, and a missing or invalid proof never counts as verified. Checked against the
code: the age counts from the one full verification (never from a carry); a state past it is verified in the next run or listed as
not verified; a record that cannot be read, is not `ok`, or names no time or input digest is no basis. One gap was closed: the
retention proof (`retention.state_proof`) accepted a carried state from a complete copy however old the copy had become (no
later backup run); it now refuses a proof older than the record's limit at the time of asking.

## Alternatives considered

- **A larger or no time budget.** The cost is states times parts; the budget would be outgrown again, and the task has to end before the night window at 01:15.
- **Only resume the same copy.** Tomorrow's copy starts from nothing; with growth the backlog only moves.
- **Carried states without a full verification age.** Verified once, trusted for ever.
- **Writing seals for carried states.** A seal says this copy was verified; it was not.
- **Retiring old states to shorten the check.** Needs its own recorded decision; this record does not take it.

## What it means in numbers

Measured on 2026-12-27, read-only on the working store: 672,910 catalogued parts; reading catalogues and the location index 5 s, a state's input digest below 0.01 s on a warm cache, peak 447 MB.

**Derived, not observed:** a day with about 80 new states needs about 30 minutes instead of about 66 (release, base and head states 16 min, new states 11 min, the slice of about 21 old states 2 min). At today's cost per state the budget carries roughly 11,000 states;
the cost per state grows with the corpus, and at three times today's parts the figure is about 2,500. That is the point at which state retention or a faster structural pass is needed. Copies stay full copies: copy time and disk are unchanged.

## Validation debt and how to read it

No production run of this code has happened. The first run after the merge finds no record with input digests and verifies every state again, newest first, as before; what does not fit is taken up the next day. Owed: the first two production records
(`verification.planned`, `verification_complete`, run time, memory), one preservation run from a record with carried states, and the first re-verification after 30 days.

## Not decided here

Which working states are retired, when, and whether anything is ever deleted. The verification of historical states on the PRESERVATION copy (CPD-0070 §6). Whether states that a study or a report cites are pinned: none is pinned today.
