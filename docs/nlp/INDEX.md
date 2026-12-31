# NLP and Enrichment — component index

**Status: IMPLEMENTED, NOT ACTIVATED (since 2026-12-04, [CPD-0049](../decisions/CPD-0049_text-normalisation-and-nlp-with-the-corapan-instrument.md)).**
`src/coprepan/text_normalization.py` (`text-normalization/1`, §13 below) and `src/coprepan/nlp_annotation.py` (stage
`nlp_annotation`, `coprepan-nlp/1`, annotator `coprepan-spacy-annotator/v1`) annotate the typed text stock with CO.RA.PAN's
canonical layer-3 instrument, pinned and drift-refused; technically shown on 182 development documents with 0 differences against
CO.RA.PAN's own annotator on shared text ([evidence](evidence_2026-12-04/nlp_development_run.json)). The instrument is installed in
the workstation's shared interpreter by the CO.RA.PAN environment and used read-only. Not activated for corpus material; no
annotation property is scientifically qualified on press text. Governing decisions:
[CPD-0001](../decisions/CPD-0001_strategy-c-greenfield-core-and-foundation-principles.md) §6, §7; CPD-0049.
Current state: [`docs/STATUS.md`](../STATUS.md). *(Until 2026-12-04: "NORMATIVE TARGET — NOT IMPLEMENTED"; §2–§11 below were
written then and are kept; where they differ from §12–§13, §12–§13 are current.)*

**Built, not active (2026-12-31):** [`MORPH_POST_LAYER.md`](MORPH_POST_LAYER.md) -- corrected verb morphology and marked ambiguity as a
layer beside the parser's tokens, shared with CO.RA.PAN; writer, backfill and release checks exist with every switch off (§7 there).
It also holds the open tasks for verbal complexes and the word count.
**Since 2026-12-31** the shared steps have one implementation, [`crosscorpus-linguistic-annotation/v1`](../../contracts/crosscorpus-linguistic-annotation-v1/CONTRACT.md)
([CPD-0094](../decisions/CPD-0094_one-linguistic-instrument-for-both-corpora.md)); the authoritative values of §2 are in its `INSTRUMENT.json`. `nlp_annotation.py` stays productive until its activation.

---

## 1. Principle: one NLP instrument for both corpora

> COPREPAN 3.0 uses, as far as scientifically sensible, **the same NLP instrument contract as
> CO.RA.PAN 3.0**. What differs between the modalities is declared, not standardised away.

Cross-corpus studies compare token-level rates between radio and press. If the two corpora are
annotated by different parsers, tagsets or rule versions, an instrument difference is
indistinguishable from a register difference. Both corpora already use the same parser family,
which makes alignment cheap.

## 2. The instrument contract (reference values)

Read from `corapan_playground` on 2026-10-06 (`pyproject.toml`, `docs/nlp/INDEX.md`,
`src/corapan_playground/nlp/`). **The authoritative source of these values is the CO.RA.PAN 3.0
repository**; this table is a dated copy for orientation, mirrored as `PLANNED` in
`[tool.coprepan.nlp]` of [`pyproject.toml`](../../pyproject.toml). The Phase-4 implementation run
re-reads them from the source before pinning.

| Item | CO.RA.PAN 3.0 value |
|---|---|
| Parser model | `es_dep_news_trf` |
| Parser model version | `3.8.0` |
| spaCy | `3.8.15` |
| Transformer runtime pins | `spacy-curated-transformers==0.3.1`, `curated-transformers==0.1.1`, `curated-tokenizers==0.0.9`, `torch==2.13.0` |
| Execution | CPU |
| NER | separate sub-layer only: `es_core_news_lg` `3.8.0` supplies `ent_type` / `ent_iob` and nothing else; no NER gold exists |
| Annotator id | `corapan-spacy-annotator/v2` |
| Verbal-complex layer | `corapan3-verbal-complex/v2`, derived on demand, never inside `morph` |
| Chain version | a digest over the ordered layer versions: `corapan-linguistic-chain/<digest>` |
| Known gap there | transitive dependencies are not locked |

