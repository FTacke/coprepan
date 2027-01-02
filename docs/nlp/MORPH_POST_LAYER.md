# The layer `morph_post`: corrected verb morphology and marked ambiguity

**Status: BUILT, NOT ACTIVE (2026-12-31).** Writer, intake wiring, release checks and backfill exist (LA-P2, section 7); every switch
in [`config/scientific/linguistic_layers.json`](../../config/scientific/linguistic_layers.json) is off. No document has the layer and
no release contains it. The project lead wants the permanent take-over by both corpora and has kept activation, backfill and release
as separate operator releases (O-13 in the [master plan](../plans/COPREPAN3_FOUNDATION_MASTER_PLAN.md) §13).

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

A **stand-off layer of the table `tokens`** on its anchor `token_id`: a reader of `tokens` finds its columns beside the parser's,
empty where the layer says nothing. One row only where there is something to say. (Until 31.12.2026 it was built as a table of its
own; Studies' reader, `R/morph_layer_read.R`, refused such a release. Nothing had been written with that form.)

| Column | Meaning |
|---|---|
| `document_id`, `token_id` | anchor; `document_id` is named as in the other CSD tables and holds the `document_version_id` |
| `post_lemma, post_mood, post_tense, post_person, post_number`, `rule_id` | only where a value is corrected |
| `analysis_state` | `KEPT`, `CORRECTED`, `OPEN` (the parser's reading is impossible, the form does not decide) |
| `open_features`, `ambiguity_types` | what the form leaves open (`phs-morph-ambiguity/v1`) |

Where `rule_id` is set, **all five** `post_` values replace the parser's, and an empty one means "no value".

A second table, `morph_post_documents`, has one row per processed document: `document_id`, `correction_id`, `correction_version`,
`correction_sha256`, `bundle_sha256`, `input_sha256`, `n_rows` (0 is valid), `annotation_identity` (which instrument, canonical
JSON; since CPD-0094). So "no row" means
"nothing to say" and never "not processed". **A release carries the layer only when every document with tokens is processed;
otherwise it leaves both out** (the stand-off layer of `tokens` and this table). In the manifest the two layers are named
`morph_post` and `morph_post_documents`; both have the version `morph-post/v1` and the admission status
`ACCEPTED_WITH_LIMITATION` (section 2). A document without tokens has no row in either; a document with `n_rows` 0 has its
document row and no empty part.

`input_sha256` is the content digest of the document's stored token part (`tokens`, layer `token`), the rows the correction read.
Both layer parts also carry the pins of that part (`nlp_fingerprint`, `extraction_payload_sha256`), so a freeze refuses a layer that
rests on another parser artefact than the bound tokens, and the release check compares `input_sha256` with the bound part.

Expected on the release `coprepan-csd-2026-12-26.001`: **852,627 rows** on 30.2 million tokens: 3,352 morphology corrected; 15,993
finite verbs and 2,095 other tokens with the lemma alone corrected; 841,494 with something open; 875 impossible and left as they
are (groups overlap). A backfill that gives other numbers on that stock is wrong. **Reproduced on 31.12.2026** by the code of section 7,
computed in memory over the stored tokens of that release: 852,627 rows, of them 3,352 `CORRECTED`, 875 `OPEN`, 2,095 without a
state (lemma of another token), 846,297 `KEPT`, 8 `NOT_JUDGED`.

## 4. What exists already

Since 2026-12-31 everything here comes from the implementation shared by both corpora ([CPD-0094](../decisions/CPD-0094_one-linguistic-instrument-for-both-corpora.md)):

| Part | Where | State |
|---|---|---|
| Rules, Python code, reference cases | [`contracts/crosscorpus-linguistic-annotation-v1/`](../../contracts/crosscorpus-linguistic-annotation-v1/CONTRACT.md); the rule files in it are `morph-post/v1`, `ed8da1f8…e955` | byte copy from CO.RA.PAN, pinned; never edited here |
| The way in | [`src/coprepan/shared_annotation.py`](../../src/coprepan/shared_annotation.py) | compares the copy with the pin before it imports it; `morph_post()` gives rows and document row of one document from `tokens` |
| Layer registry and switch | [`src/coprepan/linguistic_layers.py`](../../src/coprepan/linguistic_layers.py), [`config/scientific/linguistic_layers.json`](../../config/scientific/linguistic_layers.json) | per layer its tables, inputs, computation and release check; three switches per layer, all off |
| Corpus Supply Database | [`src/coprepan/csd/linguistic.py`](../../src/coprepan/csd/linguistic.py), `press.load_spec(layers)`, `press_incremental`, `release` | rows for new documents, backfill, adding and removing the layer, release selection and freeze gate |
| Operator tool | [`scripts/linguistic_backfill.py`](../../scripts/linguistic_backfill.py) | `plan` (dry run), `introduce`, `backfill`, `remove` |
| Tests | [`tests/test_shared_annotation.py`](../../tests/test_shared_annotation.py), [`tests/test_csd_linguistic_layers.py`](../../tests/test_csd_linguistic_layers.py) | the copy and the refusal of other bytes; 100 documents, resumption, idempotence, unchanged tokens, release, way back, switch off, both paths giving the same parts |

Checked once against the R implementation of Studies: **all 166,265 distinct observations** of both sealed releases give the same
row (99,077 radio, 67,188 press). This second implementation found one fault of the rules (*verse* got the lemma *versar*); it was
repaired at the source before anything was active.

**No second correction.** `refuse_double` stops when the data already carry the layer. Studies refuses its own correction on a
release that states `morph_post`. It reads the layer since its commit `f385f05` (LA-S1, reported by Studies on 31.12.2026; its
reader checks: `docs/decisions/PHS-D040_reading_morph_post.md` there). Tried on 31.12.2026: its `main` (`62c0751`) reads a synthetic
release built by this writer, all 14 layer checks PASS.

## 5. Order

```
nlp_annotation (unchanged)
  -> morph_post            one pass per document over stored tokens
  -> verbal complexes      shared rules (task LA-3): corapan3-verbal-complex/v3.2 reads the tokens and morph_post (section 9)
  -> release               morph_post as columns of tokens (stand-off), the other tables beside it
```

One code path for new documents and for the stock. A new rule version recomputes this layer only. A new parser artefact makes the
layer of that document invalid, because it names its input. Way back: leave the layer out of the next release. **No new parser run**;
sealed releases are not touched.

## 6. Open tasks

Ids are shared with Studies (`docs/architecture/NLP_ROADMAP.md`) and CO.RA.PAN (`docs/nlp/MORPH_POST_LAYER_V1.md`).
**OPERATOR** = a release of its own by the project lead.

| Id | Task | Owner | Needs | Done when |
|---|---|---|---|---|
| LA-P1 | shared implementation, pin, adapter and tests | CO.PRE.PAN | – | on `main`, still imported by nothing productive |
| LA-P2 | writer: calls `shared_annotation.morph_post()` per document, stores rows and document row together, skips what `layers.is_current()` calls done; `layers.release_problems()` stops the release builder; no empty part for a document without a row | CO.PRE.PAN | LA-P1 | **built 31.12.2026** (section 7): 100 documents, conformance passes, a second run writes nothing, `tokens` unchanged by digest. Open: the draft `crosscorpus-release/v1` and its validator name no such table |
| LA-P3 | activation for new documents | **OPERATOR** | LA-P2 | recorded decision |
| LA-P4 | backfill over the stored tokens, one pass for all layers that are ready, resumable by document (expected: minutes on one computer) | **OPERATOR** | LA-P3 | the numbers of §3 on the same stock |
| LA-P5 | first regular release with the layer | **OPERATOR** | LA-P4; LA-S1 in Studies | release checks; Studies reads it |
| LA-9 | `nlp_annotation` uses the shared parser instead of its own annotator | CO.PRE.PAN; activation **OPERATOR** | LA-P2 | no difference to the present annotator on 100 documents |
| **LA-1** | reference sample for verbal complexes, press part: perfect, preterite, passive, *ir a*, *estar* + gerund, and the periphrases the rules miss. It records what the text has, not what a rule found | Studies prepares, project lead reviews; CO.PRE.PAN admits the documents | an addendum to the common review rules, size and criteria fixed before the draw | criteria met. **31.12.2026** (instrument 1.2.0): met for perfect, passive, *ir a*, *estar* + gerund (32 of 32) and for *tener que, haber que, volver a, acabar de, empezar a, dejar de* (25 of 27); *seguir, llevar, venir* + gerund **missed** it (10 of 12). Since 1.3.0 they are applied by the operator's approval LA-11, which is no qualification |
| **LA-3** | first verbal-complex layer of the press with the unchanged rules of CO.RA.PAN (`corapan3-verbal-complex`, already in the shared bundle), **reading the parser's values under v2 as the radio does**, so that one name means one thing in both corpora; corrected values are read from v3 on, in both. Prototype: 30.1 million tokens, about 4 minutes, no error; press-specific is only the conversion of the JSON morphology. No press number on compound tenses is a result before LA-1 | CO.PRE.PAN | LA-P2; may start with rules v2, moves to v3 with LA-2 | same rule digest as the radio; LA-1 met. **Built** with v3.1, all switches off (section 9) |
| LA-2 | rules for *tener que, haber que, volver a, acabar de, empezar a, dejar de* (0 % formed today) and *seguir / llevar / venir* + gerund (1–3 %) | CO.RA.PAN | end of HISTORIC | rules v3. **31.12.2026:** v3.2 (bundle 1.3.0) holds all of them: the first six qualified, *seguir / llevar / venir* + gerund by the operator's approval LA-11 |
| LA-4 | word count by form as a **second** named count: curly quotation marks, dashes, `%` and `$` are tagged as symbols and count as words today, 1.24 % of the press words, 0.7 to 2.0 % by country. Existing columns and collection targets stay on their present count | project lead decides, then CO.PRE.PAN | OD-26 in Studies | the vectors of the proposal pass; both counts in the release. **Built** 02.01.2027, every switch off (section 11) |
| LA-5 to LA-8 | *o sea* as a fixed expression (about 490 in the press); lemma of verbs with pronouns; list of markers; pronouns that are not reflexive | Studies | – | arrive as a new version of the shared bundle; here only the copy and its pin change |

Recommended order: LA-P1, LA-P2, then the operator releases; LA-1 is prepared beside them; LA-3 after LA-P2. The press does not
wait for the radio, except for LA-2.

## 7. Runbook: activation, backfill, release, way back

**None of these steps is released.** Each needs the project lead's decision for exactly that step (LA-P3, LA-P4, LA-P5).

### How it is built

- **One computation.** `linguistic_layers` computes a layer from stored rows of a document. The incremental intake calls it for a new
  document **where the document enters the Corpus Supply Database** (`csd/press_incremental`), not in `nlp_annotation`: `token_id`
  exists only there. The backfill calls it over the stored token parts. Both give the same parts (tested).
- **What a chain carries** is said by its own `CORPUS_SPEC.json`. Adding or removing a layer (its stand-off columns and tables) is a
  declared specification change in its own step, never a side effect of an intake.
- **Join cost.** A reader of the consumer table `tokens` joins the layer's parts also when it reads none of its columns (DuckDB does
  not drop the join). The layer is sparse (about 0.86 million rows on 30.4 million tokens, section 8) beside the NER layer that is
  joined already, one row per token; not measured. Studies narrows the table where it does not need the columns
  (`morph_set_aside`).
- **The switch** has three entries per layer: `new_documents`, `backfill`, `release`. An entry is `null` or

  ```json
  {"decision": "CPD-nnnn", "components": {"morphology": "<sha256>", "ambiguity": "<sha256>"}}
  ```

  with a decision recorded under `docs/decisions/` and the digests of the pinned `INSTRUMENT.json`. Other rule bytes than the decided
  ones: the switch is off until decided again. No environment variable or command-line option turns one on.
- **Where the switch is read:** from the checkout that runs. The publisher task runs from the primary checkout, so a committed switch
  takes effect there at its next cycle.

### Before the first write

1. `python scripts/linguistic_backfill.py plan --store <workspace>/csd/store --index <workspace>/csd/index.sqlite --compute 2000`
   (dry run, writes nothing). Expect `documents_to_do` = documents with tokens and `failed` empty.
2. Rehearse on a **copy** of the store and its work index: steps 4 to 9 there. Done once on 31.12.2026 (below); repeat it if
   code, rules or stock have changed materially. `csd_press copy-store` is **not read-only on its source**: it takes the store's
   writer lock and so blocks the intake while it copies. Without `--state` it verifies every frozen state, which is far slower than
   the copy (8 of 568 states took 14 minutes; copying 3.9 GB took 66 s).
3. A verified backup copy of the store is newer than the last state (`csd_press preserve-status`).

The interpreter is the one of the gates (it has `pyarrow` and `duckdb`).

### Activation for new documents (LA-P3)

4. Record the decision, set `morph_post.new_documents`, run the gates, merge. Until step 5 the cycle reports
   `pending_introduction` and writes no layer rows.
5. `python scripts/linguistic_backfill.py introduce --store <...> --index <...> --state w-<time>-layers` adds the empty layer and its
   document table to the chain. From the next intake on, new documents have their rows. Check the cycle's report:
   `linguistic.failed` is empty.

### Backfill (LA-P4)

6. Set `morph_post.backfill` (decision), merge. The backfill holds the store's writer lock for its whole run (measured: 22.5
   minutes for `morph_post` and the verbal complexes), longer than the 15 minutes between two cycles: stop the publisher and cycle
   tasks for it, and keep clear of the compaction and backup windows of the CSD tasks.
