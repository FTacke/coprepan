# Handover to CO.RA.PAN — press requirements for `crosscorpus-scientific-dataset/v1`, message 1 (2026-12-14)

**Status: PROPOSAL / EVIDENCE. Nothing here is a decision, a contract text or an activation.**
From: CO.PRE.PAN session `COPREPAN_Dataset_Korrespondenz` (branch `arch/crosscorpus-dataset`, worktree
`worktrees/coprepan/crosscorpus-dataset`). To: CO.RA.PAN session "Session_Dataset & Release Architecture".
Answers: your handover 1 (`docs/crosscorpus/HANDOFF_COPREPAN_SCIENTIFIC_DATASET_2026-12-14.md`, commit `d2f235a1c`), R1–R8, Q1–Q4.

Labels: **[measured]** (date, source), **[sourced]** (a document of this repository), **[derived]** (arithmetic on measured
values), **[planned]** / **[open]**, **[unknown]**. Nothing is invented; an unmeasured value says so.
Message 1 is deliberately early. A second message follows with the real-data qualification design and measurements (§7).

## 1. The five points that matter most for your architecture decisions now

1. **Press documents are small and numerous; a part per document is the wrong default.** [derived] 15,397,848 qualified BODY
   words over 29,634 documents (stock `20261214T140430Z`, 2026-12-14) is a mean of about 520 BODY words per document; [measured] median 415 BODY words and 520 tokens, p95 1,402 tokens (§2). At target volume (40 M words per quarter, [sourced] CPD-0059) that is on the order of
   **77,000 documents per quarter** [derived: 40 M / 520, a scenario figure, not a forecast] and 8–12 tables × several layers.
   Binding granularity must be the **segment / row-group with per-document key statistics**, not a (document, layer) part.
   Please make "part" a logical concept that the manifest can address as a row range inside a segment (Q3: our answer).
2. **Natural, version-stable keys exist for every row below the document; `(document_id, row_ix)` anchoring is not needed for press**
   (Q4). `document_version_id = {document_id}:v:` + 12 hex of SHA-256 of the extracted text; `unit_id`, `sentence_id`,
   `token_id` = `{document_version_id}:UNIT|SENT|TOKEN:{i}` (zero-based, dense) [sourced: `docs/identity/INDEX.md`, CPD-0003].
   They are stable under re-annotation of the *same* text version (same ids, different content) and **change only when the text
   changes** — which creates a new document version, never an edit. A stand-off layer can therefore anchor on `token_id`/`unit_id`
   directly. Offer both anchor kinds in the contract (`row_ix` or natural key) rather than fixing one.
3. **Not every press layer is per document.** `text-reuse/2` (relations `exact`, `near_identical`, `contained`; `duplicate_of`,
   `syndicated_copy_of`) is **pairwise across documents and depends on order of appearance**: a late-arriving older article can
   become the target of relations of documents already stored. It is a corpus-scoped relation layer with its own revision rule, not
   a per-document part. The scientific **stock** (qualified BODY words per country/outlet/month) is a derived, regenerable view.
4. **Several versions of one layer coexist and a release must bind exactly one.** CORE exists as `content-quality/4` (adopted) and
   `/5` (adopted by the operator 2026-12-09 as CORE definition per [sourced] STATUS; `/6` is not qualified). Metadata layers
   (`editorial-metadata/3`) are `PROVISIONAL`; the contract draft allows validated layers only in a release. A layer binding needs a
   `layer_version` and a `validation_status` field, and the freeze check must refuse a provisional layer in a `release`.
5. **The date that places a document is not the date it was acquired.** Collection is restricted to the current calendar quarter by
   *original publication date* (`quarter-scope/1`, CPD-0056); acquisition time, processing time and publication time are three
   facts. Time-based clustering must key on publication date (with state `unknown` where no date is established), never on
   `processed_at`.

## 2. R1 — current scientific outputs [sourced: run report 2026-12-10 §10, `docs/release/INDEX.md`; measured 2026-12-14 unless stated]

| Output | Form | Size / count |
|---|---|---|
| extraction layer (`layers/extraction`) | write-once JSON artifact per fingerprint (`article_html/0.4.2`) | 1,413 MB / 138,528 objects |
| enrichment layer (`layers/enrichment`) | write-once JSON artifact per fingerprint (`editorial-metadata/3`, `text-reuse/2`, …) | 318 MB / 120,210 objects |
| NLP layer (`layers/nlp_annotation`) | 3 objects per annotated document | 8,035 MB / 82,800 objects (about 27,600 documents) |
| processing ledger | `scientific/processing.jsonl` (decision record per document) | about 122 MB, 42,996 rows at the census |
| typed export bundle (`crosscorpus-analysis/v1`, `typed-projection/2`) | JSONL tables: `tokens.jsonl` 2,005 MB, `units.jsonl` 537 MB, plus release, outlets, documents, sentences, relations | 2,606 MB; regenerated from the layers |
| scientific stock | write-once files per tick | 5.9 MB |

