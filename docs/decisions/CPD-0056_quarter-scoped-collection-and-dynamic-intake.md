# CPD-0056 — Collection of the current calendar quarter only, and the dynamic intake (`intake-controller/4`)

| Field | Value |
|---|---|
| Date | 2026-12-07 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | `quarter-scope/1` and `intake-controller/4`, used by the one authorised 24-hour wave `in4-20261208-24h` (`DIA-2026-12-07-2`). The wave ran on 2026-12-08/09 (report: yield, bottlenecks). **Debt / not done:** four defects found in the run are unfixed (new-article reserve, rate estimator, `state.json` replace retry, a count that understates what stayed due); the backlog and the date clarification tiers were not exercised. No permanent acquisition is activated. |
| Decided by | the operator's brief of 2026-12-07 ("Session_D – Erhebungsmaximierung, Quartalslogik und 24-Stunden-Intake"): the quarter rule, the priorities, the limits kept. Date classes, tiers, the budget arithmetic and the fallbacks are the commissioned agent's |
| Kind | acquisition method · operations |
| Execution | `src/coprepan/quarter.py`, `src/coprepan/quarter_intake.py`, `src/coprepan/intake.py` (`_quarter_cycle`); `tests/test_quarter.py`, `tests/test_quarter_intake.py` |
| Builds on / amends | amends CPD-0037 (`intake-controller/3`: static allowances and one backlog article per outlet and cycle) for new plans; `/2` and `/3` plans run unchanged |
| Run report | [`2026-12-07 24-hour intake wave`](../agent-runs/2026-12-07_coprepan-24h-intake-wave.md) |
| Evidence | [plan](../../config/intake/plans/in4-20261208-24h.json), [authorisation](../../config/intake/authorizations/2026-12-07_24h-wave-quarter.json) |

## Context

The wave prepared for 2026-12-08 asked each outlet for a small allowance estimated from earlier runs and one listed older article
per cycle. The operator decided on 2026-12-07: CO.PRE.PAN collects in principle only articles of the current calendar quarter, as
CO.RA.PAN does; new articles as completely as possible; remaining capacity for the quarter's articles not yet collected; every
protective limit unchanged.

## Decision

1. **The quarter** (`quarter-scope/1`) is the calendar quarter of the article's **original publication date as a calendar date in
   the outlet's time zone**, as the cross-corpus release rules read publication dates (`crosscorpus-release/v1` §7.2). A
   statement without an offset is the outlet's wall-clock time.
2. **Never used as publication date:** the date of the last change, a sitemap's `lastmod`, the retrieval or import date. A change
   date serves only as an upper bound: changed before the quarter began means published before it.
3. **Classes:** `CURRENT`, `EARLIER`, `FUTURE`, `UNKNOWN_PLAUSIBLE` (contradictory statements, a recent change, or a new listing
   by a feed or section page), `UNKNOWN`. A date in the URL path is the one fallback, recorded as its basis.
4. **Requests:** `EARLIER`, `FUTURE` and `UNKNOWN` are never requested. `UNKNOWN_PLAUSIBLE` is requested only within a bounded
   share, to let the page state its date. Whether a collected article counts in the scientific stock is decided from the page
   itself by the processing side.
5. **Priorities:** new articles first (published within 24 hours before the intake or later), then date clarification (at most a
   quarter of the rest, three per outlet and cycle), then the quarter's backlog, newest first; one article per outlet and turn.
6. **Capacity:** each cycle reserves the polls and the expected new articles of the cycles still to come (measured during the
   run); the rest is spread over them. Earlier per-outlet estimates are no longer caps.
7. **Queue:** what was not requested stays due; it is read from the discovery tables and the request log, not kept as a list. A
   candidate a limit would refuse is not handed out, so no refusal consumes it.
8. **Limits unchanged and enforced by the fetcher:** 8,000 transport requests, 900 per outlet and 1,000 per origin; item
   requests 720 per outlet, 800 per origin, 30 per outlet and hour; one request at a time; 10 seconds per origin and every crawl
   delay; holds, robots rules.
9. **Quarter turn:** the quarter is computed from the clock of each cycle. A closed quarter is not collected afterwards; nothing
   collected lawfully is removed for it; collecting an earlier period needs its own authorisation.
10. **Replacement:** `DIA-2026-12-07-1` and the plan `in3-20261208-24h` were never started and are removed; `DIA-2026-12-07-2`
    authorises the same one wave.

## Alternatives considered

- **Keep `/3` with larger allowances.** Rejected: static allowances leave capacity unused and cannot carry the quarter rule.
- **Take undated candidates as current when a channel lists them.** Rejected: archives and updated old pages would enter as new.
- **A stored work queue.** Rejected: the append-only evidence already says what was asked; a second state could disagree with it.
- **Drop offsets and use the stated clock time, as CO.RA.PAN's station dates do.** Not taken over: publisher feeds state UTC
  often enough that the outlet's local date needs the conversion.

## Not decided here

- Permanent or recurring acquisition: the operator's, after the wave's report.
- Collecting any earlier quarter: needs its own authorisation.
- Whether a collected article counts in the scientific stock, and its publication date there: the processing side (CPD-0057).
- A date parser for outlets whose discovery channels state no date: open; they are served only through date clarification.
- Whether CO.RA.PAN's and CO.PRE.PAN's day boundaries are to be harmonised in a joint release: the cross-corpus contract's.
