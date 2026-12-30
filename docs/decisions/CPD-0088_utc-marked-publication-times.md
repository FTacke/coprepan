# CPD-0088 — A publication time marked as UTC is an instant of UTC, converted to the outlet's zone

| Field | Value |
|---|---|
| Date | 2026-12-30 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | once merged |
| Decided by | the operator's order of 30.12.2026, section 5 |
| Kind | confirmation of a rule; two written forms of it added |
| Scope | `coprepan.quarter.parse_date_statement` |
| Does not change | any stored date, release or ledger row; what was collected; the rule name `quarter-scope/1` |
| Evidence | `tests/test_quarter.py`; read-only simulation of 30.12.2026 (below) |

## Context

The operator confirmed: a publication time explicitly given as UTC is read as UTC and converted to the local zone of the outlet
for the scientific date. Local dates and times with an explicit offset are treated as before. Unknown time statements are not
reinterpreted.

CO.PRE.PAN already did this for `Z`, `+00:00` and the RFC 822 form `GMT`/`UTC` (CPD-0056). Two forms were not covered:

- a time followed by the word `UTC` or `GMT` in the ISO form (`2026-12-31 23:30:00 UTC`) was not read at all;
- the RFC 822 offset `-0000`, which is Universal Time from a system that states no local zone, was read as the outlet's wall clock.

## Decision

Both forms are read as instants of UTC. Every other rule stays: a time without any mark is the outlet's wall clock, a date
without a time is that day, a modification date and the time of retrieval are never a publication date, and the zone is the
outlet's own (two outlets of one country can fall into different quarters for one instant).

## Effect on the existing stock

Simulated on 30.12.2026, read-only: no statement in the processing ledger (415,368 stored statements of 69,162 rows with a date
record) or in the five discovery files is read differently. No existing date, quarter or release would change.

## Alternatives considered

- **Leave the two forms unread:** a stamp the publisher marks as UTC would be lost or dated by the wall clock.
- **A new rule version of the quarter scope:** nothing stored changes, so a new name would separate records that are read alike.

## Not covered

- A publisher who stamps local time as `Z` stays a publisher error: the mark is taken at its word. A stamp more than the zone
  span ahead of the retrieval is still caught (`publication-date/1`).
- Nine outlets of the registry have no time zone; all are `proposed`. For them a date is given only when every zone of the world
  agrees on the quarter.
- The same confirmation concerns CO.RA.PAN (`corpus_supply/dating.py`, `radio_ingest/rss_feed.py`); this repository does not
  change that code.

## Not decided here

Whether a release states which written form a publication instant had; the CO.RA.PAN part of the confirmation.
