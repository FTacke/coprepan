# Non-BODY content and storage of press release 2

Audit of 2026-12-24 for `coprepan-csd-2026-12-22.001` (47,091 documents, 24,220,450 BODY words). Read only, on a local,
verified, minimised package of the release (847,145,167 bytes, 3,436 files). No release, definition, membership, table or
annotation was changed. MB and GB are decimal. This is a technical measurement with a recommendation, not a scientific
validation and not a decision.

## Result

1. **Non-BODY content is large as raw text and small on disk.** 8,026,253 blocks (180 million characters) are outside the
   article text. Removing every one of these rows would save 38.2 MB, 4.5 % of the package.
2. **It is mostly the same page furniture printed again.** 235,203 distinct texts account for the 8 million blocks.
3. **It cannot be split reliably into content classes today.** Only 1.8 % of the blocks are classified by a stored fact or a
   reason the extractor recorded; the rest rests on text rules written for this audit.
4. **The relevant issue is hand-over, not storage.** The block texts hold e-mail addresses, some rendered reader comments,
   embedded third-party posts and injected gambling links.
5. **Recommendation: keep the structure as it is.** No rebuild, no new release, no reprocessing.

## 1. What is counted

| quantity | value |
|---|---|
| blocks with `block_role = non_body` | 8,057,831 |
| of which typed, in-scope captions | 31,578 (18,533 documents) |
| **outside every text type (out of scope)** | **8,026,253 blocks, 180,491,987 characters** |
| body blocks, for comparison | 662,741 blocks, 151,485,199 characters |

`non_body` therefore does **not** mean "out of scope": typed captions carry that role. Select text by `text_type`.

The counted text is `block_text` (as extracted, white space folded, Unicode code points). Each block is stored in one row;
47,091 documents have at least one. In-scope text is stored again, normalised, in `unit_text.nt_text` and once more as
tokens. Out-of-scope blocks have no tokens, sentences or entities.

**Repetition.** 96.5 % of the non-BODY blocks repeat a text already present for the same outlet. Keeping each distinct text once
per outlet would leave 11.3 % of the characters.

**Per article** (non-BODY, captions included):

| | median | 90th percentile | 99th percentile | maximum |
|---|---:|---:|---:|---:|
| blocks | 134 | 290 | 1,015 | 1,098 |
| characters | 3,156 | 7,079 | 18,007 | 26,963 |
| per BODY character | 1.15 | 3.08 | 7.86 | |

No single block is large (the longest has 3,239 characters). The weight is concentrated by outlet: `gt_prensa_libre` has
3.3 % of the documents and 19.4 % of the non-BODY blocks (long menus and filter lists). By country the median article
carries 45 blocks (Panama) to 1,005 blocks (Guatemala).

**E-mail addresses** (plain form only): in non-BODY blocks of 13,606 documents, 487 distinct addresses; 11,817 of those
documents hold only addresses that occur in 50 documents or more (contact lines, judged by frequency). Body blocks of 338
documents hold an address. Phone numbers, handles and personal names were not counted.

## 2. What the blocks are

The store keeps, per block, the element kind, its position, its text and, for 1.1 % of the non-BODY blocks, the reason the
extractor gave for not taking it. It keeps no HTML class or container. The classes below come from those facts where they
exist and otherwise from text rules. The sample column counts how many sampled blocks of the class really were of that
class (410 masked blocks, one reader, no second reading): it indicates how good a rule is, it is not a corpus estimate.

