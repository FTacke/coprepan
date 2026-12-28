# CPD-0082 — No follow-up wave after `in10`; the collection gap at the end of 2026-Q4 is accepted

| Field | Value |
|---|---|
| Date | 2026-12-28 |
| Status | `ACTIVE` |
| Decided by | the operator, 28.12.2026: "Keine Anschlusswelle nach in10. Die verbleibende Erhebungslücke Ende Dezember akzeptiere ich bewusst." |
| Kind | accepted supply limitation |
| Scope | acquisition between the end of `in10-20261227-72h` and the end of 2026-Q4 |
| Does not change | any rule, gate, plan, authorisation or released object |

## Context

`in10-20261227-72h` ends on 2026-12-30 11:44:47 (Europe/Berlin), and no intake is authorised after it. Under
`quarter-scope/1` an article of 2026-Q4 is not requested once the outlet's quarter has ended. Raised as CP28-09 by the
cross-corpus audit of 28.12.

## Decision

No follow-up wave is run for the remaining days of 2026-Q4. No later backfill is authorised by this record.

## Alternatives considered

- A short follow-up wave up to 31.12.: proposed to the operator and declined; it would also have postponed the merge.
- A later backfill: needs its own authorisation; not given.

## Consequences

- Articles published after the end of `in10` up to 31.12., and 2026-Q4 candidates known by then and not yet requested, are
  not collected.
- A statement about the coverage of 2026-Q4 names this gap: the last days of December are not covered by the authorised
  waves. How many articles are affected is unknown (`NOT_YET_MEASURABLE`).
- Acquisition for 2027-Q1 is prepared from 04.01.2027 and needs its own authorisation.

## Not decided here

Whether the gap is ever closed by a backfill.
