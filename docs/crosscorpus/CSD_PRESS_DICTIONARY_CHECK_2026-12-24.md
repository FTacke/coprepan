# Press dictionary check: the ten `contract_only` entries against release 2

Date: 2026-12-24. Read-only check (sub-agent of CO.PRE.PAN Session D); it confirms delivery against definition, it validates nothing scientifically and
decides nothing. The review of the `contract_only` status stays with the project lead (Studies OD-20). Section 6 lists document errors found on the way.

| Object | State |
|---|---|
| Studies dictionary | `panhispanic_studies/inst/dictionary/variables/coprepan.yml` (main `74c0333`) |
| Studies adapter | `panhispanic_studies/R/adapter_coprepan_csd.R` (`coprepan_csd`, PHS-D029) |
| Authority | CO.PRE.PAN main `309e257` |
| Delivered data | release `coprepan-csd-2026-12-22.001` (manifest `d02573c6…5eaee`), minimised local package, read through its own `views.sql` |
| Coverage | full counts over 47,091 documents, 8,799,749 units, 1,200,696 sentences, 29,813,403 tokens, 4,782 relations, 82 outlet rows. No sampling |

**Verdict words.** `CONFIRMED`: definition and delivery agree. `CONFIRMED_WITH_LIMITS`: they agree, and a use restriction or a naming or format trap applies. `DEVIATES`: the delivery contradicts the definition.
A verdict is **technical** ("the category is delivered as described"). It is **not** scientific validation; that is stated separately for each entry.

## 1. Mapping table

No entry is `DEVIATES`. Several dictionary **texts** are outdated (section 4).

| Entry (`coprepan.*`) | Release table.column (adapter name) | Verdict | One-line reason | Sources |
|---|---|---|---|---|
| `document_id` | `documents.editorial_id` (adapter also derives `documents.document_id`) | CONFIRMED_WITH_LIMITS | The work id. The **release column** `document_id` is *not* this; it holds the version id | TERMINOLOGY §5.4, §12; CSD contract §2 |
| `document_version_id` | release `*.document_id` (adapter: `document_version_id`) | CONFIRMED | 47,091 of 47,091 match the pattern; unique; the sampled unit | analysis contract §5.3; `identity.py` |
| `outlet_id` | `documents.outlet_id` | CONFIRMED_WITH_LIMITS | Format and registry join hold; the registry has no full human review | TERMINOLOGY §5.2; STATUS O-11 |
| `country_id` | `documents.country_id` | CONFIRMED | 20 codes, lower case, no null, equal to the registry and the outlet id prefix | TERMINOLOGY §5.1 |
| `date` | `documents.date` (= `pd_date`) | CONFIRMED_WITH_LIMITS | All known and well-formed; string type; Q4 2026 only by admission rule; agent-checked only | release contract §7.2; CPD-0057 §3 |
| `production_mode` | `documents.production_mode`, `units.production_mode` | CONFIRMED | Constant `written_edited`, state `known`; declared by design, not measured | analysis contract §4.2; CPD-0008 |
| `unit_kind` | `units.unit_kind` | CONFIRMED_WITH_LIMITS | All 8 vocabulary values; 91 % of units are out-of-scope non-body blocks | analysis contract §5.4; release contract §8.1.2 |
| `lemma` | `tokens.lemma` | CONFIRMED_WITH_LIMITS | Never empty; verb+clitic lemmas (`convertir él`); `ustedes`→`tú`; not validated on press | CPD-0049; STATUS row 9 |
| `upos` | `tokens.upos` | CONFIRMED_WITH_LIMITS | 16 of the 17 listed values (`X` does not occur); not validated on press | analysis contract §6.1; CPD-0049 |
| `morph` | `tokens.morph` | CONFIRMED_WITH_LIMITS | JSON object **as text**; `{}` on 32 % of tokens; not validated on press | analysis contract §6.1; CPD-0049 |

For all ten: `availability.interface: not_available` is outdated (section 4). The `status: contract_only` review itself is OD-20 question 3 and is not decided here.

## 2. Facts that apply to several entries