7. `python scripts/linguistic_backfill.py backfill --store <...> --index <...> --state w-<time>-backfill --workdir <workspace>/csd/backfill`
   (`--max-documents N` for slices). An interrupted run is repeated with the same `--state` and `--workdir`; written parts are not
   computed again. A second run after completion writes nothing.
8. Check: the report has `failed` empty, `remaining` 0 and `token_parts_unchanged` true (`documents_done` and `documents_to_do`
   in it are the values from **before** the run: read `remaining`); `csd_press verify --store <...> --state <new state> --full`;
   the rows of §3 on the same stock.

`introduce` may be skipped when the backfill comes at once: the backfill adds the layer itself.

### Release (LA-P5)

9. Set `morph_post.release` (decision). `csd_press freeze --store <...> --from-state <state> --release-id <id> --decision-id
   CPD-nnnn --by <name>` takes the layer only if the switch is on **and** every member with tokens
   has a current document row computed on the bound tokens; otherwise the layer and its document table are left out and
   `readings.linguistic_layers` of the release says why. `freeze` also refuses a release that binds an incomplete layer.
10. Before the first such release: the release's data dictionary (supplements) needs the new columns.

### Way back

| To undo | Do | Effect |
|---|---|---|
| the layer in releases | `release` to `null` | the next release leaves the layer and its document table out |
| rows for new documents | `new_documents` to `null` | the chain keeps the layer; new documents get none; releases leave the incomplete layer out |
| the layer in the chain | `linguistic_backfill.py remove --state <new> --decision CPD-nnnn` | a new state without it; the parts stay stored, unbound; no other part changes |
| the code | **first** `remove`, then revert | code without LA-P2 refuses a head that carries the layer (specification mismatch) |

