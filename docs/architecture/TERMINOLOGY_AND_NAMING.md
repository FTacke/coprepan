# Terminology and Naming

**Status: NORMATIVE** — decided by [CPD-0002](../decisions/CPD-0002_terminology-and-naming-model.md)
(2026-10-06). This is the only authoritative statement of COPREPAN 3.0 terms, names and identifier
rules. Other documents link here and do not restate the rules.

Naming is part of the foundation, not a later cleanup: the legacy system and the cross-corpus
studies show what unmanaged names cost (three country conventions, eight column names for a
country, one outlet under two slugs, ids that repeat across files). Evidence: audit §15.

The model **extends the conventions CO.RA.PAN 3.0 has already decided** to the press corpus and
introduces no parallel convention. Taken over, as read in `corapan_playground` on 2026-10-06: the
S0/D9 vocabulary rules V1–V4 (canonical machine vocabulary is English lower-case `snake_case`;
legacy values are immutable; a legacy mapping is a hypothesis until human-audited; no legacy or
German/Spanish token in a canonical enum) and registry rules R1–R4 (broadest stable namespace
first; alpha-2 lower-case country token; the registry is the source of truth, an id is never
derived from a display name); the `radio_id` pattern; and its practice of upper-case tokens for
states of a state machine.

---

## 1. Human-facing names

| Name | Use |
|---|---|
| **CO.RA.PAN** | the radio corpus, as a scholarly object (prose, citations, titles) |
| **CO.PRE.PAN** | the press corpus, as a scholarly object (prose, citations, titles, release names) |
| **CO.RA.PAN 3.0** | the current pipeline generation of the radio corpus, written as its repository writes it |
| **COPREPAN 3.0** | the pipeline generation and engineering project built in this repository |
| **Legacy COPREPAN** / "the legacy system", "the legacy corpus" | the system and data under the legacy repository; never "COPREPAN 1.0" or "2.0" |

Style rules:

1. **CO.PRE.PAN names the corpus; COPREPAN 3.0 names the generation.** The dotted form is the
   brand of the corpus and is used wherever the corpus is cited ("CO.PRE.PAN release 2027.1").
   The undotted form with the generation number is the established working name of this pipeline
   and repository. Both are human-facing; neither is a machine value.
2. The press pipeline carries "3.0" to mark the generation it shares with CO.RA.PAN 3.0. No "1.0" or
   "2.0" is retro-assigned to the legacy press system.
3. Existing spellings in historical files (`CORAPAN`, `CO.PRE.PAN`, `COPREPAN`) are never
   rewritten. The style applies to new text only.
4. Upper-case undotted forms (`COPREPAN`, `CORAPAN`) are **not** used as new machine values.
   The one fixed exception is the environment-variable prefix (§5.7), which is upper case by
   convention of the medium.

How the generation is branded in publications ("COPREPAN 3.0" or "CO.PRE.PAN 3.0") is an operator
style choice that changes no identifier; see master plan §13, O-7.

## 2. Levels that must never be conflated

| Level | Meaning | Machine form | Example |
|---|---|---|---|
| **corpus** | one of the two corpora | `corpus_id` | `coprepan`, `corapan` |
| **pipeline generation** | how material was produced | `generation` — an attribute | `legacy`, `v3` |
| **release** | a frozen, citable selection of a corpus | `release_id` | `coprepan-2027.1`, `coprepan-legacy-2026-06` |
| **schema / contract** | a file, table or interface format | `<namespace>-<thing>/v<n>` | `coprepan-fetch-record/v1` |
| **package version** | the version of this repository's code | PEP 440 | `0.1.0` |
| **study** | an analysis that reads releases | `study_id`, lower snake case | — |

Rules:

- **A generation number is not a release number and not a schema version.** "3.0" / `v3` never
  appears in a `corpus_id`, a `release_id` or a schema id. `corpus_id` is `coprepan`, never
  `coprepan3`.
- A schema id carries its own `v<n>`, which is the version of that schema and nothing else.
  No new id may use `v3` to *mean* the generation. (The legacy schema ids `corapan-ann/v3`,
  `corapan-transcript-ann-v3.2` are file-schema versions of the CO.RA.PAN 1.0 corpus; they stay as
  they are and are the cautionary example.)
- Releases are date-based (`<corpus_id>-<YYYY>.<n>`), forward-only and immutable. The frozen legacy
  state has the fixed id `coprepan-legacy-2026-06`.
- Schema namespaces: `coprepan-` for press-specific formats minted here; `corapan-` belongs to the
  sibling repository and is never minted here; shared cross-corpus contracts get one neutral
  namespace whose name is **not yet fixed** (working name `crosscorpus-`; a joint decision, master
  plan §13, O-6).

## 3. Core terms

One term per level. A term is not reused for a second level, in prose or in a field name.

### 3.1 Objects

| Term | Definition | Press (this corpus) | Radio (CO.RA.PAN 3.0) |
|---|---|---|---|
| **corpus** | the body of material under one `corpus_id` | CO.PRE.PAN | CO.RA.PAN |
| **outlet** | the publishing institution as an editorial unit | publication (newspaper, digital-native outlet, …) | station |
| **channel** | a place where an outlet lists its items | RSS/Atom feed, sitemap, sitemap index, section page, archive | programme feed, stream |
| **channel document** | the bytes of a channel as retrieved at one instant | feed or sitemap response | — |
| **discovery event** | the observation that a URL was listed in a channel document | one URL in one channel document | — |
| **fetch** | one retrieval event: one request, one response | HTTP request/response for one URL | one capture or download |
| **source object** | the acquired bytes, addressed by their hash | the exact response body | source asset |
| **document** | the editorial unit that is sampled | article | recording |
| **document version** | one textual state of a document | one distinct extracted text of an article | one pipeline answer |
| **unit** | the level between document version and sentence, with a declared `unit_kind` | block: `title`, `paragraph`, `heading`, `list_item`, `quote_block`, `caption`, `embed`, … | turn, contribution unit |
| **sentence** | a sentence as segmented by the NLP instrument | follows authorial punctuation inside a block | follows ASR/repair punctuation with forced terminals |
| **token** | a token as produced by the NLP instrument | same schema | same schema |
| **pack** | a sealed container of fetch records | WARC pack | — |
| **release** | a frozen selection of document versions with its layers, manifest and policy | same concept | open in CO.RA.PAN |
| **corpus record** | a document version admitted to a release: (`release_id`, `document_version_id`) | | |
| **study** | an analysis that reads one or more pinned releases | | |

At analysis level the sampled unit of the press corpus is the **document version** (an article in
one textual state). "Article" is the press specialisation of *document* and is used in prose; field
names use `document`.

### 3.2 Time strata and work batches

| Term | Definition |
|---|---|
| **corpus cohort** | a time stratum of the *material*: the calendar quarter of the publication date in the outlet's local time. A scientific property. |
| **processing cohort** | a batch of *work*: what one run or wave processed. An operational property; never used as a date and never as a stratum. |
| **date basis** | the evidence a date value rests on. Every date carries its basis; an unknown publication date is `unknown`. The fetch instant is never a publication date. |

### 3.3 Processes

| Term | Definition | Must not be used for |
|---|---|---|
| **acquisition** | discovery + fetch: obtaining channel documents and source objects | |
| **preservation** | sealing, hashing, promoting and verifying source objects on the preservation root | storing a derived layer |
| **extraction** | deterministic transformation of a source object into typed blocks and metadata with basis | cleaning or repairing text |
| **normalisation** | recorded, reversible-by-record character-level operations on extracted text (Unicode NFC, whitespace) | lexical repair; any change of wording |
| **annotation** | output of the shared NLP instrument: sentences, tokens, lemma, tags, morphology, dependencies | project-specific labels |
| **enrichment** | an additional layer keyed on stable ids (verbal complex, section mapping, article type, syndication clusters), each with its own version and validation status | a field written into an annotation layer |
| **admission** | assigning *labels* to a document version (article / not article, access class, language, length, type, date basis) with reasons | deleting or filtering material |
| **selection** | choosing which admitted document versions enter a release or a study, under a versioned, recorded policy | anything done at crawl time |

**Transformation** is the generic term for extraction, normalisation, annotation and enrichment:
every one of them produces a *derived layer*.

### 3.4 Reserved and retired words

| Word | Rule |
|---|---|
| **raw** | reserved for source objects (fetched bytes). Extracted text is never "raw" (the legacy `json_raw`, `text.body.raw` mean extracted text and are not carried over). |
| **source** | one meaning only: the origin of bytes or of a value (`source object`, `date_basis`). It is retired as a name for the outlet (legacy `source_slug`, `sources` table). |
| **segment** | not used: it means an utterance in radio 1.0 and a paragraph in legacy press. Use `unit` with a `unit_kind`. |
| **batch** | never a daily export file. A work batch is a processing cohort. |
| **register** | a study-side variable derived from `modality` and `production_mode`; never a name for a press section. |
| **collection**, **dataset**, **sample** | not levels of the model. A dataset is a release or an export of one; a sample is a study-side selection with its own id. |
| **source_file**, **file_id** | container names are not identifiers. A container file is never a key. |

## 4. Shared register variables

Cross-corpus analysis places both corpora on two declared axes; neither is machine-inferred for
press.

| Field | Values | Press |
|---|---|---|
| `modality` | `spoken`, `written` | `written` |
| `production_mode` | for radio the values of CO.RA.PAN 3.0's `speech_mode` (`unscripted`, `scripted`, `prerecorded`, `unknown`; its D37); for press one value | `written_edited` |

`production_mode` is the working name of the *shared* field. CO.RA.PAN 3.0 itself calls its
dimension `speech_mode` and keeps a separate `speech_mode_applicability`; how the shared field is
named and how applicability is carried is fixed with the cross-corpus contract (master plan §13,
O-6), not here. The press value `written_edited` is decided.

The three research conditions of the joint infrastructure are `spoken + unscripted`,
`spoken + scripted` and `written + edited`. The legacy study labels (`corapan_libre`,
`corapan_lectura`, `coprepan_written`) are a compatibility view derived from these two fields
(§7), never canonical values.

**Linguistic variety is never a machine label.** It is what the studies measure; the outlet's
country is the metadata.

## 5. Identifier rules

Principle: **slugs and display names may evolve; persistent ids may not.** An id is permanent once
minted. Display names, domains and human-readable slugs are attributes with history.

### 5.1 `country_id`

ISO 3166-1 alpha-2, lower case (`ar`, `es`, `pr`) — the CO.RA.PAN 3.0 decision, adopted unchanged —
in every canonical id and table. Alpha-3 upper case (`ARG`, `PRI`) is a display and compatibility
label only. Sub-national variety is never part of a country token: `region` and `city` are fields.

Which countries the corpus covers, and whether both corpora share one list, is open (master plan
§13, O-5). The *form* of the id is decided.

### 5.2 `outlet_id`

`{country_id}_{outlet}` with the pattern `^[a-z]{2}_[a-z0-9]+(?:_[a-z0-9]+)*$` — the `radio_id`
pattern of CO.RA.PAN 3.0, by value. ASCII, lower case, underscore-separated.

- Assigned in the outlet registry, **never derived from a display name at run time**. A slug helper
  may propose a value at registration; the registered value is what counts.
- Unique across countries by construction (`es_el_pais`, `uy_el_pais`).
- The pattern checks form, not registration: the legacy slug `el_pais` is lexically a well-formed
  id. Only the registry establishes that a value is an assigned `outlet_id` under a real
  `country_id`; code that accepts an outlet id resolves it through the registry.
- A renamed institution keeps its `outlet_id`; the registry records display names with validity
  dates. A merger or split creates new outlets with a recorded succession relation.
- A publication with several domains or editions is one outlet with `web_origins[]` and an
  `edition` attribute on the document. An edition becomes its own outlet only when it is
  editorially independent, recorded with the basis of that judgement (`same_outlet_basis`).
- Publisher group is an attribute (`outlet_group`), the handle for ownership and syndication
  analyses.

### 5.3 `channel_id`

Registry-assigned, scoped to its outlet: `{outlet_id}:ch:{slug}`. The slug is a short registry
label (`rss_portada`, `sitemap_news`). A channel whose URL changes keeps its id and records the URL
history; a channel that is replaced gets a new id.

### 5.4 Event and content ids

