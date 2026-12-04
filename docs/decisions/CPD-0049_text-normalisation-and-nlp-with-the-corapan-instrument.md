# CPD-0049 — Minimal text normalisation and linguistic annotation with CO.RA.PAN's instrument

| Field | Value |
|---|---|
| Date | 2026-12-04 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | implemented and technically qualified, **not activated**: `text-normalization/1`; the NLP stage `nlp_annotation` (`coprepan-nlp/1`, annotator `coprepan-spacy-annotator/v1`, sentence policy `press-unit-free-segmentation/v1`) with CO.RA.PAN's canonical layer-3 instrument; the typed, normalised analysis export. Technically shown on 182 development documents (91 outlets, 20 countries) |
| Decided by | the operator's brief of 2026-12-04, §5–§7 (binding: "CO.PRE.PAN soll denselben spanischen NLP-Parser und dieselbe relevante linguistische Annotationskonfiguration wie CO.RA.PAN verwenden"; a minimal, faithful normalisation; no LLM step); the implementation is the commissioned agent's |
| Kind | method · architecture · stack |
| Execution | `src/coprepan/text_normalization.py`, `src/coprepan/nlp_annotation.py`, `src/coprepan/analysis_export.py` (`normalized` documents), `scripts/scientific_pipeline.py`; `tests/test_scientific_pipeline.py`; `pyproject.toml` `[tool.coprepan.nlp]` |
| Builds on / amends / supersedes | builds on CPD-0001 §6–§7 (one instrument contract), CPD-0008 (analysis contract), CPD-0047 (typed export); answers the open items of `docs/nlp/INDEX.md` §10 for the press sentence policy and the annotator; changes no CO.RA.PAN pin |
| Run report | [`2026-12-04 scientific pipeline and NLP`](../agent-runs/2026-12-04_coprepan-scientific-pipeline-nlp.md) |
| Evidence | [`docs/nlp/evidence_2026-12-04/`](../nlp/evidence_2026-12-04/): development run, determinism, shared-text equivalence with CO.RA.PAN's code, plausibility, sample |

## Context

The NLP stage and the normalisation were `NOT_STARTED`. The instrument contract with CO.RA.PAN 3.0 (`docs/nlp/INDEX.md`) named the
parser but nothing was installed or run here. The operator decides that the press corpus is annotated with exactly CO.RA.PAN's
configuration, so that a difference between speech and press is not an instrument difference.

## Decision

1. **Instrument = CO.RA.PAN's canonical layer 3 as in production there** (read 2026-12-04, CO.RA.PAN `origin/main` `245a40c39`:
   `nlp/annotate.py`, `nlp/canonical_stage.py`, `CURRENT_PRODUCTION_STACK.md` §6 `linguistic_chain`): parser `es_dep_news_trf`
   3.8.0 (its whole pipeline) on spaCy 3.8.15; `es_core_news_lg` 3.8.0 as the **NER sub-layer only** (`ent_type`, `ent_iob`, merged
   by character offset, IOB re-derived); runtime pins `spacy-curated-transformers==0.3.1`, `curated-transformers==0.1.1`,
   `curated-tokenizers==0.0.9`, `torch==2.13.0`; CPU. Every pin is checked at load; a drifted environment is refused. The
   instrument identity is part of every annotation's fingerprint.
2. **Installation:** none was needed. Every pin and both models are installed at exactly these versions in the workstation's
   shared interpreter (the one CO.RA.PAN uses); it is **reused read-only** — nothing was installed, upgraded or changed in it.
   The library pins become the package's exact runtime dependencies (`pyproject.toml`, as the repository contract requires once
   NLP is implemented); the models are installed with `spacy download`, as in CO.RA.PAN.
3. **Declared differences, by the input only:** the text is the published unit text after `text-normalization/1` (no ASR
   projection, orality mask, numeric join or forced terminals); sentence policy `press-unit-free-segmentation/v1` — spaCy's free
   segmentation (CO.RA.PAN's `spacy-free-segmentation/v1`) applied to each typed unit on its own, so no sentence crosses a unit
   or a text type; neighbours across units are the contract's (release §8.1.6), not the parser's. POS, morphology, lemma and
   dependency semantics are the model's, unchanged.
4. **What is annotated:** every typed unit of `text-types/2` — title, subtitle, subheading, body, caption (a caption without its
   credit) — whether or not its population is qualified; auxiliary material never.
5. **`text-normalization/1`** (only what extraction leaves): a residual character reference decoded once when well-formed and
   defined; soft hyphen, zero-width space, word joiner and BOM removed; control characters removed; every other white-space
   character → one space; space runs collapsed, ends trimmed; Unicode **NFC** (never NFKC). No change of spelling, case, accents,
   punctuation, quotation marks, dashes, numbers or wording; U+FFFD kept and counted. Every change is recorded with its place,
   and every normalised offset maps back to the extracted text. No LLM step.
6. **Counting:** `tokens_words` / `text_type_tokens` are parser word tokens (`upos != PUNCT`, the denominator's rule, release
   §8.1.4), the same rule for every text type; the letter-word count of `text-types/2` stays an internal measure and is never
   delivered as the contract count.
7. **Store and resumption:** one write-once artifact per extraction record and instrument (`layer_store`, stage
   `nlp_annotation`); a resumed run reuses what is stored; a different answer under the same fingerprint is refused.

## Measured (development population, 182 documents; technical, not a qualification of each annotation property)

- all 182 annotated, 0 failures; 124,160 tokens; typed bundle `VALID`, `tokens_counted` = `text_type_tokens.body` in every document;
- **determinism:** 12 of 12 documents byte-identical when re-annotated in another process with 2 instead of 6 threads;
- **equivalence with CO.RA.PAN:** the same 716 unit texts (40 documents, 35,407 tokens) through CO.RA.PAN's own annotator code
  (`SpacyAnnotator._parse` and `_entity_spans`, its checkout at `217918713` imported read-only): **0 differences** in any token field, sentence
  boundary or entity;
- throughput on this workstation's CPU (6 threads, beside another study): 727 tokens/s, 0.94 s per document; model load 11.5 s;
- plausibility per text type (descriptive): body 23.5 words per sentence, 8 % of sentences without a verb; titles 17 %,
  subheadings 57 %, captions 54 % verbless (nominal styles); no `X` token.

## Alternatives considered

- **Another press parser that scores better on written news** — rejected by the brief: comparability across corpora first.
- **Parse the population text of a document at once** — rejected: sentences would cross units and text types.
- **An LLM or rule-based orthographic normalisation** — rejected (AGENTS §13, brief §5).
- **NFKC** — rejected: changes linguistically relevant characters.
- **A separate environment with its own installation** — not needed: the exact pins are installed; a second copy would only add a
  way to drift.

## Not decided here (the operator's decision)

- activation of the stage for corpus material (regular processing);
- a scientific qualification of particular annotation properties on press text (the shared-model evidence is CO.RA.PAN's,
  measured on speech; no press gold exists; none is proposed without a shown need);
- the verbal-complex layer (`corapan3-verbal-complex/v2`) on press text;
- a joint lock of transitive dependencies with CO.RA.PAN.