A compute failure of one document never stops the intake: the document is taken in without the layer and named in
`linguistic.failed`; the layer is then incomplete until a backfill completes it.

### Limits

- `csd_press build` (the full builder from the ledger) carries no layer and does not continue a chain that does. A work index built
  anew by `increment` begins with the layers whose `new_documents` switch is on.
- A new rule version (another component digest) makes the stored rows stale: decide the switch again, then backfill.
- A further layer is one more entry in `linguistic_layers.LAYERS`. A layer that reads other stored tables than the tokens needs them
  read in `csd/linguistic._computed`, which refuses one until then. The verbal complexes are such an entry (section 9).

## 8. Size and cost (31.12.2026)

Read only, from the real store (head `w-20261230T231201`), one process at low priority while a publisher canary ran. **E** marks an
extrapolation or an estimate; everything else is measured or counted.

| | Value |
|---|---|
| documents / tokens of the head | 48,471 (all with tokens) / 30,388,764 |
| rows of `morph_post` | 858,418 (release of 26.12.: 852,627) |
| rows of `morph_post_documents` | 48,471 |
| recorded annotator instruments | one, accepted by the bundle, all 48,471 documents |
| documents that cannot be computed | 0 |
| time, computing the whole stock in memory | 145 s, plus 24 s to read the head; peak memory 2.0 GB |
| time, a whole backfill | **E** under 10 minutes: writing the parts about 25 s (2,000 documents: 1.0 s), one full freeze about 20 s (the release freeze of 627,697 parts took 15.2 s); index update and `verify --full` not measured |
| new data objects / segment catalogues | **E** 12 MB / 16 MB (2,000 documents written to a scratch store: 0.49 / 0.64 MB); today bound segments 822 MB, catalogues 1,314 MB |
| bound parts | **E** 633,095 -> about 730,000 (+15 %): every later freeze carries and records that many more; the work index gets as many rows |
| per later intake | two more segments; **E** about 0.6 MB per 1,000 new documents |
| form of the measured figures | measured with the layer as a table of its own; as a stand-off layer of `tokens` the rows, values and content digests are the same, each part also binds its token part id; not measured again |
| backup copies of the store | copy the new files once; the verification register (`EVIDENCE.jsonl`) grows with the new parts, not measured |
| Observatory export | reads `documents` and `relations` only; a backfill state is a new state for its composition cache, figures unchanged (read in the code, not run) |