### 2.1 Identifiers: document, version, article

| Term | Id form | Where in release 2 | Where through the adapter |
|---|---|---|---|
| work = article = "document" (TERMINOLOGY) | `{outlet_id}:doc:{16 hex}`, hash of the canonical URL key | `documents.editorial_id` | `documents.editorial_id`, and `documents.document_id` (derived) |
| document version = corpus record = sampled unit | `{document_id}:v:{12 hex}` | column **`document_id`** in every table | `document_version_id` in every table |

Measured:
- `document_id` (release): 47,091 rows, 47,091 distinct, 47,091 version form, 0 work form. There is **no** corpus prefix.
- `editorial_id`: 47,091 non-null, all `known`, 47,091 distinct, equal to the part before `:v:` in every row.
- The 12 hex equal the first 12 of `x_extracted_text_sha256` in 47,091 of 47,091 rows.
- **One version per work** in this release (47,091 works with exactly one version). The newest version of a work wins (`CSD_PRESS_IMPLEMENTATION_AND_INTERFACES.md`, "Document"): a build rule of CO.PRE.PAN, **not** a guarantee of the shared CSD contract. `exclusions` lists 15 `superseded_by_newer_version` rows: 9 are a re-fetch with the same version id (that version is a member), 6 are an older text that is not a member.
- A later release may hold a different version of the same work. Join across releases on the work id, not on the version id.

Why the two names are not a defect: the analysis contract §5.3 (line 160) and the CSD contract §2 (line 106) call the sampled unit `document_id`. TERMINOLOGY §12 (lines 429–431) keeps `document_id` = work inside CO.PRE.PAN's own naming. The adapter translates. The dictionary's two patterns are both correct, each for its own term.

Limit of work identity: "same work" means "same canonical URL key under that outlet's URL rules". The same text under two addresses is two works (it may appear in `relations`). Whether URL identity equals editorial identity has no separate validation.

### 2.2 Tokens and counting

| Quantity | Column | Total in release 2 |
|---|---|---:|
| all token rows (words + punctuation, all annotated text types) | `documents.tokens_total` | 29,813,403 |
| punctuation | `tokens.token_kind = punctuation` | 3,060,649 |
| words, all five text types | sum of `units.tokens_words` / of `documents.text_type_tokens` | 26,752,754 |
| **counted words = body** | `documents.tokens_counted`, `tokens.counted`, `text_type_tokens.body` | **24,220,450** |

`text_type_tokens`: title 646,045; subtitle 904,658; subheading 383,199; body 24,220,450; caption 598,402.
Ties, all with 0 mismatches: `tokens_total` = token rows; `tokens_counted` = sum of units = body units' `tokens_words` = `text_type_tokens.body`; `units.tokens_words` and `tokens_counted` = token rows per unit (8,799,749 units); no token on an `auxiliary` unit; no other unit without tokens; `token_id` unique (29,813,403).
Definition of counted: release contract §8.1.4 (`crosscorpus-token-denominator/v2`, line 431). `tokens_total` is **not** a word base.

### 2.3 Units and block roles

| `text_type` | `unit_kind` | `surface` | `scope_status` | Units | Documents | Words |
|---|---|---|---|---:|---:|---:|
| title | title | title | in_scope | 46,637 | 46,637 | 646,045 |
| subtitle | subtitle | title | in_scope | 32,540 | 32,217 | 904,658 |
| subheading | heading | secondary | in_scope | 54,863 | 21,359 | 383,199 |
| body | paragraph | primary | in_scope | 563,351 | 46,848 | 23,571,185 |
| body | list_item | primary | in_scope | 25,750 | 3,760 | 347,237 |
| body | unstructured_text | primary | in_scope | 18,025 | 4,451 | 283,243 |
| body | quote_block | primary | in_scope | 752 | 390 | 18,785 |
| caption | caption | secondary | in_scope | 31,578 | 18,533 | 598,402 |
| NULL | unstructured_text | auxiliary | out_of_scope | 3,601,887 | 46,805 | 0 |
| NULL | list_item | auxiliary | out_of_scope | 3,251,342 | 45,301 | 0 |
| NULL | heading | auxiliary | out_of_scope | 623,115 | 44,040 | 0 |
| NULL | paragraph | auxiliary | out_of_scope | 538,588 | 43,576 | 0 |
| NULL | caption | auxiliary | out_of_scope | 9,532 | 5,168 | 0 |
| NULL | quote_block | auxiliary | out_of_scope | 1,789 | 1,295 | 0 |