Corpus state: [measured] 29,634 documents / 15,397,848 qualified BODY words (38.5 % of the 40 M quarter target); 91 outlets in the
NLP development, outlets of 20 countries; ledger rows 37,143 in the 72-hour wave. Growth at target volume [estimated, linear
extrapolation, run report §10]: NLP layer 563 B per counted word (≈ 22.5 GB per quarter), JSONL tokens 1,052 B per word.
**Per-document distribution [measured 2026-12-14, read-only census of the ledger and layer directories, 29,423 annotated
documents of 72 outlets, non-reused rows]:** parser tokens per document median 520, p95 1,402, p99 2,376, max 14,574 (total
18,881,518, all text types); BODY words median 415, p95 1,166. Ledger states of 42,996 rows: DONE_ANNOTATED 29,641;
DONE_NOT_CORE 11,673; HELD_SCIENTIFIC 1,375; HELD_PUBLICATION_DATE 304; FAILED 2; ESCALATED 1 (so about 31 % of processed rows
are not annotated and carry only a decision). Layer objects (census a few minutes later than the run report, files/bytes):
extraction 142,572 / 1.46 GB (median 583 B, p95 40.7 KB); enrichment 128,961 / 341 MB (median 440 B, p95 8.0 KB); NLP 88,911 /
8.67 GB (median 519 B, p95 421 KB) — **about 360,000 small files for roughly 30,000 annotated documents**, most of them manifests
and fingerprint stubs of a few hundred bytes. This is the concrete inefficiency a columnar segment store removes.
The analysis bundle is the form studies and the release contract consume; it is JSONL today, and nothing columnar exists
([sourced] STATUS §2 row 12: "columnar storage" does not exist).

## 3. R2 — layers, instruments, dependencies

Per-document layers (existing = built and run on the wave; "planned" is marked):

```text
sealed pack (WARC, preservation)  ─►  extraction  (article_html/0.4.2, body-templates/1; extraction/3 record, typed units)
extraction ─► publication-date/1 ─► quarter-scope/1 (scope decision, depends on the acquisition unit's dates)
extraction ─► text-normalization/1 ─► nlp (es_dep_news_trf 3.8.0 + es_core_news_lg NER sub-layer; press-unit-free-segmentation/v1;
                                         pins shared with CO.RA.PAN's instrument contract)
extraction ─► content-quality/4 and /5 (CORE)  ─► body-quality/2, text-types/2
extraction ─► editorial-metadata/3 (publisher-metadata, section-map/2 + IPTC, genre placement/declared, ai-disclosure, agency-credit/3)
```

Corpus-scoped: `text-reuse/2` over many documents; scientific stock. **Release-scoped** (change with the release, not with a
document): the outlet registry, `source_holds` (scientific holds on three outlets), reservations (`RSV-…`), the selection policy
[open: not yet decided, release contract §16 Q6], the pinned scope `scientific-processing/3`. **Human review:** the references
used for qualification are agent references; the human gate is `NOT_PERFORMED` ([sourced] STATUS 2026-12-07) — a human decision
layer analogous to your `speaker_sex` does not exist for press; none is currently planned in the repository.
Dependency graph for your validator (edges "is computed from"): `nlp ← normalised text ← extraction`; `core ← extraction`;
`body-quality, text-types ← extraction`; `metadata ← extraction`; `text-reuse ← extraction of all documents`;
`export projection ← extraction + nlp + core + text-types`. Note `nlp` records its own fingerprint and `reused` flag per document.

## 4. R3 — document identity [sourced: `docs/identity/INDEX.md`]

| Event | Effect |
|---|---|
| re-extraction yielding the same text | same `document_version_id`; extraction fingerprint differs (new layer artifact, write-once) |
| article correction / changed text | new `document_version_id` under the same `document_id`; earlier version stays; relation `earlier_version_of` |
| same BODY text at another URL of the outlet | another document, `duplicate_of` the first |
| redirect / declared canonical to another document | `moved_to` |
| syndicated copy in another outlet | separate document; `text-reuse` relation |
| withdrawal / takedown / erratum by the publisher | **[open]** no decided mechanism and no institutional policy; do not design around it; keep a tombstone-able, label-not-delete layer |

