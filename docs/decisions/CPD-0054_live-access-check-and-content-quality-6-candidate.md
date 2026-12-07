# CPD-0054 — The live access check of five outlets, and the candidate `content-quality/6`

| Field | Value |
|---|---|
| Date | 2026-12-07 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | the findings of the one authorised access check, as development evidence; `content-quality/6` exists as a candidate. **Debt / not done:** `/6` is not qualified, not adopted and used nowhere; 14 of 30 planned pages were not loaded; es_el_mundo is unresolved; meters that close later are not excluded |
| Decided by | the operator's brief of 2026-12-07 (Session_E, §6), which authorised the check within stated limits and asked for a new versioned candidate where the evidence justifies one; the candidate's rule is the commissioned agent's |
| Kind | validation · scientific method (candidate only) |
| Execution | `scripts/access_check.py`, `src/coprepan/content_quality_6.py`, `scripts/study_core_candidate_6.py`; `tests/test_access_check.py`, `tests/test_content_quality_6.py` |
| Builds on / amends | follows the paywall diagnosis of CPD-0052, which could not decide these five outlets from stored pages; leaves `content-quality/5` (CPD-0050) byte-identical |
| Run report | [`2026-12-07 autonomous control, qualification and access check`](../agent-runs/2026-12-07_coprepan-autonomous-control-and-access-check.md) |
| Evidence | [findings](../intake/quality/access_check_2026-12-07.md), [per page](../intake/quality/access_check_2026-12-07.json); [authorisation](../../config/access_checks/2026-12-07_authorization.json), [plan](../../config/access_checks/ac-2026-12-07_plan.json); [what `/6` changes](../intake/quality/core_candidate_6_study_2026-12-07.json) |

## Context

The stored HTML of five outlets states "not free" while the article text is in the page; whether a reader sees it cannot be
read from a stored page. The operator authorised one bounded live check: five named outlets, at most 30 article page loads and
300 transport requests, one block of at most 30 minutes, no login, no subscription, nothing circumvented.

## Decision

1. **The check was run once** (274 requests, 334.5 s) under `DACA-2026-12-07-1`; the switch `external_acquisition` was enabled
   for it and disabled again. The authorisation is consumed.
2. **Findings** (detail in the evidence): co_semana and ar_perfil — the statement restricted nothing on the loaded pages;
   cr_la_nacion — an effective metered wall that hides delivered text; uy_ladiaria — an effective, selective wall; es_el_mundo —
   unresolved. One uy_ladiaria page is walled on inspection although the rule set before the run classed it `unresolved`; the
   rule was not changed.
3. **`content-quality/6`, a development candidate:** `/5`, except that on `www.semana.com` and `www.perfil.com` the statement
   alone no longer makes a page `UNSURE`. It is a separate module, in no default and in no processing path. On the development
   pages it moves 71 of 73 ar_perfil and 62 of 78 co_semana pages from `UNSURE` to `ACCEPT`.
4. **`/5` and its requalification are unaffected.** The interim rule of CPD-0050 stays.

## Alternatives considered

- **Disregard the statement on every outlet when the text is in the page** — rejected: cr_la_nacion delivers the whole text and
  hides it from the reader.
- **Add the uy_ladiaria wording to the wall phrases of `/5`** — rejected: `/5` is frozen, and `/5` already holds those pages back.
- **A rule for es_el_mundo from its one loaded page** — rejected: one page does not distinguish a free site from a meter.
- **Adopt `/6`** — rejected: eight observed pages are no qualification, and no unexposed documents were tested.

## Not decided here

- Whether an article readable within a meter's free quota counts as freely readable (codebook; needed before any rule can
  treat metered outlets differently).
- Which documents will test `/6` independently, and how a host's entry is re-checked when a publisher changes its policy.
- Any further access check: it needs a new authorisation.