- **`block_role` is not `text_type`.** `block_role = body` (662,741) contains body **and** subheading. `block_role = title` (79,177) contains title and subtitle. `block_role = non_body` (8,057,831) contains all out-of-scope units **and** the 31,578 in-scope captions.
- 454 documents have no title unit; none has more than one. Every document has body units.

### 2.4 Publication date columns (`documents`, layer `publication_date`)

- `date`, `date_basis`, `publication_month` equal `pd_date`, `pd_basis`, month of `pd_date` in all rows.
- `date_state`/`date_basis_state`: `known` 47,091. No undated document and no `undated` cluster.
- Range 2026-10-01 to 2026-12-22, 83 distinct days; October 5,401, November 7,793, December 33,897. `cohort` = `2026-Q4` in all rows.
- `date_basis`: `json_ld` 45,539, `html_meta` 704, `open_graph` 508, `feed` 340.
- `pd_verdict`: `IN_QUARTER` 47,091. `pd_precision`: `datetime_with_offset` 45,477, `datetime_outlet_wall_clock` 1,613 (3 outlets), `date` 1.
- Meaning: the **earliest** deciding statement, as a local day of the outlet's time zone (`publication_date.py` `decide`; `quarter.local_date`). It dates the article's original publication, not the version's last change.
- Disagreement, measured: 831 documents have publication statements on different days (15 more than 1 day apart, 2 more than 7, maximum 53). Of 15,139 documents with a date in the URL path, 469 differ from `date` (34 by more than 1 day, maximum 46). The rule tolerates this inside one quarter.

### 2.5 Reuse and duplicates (`relations`)

| `relation` | `text_match` exact | near_identical | contained | Rows |
|---|---:|---:|---:|---:|
| `duplicate_of` (same outlet) | 696 | 176 | 140 | 1,012 |
| `syndicated_copy_of` (different outlets) | 159 | 2,290 | 1,321 | 3,770 |

- `earlier_version_of` does not occur. All targets are members. Each pair appears once, from the later to the earlier document (order of appearance, **not** a finding of origin; analysis contract §5.6, line 223).
- 2,518 subject documents, 1,216,928 body words (**5.02 %** of the body base). 3,298 of the syndicated rows cross a country border.
- Qualification: precision only. `exact` (CPD-0055), `near_identical` and `contained` (CPD-0060, 10/10 each), agent references. **No recall claim.**
- "Syndicated" does not mean "agency text". The agency-credit layer is not usable (CPD-0060).
- `documents.body_canonical_sha256` is **NULL for all 3,895 documents of `scientific-processing/2`**. Do not use it to find exact duplicates; use `relations` (computed from the block layer, includes 328 of those documents). Grouping that column without excluding NULL gives a false group of 3,895.

### 2.6 Selection behind the release (what "the press data" already excludes)

`exclusions`: `DONE_NOT_CORE` 16,790; `HELD_SCIENTIFIC` 1,374; `HELD_PUBLICATION_DATE` 442; `superseded_by_newer_version` 15; `analysis_contract_violation` 2 (empty lemma); `ESCALATED` 1. All members are `core_decision = ACCEPT` (content-quality/5). The adapter does not read this table (`corpus_scoped`).

### 2.7 Scope of the extraction qualification (bears on `unit_kind` and on every text category)