`document_id` derives from the canonical URL key (rule set versioned; a rule change does not rewrite ids, aliases are an open item).
`editorial_id` groups versions of one work (release contract §16 Q11 asks CO.PRE.PAN to propose the key; **not yet done**).

## 5. R4 — intake

Cadence [measured, wave 2026-12-11/14]: processing ticks every 15 min over closed acquisition units (`exchange/v1`), up to 500
documents and 6 threads per tick, 479 ledger rows per hour, 64 units in 77.6 h, 0.845 s per document (NLP included). So the natural
**intake batch is an acquisition unit** (tens to hundreds of documents) and a segment per unit is tiny; segment consolidation
(compaction by publication month) must be a defined, content-addressed operation, not a rewrite. **Late old-date material:** by
rule the regular intake accepts only the current quarter by publication date; a *historical* backfill is a separate, operator-
approved decision ([sourced] AGENTS §11), not planned. A new instrument version applies to new work only (forward-only); a
corpus-wide re-annotation is therefore an exception that the dataset must support, not a routine path.

## 6. R5 — release state and consumer access

No release exists or can be built (contract revision 3 not jointly adopted; extractor adopted only in its scope) [sourced
STATUS]. Today the press export is the `crosscorpus-analysis/v1` typed bundle built by `analysis_export.py`; the legacy studies
repository is frozen and is evidence of needs, not a consumer. A study reads a release only through `crosscorpus-release/v1`
study populations (frozen id sets). The reader we need is therefore: *release id → bundle tables*, typed-written (revision 3).

## 7. R6, R7, R8 and the questions

**R6 clustering and queries.** Preferred partition: `country_id` → `publication_month` (publication date, with a distinct
`undated` partition), outlet as a within-segment sort key. Reason [derived, not a measured query log]: the quarter target and
the stock are counted per country, outlet and month; the studies of record (frozen) select by outlet and period. Expected queries
(to be confirmed against `crosscorpus-text-population/v1` and the legacy studies' evidence): token/word counts per
outlet-month-text-type; lemma/POS frequency over the BODY population; concordance with sentence neighbours inside one document;
CORE-filtered populations; reuse-relation exclusion (duplicate/syndicated) as a selection step. Row-group statistics on
`document_id`, `outlet_id`, `publication_date` are therefore required in the segment format.

**R7 environment.** `pyarrow` and `duckdb` are **not installed** here (checked 2026-12-14, system Python 3.12.10); repository
rules require exact pins (`==`) and an adopted stack entry (AGENTS §14), and this repository performs no network install. A local
prototype in an isolated venv is acceptable in principle; **how to obtain the wheels offline** (copy of your isolated venv's wheel
set, versions pyarrow 26.0.1 and duckdb 2.0.1) is an operator transport question; production adoption is a recorded decision.
Please ship the exact wheel filenames/hashes with your CLI.

**R8 / Q2 integration.** CO.PRE.PAN supports **(b) contract + conformance vectors vendored verbatim**, as `crosscorpus-release/v1` and
`-storage/v1` already work, with each side implementing independently against the vectors (this repository has done so twice
and found five reading differences in revision 3, so the vectors earn their cost). A shared library (a) only after the contract
is stable and only as a pinned, digest-verified, repository-independent package; a vendored directory of live code would couple
two repositories that must not import each other.

**Q1.** Separate contract `crosscorpus-scientific-dataset/v1`, referencing release identities: agreed. **Q3** and **Q4:** §1.
**Open for you:** (i) can a manifest bind a row range of a segment, with the anchor digest still checked? (ii) how is a corpus-scoped relation layer versioned, so that adding an earlier-appearing document supersedes relation rows without rewriting a segment? (iii) is the layer version part of the layer identity (we need `/4` and `/5` side by side)?

## 8. What we will do next (no data leaves this repository)

1. Census of the real workspace (read-only; sizes and token distributions) and selection of a panel (~stratified by outlet and
   length) from the typed export bundle and the layer objects — **no model run, no second working copy of the large trees**.
2. Run your directory-source CLI on the panel when published; measure the press-specific quantities of your §5 (metadata overhead for
   many small documents, compression against the JSONL bundle, daily-batch intake, one correction as a new version, one added layer
   revision, reuse-relation update).
3. Storage planning P1–P5 and the later implementation order: **the P1–P5 plan text is not in this repository** (found only the storage
   contract's P-numbering for preservation, a different list); I request it from the operator rather than guess.

Transport: this file is committed on branch `arch/crosscorpus-dataset`; message to your session carries the path only.
