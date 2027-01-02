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
| `linguistic_annotation/verbal_complex_v3.py` | verbal complexes `corapan3-verbal-complex/v3.2`: *tener que, haber que, volver a, acabar de, empezar a, dejar de* + infinitive and *seguir, llevar, venir* + gerund, put before the rules of v2; auxiliaries the parser left apart (*ha · tenido*) given back to their verb |
| `linguistic_annotation/verbal_complex.py` | the rules of `corapan3-verbal-complex/v2`: v3 calls them; the radio's present production has the same file |
| `linguistic_annotation/lemmas.py`, `rules/lemma-l1/` | the lemma layer `phs-lemma-l1/v1` (section 10): the qualified rules of Studies (`tools/nlp_dev/lemmas.py`), their tables |
| `linguistic_annotation/word_count.py` | word count by form `phs-word-count/v1`, a second, named count (section 11) |
| `linguistic_annotation/layers.py` | the layers `morph_post` and `verbal_complexes`; the checks before a release carries them |
| `linguistic_annotation/identity.py` | which instrument annotated a document, comparison, what a change makes stale |
| `linguistic_annotation/approval.py` | may a component be used: qualification, AI evaluation and operator's approval kept apart (section 9) |
| `conformance/` | made-up texts and cases with their reference answers |
| `bundle.py` | `check`, `parser`, `copy`, `seal` |

Python standard library only; spaCy is needed for `parsing.py` alone. No network, no service, no installation: a repository carries the directory.

## 2. One place for changes

1. **Canonical home: CO.RA.PAN**, `contracts/crosscorpus-linguistic-annotation-v1/`, like the other joint contracts. Rules are changed there and nowhere else.
2. Every other copy is made with `python bundle.py copy <repository>/contracts/crosscorpus-linguistic-annotation-v1`, never edited, and pinned by its tree digest
   (crosscorpus-release/v1 section 4) in `config/crosscorpus/contract_pins.json`.
3. A corpus uses the instrument only through an adapter that compares the tree digest with its pin **before** it imports anything. Other bytes: refused.
   The adapter sets `sys.dont_write_bytecode` before it loads `bundle.py` and takes the modules from it: a cache folder inside the directory changes the digest.
   A candidate (id `…-candidate`) is handed only to a **working branch**, and only with `--candidate`; it refuses everything that needs an approval (section 9).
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

**The radio's text preparation.** From 1.4.0 the radio produces with `punct_2` alone (marks and capitals on the recogniser's words, without the GPU text repair; CO.RA.PAN D248). The profile states its identity (model
files, settings, guards, port) and the bundle checks that the digest is that of these parts. Under `earlier` it names the text the releases before were prepared with:

| Pair | `text_preparation` |
|---|---|
| a release made before against the press | `BY_DESIGN`, as it was |
| two releases made before | `SAME` |
| a release made before against a `punct_2` text | `DIFFERENT`, refused |
| a parse of an earlier text asked for a layer of this instrument | `parse` is due; no layer is derived or released on it |

A release that holds both texts is therefore not comparable with anything, and no layer of this instrument can go into it. Sentence ids of a `punct_2` parse are positions in another segmentation: they are never carried
over from a release made before. Press text is never prepared with `punct_2`: the bundle holds no punctuation model, and the press profile does not name it.

## 4. What a change makes stale

`identity.updates()` answers per document, in this order:

| Changed | Steps |
|---|---|
| parser, its files, a library that is not admitted, text preparation, sentence policy | `parse` and everything after it |
| entity model | `entities` |
| correction or marks | `morph_post`; also `verbal_complexes`: v3 reads the corrected values (`reads` in `INSTRUMENT.json`; v2 read the parser's); also `lemmas` |
| lemma rules, their tables, a rule switched off | `lemmas` |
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
- ***seguir, llevar, venir* + gerund: approved by the operator, not qualified by an expert.** An earlier form of the rules missed the criterion of LA-1 (10 of 12; 90 % asked), and this result stands. Two
  independent language models and a third for their differences judged 444 fresh passages (protocol `gerund-net-benefit/1` in Studies): precision *seguir* 100 % (lower limit 86), *llevar* 99.9 % (93),
  *venir* 96.4 % (88); the parser alone finds about 1 in 100. On this ground the project lead approved the rules for the **general** annotation (LA-11, 2026-12-31). No figure holds for a single
  country, and the estimated number of wrong links is no upper limit. **A study of these constructions validates its own passages, *venir* above all.**
- **Origin of a link.** `evidence` of the member: `dependency` the parser, `construction` a rule of v3, `adjacency` or `rule` the others. Every *venir* joined by the rule carries the
  note `venir + gerund: course or movement, the form does not decide`: a study of *venir* looks at the passages itself.
- Known fault of v2, unchanged: where the parser itself joins *sigue siendo*, *sigue* is named as the main verb.
- Known fault, without effect on verbs, main verb and tense: a preposition between two verbs that belongs to something else can stand among the members as a particle.
- Left out on purpose, because no reference covers them: *comenzar a, ponerse a, llegar a, terminar de*, *continuar* and *andar* where the parser does not mark them.
- Release check: `layers.complex_release_problems()` beside `layers.release_problems()`.

`qualification` in `INSTRUMENT.json` says for every component what its quality rests on, in words. It is no part of the component's digest: a review changes the statement, not the answers.

## 9. Five statements that are never one

| | Where it stands |
|---|---|
| A. Did an expert's review meet its criterion, for each group of rules | `approval.<component>.groups.<group>.qualification`: `MET`, `MISSED`, `NOT_REVIEWED`, with `basis` |
| B. What language models found | `…ai_evaluation`; it never makes a group usable |
| C. Did the project lead take a group over in spite of A | `…operator_approval`: decision, date, scope, what is not in it; `limits` |
| D. Is the version technically sound | `bundle.py check` and `bundle.py parser` |
| E. Does a corpus produce with it | the switch of that corpus; **never stated here** |

**One question, one function.** `approval.refusal(instrument, "verbal_complexes")` answers whether the rules may be used, and why not. The writers of both corpora and the reader in Studies ask it (Studies in R; the cases in
`conformance/approval.json` bind both). It refuses a candidate, another rule version, the same version with another digest, a group without an approval, an unknown word. An approval names the digest of the component;
`bundle.py seal` never writes it, so a changed rule is not approved until somebody approves it. `layers.complex_release_problems()` asks it as well.

## 10. The lemma layer `lemma_l1`

`phs-lemma-l1/v1` is part of the Core Corpus Annotation. It corrects lemmas by seven named rules (`ACCENT`, `APOCOPE`, `CLITIC_HOST`, `CLITIC_OFF`, `MARKER`,
`NO_INFINITIVE`, `TABLE`) from closed tables and the lexicon of `morph_es_3`. It decides forms, never meanings or functions.

| Table | Rows |
|---|---|
| `tokens`, stand-off layer `lemma_l1` | only where a rule says something: `l1_lemma`, `l1_rule`, `l1_state` |
| `lemma_l1_documents` | one per document, also with no row: `lemma_id`, `lemma_sha256`, `correction_sha256`, `input_sha256`, `n_rows`, `annotation_identity` |

- **Nothing is written over.** The effective lemma of a token is `l1_lemma`, else `post_lemma`, else the parser's `lemma`. A reader says which it took.
- **States.** `CHANGED`; `AMBIGUOUS` (no lemma is given: `l1_rule` is `AMBIGUOUS` where the form allows several, and `NO_INFINITIVE` where the neighbouring words
  speak against the verb that rule would give); `OPEN` (a case the tables do not decide, `l1_rule` `OPEN`); `WITHHELD` (the rule is switched off: what it would
  have changed stays visible).
- **`NO_INFINITIVE` beside its neighbours.** Most forms it meets are also a noun (*pase*, *saque*) or a word of another language (*are*, *use*): the guard of the
  lexicon says which. Such a form gets its verb only where the word before or after in the same sentence allows a finite verb (`lemmas.verb_place()`: "que", "no",
  a pronoun before; an object after; no noun, determiner or preposition before). A foreign word needs Spanish grammar beside it. Elsewhere the lemma stays as it
  was, which is visibly no infinitive.
- **Input.** `layers.lemma_l1()` reads every token of a document in stored order, the parser's lemma and `post_lemma`, and the document row of `morph_post`. It needs
  `morph_post` of this instrument for the same parser output and refuses its own layer as input. The first word of a sentence matters for nouns and adjectives only:
  a capital inside a sentence may be part of a name and stays. `NO_INFINITIVE` also reads the neighbouring token of the same sentence and its part of speech.
- **Verbal complexes** keep reading the parser's lemma and `post_lemma`, not this layer.
- **A rule switched off** is `components.lemmas.rules_off` in `INSTRUMENT.json`, never a setting of a corpus. It changes the component's digest and with it the
  instrument: both corpora get it from the same sealed version, stored layers become stale, and an approval given for the other set no longer counts.
- **Release check:** `layers.lemma_release_problems()` beside `layers.release_problems()`: every document of the release, one rule set, current identities, an approval. A reader admits the layer only with the approval of the
  instrument it pins and with that instrument's digest of the component; it computes no lemma itself.
- **What the rules rest on** is stated per group in `approval.lemmas`: an expert's review for `TABLE`, `CLITIC_OFF`, `APOCOPE`; for `CLITIC_HOST`, `ACCENT`,
  `MARKER` and `NO_INFINITIVE` a check by language models, which qualifies nothing, and the project lead's decision to take them (Studies
  `docs/nlp_dev/VALIDATION_L1_AI.md`). Known faults of `NO_INFINITIVE`: a mis-transcribed word can still get a verb, and *véngase* gets *vengar* for *venir*;
  where its neighbours do not speak for a verb, a real repair is held back and the row says `AMBIGUOUS`.

## 11. The word count by form

`phs-word-count/v1` is a **second, named count**. It replaces no denominator, no collection target and no count of a sealed release.

> A **word** is a unit whose written form holds at least one letter or one digit (Unicode general categories `L*` and `N*`): `word_count.counts_as_word()`.

| | Unit | Population |
|---|---|---|
| radio | the ASR word (`word_id`) with a parser token; it counts when one of its tokens does | CORE v3 |
| press | the parser token, whatever its part of speech | BODY units of every document; acceptance stays a filter |

- **Names of the counts, never one column:** `words_by_form` (this one); `counted` / `tokens_counted` (the count of each corpus until now); `core_v3_words` (size of the radio
  corpus, including words the parser never saw).
- **Not counted:** quotation marks, dashes, ellipsis, `%`, `$`, `€` standing alone, emoji, invisible signs. **One word:** abbreviations, numbers in digits, `5%` in one token,
  hyphenated forms, addresses. The rule never splits or joins: what a token is, the tokeniser decides; what a spoken word is, the recogniser.
- **Limits of comparison.** An ASR word is not a written token: the radio counts repetitions, restarts and self-repairs, and not the filled pauses hidden from the parser.
  Speech says *por ciento* or *dólares* where print writes a sign.
- **Recommended use.** For rates that compare radio and press, take `words_by_form` of the population the hits come from, and say so; keep the count a study began with, and
  report both when it changes. Releases, collection targets and published results keep their counts.
- **Reference answers:** `conformance/word_count.csv`. Column in a release, base of rates and display are decisions of their own (OD-26 in Studies).
