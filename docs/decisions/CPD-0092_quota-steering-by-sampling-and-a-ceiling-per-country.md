# CPD-0092 — Quota steering: sampling before fetching, and a ceiling per country and quarter

| Field | Value |
|---|---|
| Date | 2026-12-30 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | once merged, and only for a plan that carries a `quota` block; no plan in the repository has one |
| Decided by | the operator's order of 30./31.12.2026: target 2.5 million, ceiling 3 million qualified BODY words per country and quarter from 2027-Q1, steered over the whole quarter. The method below is the implementing session's, within that order |
| Kind | new mechanism · target and limit |
| Scope | `coprepan.quota`, `coprepan.quarter_selection`, `intake-controller/5` and `/6`, the plan block `quota`, the budget field `ceiling_body_words_per_country`, the scientific stock |
| Builds on / amends | builds on CPD-0056, CPD-0059, CPD-0060, CPD-0085, CPD-0090; **amends CPD-0080 point 10**: concentration ceilings per country are introduced for the total of a quarter, not as a minimum or a share of any outlet |
| Does not change | any request ceiling, pace, hold or gate; any authorisation; the behaviour of a plan without the block; 2026-Q4 (target 2.0 million, no ceiling); `exchange/v1` units; raw data |
| Evidence | `tests/test_quota.py`, `tests/test_quota_intake.py`; the design simulation of 2026-12-30 (scenario assumptions, not measured in operation) |

## Context

The unthrottled plan would gather about 138 million words in 2027-Q1 (estimated from one pre-Christmas week), very unevenly
between countries and outlets. The order sets 2.5 million per country as target and 3 million as a binding ceiling, and asks
that no country be used up early in the quarter.

## Decision

1. **A plan says so.** A `quota` block (`quota-sampling/1`: quarter, seed, outlet exponent, day cap, priors per outlet) together
   with `ceiling_body_words_per_country`. One without the other is refused, so that no stated ceiling is unenforced. The ceiling
   of a plan is at most 3,000,000 from 2027-Q1. Every derivation of a plan for a quarter with a ceiling adds the block, the
   target and the ceiling (`derive_intake_plan.apply_quota`, priors from the measured outlet figures), and a window under a
   quarter release is refused without them (`quarter_release.check_window`).
2. **Sample before fetching.** A listed candidate is asked if `u(candidate_id) < rate(outlet, UTC day first listed)`, `u` a
   fixed hash. The rate is the inclusion probability and is in the selection record with its day.
3. **Rates once a day**, written once to `<RUNTIME>/sampling/<quarter>/rates/<day>.json`, by whichever cycle needs them first:
   per country `min(missing / days left, 1.5 × even daily share)`, missing = target − (accepted − exact copies) − expected;
   between outlets `min(supply, k·√supply)`; a country whose supply is below the budget is taken whole. Without a current stock
   no rate exceeds the outlet's last one.
4. **Under a quota the steps by coverage level are off** (caps per cycle, backlog only for months behind, channels polled half as
   often). Polls are never held back for quota reasons.
5. **Ceiling, twice.** No article of a country is started once accepted and expected words reach the ceiling minus a reserve
   (30,000 words or a day's budget, the larger). The quarter's corpus is cut exactly by `quarter-selection/1`: documents in
   hash order until the next would pass the ceiling; the rest is labelled `quarter_ceiling`, never deleted.
6. **Stock:** the target follows the quarter (2.0 million to 2026-Q4, 2.5 million from 2027-Q1); from 2027-Q1 it states the
   ceiling; per country the words of later exact copies (`exact_copy_words`).

## What the sampling does not assume

The design assumed that a listed candidate which is not asked stays due all quarter. **This holds only with date evidence** — a
publication date, a date or month in the address, or a modification inside the quarter. A candidate known only from being newly
listed during an intake is classed `UNKNOWN` by a later intake (`quarter-scope/1`) and is never asked there
(`test_a_listed_article_that_was_not_asked_is_due_in_a_later_window_only_with_date_evidence`). Therefore:

- rates follow from accepted and fetched words only; queued or selected-but-not-asked articles are not counted as expected;
- a rate is never meant to be raised later for past days;
- under a quota such candidates go first among the date clarifications;
- the recorded rate is the inclusion probability of candidates that stayed askable. For an outlet whose listings carry no date
  evidence, what a window did not reach (clarification limit per cycle, pacing, ceiling, end of window) is lost, as before this
  decision. The share of such candidates per outlet is **unknown**.

## Alternatives considered

- **Caps per cycle that take the newest** (as at present): skews hours and sections.
- **Fixed quotas per outlet or window:** do not correct outages or wrong yields.
- **A new controller number:** the plan digest and the pinned commit already bind the behaviour.

## Consequences

- Where a country is sampled, raw frequencies per outlet and publication volumes are not comparable without weights (1 / rate).
- The ceiling on collection rests on an estimate; only the selection guarantees a number. The selection is not yet part of a
  release. *(Superseded 2026-12-31: it is —
  [CPD-0095](CPD-0095_the-quarter-ceiling-in-the-release-path.md).)*
- Priors of outlets without measurement are a flat guess and are replaced by measurement within days.
- Articles no poll saw, failed requests and the candidates named above are outside the sample frame.

## Not decided here

The content of any plan, release or authorisation; raising rates afterwards; allocation by publisher or owner; a limit for
outlets with almost no yield; how `quarter-selection/1` enters a release.

*(2026-12-31: the last point is settled by [CPD-0095](CPD-0095_the-quarter-ceiling-in-the-release-path.md).)*
