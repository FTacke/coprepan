# Extraction — component index

**Status: CONTRACT IMPLEMENTED; BASELINE EXTRACTOR AND THREE WRAPPED CANDIDATES, ALL `EXPERIMENTAL` — NOT
VALIDATED, NOT ADOPTED. EVALUATION INSTRUMENT BUILT; A PILOT REVIEW PACKAGE ON THIRTEEN REAL PAGES OF ONE OUTLET;
NO GOLD, NO RESULT.** The baseline has extracted the thirteen item pages of the first canary (2026-10-08) as an
exercise of the pipeline; that is not corpus text (the extractor is not `ACTIVE`). Governing decisions:
[CPD-0018](../decisions/CPD-0018_classical-extractor-candidates-of-the-first-comparison.md),
[CPD-0005](../decisions/CPD-0005_core-pipeline-contracts.md) §5–§6,
[CPD-0007](../decisions/CPD-0007_refetch-qualification-admission-labels-and-evaluation-instruments.md) §9–§10. Current state:
[`docs/STATUS.md`](../STATUS.md). Method for adopting an extractor:
[methodology](../methodology/TRANSFORMATION_AND_VALIDATION_PRINCIPLES.md).

Entry point for: the extraction record, typed blocks, metadata with basis, the baseline extractor,
storage of extractions and replay. Design background:
[`TARGET_ARCHITECTURE.md`](../architecture/TARGET_ARCHITECTURE.md) §7.

---

## 1. What exists