**Token schema.** CO.RA.PAN 3.0 stores, per token: `index`, `text`, `char_start`, `char_end`,
`lemma`, `pos`, `tag`, `morph`, `dep`, `head_index`, `sentence_index`, `is_punct`,
`source_token_index`, `production_event_types`, `ent_type`, `ent_iob`.

- Shared with press unchanged: `index`, `text`, `char_start`, `char_end`, `lemma`, `pos`, `tag`,
  `morph`, `dep`, `head_index`, `sentence_index`, `is_punct`, `ent_type`, `ent_iob`.
- Spoken-corpus fields with no press counterpart: `source_token_index` (mapping to the ASR token
  stream) and `production_event_types` (filled pauses, non-speech events). They are not invented
  for press; the shared contract carries them with a `not_applicable` value state or omits them by
  declared schema — decided with the cross-corpus contract.

## 3. What must be identical

1. Parser model and version, library version, tokenisation rules.
2. The tagsets and the morphological feature inventory: **plain UD; no project feature inside
   `morph`**.
3. The verbal-complex rule version and label inventory — the layer every existing study depends
   on.
4. The **token denominator**: which tokens count (punctuation, symbols, numerals). The existing
   studies compute rates on different tokenisations (radio 1.0 tokens keep attached punctuation,
   press tokens do not).
5. The provenance vocabulary: same keys, same meaning, on every document.

A pin change is a **joint, forward-only change decision for both corpora**. COPREPAN does not move
a pin unilaterally, and does not follow a CO.RA.PAN pin change silently: either is a recorded
decision with a bridge sample.

## 4. What is compatible but deliberately not identical

Each difference is **declared in the contract** — never harmonised away.

| Aspect | Press | Radio |
|---|---|---|
| Sentence segmentation | authorial punctuation inside DOM blocks; the parser segments within a block and never across a block boundary | ASR/repair punctuation with layer-2 terminals forced (`layer2-terminals-forced/v1`) |
| Unit above the sentence | block (`paragraph`, `title`, `quote_block`, …) | turn, contribution unit |
| What is masked before parsing | non-body blocks (captions, credits, embeds) are excluded from the parsed body view | orality projection, production-event masks |
| Text surface | the published text after recorded character normalisation | repaired ASR surface |

Consequence: **sentence-length and clause-per-sentence measures are modality-confounded by
construction.** The contract flags per measure family whether it is comparable across modalities:
lexical and morphosyntactic token-level rates yes, under the shared denominator; sentence-level
measures only with the declared segmentation difference.

Not adopted from CO.RA.PAN 3.0 because they are artefacts of speech: orality projection,
production-event detection, the numeric join, punctuation-source policy, forced terminals.

The press sentence-boundary policy needs its own id and its own explicit decision (Phase 4); it is
not inherited.

## 5. Provenance

Annotation is a deterministic derived layer bound to a document-version hash. Each annotated
document records: annotator id and version, model name **and model version**, library version,
runtime pins, the chain-version digest, the input text hash, the device class. (The legacy
annotation recorded the model name and library version but not the model version — audit T-12.)

The fingerprint of an annotation includes the pins; a run under drifted pins is refused, not
silently accepted.

## 6. Enrichment layers

An enrichment is a separate table keyed on token, sentence, unit or document-version ids, with its
own rule or model version and its own validation status. It enters a release only when validated;
each layer is switchable, and rollback is deactivation.

| Layer | Status | Note |
|---|---|---|
| Verbal complex | PLANNED — reuse of the CO.RA.PAN layer | replaces the legacy `tense-v3`, which wrote `PastType`, `TenseRole`, `FutureType`, … *into* `morph` |
| Section mapping v2 | PLANNED | starts from the legacy `section_map_v1.yml` vocabulary |
| Syndication clusters | PLANNED | [target architecture](../architecture/TARGET_ARCHITECTURE.md) §6 |
| Language identification | PLANNED | a classical language identifier per block; an admission label, not an LLM task |
| Article type / genre | EVALUATION CANDIDATE | the one LLM evaluation candidate — see §7 |
| Quotation spans | LATER (research enhancement) | deterministic baseline first |
| Topic labels | LATER, only if a study needs them | |
| LCP instruments on press text | LATER | reusable code; eligibility needs a press definition |