### Rehearsal on a copy (31.12.2026): measured

Both layers on a copy of the head `w-20261230T231201` (48,471 documents, 30,388,764 tokens), switches set only in a throwaway
checkout; `introduce`, backfill, second run, `verify --full`, freeze of a release of the copy and its verification all passed,
`failed` empty, `remaining` 0, `token_parts_unchanged` true, the second run wrote nothing. These figures replace the estimates above
and in section 9. Not covered: new documents through an intake (LA-P3), interruption and resumption, `remove`, the Studies reader on
this release, the data dictionary.

| | Measured |
|---|---|
| `morph_post` rows | head 858,418; documents of release `coprepan-csd-2026-12-26.001` 852,627, all counts of §3 reproduced |
| verbal complexes `v3.2` / members | head 2,927,723 / 3,358,476; release 26.12. documents 2,906,887 / 3,334,574 |
| time | introduce 23 s; **backfill 1,349 s**; `verify --full` 636 s; freeze 66 s; verify of the release (evidence reused) 31 s; together about 35 minutes |
| peak memory | up to 4.3 GB working set, 5.9 GB private (`verify --full`); backfill 3.5 / 5.4 GB |
| bound parts | 633,095 -> 875,298 (+38 %) |
| new in the store | 125 segments (108 MB), 250 catalogue files (40 MB); **each new state about 20 MB** |
| a supplementing backup | 396 new files, 208 MB, plus the grown registry files (from a file comparison; no backup run) |
| work index | 1,538 -> 1,784 MB |
| verification register of the copy | `EVIDENCE.jsonl` 269 -> 633 MB across `verify --full` and freeze (probably the former) |