CPD-0048 (agent reference, 78 outlets): body recall 97.2 %, precision 97.0 %; title 86.2 / 88.1 %; subtitle 84.2 / 92.3 %; **subheading recall 31.9 % and caption 50.2 %: not qualified populations, not complete.** Claim V1 only, no claim for new outlets.
Release 2 holds **10 outlets outside those 78** (1,577 documents, 816,330 body words, 3.4 %): `bo_lostiempos`, `cr_crhoy`, `cr_delfino_cr`, `cr_el_mundo`, `cr_el_observador`, `ec_el_comercio`, `mx_noroeste`, `pr_es_noticia`, `sv_diario_el_mundo`, `uy_el_telegrafo`. The two held outlets (`co_el_nuevo_siglo`, `cr_la_nacion`) are not in the release.
CORE `/5` (which documents are members): false accepts 3.3 % on a 154-document reserve, agent reference, no human validation (CPD-0057).

### 2.8 Admission status

`CSD_RELEASE.json`: `freeze_kind = release`, decision `OPERATOR-ORDER-2026-12-22-SECTION-6+CPD-0063`. **Every layer** is `ACCEPTED_WITH_LIMITATION`, none `PRODUCTION`. Internal research data: not a scientific validation, not public.

### 2.9 Outlet and provenance columns

- `documents.outlet_id` / `country_id` are safe keys. Outlet attributes live in the `outlets` table, which the adapter does **not** deliver. There, `outlet_kind` and `outlet_group` are unknown for 82/82, `scope` and `region` for 79/82, `city` for 81/82. No outlet typology is available. `display_name` is not unique (82 outlets, 79 names).
- Concentration: the largest outlet's share of its country's body words has a median of 54 %; `mx` 99.9 % (two outlets, one with a single document), `cl`, `sv`, `uy` 84–85 %.
- `gt_emisoras_unidas` (192) and `hn_radio_progreso` (32) are in the release; the dictionary's cross-corpus warning applies.
- Provenance columns (`fetch_id`, `pack_id`, `request_url`, `final_url`, `body_sha256`, `*_fingerprint`, `run_id`, `processed_at`, `fetch_started_at`) describe processing and evidence. `fetch_started_at` / `processed_at` are **never** publication dates. `scope_version`: `/2` 3,895, `/3` 43,196. `provenance_class` = `native_v3` in all rows.
- Other known metadata limits: section labels and agency credit not usable (CPD-0060; the adapter refuses them); `language` is what the page declares (`es` 38,369, regional tags, `es-US` 9, `spanish` 3), not measured; `producer_id`/`producer_role` `not_available` on every unit.

## 3. Details per entry

"Agreement" = contract (CO.PRE.PAN) / implementation (producer and adapter) / delivery (release 2).

### 3.1 `document_id`
- **Definition:** `TERMINOLOGY_AND_NAMING.md` §5.4 (line 203 ff.), CPD-0002/0003; `src/coprepan/identity.py` `document_id()`.
- **Meaning:** the article as an editorial unit; stable across re-fetches and updates.
- **Column:** release `documents.editorial_id` (°`editorial_id_state`). Adapter: `documents.document_id` (derived) and `documents.editorial_id`. Units, sentences, tokens and relations carry only the version id; join through `documents`.
- **Type / values:** string, pattern of the dictionary holds 47,091/47,091. Unit: document. Missing: none; the contract allows a state, only `known` occurs.
- **Use:** counting or deduplicating articles; linking versions. **Not** for joining press tables directly. Do not use the release column of the same name as this id.
- **Admission:** layer `document`, `ACCEPTED_WITH_LIMITATION`.
- **Agreement:** yes, with the naming translation of 2.1.
- **Technical:** confirmed. **Scientific:** none specific (deterministic id; URL identity not validated as editorial identity).

### 3.2 `document_version_id`
- **Definition:** TERMINOLOGY §5.4; `identity.document_version_id()` (hash of the extracted text under a named extractor, `article_html/0.4.2`); analysis contract §5.3 (line 160), where the column is called `document_id`.
- **Meaning:** one textual state of an article; the sampled unit.
- **Column:** release `document_id` in documents, units, sentences, tokens, relations (also `relations.target_document_id`, which the adapter does **not** rename); adapter `document_version_id`.
- **Type / values:** string; 47,091 unique; no missing.
- **Use:** key of every press table within a release. Unit, sentence and token ids hang on it and are stable **within a release** only.
- **Admission / agreement:** `ACCEPTED_WITH_LIMITATION`; agrees.
- **Technical:** confirmed. **Scientific:** not applicable (identifier).

