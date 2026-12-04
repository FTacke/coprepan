# CPD-0050 — CORE access repair: `content-quality/5` as a candidate, the interim rule, and its independent requalification design

| Field | Value |
|---|---|
| Date | 2026-12-04 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | `content-quality/5` with `access-features/1` **implemented as a candidate** beside `/4` (`PREFERRED` stays `/4`); the **interim rule** for every scientific use until `/5` is requalified: a page whose free access is not evident (`/5` `UNSURE` or `paid_teaser`) is given no positive CORE; the frozen requalification design. **Not done:** the requalification; the reserve stays closed |
| Decided by | the operator's brief of 2026-12-04, §4 (binding rules on paid articles, teasers, markup, unclear access, JavaScript pages, agency and AI texts; "konservative Übergangsregel"; development on development data only; the reserve opened only after the design's approval); rules and design are the commissioned agent's |
| Kind | scientific method · validation |
| Execution | `src/coprepan/content_quality.py` (`RULESET_5`, `access_features`, `access_decision`, `UNSURE`), `scripts/study_core_repair.py`; `tests/test_scientific_pipeline.py` |
| Builds on / amends / supersedes | builds on CPD-0038, CPD-0042 (`/4`), CPD-0046 (codebook §4.6, rule Q2; the qualification's error classes); `/4` unchanged |
| Run report | [`2026-12-04 scientific pipeline and NLP`](../agent-runs/2026-12-04_coprepan-scientific-pipeline-nlp.md) |
| Evidence | [development study](../intake/quality/core_repair_study_2026-12-04.json) (4,759 pages); [requalification design](../intake/validation/CORE_REQUALIFICATION_DESIGN_2026-12-04.md) and its [freeze record](../intake/validation/CORE_REQUALIFICATION_FREEZE_2026-12-04.json) |

## Context

The independent qualification measured 6.3 % false accepts among CORE accepts (8 of 127): 5 public teasers or truncated paid
articles, 1 press release, 1 service list, 1 gallery. `/4` has no access signal beside a wall text inside the BODY. Those classes
may motivate a repair; the holdout pages may not be used to build it.

## Decision

1. **`content-quality/5` = `/4` + the access rule Q2 + two page classes**, from `access-features/1` (the article's own schema.org
   `isAccessibleForFree` and `hasPart` statements; strict wall prompts in the visible page; the page's declared types):
   - declared not free **and** a visible wall or a BODY under 90 % of the stated body → `paid_teaser` (REJECT);
   - declared not free (including `hasPart` paywall markup) and no visible wall → `access_unclear` (**UNSURE**): markup alone
     proves no paywall, and a complete-looking text proves no free access — so neither admitted nor rejected as bad material.
     A BODY that came from the stated `articleBody` is what a free JavaScript page gives too: never a rejection by itself;
   - a visible wall prompt without any declaration → UNSURE;
   - a gallery or index page by its own declared type (and no article type), or a gallery address → REJECT;
   - unchanged: a subscription or registration advertisement, a section label "Premium", a prompt to comment, a donation appeal,
     a metered nudge naming no restriction of this article — restrict nothing; agency and AI-made texts stay admissible; a free
     JavaScript-rendered article is not excluded for that.
2. **Developed on the development population only** (4,759 pages): the first draft counted `hasPart` markup as a shown wall and
   used a wider prompt pattern; on the development pages it matched site chrome (menu labels, comment prompts) and markup set
   on every page of whole outlets — 852 changed decisions. It was revised before commit (recorded in the study). Final rule on
   the development population: of 4,075 `/4` accepts, 3,428 stay ACCEPT (84.1 %), 48 REJECT (47 paid teasers, 1 index page),
   599 UNSURE — concentrated in seven outlets that mark every page not free.
3. **Interim rule (in force for scientific use):** until `/5` is requalified, positive CORE is restricted wherever `/5` finds free
   access not evident: a document that `/5` makes UNSURE or REJECT is not used as positive CORE, even where `/4` accepts it.
   The deferral of `cr_la_nacion` (CPD-0048) stands independently.
4. **Not repaired here, and why:** press releases and service lists — whether such texts belong to the admissible journalistic
   genres is not this rule's to redefine (CORE is decided on the text and access, not on genre).
5. **Requalification:** frozen design on the protected reserve (154 documents, CPD-0046), the qualified agent workflow unchanged,
   a decision rule of corrections against harms with the UNSURE cost reported apart. The reserve is opened only on the
   operator's approval of that design.

## Alternatives considered

- **`isAccessibleForFree: false` → REJECT** — rejected by the brief (markup is no proof) and by the development data (whole outlets).
- **Accept on markup when the text looks complete** — rejected: the qualification's teasers looked complete where the extractor
  read the stated body; unclear access gives no positive CORE.
- **A per-outlet paywall list** — rejected: an outlet-level claim about access nobody has verified; outlets change their walls.
- **Re-scoring the spent holdout with `/5`** — rejected: its error classes motivated the rule; it is no independent check.

## Not decided here (the operator's decision)

- approval of the requalification design and so the opening of the reserve (or a new acquisition instead);
- whether the UNSURE cost of the interim rule (14.7 % of development accepts; three outlets with at least ten accepts lose all
  positive CORE) is accepted until then, or a targeted access verification is commissioned;
- adoption of `/5` after its requalification.
