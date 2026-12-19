# Amendment 1 to the requalification design — frozen before any fresh page is annotated

Status: **FROZEN** with its commit. Written 2026-12-19 after the candidates were built and the L2 regression ran, and before the
fresh set was materialised, annotated or scored. Nothing of the fresh set (52 documents: 32 `cr_la_nacion`, 20
`co_el_nuevo_siglo`) has been opened beyond the aggregate statistics the design already declares.

## 1. The candidates, as committed

| part | baseline (what production runs) | candidate |
|---|---|---|
| BODY | `article_html/0.4.2`, `body-templates/1` | `article_html/0.4.3`, `body-templates/2` (commit `7f8241d`) |
| CORE | `content-quality/5` | `content-quality/7` (`src/coprepan/content_quality_7.py`; `metered_counts_as_free` **off**) |

`0.4.3` = `0.4.2` + (a) the repeated Drupal paragraph components of one `<article>` read whole + (b) the template table of
`0.4.2` extended by digests built from the stored non-fresh pages of the two outlets (the fresh pages were never read for it).
`/7` = `/5` + the page's own platform access class on `www.nacion.com` (three agreeing markers; `premium` and `register` rejected,
`metered` stays `UNSURE`, `free` is `/5`'s).

**Development history, declared.** The first version of rule (a) had no condition on the container's class and, on the L2
regression, changed 154 development pages of other outlets by adding page furniture; it was narrowed to Drupal paragraph
components (class token `paragraph--type--…` at or above the chosen container, below the `<article>`) and re-run: 4,716 of 4,759
development pages are byte-identical in BODY; the 43 that differ are all pages of the two outlets
(`L2_REGRESSION_2026-12-19.json`). This used development pages only. No fresh page entered any rule, template or threshold.

## 2. What annotators see

Instructions `agent-annotator/2` (frozen, unchanged), codebook `gold-body-codebook/2` with its point 4.6 as amended by
`GOLD_CODEBOOK_3.md`, the compact packet `agent-reference-packet/v2`. **One added deterministic header line**, only where the page
itself states a platform class (`cr_la_nacion`): `platform.access_class: <free|metered|premium|register>` with a neutral gloss
(how the publisher classes the article, not whether a reader was stopped). It is stored-page evidence of the same kind as
`stated.is_accessible_for_free`; no extractor or rule output enters an input. The annotators apply the codebook's access rule
themselves; the line does not tell them what to answer.

Annotator A: Sonnet, fresh context per case. Annotator B: a second fresh context per case at a different reasoning effort
(same model family — stated limitation; the reference is an agent reference, **not human gold**). Disagreements and doubts go
through the adjudication triggers of `scripts/agent_reference.py`; the adjudicator (Opus, blind to every rule output) decides
what the triggers route to it. The reference is written once, committed, and only then scored (`scripts/source_requalification.py
score` refuses otherwise).

## 3. Scoring (all on the fresh set; the result is counted, not weighted for the CORE strata — they are non-probability)

BODY, per outlet: word-weighted recall and precision of the BODY blocks against the reference's `body` words
(`gold_score.case_metrics`), the share of cases failing (recall < 0.90 or contamination > 10 % of included words). CORE, per
outlet and stratum: the machine decision (`/5` and `/7`, page-level; the corpus-level duplicate and template rules are not
applied and not claimed) against the reference's CORE answer, as a confusion table.

## 4. Lift criteria, as frozen in the design (L1–L4), with two precisions

* **L1** is evaluated on the candidate's BODY for each outlet: word-weighted recall ≥ 0.90 and precision ≥ 0.90, and at most 25 % of
  the cases failing.
* **L3** counts an `UNSURE` or `no` reference answer that the candidate CORE decision accepts as a false accept. A stratum whose
  reference answers are all `no` or `unsure` must yield no accept.
* A criterion that cannot be evaluated (a stratum without enough documents) is reported as not evaluated, never as passed.
* A hold stays when any of L1–L3 fails for its outlet. Whether a passing hold is also **closed** additionally depends on the
  production path (a repaired extractor that no production code reads would let the defect continue to flow): see the run report.

## 5. The one question that is not the machine's

Whether platform-`metered` pages count as freely accessible within the quota (`metered_counts_as_free`) is a reading of
CPD-0057 §2, not a measurement. The independent annotators' answers on the metered stratum are reported as evidence for it; the
switch stays off unless the operator turns it on.
