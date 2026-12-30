# The layer `morph_post`: corrected verb morphology and marked ambiguity

**Status: PREPARED, NOT ACTIVE (2026-12-30).** No document has the layer, nothing productive imports the module, no release contains
it. The project lead wants the permanent take-over by both corpora and has kept activation, backfill and release as separate
operator releases (O-13 in the [master plan](../plans/COPREPAN3_FOUNDATION_MASTER_PLAN.md) §13).

Source of the rules: `panhispanic_studies`, correction `morph_es_3` (decisions PHS-D038 and PHS-D039 there). This page says what
CO.PRE.PAN does with them, and holds the open tasks of this corpus.

## 1. Why

`es_dep_news_trf` 3.8.0 gives some verb forms a reading the form cannot have (*acordás* as a preterite) and gives no sign where a
form has several readings (*hablamos*: present or preterite). Both are the same in radio and press, so both corpora repair them
with the same rules. Until now only Studies corrects, at reading time.

Three things stay apart:

| | Content | Decided by | Place |
|---|---|---|---|
| parser | lemma, part of speech, morphology, dependency | `es_dep_news_trf` | `tokens`, **never changed** |
| correction and marking | what the form proves; what the form leaves open | `morph_es_3`, no context | `morph_post`, Linguistic Annotation within the Core Corpus Annotation |
| decision in context | *hablamos* is a preterite here | a study | outside the corpus |

## 2. What was qualified, and what not

A blinded expert review of changed finite forms met the criteria fixed before the draw: 40 of 40, no error introduced (30.12.2026;
one reviewer who knew the project; no human gold). The project lead accepted it with its limitations and asks for no further
general run. **Not** covered: the lemmas as such, the marker list, the ambiguity types, verbal complexes. No press accuracy of the
parser follows from it.

## 3. The layer

One row only where there is something to say.

