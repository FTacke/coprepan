# CPD-0048 — Scientific adoption of the BODY extraction in its qualified scope, typed populations, and targeted deferrals

| Field | Value |
|---|---|
| Date | 2026-12-04 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | **scientifically adopted** for the BODY default population of the 78 qualified outlets: `article_html/0.4.2` (with `body-templates/1`), `body-quality/2`, `text-types/2`, `content-quality/4` (CORE: exclusion qualified; inclusion with the known paywall bias, see CPD-0050). Title and subtitle usable as separate populations **with their stated quality**; subheading and caption typed units of the stock, **not** qualified populations. Scientific deferrals: live-ticker pages (by CORE `live_coverage`), `co_el_nuevo_siglo`, `cr_la_nacion` (source-hold register). **Not active:** automated production (the regular processing operation stays a separate decision) |
| Decided by | the operator's brief of 2026-12-04 ("Session_E – CO.PRE.PAN_v3: Wissenschaftliche Pipeline, NLP und Produktionsqualifikation", §3: "Der Operator akzeptiert die dokumentierte unabhängige Qualifikation des BODY-Extraktors … Adoptiere im wissenschaftlich qualifizierten Scope"); the scope and the deferral mechanism are the commissioned agent's |
| Kind | scientific method · adoption |
| Execution | `config/monitoring/source_holds.json` (two `scientific_deferral` entries); `src/coprepan/extraction_body.py` (`PREFERRED = ARTICLE_4_2`, unchanged), `content_quality.py` (`PREFERRED = RULESET_4`), `text_types.py`; `docs/STATUS.md` stage 6 and 7 |
| Builds on / amends / supersedes | builds on CPD-0043, CPD-0044, CPD-0045, CPD-0046 (the qualification); answers CPD-0043 *Not decided here* 1 and the qualification report's adoption question; changes no frozen evidence |
| Run report | [`2026-12-04 scientific pipeline and NLP`](../agent-runs/2026-12-04_coprepan-scientific-pipeline-nlp.md) |
| Evidence | [qualification result](../intake/validation/holdout_2026-11-28/qualification_result_2026-11-28.json), [breakdown](../intake/validation/holdout_2026-11-28/qualification_breakdown_2026-11-28.json), [qualification report](../agent-runs/2026-11-28_coprepan-qualification-close-and-production-readiness.md) §3–§4 |

## Context

The independent qualification of 2026-11-28 (CPD-0046; 156 primary cases, 78 outlets, frozen design, sealed agent reference with
a passed expert check) scored the candidate against the baseline. The operator accepts it and asks for the adoption in the
scientifically qualified scope, with targeted deferrals instead of a block.

## Decision

1. **Adopted, with the measurements and limits as they stand** (outlet-equal primary estimand, design-based 95 % intervals):
   BODY word recall **97.2 %** [94.7, 99.8], precision **97.0 %** [95.8, 98.2]; against the baseline `0.3.0` + `cq/3`: recall
   +2.4 points [−0.7, +5.5] (not significant), contamination share −1.6 points [−2.2, −1.0]; paired by case 60 better, 1 worse,
   95 identical. Limits, binding on every use:
   - 3,425 words the reference marks `unsure` were included by the candidate (about 4 % of the output) and counted neither
     way;
   - outlet and page-type weaknesses: live tickers (recall 59.6 %, 4 cases), sports with tables (1 case), galleries (precision
     78.3 %), paid teasers (recall 77.0 %); `co_el_nuevo_siglo` and `cr_la_nacion` (below);
   - the expert check passed its frozen gate (0 material errors in 20 random clear cases), but its 46 answers took 7.3 minutes;
     how deeply each case was read cannot be shown, and the 14 % bound (one-sided 95 %, 0 of 20) assumes full checks;
   - the claim is V1 (replicability on the qualified outlets); no claim for new outlets (V5 deferred).
2. **Text populations.** `body` without subheadings stays the default population. Title (recall 86.2 %, precision 88.1 %) and
   subtitle (84.2 %, 92.3 %) are usable as separate populations; a study on them reports these figures. Subheading (recall
   31.9 %) and caption (50.2 %) stay typed, annotated units of the stock and are **not** qualified populations: no study may
   treat them as complete. Unclear optional parts are excluded conservatively (`text-types/2`); credits are metadata and
   provenance; types are never mixed into one population by default (release §8.1.5). Optional-type detection is a development
   item; it does not block BODY.
3. **Deferrals (scientific processing holds).**
   - **Live tickers and update pages:** not CORE by `content-quality/4` (`live_coverage`: time-stamped updates, a live address or
     title, or a declared schema.org `LiveBlogPosting`). A live page that escapes these signals is a known residual.
   - **`co_el_nuevo_siglo`** (both cases fail: recall 69.6 %, precision 63.5 %) and **`cr_la_nacion`** (two of the eight CORE false
     accepts were its paid teasers; precision 84.2 %): held in the source-hold register (`coprepan-source-holds/v1`, kind
     `scientific_deferral`, from the start of the corpus, open).
   - **A finer limit is not possible on the existing evidence:** each outlet has two qualified cases, both failing; nothing
     independent shows a part (a section, a page type) of either outlet to be sound. No sub-population is released on argument.
   - **A scientific hold is not an acquisition or access hold:** the outlets' admissible raw pages may still be acquired and
     preserved under the acquisition policy; their stored pages, extraction and annotation are unchanged; the hold keeps them
     out of a release and of study populations (coordinated with Session_D, 2026-12-04). Lifting needs a repaired version with
     its regression and an independent requalification (CPD-0045 §5 workflow).
4. **Nothing earlier is rewritten:** the qualification, its reference, its predictions and the frozen design stay as they are.

## Alternatives considered

- **Block the whole extraction until every weakness is repaired** — rejected by the brief; the weaknesses are local and stated.
- **Adopt optional populations as complete** — rejected: subheading and caption recall are far too low.
- **Hold only the failing page types of the two outlets** — no independent evidence locates the failure inside either outlet.
- **A new hold register for scientific deferrals** — rejected: the source-hold register already has exactly this meaning (held
  from a release, a label, never a deletion; CPD-0045); a second register would be a second source of the same fact.

## Not decided here (the operator's decision)

- the regular automated processing operation (activation; STATUS stays `INACTIVE` for every stage);
- `content-quality/5` (CPD-0050) and its requalification on the protected reserve;
- lifting a deferral.
