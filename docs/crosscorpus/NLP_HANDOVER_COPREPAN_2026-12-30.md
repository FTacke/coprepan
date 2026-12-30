# CO.PRE.PAN: morphological annotation, handover to Studies (2026-12-30)

Paths are relative to `C:\dev\panhispanic_media_corpora\coprepan` (the checkout the scheduled task runs) unless absolute. `[D]` = verified today in data or runtime (read-only), `[C]` = read in code or config, `[doc]` = stated in documents only, `[?]` = unknown. `LIM` = `docs/crosscorpus/CSD_PRESS_LIMITATIONS_coprepan-csd-2026-12-26.001.md`; `DICT` = `docs/crosscorpus/CSD_PRESS_DICTIONARY_CHECK_2026-12-24.md` (measured on release 2).

## 1. Which data

- **Released data: CSD release `coprepan-csd-2026-12-26.001`** (release 3), 48,064 documents, 30,165,968 token rows, store `C:\dev\panhispanic_media_corpora\coprepan_workspace\csd\store\releases\coprepan-csd-2026-12-26.001\`. All 48,064 carry `nlp_version=coprepan-nlp/1` and one `nlp_instrument_sha256` `b65378fccbf2…0c14`. `[D]` Release 2 (`…12-22.001`) has the same instrument (DICT:203) `[doc]`; release 1 (`…12-17.001`) not checked `[?]`.
- Newest working state (not a release): `w-20261230T092702`, 48,380 documents, same NLP and token layer versions. `[D]` Its per-document instrument hash was not queried.
- Two documents are kept out of the CSD: one token with `lemma=''` each (`tokens[1559]`, `tokens[63]`; newest file in `…\coprepan_workspace\scientific\stock\history\`, field `completeness.csd_refused`). `[D]` The check is `src/coprepan/analysis_contract.py:170`.

## 2. What actually produced the annotations

**The pinned pipeline is in production, although several documents say it is not.** `pyproject.toml:43` (`IMPLEMENTED_NOT_ACTIVE`), `docs/nlp/INDEX.md:3-10` and `docs/STATUS.md:622` (stage 9 `INACTIVE`) are stale (DICT:246 noticed this). `[C]`
- Task `CoPrepan-ScientificProcessing` (every 15 min, system Python `…\Programs\Python\Python312\pythonw.exe`) runs `scripts/scientific_processing.py tick`, layer store `coprepan_workspace\layers`. `[D]`
- Scope `config/scientific/processing_scope.json:3-4,14`: `scientific-processing/3`, `ACTIVE`, `nlp: coprepan-nlp/1`; decision `docs/decisions/CPD-0060_…md`. `[C]`
- Call chain: `src/coprepan/scientific_processing.py:656-724` (`process_document`, annotates at :721) → `src/coprepan/nlp_annotation.py`. `[C]` The first annotated ledger rows are dated 2026-12-04 (`…\scientific\processing.jsonl`, scope `/1`). `[D]`
- Only documents with a publication date in the quarter of acquisition, positive CORE and no hold are annotated (`scientific_processing.py:712-720`). `[C]`

### Versions (installed in Python312 today `[D]`, pinned at `nlp_annotation.py:43-47`, recorded per document `[D]`)

| item | value |
|---|---|
| parser, all annotation except NER | `es_dep_news_trf` 3.8.0: `transformer`, `morphologizer`, `parser`, `attribute_ruler`, `lemmatizer` |
| NER only (`ent_type`, `ent_iob`) | `es_core_news_lg` 3.8.0 |
| libraries | spaCy 3.8.15, spacy-curated-transformers 0.3.1, curated-transformers 0.1.1, curated-tokenizers 0.0.9, torch 2.13.0, CPU |
| ids | stage `coprepan-nlp/1`, annotator `coprepan-spacy-annotator/v1`, sentences `press-unit-free-segmentation/v1` |

- **Lemmatiser:** spaCy `mode = "rule"`, `overwrite = false` (model `config.cfg`). `[D]` Model training source per `meta.json`: UD Spanish AnCora 2.8; vendor scores lemma .969, POS .991, morph .988, LAS .931 on that data, **not on press text**. `[D]`
- A version drift is refused (`nlp_annotation.py:74-81,105-116`). It compares version strings, not model file hashes. `[C]` Reproducibility across time is "assumed, not shown" (open item S8; code book `…CODEBOOK_coprepan-csd-2026-12-26.001.md:45`). `[doc]`
- Intended equality with CO.RA.PAN: their canonical layer 3 as read 2026-12-04 at `245a40c39` (`nlp_annotation.py:50-52`); 0 differences on 716 unit texts / 35,407 tokens (`docs/nlp/INDEX.md` §12). `[doc]` Whether CO.RA.PAN has changed since is `[?]`.

## 3. Text types, normalisation, tokenisation, rules

- **Units** `text-types/2` (`src/coprepan/text_types.py:42-44,80-127`): `title`, `subtitle`, `subheading`, `body`, `caption` (photo/agency credits split off, :60-77; captions need ≥4 letter words). Everything else is `auxiliary`, never parsed. `[C]` `subheading` (recall 31.9 %) and `caption` (50.2 %) are not complete populations (code book :43). `[doc]`
- **Normalisation** `text-normalization/1` (`src/coprepan/text_normalization.py:106-195`): residual HTML references decoded once; soft hyphen, ZWSP, word joiner, BOM and control characters removed; other whitespace to one space; runs collapsed and trimmed; NFC. **No** change to case, spelling, accents, punctuation, numbers; no NFKC. Every edit is recorded (`units.nt_normalization`). `[C]`
- **Tokenisation:** the spaCy model's own Spanish tokenizer; the project adds no tokenizer, lemma or morphology rule and no post-correction (`nlp_annotation.py:110-160`). `[C]` `del`/`al` are single tokens; verb+clitic (`darle`, `hacerlo`) is one `VERB` token. `[D]`
- **Sentences:** the parser segments each unit separately, so no sentence crosses a unit (`nlp_annotation.py:17-21`). `[C]`
- **Project rules on top of the model**, all outside the linguistic values: `token_kind = punctuation` iff `upos=PUNCT`, else `word`; `counted` = word and in BODY surface; `morph` keys sorted (`src/coprepan/analysis_export.py:157-170`). A module caption sitting in a non-caption block is annotated but left out of `tokens` (`analysis_export.py:41-46,269-290`; nlp totals 30,195,843 vs 30,165,968 rows `[D]`).
- **Verbal-complex layer** (`corapan3-verbal-complex/v2`): not implemented or stored for press (`docs/crosscorpus/CSD_PRESS_VERBAL_COMPLEX_INTERFACE_2026-12-15.md:3`). Legacy `tense-v3` labels are not in these data (`docs/nlp/INDEX.md` §8). `[doc]`

## 4. Export and CSD contracts: where values end up

- Contracts: `contracts/crosscorpus-scientific-dataset-v1/CONTRACT.md` (store/release form `crosscorpus-scientific-dataset/v1`), `contracts/crosscorpus-release-v1/CONTRACT.md`, `contracts/crosscorpus-storage-v1/CONTRACT.md`; analysis rows `docs/crosscorpus/ANALYSIS_CONTRACT.md` (`crosscorpus-analysis/v1`). Press column spec `src/coprepan/csd/press.py:41-80,102-185`; code book `docs/crosscorpus/CSD_PRESS_CODEBOOK_coprepan-csd-2026-12-26.001.{md,csv}`. `[C]`
- Path: annotation JSON in the write-once layer store (`coprepan_workspace\layers`, stage `nlp_annotation`; per token `form, lemma, upos, xpos, morph, head, deprel, char_start, char_end, ent_type, ent_iob`) → `analysis_export.export_bundle` → `csd/press.py:265-362` → Parquet. `[C]`

| CSD table / layer | columns |
|---|---|
| `tokens` / `token` (`press.py:53-55`) | `token_id, sentence_id, unit_id, order_index, form, lemma, upos, xpos(+_state), morph, deprel, head_token_id(+_state), token_kind, counted, char_start, char_end`, … |
| `tokens` / `ner` (:72) | `ent_type, ent_iob` |
| `documents` / `nlp` (:67-68) | `nlp_version, nlp_schema, nlp_instrument(+_sha256), nlp_tokens, nlp_sentences, …` |
| `units` / `unit_text` (:70) | `nt_text` (the parsed string; token offsets are code points into it), `nt_normalization`, `nt_kind`, … |
| `sentences` / `sentence` | `sentence_id, unit_id, surface, order_index, offsets, previous/next` |

- `morph` is JSON **as text** with plain UD keys; `{}` means no features (9,686,204 tokens in release 3 `[D]`); multivalues are one string (`Case=Acc,Dat`, DICT:225). Keys present: AdvType, Case, Definite, Degree, Foreign, Gender, Mood, NumForm, NumType, Number, Number[psor], Person, Polarity, Polite, Poss, PrepCase, PronType, PunctSide, PunctType, Reflex, Tense, VerbForm. `[D]`
- **`xpos` equals `upos` on all 30,165,968 tokens**; it carries no finer tag. `[D]`
- Reading the Parquet directly: `SEGMENTS.parquet` has `mode`. `ALL` segments count entirely; `PARTIAL` segments must be filtered by `part_id` through `PARTS.parquet` (else rows are wrong). Object files: `csd\store\objects\<2 hex>\<segment>.parquet`; reader logic `src/coprepan/csd/views.py:130-175`. pyarrow/duckdb: `C:\dev\panhispanic_media_corpora\envs\corapan_csd_v1`. `[D]`

## 5. Known linguistic errors

**No validation of lemma, UPOS or morphology on press text exists, by people or otherwise** (LIM:125; DICT:212). `[doc]` Counts below are on release 3 `[D]`, unless marked. They are pattern counts, not an accuracy measure.

| error | evidence |
|---|---|
| Verb+clitic gets a two-word lemma (`dar él`, `hacer él`, `convertir él`, `enterar tú`) | 103,534 VERB/AUX tokens with a space in the lemma; `lemma='dar'` misses these forms |
| `ustedes` → `tú`; `vosotros` → `tú`; `vos` → `vo` | 1,165; 65; 388 PRON tokens, all |
| 2sg imperfect subjunctive `-ras/-ses`: lemma = the form or a non-word (`hubiser`, `hubierir`, `fuerir`); person 3 where lemma = form | `hubieras` 12 tokens, none lemma `haber` (10 tagged Person=3 Sub); `tuvieras` 12 → `tuvieras` |
| `haber` under another lemma (`he`→`har` 18, `has`→`has` 7, `había`→`habiar`, …) | 48 of 145,452 AUX/VERB tokens of a list of 25 finite forms. Studies reported 54 (`docs/crosscorpus/INDEX.md` §4) |
| Voseo presents: lemma = the form (`tenés`, `sabés`, `querés`, `podés`); some non-words (`tenés`→`tenar`, 3) | `tenés` 379, `podés` 694, `querés` 198, `sabés` 99 |
| Lemma casing not uniform (`del`/`al` also `Del`, `Al`, `AL`) | 37,243 non-PROPN tokens with a non-lowercase lemma |
| Multiword tokens/lemmas in names (`EE. UU.`) | 1,042 PROPN with space in release 2 (DICT:209) `[doc]` |
| Empty lemma | 2 documents excluded (section 1) |

**Differs from the report recorded from Studies** (`docs/crosscorpus/INDEX.md` §4, "voseo presents tagged as preterites … not checked for press text"): in press, `tenés` (370 of 379 tokens) and `sabés` (97 of 99) are tagged `Tense=Pres`. Past occurs rarely; for `acordás` it is 3 of 6, so the problem is real but verb-dependent. Lemmas are still wrong. `[D]` That section says the `haber` finding was "not reproduced here"; the counts above reproduce it in kind.

## 6. Open / unknown

- Accuracy of any tag, lemma or feature on press text, by country or text type. `[?]`
- Full extent of the error classes above (only the listed forms were queried). `[?]`
- Corrections: none in the data. `docs/crosscorpus/INDEX.md` §4 names a versioned post-lemma correction only as a candidate. A pin change needs a joint decision with CO.RA.PAN (`pyproject.toml:42`). `[doc]`