## 7. LLM policy

> **Deterministic or classical methods are the default. An LLM layer is activated only when it
> shows a clear, reproducible net benefit against a realistic baseline on human gold.**

No LLM is part of the foundation path, and no stage may presuppose one. The decision pattern is
CO.RA.PAN 3.0's: a preregistered comparison against the realistic deterministic baseline on a
human-reviewed sample; **the baseline wins ties**; the stage must be reversible and fully traced;
it is qualified on the serving stack that will run it. If ever adopted, an LLM stage is
self-hosted; **no external model API in a production path**.

| Task | Verdict | Reason |
|---|---|---|
| Extraction / boilerplate removal | **No** — deterministic first | preserved bytes make deterministic iteration possible; an LLM pass over every page is the costliest option and rewrites text |
| Metadata (date, author, section) | **No** | no hallucinated reconstruction: a guessed date is worse than `unknown` |
| Language identification | **No** | a classical language identifier |
| Linguistic variety | **Never machine-labelled** | it is what the studies measure |
| Article type / genre, news vs opinion | **Evaluate** (Phase 4) | 21.8 % of legacy articles are `other_unclear` and the studies lose a quarter of the corpus; compare rules, a supervised classifier and an LLM on stratified human gold; adopt only if it beats the classifier; the label is an enrichment, never an admission gate |
| Author / role, agency material, structure, hard extraction failures | **No** | markup, patterns, similarity clusters, per-outlet rules |
| "Is this an article?" | **No** in the pipeline | structural gates; an LLM at most as a development-only audit aid |
| Quoted vs authorial text | **Later** | rule baseline first |
| Study-specific functional labels | **Not a corpus stage** | study or research layer; the corpus supplies stable ids and sentence-neighbour access |

Further semantic enrichments stay study or research layers until validated as a corpus instrument.
A development-only LLM aid (an error finder) is never on a production path and never writes a
corpus layer.

## 8. Legacy annotation

The legacy annotation (`coprepan-article-ann-v1.4`, `clean-v6`, `segment-v2`, `tense-v3`, spaCy
3.8.14, `es_dep_news_trf`, one run on 2026-06-13) stays as it is inside the frozen legacy release.
It is not re-annotated in place. A mapping note relates `tense-v3` labels to the verbal-complex
labels with `mapping_status: hypothesis` until audited on a bridge sample.
See [`docs/legacy/INDEX.md`](../legacy/INDEX.md).

## 9. Gates (Phase 4)

- **Annotation equivalence** with CO.RA.PAN 3.0 on a shared text sample: same input, same output.
- **Bridge sample** relating `tense-v3` to the verbal-complex layer.
- The article-type evaluation, if run, follows the evaluation-plan checklist
  ([methodology](../methodology/TRANSFORMATION_AND_VALIDATION_PRINCIPLES.md) §6).

## 10. Open

| Item | Kind |
|---|---|
| Press sentence-boundary policy id and decision | technical/scientific, Phase 4 |
| Token denominator definition | **proposed 2026-10-07**: `crosscorpus-token-denominator/v1` ([contract](../crosscorpus/ANALYSIS_CONTRACT.md) §6.3); joint adoption open |
| Carrying of spoken-only token fields in the shared schema | **proposed 2026-10-07**: `production_event_types` on every token (empty for press); `source_token_index` stays internal to CO.RA.PAN; time anchors by value state (contract §6.4) |
| Token/sentence export table — open in CO.RA.PAN 3.0 too ("the token-attribute export") | **proposed 2026-10-07** as the contract's `sentences` and `tokens` tables; CO.RA.PAN still exports neither (read 2026-10-07) |
| Annotation equivalence on shared text; bridge of legacy tense labels | designed, not run (contract §11, §12) |
| Whether COPREPAN locks transitive dependencies (CO.RA.PAN does not) | technical, Phase 4; must not break pin identity |
| NER use in studies | deferred: no gold in either corpus |

## 12. Implemented (2026-12-04, CPD-0049)

