# Live access check, five outlets (CPD-0054)

Evidence: [`access_check_2026-12-07.json`](access_check_2026-12-07.json), produced by
[`scripts/access_check.py`](../../../scripts/access_check.py) from the plan
[`ac-2026-12-07_plan.json`](../../../config/access_checks/ac-2026-12-07_plan.json) under the authorisation
[`2026-12-07_authorization.json`](../../../config/access_checks/2026-12-07_authorization.json). One block on 2026-12-07, 30 planned
URLs of the development population, 274 transport requests (limit 300), 334.5 s, headless Chromium, a new browser profile per
outlet, robots.txt read for all five origins. No login, no subscription, nothing circumvented. Page copies and screenshots are
outside git. Counts and ratios only.

**Development evidence, nothing else.** It qualifies no rule set and changes neither `content-quality/5` nor its
requalification.

## What limited the check

The request budget of an outlet (56) ran out before all six URLs were loaded for four outlets: 16 of the 30 URLs were loaded,
13 were not requested for lack of budget, 1 answered HTTP 404. The first load of a site spent 21 to 55 requests, largely on
the scripts that could raise a wall, which were deliberately let through.

## Findings

`visible` is the share of the stored article body that the live page showed after waiting and scrolling; `delivered` the share
present anywhere in the live page.

| outlet | loaded | pages shown complete | pages withheld | finding |
|---|---|---|---|---|
| co_semana | 6 | 6 (5 declared not free, 1 declared free) | 0 | **the "not free" statement restricted nothing** on any loaded page |
| ar_perfil | 3 | 3 (all declared not free) | 0 | **site-wide statement** (all 73 development pages carry it) that restricted nothing on any loaded page |
| cr_la_nacion | 2 | 1 | 1 | **effective metered wall**: the first article complete, the second hidden by a script in the page (visible 0.03, delivered 1.0) |
| uy_ladiaria | 4 | 2 (1 declared not free, 1 declared free) | 2 | **effective, selective wall**: registration wall on one article, subscriber wall on another |
| es_el_mundo | 1 | 1 (declared not free) | 0 | **unresolved**: one page is not enough; it was complete |

Per outlet:

- **co_semana, ar_perfil.** The pre-set rule gives `declaration_not_a_restriction`. For co_semana the statement varies between
  articles on the development pages (69 not free, 9 free), so it is not mere site-wide markup; it still hid nothing.
- **cr_la_nacion.** Rule verdict `metered_or_mixed`. The server delivers the whole text and the page hides it; a stored copy of
  such a page looks complete although a reader past the meter does not see it. Meter settings are named in the page; how many
  free articles it allows was not measured.
- **uy_ladiaria.** Rule verdict `unresolved`. Article 4 asks for a free account to go on reading and the server delivers only
  the first part (0.26). Article 1, a magazine article, delivers none of the stored text (0.0004) and shows a block marked as
  exclusive content in its place. The pre-set rule classed it `unresolved`, because that wording was not in its list of wall
  phrases. Read from the saved page, it is walled. **The rule was not changed after the observation**; both readings are given.
- **es_el_mundo.** The one loaded article was complete. Whether the site meters later articles is open.

## What follows

1. **`content-quality/5` accepted none of the pages that turned out to be withheld.** All 30 planned pages are `UNSURE` under
   `/5` where they declared themselves not free, and `ACCEPT` only where they declared themselves free. The check found no
   false accept of `/5`; it found cost: pages held back that a reader sees in full.
2. **A new candidate, `content-quality/6`**
   ([`content_quality_6.py`](../../../src/coprepan/content_quality_6.py)): `/5`, except that on `www.semana.com` and
   `www.perfil.com` the statement alone no longer holds a page back. A shown wall or a short body still rejects. On the
   development pages ([`core_candidate_6_study_2026-12-07.json`](core_candidate_6_study_2026-12-07.json)) it moves 71 of 73
   ar_perfil pages and 62 of 78 co_semana pages from `UNSURE` to `ACCEPT` and changes nothing else. That is the size of the
   change, not a measure of its correctness.
3. **`/6` is not qualified and not adopted.** It rests on 8 loaded pages that declared themselves not free (5 + 3), one visit
   each. It was written after the `/5` reserve results were known, so those documents cannot test it; it needs its own
   independent test on unexposed documents.
4. **No rule was derived for cr_la_nacion, uy_ladiaria or es_el_mundo.** Their pages stay `UNSURE` under `/5` and `/6`.

## Open

- Whether an article that is readable only within a meter's free quota counts as freely readable is not settled by the codebook.
- A meter that closes after more articles than were loaded is not excluded for co_semana or ar_perfil.
- Publisher policy can change; the observation is dated 2026-12-07.