| class | % of blocks | % of characters | basis | sample |
|---|---:|---:|---|---|
| navigation and site furniture | 70.9 | 41.8 | rule (frequency) | 40/40 |
| headline of another member article | 3.8 | 14.3 | equality with its title | 20/20 |
| headline-like line, repeated or single | 3.4 | 13.1 | rule | 33/46 |
| page controls, sharing, player | 4.4 | 2.2 | rule, recorded reason | 14/14 |
| newsletter, subscription, account, app | 3.9 | 4.5 | rule, recorded reason | 17/18 |
| date, time, reading time | 2.3 | 2.3 | rule, recorded reason | 10/12 |
| related-article markers, topic and tag lists | 2.5 | 2.1 | rule, recorded reason | 24/24 |
| footer, legal, contact | 1.5 | 4.3 | rule | 14/15 |
| advertising labels and links (no ad copy seen) | 1.1 | 0.7 | rule, recorded reason | 12/12 |
| byline and editorial credit | 0.9 | 0.8 | rule, recorded reason | 12/16 |
| captions: typed, other figure captions, credits in other markup | 0.6 | 2.7 | tag, rule | 37/42 |
| social-media embeds (third-party posts) | 0.1 | 0.8 | rule, recorded reason | 12/12 |
| comment forms and counters | 0.4 | 0.6 | rule | 10/10 |
| reader comments (lower bound: 156 blocks) | 0.002 | 0.01 | rule | 10/10 |
| injected gambling links (8,500 blocks, nearly all one outlet) | 0.1 | 0.04 | rule | read: spam, 3 false |
| repeat of the article's own title or body | 0.2 | 0.9 | equality | |
| recurring site text of unknown kind, unidentified text | 3.1 | 7.0 | | unclear |
| no letters or digits | 0.6 | 0.03 | | |
| possible untyped subtitle, subheading or article text | 0.3 | 1.9 | rule | 13/56 |

Findings that concern the article text itself:

* **Captions** in other markup than a figure caption are not typed. The 7,365 found by cue words are an incomplete set.
* **Standfirsts.** Some sentences between title and body look like untyped subtitles (7 of 20 sampled from 17,822 candidates).
  Their number is unknown.
* **Subheadings** appear to be lost rarely (2 of 20 sampled candidates); not quantified.
* **Article text** appeared among sampled non-BODY blocks (information boxes, a quotation, a recipe step). How much body text
  the selection misses was **not measured**; no block was compared with its raw page.
* **Spam.** No in-scope text matched the unambiguous gambling-spam terms. 86 of 774,920 matched a wider word list (ordinary
  words included); not all were read. Two lines in one `gt_elsiglo` document describe a betting offer: promotional article
  text, and whether such text belongs to the population was not examined.

## 3. Storage

| part of the package | MB | share |
|---|---:|---:|
| token layer | 340.3 | 40.2 % |
| `unit_text` | 151.9 | 17.9 % |
| `block` layer | 83.5 | 9.9 % |
| entity layer | 45.1 | 5.3 % |
| other data objects | 122.5 | 14.5 % |
| catalogue (part lists and headers) | 90.9 | 10.7 % |
| provenance files, release files, other | 13.0 | 1.5 % |

What leaving something out would save (the six large layers rewritten completely with the same writer settings):

| variant | MB saved | share | note |
|---|---:|---:|---|
| text of all out-of-scope blocks, rows kept | 10.9 | 1.3 % | dictionary and zstd already remove about 94 % |
| all out-of-scope rows (`block` and `unit`) | 38.2 | 4.5 % | a different `unit` table, so a new projection |
| the whole `block` layer with its catalogue | 90.7 | 10.7 % | loses the only copy of the non-BODY text |

The larger duplications are technical: hashes and normalisation record in `unit_text` (91.5 MB, 10.8 %), in-scope text held in
two layers (53.7 MB), `token_id` in two layers (34.6 MB each). Removing columns was not tested against the contract, the
reader or the verifier; these are size statements only.

By purpose: 403.9 MB (47.7 %) serve analysis of the BODY, 92.2 MB (10.9 %) later questions (entities, other text types,
metadata, dates, reuse), 351.0 MB (41.4 %) traceability and the technical working of the format.

**Scaling**, linear in BODY words with today's outlet mix, schema and writer (34.98 bytes per BODY word):