## 9. The verbal complexes (`corapan3-verbal-complex/v3.2`): built, partly qualified, partly approved, OFF

Instrument `crosscorpus-linguistic-annotation/1.3.0` (bundle `fc81fdbb…`, complex component `c85ebde1…`, CO.RA.PAN commit
`4c77f493`). What the rules rest on, per group (`INSTRUMENT.json` `approval`; CONTRACT.md sections 8 and 9):

| Group | Expert's review LA-1 | May be used because |
|---|---|---|
| *haber* and *ser* + participle, *ir a* + infinitive, *estar* + gerund | met (32 of 32) | qualified |
| *tener que, haber que, volver a, acabar de, empezar a, dejar de* | met (25 of 27) | qualified |
| *seguir, llevar, venir* + gerund | **missed** (10 of 12; an earlier form of the rules) | **approved by the operator** (LA-11, 31.12.2026) for the general annotation; **not qualified** |

The approval is recorded in the bundle (`approval.verbal_complexes.groups.gerunds.operator_approval`) and in CO.RA.PAN's D245,
supplement 3; it does not cover activation, backfill, release or a study of these constructions. Its limits, from the bundle: no
figure holds for a single country; *venir* + gerund can be a movement, and every link a rule made carries a note; **a study of
these constructions validates its own passages**. `evidence` of a member says who joined: `dependency` the parser, `construction` a
rule. Known faults, per the bundle: where the parser itself joins *sigue siendo*, *sigue* is named as the main verb; a preposition
between two verbs that belongs to something else can stand among the members as a particle. 1.1.0 (candidate) and 1.2.0 (without the
gerunds) were never merged here. Code and tests read version and digests from the pinned `INSTRUMENT.json`, so a successor arrives
as a copy and a pin; a switch then has to name the new digests, stored complexes of the old rules count as not current, and the
Studies reader, which names the version it reads, has to follow.