| Id | Identifies | Form (target; serialisation frozen in Phase 1) | Stability |
|---|---|---|---|
| `fetch_id` | one retrieval event | `ft1:` + hash over (requested URL, fetch-start instant, body `sha256`) | permanent, unique per event |
| source object | the bytes | `sha256` of the response body | content address: the same bytes fetched twice are one object, two fetches |
| `document_id` | the article as an editorial unit | `{outlet_id}:doc:{hash16(canonical URL key)}` | stable across re-fetches and updates |
| `document_version_id` | one textual state | `{document_id}:v:{hash12(extracted text)}` under a named extractor version | new id whenever the text differs |
| `unit_id` | a block of a document version | `{document_version_id}:UNIT:{i}` | bound to the version |
| `sentence_id` | a sentence | `{document_version_id}:SENT:{i}` | bound to the version |
| `token_id` | a token | `{document_version_id}:TOKEN:{i:08d}` (the form CO.RA.PAN 3.0 uses under its turn id) | bound to the version |
| `release_id` | a frozen release | `coprepan-<YYYY>.<n>`; `coprepan-legacy-2026-06` | permanent, never reused |
| corpus record | a version in a release | (`release_id`, `document_version_id`) | fixed per release |

Rules:

- Content-addressed ids are used where the content is the identity (source objects, document
  versions); registry-assigned ids where an institution is (countries, outlets, channels).
- Sentence, unit and token ids hang on the document version. They are unique across the corpus by
  construction and **never positional in a container file** (the legacy ids were, and shifted).
- The **canonical URL key** keeps the path's case, records its inputs and its rule-set version, and
  keeps a superseded key as an alias (target architecture §6).
- "A digest must cover what it claims to identify": an id or hash field is named for what it
  actually covers (the legacy `article_id` was documented as a content hash and was a URL hash).
- The column "Form" is the decided *target*. The exact byte-level serialisation (hash function
  inputs, encodings, separators, truncation lengths) is frozen with tests by the Phase-1 identity
  run and recorded in a decision; until then no id of these kinds is minted for production
  material.
- *Added 2026-10-07:* the serialisation is frozen by
  [CPD-0003](../decisions/CPD-0003_id-serialisation-and-canonical-url-key.md) and stated in
  [`docs/identity/INDEX.md`](../identity/INDEX.md): SHA-256 over canonical JSON, `fetch_id` with
  the full digest, zero-based unit, sentence and token indexes. No id has been minted yet: no
  stage exists that would record one.

### 5.5 Vocabulary values

- Canonical machine values are English, lower-case snake case (`national_reference`,
  `hard_paywall`, `native_v3`).
- Status tokens of state machines are upper case (`RAW_PRESERVED`, `FETCH_FAILED`).
- Closed vocabularies carry explicit value states (`unknown`, `unavailable`, `not_applicable`)
  instead of nulls or empty strings.
- An axis that cannot be measured yet reports `NOT_YET_MEASURABLE`, never a zero and never a guess.
- *Added 2026-10-07 (registry schema `coprepan-outlet-registry/v1`):* `registration_status` of a
  registry entry is `proposed` or `registered`. A proposed `outlet_id` is not yet an assigned id
  and does not resolve; it becomes permanent when a reviewer registers it. The frozen value sets of
  the registry vocabularies are listed in [`docs/corpus_supply/INDEX.md`](../corpus_supply/INDEX.md) §4.

### 5.5.1 Outlet `editorial_profile` (CPD-0064; added 2026-12-19)

An optional object of an outlet registry entry; a closed vocabulary, an unknown value is refused. The first four keys below are
required where the object exists; CPD-0080 adds five optional keys (absent = `unverified`).
It is **metadata for study selection**: it changes no rule, admits nothing, lifts no hold and states no ownership or
independence. An outlet without the object is `unverified` in every flag and `none_recorded`.

| Key | Values | Meaning |
|---|---|---|
| `regional_general_daily` | `yes`, `no`, `unverified` | a regional general-interest daily newspaper (regularly admissible, CPD-0064 item 2; a study includes or excludes it by this flag) |
| `exile_press` | `yes`, `no`, `unverified` | exile-founded or exile-based press; belongs to the country whose journalism it continues and whose public it addresses (CPD-0080) |
| `weekly_press` | `yes`, `no`, `unverified` | a weekly; a separate source profile |
| `admission_condition` | `none_recorded`, `own_editorial_material_only` | a constraint downstream stages can read; `own_editorial_material_only` (Chiapas Paralelo) = admission only per proven own-editorial material, never per outlet; **not** an admission claim |
| `institutional_control` | `commercial`, `nonprofit`, `cooperative`, `university`, `religious`, `party`, `trade_union`, `state`, `unverified` | who holds the outlet |
| `editorial_control` | `government_directed`, `state_aligned`, `not_government_directed`, `unverified` | relation of the newsroom to government; a state owner alone does not prove direction |
| `media_type` | `newspaper`, `news_magazine`, `digital_native`, `broadcaster`, `news_agency`, `unverified` | kind of medium; `outlet_type` keeps its own values |
| `publication_rhythm` | `continuous`, `daily`, `weekly`, `periodical`, `unverified` | how often it publishes |
| `thematic_profile` | `general`, `business_economy`, `investigative`, `other_specialised`, `unverified` | thematic focus |

`no` is set only where the qualification record states it; `unverified` is the value wherever it does not decide. Assigned by a
dated record `config/registry_review/*_profile_assignment_*.json` (`coprepan-registry-profile-assignment/v1`). An assignment fills
only unset values. A news agency (`media_type` or `outlet_type` = `news_agency`) is not registered or planned
(`NEWS_AGENCY_NOT_COLLECTED`).

### 5.5.2 Own-editorial-material gate and `content-quality/12` (CPD-0081; added 2026-12-27)

| Name | Meaning |
|---|---|
| `content-quality/12`, `access-features/5` | `/11` plus the rules bound to El Observador |
| `own-editorial-material/1` | gate for an outlet with `admission_condition = own_editorial_material_only`; decisions `admit`, `hold`, `exclude` |
| `own_authorship_unproven` | CORE reason, `UNSURE`: no recorded verdict proves own authorship |
| `not_own_editorial_material` | CORE reason, `REJECT`: publisher mark or recorded verdict |
| `own_editorial`, `not_own_editorial` | verdicts in `config/validation/own_material_verdicts.json` (`coprepan-own-material-verdicts/v1`) |

### 5.6 `provenance_class`

| Value | Meaning |
|---|---|
| `native_v3` | acquired by the 3.0 pipeline: preserved source object, full chain |
| `legacy_refetched` | a legacy URL re-fetched by the 3.0 pipeline; full chain from the re-fetch on, linked to its legacy record, the fetch delay recorded |
| `legacy_text_reannotated` | legacy extracted text carried through 3.0 normalisation and NLP: no source object, known extraction defects, flagged |
| `legacy_frozen` | the legacy corpus exactly as annotated on 2026-06-13, served from the frozen release |

Pooling rules: docs/legacy/INDEX.md §4.

### 5.7 Configuration and environment

One prefix: `COPREPAN_` (`COPREPAN_PRESERVATION_ROOT`, `COPREPAN_WORKSPACE_ROOT`, …). No absolute
workstation or network path in a tracked file of domain logic or configuration; tracked config
holds logical roles and `${ENV}` references only.

### 5.8 Repository, package, decisions, files

- Repository names: lower case, underscore. Python package: `coprepan` (the corpus, not the
  generation).
- Decisions: own namespace `CPD-<nnnn>` so they cannot collide with the CO.RA.PAN `D<nn>` sequence
  (docs/decisions/README.md).
- Run reports: `docs/agent-runs/YYYY-MM-DD_short-descriptive-title.md`.

### 5.5.3 Reviewer register (CPD-0084; added 2026-12-28)

| Term | Meaning |
|---|---|
| `reviewer_id` | id of an entry of `config/validation/reviewers.json`; what `reviewed_by` of an own-material verdict names |
| reviewer `kind` | `human`, `agent`; a `human` verdict is not overridden by an `agent` verdict |

## 6. Legacy names: forward-only

**Nothing historical is renamed.** Legacy names and historical ids are never silently rewritten;
every legacy name resolves through a versioned mapping whose entries carry a `mapping_status`
(`hypothesis` / `human_audited`).

| Legacy term | Canonical term | Mechanism |
|---|---|---|
| alpha-3 country codes (`ARG`, `PRI`, `ESP-SEV`) | `country_id` (+ `region`) | legacy country-code table |
| `newspaper_code`, `source_slug`, `source_slug_ascii`, directory names — every observed variant, including accented and duplicate forms | `outlet_id` | outlet registry `legacy_aliases[{country_code, slug}]`, one row per observed variant |
| `article_id` (`sha256:` of the lower-cased URL) | `document_id` | alias column `legacy_article_id` on documents re-acquired or re-annotated from legacy; never a key in 3.0 |
| legacy `token_id`, `sentence_id`, `segment_id`, `file_id`, `source_file` | none | valid only inside `coprepan-legacy-2026-06`; **not mapped** — no stable correspondence exists |
| `PastType`, `TenseRole`, `FutureType`, … inside `morph` | verbal-complex layer labels | mapping note, `mapping_status: hypothesis` until a bridge sample is audited |
| `standard_section` values | section mapping v2 | values kept where unchanged; a changed value is a new mapping version |
| `json_raw`, `json-raw`, `text.body.raw` | extracted-text layer | not carried into 3.0 names |

The complete legacy-slug → `outlet_id` table does not exist yet; building it from the observed
variants is a Phase-0/1 deliverable (master plan §11).

Any future rename of a name that 3.0 itself writes follows one rule: reading the old name stays
allowed, writing it is forbidden, and a record carrying both old and new with different values
fails closed.

## 7. Compatibility views

Existing analysis code keeps working through an **alias layer**, never through new canonical
values: `register_group` (`corapan_libre`, `corapan_lectura`, `coprepan_written`) derived from
`modality` and `production_mode`; alpha-3 country labels; legacy slugs. Figure labels remain
governed by the studies' label vocabulary, keyed on the canonical ids.

## 8. Machine check

`src/coprepan/naming.py` implements the frozen lexical rules of §2, §5.1, §5.2 and §5.6;
`tests/test_naming.py` pins them. A change to a rule here is a decision (CPD), then a code change,
in the same run.

## 9. Additions of 2026-10-07 (CPD-0005)

New terms, id kinds and vocabulary values introduced with the core pipeline contracts. Nothing
above is changed by them.

| Kind | Form or values | Defined in |
|---|---|---|
| **acquisition run** (term) | one execution that acquires for a declared set of outlets; a *processing cohort* in the sense of §3.2, never a stratum of the material | CPD-0005 §2 |
| `run_id` | `acq1-<YYYYMMDDTHHMMSSffffffZ>-<hash12>` | [acquisition](../acquisition/INDEX.md) §2 |
| run kind | `recorded_replay` | same |
| run status | `COMPLETED`, `FAILED` | same |
| `pack_id` | `pk1-<outlet_id>-<YYYYMMDD>-<nnn>` | CPD-0005 §3 |
| fetch outcome | `FETCHED`, `FETCH_FAILED` (states of the preservation machine) | [acquisition](../acquisition/INDEX.md) §3 |
| fetch failure reason | `timeout`, `connection_error`, `incomplete_response`, `unknown` | same |
| **block** (term) | the press `unit` of §3.1 as produced by extraction | CPD-0005 §5 |
| block `kind` | `title`, `heading`, `paragraph`, `list_item`, `quote_block`, `caption`, `unstructured_text` | [extraction](../extraction/INDEX.md) §2 |
| block `role` | `title`, `body`, `non_body` — structural, never a linguistic category | same |
| metadata basis | `json_ld`, `open_graph`, `html_meta`, `html_title`, `html_h1`, `html_lang`, `unknown` | same |
| extraction outcome | `EXTRACTED`, `NOT_EXTRACTABLE` | same |
| document relation | `duplicate_of`, `moved_to` | [identity](../identity/INDEX.md) §7 |
| corpus layer | `RAW`, `EXTRACTED`, `ANNOTATED`, `RELEASE` | CPD-0005 §6 |
| promotion outcome | `promoted`, `already_preserved`, `repaired`, `duplicate_recorded` | [storage](../storage/INDEX.md) §13 |
| layer artifact id | `ar1-<32 hex>` | storage §13 |
| schema ids minted | `coprepan-acquisition-run/v1`, `-acquisition-run-result/v1`, `-fetch-record/v1`, `-pack/v1`, `-pack-index/v1`, `-document-identity/v1`, `-document-observation/v1`, `-document-version/v1`, `-document-relation/v1`, `-extraction/v1` | the indexes above |

