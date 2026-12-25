# CPD-0072 — The preservation backup's fixity rotation reads what the due dates require

| Field | Value |
|---|---|
| Date | 2026-12-25 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Decided by | the operator, in the order of 2026-12-25: adapt the checking capacity to the volume and its growth so that the full rotation is reachable under real operating conditions; about 770 instead of 300 objects per weekday as orientation; no rigid limits that keep a full check from ever happening |
| Kind | operating policy (`config/resource_policy.json` 2026-12-25.1) |
| Builds on / amends | CPD-0033 (incremental backup and its fixity slice), CPD-0035, CPD-0051, CPD-0068 |
| Does not change | which objects are copied, the FULL run, the rate limit, the run's time budget, the quiet windows and share holds, the CSD protection copies' own rotation (`csd/protection.py`) |

## Context

Each incremental run re-read at most 300 objects on both roots. On 2026-12-25 the primary held 49,393 objects (5.0 GiB); 42,493 of them had not been read again since the full run of 2026-11-13 and therefore all fall due on 2027-02-11, 90 days
after it. With 300 a run the cycle could not be met. The measured run of 2026-12-25 took 97 seconds of its 90-minute budget.

## Decision

1. **The plan of a run follows the due dates.** An object is due `fixity_cycle_max_days` after its last re-read. For every due date the objects due by then are spread over the weekday runs left until it, less `fixity_reserve_runs`; the largest such share
   is what this run reads, oldest first. Never less than the share of a full cycle (all objects over the runs of a cycle), so that a backlog once read does not come due together again. Overdue objects are due at once.
2. **The former numbers are a floor, not a ceiling.** `fixity_objects_per_run` (300, capped by `fixity_bytes_per_run`) is the least a run reads.
3. **`fixity_reserve_runs` = 5**: the calendar's `failure_missed_slots`, the number of missed weekday slots the policy already calls a failure.
4. **Equal times are ordered by digest**, not by path, so that a run has a fair mix of small and large objects.
5. **A time budget that ends inside the fixity slice ends the slice only.** Before, it voided the whole run: nothing claimed, no receipt, although every object was copied and verified. The run now reports `behind_plan`, and the next plan is larger. A stop by the
   pause file, a quiet window or the share gate voids the run as before.

## Alternatives considered

- **A higher fixed number (about 770).** Meets the cycle only once the backlog is read; with 34 runs left for 42,493 objects it would miss 2027-02-11, and it would have to be raised again with the stock.
- **All objects over the runs of one cycle, without due dates.** The same gap with the backlog.
- **A FULL run.** Re-reads everything at once; it stays the operator's explicit order (CPD-0033).

## Not decided here

The rotation of the CSD protection copies (`csd/protection.py`, a time budget per copy) is unchanged. So is the run's time budget of `max_minutes`.

## What it means in numbers

Simulated on the real journal of 2026-12-25 with no new objects: 1,466 objects a run until the backlog is read in February, then 838; no object older than 83 days at its re-read; at most 208 MiB a run. The estimate of about 770 is the steady value without the
backlog and without the reserve. These are computed figures, not an observed production run.

## Validation debt and how to read it

Every run record carries `run.fixity.plan`, `checked` and `behind_plan`. The debt ends with a weekday run that reads its plan; the cycle itself is shown only after 2027-02-11 (`oldest_verification_age_days` below 90).
