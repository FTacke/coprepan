# `crosscorpus-linguistic-annotation/v1`

One implementation of the Linguistic Annotation for CO.RA.PAN and CO.PRE.PAN. Decided by the project lead on 2026-12-31: both corpora are annotated, now and in
future, with the same linguistic instrument.

**Status: PREPARED. No corpus produces with it yet.** Activation, backfill and releases are releases of the project lead, for each corpus on its own.

## 1. What is here

| Path | Content |
|---|---|
| `INSTRUMENT.json` | the instrument: every component with id and content digest, admitted library versions, the two media profiles, what each use rests on |
| `linguistic_annotation/parsing.py` | parser and entity model, held to the bytes of their files |
| `linguistic_annotation/morphology.py`, `rules/morph-post-v1/` | morphological correction `morph_es_3` and the marks of ambiguity |
| `linguistic_annotation/verbal_complex_v3.py` | verbal complexes `corapan3-verbal-complex/v3.1`: *tener que, haber que, volver a, acabar de, empezar a, dejar de*, put before the rules of v2; auxiliaries the parser left apart (*ha · tenido*) given back to their verb |
| `linguistic_annotation/verbal_complex.py` | the rules of `corapan3-verbal-complex/v2`: v3 calls them; the radio's present production has the same file |
| `linguistic_annotation/word_count.py` | word count by form `phs-word-count/v1` (proposed, OD-26 in Studies) |
| `linguistic_annotation/layers.py` | the layers `morph_post` and `verbal_complexes`; the checks before a release carries them |
| `linguistic_annotation/identity.py` | which instrument annotated a document, comparison, what a change makes stale |
| `conformance/` | made-up texts and cases with their reference answers |
| `bundle.py` | `check`, `parser`, `copy`, `seal` |

Python standard library only; spaCy is needed for `parsing.py` alone. No network, no service, no installation: a repository carries the directory.

## 2. One place for changes

1. **Canonical home: CO.RA.PAN**, `contracts/crosscorpus-linguistic-annotation-v1/`, like the other joint contracts. Rules are changed there and nowhere else.
2. Every other copy is made with `python bundle.py copy <repository>/contracts/crosscorpus-linguistic-annotation-v1`, never edited, and pinned by its tree digest
   (crosscorpus-release/v1 section 4) in `config/crosscorpus/contract_pins.json`.
3. A corpus uses the instrument only through an adapter that compares the tree digest with its pin **before** it imports anything. Other bytes: refused.
   The adapter sets `sys.dont_write_bytecode` before it loads `bundle.py` and takes the modules from it: a cache folder inside the directory changes the digest.
4. A change: edit in the home, raise the ids concerned, `bundle.py seal`, `bundle.py check`, `bundle.py parser`, merge, copy, pin. A corpus takes a new version when it is
   ready; until then its old copy goes on working. Neither waits for the other.
   The home is merged first, then the copies: its tests refuse a copy with a digest it does not know.
5. A component's digest covers the files that decide its answers. If a change gives **proven** identical answers (a comment, a speed-up), the older digest is added to
   `same_answers_as` with the proof in the commit; then nothing becomes stale. Changed rules never go there.
6. A rule version needs the scientific qualification of its own that the project lead sets. A green `check` is technical and says nothing about linguistic quality.

## 3. Identity

A document's record (`crosscorpus-annotation-identity/v1`) names profile, components (id and digest) and libraries. New layers carry it as the column
`annotation_identity` (canonical JSON) of the table `morph_post_documents`. For releases made before this contract the record is read from what they hold: `nlp_artifacts`
(radio), `documents.nlp_instrument` (press). They name versions, not digests, and the radio did not record its torch; sealed releases stay as they are.

| Verdict | Meaning | Comparison |
|---|---|---|
| `SAME` | same content, or proven same answers | allowed |
| `NAME_ONLY` | same id and version, content not recorded | allowed, stated |
| `BY_DESIGN` | registered difference between the media profiles | allowed, stated |
| `NOT_RECORDED` | a side does not say | allowed, stated |
| `ONE_SIDED` | only one side carries the layer | **refused** |
| `DIFFERENT` | another instrument | **refused** |

Only the components a use rests on (`uses`) are compared. Two releases with different complexes may still be compared for lemmas.

