# CPD-0059 — Adaptive quarterly intake (`intake-controller/5`) and processing in parallel (`exchange/v1`)

| Field | Value |
|---|---|
| Date | 2026-12-10 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | `intake-controller/5`, `adaptive-allocation/1` and `exchange/v1`, for the one authorised 72-hour wave `in5-20261214-72h`. **Debt:** offline tests and an offline simulation only until that wave has run; no permanent acquisition is activated by this decision. |
| Decided by | the operator's brief of 2026-12-10 ("Session_D – CO.PRE.PAN_v3: Adaptive Quartalserhebung und 72-Stunden-Produktionsqualifikation"): the target of 2,000,000 qualified BODY words per country and calendar quarter, balance between countries, newspapers and months, maximum sensible performance while need exists, no hourly quota without a protective function, the protective limits kept per 24 hours, parallel processing in batches. The allocation rules, their constants, the pacing, the fallback and the interface are the commissioned agents' (Session_D acquisition, Session_E processing) |
| Kind | acquisition method · operations · interface |
| Execution | `src/coprepan/adaptive.py`, `src/coprepan/intake_adaptive.py`, `src/coprepan/exchange.py`, `src/coprepan/intake.py`; `tests/test_adaptive_allocation.py`, `tests/test_adaptive_intake.py`, `tests/test_exchange.py` |
| Builds on / amends | amends CPD-0056 (`intake-controller/4`) for new plans; `/2`–`/4` plans run unchanged. Amends CPD-0057: processing may read an intake that is still running, through its published units |
| Evidence | [plan](../../config/intake/plans/in5-20261214-72h.json), [offline comparison](../intake/wave/in5_ALLOCATION_SIMULATION_2026-12-10.json) |

## Context

The 24-hour wave `in4-20261208-24h` (CPD-0056) used its 8,000 requests about eight hours early on what was listed at its
start, left 24,460 articles of the quarter unasked, and gave Mexico 16 items. Four defects were found in the run. The
operator then asked for a collection steered by what the corpus holds scientifically, for 72 hours, with processing running
beside it.

## Decision

1. **Aim.** 2,000,000 qualified BODY words per country and calendar quarter, as scientific processing counts them. A steering
   value: it lowers a country's priority, it never forbids a publication.
2. **Coverage** of a country is its qualified words (the stock processing publishes) plus the words expected from documents
   fetched and not yet processed, kept apart. Where the stock states no yield, 380 words per document are expected (measured:
   106,583 tokens from 280 processed documents of the wave, 2026-12-09).
3. **Order.** (a) What was published since the intake started, before anything older. (b) Then the quarter's backlog, and at
   most a tenth of those picks for date clarification. Within each: the outlet that can be asked now whose country is furthest
   behind; within a country the outlet with the fewest words; in the backlog the publication month furthest behind its share
   of the quarter. What a country cannot use goes to the others.
4. **Near and above the target.** From 100 % at most 5 new and 5 backlog articles per outlet and cycle, backlog only for
   months that are behind; from 115 % at most 2 new articles per outlet and cycle, no backlog, polls half as often.
5. **Limits over any 24 hours:** 20,000 transport requests in all; per outlet 900 transport and 720 item requests; per origin
   1,000 and 800. Rolling, rebuilt at every start from the fetch records of **every** run of the workspace, so neither
   midnight, a restart nor a second authorisation adds allowance. 60,000 requests for the whole wave. One request at a time,
   10 seconds per origin or the longer crawl delay, robots rules, access holds and retry rules as before.
6. **No hourly quota per newspaper.** `in4`'s 30 per outlet and hour protected nothing that the interval per origin does not
   (no 429 in the whole evidence, one 503). The plan states 360, which is what the interval permits.
7. **Pacing the backlog.** A backlog request is made only while the requests of the last hour are below 95 % of the daily
   budget's even rate (791), and two of them are at least half that rate's interval apart. Polls and new articles are never
   held back by it. An outlet's backlog stops short of its daily item limit by a reserve for new articles (at least 60, or
   1.5 times what it published new in 24 hours).
8. **Without a usable stock** (missing, older than 12 hours, invalid) the backlog runs at 50 % (old) or 25 % (missing,
   invalid) of that rate, shared by what is known; each change is logged as an escalation. A start requires a fresh stock.
9. **Parallel processing (`exchange/v1`).** After each cycle the run is published once, as a write-once unit, only when
   every 2xx item answer is `RAW_PRESERVED` (promoted and re-read on the preservation root). Processing reads units and the
   sealed packs they name, nothing a running intake is still writing; it publishes the stock as write-once files. Neither
   side takes the other's lock, and neither changes a plan or an authorisation.
10. **Repairs of the four defects of `/4`:** the backlog of the start no longer counts as new, and no estimate of future new
    articles is needed (pacing replaces the reserve); every candidate not asked stays in the account; a rename refused by
    Windows is retried for about six seconds; and the finalization waits for a running backup and reads bodies from copies
    whose digests match the masters it re-hashes on the root, instead of reading every byte from the share twice.
11. **Channels.** The wave's plan is `in4`'s panel (77 newspapers, 20 countries) plus seven channels already registered for
    those newspapers, with publication dates, that `in4`'s readiness file did not contain (among them El Universal's news
    sitemap). No source is registered.
12. **The workspace check covers the acquisition's record only.** Processing's tables (`scientific/`), the working files of
    sessions (`work/`) and review packages (`review/`) are neither checked nor repaired by it: processing appends while the
    intake runs, and a repair would cut a row of another writer. Found before the start: one working file with Windows line
    endings made the whole workspace `DAMAGED`, which would have refused the start.

## Alternatives considered

- **A fixed quota per country.** Wastes budget where a country has nothing to give and caps countries that are behind.
- **Rounds over the newspapers with weights.** Favours countries with many newspapers; the offline comparison shows the
  spread between countries stays more than twice as large after 5,000 documents.
- **Calendar-day budgets.** A burst before and after midnight doubles the load on a publisher.
- **Processing reading the running workspace directly.** Would read files being appended to; refused.
- **Updating the plan during the wave** with new priorities. A frozen authorisation covers a frozen plan; the stock is
  runtime data, the rules that read it are in the pinned code.

## Not decided here

Permanent acquisition; whether 20,000 requests a day suffice for it (the wave is to measure that); a target below the level
of a country (per newspaper or month); new sources for countries whose newspapers cannot give enough; the date rules the
offline analysis found worth testing (month-only URL paths, one non-standard feed date format) -- not built.