### 3.3 `outlet_id`
- **Definition:** TERMINOLOGY §5.2 (line 178); CPD-0002; `config/outlet_registry.json` (137 outlets, 128 registered, 9 proposed). The registry file at main has the same SHA-256 (`4027d604…`) as the one the release records (`readings.outlet_registry_sha256`).
- **Column:** `documents.outlet_id`.
- **Type / values:** categorical; 82 distinct values with documents; pattern holds in all rows; no null; all 82 join to `outlets`; prefix equals `country_id` in all rows.
- **Use:** grouping, weighting, clustering. **Restricted:** not an outlet type, region or reach; comparability across corpora is not implied by a shared id.
- **Validation:** O-11 registry review is `PARTIAL` (`PASS` for a canary subset only); most registrations are by rule (CPD-0025). Keep `quality.status: registry_unreviewed`.
- **Agreement:** yes. **Technical:** confirmed. **Scientific:** not reviewed.

### 3.4 `country_id`
- **Definition:** TERMINOLOGY §5.1 (line 169); `src/coprepan/naming.py`; analysis contract §5.3.
- **Column:** `documents.country_id` (not on units or tokens; join).
- **Type / values:** ISO 3166-1 alpha-2 lower case; `ar bo cl co cr cu do ec es gt hn mx ni pa pe pr py sv uy ve` (all in the Studies `country` vocabulary); no null; 0 mismatches with `outlets`.
- **Meaning and limit:** the country under which the **outlet** is registered. It is not the country a text is about, nor the author's variety; syndicated copies cross countries (2.5).
- **Validation:** registry entry, no separate review. **Agreement:** yes.

### 3.5 `date`
- **Definition:** release contract §7.2 `crosscorpus-date-semantics/v1` (line 296); analysis contract §5.3 ("a date and its basis are known together or not at all"); rule `publication-date/1`, CPD-0057 §3, `src/coprepan/publication_date.py`.
- **Meaning:** original publication day in the outlet's local time.
- **Column:** `documents.date` with `date_state`; basis in `date_basis`; details `pd_*` (2.4).
- **Type:** delivered as **text** `YYYY-MM-DD` (VARCHAR); the adapter does not convert it, so R receives character. Convert with `as.Date`.
- **Missing:** none here. Contract states allow `unknown` / `not_available`; a study must not assume `known` for later releases without checking.
- **Use:** day or month of publication within 2026-Q4. **Restricted:** no statement about periods outside the quarter; admission is quarter-scoped, so the month distribution reflects collection (72 % December), not publishing volume.
- **Validation:** CPD-0057 date check (`DATE_CHECK_RESULT_2026-12-09.json`): 0 of 60 in-quarter cases differ between rule and blind agent reader. One day of acquisition, one model family, **no human reference**; it shows the rule reads the page statements correctly, not that the page is right.
- **Admission:** `publication_date` and `document` layers, `ACCEPTED_WITH_LIMITATION`.
- **Agreement:** yes; only the dictionary text is wrong.

### 3.6 `production_mode`
- **Definition:** analysis contract §4.2 (line 121), CPD-0008; vocabulary `unscripted · scripted · prerecorded · written_edited`.
- **Columns:** `documents.production_mode` and `units.production_mode` (contract: the level is the unit; a press document carries both). `units.production_mode_share` is `not_applicable`.
- **Values:** `written_edited`, state `known`, on all 47,091 documents and 8,799,749 units, including out-of-scope blocks.
- **Use:** label of the press side. It is a constant; it cannot serve as a variable inside the press corpus. It "describes the channel's production process, not every sentence" (§4.2): quotations inside a press text are not marked by it.
- **Validation:** none; declared by corpus design. **Agreement:** yes.