| Thing | Code | Test |
|---|---|---|
| Extraction record, digests, `Extractor` wrapper | `src/coprepan/extraction.py` | `tests/test_extraction.py` |
| Baseline extractor `baseline_html/0.1.0` (standard library HTML parser) | `src/coprepan/extraction.py` | same |
| Storage under a fingerprint; replay from the preservation root | `src/coprepan/core_pipeline.py`, `src/coprepan/layer_store.py` | `tests/test_core_pipeline.py` |
| Extractor lifecycle | `src/coprepan/extraction.py` | `tests/test_admission_eval.py` |
| Activating a new extractor or CORE version and reprocessing named documents ([runbook](VERSION_ACTIVATION_RUNBOOK.md)); nothing activated | `src/coprepan/pipeline_versions.py`, `scientific_processing.reprocess`, `csd/restate.py` | `tests/test_targeted_reprocessing.py` |
| Evaluation harness, metrics, review package | `src/coprepan/extraction_eval.py` | `tests/test_admission_eval.py` |
| Gold-sample design (no sample) | [`GOLD_SAMPLE_DESIGN.md`](GOLD_SAMPLE_DESIGN.md) | — |
| Extractor candidates for Phase 3 (a survey, and since 2026-10-08 the selection of the first comparison) | [`EXTRACTOR_CANDIDATES.md`](EXTRACTOR_CANDIDATES.md) | — |
| Wrappers of the three selected candidates (not adopted, not runtime dependencies; CPD-0018) | `src/coprepan/extractor_candidates.py` | `tests/test_extractor_candidates.py` |
| Review-package builder from preserved item fetches; the first, **pilot** package (§9) | `scripts/phase3_review_package.py`, `docs/extraction/phase3/` | same (blinding) |
| Review codebook, version 1 (draft) | [`REVIEW_CODEBOOK_v1.md`](REVIEW_CODEBOOK_v1.md) | — |
| *2026-11-15:* the candidate `article_html/0.1.0` (densest running-text container; CPD-0038) | `src/coprepan/extraction_article.py` | `tests/test_content_quality.py` |
| *2026-11-15:* schema **`coprepan-extraction/v2`** (block kind `subtitle` with a `basis`, block field `module: ai_summary`; digests as in v1) and the candidate **`article_html/0.2.0`** writing it; `Extractor.record_schema`, `extraction.record_problems` (CPD-0039) | `src/coprepan/extraction.py`, `src/coprepan/extraction_article.py` | `tests/test_phase3_metadata.py` |
| *2026-11-15, later:* the candidate **`article_html/0.3.0`** (`PREFERRED`, same schema): the title is the `h1` that is the stated headline -- never a logo, the site's name or a section label; otherwise no title block -- and bounded subtitle paths (no event fields, newsletter boxes, repeated texts, captions or far marked blocks); BODY identical to 0.2.0 on all 4,759 stored pages (CPD-0040) | `src/coprepan/extraction_article.py` | `tests/test_phase3_repair.py` |
| *2026-11-15, evening:* schema **`coprepan-extraction/v3`** (block field `selection`: rule, decision, reason) and the candidate **`article_html/0.4.0`** (`PREFERRED` until CPD-0042) writing it: the BODY selected block by block -- form controls never the article; page modules by markup, production notes, long verbatim repeats, outlet templates (pinned digest table `config/extraction/body-templates_1.json`), label headings and repeated labels out; the lead and stated-body paragraphs in; every decision recorded (CPD-0041); `body-quality/1` reports what is left | `src/coprepan/extraction_body.py`, `src/coprepan/body_quality.py` | `tests/test_body_quality.py` |
| *2026-11-16:* the candidate **`article_html/0.4.1`** (`PREFERRED` until CPD-0043, same schema) after the BODY control: no cut-off copy of a BODY block's beginning included (a paywall's hidden teaser), a teaser card inside the article no longer a list (the lead kept); BODY changed on 45 of 4,759 pages (21 copies out, 24 openings in), no layer changed; with `content-quality/4` and `body-quality/2` (CPD-0042) | `src/coprepan/extraction_body.py`, `src/coprepan/content_quality.py`, `src/coprepan/body_quality.py` | `tests/test_body_control_repairs.py` |
| *2026-11-16, later:* the candidate **`article_html/0.4.2`** (`PREFERRED`, same schema; parser revision 2): the stated articleBody read as text for the inclusion, text outside `<p>` includable when stated, a linked paragraph built as prose included (`linked_paragraph`), the lead past an opening caption; 53 pages, 107 blocks added, none removed, no layer changed; the end of BODY development; the local reviewer `body_review` for the validation (CPD-0043) | `src/coprepan/extraction_body.py`, `src/coprepan/body_review.py`, `scripts/body_review.py` | `tests/test_body_final_candidate.py`, `tests/test_body_review.py` |
| *2026-12-30:* the candidate **`article_html/0.4.5`** (CPD-0091, **not adopted**): `0.4.4` with the template table `body-templates/3` (built from the processed pages), a machine-summary widget known by its own declaration and channel invitations known by the target of their link (`body-select/2`); a newer table digest never takes a bare figure, a table cell or a label over its value; an AI review of the removed blocks is in [`extraction_045_block_review_2026-12-30.json`](../intake/quality/extraction_045_block_review_2026-12-30.json); effect on the stored pages in [`extraction_045_regression_2026-12-30.json`](../intake/quality/extraction_045_regression_2026-12-30.json) | `src/coprepan/extraction_widgets.py`, `scripts/build_body_templates.py` | `tests/test_extraction_widgets.py` |
| *2026-12-31:* the candidate **`article_html/0.4.6`** (**not adopted**, not activated): `0.4.5` with `body-select/3`, from five defects seen on the first pages of new outlets -- a `<footer>` is not exchanged for the article; the one declared article body wins over a list outside its `<article>`; the other text widgets of an Elementor document; reader exercises out (`module_quiz`); a linked lead set as a heading stays BODY. Pages with a reading gate keep `0.4.5`'s blocks. **Not repaired**, one site's habit each: a summary box marked only by site-specific class names, and a year review laid out by hand inside one widget. Against `0.4.5` on the stored pages: 24 of 66,113 processed documents change (6 outlets, none accepted); on 211 newer item pages 15 change (5 outlets, +4,622 / −1,457 words, 3 ACCEPT→REJECT as `too_short`). No person has reviewed the changes; rule 3 has been seen on one site; numbers, also against the adopted extractor, in [`extraction_046_regression_2026-12-31.json`](../intake/quality/extraction_046_regression_2026-12-31.json) | `src/coprepan/extraction_parts.py` | `tests/test_extraction_parts.py` |

## 2. Record (`coprepan-extraction/v1`; `/v2` adds the `subtitle` kind and the `module` field, CPD-0039)

| Field | Content |
|---|---|
| `extractor` | `name`, `version` |
| `input` | `body_sha256`, size, declared content type, charset and content coding |
| `outcome`, `reason` | `EXTRACTED` · `NOT_EXTRACTABLE` with `unsupported_content_type`, `content_type_unknown_and_not_html`, `empty_body`, `unsupported_content_encoding` or `undecodable_content_encoding` |
| `decoding` | `charset`, `basis` (`byte_order_mark`, `http_header`, `html_meta`, `default_utf8`, …), `replaced_characters` |
| `metadata` | per field `value`, `basis`, `candidates[]` — fields `title`, `author`, `publication_date`, `modification_date`, `section`, `language` |
| `blocks[]` | `index`, `kind`, `role`, `text` |
| `extracted_text_sha256` | over the canonical JSON of `[kind, role, text]` of all blocks — the digest a document version is identified by |
| `body_text_sha256` | over the BODY view — the digest the `duplicate_of` relation uses |

