# CO.PRE.PAN release 2: code book for users of a distribution package

**Code book version 1.0, 2026-12-24.**

| | |
|---|---|
| Release | `coprepan-csd-2026-12-22.001` (frozen 2026-12-22T22:34:07Z) |
| Release manifest SHA-256 | `d02573c6531378e9953cb4ab90c6500ee283117cfd39a7a77a6f0f385375eaee` (of the release's `CSD_RELEASE.json`; in a minimised package that file is `data/provenance/CSD_RELEASE.json`) |
| A minimised package | carries its own derived `releases/…/CSD_RELEASE.json` with a different file digest; its `package_derivation` entry names the release and the manifest above |
| Membership SHA-256 | `a089522b5a8869951f2e76971eee0f0f5a3c8dd2e28358f508cb8298a9b81a00` |
| Members | 47,091 documents (article versions), 82 outlets |
| Format | `crosscorpus-scientific-dataset/v1`, contract revision 4; corpus specification `coprepan-press-csd/1-dev` |

**Status of this document.** Descriptive documentation that stands *beside* a package. It is part of neither the release nor the package identity, changes nothing in either, and is **not a scientific validation** of any value. It explains coded values; the same codes with their counts are in the CSV file of the same name. Definitions of *variables* are maintained in the companion studies repository, `panhispanic_studies`, file `inst/dictionary/variables/coprepan.yml` (not part of the package; it does not cover every column). The package's `data/contract/CONTRACT.md` defines the storage format. The cited files and records are not needed to use this code book. Decision records are cited as CPD-nnnn; source files are cited as `module` under `src/coprepan/` of the production repository.

## 0. Read this first

1. **Count documents from `documents`, never from `decisions`.** `decisions`, `exclusions` and `outlets` describe the whole corpus state at the release cut and are not filtered to members (contract §6.5). `decisions` has 65,720 processing-ledger rows; 47,091 are members' fetches, 18,624 fetches are listed in `exclusions` (a few ledger rows belong to neither).
2. **A missing value is never a negative.** `unknown` or `no_…_observed` means nothing was found, not that the thing is absent.
3. **Nothing is de-duplicated.** Text-reuse relations label pairs; both documents stay members.
4. **Every layer is `ACCEPTED_WITH_LIMITATION`.** That is a dataset admission status, not a validation verdict (contract §3.3).
5. **Reading by `SEGMENTS.parquet`:** a segment may be listed once per layer version (here: `provenance`); deduplicate by segment id before reading (contract §7), otherwise rows are counted twice.
6. Counts below are rows of the release's members (documents, units, sentences, tokens, relations) or of the corpus-state tables (decisions, exclusions, outlets), counted on a minimised package of this release.

## 1. Layers, admission status, known limitations

Source: `csd/press.py` (`spec_json`, `LAYER_NOTES`); the release's `CSD_RELEASE.json` (`layers`). No layer is `PRODUCTION` or `PROVISIONAL`. The release manifest carries no per-layer `validation` entry.

| Layer (table) | Version | Known limitation | Source |
|---|---|---|---|
| `document` (documents), `unit`, `sentence`, `token` | `crosscorpus-analysis/v1+typed-projection/2` | No lemma, tag or parse accuracy is claimed; see `nlp` | CPD-0049, CPD-0060 |
| `block`, `extraction` (units, documents) | `article_html/0.4.2` | BODY word recall 97.2 % [94.7, 99.8], precision 97.0 % [95.8, 98.2] on 78 qualified outlets, agent reference; weak: live tickers, sports tables, galleries, paid teasers. No claim for outlets not in that qualification (the release has 82 outlets) | CPD-0048 |
| `unit_text` | `text-types/2+text-normalization/1` | Title recall 86.2 % / precision 88.1 %, subtitle 84.2 % / 92.3 %. **Subheading (recall 31.9 %) and caption (50.2 %) are not qualified populations**; never treat them as complete | CPD-0048 §2 |
| `nlp`, `ner` | `coprepan-nlp/1` | Reproducibility of the annotation is assumed, not shown (open item S8). NER is a side layer, not evaluated. `ustedes` is lemmatised `tú` | `press.LAYER_NOTES`; studies handoff 2026-12-14 |
| `core` | `content-quality/5` | Agent-made, agent-controlled reference, no human validation. False accepts among accepted 3.3 % (was 7.9 %); 2.5 % of reference-`yes` documents become `UNSURE`; eight outlets had no positive case on the 154-document reserve | CPD-0057 |
| `publication_date` | `publication-date/1` | Check of 2026-12-09: 0 of 60 differences, but one day of acquisition, no quarter boundary, one model family, no human reference; it shows the rule reads the page, not that the page is right | CPD-0057 |
| `metadata` | `editorial-metadata/3` | **Section labels and agency credit are not usable.** AI declaration usable as a selection basis. Other components not qualified. Every component carries `NOT_VALIDATED` | CPD-0055, CPD-0060, CPD-0063 |
| `reuse` (relations) | `text-reuse/2` | Candidate instrument. Precision only: `exact` 7/7, `near_identical` 10/10, `contained` 10/10 on small samples. **No recall**; missed pairs are known to exist | CPD-0040, CPD-0055, CPD-0060 |
| `provenance` | by `scope_version` | Records of processing, not scientific values | `csd/press.py` |
| `decision`, `exclusion`, `outlet` (corpus state) | `…-ledger/1`, `coprepan-csd-exclusions/1`, `outlet-registry-row/1` | Snapshot of the corpus state at the cut; outlet attributes are mostly unknown | `csd/press.py`, contract §6.5 |

Two outlets are held out of releases from the start of the corpus (scientific deferral, not rejected as sources): El Nuevo Siglo (CO, BODY extraction not qualified) and La Nación (CR, paid teasers accepted and lower BODY precision). Their documents appear only in `decisions` and `exclusions` (CPD-0048).

## 2. Value states (`*_state` columns)

A field that can lack a value has a `<field>_state` companion; the value is null exactly when the state is not `known`. Source: `analysis_contract.py`, `VALUE_STATES`.

| Column | known | unknown | not_applicable | undecided | not_available |
|---|---:|---:|---:|---:|---:|
| `documents.cohort_state` | 47,091 | 0 | 0 | 0 | 0 |
| `documents.date_basis_state` | 47,091 | 0 | 0 | 0 | 0 |
| `documents.date_state` | 47,091 | 0 | 0 | 0 | 0 |
| `documents.editorial_id_state` | 47,091 | 0 | 0 | 0 | 0 |
| `documents.language_basis_state` | 47,091 | 0 | 0 | 0 | 0 |
| `documents.language_state` | 47,091 | 0 | 0 | 0 | 0 |
| `documents.production_mode_state` | 47,091 | 0 | 0 | 0 | 0 |
| `documents.programme_state` | 0 | 0 | 47,091 | 0 | 0 |
| `documents.region_state` | 114 | 46,977 | 0 | 0 | 0 |
| `documents.section_mapped_state` | 0 | 0 | 0 | 0 | 47,091 |
| `documents.section_published_state` | 40,213 | 6,878 | 0 | 0 | 0 |
| `documents.text_type_tokens_state` | 47,091 | 0 | 0 | 0 | 0 |
| `documents.m_agency_credit_state` | 6,027 | 41,064 | 0 | 0 | 0 |
| `documents.m_ai_disclosure_state` | 235 | 46,856 | 0 | 0 | 0 |
| `documents.m_editorial_scope_state` | 19,176 | 27,908 | 0 | 7 | 0 |
| `documents.m_genre_declared_state` | 144 | 46,947 | 0 | 0 | 0 |
| `documents.m_genre_placement_state` | 2,520 | 44,571 | 0 | 0 | 0 |
| `documents.m_section_iptc_state` | 17,036 | 27,430 | 0 | 2,625 | 0 |
| `outlets.city_state` | 1 | 81 | 0 | 0 | 0 |
| `outlets.outlet_group_state` | 0 | 82 | 0 | 0 | 0 |
| `outlets.outlet_kind_state` | 0 | 82 | 0 | 0 | 0 |
| `outlets.region_state` | 3 | 79 | 0 | 0 | 0 |
| `outlets.scope_state` | 3 | 79 | 0 | 0 | 0 |
| `sentences.end_ms_state` | 0 | 0 | 1,200,696 | 0 | 0 |
| `sentences.next_sentence_id_state` | 987,987 | 0 | 212,709 | 0 | 0 |
| `sentences.previous_sentence_id_state` | 987,987 | 0 | 212,709 | 0 | 0 |
| `sentences.start_ms_state` | 0 | 0 | 1,200,696 | 0 | 0 |
| `tokens.end_ms_state` | 0 | 0 | 29,813,403 | 0 | 0 |
| `tokens.head_token_id_state` | 28,612,707 | 0 | 1,200,696 | 0 | 0 |
| `tokens.start_ms_state` | 0 | 0 | 29,813,403 | 0 | 0 |
| `tokens.xpos_state` | 29,813,403 | 0 | 0 | 0 | 0 |
| `units.parent_unit_id_state` | 0 | 0 | 8,799,749 | 0 | 0 |
| `units.producer_id_state` | 0 | 0 | 0 | 0 | 8,799,749 |
| `units.producer_role_state` | 0 | 0 | 0 | 0 | 8,799,749 |
| `units.production_mode_share_state` | 0 | 0 | 8,799,749 | 0 | 0 |
| `units.production_mode_state` | 8,799,749 | 0 | 0 | 0 | 0 |
| `units.scope_reason_state` | 8,026,253 | 0 | 773,496 | 0 | 0 |
| `units.text_type_state` | 773,496 | 0 | 8,026,253 | 0 | 0 |

Meanings: **known**: A value is given. **unknown**: The field applies; the source was consulted or the determination attempted and no defensible value exists. Not a negative. **not_applicable**: The field has no value for this row by the nature of the row (e.g. a time stamp for written text). **undecided**: The field applies; the value needs a human or scientific decision that has not been made (e.g. conflicting or ambiguous section labels). **not_available**: The field applies; the stage that would produce it has not delivered one.

Notes: `units.producer_*` are `not_available` in every row (no author-role stage). `section_mapped` is `not_available` in every row (no section mapping to a shared vocabulary; the IPTC mapping of section 6.4 is a different, metadata-layer value). `sentences.previous_/next_sentence_id` are `not_applicable` at the ends of a chain; `tokens.head_token_id` is `not_applicable` for a sentence root. A date state `not_available` (page states a date but no parsed date exists) is in the vocabulary of the export; no member has it.

## 3. Text structure (`units`, `sentences`)

A *unit* is one extracted block of a page, including blocks that are not article text. Sources: `text_types.py`, `analysis_export.py`, `analysis_contract.py`, CPD-0045, CPD-0060.

### 3.1 `units.text_type`: the population of a unit (null = not editorial text of the article)

| `units.text_type` | Units | Meaning |
|---|---:|---|
| `(null)` | 8,026,253 | Not a typed unit: navigation, advertising, related links, embeds, excluded blocks. `text_type_state` = `not_applicable`. |
| `body` | 607,878 | Running text: every BODY block that is not a heading. **The default population.** |
| `subheading` | 54,863 | Heading inside the running text. Not a complete population. |
| `title` | 46,637 | The headline. |
| `subtitle` | 32,540 | Standfirst / bajada / dek set apart by the publisher. |
| `caption` | 31,578 | Photo or video caption reliably attached to the article, credit split off. Conservative and incomplete. |

### 3.2 `surface`, `scope_status`, `scope_reason`

| `units.surface` | Units | Meaning |
|---|---:|---|
| `auxiliary` | 8,026,253 | Not annotated: no sentences, no tokens. |
| `primary` | 607,878 | Surface of `body`. Only here can a token be counted. |
| `secondary` | 86,441 | Surface of `subheading` and `caption`. |
| `title` | 79,177 | Surface of `title` and `subtitle`. |

| `sentences.surface` | Sentences | Meaning |
|---|---:|---|
| `primary` | 1,007,394 | Sentence of a `body` unit. |
| `secondary` | 102,880 | Sentence of a subheading or caption. |
| `title` | 90,422 | Sentence of a title or subtitle. |

| `units.scope_status` | Units | Meaning |
|---|---:|---|
| `out_of_scope` | 8,026,253 | Any other block. |
| `in_scope` | 773,496 | A typed unit (any of the five text types). |
| `undecided` | 0 | Named in the contract's vocabulary; no further definition. |

`undecided` is in the vocabulary; no row has it.

| `units.scope_reason` | Units | Meaning |
|---|---:|---|
| `non_body_block` | 8,026,253 | Out of scope because the block is not part of the article's typed text. |
| `(null)` | 773,496 | No reason: the unit is in scope. |
| `technically_unusable` | 0 | Named in the export vocabulary; not defined in the repository. |

### 3.3 `unit_kind` (and `unit_text.nt_kind`): the markup kind of the block, not its scientific type

| `units.unit_kind` | Units | Meaning |
|---|---:|---|
| `unstructured_text` | 3,619,912 | Text outside a structuring element. |
| `list_item` | 3,277,092 | List item. |
| `paragraph` | 1,101,939 | Paragraph. |
| `heading` | 677,978 | Heading (in or outside the article). |
| `title` | 46,637 | Headline. |
| `caption` | 41,110 | Figure / media caption. |
| `subtitle` | 32,540 | Publisher's standfirst. |
| `quote_block` | 2,541 | Block quotation. |

| `units.nt_kind` | Units with normalised text | Meaning |
|---|---:|---|
| `paragraph` | 563,767 | Paragraph. |
| `heading` | 55,030 | Heading (in or outside the article). |
| `title` | 46,637 | Headline. |
| `subtitle` | 32,540 | Publisher's standfirst. |
| `caption` | 31,578 | Figure / media caption. |
| `list_item` | 25,750 | List item. |
| `unstructured_text` | 18,866 | Text outside a structuring element. |
| `quote_block` | 752 | Block quotation. |

All kinds have `segmentation_nature` = `editorial` (boundary made by the publisher's markup; none is an utterance). Kind `caption` is not the same as text type `caption` (in the vocabulary also: `turn`, `contribution_unit`, spoken corpus only).

### 3.4 `units.block_role`: the extractor's role of the block

| `units.block_role` | Units | Meaning |
|---|---:|---|
| `non_body` | 8,057,831 | Outside the BODY. **Includes the 31,578 in-scope caption units**, so `non_body` is not the same as out of scope. |
| `body` | 662,741 | In the extracted BODY. |
| `title` | 79,177 | Headline or subtitle. |

### 3.5 `units.block_extra`: why the BODY selection moved a block, and how a subtitle was found

Present on a minority of blocks. A block with no `selection` entry was not moved by the selection rules. Source: `extraction_body.py` (module description), `extraction.py`. `selection.rule` is `body-select/1` (structural rules) or `body-templates/1` (outlet boilerplate table).

| `units.block_extra.selection.decision` | Blocks | Meaning |
|---|---:|---|
| `excluded` | 89,006 | Removed from the BODY. |
| `included` | 2,037 | Added to the BODY. |

| `units.block_extra.selection.reason` | Blocks | Meaning |
|---|---:|---|
| `outlet_template` | 16,752 | Text the same outlet prints in several unrelated articles (labels, promotions). |
| `module_advertising` | 14,100 | Inside an advertising module. |
| `module_related` | 11,096 | Related-article list. |
| `module_tags` | 9,413 | Tag list. |
| `module_byline` | 6,870 | Byline / author element. |
| `module_social_embed` | 6,513 | Embedded social-media post. |
| `form_control` | 4,922 | Form element. |
| `repeated_label` | 3,740 | Short label repeated three or more times. |
| `module_media_controls` | 3,401 | Audio / player controls. |
| `module_caption` | 2,418 | Caption or photo credit (may still be a `caption` unit). |
| `module_share` | 2,042 | Share bar. |
| `module_newsletter` | 1,953 | Newsletter box. |
| `stated_article_body` | 1,554 | Included: paragraph the page states as part of its article body. |
| `no_text` | 1,289 | No letter or digit. |
| `trailing_heading` | 1,240 | Label heading ending the BODY with no text after it. |
| `module_channel_promo` | 1,220 | Messaging-channel promotion. |
| `module_page_controls` | 1,004 | Buttons, comment or tool bar. |
| `duplicate_block` | 538 | Repeat of an earlier BODY block. |
| `linked_paragraph` | 267 | Included: linked paragraph written as prose. |
| `provenance_ai_note` | 234 | AI production note (kept in the metadata layer). |
| `lead_paragraph` | 216 | Included: lead paragraph outside the body container. |
| `provenance_agency_note` | 190 | Agency material note (e.g. "Con información de …"). |
| `module_date` | 71 | Date line. |

| `units.block_extra.basis` | Blocks | Meaning |
|---|---:|---|
| `stated_by_page` | 31,806 | Subtitle identified from a statement of the page. |
| `subtitle_markup` | 734 | Subtitle identified from its markup. |

### 3.6 Normalisation and left-out captions

`unit_text` is the text under `text-normalization/1` (Unicode NFC, invisible characters removed, spaces mapped and collapsed; its counts are in `nt_normalization.counts`; no words are changed). Token offsets point into this text, not into `block_text`.

| `documents.nlp_excluded_captions.reason` | Caption blocks | Meaning |
|---|---:|---|
| `outside_the_article` | 6,062 | Caption block not between the title and the last BODY block. |
| `too_short` | 2,993 | Fewer than four words. |
| `repeated_caption` | 991 | Same caption as an earlier one. |
| `credit_line` | 480 | A bare photo / agency credit. |

## 4. Tokens

Counting rule (`analysis_contract.counts_in_denominator`; variable `coprepan.counted`): a token is counted when it is a word, on the `primary` surface of an in-scope unit. `documents.tokens_counted` is therefore BODY words only (24,220,450 in this release). Words of titles, subtitles, subheadings and captions are in `units.tokens_words` / `documents.text_type_tokens`.

| `tokens.token_kind` | Tokens | Meaning |
|---|---:|---|
| `word` | 26,752,754 | Parser token that is not punctuation (numerals and symbols included). |
| `punctuation` | 3,060,649 | UPOS `PUNCT`. |

| `tokens.counted` | Tokens | Meaning |
|---|---:|---|
| `True` | 24,220,450 | In the default word denominator. |
| `False` | 5,592,953 | Punctuation, or a word outside BODY. |

### 4.1 `upos`, `deprel`, `morph`, `xpos`

`upos` is the Universal Dependencies part of speech; `morph` holds UD features; `deprel` is the dependency label of the instrument (`es_dep_news_trf` 3.8.0). The repository lists the permitted `upos` values (`analysis_contract.UPOS`) but **does not define the individual tags or relations**; use the Universal Dependencies and spaCy documentation. `ROOT` is the instrument's label for the sentence root. `xpos` is the instrument's fine tag; its values are not defined in the repository. Instrument output is not validated on press text.

`tokens.upos` (tokens): `NOUN` 5,915,103, `ADP` 4,792,249, `DET` 3,975,069, `PUNCT` 3,060,649, `PROPN` 2,620,305, `VERB` 2,619,189, `ADJ` 1,976,175, `PRON` 1,090,756, `CCONJ` 885,872, `ADV` 784,976, `AUX` 627,839, `NUM` 579,522, `SCONJ` 543,118, `SYM` 327,718, `INTJ` 8,353, `PART` 6,510

`tokens.deprel` (tokens): `case` 4,248,751, `det` 4,016,686, `punct` 3,171,542, `nmod` 2,288,973, `obj` 1,737,369, `amod` 1,671,959, `nsubj` 1,545,535, `obl` 1,368,089, `ROOT` 1,200,696, `flat` 1,075,054, `conj` 1,052,787, `mark` 900,516, `cc` 897,626, `advmod` 819,193, `acl` 517,576, `advcl` 465,966, `appos` 458,094, `nummod` 356,664, `fixed` 350,015, `aux` 328,657, `ccomp` 308,000, `cop` 236,823, `xcomp` 218,300, `compound` 168,072, `expl:pass` 111,940, `expl:pv` 101,409, `iobj` 79,026, `csubj` 58,378, `parataxis` 25,908, `dep` 20,912, `expl:impers` 12,887

### 4.2 `ent_type`, `ent_iob` (NER side layer)

From `es_core_news_lg` 3.8.0, used for named entities only (`nlp_annotation.py`, CPD-0049). The label names are the model's; the repository does not define them. Not evaluated on this corpus.

| `tokens.ent_type` | Tokens | Meaning |
|---|---:|---|
| `(empty string)` | 26,040,237 | No entity. |
| `MISC` | 1,321,599 | Model label (conventionally other); not defined in the repository. |
| `LOC` | 997,228 | Model label (conventionally location); not defined in the repository. |
| `PER` | 799,823 | Entity label of the model (conventionally person); not defined in the repository. |
| `ORG` | 654,516 | Model label (conventionally organisation); not defined in the repository. |

| `tokens.ent_iob` | Tokens | Meaning |
|---|---:|---|
| `O` | 26,040,237 | Outside an entity (IOB convention). |
| `I` | 1,999,824 | Inside an entity. |
| `B` | 1,773,342 | First token of an entity. |

`production_event_types` is empty in every token (speech only).

## 5. Documents

| `documents.modality` | Documents | Meaning |
|---|---:|---|
| `written` | 47,091 | Written text. |

| `documents.production_mode` | Documents | Meaning |
|---|---:|---|
| `written_edited` | 47,091 | Declared by corpus design, never inferred (CPD-0008). Also on every unit. Not comparable with spoken values. |

| `documents.provenance_class` | Documents | Meaning |
|---|---:|---|
| `native_v3` | 47,091 | Acquired and processed by the current pipeline. |
| `legacy_refetched` | 0 | A legacy address fetched again by the current pipeline. |
| `legacy_text_reannotated` | 0 | Legacy extracted text annotated again; no source object, known extraction defects. |
| `legacy_frozen` | 0 | The legacy corpus as annotated on 2026-06-13. |

Source of the classes: `docs/architecture/TERMINOLOGY_AND_NAMING.md` section 5.6; none of the legacy classes is in this release.

| `documents.cohort` | Documents | Meaning |
|---|---:|---|
| `2026-Q4` | 47,091 | Calendar quarter of the publication date (CPD-0056). |

| `documents.language_basis` | Documents | Meaning |
|---|---:|---|
| `declared_by_page` | 47,091 | `language` is what the page declares (`html lang`), not identified from the text. |
| `identified` | 0 | Named in the export vocabulary (language identified instead of declared); not defined further. |

`documents.language` holds the page's declaration verbatim: `es` 38,369, `es-PA` 2,603, `es-GT` 1,539, `es-EC` 1,317, `es-HN` 954, `es-BO` 738, `es-CO` 467, `es-UY` 415, `es-PE` 186, `es-CR` 182, `es-CL` 171, `es-ES` 129, `es-US` 9, `es-AR` 6, `spanish` 3, `es-MX` 3. A region subtag is the publisher's site setting, not a finding about the variety written; `spanish` is a non-standard declaration kept as stated.

### 5.1 Publication date (`pd_*`; also `date`, `date_basis`, `publication_month`)

The date is the publisher's own statement, taken as a day in the outlet's time zone (`pd_time_zone`, IANA name). `date` = original publication; modification, retrieval and processing times are never used. Source: `publication_date.py`, CPD-0057.

| `documents.pd_verdict` | Documents | Meaning |
|---|---:|---|
| `IN_QUARTER` | 47,091 | Every deciding statement lies in the quarter in force at acquisition and nothing claims an earlier one. **The only verdict that admits.** |
| `OUTSIDE_QUARTER` | 0 | Every deciding statement lies before that quarter. |
| `UNKNOWN` | 0 | No usable statement. |
| `CONTRADICTORY` | 0 | Statements disagree, an address or feed claims an earlier quarter, or a date lies after retrieval. |

| `documents.pd_reason` | Documents | Meaning |
|---|---:|---|
| `published_in_the_quarter` | 47,091 | Admitting reason. |

| `documents.pd_basis` | Documents | Meaning |
|---|---:|---|
| `json_ld` | 45,539 | `datePublished` of the article's schema.org block. |
| `html_meta` | 704 | Publication (or generic date) meta field. |
| `open_graph` | 508 | `article:published_time`. |
| `feed` | 340 | Date a feed or news sitemap states for the address. |

`documents.date_basis` has the same values and counts.

| `documents.pd_deciding` | Documents | Meaning |
|---|---:|---|
| `publication` | 46,751 | Decided by a publication statement about this article. |
| `declared` | 340 | No publication statement; decided by a declared date (feed, generic field, agreeing `<time>`). |

| `documents.pd_precision` | Documents | Meaning |
|---|---:|---|
| `datetime_with_offset` | 45,477 | Date and time with a UTC offset. |
| `datetime_outlet_wall_clock` | 1,613 | Date and time without offset, read as the outlet's local time. |
| `date` | 1 | Day only. |

`pd_url_path_date` is a date found in the address (corroboration or contradiction only). `pd_quarter_in_force` is `2026-Q4` in every row; `pd_rule` is `publication-date/1`.

### 5.2 `pd_statements` (all statements found, at most 12 per kind)

Kinds: `publication` (statements about this article), `declared` (decide only without a publication statement), `modification` (recorded, decide nothing).

| `documents.pd_statements.publication.basis` | Statements | Meaning |
|---|---:|---|
| `json_ld` | 47,462 | `datePublished` of the article's schema.org block. |
| `open_graph` | 36,576 | `article:published_time`. |
| `html_meta` | 30,735 | A publication meta field. |
| `html_time` | 819 | `<time>` element the page marks as the publication time. |

| `documents.pd_statements.declared.basis` | Statements | Meaning |
|---|---:|---|
| `feed` | 43,552 | Date a feed or news sitemap states for the address. |
| `html_time` | 19,235 | `<time>` element without that marking (used only when all of a page's agree on one day). |
| `html_meta` | 7,931 | A generic date meta field (`date`, `dc.date`). |

| `documents.pd_statements.modification.basis` | Statements | Meaning |
|---|---:|---|
| `html_meta` | 50,256 | A modification meta field (`article:modified_time`, `og:updated_time` and similar). |
| `json_ld` | 44,488 | `dateModified` of the article's schema.org block. |

| `documents.pd_statements.problem (all kinds)` | Statements | Meaning |
|---|---:|---|
| `(null)` | 280,283 | Usable. |
| `unreadable` | 759 | Could not be parsed. |
| `placeholder` | 12 | A date before 1995 (placeholder). |

| `documents.pd_statements.note (all kinds)` | Statements | Meaning |
|---|---:|---|
| `(null)` | 278,733 | None. |
| `zone_error_after_retrieval` | 2,321 | A few hours ahead of retrieval: treated as the publisher's offset error, day kept. |

### 5.3 CORE (`core_decision`, `core_reasons`, `core_unsure`, `core_ruleset`)

| `documents.core_decision` | Documents | Meaning |
|---|---:|---|
| `ACCEPT` | 47,091 | The adopted text-quality and free-access rules found no objection (`content-quality/5`). |
| `REJECT` | 0 | At least one rejection reason (never a member). |
| `UNSURE` | 0 | Free access not evident (never a member). |

Every member is `ACCEPT` with empty reason lists. `ACCEPT` is a rule outcome: it does not say the text is good journalism, complete or error-free. Non-members' decisions are in section 7.

## 6. Metadata layer (`m_*`, `editorial-metadata/3`)

Editorial *placement* and publisher statements read by rules. No topic model reads the text. Each component has `value`, `value_state`, `reason`, `basis`, `validation_status`. A published section is a placement, not the subject or genre of the text. Missing evidence is never "general news", "news", "made without AI" or "own reporting". Sources: `editorial_metadata.py`, `provenance.py`, CPD-0039, CPD-0041, CPD-0058, CPD-0060.

All components have `validation_status` = `NOT_VALIDATED` (every document). `section-iptc`, `editorial-scope` and `genre-placement` use the mapping table `section-map/2`, which is not qualified, and rest on section labels that were found **not usable** (CPD-0060).

### 6.1 Agency credit (`m_agency_credit`; `agency-credit/3`) — **not usable** (CPD-0060)

Agencies the page credits in author fields, byline, wire dateline or a material note. A photo credit or an agency merely quoted is not read.

| `m_agency_credit` | Credits | Meaning |
|---|---:|---|
| `efe` | 3,811 | EFE |
| `afp` | 1,327 | AFP |
| `ap` | 476 | Associated Press |
| `unspecified` | 287 | Credited as "Agencias" without a name |
| `europa_press` | 89 | Europa Press |
| `colprensa` | 19 | Colprensa |
| `ips` | 12 | Inter Press Service |
| `acan` | 10 | ACAN |
| `aton` | 9 | ATON |
| `reuters` | 6 | Reuters |
| `dpa` | 2 | dpa |
| `xinhua` | 1 | Xinhua |

| `m_layers.agency-credit/3.reason` | Documents | Meaning |
|---|---:|---|
| `no_agency_credit_observed` | 40,564 | Nothing credits an agency (state `unknown`). |
| `(null)` | 6,027 | A credit was read. |
| `agency_named_as_quoted_source_only` | 500 | Running text quotes an agency as a source; not a credit (`unknown`). |

| `m_layers.agency.agency_roles` | Role mentions | Meaning |
|---|---:|---|
| `credited` | 5,628 | Named as author or source. |
| `co_credited` | 219 | Named together with the outlet's newsroom or publisher. |
| `material_source` | 190 | Named as source of material used ("Con información de …"). |

| `m_layers.agency.use_declared` | Documents | Meaning |
|---|---:|---|
| `not_stated` | 5,837 | The page does not say how the material was used. |
| `material_used_declared` | 190 | The page states agency material was used. |
| `verbatim_declared` | 0 | The page states the agency text is reproduced unchanged. |
| `edited_declared` | 0 | The page states the newsroom edited or adapted it. |

| `m_layers.agency.basis` | Evidence items | Meaning |
|---|---:|---|
| `json_ld_author` | 5,277 | Structured-data author. |
| `byline_block` | 3,015 | Byline line in the page. |
| `meta_author` | 760 | Author meta tag. |
| `meta_article_author` | 614 | Article-author meta tag. |
| `body_dateline` | 264 | Wire dateline opening the body. |
| `material_note` | 190 | Note naming material used. |
| `json_ld_creator` | 25 | Structured-data creator. |

### 6.2 AI disclosure (`m_ai_disclosure`; `ai-disclosure/1`) — usable as a selection basis, coverage incomplete (6 of 8 in the control)

A publisher's own disclosure statement. It is not a detection of AI text. Its absence is `unknown`.

| `m_ai_disclosure` | Documents | Meaning |
|---|---:|---|
| `translated` | 151 | Stated as translated into Spanish with AI. |
| `assisted` | 81 | Stated as written with AI help. |
| `generated` | 2 | Stated as generated by AI. |
| `unclear` | 1 | AI production note without a clear subject. |

When several are stated, `value` takes the first of generated, translated, assisted, unclear; all are in `attributes.all_values`.

| `m_layers.ai-disclosure/1.reason` | Documents | Meaning |
|---|---:|---|
| `no_disclosure_observed` | 44,884 | No statement found (`unknown`). |
| `components_only` | 1,972 | Only a component (audio, image, summary) is declared AI-made, not the article text (`unknown`). |
| `(null)` | 235 | A statement about the article text. |

| `m_layers.ai.components` | Documents | Meaning |
|---|---:|---|
| `(empty list)` | 45,117 | No component. |
| `audio` | 1,809 | Synthetic audio version declared. |
| `image` | 165 | AI image declared. |

| `m_layers.ai.statements.form` | Statements | Meaning |
|---|---:|---|
| `audio` | 1,809 | Audio-version statement. |
| `text_translated` | 151 | Translation statement. |
| `image` | 140 | Image statement. |
| `text_assisted` | 81 | Assistance statement. |
| `image_caption` | 58 | Image statement in a caption. |
| `text_generated` | 2 | Generation statement. |
| `unclear` | 1 | Unclear form. |

| `m_layers.ai.statements.scope` | Statements | Meaning |
|---|---:|---|
| `audio` | 1,809 | About an audio version. |
| `article` | 235 | About the article text. |
| `image` | 198 | About an image. |

| `m_layers.ai.statements.human_review_stated` | Statements | Meaning |
|---|---:|---|
| `False` | 2,082 | No human review stated (not: none happened). |
| `True` | 160 | The statement says a person reviewed. |

### 6.3 Editorial scope (`m_editorial_scope`; `editorial-scope/1`): the reach the section label names

| `m_editorial_scope` | Documents | Meaning |
|---|---:|---|
| `international` | 7,902 | Section label names an international reach or another country. |
| `national` | 7,681 | National, or a label naming the outlet's own country. |
| `subnational` | 2,150 | Part of a country. |
| `local` | 1,303 | Local. |
| `regional` | 140 | Regional. |

The repository lists these five values; it does not define the boundaries between `regional`, `subnational` and `local` beyond the label table `section-map/2`.

| `m_layers.editorial-scope/1.reason` | Documents | Meaning |
|---|---:|---|
| `no_scope_label` | 25,012 | Sections published, none names a reach (`unknown`). |
| `(null)` | 19,176 | Value given. |
| `no_section_published` | 2,896 | No section published (`unknown`). |
| `conflicting_scope_labels` | 7 | Labels name different reaches (`undecided`). |

| `m_layers.scope.rule` | Evidence items | Meaning |
|---|---:|---|
| `scope_label` | 14,402 | A label naming a reach. |
| `outlet_place_label` | 2,444 | A place label specific to the outlet. |
| `own_country_label` | 1,673 | Label names the outlet's country. |
| `other_country_label` | 1,001 | Label names another country. |

### 6.4 Section to IPTC Media Topic (`m_section_iptc`; `section-iptc/1`)

`value` is a list of IPTC Media Topic codes (`medtop:…`) of the *section*; labels (English, Spanish), the top-level concept and the SKOS relation are in `m_layers` under `section-iptc/1.attributes.concepts`. IPTC NewsCodes © IPTC, CC BY 4.0. Codes are not listed here.

| `m_layers.section.relation` | Concept mappings | Meaning |
|---|---:|---|
| `closeMatch` | 13,433 | SKOS: the label closely matches the concept. |
| `broadMatch` | 4,325 | SKOS: the concept is broader than the label. |
| `narrowMatch` | 0 | SKOS: the concept is narrower than the label. |
| `relatedMatch` | 0 | SKOS: related concept. |
| `exactMatch` | 0 | SKOS: same concept. |

| `m_layers.section-iptc/1.reason` | Documents | Meaning |
|---|---:|---|
| `section_names_no_topic` | 20,025 | Labels name a place, reach or genre, no subject (`unknown`). |
| `(null)` | 17,036 | Value given. |
| `unmapped_label` | 3,453 | Label not in the mapping table (`unknown`). |
| `no_section_published` | 2,896 | No section published (`unknown`). |
| `ambiguous_label` | 2,625 | Label known to be ambiguous (`undecided`). |
| `generic_or_template_label` | 1,056 | Generic or template label (`unknown`). |

### 6.5 Genre: placement (`m_genre_placement`) and declaration (`m_genre_declared`), never merged

*Placement* is the genre the **section** names (an opinion section does not prove the text argues). *Declared* is the genre the page states for the article in structured data; generic values such as "News" declare none. Absence of either is not "news report".

| `m_genre_placement` | Values | Meaning |
|---|---:|---|
| `opinion` | 2,127 | Opinion. |
| `editorial` | 182 | Editorial. |
| `letters` | 76 | Letters. |
| `reportage` | 74 | Reportage. |
| `analysis` | 33 | Analysis. |
| `interview` | 24 | Interview. |
| `obituary` | 15 | Obituary. |
| `essay` | 0 | Essay. |
| `cartoon` | 0 | Cartoon. |

| `m_layers.genre-placement/1.reason` | Documents | Meaning |
|---|---:|---|
| `no_genre_section` | 41,675 | No section names a genre (`unknown`). |
| `no_section_published` | 2,896 | No section published (`unknown`). |
| `(null)` | 2,520 | Value given. |

| `m_genre_declared` | Values | Meaning |
|---|---:|---|
| `opinion` | 126 | Opinion. |
| `ask_public` | 9 | Call for reader input. |
| `background` | 5 | Background piece. |
| `analysis` | 2 | Analysis. |
| `live_coverage` | 1 | Live coverage. |
| `review` | 1 | Review. |
| `satire` | 0 | Satire. |

| `m_layers.genre-declared/1.reason` | Documents | Meaning |
|---|---:|---|
| `no_genre_declared` | 45,676 | No genre declared (`unknown`). |
| `genre_values_not_read` | 1,271 | Only generic or unmapped values (`unknown`). |
| `(null)` | 144 | Value given. |

The meanings of the genre words are their plain names; the repository defines the mapping from publisher values (and IPTC Genre codes), not the genres themselves.

### 6.6 Basis of section evidence (`m_layers.*.basis[].basis`)

| `m_layers.section-iptc.basis` | Evidence items | Meaning |
|---|---:|---|
| `json_ld_articleSection` | 37,941 | Structured data `articleSection`. |
| `meta_article_section` | 15,556 | `article:section` meta. |
| `url_path` | 14,820 | First address segment (only if the mapping knows it). |
| `breadcrumb` | 14,379 | Breadcrumb trail. |
| `meta_section` | 2,127 | `section` meta. |
| `meta_parsely_section` | 286 | `parsely-section` meta. |

`m_publisher` holds the publisher's own statements verbatim (schema.org `@type`, `og:type`, genre, organisation roles). These are publisher vocabulary, not project codes.

## 7. Corpus-state tables: `decisions` and `exclusions`

Append-only processing ledger and the reason each non-member is absent. Sources: `scientific_processing.py`, `csd/press.py`, `csd/press_build.py`, CPD-0053, CPD-0057, CPD-0060.

| `decisions.state` | Ledger rows | Meaning |
|---|---:|---|
| `DONE_ANNOTATED` | 47,110 | In the quarter, CORE `ACCEPT`, no hold: annotated. Not all are members (see exclusions). |
| `DONE_NOT_CORE` | 16,790 | Not admitted by CORE (`REJECT` or `UNSURE`) or not extractable. |
| `HELD_SCIENTIFIC` | 1,375 | Under a scientific source hold. |
| `HELD_PUBLICATION_DATE` | 442 | Publication date outside the quarter, unknown or contradictory. |
| `FAILED` | 2 | Processing error, retried. |
| `ESCALATED` | 1 | Failed repeatedly; awaits a person. |

| `exclusions.reason` | Fetches | Meaning |
|---|---:|---|
| `DONE_NOT_CORE` | 16,790 | Last ledger state: not CORE. |
| `HELD_SCIENTIFIC` | 1,374 | Last ledger state: source hold. |
| `HELD_PUBLICATION_DATE` | 442 | Last ledger state: publication date gate. |
| `superseded_by_newer_version` | 15 | A newer version of the same article is the member. |
| `analysis_contract_violation` | 2 | The rows would break the analysis contract (here: an empty lemma); document left out. |
| `ESCALATED` | 1 | Last ledger state: escalated. |
| `held_since_processing` | 0 | A source hold opened after the document was processed. |

`held_since_processing` = a hold opened after processing (no row here). Exclusion is a statement about this release, not a deletion and not a judgement of the outlet.

| `decisions.core.decision` | Ledger rows | Meaning |
|---|---:|---|
| `ACCEPT` | 47,553 | No objection. |
| `UNSURE` | 10,159 | Free access not evident: not admitted, not rejected as bad material. |
| `REJECT` | 8,002 | At least one rejection reason. |

Reason codes (`content_quality.py`, `REASONS`, `UNSURE_REASONS`; thresholds in `THRESHOLDS`). A row may carry several.

| `decisions.core.reasons` | Ledger rows | Meaning |
|---|---:|---|
| `too_short` | 5,517 | Fewer than 150 words. |
| `paid_teaser` | 1,307 | Article declared not free and a wall shown, or only the free beginning of a paid article. |
| `not_running_prose` | 1,049 | Function-word share below 0.30: list, names, menu, or not Spanish. |
| `live_coverage` | 443 | Live or time-stamped update page. |
| `gallery_page` | 299 | Photo or media gallery. |
| `incomplete_against_stated_body` | 192 | Extracted body under half of what the page states. |
| `no_body` | 190 | No body text. |
| `repetitive` | 123 | Text repeats itself. |
| `sponsored` | 112 | Paid content presented as article. |
| `paywall_text` | 106 | Body is a subscription or login wall. |
| `index_page` | 75 | Index, list or search page. |
| `not_editorial_page` | 5 | Page about the publication (FAQ, terms, contact). |
| `page_frame` | 1 | Body talks about the page (ad blocker, consent). |
| `http_not_2xx` | 0 | The server answer was not a success. |
| `not_extracted` | 0 | The page was not extractable. |
| `template_body` | 0 | Same body under several addresses of one outlet. |
| `duplicate_of_earlier` | 0 | Same body as an earlier page of the outlet. |

| `decisions.core.unsure` | Ledger rows | Meaning |
|---|---:|---|
| `access_unclear` | 11,226 | Page declares the article not free while nothing shows a wall, or shows a wall prompt without declaring anything. |
| `access_unknown` | 0 | The page's access statements could not be read. |

| `decisions.publication_date.verdict` | Ledger rows | Meaning |
|---|---:|---|
| `IN_QUARTER` | 65,272 | Every deciding statement lies in the quarter in force at acquisition and nothing claims an earlier one. **The only verdict that admits.** |
| `UNKNOWN` | 318 | No usable statement. |
| `OUTSIDE_QUARTER` | 86 | Every deciding statement lies before that quarter. |
| `CONTRADICTORY` | 38 | Statements disagree, an address or feed claims an earlier quarter, or a date lies after retrieval. |

| `decisions.publication_date.reason` | Ledger rows | Meaning |
|---|---:|---|
| `published_in_the_quarter` | 65,272 | Admitting reason. |
| `no_statement` | 318 | No usable date statement. |
| `published_before_the_quarter` | 86 | All deciding dates are earlier. |
| `earlier_quarter_claimed_by_url_path` | 34 | The address path holds a date in an earlier quarter. |
| `statements_disagree_on_the_quarter` | 4 | Deciding statements fall in different quarters. |

| `decisions.publication_date.basis` | Ledger rows | Meaning |
|---|---:|---|
| `json_ld` | 63,524 | `datePublished` of the article's schema.org block. |
| `html_meta` | 865 | Publication (or generic date) meta field. |
| `open_graph` | 624 | `article:published_time`. |
| `feed` | 383 | Date a feed or news sitemap states for the address. |
| `(null)` | 318 | No record / no date. |

| `decisions.publication_date.precision` | Ledger rows | Meaning |
|---|---:|---|
| `datetime_with_offset` | 63,048 | Date and time with a UTC offset. |
| `datetime_outlet_wall_clock` | 2,006 | Date and time without offset, read as the outlet's local time. |
| `date` | 342 | Day only. |
| `(null)` | 318 | Not read. |

| `decisions.metadata.status` | Ledger rows | Meaning |
|---|---:|---|
| `PROVISIONAL` | 65,717 | The ledger's label at processing time, kept unchanged. It is **not** the layer's status in this release (`ACCEPTED_WITH_LIMITATION`, CPD-0063). |

| `decisions.scope_version` | Ledger rows | Meaning |
|---|---:|---|
| `scientific-processing/3` | 60,269 | Processing scope of CPD-0060. |
| `scientific-processing/2` | 5,448 | Processing scope of CPD-0057. |
| `scientific-processing/1` | 3 | Processing scope of CPD-0053. |

## 8. Relations (`relations`, `text-reuse/2`)

Same or nearly the same BODY text in two members. BODY under 50 words is not compared. Source: `text_reuse.py`, CPD-0040.

| `relations.relation` | Relations | Meaning |
|---|---:|---|
| `syndicated_copy_of` | 3,770 | Documents of different outlets. |
| `duplicate_of` | 1,012 | Documents of the same outlet. |
| `earlier_version_of` | 0 | In the contract vocabulary; `text-reuse/2` never produces it. |

| `relations.text_match` | Relations | Meaning |
|---|---:|---|
| `near_identical` | 2,466 | Not exact; each text holds at least 90 % of the other's 8-word sequences. |
| `contained` | 1,461 | Only the shorter text is (almost) wholly inside the longer. |
| `exact` | 855 | Identical after technical normalisation (NFC, invisible characters, white space); case, punctuation and wording unchanged. |

**Do not conclude** origin, authorship, agency material or who published first. `target_document_id` is the earlier one *in this corpus* (publication date, fetch time, id). `target_in_state` is `true` in all rows. Absence of a relation does not show texts differ. `relations.basis` is a free-text restatement of the measured values.

## 9. Outlets (`outlets`, 82 rows)

Registry rows. Registration is by rule, not a human review of the outlet. Source: `registry.py`, `analysis_export.outlet_row`.

| Field | State counts | Values present |
|---|---|---|
| `outlet_kind` | unknown 82 | none (vocabulary: national_reference, popular_tabloid, regional, digital_native, state_official, news_agency, broadcaster_website) |
| `outlet_group` | unknown 82 | none |
| `scope` | unknown 79, known 3 | `regional` 3 |
| `region` | unknown 79, known 3 | free-text region name |
| `city` | unknown 81, known 1 | free text |
| `country_id` | — | ISO 3166-1 alpha-2, lower case; ar 6, pa 6, pe 6, ec 5, es 5, gt 5, hn 5, pr 4, cr 4, co 4, do 4, py 4, ve 4, uy 3, bo 3, sv 3, cl 3, cu 3, ni 3, mx 2 |

The individual `outlet_kind` values are not defined in the repository beyond their names. **Do not** infer from `unknown` that an outlet is not regional, not a tabloid or independent.

## Appendix: internal operation codes (not needed to interpret the data)

| Column | Values (rows) | What it is |
|---|---|---|
| `decisions.mode, documents.mode` | `regular` 65,717, `named` 3 | how a processing run was started |
| `documents.scope_version` | `scientific-processing/3` 43,196, `scientific-processing/2` 3,895 | processing scope the member was processed under |
| `documents.nlp_reused` | `False` 46,869, `True` 222 | annotation taken from the layer store instead of recomputed |
| `decisions.error` | `(null)` 65,717, `OverflowError: date value out of range` 3 | processing error message |
| `decisions.attempt` | `(null)` 65,717, `1` 1, `2` 1, `3` 1 | retry counter |
| `documents.x_extractor` | `article_html/0.4.2` 47,091 | extractor version |
| `documents.x_schema` | `coprepan-extraction/v3` 47,091 | record schema |
| `documents.x_outcome` | `EXTRACTED` 47,091 | page could be extracted |
| `documents.x_reason` | `not_applicable` 47,091 | reason for a failed extraction (none) |
| `documents.x_decoding.basis` | `http_header` 43,584, `html_meta` 3,507 | where the character set was read |
| `documents.x_decoding.charset` | `utf-8` 47,089, `iso8859-15` 2 | character set used |
| `documents.nlp_version` | `coprepan-nlp/1` 47,091 | annotation stage version |
| `documents.m_version` | `editorial-metadata/3` 47,091 | metadata envelope version |
| `documents.core_ruleset` | `content-quality/5` 47,091 | CORE rule set version |
| `documents.pd_rule` | `publication-date/1` 47,091 | date rule version |
| — | — | `decisions.hold`: identifier of the source hold (present in 1,375 rows) |
| — | — | `decisions.delivery`, `decisions.extra`, `ledger_line`, fetch / run / pack ids, digests, fingerprints: traceability |
| — | — | `documents.nlp_instrument`, `nlp_extraction`, `x_input`, `x_metadata`: instrument pins and extraction input records |
| — | — | `nt_normalization.counts`: characters changed by normalisation |

Not codes and not covered: names, titles, addresses, text, `section_published`, `programme` (never applicable), numeric measures.