"Extracted text" (§3.1, document version) is defined by CPD-0005 §4: the canonical JSON of the
ordered `[kind, role, text]` of all blocks. **BODY** is the view over the blocks with role `body`.

## 10. Additions of 2026-10-07 (CPD-0006)

| Kind | Form or values | Defined in |
|---|---|---|
| **candidate** (term) | a canonical URL key of an outlet that a channel has listed: something to plan a fetch for. Not a document, not an article | CPD-0006 §2 |
| **discovery event** (term, §3.1) | now with an id: `de1:<32 hex>` | [acquisition](../acquisition/INDEX.md) §5 |
| `candidate_id` | `{outlet_id}:cand:<16 hex>` over the canonical URL key | same |
| `request_id` | `rq1:<32 hex>` | CPD-0006 §3 |
| fetch kind | `item`, `channel_document`, `robots_txt` | CPD-0006 §1 |
| run kind (added) | `http_fetch` | [acquisition](../acquisition/INDEX.md) §3 |
| fetch failure reason (added) | `malformed_response`, `body_limit_exceeded`, `redirect_limit_exceeded` | same §4 |
| channel-document format | `rss`, `atom`, `sitemap_urlset`, `sitemap_index`, `html_listing` | same §5 |
| discovery input outcome | `PARSED`, `UNPARSEABLE`, `UNAVAILABLE` | same |
| discovery relation | `item`, `child_document`, `next_page` | same |
| policy decision | `ALLOW`, `DENY`, `DEFER` | CPD-0006 §5 |
| policy status | `DECIDED`, `NOT_DECIDED`; value state `not_decided` | same |
| robots evidence state | `fetched`, `absent`, `unreachable`, `not_consulted` | same |
| identity scope | `external`, `loopback_test`; value state `not_configured` | CPD-0006 §4 |
| retry decision | `none`, `retry`, `gave_up` | CPD-0006 §3 |
| target readiness | `READY`, `NOT_READY`; check status `PASS`, `FAIL`, `INFO` | [storage](../storage/INDEX.md) §15 |
| quantity label | `measured`, `estimated`, `assumed` | storage §16 |
| baseline state | `PRE_FREEZE`, `READY_TO_FREEZE`, `FROZEN` | CPD-0006 §9 |
| extraction reason (added) | `unsupported_content_encoding`, `undecodable_content_encoding` | [extraction](../extraction/INDEX.md) §2 |
| schema ids minted | `coprepan-discovery-input/v1`, `-discovery-event/v1`, `-discovery-candidate/v1`, `-request-log/v1`, `-acquisition-policy/v1`, `-crawler-identity/v1`, `-preservation-target/v1`, `-preservation-readiness/v1`, `-capacity-model/v1`, `-acquisition-baseline/v1`, `-registry-review/v1` | the indexes above |

## 11. Additions of 2026-10-07 (CPD-0007)

| Kind | Form or values | Defined in |
|---|---|---|
| **qualification** (term) | the recorded decision whether a candidate is requested. Not a judgement of the page | CPD-0007 §2 |
| **candidate lifecycle** (term) | the state of a candidate derived from its request history; never stored | CPD-0007 §3 |
| **revalidation** (term) | a 304 answer to a conditional request, confirming a body that is held; a fetch of its own, without a body | CPD-0007 §4 |
| **admission label** (term, §3.1) | now with a first, technical rule set; says whether a fetch yielded readable body text, nothing about content | [admission](../admission/INDEX.md) |
| **freeze manifest** (term) | the hashed listing of a tree at an instant. Not a copy, not a release | [legacy](../legacy/INDEX.md) §5 |
| qualification decision | `QUALIFIED`, `REJECTED`, `DEFERRED` | [acquisition](../acquisition/INDEX.md) §11 |
| candidate state | `NEVER_FETCHED`, `FETCHED`, `SETTLED`, `FAILING`, `SUSPENDED`, `ABSENT`, `RETIRED`, `REFUSED`, `DENIED`, `DEFERRED`, `MOVED` | same |
| channel health state | `HEALTHY`, `DEGRADED`, `STALE`, `FAILING`, `DISABLED`, `UNKNOWN` | same |
| reserved channel slug | `robots_sitemaps` (a discovery source, never a registered channel) | same |
| technical status | `TECHNICALLY_USABLE`, `TECHNICALLY_UNUSABLE`; reason effect `blocks`, `informs` | [admission](../admission/INDEX.md) §2 |
| extractor lifecycle | `EXPERIMENTAL`, `CANDIDATE`, `VALIDATED`, `ACTIVE`, `RETIRED` | [extraction](../extraction/INDEX.md) §8 |
| evaluation arm state | `OK`, `EXTRACTOR_ERROR`, `NO_OUTPUT` | same |
| reference state | `JUDGED`, `NOT_AN_ARTICLE`, `DAMAGED_SOURCE`, `UNJUDGEABLE` | [gold-sample design](../extraction/GOLD_SAMPLE_DESIGN.md) §5 |
| legacy freeze state | `MANIFEST_ONLY`; verification `VERIFIED`, `DIFFERS` | [legacy](../legacy/INDEX.md) §5 |
| canary preflight | `READY`, `NOT_READY` | [acquisition](../acquisition/INDEX.md) §12 |
| component versions (added) | `fetch-planner/1`, `candidate-filter-generic/1`, `admission-technical/1`, `channel-health/1`, `extraction-eval/1`, `legacy-freeze/1` | the indexes above |
| schema ids minted | `coprepan-legacy-freeze-manifest/v1`, `-legacy-freeze-listing/v1`, `-candidate-qualification/v1`, `-candidate-rules/v1`, `-schedule-policy/v1`, `-admission-label/v1`, `-extraction-sample/v1`, `-extraction-evaluation/v1`, `-extraction-reference/v1`, `-extraction-review-case/v1`, `-canary-plan/v1`, `-canary-preflight/v1` | the indexes above |

Two words used with two meanings, kept apart by their object: `FAILING` (a candidate; a channel)
and `DEFERRED` (a qualification; a candidate whose request the policy deferred).

## 12. Additions of 2026-10-07 (CPD-0008)

The open points of §2 (shared namespace) and §4 (shared field) are settled **for this
repository** by CPD-0008; for CO.RA.PAN they are a proposal (master plan O-6).