### 3.7 `unit_kind`
- **Definition:** analysis contract §5.4 (line 175) and release contract §8.1.2 (line 389); CPD-0039 (`subtitle`), CPD-0047 (typed units); `analysis_export.py`.
- **Meaning:** kind of an extracted block. `segmentation_nature = editorial` means *the boundary was made by the publisher's markup*. It does **not** mean the block is editorial content.
- **Column:** `units.unit_kind`.
- **Values:** the eight of `coprepan_unit_kind` v2, all present: unstructured_text 3,619,912; list_item 3,277,092; paragraph 1,101,939; heading 677,978; title 46,637; caption 41,110; subtitle 32,540; quote_block 2,541. No null.
- **Use:** structural description **within** a text type. **Restricted:** never select text by `unit_kind` alone; most `heading`, `list_item` and `unstructured_text` rows are out-of-scope non-body blocks (2.3). Select by `text_type` (or `scope_status = in_scope`). No unit kind is an utterance.
- **Missing:** none; `text_type` is NULL (`not_applicable`) on out-of-scope units.
- **Validation:** text types as in 2.7 (agent reference). The kind distinction inside body (paragraph / list item / loose text / quote) has **no validation**.
- **Admission:** layer `unit`, `ACCEPTED_WITH_LIMITATION`. **Agreement:** yes; `subtitle` is never counted (0 counted words), as the definition says.

### 3.8 `lemma`
- **Definition:** analysis contract §6.1 (line 250); instrument CPD-0049 (spaCy 3.8.15, `es_dep_news_trf` 3.8.0, `coprepan-spacy-annotator/v1`, stage `coprepan-nlp/1`, sentence policy `press-unit-free-segmentation/v1`). One instrument for all 47,091 documents (`nlp_instrument_sha256` `b65378fc…`).
- **Column:** `tokens.lemma`. Unit: token. Only in-scope (typed) units have tokens.
- **Type:** string; 29,813,403 non-null, 0 empty or blank. About 245,770 distinct (approximate count).
- **Use limits, measured:**
  - **Verbs with a clitic have a two-word lemma:** `convertirse`, `convertirlo` → `convertir él`; `darse` → `dar él`. 103,016 of 3,247,028 VERB/AUX tokens (3.2 %; 97,703 of them counted) have a lemma with a space; the second word is `él` in 91,664, `yo` in 7,109, `tú` in 4,082. `lemma == "convertir"` misses the clitic forms. I found no mention of this in either repository.
  - `ustedes` → `tú` (1,097 of 1,097 PRON), `vosotros` → `tú` (65 of 65 PRON), `vos` → `vo` (381 of 381 PRON). Also wrong or odd lemmas on the few non-PRON taggings.
  - 1,042 `PROPN` tokens contain a space in both form and lemma.
  - Lemma case is not uniform: 29,063 counted non-`PROPN` tokens have a lemma with a capital letter.
  - Two documents are left out of the release because a lemma was empty.
- **Validation:** **none on press text** (STATUS stage 9 `NOT_VALIDATED`; CPD-0049 "no press gold exists"). Technical only: determinism 12/12, 0 differences from CO.RA.PAN's annotator code on 716 unit texts.
- **Admission:** layer `token`, `ACCEPTED_WITH_LIMITATION`. **Agreement:** delivered as the instrument makes it; contract fixes the column, not the lemma convention.

### 3.9 `upos`
- **Definition:** analysis contract §6.1; CPD-0049.
- **Column:** `tokens.upos`; no null.
- **Values (tokens):** ADJ 1,976,175; ADP 4,792,249; ADV 784,976; AUX 627,839; CCONJ 885,872; DET 3,975,069; INTJ 8,353; NOUN 5,915,103; NUM 579,522; PART 6,510; PRON 1,090,756; PROPN 2,620,305; PUNCT 3,060,649; SCONJ 543,118; SYM 327,718; VERB 2,619,189. `X`: 0 (allowed, does not occur).
- **Use:** `PUNCT` is exactly `token_kind = punctuation`. Filter `counted` for the body word base. Verb + clitic is **one** `VERB` token (see lemma).
- **Validation / admission:** as for `lemma`.

