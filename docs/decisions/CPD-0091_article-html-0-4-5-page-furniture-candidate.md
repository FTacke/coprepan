# CPD-0091 — `article_html/0.4.5`: page furniture out of the BODY (candidate; adoption open)

| Field | Value |
|---|---|
| Date | 2026-12-30 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| In force | as a candidate only, once merged. **Nothing is adopted**: `adoption.py` is unchanged and no document is processed differently |
| Decided by | building and measuring the candidate: the operator's order of 30.12.2026, section 6. **Adoption: not decided; it is the operator's** |
| Kind | extraction rule (candidate) · prepared change decision |
| Scope | `coprepan.extraction_widgets`, `config/extraction/body-templates_3.json`, `scripts/build_body_templates.py` |
| Builds on / amends / supersedes | builds on CPD-0041, CPD-0043 (`0.4.2`, `body-templates/1`), CPD-0066 (`body-templates/2`), CPD-0073 (`0.4.4`); supersedes nothing |
| Does not change | any adopted version, preserved byte, ledger row, layer or release; CORE; the processing scope |
| Run report | the report of the night run of 30./31.12.2026 (to be linked by the coordinating session) |
| Evidence | [regression on the stored pages](../intake/quality/extraction_045_regression_2026-12-30.json), `tests/test_extraction_widgets.py` |

## Context

The adopted extractor `article_html/0.4.2` knows the furniture of an outlet only as far as `body-templates/1` names it, and that
table was built on the pages of 2026-11. Measured on the 66,113 processed documents of 30.12.2026, blocks that an outlet prints
again and again still stand in the BODY: channel invitations, newsletter and "read also" blocks, bylines and editor initials,
donation and subscription notices, standing paragraphs of service pages. At `mx_pulso_diario_de_san_luis` the widget of a
machine summary (question, heading, disclaimer, credit) stood in the BODY of 4 of 5 sampled pages; no existing rule sees it.

## Decision

`article_html/0.4.5` is registered as a candidate. It is `0.4.4` (on a page without a reading gate the adopted `0.4.2`) with:

1. **`body-templates/3`**: `body-templates/2` plus blocks that one outlet prints in at least 5 unrelated articles **and** at least
   1 % of its articles. A text under 4 words that another outlet prints without being its template is left out. Text the CORE
   rule sets read as evidence about a page (wall, page frame, machine text, paid label, ticker time stamp) is never entered:
   without this exclusion a first build lifted the rejection of 137 pages (walls of `cl_la_tercera` and `uy_el_telegrafo`,
   tickers of `co_el_espectador`). The table holds digests, never texts.
2. **Machine-summary widget** (`body-select/2`): a block that declares itself an AI summary marks the direct child of the article
   container that holds it; that element is `module: ai_summary` when it is less than half of the container's text.
3. **Channel invitation** (`body-select/2`): a block of at most 40 words that links a WhatsApp channel or group or a Google News
   publication (`module_channel_promo`).

It only removes. No rule names an outlet. An agency note removed by the table stays in the record and is still read by
`agency-credit/3`.

## Change decision (prepared; needs the operator's approval)

| Field | Value |
|---|---|
| Proposed change | `adoption.EXTRACTOR = "article_html/0.4.5"` and the `co_el_espectador` entry of `EXTRACTOR_BY_OUTLET` removed (`0.4.5` holds `0.4.4`) |
| Affected stages and cohort | extraction of **new** documents; recommended before the first 2027-Q1 document is processed, so that the quarter has one BODY definition |
| Change class | rule correction |
| Cause | page furniture counted as press text |
| Analytic consequence without adoption | furniture stays in the BODY and in the word counts; frequencies of the repeated sentences are inflated; a few articles under 150 words of their own count as long enough |
| Cost | about 30 ms more extraction per document (measured: 57 against 30 ms on 300 pages); no external processing |
| Invalidated artefacts | none |
| Reusable artefacts | all |
| Reprocessing | **none proposed** (forward-only). Reprocessing the stock would be a separate decision with a named document list |
| Bridge validation | `scientific_processing.py reprocess --dry-run --expect <outlet>=article_html/0.4.5` on a named list; runbook `docs/extraction/VERSION_ACTIVATION_RUNBOOK.md` |
| Operator approval | **open** |

## Measured effect

Measured on 30.12.2026 against each outlet's adopted extractor, on the 66,113 processed documents (newest fetch per address;
listed holdout runs and open reservations left out), CORE `content-quality/12` page level, letter words of the BODY
([file](../intake/quality/extraction_045_regression_2026-12-30.json)):

| | |
|---|---|
| previously accepted documents | 48,490 |
| of them changed (BODY differs) | 4,541 (9.4 %), in 41 of 83 outlets |
| words removed from accepted documents | 55,509 of 24,365,250 (0.23 %); none added |
| accepted documents that would no longer be accepted | 42 (41 `too_short` without the furniture, 1 `paid_teaser`) |
| rejected or unsure documents that would newly pass | 0 |
| accepted documents losing more than 30 % of their words | 4 (event notes of `gt_prensa_libre`, one promotion-laden note of `co_el_espectador`) |
| removed by the table / by the channel link | 26,251 / 28,351 words (first 300 characters per block counted) |

Largest effects: `mx_el_universal` -26,608 words (3.3 %), `gt_prensa_libre` -7,048, `co_el_espectador` -5,194,
`ni_confidencial` -2,836 (donation notice in 163 of 272 documents).

On the 79 item pages of the two qualification runs of 30.12. (not in the processing ledger): `mx_pulso_diario_de_san_luis`
1,384 → 1,102 words on 5 pages (summary widget on 4, WhatsApp invitation on 5); no other of the 16 outlets changes.

Not reached: paragraphs that stand in service notes which count as one story (for example the weather and currency explainers
of `ar_clarin`) stay, as the unrelated-articles condition intends.

## Alternatives considered

- **Lexical deletion rules** ("Lea también", "Suscríbete"): rejected; wording is not evidence that a block is furniture.
- **Outlet-specific selectors:** rejected where repetition or a link target already shows it.
- **Templates without the share condition:** rejected; on a population of thousands of articles, five repetitions of a sentence
  are not rare enough.
- **Adopt at once:** rejected; an adoption is the operator's decision, and the removed blocks have had no independent review.

## Validation debt

- No human and no independent reviewer has judged the removed blocks. The agent that built the rule read the texts of the new
  templates once.
- The table was built from the same pages it was measured on; its effect on unseen articles of these outlets is not measured.
- An outlet that enters in 2027 has no template until the table is rebuilt (a new table version each time).
- The widget and link rules were seen on few outlets.

## Not decided here

Adoption; any reprocessing; rebuilding the table during the quarter; a rule for publication dates shown only in listings
(`uy_diario_cambio`); the publication date of republished articles (`mx_el_imparcial`, `es_la_vanguardia`).
