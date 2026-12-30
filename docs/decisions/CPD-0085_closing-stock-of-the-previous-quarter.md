# CPD-0085 — The previous quarter's stock is closed while its backlog drains

| Field | Value |
|---|---|
| Date | 2026-12-28 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | once merged |
| Decided by | the operator's order of 28.12.2026 to repair the audit findings on the quarter turn at once; the form is the agent's |
| Kind | addition of a derived output |
| Scope | `coprepan.scientific_stock` (`write_closing`), `coprepan.observatory_export` (`quarters`) |
| Does not change | the counting rule, the history of snapshots, what acquisition reads, any ledger row or release |
| Evidence | `tests/test_scientific_processing_3.py`, `tests/test_observatory_export.py`; finding CP28-08 of the cross-corpus audit of 28.12. |

## Context

The stock was computed only for the quarter of "now". A document fetched in December and processed in January entered no
2026-Q4 snapshot, and the observatory showed the last snapshot before midnight as the final figure of the quarter.

## Decision

1. After a processing run, the stock of the previous quarter is also computed and written to
   `scientific/stock/closing/<quarter>/`: while documents of that quarter are open, on change; once nothing is open, at most
   once a day (a later reprocessing still reaches it). Nothing is written for a quarter that had no snapshot.
2. It lies beside `history/`, not in it: the readers of the history take the newest file as the current quarter.
3. The observatory shows the closing snapshot of a past quarter in place of its last history snapshot, and calls the quarter
   `final` only when nothing of it is open.

## Alternatives considered

- Writing the closing snapshot into the history: its readers take the newest file as the current quarter.
- Computing past quarters only by hand: the figure shown as final would stay wrong until somebody remembers.

## Consequences

- Every processing run that works also computes a second stock while a quarter drains, and checks one small file afterwards.
  The cost of that computation in production is not measured.
- It follows only the quarter just before the current one. Reprocessing of older quarters does not rewrite them.
- A Q4 figure read before the backlog is drained is a figure in progress.

## Not decided here

Whether a release states a quarter's figure only from a drained closing snapshot.