### 3.10 `morph`
- **Definition:** analysis contract §6.1 ("`morph` is a dict of plain UD features from an inventory the release declares"); CPD-0049.
- **Column:** `tokens.morph`; delivered as **JSON object text** with sorted keys, e.g. `{"Gender":"Fem","Number":"Sing"}`; type `string` in the dictionary is right.
- **Values:** 296 distinct objects. Keys: AdvType, Case, Definite, Degree, Foreign, Gender, Mood, NumForm, NumType, Number, Number[psor], Person, Polarity, Polite, Poss, PrepCase, PronType, PunctSide, PunctType, Reflex, Tense, VerbForm. Some values are lists in one string (`Case=Acc,Dat`; `Person` `1,2`, `1,3`, `2,3`).
- **Missing:** no null and no state column. `{}` on 9,555,400 tokens means "no features" (all PROPN, PART, INTJ; all but a few SCONJ and CCONJ; most ADP), not "not annotated".
- **Use:** parse the JSON or match a whole `"Key":"Value"` pair. A bare substring filter (`token_filter: contains`) can over- or under-match the list values.
- **Validation / admission:** as for `lemma`.
- **Note:** the contract text speaks of "an inventory the release declares". The CSD release tables I read carry no such inventory record. Open point, small (section 5).

## 4. Outdated dictionary texts (proposal for the Studies session)

"Status" and definitions are unchanged by these proposals; they correct statements of fact.

| Where | Now says | Correct statement | Source |
|---|---|---|---|
| file header | "since 2026-12-17 a sealed release exists (…12-17.001, 29,633 documents)" | two releases; newest `coprepan-csd-2026-12-22.001`, 47,091 documents, 24,220,450 body words | STATUS, block of 2026-12-24; `CSD_RELEASE.json` |
| file header, first group | "no full-study adapter delivers real press data (there is no press CSD adapter …)" | `coprepan_csd` delivers these columns (PHS-D029) | `adapter_coprepan_csd.R` |
| all ten `availability` | `interface: not_available` | delivered from a sealed release: `interface: csd_release`, keep `delivered_by: [coprepan_csd]` | adapter; this check |
| `document_id` text | "no id has been minted for corpus material yet" | ids are minted; release 2 holds 47,091 work ids (column `editorial_id`) | 2.1; CPD-0057/0060 |
| `document_id`, `document_version_id` | (no note) | add: "the release column `document_id` holds the **version** id; the adapter renames it" | CSD contract §2; TERMINOLOGY §12 |
| `document_version_id` source locator | "analysis contract §5.3 documents" | add TERMINOLOGY §5.4: §5.3 calls this column `document_id` | analysis contract line 160 |
| `date` text | "no date parser exists yet" | `publication-date/1` is in force since 2026-12-07 (CPD-0057); release 2 dates all documents. Source to pin: `publication_date.py` / CPD-0057, not `docs/release/INDEX.md` | 2.4 |
| vocabulary `date_basis_coprepan` | "no date parser exists yet"; terms json_ld, open_graph, html_meta | parser exists; `feed` also occurs (340 documents); the rule also allows `html_time` (0 here) | `publication_date.BASES` |
| `unit_kind` text | "…, all editorial" | "`segmentation_nature = editorial`: publisher markup made the boundary; most units are out-of-scope non-body blocks; select content by `text_type`" | 2.3 |
| `lemma` text | "Implemented, not activated as an NLP layer of its own (CPD-0049); release …12-17.001 carries the column" | produced in regular processing (`scientific-processing/3`, CPD-0060) and carried by both releases, layer `ACCEPTED_WITH_LIMITATION`; still **not validated** on press. CO.PRE.PAN's stage table still reads `INACTIVE` (section 6) | CPD-0060; `CSD_RELEASE.json` |
| `lemma` usage note | `ustedes`, `vosotros`, `vos` | confirmed on release 2; **add** the verb+clitic lemma (`convertir él`) | 3.8 |
| `upos`, `morph` text | "Planned …" | delivered, with the instrument of CPD-0049; not validated | 3.9, 3.10 |
| `outlet_id` reading note | "whether the sealed release …12-17.001 was built from either state is not part of this entry" | release 2 records the current registry (137/128/9, sha `4027d604…`); 82 outlets have documents | 3.3 |
| `core_decision` note | "29,633 of 29,633" | release 2: 47,091 of 47,091 `ACCEPT` | 2.6 |
| `qe_press_population` note | 15,397,642 words; 29,633 ACCEPT | release-1 figures; release 2: 24,220,450; 47,091 | 2.2 |
| `text_type` note | release-1 counts | release 2: body 607,878, title 46,637, subheading 54,863, subtitle 32,540, caption 31,578, NULL 8,026,253 | 2.3 |
| `date_basis` note | 28,899 / 416 / 200 / 118 | 45,539 / 704 / 340 / 508 (json_ld / html_meta / feed / open_graph) | 2.4 |
| `nlp_instrument` note | "one instrument for all 29,633" | one instrument for all 47,091 | 3.8 |
| `reuse_relation` note | 2,171 / 381 rows; 1,432 subjects; 4.4 % | release 2: 3,770 / 1,012 rows; 2,518 subjects; 5.02 % | 2.5 |
| `order_index` note | release-1 token counts | release 2 has 29,813,403 tokens; the distinct-triple figures were **not** re-measured | 2.2 |
| adapter header comment | "which crosscorpus-analysis/v1 and the dictionary call `document_version_id`" | the analysis contract calls it `document_id`; TERMINOLOGY calls it `document_version_id` | analysis contract §5.3 |
| `OD-20_PRESS_STUDIES.md` §2 | "syndicated copies (agency texts)" | `syndicated_copy_of` = same body text in another outlet; it is not evidence of an agency origin | analysis contract §5.6; CPD-0060 |

