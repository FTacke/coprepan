# Typed editorial text, conservative extraction, source qualification and autonomous maintenance (CPD-0045)

**Status: `TARGET` with parts `IMPLEMENTED` (marked).** Authoritative for the text-type semantics of CO.PRE.PAN and for the
maintenance workflow of sources. Nothing here is scientifically qualified or productively activated.

## 1. The typed editorial stock

The scientific stock of a document is every reliably identifiable editorial text part, typed, in document order, each unit tied
to its block (record, digests, provenance). **Implemented:** `src/coprepan/text_types.py` (`text-types/1` when written; *2026-12-24:* in force is
`text-types/2`, CPD-0048, and the released datasets annotate all five types, subheadings and captions on the surface `secondary`; the paragraph "Through the
layers" below describes the state of 2026-11-28).

| Text type | Definition | Source in the record |
|---|---|---|
| `title` | the article's headline | block kind `title` |
| `subtitle` | subtitle / bajada / dek / standfirst set apart above the text (one word for one thing: the codebook's *standfirst* is this) | kind `subtitle`, role `title` |
| `subheading` | headings inside the running text | BODY blocks of kind `heading` |
| `body` | the running text (paragraphs, lists, quotations, loose text) — the **default population** | every other BODY block |
| `caption` | captions of this article's images and videos, **only when reliably attached** | `figcaption` / excluded `module_caption`, inside the article, ≥ 4 letter words, not a bare credit, not a repeat |

Not text types: navigation, advertising, recommendations of other articles, page controls, embedded social posts, production
notes — they stay in the record (provenance) and out of the stock. **Separate dimensions, never folded into the text type:**
document quality (`body-quality`), CORE eligibility (`content-quality`), genre and section layers, origin (agency, AI) and
provenance. The absence of a title, subtitle, subheading or caption is never a quality defect.

**Populations** (`select`, `words`, `text_of`): any admissible combination of types, each with its own denominator; no automatic
mixing. Measured on the 4,759 development pages (2026-11-28): a title on 94.6 %, a subtitle on 63.5 %, subheadings on 43.9 %,
captions on 37.3 % of the pages.

**Through the layers:** extraction (`extraction/3` blocks with kind and role) → `text-types/1` (implemented) → NLP and export:
the analysis contract has surfaces `primary` / `title` / `auxiliary` only; subheadings are counted as `primary`, captions cannot be
annotated. A [change request](../crosscorpus/TEXT_TYPES_CHANGE_REQUEST_2026-11-28.md) asks for a `secondary` surface, a
running-text-only default denominator and the `subtitle` unit kind; until it is adopted the joint export stays unchanged
(fail-closed) and typed populations exist in CO.PRE.PAN's own interfaces.

## 2. Conservative extraction policy

The running text has the highest priority: complete and free of foreign material and of other text types. Optional parts enter
only with a reliable attachment; an unclear optional part is left out with a recorded reason, never rescued at disproportionate
cost. Uncertain BODY boundaries and possible losses of running text are diagnosed (body-quality states, the monitoring below) and
the document or source is **held**, not silently repaired. Raw bytes, excluded blocks and every decision stay in the record.
Agency and AI-made editorial texts remain admissible (CPD-0039).

## 3. Adapter architecture (layers)

| Layer | What exists | State |
|---|---|---|
| 1 general extractor | `article_html/0.4.2`: container by text density, block-by-block selection with recorded reasons | implemented, candidate |
| 2 reusable CMS / structure rules | module-mark vocabulary (`MODULE_MARKS`), form controls, provenance notes, labels, the lead and stated-body rules | implemented |
| 3 outlet-derived tables | `body-templates/1`: digests of blocks one outlet prints in ≥ 5 unrelated articles, built from stored pages | implemented, pinned |
| 4 outlet-specific supplements | declarative per-outlet selectors (include / exclude by element mark), versioned under `config/extraction/outlet_adapters/`, admitted only with evidence that layers 1–3 fail | **specified, not built**: no outlet has been shown to need one (CPD-0041–0043 found every defect class general) |
| 5 qualification profile | per source and section: `source-profile/1` | implemented |
| 6 monitoring and maintenance | below | partly implemented |

A rule moves down the layers only on evidence; an outlet rule is never written where a general rule works, and a problematic source
is not forced through a generic path for elegance — it is held.

## 4. Source profiles and monitoring

**Implemented:** `src/coprepan/source_monitor.py`, `scripts/source_monitor.py`. A profile per outlet and per outlet section (first
path segment, ≥ 10 pages): BODY words (median, MAD), presence of the text types, CORE accepts, body-quality states, stated-body
shortfall, template hits, time-led blocks. **Drift** between two windows: two-proportion z for shares, robust z for medians;
|z| ≥ 3 with ≥ 8 pages in each window is an anomaly — a trigger for diagnosis, not a verdict.

First run on the development pages (October intake against November waves; [result](../intake/monitoring/source_monitor_development_2026-11-28.json)):
221 profiles, 87 sources comparable, 8 OK, **4 anomalies**, 75 with too few pages. The strongest, `pa_el_siglo` (October: no
title, median 18 words, no CORE; November: 256 words, 83 % CORE), is a change of **page composition** — the October fetches were
section pages taken as items — not an extraction error: diagnosis separates acquisition from extraction.

## 5. The maintenance workflow

`monitoring → anomaly → diagnosis → repair as a new version → regression on stored pages → requalification → adoption decision`

| Step | Tool | Who |
|---|---|---|
| monitoring | `source_monitor.py run` on each new window | scheduled agent (needs an intake: **prerequisite**) |
| diagnosis | read the anomalous source's pages: composition (sections, page types) vs extraction (blocks, reasons) vs acquisition | diagnosing agent |
| hold | `config/monitoring/source_holds.json` (`coprepan-source-holds/v1`): the source's documents of a period are held from a release — a label, never a deletion; other sources unaffected | agent, recorded |
| repair | a new extractor / rule / table version, never an edit of a released one | agent, in a branch |
| regression | `study_body_quality.py compare` (two versions on every stored page; changed blocks read) | agent |
| requalification | agent references on a fresh sample of the source (`agent_reference.py`) | agents |
| adoption | a decision with the evidence (CPD); the operator only where the change is scientifically material | operator / delegated rule |

No self-modification of the productive pipeline: every change is versioned, tested and adopted by rule. **Prerequisites not yet in
place:** a running intake (acquisition gates, CPD-0023/0044), scheduling of the monitoring, the promotion of pending raw bytes to
preservation.