| BODY words | 24.2 M (measured) | 100 M | 250 M | 500 M |
|---|---:|---:|---:|---:|
| package | 0.85 GB | 3.5 GB (3.1–3.9) | 8.7 GB (7.9–9.9) | 17.5 GB (15.8–19.8) |
| of which the `block` layer | 0.09 GB | 0.37 GB | 0.94 GB | 1.87 GB |
| documents | 47,091 | 194 k | 486 k | 972 k |
| catalogue rows | 615 k | 2.5 M | 6.4 M | 12.7 M |

The ranges are a judgement from two sensitivities (outlet mix, article length), not a confidence interval. Store-side copies
and backups are not included. At these sizes the number of files and catalogue rows is more likely to limit operation than
bytes: verification and integrity control already scale with the file count.

## 4. Assessment by content class

A: direct linguistic research. B: later research. C: traceability and quality control. D: technical reconstruction.
E: risk if passed on. Storage cost is small for every class outside the article (section 3; not measured per class).

| content | A | B | C | D | E |
|---|---|---|---|---|---|
| typed article text (title, subtitle, subheading, body, caption) | yes, body is the standard population; titles and subtitles independently | yes | yes | yes | protected text |
| untyped captions, standfirsts, missed article text | only after a better selection | yes | yes, shows what the selection misses | yes | protected text |
| headlines and teasers of other articles | no: not part of this article | little (agenda, page design) | yes | yes | protected text |
| navigation, controls, dates, tags, related markers | no | little | yes, outlet templates | yes | low |
| footer, contact, bylines outside the article | no | little (authorship is in the metadata) | yes | yes | names, e-mail addresses |
| newsletter, advertising, injected spam | no | no | yes | yes | spam links |
| reader comments, social embeds | no: not the publisher's text | only as an own project with its own legal basis | yes | yes | third-party personal text |

"D: yes" means the preserved raw responses hold the content, so it could in principle be extracted again with the recorded
extractor version. That reconstruction was not tested here.

## 5. Options for future releases

| | 1: keep the structure | 2: leaner release, rebuildable from preservation | 3: separate optional layer for out-of-article content |
|---|---|---|---|
| what changes | nothing | leave out the `block` layer | split `block` |
| saving | none | at most about 11 % (about 1.9 GB at 500 M words) | none in the full package; a part in a reduced one |
| effort | none | the `reuse` layer declares `block` as its input, so the contract (§3.5) refuses leaving out `block` alone: a specification change, a test and a new release | a new layer definition, a classification rule that does not exist in reliable form, a new release |
| reproducibility, later questions | unchanged | non-BODY questions need re-extraction from preservation | unchanged if the layer is archived |
| rights and access | all text travels together | the sensitive block texts mostly stay at home; typed text still holds some e-mail addresses | allows separate access classes, as good as the split |
| Studies | unchanged | no reader, study or test of that project uses the block columns (its statement of 2026-12-24) | as for 2 |

**Recommendation: option 1.** The saving of option 2 does not justify a rebuild, and option 3 needs a classification that the
stored facts do not support. None of this blocks research use of the two releases.

Revisit when one of these happens:

* **A hand-over beyond the project team is planned.** Decide then whether the block texts go along. A release without them
  needs the specification change of option 2; it is not prepared.
* **The article selection is examined.** A small measurement against preserved raw pages (missed body text, captions,
  standfirsts) is the one measure here with a plausible scientific benefit. It needs its own order.

No further work is recommended on: storing repeated text once, dropping single content classes, compression settings, or
removing technical columns.

## Limits

One release, one local package. Classes rest mostly on rules of this audit; precision was checked by one reader on a masked,
outlet-weighted sample and recall was not measured. Catalogues and the document layers were not rewritten (column sums). Smaller
variants were not checked for validity. No raw page, external source or language-model service beyond the audit session itself
was used.
