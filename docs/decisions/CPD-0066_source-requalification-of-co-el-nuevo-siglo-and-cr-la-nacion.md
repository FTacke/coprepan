# CPD-0066 — Targeted requalification of `co_el_nuevo_siglo` and `cr_la_nacion`: repair candidates, the holds stay

| Field | Value |
|---|---|
| Date | 2026-12-19 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | nothing in production changes. The development candidates `article_html/0.4.3` (`body-templates/2`) and `content-quality/7` exist, tested, in no default; the two scientific deferrals of CPD-0048 **stay**; the qualification-article import path is a proposal. **Debt / not done:** the two holds are not lifted (L3 of the frozen criteria is not met for either outlet); no candidate is adopted; no production path switches an extractor per outlet |
| Decided by | the operator's brief of 2026-12-19 (Session E, "Scientific Source Requalification & Intake Readiness", §2–§4), which lets holds close "on demonstrably successful requalification under the existing decision rules" and otherwise leaves them. The frozen criteria L1–L4 are this run's reading of those rules; they were fixed before any fresh page was opened |
| Kind | validation · rule candidates · hold decision |
| Execution | `src/coprepan/extraction_body.py` (`article_html/0.4.3`), `config/extraction/body-templates_2.json`, `src/coprepan/content_quality_7.py`, `scripts/source_requalification.py`, `src/coprepan/qualification_import.py`, `scripts/qualification_import.py` |
| Builds on / amends | CPD-0045 (agent references), CPD-0048 (the two deferrals), CPD-0057 (`/5`, the free-quota rule of §4.6), CPD-0058/CPD-0060 (`/6` not qualified) |
| Does not change | `article_html/0.4.2` and `content-quality/5` (adopted, byte-identical), `config/monitoring/source_holds.json`, any stock row, any ledger row, the stock, the CSD |
| Run report | [`2026-12-19 source requalification`](../agent-runs/2026-12-19_coprepan-source-requalification-and-intake-readiness.md) |
| Evidence | [`source_requalification_2026-12-19/`](../intake/validation/source_requalification_2026-12-19/) ([design](../intake/validation/source_requalification_2026-12-19/REQUALIFICATION_DESIGN.md), [amendment 1](../intake/validation/source_requalification_2026-12-19/REQUALIFICATION_DESIGN_AMENDMENT_1.md), [result](../intake/validation/source_requalification_2026-12-19/REQUALIFICATION_RESULT.md)); [yield causes](../intake/quality/source_yield_causes_2026-12-19.md); [import design](../intake/qualification_import_design_2026-12-19.md) |

## Context

CPD-0048 deferred two outlets: `co_el_nuevo_siglo` (BODY recall 69.6 %) and `cr_la_nacion` (two paid teasers accepted as CORE, BODY precision 84.2 %). All their stored
pages (1,375 of 1,375 ledger documents) are `HELD_SCIENTIFIC`. The causes were found on stored pages, not guessed: `co_el_nuevo_siglo` is a Drupal site whose article is a
sequence of repeated free-text *paragraph* components, each under its own parent, so the sibling rule of the container choice took one of them; `cr_la_nacion` is an Arc/Piano site
whose every page states its own access class (`free`, `metered`, `premium`, `register`) in three agreeing places, which the "not free" JSON-LD declaration of `/5` cannot tell apart,
and it prints recurring opinion-page boilerplate that no template covered.

## Decision

1. **`article_html/0.4.3`** (candidate, not adopted; `PREFERRED` stays `0.4.2`): reads the repeated Drupal paragraph components of one `<article>` whole and uses `body-templates/2`
   (`body-templates/1` plus the digests two outlets print in at least five unrelated articles, built from stored non-fresh pages only). Regression: 4,716 of 4,759 development pages
   identical, the 43 that differ are all of the two outlets.
2. **`content-quality/7`** (candidate, not adopted, in no default): `/5` plus the page's own platform access class on `www.nacion.com` (`premium` and `register` rejected, `metered` stays
   `UNSURE`, the free-quota switch **off**) and, derived afterwards from the fresh set and therefore not tested by it, the rule that a `/brandvoice/` address is paid content.
3. **Independent requalification** on 52 fresh documents against a sealed agent reference (two Sonnet annotators, blind Opus adjudication, committed before any prediction): L1 (BODY) and
   L2 (regression) are met for both outlets; **L3 (CORE) is not met for either** — 2 of 20 accepted `co_el_nuevo_siglo` pages and 5 of 10 accepted `free`-class `cr_la_nacion` pages are
   `no` in the reference. Under the frozen rule the **holds stay**; the result is reported as a measured negative on CORE and a measured positive on BODY.
4. **The metered quota question is answered by the evidence:** none of 12 metered pages was judged CORE by the independent annotators. The switch stays off; no operator decision is needed to keep it.
5. **Qualification articles into the working state:** a builder and a design (`qualification_import`) exist; **no unit is written and none can be admitted** until an authorisation record
   names the qualification runs for scientific processing (the `DOA-*` records cover requests only). Measured: 18 items deliverable now (`qa-1`, `qa-2`), 30 waiting for `qr-1`, 18 pending.

## Alternatives considered

- Closing both holds on the BODY result alone: refused here. The false accepts are not of the repaired path, but closing `cr_la_nacion` without the brand-content rule would admit 15 known
  sponsored pages, and a closure has no effect without a production path that applies `0.4.3` to the one outlet.
- A wider container rule (any repeated class): withdrawn after the regression showed 154 changed pages of other outlets.
- Counting `metered` as free: refused by the evidence above.

## Consequences

Nothing in the stock changes. The next acquisition should not plan on `cr_la_nacion`: its CORE yield is about 18 documents of 1,034 under any rule here. `co_el_nuevo_siglo` is, on BODY, ready.

## Not decided here (operator)

- Whether to lift `SH-2026-12-04-1` on the BODY evidence (L1, L2) with the two CORE false accepts treated as the ordinary `/5` error rate, **and** to build the per-outlet extractor switch
  the lift needs (the extractor is hard-coded in `adoption`, `scientific_processing`, `scientific_stock` and the CSD press, which re-extracts on its own).
- Whether to adopt `content-quality/7` as the CORE rule (it needs its own untouched test for the brand-content rule), which is what lifts `SH-2026-12-04-2`.
- The authorisation form for the qualification import (the design's open questions 1 and 3–6).