**Instrument** (re-read at CO.RA.PAN `origin/main` `245a40c39`: `nlp/annotate.py`, `nlp/canonical_stage.py`,
`CURRENT_PRODUCTION_STACK.md` §6 `linguistic_chain`; unchanged against §2): `es_dep_news_trf` 3.8.0, whole pipeline, on spaCy
3.8.15; `es_core_news_lg` 3.8.0 NER sub-layer only (`ent_type`, `ent_iob` by character offset, IOB re-derived); runtime pins as
§2; CPU. `nlp_annotation.verify_instrument` refuses a drifted environment; the instrument identity enters every fingerprint.

**Press policy decided** (§4, §10): `press-unit-free-segmentation/v1` — the parser segments each typed unit on its own (CO.RA.PAN's
free segmentation per unit), so no sentence crosses a unit or text type; neighbours across units are the contract's (release
§8.1.6). Annotated: every typed unit of `text-types/2` (title, subtitle, subheading, body, caption without credit); auxiliary never
(this replaces §4's "non-body blocks are excluded from the parsed body view": captions and headings are annotated now, apart).

**Counting:** parser word tokens (`upos != PUNCT`) per unit and text type, the denominator's rule; the letter-word count of
`text-types/2` stays internal. **Store:** write-once per extraction record and instrument (`layer_store`, stage `nlp_annotation`),
resumable. **Export:** `analysis_export.export_bundle(..., typed=True)` with `normalized` documents; offsets into the normalised unit
text; the bundle never mixes normalised and unnormalised documents and recomputes the normalisation instead of trusting it.

**Measured** (182 development documents, 91 outlets, 20 countries; [evidence](evidence_2026-12-04/nlp_development_run.json)): 0
failures; 124,160 tokens; typed bundle valid, `tokens_counted` = body in every document; deterministic across processes and thread
counts (12 of 12); **0 differences** against CO.RA.PAN's own annotator code on 716 unit texts / 35,407 tokens; 727 tokens/s on 6
CPU threads (shared machine), 0.94 s per document, model load 11.5 s. Not measured: accuracy on press text (no press gold; none
proposed without a shown need).

**Not yet:** the verbal-complex layer on press text; the tense bridge (analysis contract §12); activation.

## 13. Normalisation `text-normalization/1` (CPD-0049)

Only what extraction leaves (extraction already decodes character references once and folds ASCII white space): a residual,
well-formed reference to a defined character decoded once; soft hyphen, zero-width space, word joiner, BOM removed; control
characters removed; every other white-space character to one space; runs collapsed and ends trimmed; Unicode NFC. Never: NFKC,
case, spelling, accents, regional forms, punctuation, quotes, dashes, numbers, wording; U+FFFD is kept and counted. Every change
is recorded (`edits`: normalised span ↔ source span) and every offset maps back. On the 182 development documents: 170 spaces
mapped, 54 collapsed, 6 invisible characters removed, no entity residue, no replacement character.

## 11. Milestones

- 2026-10-06 — instrument contract and LLM policy recorded (repository bootstrap). Nothing
  implemented.
- 2026-10-07 — NLP alignment re-read from CO.RA.PAN 3.0 (commit `3a6972ff`): the pins of §2 are
  unchanged there (`spacy==3.8.15`, `es_dep_news_trf` 3.8.0, `corapan-spacy-annotator/v2`,
  `corapan3-verbal-complex/v2`). Corrections to §2: the token fields listed there are those of
  CO.RA.PAN's *parse view*; its *analysis* layer is a second token layer (one-based `idx`,
  `head_idx` 0 for the root, punctuation and masked tokens excluded), and time anchors sit on a
  third, lexical layer. No token table is exported. Alignment audit, shared-text equivalence
  design and tense-bridge design: [analysis contract](../crosscorpus/ANALYSIS_CONTRACT.md) §10–§12.
  **Correction to §8**: the legacy press labels are `tense-v3`, but the radio 1.0 labels the
  studies compared them with are `tense-v4-coprepan-compatible` — two rule versions whose
  equivalence was never tested. Still nothing installed, nothing annotated.
- 2026-12-04 — normalisation and NLP implemented with CO.RA.PAN's instrument (CPD-0049); 182 development documents annotated,
  0 differences against CO.RA.PAN's annotator on shared text (the annotation-equivalence gate of §9, technically, on press text);
  not activated.