## 5. Open questions for the project lead (not decided by the repository)

1. **Counting unit** (OD-20 Q1): versions and works coincide in release 2. Option C (state and check "one version per work") holds for this release.
2. **Unvalidated token categories** (OD-20 Q3): may press results rest on `lemma`, `upos`, `morph`, which have no press validation? The repository says `NOT_VALIDATED` and gives no use rule.
3. **Lemma conventions** (`convertir él`; `ustedes` → `tú`): should studies derive their own rule, or should CO.PRE.PAN document one? No repository text decides it. A change of lemmas would be a new instrument version, not a study edit. I did not check CO.RA.PAN for the clitic behaviour.
4. **10 outlets outside the holdout-qualified 78** (2.7): CPD-0048 makes no claim for new outlets, yet the release admits them. Include, exclude or report them per study?
5. **Morph inventory:** the analysis contract expects a declared inventory per release. Whether the CSD needs one is not stated.

## 6. Notes for CO.PRE.PAN (found on the way; nothing changed)

- `docs/release/INDEX.md` (status line and line 127) and `docs/identity/INDEX.md` (lines 6, 37, 96), and the docstring of `identity.py`, still say no release, no date parser and no minted id. The Studies pins cite some of these texts.
- `HANDOFF_TO_STUDIES_CSD_PRESS_READER_2026-12-14.md` §2 gives the version id as `{corpus}:doc:…`; delivered is `{outlet_id}:doc:…`.
- `docs/STATUS.md` stage table: NLP `INACTIVE`, while regular processing annotates (the newest block overrides only "where they differ").
- `documents.body_canonical_sha256` is NULL for the 3,895 `scientific-processing/2` documents (2.5).

## 7. How this was checked, and what was not

Method: DuckDB (memory limit 2 GB, 4 threads) over the package's `views.sql`; token joins and distinct counts run country by country. The query scripts were session scratch files and are not kept.

Not checked: the R adapter was not executed (statements about it come from reading its code); no Studies or CO.PRE.PAN test was run; the package was not re-verified by digest (`verify`); release 1 was not opened; Studies source pins and blobs were not re-verified; no annotation or extraction accuracy was measured here; no comparison with CO.RA.PAN data.