## 4. What a change makes stale

`identity.updates()` answers per document, in this order:

| Changed | Steps |
|---|---|
| parser, its files, a library that is not admitted, text preparation, sentence policy | `parse` and everything after it |
| entity model | `entities` |
| correction or marks | `morph_post`; also `verbal_complexes`: v3 reads the corrected values (`reads` in `INSTRUMENT.json`; v2 read the parser's) |
| complex rules | `verbal_complexes` |
| word count | `word_count` |

Every step but `parse` and `entities` reads stored tokens: no speech recognition, no parser, no GPU. The version of a later layer never enters the identity of the parser's
artefact. A library version is admitted only after `bundle.py parser` and a comparison with stored annotations gave no difference.

## 5. What differs between the media, and why

| | Radio | Press |
|---|---|---|
| text | recognised speech; filled pauses and non-speech events hidden; split numbers and continuations joined | edited writing in typed units; web residues removed |
| sentences | final marks of the recogniser forced, the parser may add | free, unit by unit |
| tokens in the release | without punctuation, by the tokeniser's flag `is_punct` | with punctuation; a word is `upos != PUNCT` |
| anchors, times, speakers, CORE, BODY, Communicative Distance | the corpus' own | the corpus' own |

These are parameters or adapters, not second implementations. The third row is why the parser's part of speech does not give one word count for both (`phs-word-count/v1`).

**Known, not by design:** in a radio text without any name `ent_iob` is empty; the press and this bundle write `O`. 2,862,426 tokens of `corapan-csd-2026-12-26.001`; the names
themselves do not differ. It ends when the radio adopts the bundle; until then a reader takes an empty value as `O`.

## 6. Never twice

`layers.morph_post()` refuses tokens that carry the layer and an identity that names a correction. The parser's values are never changed. A release carries the layer and its
table only when every document of its corpus is processed. The builder of a release calls `layers.release_problems()` and stops when it names one: missing or repeated
documents, other rules, a document that needs an update to this instrument.

## 7. Backfill

One document is one unit of work: read stored tokens, `layers.morph_post()`, store rows and document row together. `layers.is_current()` says what is done, so a run can be
stopped, repeated and continued, and a second run writes nothing. The corpus' own writer stores; sealed releases are never touched.

## 8. The layer `verbal_complexes`

`layers.verbal_complexes(text_id, tokens, post_rows)` answers for one text (a turn, a unit), from the parser's tokens and the rows of `morph_post` of the same text. It drops the
punctuation itself and leads heads on through it. The corpus writes its own token ids in the place of `*_index` and adds its own links (CORE, BODY, Communicative Distance).

| Table | Rows |
|---|---|
| `verbal_complexes` | one per complex: predicate, finiteness, tense, mood, paradigm, perfect, voice, modal, aspectual, patterns, members with roles |
| `verbal_complex_members` | one per member: position, token, role, evidence |
| `verbal_complex_documents` | one per document, also when it has no complex (`layers.verbal_complex_document()`); refused without `morph_post` of this instrument |

- **The two layers are switched on one by one.** `morph_post` does not need the complexes. The complexes need `morph_post`.
- **Form, not meaning.** Whether *acaba de llegar* is "just arrived" or "finished arriving", and whether *vino cantando* tells the manner, a study decides.
- `modal` and `aspectual` name the innermost verb of a chain; whoever needs all of them reads the members.
- **Not qualified and not applied:** *seguir, llevar, venir* + gerund. They missed the criterion of the review LA-1 (10 of 12; 90 % asked). Like *continuar* and *andar* they are joined only where the parser marks them, which is rarely (2 of 12 in the review). A study of these periphrases needs an annotation of its own. The rules stay in the module as `CANDIDATES`.
- Known fault, without effect on verbs, main verb and tense: a preposition between two verbs that belongs to something else can stand among the members as a particle.
- Left out on purpose, because no reference covers them: *comenzar a, ponerse a, llegar a, terminar de*, *continuar* and *andar* where the parser does not mark them.
- Release check: `layers.complex_release_problems()` beside `layers.release_problems()`.

`qualification` in `INSTRUMENT.json` says for every component what its quality rests on. It is no part of the component's digest: a review changes the statement, not the answers.