- **Tables:** `verbal_complexes` (anchor `complex_id`), `verbal_complex_members` (`complex_id`, `member_position` from 0),
  `verbal_complex_documents`. Columns as in CO.RA.PAN's extension (`release_analysis/verbal_complexes.py`), with `unit_id` for the
  turn, `*_token_id` for every index, and without the radio's turn, contribution-unit, core and CD columns. A text of the rules is
  one unit; `complex_id` is `<unit_id>:VC<index of the predicate in the unit>`.
- **Layer names**, as the radio's and as Studies reads them (PHS-D042): one layer `vc` spread over `verbal_complexes` and
  `verbal_complex_members`, and `verbal_complex_documents` for the document table, all of version `corapan3-verbal-complex/v3.2`. The
  press specification allows one layer in several tables only as the base layer of each.
- **Reads:** the stored tokens and the `morph_post` rows of the same tokens. The stored tokens carry no `is_punct`; the press states
  it as "every character is Unicode punctuation" (held against all tokens of the bundle's reference parses, where it agrees).
- **Switch:** three of its own, `components` with `morphology`, `ambiguity` and `verbal_complexes`. It counts for a use only
  where `morph_post` is on for that use. A chain takes it only beside `morph_post`, and `morph_post` cannot be removed under it.
- **Release:** its admission status is `ACCEPTED_WITH_LIMITATION`, as `morph_post`'s: the layer is admitted with the limits above
  (`PRODUCTION` is not used here; `PROVISIONAL` would contradict the approval for the general annotation). The release manifest
  states version and status only; who approved what is in the pinned instrument. A release takes the layer only with the `release`
  switch, only with `morph_post`, all or nothing. **Whether the pinned rules may be used** is asked of the bundle
  (`approval.refusal`): its release check refuses the layer otherwise, and no switch counts. A change of status of parts already
  bound is a `remove` and a `backfill` (`csd_press restate-status` refuses a layer spread over several tables; the parts are
  computed from the stored tokens).
- **A failure** in the complexes of a document leaves the document and its `morph_post` in place and is named.
- **Measured** with `v3.1`, **not again with `v3.2`** (31.12.2026, read only, computed in memory; section 8 is `morph_post` alone):
  `v3.2` joins the gerund periphrases, so its counts differ and are **not measured**. Release
  `coprepan-csd-2026-12-26.001` **2,919,710 complexes** and **3,334,450 members** in all 48,064 documents, no failure; the head's
  further 407 documents (`w-20261230T231201`) 20,923 and 23,899. (The candidate `v3`, which also joined the gerund periphrases, gave
  2,906,916 and 3,334,607: two verbs are now two complexes.) Computing both layers over the release took 608 s on one thread at
  below normal priority. Size and write time were measured with `v3` and not again: 2,000 documents written to a scratch store,
  4.1 MB objects and 1.0 MB catalogues, 4.7 s; **E** about 100 MB and 23 MB for the head, about 145,000 further bound parts (with
  `morph_post` about +38 % over today), a backfill of both layers 15 to 20 minutes.

## 10. The lemma layer L1 (`phs-lemma-l1/v1`): sealed with 1.4.0, OFF

`crosscorpus-linguistic-annotation/1.4.0`, sealed 2027-01-02 (CONTRACT.md section 10). Rules, tables, states and the release check
are the bundle's; `coprepan.shared_annotation.lemma_l1()` only translates the names of the columns.

- **Layer:** a sparse stand-off layer `lemma_l1` of `tokens` (`l1_lemma`, `l1_rule`, `l1_state`) and the table `lemma_l1_documents`.
  The parser's `lemma` and `post_lemma` are never written; the effective lemma is `l1_lemma`, else `post_lemma`, else `lemma`.
- **Reads:** the stored tokens and `morph_post` of the same tokens. A release or a state takes it only beside `morph_post`.
- **Switch:** three of its own, `components` with `morphology`, `ambiguity` and `lemmas`; all are `null`. The sealed bundle admits the
  rules (the groups no expert's review covered, `CLITIC_HOST`, `ACCENT`, `MARKER`, `NO_INFINITIVE`, by the project lead's approval);
  switching a use on is a release of its own. A rule switched off is part of the sealed instrument, not a setting here.
- **Not measured** on the press stock in this build: size, parts and time of a backfill. Rule applications in the release
  `coprepan-csd-2026-12-26.001` (computed from grouped counts): about 196,000 tokens (`CLITIC_OFF` 101,871, `TABLE` 75,847,
  `APOCOPE` 15,222, `CLITIC_HOST` 2,632, `NO_INFINITIVE` 231, `MARKER` 135, `ACCENT` 4); 1,176 ambiguous, 15 open.

## 11. The word count by form (`words_by_form`, `phs-word-count/v1`): built, OFF

A **second, named count**, not a linguistic correction. It replaces no denominator: `counted`, `tokens_counted`, collection targets,
attainment, quota and quarters stay on the count they have. The contract is `contracts/WORD_COUNT.md` in `panhispanic_studies`; the
rule is the bundle's `linguistic_annotation/word_count.py` (CONTRACT.md section 11), used only through
`coprepan.shared_annotation.words_by_form()`.

- **Column:** `documents.words_by_form` (integer): the parser tokens of the BODY units whose written form holds a letter or a digit,
  whatever their part of speech. A value for **every** document, 0 where there is none; acceptance stays a filter of the reader.
- **Layer:** a stand-off layer of `documents`, with no table of its own. Its metadata name the rule, the SHA-256 of the vector file
  `conformance/word_count.csv` and, as pins, the parser artefact. It states no input digest: the intake drops a document's part when
  its tokens, units or documents row change, and the release check computes every value again from the bound parts.
- **Switch:** `words_by_form` in `linguistic_layers.json`, `components` with `word_count`; all three uses `null`. With it off, states,
  specification and types are those without the layer (tested).
- **A release carries the column for every document or not at all** (`readings.linguistic_layers.words_by_form` says why not). A
  reused document without a value (introduced but not backfilled, or taken in while the switch was off) leaves the column out. The
  full rebuild (`press_build`) knows no layers and writes no column.
- **Steps** (`scripts/linguistic_backfill.py --layer words_by_form`): `introduce`, `backfill`, `remove` as for the other layers, each
  with its own release of the project lead. None has been run.
- **Measured** (2027-01-02, read only, computed in memory over `coprepan-csd-2026-12-26.001`): 48,064 documents, **24,234,860** words by
  form beside 24,539,136 `tokens_counted`; 41 s for one pass. A release computes it twice (selection and freeze).
- **Observatory:** the composition states it as `words_by_form`, beside `body_words`, or not available
  ([export contract](../architecture/OBSERVATORY_EXPORT_CONTRACT.md) section 4).
- **Not decided here:** the column in a release, and a study's use of it as a base of rates (OD-26 in Studies).