| Column | Meaning |
|---|---|
| `document_id`, `token_id` | anchor; `document_id` is named as in the other CSD tables and holds the `document_version_id` |
| `post_lemma, post_mood, post_tense, post_person, post_number`, `rule_id` | only where a value is corrected |
| `analysis_state` | `KEPT`, `CORRECTED`, `OPEN` (the parser's reading is impossible, the form does not decide) |
| `open_features`, `ambiguity_types` | what the form leaves open (`phs-morph-ambiguity/v1`) |

Where `rule_id` is set, **all five** `post_` values replace the parser's, and an empty one means "no value".

A second table, `morph_post_documents`, has one row per processed document: `document_id`, `correction_id`, `correction_version`,
`correction_sha256`, `bundle_sha256`, `input_sha256` (the parser artefact it read), `n_rows` (0 is valid). So "no row" means
"nothing to say" and never "not processed". **A release carries the layer only when every document with tokens is processed;
otherwise it leaves both tables out.** Both have the layer version `morph-post/v1`.

Expected on the release `coprepan-csd-2026-12-26.001`: **852,627 rows** on 30.2 million tokens: 3,352 morphology corrected; 15,993
finite verbs and 2,095 other tokens with the lemma alone corrected; 841,494 with something open; 875 impossible and left as they
are (groups overlap). A backfill that gives other numbers on that stock is wrong.

## 4. What exists already

| Part | Where | State |
|---|---|---|
| Rule bundle `morph-post/v1` | [`contracts/morph-post-v1/`](../../contracts/morph-post-v1/DIGEST.json), bundle `ed8da1f8…e955` | byte copy of the export of Studies; the digest is checked on loading; never edited here |
| Rules in Python | [`src/coprepan/nlp_postcorrection.py`](../../src/coprepan/nlp_postcorrection.py) | standard library only, nothing from `coprepan`, so CO.RA.PAN can use the same file |
| Tests | [`tests/test_nlp_postcorrection.py`](../../tests/test_nlp_postcorrection.py) | the vectors of the bundle, the pins, the refusal of a second correction, and that nothing imports the module |

Checked once against the R implementation of Studies: **all 166,265 distinct observations** of both sealed releases give the same
row (99,077 radio, 67,188 press). This second implementation found one fault of the rules (*verse* got the lemma *versar*); it was
repaired at the source before anything was active.

**No second correction.** `refuse_double` stops when the data already carry the layer. Studies refuses its own correction on a
release that states `morph_post`. It reads both tables since its commit `f385f05` (LA-S1, reported by Studies on 31.12.2026; its
reader checks: `docs/decisions/PHS-D040_reading_morph_post.md` there).

## 5. Order

```
nlp_annotation (unchanged)
  -> morph_post            one pass per document over stored tokens
  -> verbal complexes      shared rules (task LA-3): under rules v2 they read the parser's values, as the radio does
  -> release               own tables beside tokens
```

One code path for new documents and for the stock. A new rule version recomputes this layer only. A new parser artefact makes the
layer of that document invalid, because it names its input. Way back: leave the layer out of the next release. **No new parser run**;
sealed releases are not touched.

## 6. Open tasks

Ids are shared with Studies (`docs/architecture/NLP_ROADMAP.md`) and CO.RA.PAN (`docs/nlp/MORPH_POST_LAYER_V1.md`).
**OPERATOR** = a release of its own by the project lead.

| Id | Task | Owner | Needs | Done when |
|---|---|---|---|---|
| LA-P1 | review and merge of bundle, module, tests and this page | CO.PRE.PAN | merge of the audit branch | on `main`, still imported by nothing |
| LA-P2 | writer of the layer and of the document record; entry in the release contract and validator; decide whether a document without a row needs an empty part | CO.PRE.PAN | LA-P1 | 100 documents: conformance passes, a second run is identical, `tokens` unchanged by digest |
| LA-P3 | activation for new documents | **OPERATOR** | LA-P2 | recorded decision |
| LA-P4 | backfill over the stored tokens, resumable by document (expected: minutes on one computer) | **OPERATOR** | LA-P3 | the numbers of §3 on the same stock |
| LA-P5 | first regular release with the layer | **OPERATOR** | LA-P4; LA-S1 in Studies | release checks; Studies reads it |
| **LA-1** | reference sample for verbal complexes, press part: perfect, preterite, passive, *ir a*, *estar* + gerund, and the periphrases the rules miss. It records what the text has, not what a rule found | Studies prepares, project lead reviews; CO.PRE.PAN admits the documents | an addendum to the common review rules, size and criteria fixed before the draw | criteria met |
| **LA-3** | first verbal-complex layer of the press with the unchanged rules of CO.RA.PAN (`corapan3-verbal-complex`), **reading the parser's values under v2 as the radio does**, so that one name means one thing in both corpora; corrected values are read from v3 on, in both. Prototype: 30.1 million tokens, about 4 minutes, no error; press-specific is only the conversion of the JSON morphology. No press number on compound tenses is a result before LA-1 | CO.PRE.PAN | LA-P2; may start with rules v2, moves to v3 with LA-2 | same rule digest as the radio; LA-1 met |
| LA-2 | rules for *tener que, haber que, volver a, acabar de, empezar a, dejar de* (0 % formed today) and *seguir / llevar / venir* + gerund (1–3 %) | CO.RA.PAN | end of HISTORIC | rules v3 |
| LA-4 | word count by form as a **second** named count: curly quotation marks, dashes, `%` and `$` are tagged as symbols and count as words today, 1.24 % of the press words, 0.7 to 2.0 % by country. Existing columns and collection targets stay on their present count | project lead decides, then CO.PRE.PAN | OD-26 in Studies | the vectors of the proposal pass; both counts in the release |
| LA-5 to LA-8 | *o sea* as a fixed expression (about 490 in the press); lemma of verbs with pronouns; list of markers; pronouns that are not reflexive | Studies | – | arrive as a new bundle version; here only the copy and its digest change |

Recommended order: LA-P1, LA-P2, then the operator releases; LA-1 is prepared beside them; LA-3 after LA-P2. The press does not
wait for the radio, except for LA-2.