The record holds no timestamp, path or run id: the same input gives the same bytes. When and by
which run an extraction was stored is execution provenance in the layer-store manifest.

## 3. Structural parts

| Part | Where |
|---|---|
| TITLE | the block with role `title` (the first `h1`); candidates with basis in `metadata.title` |
| BODY | the blocks with role `body`; `body_text` joins them with a blank line. **The primary linguistic text surface.** |
| AUTHOR, PUBLICATION_DATE, SECTION | `metadata`, value as published plus basis |
| everything else | blocks with role `non_body` (navigation, header, footer, aside, figure, form, captions): kept, typed, outside the body view |

A role describes markup. It is not a register, a genre or a section, and no later stage may read
it as one.

## 4. The baseline extractor

What it does: decodes by BOM, HTTP charset, declared charset, UTF-8; takes the first of
`article`, `main`, `body` as the body container; types `p`, `li`, `blockquote`, `figcaption`,
`h1`–`h6` and text standing in no block element; reads JSON-LD, OpenGraph, `meta`, `title`,
`html lang`. Whitespace inside a block is collapsed to single spaces — the one change it makes to
a text.

What it deliberately does not do (each a measured legacy defect, [archaeology](../legacy/ARCHAEOLOGY.md)
§6): no paragraph dropped for its length or for a substring; no word split or joined; no date
parsed, converted or substituted; no default language; no "cleaned" title.

**What is not known about it:** how well it finds the article body on any real page. It has seen
four synthetic pages. Its container rule is the simplest possible and will be wrong on real
templates. It exists to exercise the contract. *Note 2026-10-22 (consistency audit): it has since run on the thirteen pages of
the first canary and on the about 3,700 real pages of the intakes (`docs/STATUS.md` §6, D1); still no gold and no quality
measurement. Read on synthetic probes by the audit: the first `article`/`main`/`body` anywhere on the page is the container and
the first `h1` anywhere the title. A teaser `article` before the story makes the site's logo heading the title and the story
itself `non_body`; on a page without `article`/`main`, menu items and a cookie banner become body blocks, with no diagnostic in
either case. Its whitespace collapsing (one
space for a run of white space, `<br>` a space) is part of the extractor contract, not a recorded normalisation operation.*

## 5. Rules

- Extraction reads only fetches of kind `item` that are `RAW_PRESERVED`, from the preservation root.
- The stored body keeps its HTTP content coding (CPD-0006 §1.2). Undoing `gzip` / `deflate` is the
  first recorded step of extraction; the coding is part of the fingerprint. The stored bytes are
  never changed, and a decoded body above 64 MiB is refused rather than expanded.
- One answer per fingerprint. A rerun is a no-op; a different answer is an error.
- A new extractor version is a new fingerprint and a new artefact; old artefacts stay valid for
  their version (forward-only). Re-extracting existing material under a new version for the
  corpus is a change decision, not a consequence of the new version existing.
- An extractor is adopted only after a comparison on a gold sample against the realistic baseline.

## 6. Open

| Item | Kind | Where |
|---|---|---|
| Gold sample stratified by outlet; preregistered comparison of extractor candidates; adoption | scientific, Phase 3 — **instrument and design delivered 2026-10-07** (§8); the sample, the codebook, the reviewers and the criterion are open | master plan §11; [`GOLD_SAMPLE_DESIGN.md`](GOLD_SAMPLE_DESIGN.md) §9 |
| Per-outlet rule sets and their versioning | technical, Phase 3 | target architecture §7 |
| Admission labels: content level (article / not article, access class, language from content, length, type) | scientific, Phase 3 — the **technical** label exists ([admission](../admission/INDEX.md)) | target architecture §3 |
| DOM anchors per block | technical, Phase 3 | target architecture §7 |
| Date parsing, time zone, date-basis ranking | scientific, Phase 3 | corpus supply §3 |
| Section mapping, register, genre, opinion | enrichment layers, not extraction | CPD-0005 §6 |

## 7. Milestones

- 2026-10-07 — extraction contract decided (CPD-0005), implemented with a baseline extractor,
  stored and replayed in the vertical canary on synthetic fixtures. Nothing validated.
- 2026-10-07 — extractor lifecycle, evaluation harness and review package decided (CPD-0007) and
  built; gold-sample design and candidate list written. Exercised on synthetic pages only. No
  gold, no comparison, nothing adopted.

## 8. Lifecycle and evaluation (CPD-0007 §9–§10)

**Lifecycle**: `EXPERIMENTAL` → `CANDIDATE` → `VALIDATED` → `ACTIVE` → `RETIRED`.
`baseline_html/0.1.0` is `EXPERIMENTAL`; `Extractor.require_active()` refuses anything that is not
`ACTIVE`. A step is a decision with evidence.