| Kind | Form or values | Defined in |
|---|---|---|
| shared namespace | `crosscorpus-` — the working name, kept | CPD-0008 §2 |
| contract ids | `crosscorpus-analysis/v1`, `crosscorpus-token-denominator/v1`, `crosscorpus-legacy-studies-view/v1` | [contract](../crosscorpus/ANALYSIS_CONTRACT.md) |
| `production_mode` | `unscripted`, `scripted`, `prerecorded` (spoken; CO.RA.PAN's `speech_mode` values unchanged), `written_edited` (written). Carried at unit level | contract §4.2 |
| **value state** (term) | the declared reason a field has or lacks a value: `known`, `unknown`, `not_applicable`, `undecided`, `not_available`. Refines §5.5 for the analysis tables; `unavailable` of §5.5 is `not_available` there | contract §7 |
| **surface** (term) | which text of a document a unit belongs to: `primary` (BODY; speech), `title`, `auxiliary`; *since 2026-11-28 (CPD-0047, amendment A1) also `secondary` — annotated editorial text set apart from the running text (subheadings, captions), in a typed written bundle only; the surfaces of written text are those of `crosscorpus-release/v1` §8.1.2* | contract §5.4; Phase-3 architecture §5 |
| **typed** bundle / release (term) | one whose anchors declare `text_types` (release §8.1.3); its units carry `text_type`, documents `text_type_tokens`. Untyped: no declaration, the meaning before revision 3 | release §8.1.3; CPD-0047 |
| unit fields (A1) | `text_type`° (the text type its unit kind gives; `not_applicable` on auxiliary, untyped and spoken units), `tokens_words` (parser word tokens of the unit, `token_kind = word` — never `text_types.words`, which counts letter words) | contract §5.4; CPD-0047 |
| contract ids (2026-11-28) | `crosscorpus-token-denominator/v2` (v1's rule over the §8.1.2 surfaces: written = body alone), `crosscorpus-text-population/v1` (a study's set of text types and its denominator `population_tokens`) — both defined in `crosscorpus-release/v1` §8.1.4–§8.1.5 | CPD-0047 |
| **segmentation nature** | `editorial` (the publisher's markup made the boundary) or `technical` (an instrument did). No unit kind is an utterance | contract §5.4 |
| unit kind (contract) | the block kinds of extraction; `turn`, `contribution_unit` | same |
| **counted token** (term) | a token that enters the shared denominator: a word on the primary surface of an in-scope unit | contract §6.3 |
| token kind | `word`, `punctuation` | contract §6.1 |
| scope status | `in_scope`, `out_of_scope`, `undecided` | contract §5.4 |
| document relation (contract) | `duplicate_of`, `syndicated_copy_of`, `earlier_version_of` | contract §5.6 |
| release kind | `release`, `provisional_export`, `fixture` | contract §8 |
| compatibility aliases | `register_group`, `country_code_alpha3`, `legacy_outlet_slug`, `legacy_article_id`, `legacy_file_id`, `legacy_standard_section`, `legacy_speaker_code` — never a field of a canonical table | contract §9 |

In the contract, `document_id` names the **sampled unit** — for press a document version (§3.1) —
and `editorial_id` the document it is a state of. Inside COPREPAN's own tables `document_id` and
`document_version_id` keep the meaning of §5.4.

## 13. Additions of 2026-10-08 (CPD-0009)

| Kind | Form or values | Defined in |
|---|---|---|
| **writer lock** (term) | the operating-system lock a process holds while it writes a workspace; it ends with the process. Not a file whose existence means something | CPD-0009 §2 |
| **torn tail** (term) | the incomplete last record of an append-only file, left by an interrupted write; moved to `<name>.torn-<n>`, never read, never deleted | [storage](../storage/INDEX.md) §17 |
| **reconciliation** (term) | writing the ledger transition a verified pack proves; the only state the pipeline completes from evidence | CPD-0009 §4 |
| workspace classification | `CLEAN`, `INCOMPLETE_RESUMABLE`, `NEEDS_REPAIR`, `DAMAGED` | storage §17 |
| identity result (added) | `revalidation_target_not_preserved` | CPD-0009 §7 |
| schema ids | `coprepan-ledger-record/v2` (replaces `v1`), `coprepan-workspace-diagnosis/v1` | the indexes above |

`src/coprepan/identity.py` implements the serialisation of the ids of §5.3 and §5.4 and the
canonical URL key (CPD-0003); `tests/test_identity.py` pins them. `src/coprepan/registry.py`
implements the registry schema and its vocabularies; `tests/test_registry.py` pins them.

## 14. Additions of 2026-10-08 (CPD-0010)

| Kind | Form or values | Defined in |
|---|---|---|
| evidence class | `PRIMARY_EVIDENCE`, `DERIVED_REBUILDABLE`, `CACHE/VIEW` | CPD-0010 §1 |
| **chained table** (term) | an append-only line file whose rows each name the SHA-256 of the line before them in `previous_row_sha256` | CPD-0010 §2 |
| **head** (term) | the row count of a chained table and the hash of its last line, recorded when a run closes | CPD-0010 §3 |
| **rebuild** (term) | deriving derived state again from preserved evidence into a new store, for comparison or adoption; not a repair of the existing store | CPD-0010 §5 |
| identity verification status | `CORRECT`, `REBUILDABLE`, `CONFLICTING`, `SOURCE_EVIDENCE_DAMAGED` | CPD-0010 §5 |
| leftover directories | `identity.rebuild-<id>`, `identity.replaced-<n>` — never read as data | [storage](../storage/INDEX.md) §18 |
| schema ids (supersede the `v1` ids of the lists in §10, §11 and §12) | `coprepan-request-log/v2`, `-discovery-input/v2`, `-discovery-event/v2`, `-candidate-qualification/v2`, `-admission-label/v2`, `-acquisition-run-result/v2`; `-identity-verification/v1` new; `-discovery-candidate/v1` unchanged | the indexes above |

## 15. Additions of 2026-10-08 (CPD-0011, CPD-0012)

The terms of the joint release contract `crosscorpus-release/v1`
([bundle](../../contracts/crosscorpus-release-v1/CONTRACT.md) §3) as this repository uses them.
They refine "release" of §3.1; nothing of §5.4 changes.

| Kind | Form or values | Defined in |
|---|---|---|
| **export** (term) | one immutable, content-addressed tree of one outlet's document versions with their extraction records and provenance; the thing a release names as a member. Not a release, not a pack, not "an export of a dataset" in the loose sense of §3.4 | CPD-0011 §1; [release](../release/INDEX.md) §3 |
| `export_id` | `cpx1-` + 32 hex digits of SHA-256 over the canonical JSON of the export manifest; permanent, never reused | CPD-0011 §3 |
| export kind | `corpus`, `fixture` | CPD-0011 §7 |
| export layer | `extraction` | CPD-0011 §5 |
| **release freeze** (term) | the record `RELEASE_FREEZE.json` that names a release manifest by its digest; the act that makes a manifest a release. **Not** the acquisition baseline freeze (§10, O-12) and **not** a freeze manifest of a tree (§11) | contract §9; CPD-0012 §4 |
| **release manifest digest** (term) | the document digest of a release manifest (`release_manifest_sha256`), recorded only by what refers to the manifest. Not the `manifest_sha256` of an analysis bundle, which is that bundle's own seal | contract §4.3; CPD-0012 §2 |
| **document digest**, **record-set digest**, **tree digest** (terms) | SHA-256 over the canonical JSON of a document; over the sorted canonical lines of a set of records; the record-set digest of a tree's `{path, sha256, size}` listing | contract §4.2, §4.5 |
| **contract path** (term) | a relative path with `/` separators that may enter a digest; never an address | contract §4.4 |
| **bundle digest** (term) | the tree digest of a contract bundle; what a repository pins | contract §14.1 |
| **projection** (term) | a deterministic derivative of a release, e.g. the analysis bundle; never a second source of truth | contract §3 |
| **package** (term) | a distribution or archive copy of one frozen release; may be rebuilt | contract §11 |
| package kind | `distribution`, `archive` | contract §11.1 |
| **study population** (term) | the frozen ids one analysis read, with their selection provenance; a "sample" in the sense of §3.4 with its own id | contract §10 |
| selection kind | `declarative_filter`, `external_tool`, `enumerated` | contract §10.3 |
| member, document, coverage (release record sets) | `MEMBERS.jsonl`, `DOCUMENTS.jsonl`, `COVERAGE.jsonl`. In a release document record `document_id` is the document version id, as in the analysis tables (§12) | contract §6, §7 |
| contract and schema ids (shared namespace) | `crosscorpus-release/v1`; `crosscorpus-release-manifest/v1`, `-release-member/v1`, `-release-document/v1`, `-release-coverage/v1`, `-release-freeze/v1`, `-release-pointer/v1`, `-study-population/v1`, `-study-selection-record/v1`, `-package-manifest/v1`, `-package-file/v1`; `crosscorpus-date-semantics/v1`, `crosscorpus-document-filter/v1`; *draft revision 3 (2026-11-28):* `crosscorpus-token-denominator/v2`, `crosscorpus-text-population/v1` | the bundle |
| contract codes (draft revision 3) | `TEXT_TYPE_INCONSISTENT`, `DENOMINATOR_INCONSISTENT`, `UNIT_ORDER_INVALID` | contract §13.1; CPD-0047 |
| schema ids minted here | `coprepan-export/v1`, `coprepan-export-document/v1`, `coprepan-crosscorpus-contract-pins/v1` | [release](../release/INDEX.md) |
| component version (added) | `release-export/1` | same |
| release id (shared form) | begins with `<corpus_id>-`; the form after the prefix is each corpus's own. CO.PRE.PAN's own form (§5.4) is unchanged; CO.RA.PAN plans `corapan-YYYY-MM` | contract §5.4 |

## 16. Additions of 2026-10-08 (CPD-0013)

| Kind | Form or values | Defined in |
|---|---|---|
| **registration record** (term) | the dated record beside the registry by which an outlet becomes `registered`: authority, selection rule, every attribute set with its source, what was left unknown | CPD-0013 §1; [corpus supply](../corpus_supply/INDEX.md) §18 |
| **routine case** (term) | a registry-review case with the action `CONFIRM_ID_AND_COMPLETE_ATTRIBUTES`, no warning that needs a judgement and an unchanged id | CPD-0013 §1 |
| **canary subset** (term) | the outlets registered for the first real canary; a technical subset, never a sample | CPD-0013 §2 |
| crawl-delay mode | `binding_minimum`, `record_only` | CPD-0013 §5 |
| policy refusal (added) | `robots_crawl_delay_exceeds_limit` | [acquisition](../acquisition/INDEX.md) §6 |
| policy versions | `canary/2026-10-08.1` (acquisition policy and schedule policy of the first canary) | CPD-0013 §3–§4 |
| schema ids | `coprepan-acquisition-policy/v2` (replaces `v1`; no `v1` policy was ever decided), `coprepan-registry-registration/v1` | the indexes above |

## 17. Additions of 2026-10-08 (CPD-0014)

| Kind | Form or values | Defined in |
|---|---|---|
| crawler name / robots token | `PanhispanicMediaResearchBot` / `panhispanicmediaresearchbot` | CPD-0014 §1 |
| **interim primary preservation** (term) | a preservation root that is the primary for a bounded scope until a named target replaces it. **Not a backup** and not the long-term target | CPD-0014 §5 |
| **backup** (term, role `BACKUP`) | a second, independent physical copy of `PRESERVATION`, on another volume, verified separately. A copy on the primary's volume is not one | CPD-0014 §4; [storage](../storage/INDEX.md) §5 |
| **role separation** (term) | the rule that no two storage roles share a root or nest, the checkout included | CPD-0014 §4 |
| root identity | the target marker `coprepan_preservation_target.json` (`target_id`), not a drive letter or mount; the id of the interim root is `coprepan-preservation-interim-d` | CPD-0014 §5, §7 |
| role mapping to CO.RA.PAN | `REPO` = `REPOSITORY`; `DATA_WORKSPACE` and `RUNTIME` = `RUNTIME`; `BACKUP_SECONDARY` = `BACKUP`; `REVIEW` = a logical role bound to `EXCHANGE` | CPD-0014 §2 |
| names of physical roots | `coprepan`, `coprepan_workspace`, `coprepan_storage` beside `corapan`, `corapan_workspace`, `corapan_storage`; on institutional storage `projects/panhispanic_media_corpora/{corapan,coprepan}` | CPD-0014 §3 |
| environment variable (added) | `COPREPAN_BACKUP_ROOT` | `.env.example` |

## 18. Additions of 2026-10-08 (CPD-0015)

| Kind | Form or values | Defined in |
|---|---|---|
| contract id | `crosscorpus-storage/v1` (bundle directory `contracts/crosscorpus-storage-v1/`) | CPD-0015 §1 |
| **holding** (term) | a division of a corpus's storage with its own primary and backup status: `PRODUCTION`, `HISTORIC`. Not a corpus, not an id family | contract §2 |
| configuration states | `NOT_DECLARED`, `NOT_CONFIGURED`, `DEFAULTED`, `UNUSABLE`, `UNREACHABLE`, `READ_ONLY`, `AVAILABLE` | contract §4 |
| separation codes | `ROLE_SHARED`, `ROLE_NESTED`, `BACKUP_NOT_INDEPENDENT`, `VOLUME_UNKNOWN`, `FOREIGN_CORPUS_OVERLAP` | contract §5 |
| object states (contract) | `PRESERVED`, `PENDING`, `REFUSED`; here `RAW_PRESERVED`, `PRESERVATION_PENDING`, a `ContentRefusal` | contract §7 |
| backup states | `NOT_CONFIGURED`, `CONFIGURED_NO_COPY`, `COPY_UNVERIFIED`, `NOT_INDEPENDENT`, `INDEPENDENCE_UNKNOWN`, `BACKUP_VERIFIED` | contract §9 |
| preservation routes | `direct`, `spooled`, `workspace` (`core_pipeline.PackPreservation.route`) | CPD-0015 §3 |
| spool pending record | `state/pending/<area>--<object_id>.json` | CPD-0015 §4 |
| local copy states (2026-12-20) | `DUAL` (a pending pack with a verified spool copy of pack and index on another volume than the runtime), `SINGLE` (anything less); never a preservation state | CPD-0068 §1 |
| raw basis (2026-12-20) | `RAW_PRESERVED` (a verified master on the share), `LOCAL_VERIFIED` (two verified local copies, not preserved); unit field `raw_basis`, processing-ledger field `delivery.raw_basis` | CPD-0068 §3 |
| **local unit** (term, 2026-12-20) | a closed run published for processing before preservation: `coprepan-exchange-local-unit/v1` in `intake/<intake_id>/units_local/<run_id>.json`, write-once, superseded (never rewritten) by the regular unit | CPD-0068 §3 |
| export exclusion (2026-12-20) | `PRESERVATION_PENDING_LOCAL`: a processed document whose current raw basis is `LOCAL_VERIFIED`; stock field `local_basis`, index meta `deferred_local` | CPD-0068 §3 |
| preservation modes of a start (2026-12-20) | `DIRECT`, `DEFERRED_LOCAL` (the share unavailable; the target identity pinned from the cache, `identity_source: CACHED_LAST_VERIFIED`) | CPD-0068 §2 |
| intake lifecycle (2026-12-20) | `ACQUISITION_OPEN`, `ACQUISITION_CLOSED`, `PRESERVATION_PENDING_LOCAL`, `PRESERVATION_COMPLETE`, `FINALIZATION_WAITING`, `FINALIZED`; `release_eligible` | CPD-0068 §5 |
| worker ensure answers (2026-12-20) | `started`, `alive`, `stopped_by_operator`, `refused` (`preservation_worker_supervisor.py ensure`) | CPD-0068 §6 |
| **sister** (term) | the other corpus's checkout, `corapan`, beside this one; read by the joint-check command only, never by a test | CPD-0015 §5 |

## 19. Additions of 2026-10-08 (CPD-0018)

| Kind | Form or values | Defined in |
|---|---|---|
| extractor arms (wrappers, `EXPERIMENTAL`, not adopted) | `trafilatura/2.3.1.w1`, `readability_lxml/0.9.w1`, `justext/3.0.2.w1`: tool version, then the wrapper revision | CPD-0018 §1 |
| record field (added, candidates only) | `candidate`: tool, tool version, wrapper revision, parameters, what the mapping loses | CPD-0018 §4 |
| schema id minted | `coprepan-extraction-review-package/v1` (the manifest of a review package: files with digests, the key by digest only) | [extraction](../extraction/INDEX.md) §9 |
| **pilot package** (term) | a review package built on material that does not meet the gold-sample design; it tests the instrument and the codebook and yields no gold | [extraction](../extraction/INDEX.md) §9 |

## 20. Additions of 2026-10-09 (CPD-0019)

| Kind | Form or values | Defined in |
|---|---|---|
| component versions | `robots-parser/3`, `access-control/2`, `channel-parser/2`, `canary-driver/3`, `expansion-order/1` | CPD-0019 §1–§5 |
| budget groups of a canary | `item`, `other` (robots files and registered channel documents), `expansion` (documents a channel names) | CPD-0019 §4 |
| request-log field (added to `PLANNED` rows) | `expansion_depth`: 0 for a registered channel document, 1 and more below it | CPD-0019 §4 |
| receipt field (added) | `expansion_requests`: `total`, `by_outlet` | CPD-0019 §4 |
| policy version | `canary/2026-10-09.1` (the canary policy with one more disabled channel) | CPD-0019 §6 |
| **analytic flags of source discovery** (a reading aid, not a state machine) | `IMPORTED`, `DISCOVERED`, `QUALIFIED`, `REGISTERED`, `ACQUISITION_VERIFIED`, `OPERATIONALLY_STABLE` | CPD-0019 §8 |
| route classes of the inventory | `STANDARD_CHANNEL_CANDIDATE`, `INDEX_EXPANSION_CANDIDATE`, `LISTING_ONLY`, `ACCESS_CONTROL_HOLD`, `CLOSED`, `NO_ROUTE_KNOWN` | [corpus supply](../corpus_supply/INDEX.md) §19 |
| evidence levels of a researched channel | `search_evidence`, `legacy_evidence`, `cms_pattern_inference`, `unknown` | [corpus supply](../corpus_supply/INDEX.md) §19 |
| legacy classes (audit of 2026-10-09) | outlets: `LEGACY_PRODUCTIVE_REPEATED`, `LEGACY_PRODUCTIVE_SPORADIC`, `LEGACY_NEVER_PRODUCTIVE`, `LEGACY_NO_CHANNEL`; channels: `PRODUCTIVE_REPEATED`, `PRODUCTIVE_ONCE_OR_SPORADIC`, `NEVER_SUCCESSFUL`, `NO_EVIDENCE` | `scripts/legacy_discovery_audit.py` (`rules`) |
| **prediscovery** (term) | passive research about an outlet's discovery routes on a stated day: search results and third-party pages; never a request to a publisher; its entries are hypotheses | CPD-0019 §8 |
| **registration proposal** (term) | a file that names outlets, attributes, channels and evidence for a registration and registers nothing; applied by the operator | CPD-0019 §9 |
| channel slugs from research | `<kind>_r<nnn>` (`rss_r001`): a channel that comes from prediscovery, not from the legacy import; its `legacy_observed` is empty | the proposal of 2026-10-09 |
| schema ids minted | `coprepan-discovery-coverage/v1`, `coprepan-canary-findings-replay/v1`, `coprepan-legacy-discovery-audit/v1`, `coprepan-source-discovery-inventory/v1`, `coprepan-registry-registration-proposal/v1` | the modules and scripts named in CPD-0019 |

## 21. Additions of 2026-10-09 (CPD-0020)

| Kind | Form or values | Defined in |
|---|---|---|
| component versions | `channel-parser/6` (F8, F10, F13: 2026-10-09), `candidate-filter-generic/3` (allow patterns apply to listed candidates only), `access-control/4` (F15, block pages: 2026-10-09), `access-hold-scope/1`, `robots-decision/3` (CPD-0027), `canary-driver/5` (F9: 2026-10-09), `expansion-order/2`, `candidate-budget-order/1`, `numbered-pagination/1` | CPD-0020 §1–§3 |
| qualification reason (added) | `generic: listed_by_a_listing_channel_and_no_outlet_allow_rule` (decision `DEFERRED`) | CPD-0020 §2 |
| **listing channel** (term) | a registry channel of kind `archive` or `section_page`: an HTML page that lists articles beside navigation | CPD-0020 §2 |
| **analytic stages** (a reading aid; the flags of CPD-0019 §8 under the brief's names) | `RESEARCHED`, `CANDIDATE`, `TECHNICALLY_QUALIFIED`, `REGISTERED`, `ACQUISITION_VERIFIED`, `OPERATIONALLY_STABLE` | CPD-0020 §5 |
| classification of a research entry | `KNOWN_IDENTICAL`, `KNOWN_ADDITIONAL_EVIDENCE`, `NEW_CHANNEL_FOR_EXISTING_OUTLET`, `OUTLET_ALREADY_PROPOSED`, `NEW_OUTLET_CANDIDATE` | `scripts/consolidate_source_discovery.py` |
| disposition of a research entry | `WAVE_C`, `LATER_WAVE`, `EVIDENCE_FOR_REVIEWED_WAVE`, `EVIDENCE_ONLY`, `NEEDS_CURRENT_EVIDENCE`, `DIFFERENT_CADENCE`, `HOLD_LEGAL_REVIEW` | the same |
| review labels of a proposal (recommendations, not states) | `READY_FOR_REGISTRATION_REVIEW`, `NEEDS_VERIFICATION`, `DEFER` | `config/registry_review/extended_canary_review_2026-10-09.json` |
| **outlet candidate** (term) | an outlet named by research that is not in the registry; it has a *proposed* id only | CPD-0020 §5 |
| **new outlet** (term, registry) | an outlet that was never in the legacy system: registered only by an applied proposal; no legacy alias, no legacy row | CPD-0020 §6 |
| coverage field (added) | `turned_away_newer_than_oldest_newly_kept` (replaces, as the measure of an ordering loss, `…_oldest_kept`) | CPD-0020 §1 |
| schema ids minted | `coprepan-discovery-coverage/v2`, `coprepan-candidate-budget-replay/v1`, `coprepan-source-qualification-overview/v1`, `coprepan-registry-registration-review/v1`; received: `coprepan-prediscovery-external-research/v1` (the operator's supplement) | the modules, scripts and files named in CPD-0020 |

## 22. Additions of 2026-10-10 (CPD-0029)

| Kind | Form or values | Defined in |
|---|---|---|
| **intake** (term) | a bounded run that polls the channels of a frozen plan again and again until a deadline fixed at its start, requests what is new, and ends by itself; one at a time; not a production schedule | CPD-0029 |
| **intake plan** (term) | the outlets, channels, poll intervals and budgets of one intake, derived from an intake-readiness file; a tracked file, committed once | CPD-0029 §1, `intake.build_plan` |
| intake id | `in1-<YYYYMMDD>-<label>` (`in1-20261010-24h`); also the name of its state directory `<RUNTIME>/intake/<id>/` and of its scheduled task `coprepan-intake-<id>` | `scripts/intake_operator.py` |
| intake status | `RUNNING`, `FINALIZING`, `STOPPED`, `FAILED`, `BLOCKED`, `COMPLETED`; receipt outcome also `PARTIAL` (completed, verification not `PASS`) | `intake.py` |
| poll class of a channel | `feed`, `sitemap`, `large_sitemap`, `sitemap_index`, `listing`, `bulk` | CPD-0029 §2, `intake.channel_class` |
| **novelty class** of a candidate (term) | `known_before_intake`, `first_poll_undated`, `new_dated_in_window`, `new_undated_later_poll`, `older_than_window`: what a candidate is to an intake. Only the third and the fourth say *new* | CPD-0029 §5, `intake.novelty` |
| refusal reasons (added, on the request log) | `intake_budget_exhausted`, `intake_deadline_reached`, `intake_permission_withdrawn` (decision `DENY`; no request was made) | `intake.IntakeFetcher` |
| authorisation kind (added) | `DELEGATED_INTAKE_AUTHORIZATION`; ids `DIA-<date>-<n>`; records under `config/intake/authorizations/` | CPD-0029 §10 |
| **anomaly flag** (term) | a mechanical hint about a fetched page from its URL and the extraction's own measurements (`intake-anomaly-flags/1`); a reason to look, never a label a person gave, never a filter | CPD-0029 §15, `intake_report.flags_of` |
| component versions | `intake-controller/1`, `intake-anomaly-flags/1` | `intake.py`, `intake_report.py` |
| schema ids minted | `coprepan-intake-plan/v1`, `coprepan-intake-state/v1`, `coprepan-intake-receipt/v1`, `coprepan-intake-authorization/v1`, `coprepan-intake-measurement/v1`, `coprepan-intake-review-package/v1`, `coprepan-identity-adoption-review/v1` (CPD-0028) | the same |

## 23. Additions recorded 2026-10-22 (CPD-0023, CPD-0030, CPD-0031, CPD-0032)

*Recorded by the consistency audit of 2026-10-22: the runs that introduced these terms did not add them here (AGENTS §12). Each
row restates its defining record; nothing is defined anew.*

| Kind | Form or values | Defined in |
|---|---|---|
| authorisation kind | `DELEGATED_OPERATOR_AUTHORIZATION`; ids `DOA-<date>-<n>`; records under `config/operator_authorizations/`, schema `coprepan-operator-authorization/v1` | CPD-0023 §2 |
| **NEW_FS** (term) | the institutional file system (the HRZ project share) and CO.PRE.PAN's root on it; the PRESERVATION primary since 2026-10-18 | CPD-0030 §1, Phase C |
| target ids | `coprepan-preservation-newfs` (PRODUCTION · PRESERVATION on NEW_FS), `coprepan-archive-newfs-legacy` (LEGACY · PRESERVATION on NEW_FS); the marker's schema `coprepan-preservation-target/v1` | CPD-0030 §1, CPD-0032 §1 |
| identity check of the PRESERVATION root | T1/T2 (contract §6); refusal `TARGET_IDENTITY_MISMATCH` (`StorageTargetIdentityMismatch`); unset expected identity and no marker: `IDENTITY_UNRECORDED` | CPD-0030 §2 |
| environment names (identities and per-process roots, not roles) | `COPREPAN_PRESERVATION_TARGET_ID`; `COPREPAN_LEGACY_ARCHIVE_ROOT`, `COPREPAN_LEGACY_ARCHIVE_TARGET_ID`, `COPREPAN_LEGACY_BACKUP_ROOT` | CPD-0030 §2, CPD-0032 §1 |
| pre-copy outcomes | `COPIED`, `SKIPPED_JOURNALLED`, `ALREADY_PRESENT`, `CONFLICT`, `SOURCE_CHANGED`, `FAILED`; receipt state `PRE_COPY_NOT_PRIMARY` | CPD-0030 §3–§4, `preservation_migration.py` |
| **protected fallback** (term) | the former interim primary on `D:`: kept unchanged, not configured, never renamed into a backup | CPD-0030 Phase C |
| holding (added value) | `LEGACY`: archived originals of superseded systems, beside `PRODUCTION` and `HISTORIC` (§18) | contract §2.3, CPD-0031 |
| reference table | `archive_tree` (the checks A2–A5 of an archived tree) | contract §12–§13, CPD-0031 |
| archive tree | `coprepan`: the frozen legacy repository as one tree of CO.PRE.PAN's LEGACY holding | CPD-0032 §2 |
| standing of the legacy press corpus | `legacy_frozen`: a frozen legacy research holding; not `native_v3`, not production, never a pipeline input | CPD-0032 §3 |

## 24. Additions of 2026-11-14 (CPD-0033)

| Kind | Form or values | Defined in |
|---|---|---|
| **resource policy** (term) | the tracked limits of CO.PRE.PAN's shared I/O: `config/resource_policy.json`, schema `coprepan-resource-policy/v1`, versions `YYYY-MM-DD.n` | CPD-0033 §1 |
| **share gate** (term) | the persisted back-off in front of every resolution of the PRESERVATION root; state `<RUNTIME>/state/share_gate.json`, schema `coprepan-share-gate-state/v1`; its refusal `ShareBackingOff` is an unreachable root | CPD-0033 §2 |
| **sibling advisory** (term) | CO.RA.PAN's observation of the share (`corapan-preservation-mode/v1`), named by `COPREPAN_SIBLING_PRESERVATION_STATE`; states `NO_SIGNAL`, `UNREADABLE`, `UNRECOGNISED`, `STALE`, `SHARE_DEGRADED`, `SHARE_SLOW`, `SHARE_RECOVERING`, `SHARE_NORMAL`; only the degraded, the slow and the recovering state change anything, and only towards caution | CPD-0033 §3 |
| pause file | `<RUNTIME>/state/PAUSE_IO`: stops new shared I/O of every CO.PRE.PAN process at its next decision point | CPD-0033 §5 |
| **quiet window** (term) | a weekly local-time interval of the resource policy in which no CO.PRE.PAN maintenance on shared storage starts or continues | CPD-0033 §1 |
| **manifest index** (term) | the local, rebuildable copy of a target's preservation manifests: `<RUNTIME>/cache/preservation_manifests/<target id>/<area>/<object id>.json` | CPD-0033 §4, `preserved_index.py` |
| read origin of a preserved pack | `PRESERVATION_ROOT`, `VERIFIED_LOCAL_COPY` (only right after the pack was preserved and verified in the same step) | CPD-0033 §4, `core_pipeline.open_preserved_pack` |
| backup modes | `FULL` (every object re-hashed on both roots; on order, or when no verified receipt of this primary exists), `INCREMENTAL` (the regular run) | CPD-0033 §6 |
| backup evidence outcomes (added) | `RESTAMPED` (a changed timestamp, same bytes), `REUSED_EVIDENCE` (a count, not a journal state); problems `SOURCE_CHANGED_SINCE_BACKUP`, `MISSING_ON_PRIMARY`, `DIFFERENT_ON_BACKUP`, `FIXITY_MISMATCH_PRIMARY`, `FIXITY_MISMATCH_BACKUP`, `TREE_DIGEST_DIVERGES` | CPD-0033 §6, `primary_backup.py` |
| backup run outcomes | `BACKUP_VERIFIED`, `DEFERRED`, `STOPPED`, `NOT_VERIFIED`; recorded in `_backup/last_run.json` | CPD-0033 §6 |
| backup health levels | `OK`, `WARNING`, `FAILURE` | CPD-0033 §7 |
| intake state field (added) | `held_because`: why no request is made now (pending beyond its bounds, the pause file, a floor) | CPD-0033 §5 |
| component versions | `intake-controller/2` (supersedes `/1` for new plans) | CPD-0033 §5, `intake.py` |

## 25. Additions of 2026-11-14 (CPD-0035)

| Kind | Form or values | Defined in |
|---|---|---|
| **maintenance calendar** (term) | the days and the scheduled start of CO.PRE.PAN's automatic maintenance on shared storage: `maintenance_calendar` of the resource policy; Monday–Friday, 08:00, zone `Europe/Berlin` (EU rule, `resource_policy.local_time`) | CPD-0035 §1 |
| **missed weekday slot** (term) | a scheduled start of the calendar, plus its grace, that passed without a newer verified backup receipt; the unit of the backup's health | CPD-0035 §2 |
| backup run outcomes (supersede the list of §24) | `BACKUP_VERIFIED`, `SCHEDULED_PAUSE`, `DEFERRED_RESOURCE_PRIORITY`, `DEFERRED_SHARE_UNAVAILABLE`, `STOPPED`, `NEEDS_FULL_AUTHORIZATION`, `FAILED` (was `NOT_VERIFIED`; still read in an old `last_run.json`) | CPD-0035 §2–§3 |
| backup modes (amends §24) | `FULL` only on the operator's order (`run --full`); no longer automatic without a receipt | CPD-0035 §3 |
| share gate purpose | `transfer`: a new preservation transfer; also held while the sibling advisory is `SHARE_SLOW` or `SHARE_RECOVERING`, or `PAUSE_IO` exists | CPD-0035 §4 |
| intake state fields (added) | `catch_up` (backlog, attempted, preserved, held_because), `catch_up_hour` / `cache_warm_hour` (hourly budgets), `manifest_cache` (missing, checked_at), `finalization_waits` | CPD-0035 §4–§5 |
| refusal | `CacheIncomplete`: a promotion that would read more than 200 manifests from the share is deferred (an unreachable root to the pipeline) | CPD-0035 §5, `preserved_index.py` |
| acquisition operations states | `DISABLED`, `READY`, `RUNNING`, `PAUSED`, `DEGRADED`, `BLOCKED` (`storage_contract.py status` → `operations.acquisition`) | CPD-0035, `scripts/storage_contract.py` |
| source-health recommendation (term) | `READY`, `READY_WITH_LIMITATIONS`, `REPAIR_REQUIRED`, `REQUALIFICATION_REQUIRED`, `HELD`, `NOT_REGISTERED`: a technical screening from stored evidence, schema `coprepan-source-health/v1`; not a quality judgement, not an access decision, not `OPERATIONALLY_STABLE` | `scripts/build_source_health.py` (2026-11-14) |
| source-health channel status | `OK`, `PARTIALLY_UNAVAILABLE`, `UNAVAILABLE`, `HISTORICAL_ENTRIES_ONLY` (every entry first listed was dated before the window), `STOCK_ONLY`, `NO_NEW_ENTRIES`, `NOT_POLLED`, `HELD`, `DISABLED_BY_POLICY`, `NOT_USABLE`, `NOT_QUALIFIED` | same |
| fetch limit (added) | `total_seconds`: one request in all, besides `timeout_seconds` per socket operation | CPD-0035 amendment, `fetcher.py` |

## 26. Additions of 2026-11-15 (CPD-0038, CPD-0039)

| Kind | Form or values | Defined in |
|---|---|---|
| **CORE** (term) | the quality-assured Spanish-language press text of CO.PRE.PAN: the documents a content-quality rule set accepts. Membership is a property of the text alone -- never of section, scope, genre, metadata completeness, declared AI use or agency origin. *Candidate rule set*: `content-quality/3`; no rule set is binding yet | CPD-0039 §1 |
| content-quality rule sets | `content-quality/1` (frozen, history), `/2` (CPD-0038, history), `/3` (CPD-0039, preferred candidate: `/2` without `machine_text`); lifecycle `CANDIDATE` | `content_quality.py` |
| extraction schema | `extraction/2`: `extraction/1` plus the block kind `subtitle` and the optional block field `module` | CPD-0039 §2, `extraction.py` |
| block / unit kind | **`subtitle`**: a subtitle, bajada or standfirst the publisher sets apart; role `title`, surface `title`, never counted; `basis` `stated_by_page` or `subtitle_markup` | CPD-0039 §2; analysis contract §5.4 |
| block module | `ai_summary`: a block inside a summary the page declares machine-made; never BODY | CPD-0039 §2 |
| extractor versions | `article_html/0.1.0` (`extraction/1`, CPD-0038), `article_html/0.2.0` (`extraction/2`, CPD-0039); both `CANDIDATE` | `extraction_article.py` |
| **publisher statement** (term) | a value copied verbatim from the page's markup with the place it came from (`publisher-metadata/1`); distinct from a derivation, a text relation and a content classification | CPD-0039 §3 |
| layer ids | `section-iptc/1`, `editorial-scope/1`, `genre-placement/1`, `genre-declared/1`, `ai-disclosure/1`, `agency-credit/1`, `text-reuse/1`; one artifact `editorial-metadata/1` (stage `enrichment`) | CPD-0039 §3 |
| mapping and taxonomy ids | `section-map/1` (`config/taxonomy/section-map_1.json`); IPTC extracts `config/taxonomy/iptc-mediatopic_2026-09-30.json`, `iptc-genre_2024-02-13.json` (schema `coprepan-iptc-extract/v1`) | CPD-0039 §3, `iptc.py` |
| **editorial scope** values | `local`, `regional`, `subnational` (below the country, local or regional not decided from the name), `national`, `international` | `editorial_metadata.py` |
| **genre placement** vs **declared genre** | a section that names a kind of text (`opinion`, `editorial`, `letters`, `analysis`, `interview`, `reportage`, `essay`, `cartoon`, `obituary`) vs a genre the page declares for the article (`opinion`, `editorial`, `analysis`, `background`, `review`, `satire`, `live_coverage`, `ask_public`, `interview`, `reportage`) | same |
| **AI disclosure** values | article text: `generated`, `assisted`, `translated`, `unclear`; components: `summary`, `audio`, `image`; absent: state `unknown` (`no_disclosure_observed`, `components_only`, `site_wide_statement_only`) | `provenance.py` |
| **agency credit** | agencies (closed list in `provenance.AGENCIES`, `unspecified` for "Agencias"); `agency_use`: `verbatim_declared` (reserved), `edited_declared`, `joint_credit`, `credit_only` | `provenance.py` |
| **text reuse** (term) | the same BODY text in two documents (8-word shingle containment ≥ 0.9): `syndicated_copy_of` across outlets, `duplicate_of` within one; an order of appearance, not a finding of origin | `text_reuse.py` |

## 27. Additions of 2026-11-15, later (CPD-0040)

| Kind | Form or values | Defined in |
|---|---|---|
| extractor version | `article_html/0.3.0` (`extraction/2`, `CANDIDATE`, the preferred one): the title is the `h1` that is the stated headline, or none; bounded subtitle paths | `extraction_article.py` |
| **title unknown** (state) | a page with no title block: no `h1` is the article's headline (a logo, the site's name, a section label); the page's own headline statement stays in `metadata.title` with its basis | CPD-0040 §1 |
| layer id / artifact | `agency-credit/2`; `editorial-metadata/2` (= `/1` with `agency-credit/2` in place of `/1`) | CPD-0040 §2, `enrichment.py` |
| **agency role** values | `credited` (author or source of the published text), `co_credited` (with the outlet's newsroom or publisher, named in `credited_with`), `material_source` (named as the source of material used) | `provenance.py` |
| **declared use** values | `verbatim_declared`, `edited_declared`, `material_used_declared`, `not_stated` -- only an explicit statement sets one | same |
| agency unknown reasons | `agency_named_as_quoted_source_only`, `no_agency_credit_observed` | same |
| rule version | `text-reuse/2` | CPD-0040 §3, `text_reuse.py` |
| **text match** values | `exact` (the same canonical BODY text: NFC, invisible characters removed, white space folded; nothing else), `near_identical` (each ≥ 0.9 of its shingles in the other, not exact), `contained` (only the shorter one is) | same |
| **canonical BODY text** (term) | the BODY with the technical normalisations of `text-reuse/2` only; case, punctuation, quotation marks, digits and wording are kept | same |
| **blind control** (term) | a human control sample frozen before review: cases, questions and the machine's answers fixed by digest; the reader sees page evidence, never the machine's answer; random and targeted components reported apart | CPD-0040 §5 |

## 28. Additions of 2026-11-15, evening (CPD-0041)

| Kind | Form or values | Defined in |
|---|---|---|
| extraction schema | `extraction/3`: `extraction/2` plus the optional block field `selection` (`rule`, `decision`, `reason`) | `extraction.py` |
| **BODY selection** (term) | the block-by-block decision of a versioned rule about BODY membership against the container rule; every changed block keeps its text and position and names the rule and the reason, so the BODY before the selection is read back from the record | CPD-0041 §1, `extraction_body.py` |
| selection decisions | `excluded` (role `non_body`), `included` (role `body`) | `extraction.py` |
| selection reasons (excluded) | `form_control`, `no_text`, `module_advertising`, `module_share`, `module_related`, `module_newsletter`, `module_breadcrumb`, `module_tags`, `module_byline`, `module_caption`, `module_date`, `module_social_embed`, `module_media_controls`, `module_page_controls`, `module_channel_promo`, `provenance_ai_note`, `provenance_agency_note`, `duplicate_block`, `trailing_heading`, `outlet_template`, `repeated_label` | same |
| selection reasons (included) | `lead_paragraph`, `stated_article_body` | same |
| rule versions | `body-select/1` (the structural rules), `body-templates/1` (the template table's rule) | `extraction_body.py` |
| extractor version | `article_html/0.4.0` (`extraction/3`, `CANDIDATE`, the preferred one) | same |
| **outlet template** (term) | a block one outlet prints in at least 5 unrelated articles of the reference population (articles sharing more than 0.2 of their other 8-word shingles count as one story); pinned as digests, never texts, in `config/extraction/body-templates_1.json`; 3-4 unrelated articles: **recurring**, kept and reported | CPD-0041 §1 |
| layer id | `body-quality/1`: `clean`, `cleaned`, `residual_suspect`, `incomplete`, `not_article` -- a statement about the extraction, apart from the CORE decision | `body_quality.py` |
| layer id / artifact | `agency-credit/3` (`/2` that does not read blocks excluded as foreign page modules); `editorial-metadata/3` | `provenance.py`, `enrichment.py` |

## 29. Additions of 2026-11-16 (CPD-0042)

| Kind | Form or values | Defined in |
|---|---|---|
| extractor version | `article_html/0.4.1` (`extraction/3`, `CANDIDATE`, the preferred one): 0.4.0 with no cut-off copy of a BODY block's beginning included and a teaser card inside the article not taken for a list | `extraction_body.py` |
| feature version | `content-features/2`: `/1`'s features and `stated_body_text_characters` (the stated articleBody as text: markup, scripts and embedded social posts out), `declares_live_blog` (a top-level schema.org `LiveBlogPosting`, not a static article in live-blog markup) | `content_quality.py` |
| rule set | `content-quality/4` (`/3` with completeness against the stated text and a declared live blog as live coverage; reads `content-features/2`) | same |
| layer id | `body-quality/2` (`/1` with `incomplete` against the stated text) | `body_quality.py` |
| **answer basis** (term) | where an answer of a filled control form comes from: `OPERATOR_CONFIRMED` (human gold), `TECHNICALLY_VERIFIED` (a fact from the stored page), `AGENT_ASSESSED` (the agent's judgement), `UNRESOLVED`; only the first is gold, and `merge` scores it apart | CPD-0042 §1, `scripts/study_body_quality.py` |
| **static live markup** (term) | a `LiveBlogPosting` whose `liveBlogUpdate` items -- at least two -- all carry one publication time: a static article a CMS wraps in live-blog markup | `content_quality.py` |

## 30. Additions of 2026-11-16 (CPD-0043)

| Kind | Form or values | Defined in |
|---|---|---|
| extractor version | `article_html/0.4.2` (`extraction/3`, `CANDIDATE`, the preferred one): 0.4.1 with the stated articleBody read as text, `unstructured_text` includable when stated, linked paragraphs built as prose, the lead past an opening caption | `extraction_body.py` |
| selection reason | `linked_paragraph` (included): a paragraph the container rule dropped for its link share, built as prose (three unlinked words before the first link, no label colon, a sentence end) between two BODY blocks | `extraction.py`, `extraction_body.py` |
| **parser revision** (term) | `extraction_body.REVISIONS`: the behaviour of the one BODY parser per extractor version (`0.4.0` → 0, `0.4.1` → 1, `0.4.2` → 2); a version's revision never changes | `extraction_body.py` |
| schema ids | `coprepan-body-review-package/v1` (a frozen review package: manifest with `package_id` and every file's SHA-256), `coprepan-body-review-case/v1` (a blind case), `coprepan-body-review-key/v1` (the sealed machine labels), `coprepan-body-review-event/v1` (one answer), `coprepan-body-review-judgments/v1` (the export), `coprepan-body-review-result/v1` (the score) | `body_review.py` |
| **review package** (term) | the frozen set of cases a reviewer judges, written outside the repository; `package_id` is the digest of its case listing (fetch ids, body digests, block indexes and text digests) | same |
| **blind answer** / **revised after reveal** (terms) | a case answered without its machine labels shown; a case changed after its machine labels were shown is `revised_after_reveal` and not blind; diagnostic mode answers are never blind | same |
| review vocabularies | block: `article`, `foreign`, `unsure`; title: `correct`, `wrong`, `unsure`; completeness: `complete`, `beginning_missing`, `middle_missing`, `end_missing`, `not_assessable`; CORE: `yes`, `no`, `unsure`; page types: `news_report`, `opinion`, `interview`, `feature`, `live_ticker`, `preview_or_service`, `recipe_or_howto`, `sports_with_tables`, `list_or_ranking`, `gallery_or_video`, `agency_wire`, `sponsored_or_press_release`, `paywall_or_teaser`, `section_or_index_page`, `not_an_article` | same |
| comparison form | `content_quality.stated_body_text` (one stated articleBody as text, as `content-features/2` measures it); `extraction_body._comparable` (no white space before closing or after opening punctuation): comparison values only | `content_quality.py`, `extraction_body.py` |

## 31. Additions of 2026-11-16 (CPD-0044)

| Kind | Form or values | Defined in |
|---|---|---|
| **text view** (term) / version | `docview/1`: a page's body text split at HTML block boundaries only, with markup facts per segment; shares no rule with any extractor | `docview.py` |
| **segment** (term) | the text between two block boundaries of the text view; addressed by index and the SHA-256 of its text | same |
| **development population** (term) | every stored page development has read (`coprepan-development-population/v1`: ids, address digests, counts) | `scripts/gold_review.py development-population` |
| **holdout** / **holdout register** (terms) | pages acquired for an independent validation; their runs listed in `config/validation/holdout_runs.json` (`coprepan-holdout-runs/v1`) before any read, never removed, invisible to development studies | `validation_holdout.py` |
| package kinds | `HOLDOUT` (the independent validation), `DIAGNOSTIC` (development material, not independent), `PRACTICE` (never gold) | `gold_review.py` |
| classification | `DEVELOPMENT_DIAGNOSTIC / NOT_INDEPENDENT_HOLDOUT`: a review population drawn from the development population | CPD-0044 |
| codebook id | `gold-body-codebook/1` | [codebook](../intake/validation/GOLD_CODEBOOK_1.md) |
| gold labels | `body`, `title`, `standfirst`, `caption`, `embed`, `foreign`, `unsure`; unlabelled at closing: `foreign_implicit` | `gold_review.py` |
| gold case vocabularies | source: `complete`, `truncated`, `not_visible`, `not_an_article_page`, `not_assessable`; outside the view: `beginning`, `middle`, `end`; CORE: `yes`, `no`, `unsure`; CORE reasons: `too_short`, `not_an_article`, `live_or_updates`, `list_or_service`, `mostly_structured`, `paywall_or_truncated`, `sponsored`, `not_editorial`, `not_spanish`, `other` | same |
| schema ids | `gold-body-package/v1`, `gold-body-case/v1`, `gold-body-event/v1`, `gold-body/v1` (frozen gold: labels by segment and offset, no publisher text), `gold-body-predictions/v1`, `gold-body-result/v1`; `coprepan-body-review-result/v2` (design-weighted); `coprepan-gold-effort/v1` | `gold_review.py`, `gold_score.py`, `body_review.py`, `scripts/study_gold_effort.py` |
| **replicate** (term) | a document's place in its outlet's draw order; replicate 1 (one per outlet) is a probability sample on its own | `gold_review.draw_per_outlet` |
| **missed span** (term) | a run of at least 3 consecutive gold BODY words the machine BODY does not cover | `gold_score.py` |
| estimands | `outlets` (each outlet once) and `documents` (each fetched document once) | `gold_score.py` |

## 32. Additions of 2026-11-28 (CPD-0045)

| Kind | Form or values | Defined in |
|---|---|---|
| layer / version | `text-types/1`: `title`, `subtitle`, `subheading`, `body`, `caption`; `DEFAULT_POPULATION` = `body` | `text_types.py` |
| **text type** (term) | the editorial role of a unit in the typed stock; never document quality, CORE, genre, origin or provenance | same |
| **subtitle** / **standfirst** | one thing (bajada, dek): `subtitle` in extraction, text types and codebook v2; *standfirst* in codebook v1 only | same |
| codebook / instructions | `gold-body-codebook/2` (adds `subheading`, renames `standfirst` to `subtitle`); `agent-annotator/1` | docs/intake/validation |
| **agent reference** (term) | a reference built by agent annotators, adjudication, conservative exclusion and BAEA; sealed; **never human gold** | `agent_reference.py` |
| schema ids | `agent-reference-packet/v1`, `agent-reference-annotation/v1`, `agent-reference-body/v1`, `baea-item/v1`, `baea-items/v1`, `baea-event/v1`, `coprepan-source-holds/v1`, `coprepan-source-monitor-run/v1`, `agent-reference-trial/v1` | `agent_reference.py`, `baea.py`, `source_monitor.py` |
| reference bases | `agreed`, `adjudicated`, `conservative_exclusion`, `baea_pending`, `adjudication_missing` | `agent_reference.py` |
| trigger kinds | `disagreement`, `doubt`, `stated_body_left_out`, `body_not_stated`, `hidden_body`, `core`, `source_state` | same |
| routes | `adjudicate`, `conservative_exclusion`, `record` | same |
| **BAEA** (term) | Blinded AI-Assisted Expert Adjudication: the operator answers prepared items (`decision`, `case_check`), blind to every extractor | `baea.py` |
| **mixing** (term) | words of another text type inside a population (e.g. a subheading in the BODY) | `gold_score.py` |
| versions | `source-profile/1`, `drift-check/1`; drift states `OK`, `ANOMALY`, `INSUFFICIENT_DATA` | `source_monitor.py` |
| **hold** (term) | a source's documents of a period held from a release while a diagnosis runs; a label, never a deletion | same |

## 33. Additions of 2026-12-17 (Session_Discovery: source portfolio, no decision)

Terms of the discovery portfolio (`config/source_discovery/portfolio/`, `scripts/build_discovery_portfolio.py`). They label work on candidates; none of them is an admission, a registration or an outlet attribute.

| Kind | Form or values | Defined in |
|---|---|---|
| schema ids | `coprepan-discovery-portfolio/v1` (the inventory), `coprepan-discovery-qualification-program/v1`, `coprepan-discovery-portfolio-review/v1` (the hand-written review layer), `coprepan-discovery-portfolio-inputs/v1` | `scripts/build_discovery_portfolio.py` |
| rules versions | `discovery-portfolio-rules/1`; `balance-ordinal/1` (an ordinal reading of stated components, never a forecast of words) | same |
| **entry key** (term) | the stable key of an inventory entry: `research:<research_id>`, `hypothesis:<outlet_id>`, `route:<sha1 of the url, 12 hex>`; an `entry_hash` over the entry's content tells whether a later research file changed it | same |
| `research_id` | the id of a research record in the research file of 2026-12-17 (`CR-R01`); **not** an `outlet_id` and never one: a new source gets an `outlet_id` only by an applied registration proposal | the research file |
| finding class | `NEW_SOURCE`, `REDISCOVERY`, `CHANNEL_ADDITION`, `SCIENTIFIC_PROBLEM`, `ACCESS_HOLD` | the builder |
| qualification state | `SCIENTIFIC_HOLD_ACTIVE`, `ACCESS_HOLD_OCTOBER`, `ACCESS_HOLD_WAVE`, `POLICY_LIMIT_UNRESOLVED`, `SCIENTIFIC_USABILITY_OPEN`, `PRODUCTIVE_IN_STOCK`, `REGISTERED_NOT_YET_YIELDING`, `PROPOSED_IDENTITY_OR_CHANNEL_OPEN`, `HYPOTHESIS_NOT_IN_REGISTRY`, `NEW_UNREGISTERED`, `DEFERRED` | same |
| decision | `SCIENTIFIC_REVIEW_ON_EXISTING_BYTES`, `HOLD_RESPECTED_NO_PROBE`, `DEFERRED_NO_ACQUISITION`, `QUALIFY_CHANNELS_OF_REGISTERED_OUTLET`, `RESOLVE_IDENTITY_THEN_QUALIFY`, `PROPOSE_REGISTRATION_THEN_QUALIFY`, `ADD_ROUTES_TO_PRODUCTIVE_OUTLET`, `ADD_ROUTES_CONCENTRATION_LIMITED` | same |
| ledger status (of a known hypothesis) | `SCIENTIFIC_HOLD`, `ACCESS_HOLD`, `LEGAL_HOLD`, `CLOSED_UNSUITABLE`, `NO_ORIGIN`, `PRODUCTIVE_WITH_SCIENTIFIC_USABILITY_PROBLEM`, `QUALIFIED_PRODUCTIVE`, `REGISTERED_IN_PLAN_NO_ITEMS`, `REGISTERED_NOT_IN_LAST_PLAN`, `PROPOSED_OPEN`, `HYPOTHESIS_NO_EVIDENCED_CHANNEL`, `OTHER`; "qualified" in `QUALIFIED_PRODUCTIVE` means counted BODY words in the scientific stock, not the `QUALIFIED` flag of the source-discovery inventory | same |
| route use | `CHANNEL_QUALIFICATION_CANDIDATE`, `EXISTING_REGISTERED_CHANNEL`, `ARCHIVE_CANDIDATE_Q4` (the address carries a date), `LISTING_RULE_CANDIDATE`, `SELECTIVE_SECONDARY_ROUTE`, `CONFIRM_FIRST_PARTY_ROUTE_FIRST`, `EVIDENCE_ONLY`, `BLOCKED_BY_ACCESS_HOLD`, `NOT_USEFUL_UNTIL_SCIENTIFIC_REQUALIFICATION`, `DEFERRED`; a route's `probe_status` is `NOT_PROBED` until a run observes it | same |
| independence status | `GROUP_EVIDENCED_COUNT_ONCE`, `SAME_BRAND_ALREADY_IN_STOCK`, `OPEN_PER_RESEARCH`, `SELF_DECLARED_UNVERIFIED`, `NO_STATEMENT` | same |
| gates | `G_REG`, `G_LIVE`, `G_BACKFILL`, `G_HOLD`, `G_SCI`, `G_RULE`, `G_IDENT`: an approval a step needs, named in the program file | same |
| stages | `S0` offline desk, `S1` authorization and policy state, `S2` live channel qualification, `S3` live item sample, `S4` offline evaluation, `S5` decision | the program file |
| tranches | `E0_EXISTING_BYTES`, `Q1_PANEL_A`, `Q2_BREADTH_WEAK5`, `Q3_PANEL_B`, `Q3B_BREADTH_B`, `Q4_DATE_ARCHIVE_C`, `Q5_BREADTH_C`, `Q6_REGISTERED_NOT_RESEARCHED` (registered, absent from the IN5 plan, not in the research records), `H_HOLD_RESPECT`, `X_DEFER`, and `U_NEW_RESEARCH_UNASSIGNED` (a record of a later research file that no review layer has assigned yet; no live candidate, review_state `NEEDS_TRANCHE_REVIEW`) | same |
| regional orientation (term) | a structured, filterable attribute of an outlet proposal: `scope` `REGIONAL`, `NATIONAL` or `NOT_ESTABLISHED`, plus `geographic_base` where the research text names a place, proposed for the registry attributes `scope` and `region`. A regional general daily is eligible like any other: it is **not** a special profile, **not** a separate text-type stratum and carries **no** priority penalty; statistics filter or stratify by it. `NOT_ESTABLISHED` is never read as national | the review layer, `regional_orientation` |
| reconciliation groups | `FILE_INTERNAL` (a research file against its own declared summary), `FROZEN_BASELINE` (a file's claims about the repository, expectations in `inputs.json` `frozen_baselines`, pinned to the evidence as it was), `INVARIANT` (nothing authorized), `OBSERVED_NOW` (today's repository, no expectation); results `PASS`, `MISMATCH` (the only failing one), `DRIFT` (a pinned evidence file legitimately changed since), `ATTENTION`, `OBSERVED` | the builder |
| special profile tags | `WEEKLY`, `UNIVERSITY_SUPPORTED`, `BILINGUAL_EDITIONS`, `NEWS_MAGAZINE`, `MULTIMEDIA_NEWSROOM`, `TABLOID`, `TITLE_CONTINUITY_OPEN`, `DOMAIN_CHANGE_OPEN`, `PUBLISHER_BASED_ABROAD`, `SYNDICATION_RISK`, `INVESTIGATIVE_OR_LONGFORM`, `CROSS_COUNTRY_NEWSROOM`, `BROADCAST_ORIGIN`, `OFFICIAL_COMMUNICATION_PORTAL`, `OFFICIAL_COMMUNICATION_RISK`, `STATE_OR_PARTY_ORGAN`, `INSTITUTION_LINKED_OPEN`, `COMMUNITY_OR_COLLECTIVE`, `NONPROFIT`, `MOVEMENT_ALIGNED`, `AGGREGATION_RISK`, `OPINION_MIXED` (definitions in the review layer); a tag is taken from the research text, never a quality statement | the review layer |

## 34. Additions of 2026-12-22 (Observatory export, no decision)

| Kind | Form or values | Defined in |
|---|---|---|
| schema ids | `coprepan-observatory-status/v1`, `coprepan-observatory-composition/v1`; internal: `coprepan-observatory-stock-series/v1` (the export's cache), `coprepan-observatory-qualification/v1` (`config/observatory/qualification.json`) | [`OBSERVATORY_EXPORT_CONTRACT.md`](OBSERVATORY_EXPORT_CONTRACT.md), `observatory_export.py` |
| **perspective** (term) | one CSD population shown to a reader: a release or the working state; never added to another one or to the stock | same |
| perspective key | the `release_id`, or `ws-<first 16 hex of membership_sha256>` for the working state; a file name, never a citable id | same |
| evidence kind | `HUMAN_VALIDATION`, `AGENT_REFERENCE`, `TECHNICAL_CHECK`, `OPERATOR_DECISION`; an agent reference is never `HUMAN_VALIDATION` | same |
| acquisition state shown | `INTAKE_RUNNING`, `FINALIZING`, `IDLE` | same |

## 35. Additions of 2026-12-25 (access-loss candidates, no decision)

Candidate versions beside the adopted `article_html/0.4.2` and `content-quality/5`; nothing here is adopted, activated or applied to stored material.

| Kind | Form or values | Defined in |
|---|---|---|
| rule set | `content-quality/10` (`/9` plus publisher-bound population rules of codebook/4; CORE rule set for a few minutes on 2026-12-26, CPD-0076) | `content_quality_10.py` |
| rule set | `content-quality/11` (`/10` with every paid label of `/9` on again; CORE rule set in force since 2026-12-26, CPD-0076) | `content_quality_11.py` |
| CORE reasons of `/10` | `reader_contribution` (written by a reader, classified apart), `company_release` (release or company-news section), `commercial_content` (shopping, offers, branded section) | same |
| mark | `archive_material`: the publisher files the page as archive material; no rejection, analyses over time leave it out | same |
| feature version | `access-features/4` (`/3` with Semana's support line among the paid labels) | same |
| rule set | `content-quality/8` (`/5` with a hidden element not counted as a shown wall and two publishers' brand sections as `sponsored`); not built on `/6` or `/7`; `CANDIDATE` | `content_quality_8.py` |
| feature version | `access-features/2` (`/1` with `paywall_prompt_hits` counted without hidden subtrees; adds `hidden_paywall_prompt_hits`, read by no rule) | same |
| **hidden by markup** (term) | the `hidden` attribute, inline `display:none` or inline `visibility:hidden` of an element's own attributes; `aria-hidden` is not hiding, style sheets and scripts are not evaluated | same |
| extractor version | `article_html/0.4.4` (`extraction/3`, `CANDIDATE`): `0.4.2` (not `0.4.3`) with the shown and the metered part of a reading gate read together; hidden text never added, metered text only where the page declares itself free | `extraction_gate.py` |

## 36. Additions of 2026-12-26 (CPD-0077)

| Kind | Form or values | Defined in |
|---|---|---|
| **closing check** (term), check version `closing-check/1` | the finalizer's audit of an intake: the record tables in full, packs, layer answers and masters by what is new or affected | `integrity.py` |
| **complete check** (term), check version `complete-check/1` | every workspace pack and layer answer and the whole record, on its own, without the writer lock | same |
| states of the last complete check | `OK` · `FINDINGS` (result) · `OLD` · `MISSING` · `FAILED` (status); none holds anything | same |
| schema ids minted | `coprepan-integrity-receipt/v1`, `coprepan-integrity-coverage/v1` | same |
| runtime directory | `<RUNTIME>/checks/integrity/` (coverage caches, sequence number, progress, attempt marker, `receipts/`, `runs.log`) | same |
| scheduled task (written, not installed) | `COPREPAN_WorkspaceIntegrity` | `scripts/install_integrity_task.ps1` |

## 37. Additions of 2026-12-27 (delivery of 2026-12-27 in the source portfolio, no decision)

| Kind | Form or values | Defined in |
|---|---|---|
| rules version | `discovery-portfolio-rules/2` (supersedes `/1` for new outputs) | `scripts/build_discovery_portfolio.py` |
| **portfolio status** (of a delivered candidate) | `ACTIVE`, `QUALIFIED_NOT_ADMITTED`, `REGISTERED_TECHNICAL_PROBLEM`, `KNOWN_UNQUALIFIED`, `NEW`, `HELD_OR_EXCLUDED`, `OPERATOR_DECISION`; exactly one per candidate; a research label, not a registry state or an admission | the review layer, `portfolio_status` |
| qualification states added | `PRODUCTIVE_SINCE_BASELINE` (collected since the pinned stock), `ACCESS_HOLD_SINCE_BASELINE` | the builder |
| decisions added | `OPERATOR_DECISION_FIRST`, `ACTIVE_NO_NEW_QUALIFICATION` | the builder |
| route uses added | `AWAITS_OPERATOR_DECISION`, `ACTIVE_OUTLET_NO_NEW_ROUTE_WORK` | the builder |
| gate added | `G_POP`: an operator decision on a special population or an admission, before any qualification | the program file |
| tranches added | `N1_2027Q1_MX`, `N2_2027Q1_PRIORITY2`, `N3_2027Q1_CR`, `N4_2027Q1_RESERVE`, `A_ACTIVE`, `O_OPERATOR_DECISION` | `reviews_2026-12-27.json` |

## 38. Additions of 2026-12-30 (CPD-0092)

| Kind | Form or values | Defined in |
|---|---|---|
| rule versions | `quota-sampling/1`, `quarter-selection/1` | `coprepan.quota`, `coprepan.quarter_selection` |
| schema id minted | `coprepan-sampling-rates/v1` | `coprepan.quota` |
| plan block | `quota`; budget field `ceiling_body_words_per_country` | CPD-0092 |
| **rate** (of an outlet and UTC day) | share of the listed candidates that are asked; the inclusion probability | same |
| country state of a day | `COMPLETE`, `SAMPLED`, `REACHED` (rates file); `HELD_BY_CEILING` (cycle record) | same |
| exclusion reason of the selection | `quarter_ceiling` | `coprepan.quarter_selection` |
| runtime directory | `<RUNTIME>/sampling/<quarter>/rates/<day>[.<n>].json`, write-once | `coprepan.quota` |

*(2026-12-31, CPD-0095, in a CSD release: `readings.quarter_selection`; provenance kind `csd-quarter-ceiling-cut/v1`; working
state id `<source state>.cut-<12 hex of the kept membership>`; findings `QUARTER_CEILING_EXCEEDED`, `QUARTER_CEILING_UNCHECKABLE`
— `coprepan.csd.quarter_ceiling`, `coprepan.release_export`; reason of an undated member left out `undated_no_provable_quarter`, in
`readings.quarter_selection.undated_left_out`.)*

## 39. Additions of 2026-12-30 (CPD-0093)

| Kind | Form or values | Defined in |
|---|---|---|
| **slot** (term) | a planned collection window of a schedule; its `intake_id` is its local start, `q1-20270108T0800` | `intake_schedule.py` |
| **collection set** (term) | the committed list of what the next window polls: base plan, dropped and added outlets, rhythm, budget | `config/intake/collection/` |
| **scheduler** (term) | the scheduled task `coprepan-intake-scheduler` and `scripts/intake_scheduler.py` | CPD-0093 |
| slot states | `UPCOMING`, `OPEN`, `WAITING`, `WRITTEN`, `STARTING`, `RUNNING`, `CLOSING`, `DONE`, `FAILED_START`, `ENDED_EARLY`, `MISSED`, `UNREADABLE`; since 2027-01-01 `REPEATABLE` (the one repetition of a failed start is due) | `intake_schedule.py` |
| schema ids | `coprepan-intake-schedule/v1`, `coprepan-collection-set/v1`, `coprepan-scheduler-status/v1` | same, `derive_intake_plan.py` |
| runtime directory | `<RUNTIME>/scheduler/` | `intake_scheduler.py` |

## 40. Additions of 2026-12-30 (CPD-0091, candidates; nothing adopted)

| Kind | Form or values | Defined in |
|---|---|---|
| extractor version | `article_html/0.4.5` (`extraction/3`, `CANDIDATE`): `0.4.4` with `body-templates/3` and `body-select/2` | `extraction_widgets.py` |
| rule versions | `body-select/2` (machine-summary widget, channel invitation by link target; no new selection reason: `module_channel_promo`, `provenance_ai_note`, block field `module: ai_summary`), `body-templates/3` (table `config/extraction/body-templates_3.json`) | `extraction_widgets.py`, `scripts/build_body_templates.py` |
| **outlet template**, under `body-templates/3` | at least 5 unrelated articles of one outlet **and** at least 1 % of its articles; a text under 4 words that another outlet prints without being its template is left out; `body-templates/2` kept complete; a **bare figure** (digits and no word but a unit, month, weekday or connective) is never a template | CPD-0091 |
| guard names of `body-select/2` | where a digest beyond `body-templates/1` does not take a block: `bare_figure`, `table_cell`, `label_over_value` (at most 3 unlinked words over a kept BODY block of at most 4); not written to the record — such a block is as the adopted extractor left it | `extraction_widgets.template_guard` |
| evidence | **channel reach**: newest minus oldest entry date of one channel read (`docs/intake/quality/channel_reach_2026-12-30.json`) | the file |

## 41. Additions of 2026-12-31 (candidate `article_html/0.4.6`; nothing adopted)

| Kind | Form or values | Defined in |
|---|---|---|
| extractor version | `article_html/0.4.6` (`extraction/3`, `CANDIDATE`): `0.4.5` with `body-select/3` | `extraction_parts.py` |
| rule version | `body-select/3`: a `<footer>` is not the article; the declared article body; the text widgets of a page builder; reader exercises; a lead set as a heading | same |
| selection reason (excluded), new | `module_quiz`: a block of a reader exercise, known by an element that declares the correct answer of a question | `extraction.py`, `extraction_parts.py` |
| **declared article body** (term) | the one element a page marks as the article's text (RDFa `schema:text` / `schema:articleBody`, or `itemprop="articleBody"`); the markup statement, apart from the JSON-LD `articleBody` text (`stated_article_body`) | `extraction_parts.py` |