**Harness** (`extraction-eval/1`):

| Step | Function | Output |
|---|---|---|
| draw | `draw_sample(frame, strata, per_stratum, seed)` | cases, by hash order within strata |
| freeze | `sample_manifest(...)`, `verify_sample` | `coprepan-extraction-sample/v1` with `sample_sha256` |
| run | `evaluate(manifest, arms, body_of, references=None, catastrophic_retention_below=None)` | `coprepan-extraction-evaluation/v1`: per case and arm the state (`OK` · `EXTRACTOR_ERROR` · `NO_OUTPUT`), digests, pairwise disagreement, scores where a reference is `JUDGED`, a summary |
| review | `review_package(manifest, result, body_of, out_dir, blind_seed)` | one `coprepan-extraction-review-case/v1` per case, blinded; `blinding_key.json` apart |
| reference | `reference_from_decisions(review_dir)` | `coprepan-extraction-reference/v1` per decided case |

Arms are extractors or `PrecomputedArm`s. Each arm runs twice per case; two answers stop the run
(`NonDeterministicArm`). The body a case names must have the hash the manifest froze. A scored
evaluation needs `catastrophic_retention_below` stated: it has no default.

**Metrics** against a `JUDGED` reference: `text_retention` (share of reference tokens reproduced),
`boilerplate_inclusion` (share of the arm's tokens not in the reference), `body_boundary` (first
and last tokens agree), `title_correct`, per-field `metadata`, `catastrophic` (`no_output`,
`not_extracted`, `empty_body`, `body_mostly_lost`). **Diagnostics, not verdicts**: they are token
comparisons and cannot see whether a boundary is editorially right.

**What this is not**: a gold sample, a comparison, a result. The harness has seen synthetic pages
only, and its own numbers on them say nothing about any extractor on any real page.
- 2026-10-07 — the extraction record's place in the layer chain and what later layers rely on
  are fixed in [`PHASE3_SCIENTIFIC_ARCHITECTURE.md`](../architecture/PHASE3_SCIENTIFIC_ARCHITECTURE.md)
  (CPD-0008): blocks become the units of the analysis contract, the role decides the surface,
  BODY is the primary linguistic surface, the title a separate one. No change to the record.

## 9. Candidates and the pilot review package (2026-10-08, CPD-0018)

**Arms**: `baseline_html/0.1.0` and three wrappers — `trafilatura/2.3.1.w1`, `readability_lxml/0.9.w1`,
`justext/3.0.2.w1` — all `EXPERIMENTAL`. The tools are in the extra `phase3` and in an environment of their own; a
wrapper refuses any version but its pin. Every arm gets the same preserved bytes, the same decoding, no address.

**Builder**: `scripts/phase3_review_package.py` reads the preserved packs of one run (masters verified), builds the
frame from item fetches that are `RAW_PRESERVED`, draws by the design's strata, runs every arm twice per case, and
writes, **outside the checkout** (a package holds page text):

| Directory | For | Content |
|---|---|---|
| `reviewer/` | a reviewer | `index.json`, `index.html`, one blinded case file per case with an empty decision form, the codebook |
| `operator_only/` | nobody who reviews, until every case is decided | `blinding_key.json`, `evaluation.json` (the automatic diagnostics, by arm), every arm's full output per case, the environment the tools ran in |
| `package_manifest.json` | the record | every file with its digest; the key by digest; which arm is behind which label is **not** in it |

The run has the network made unavailable throughout, checks that no reviewer file names an arm and that no form is
filled, and gives the repository the sample manifest and the package manifest only.

**The first package is a pilot, not a gold sample** — `phase3-pilot-canary-2026-10-08`
([manifests](phase3/phase3-pilot-canary-2026-10-08/)): the thirteen item pages the first canary preserved, all of one
outlet (`do_diario_libre`), one country, one channel kind (`rss`), one response class, one day — one cell of the
design's strata, taken whole. It can test the review instrument and the codebook on real pages, and show how four
arms treat one template. It cannot compare extractors across outlets, and a reference made on it is valid for it and
for nothing else (design §7). `PHASE3_SAMPLE = INSUFFICIENT_FROM_CANARY`.

Known limit of the blinding: the arms differ in shape (one states metadata bases and keeps non-body blocks, one has
no title). Names, the key, scores and ranks are not shown.

- 2026-10-08 — candidates selected, pinned and wrapped (CPD-0018); pilot review package built on the preserved
  pages of the first canary. No decision form filled, no reference, nothing adopted.
