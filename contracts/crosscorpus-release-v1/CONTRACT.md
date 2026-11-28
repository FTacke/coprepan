# Joint release contract `crosscorpus-release/v1`

**Status: DRAFT, third revision (§17). Not jointly adopted. Nothing validated scientifically,
nothing activated.** No release of either corpus exists. What exists is this text, the schemas
beside it, synthetic fixtures for both corpora, conformance vectors, and two implementations written
separately (CO.RA.PAN's and CO.PRE.PAN's). The second revision settled the points on which those two
differed or which the first text left open. The third adds **typed written text** (§8.1): the
editorial text types of a press document, a denominator version that counts the running text alone,
and text populations with their own denominators. It changes nothing for speech and nothing for a
release of the second revision (§17). It must be taken and checked again by CO.PRE.PAN. The
contract stays a draft until both implementations pass **this** bundle digest and both projects have
recorded its adoption (§14.3).

This directory is the **contract bundle**: `CONTRACT.md`, `schemas/`, `fixtures/`, `conformance/`.
It is identified by one digest (§14) and is read byte-identically by both repositories.

The key words *must*, *must not*, *may* are used in their plain normative sense.

---

## 1. Purpose and scope

A corpus grows continuously; a study needs a corpus state that does not. This contract defines, for
CO.RA.PAN (spoken radio) and CO.PRE.PAN (written press) alike:

- what a **release** is, how it is identified, and how it is frozen, corrected and superseded;
- how a release names its content: immutable, content-addressed **exports**, bound by digests;
- how digests are formed, so that the same content gives the same digest on every machine;
- the shared **document index** and **coverage** of a release, with date semantics and counting;
- the **study-population manifest** that pins what an analysis actually read;
- **distribution** and **archive packages** without source media, and their citation metadata.

It does **not** define the analysis tables (tokens, sentences, units, layers): that is
`crosscorpus-analysis/v1`, which this contract extends and does not restate (§2). It defines no
pipeline, no storage location, no access policy and no scientific population.

## 2. Relation to what exists

| Existing thing | Where | Relation |
|---|---|---|
| `crosscorpus-analysis/v1` — the analysis layer (tables, value states, `production_mode`, `crosscorpus-token-denominator/v1`) | CO.PRE.PAN, `docs/crosscorpus/ANALYSIS_CONTRACT.md`, CPD-0008; a technical proposal | **Extended, not replaced.** This contract takes from it, by reference: the namespace `crosscorpus-`, the five value states (§7 there), the `<field>` / `<field>_state` convention, `corpus_id`, `outlet_id`, `country_id`, `date` / `date_basis` / `cohort` (§5.3 there), the unit kinds (§5.4 there), the token denominator (§6.3 there), `release_kind` (§8 there) and the pin shape `{state, id, sha256}`. It fills two items that contract lists as open (§16 there): the coverage schema and the place of the selection policy; and it settles what §8 there left open: release identity, freeze and correction. **Exception (third revision):** the written text types, the surface each lies on, `crosscorpus-token-denominator/v2` and text populations are defined **here**, in §8.1, and nowhere else; the analysis contract refers to §8.1 for them (its amendment is CO.PRE.PAN's, in its canonical home) and keeps its tables, fields and `crosscorpus-token-denominator/v1` |
| canonical JSON | CO.PRE.PAN CPD-0003 (`canonical.canonical_json`); CO.RA.PAN layer-store fingerprints (`reservoir.asr_ready.canonical_json`) | **The same bytes** (§4.1), restricted to values that have exactly one serialisation |
| the release / archiving plan | CO.RA.PAN, `docs/plans/2026-10-07_corpus-storage-release-distribution-and-archiving-plan.md` (operator plan) | Its §2.4, §6, §7, §8, §9.5, §12 and gates G4, G5, G7, G8 are what this contract makes checkable. Where this contract differs from the plan's sketches, §15 says so and why |
| native exports | CO.RA.PAN `corapan-export-ready/v1` bundles; CO.PRE.PAN: none yet | **Opaque members** (§6). Their inner format is each corpus's own |

One analysis bundle of `crosscorpus-analysis/v1` is, in the terms of this contract, a **projection**
of a release (§5.3): it is derived from the release's exports and is bound to the release by digest.

## 3. Terms that must not be confused

| Term | Meaning here | Is **not** |
|---|---|---|
| **release** | an immutable, named, frozen state of a corpus: a manifest, its pinned record sets and the exports they name | a software release; the live state of the corpus on a date |
| **export** | one immutable, content-addressed object of a corpus's own kind (e.g. an EXPORT_READY bundle) | a release; a file a study should open directly |
| **freeze** (of a release) | the recorded act that names a manifest by its digest (§9) | an *acquisition baseline freeze* (CO.PRE.PAN `freeze.py`); a *freeze manifest* of a legacy tree; frozen evidence (gold sets, seals); a *processing-cohort* freeze; the `freeze_status` strings inside CO.RA.PAN export manifests |
| **release gate** | — not a term of this contract — | the test suites named `release_gate` (CO.PRE.PAN) and `production_readiness` (CO.RA.PAN) gate *software changes*; they say nothing about a corpus release |
| **projection** | a deterministic derivative of a release (analysis tables, Parquet views) | a second source of truth |
| **package** | a distribution or archive copy of one release (§11) | the release itself: a package may be rebuilt, a release may not be |
| **study population** | the frozen ids one analysis read, with their selection provenance (§10) | a physical copy of data |

## 4. Identity: canonical form and digests

### 4.1 Canonical values and canonical JSON

Every document and record of this contract consists of **canonical values** only:

- `null`, `true`, `false`;
- integers in the range ±(2^53 − 1);
- strings in Unicode Normalization Form C;
- arrays of canonical values;
- objects with string keys in NFC, no key repeated.

**A number with a fraction is not a canonical value.** A quantity that is not whole is given as an
integer of a smaller unit (`audio_ms`, never hours) or as a string. `NaN` and infinities do not
exist.

The **canonical JSON** of a value is its JSON text with object keys sorted by Unicode code point,
no whitespace between tokens (separators `,` and `:`), strings escaped minimally (non-ASCII
characters written literally, not as `\u` escapes), encoded as UTF-8, without a byte-order mark and
without a trailing newline. In Python:
`json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")`.

### 4.2 The two digests

All digests are SHA-256, written as 64 lower-case hexadecimal characters.

| Digest | Of | Definition |
|---|---|---|
| **document digest** | one document (a manifest) | SHA-256 over the canonical JSON of the parsed document |
| **record-set digest** | a set of records (a table) | canonicalise each record; sort the resulting byte strings ascending (bytewise); append one line feed (`0x0A`) to each; concatenate; SHA-256 |

Consequences, all intended:

- the stored whitespace and key order of a document, and the stored order of records, **carry
  nothing**; rewriting a file prettily or sorting its lines differently changes no digest;
- a record set has no duplicates that matter: every record set of this contract has a key (§6, §7,
  §10) and a repeated key is an objection;
- nothing depends on the file bytes of a contract document, so line-ending conversion of a
  manifest cannot change its identity. (Export payload files are different: §4.5.)

Recommended stored forms, not hashed as bytes: a document as indented, key-sorted UTF-8 JSON with
LF and one trailing newline; a record set as its canonical lines in digest order (`*.jsonl`).

### 4.3 No document contains its own digest

A digest of a document is always recorded **by what refers to it**: the freeze record names the
manifest (§9), a later release names its predecessor, a study names its releases (§10), a package
names its release (§11), a pointer names what it stood for. No field of a document is excluded
from its own digest, and there is no "hash of everything except the hash field".

Digests therefore have one direction. The chain is acyclic:

```text
export files ──► member records ──► release manifest ──► freeze record
                                          │
                 document / coverage ─────┤                ┌─► later release (previous_release)
                 records                  ├────────────────┼─► study population
                                          │                ├─► package manifest ──► deposit record (DOI)
            projection (analysis bundle) ◄┘ (by digest)    └─► pointer
```

`release_id` and the manifest digest do different jobs: the **id** is the stable human name by
which a release is cited and found; the **digest** proves which content the name stands for. A
reference always carries both.

### 4.4 Addresses never enter a digest

No digest covers where something lies: no drive, mount point, root directory, host name or URL.
The only paths that are hashed are **contract paths**, relative to the root of the tree they
belong to:

- relative; segments separated by `/`; no leading `/`; no backslash; no colon;
- no empty segment, no `.` and no `..`;
- NFC; no control character; no segment that begins or ends with a space or ends with a dot;
- within one tree — and within one file list (§11.2) — no two paths that differ only by letter
  case.

**Letter case** is compared, wherever this contract compares it (paths that differ only by case;
the forbidden suffixes of §11.3), after Unicode **full case folding** (`CaseFolding.txt`, statuses C
and F; Python `str.casefold()`), not after a language's "lower case": the two differ (`ß`, `ſ`, `K`).
Nothing else in this contract is case-insensitive: ids, vocabulary values and states are compared
code point by code point.

A file or directory whose name cannot be written as a contract path makes the tree non-conformant
(`PATH_INVALID`); it is not skipped. A symbolic link is not a file of a tree.

### 4.5 The tree digest

The identity of a directory tree (an export, a package, this bundle) is the **record-set digest of
its file listing**: one record `{"path": <contract path>, "sha256": <SHA-256 of the file's bytes>,
"size": <length in bytes>}` per regular file below the root, at any depth. The root's own name,
empty directories, timestamps, permissions and the order in which a file system lists entries do
not enter. Payload files are hashed as bytes, exactly as stored: they are never normalised.

## 5. The release manifest

Schema: [`schemas/release-manifest.schema.json`](schemas/release-manifest.schema.json)
(`crosscorpus-release-manifest/v1`), stored as `RELEASE_MANIFEST.json`.

### 5.1 Fields

| Field | Content |
|---|---|
| `schema`, `contract` | `crosscorpus-release-manifest/v1`, `crosscorpus-release/v1` |
| `corpus_id` | `corapan` or `coprepan` |
| `release_id` | §5.4 |
| `release_kind`, `fixture` | `release` · `provisional_export` · `fixture` (the vocabulary of the analysis contract §8) |
| `modality` | `spoken` or `written` |
| `created_at` | UTC instant, `YYYY-MM-DDThh:mm:ss[.ffffff]Z` |
| `previous_release` | `{state, release_id, release_manifest_sha256}`: the predecessor by id **and** digest, or `not_applicable` for a first release |
| `members`, `documents`, `coverage` | pinned record sets `{schema, records, sha256}`: §6, §7 |
| `changes` | `{added, replaced[{old, new, reason}], removed[{export_id, reason}]}` relative to `previous_release` (§9.3) |
| `selection_policy` | `{state, id, sha256}`: the versioned rule that decided what is in the release, pinned by id and by the document digest of the policy document — or a state saying why not |
| `date_semantics` | `crosscorpus-date-semantics/v1` (§7.2) |
| `token_denominator`, `token_denominator_state` | `crosscorpus-token-denominator/v1` or `crosscorpus-token-denominator/v2` (§8.1.4), or `null` with a state when the corpus cannot count under it yet |
| `totals` | `exports`, `documents`, `tokens_counted`°, `audio_ms`° — sums over §6 and §7, re-derived by every check; in a typed release (§8.1.3) also `text_type_tokens`°, and only there |
| `anchors` | what the ids and positions of this corpus refer to: §8; in a typed written release also `text_types` (§8.1.3) |
| `vocabularies` | the closed corpus-specific value sets of this release: `date_basis`, `export_schema` |
| `analysis_layer` | `{state, contract, manifest_sha256}`: the `crosscorpus-analysis/v1` bundle projected from this release, by the digest of its release record — or a state |
| `provenance` | §5.3 |

° = stateful: accompanied by `<field>_state`; the value is `null` exactly when the state is not
`known`.

### 5.2 Rules

1. A `release` (not a `provisional_export`, not a `fixture`) pins its selection policy.
2. A token count names its denominator: `tokens_counted` may be `known` — in `totals`, in a document
   or in a coverage cell — only if `token_denominator_state` is `known`.
3. `totals` equal the sums over the member and document records; a sum of a stateful count follows
   §7.3.
4. `anchors` name only kinds of the release's modality (§8); exactly a spoken release has a time
   reference.
5. `analysis_layer` is `known` exactly when it names `crosscorpus-analysis/v1` and a digest.
6. Text types, the denominator they need and the counts by type follow §8.1.3–§8.1.5
   (`TEXT_TYPE_INCONSISTENT`, `DENOMINATOR_INCONSISTENT`).

### 5.3 Provenance

| Field | Content |
|---|---|
| `builder` | the code that *built the release*: `repository`, full `commit` (40 hex), `tool`, `tool_version`. A release is built from a clean, committed tree |
| `pipeline` | `id` and the set of pipeline `versions` under which the member exports were produced |
| `stack` | `{state, id, sha256}`: a pin of the production-stack registry in force, where one exists |
| `models` | `role`, `id`, `revision`° of each model whose output is in the release |
| `configuration` | `id` and `sha256` of each configuration document that determines content |
| `member_code_commits` | the set of code commits under which the member exports were produced |

The release manifest carries the **summary**; the full provenance of an export is in the export
itself and is covered by its tree digest (§6.2). Projections are derivatives: a projection states
the release it was derived from by id and manifest digest, and the release — or, if the projection
is built later, the study (§10) — states the projection by digest. A projection never contains the
digest of something that contains its own.

### 5.4 `release_id`

- begins with `<corpus_id>-`; lower-case ASCII letters, digits, `.` and `-` only
  (`^(corapan|coprepan)-[a-z0-9]+([.-][a-z0-9]+)*$`);
- is assigned once, is never reused and never changes its meaning;
- **the form after the prefix is each corpus's own** and is not unified: CO.RA.PAN plans
  `corapan-YYYY-MM`, CO.PRE.PAN has frozen `coprepan-YYYY.n` and `coprepan-legacy-YYYY-MM`. An id
  is an opaque name; nothing parses a date out of it;
- a suffix beginning with `0000` marks a fixture, and only a fixture.

## 6. Membership: exports

### 6.1 Member records

Schema: [`schemas/release-member.schema.json`](schemas/release-member.schema.json), stored as
`MEMBERS.jsonl`, key `export_id`.

| Field | Content |
|---|---|
| `export_id` | the corpus's own, native identifier of the export object; opaque here |
| `export_schema` | the schema id of the native export format; declared in `vocabularies.export_schema` |
| `tree_sha256` | the tree digest (§4.5) of **all** files of the export |
| `files`, `bytes` | number of files; sum of their sizes |
| `documents` | number of documents of the release this export delivers |

### 6.2 What an export is

An export is an immutable directory tree, written once, addressed by its `export_id` and stored at
`<exports root>/<export_id>/`. Its inner format belongs to its corpus. A release refers to exact
export versions: a member record names the export **and** the digest of every byte in it.

The contract's tree digest is taken over all files and is **in addition to** any native content id.
This is deliberate: a native id may cover less than the whole object. (Observed in CO.RA.PAN: the
`export_id` of a `corapan-export-ready/v1` bundle derives from a digest of the tables only; the
manifest that carries code commit, configuration and model provenance is outside it. Under this
contract the provenance is bound as well.)

### 6.3 A manifest reconstructs nothing by itself

A release is reconstructable only while every export it names is **retained and verifiable**.
Therefore:

- an export named by any frozen release must not be deleted, overwritten or rewritten, for as long
  as that release exists; retention rules of either repository must treat "referenced by a frozen
  release" as a hold;
- a check of a release with exports present recomputes every tree digest; a missing export
  (`EXPORT_MISSING`) and a differing one (`EXPORT_TREE_MISMATCH`) are objections, never warnings;
- a check without access to the exports is allowed (`require_exports = false`) and proves only
  that the manifest side is consistent. It must be reported as such.

## 7. Documents, dates, counting, coverage

### 7.1 Document records

Schema: [`schemas/release-document.schema.json`](schemas/release-document.schema.json), stored as
`DOCUMENTS.jsonl`, key `document_id`.

The **document** is the sampled unit of the corpus, as in the analysis contract §5.3: a recording;
for press one document version (an article in one textual state). A document is delivered by
exactly one member export of a release.

**Membership is not a count of works.** Every `documents` number of this contract — in a member
record, a coverage cell, the totals of a release or of a study — counts document records, that is
*document versions* for press. Two versions of one article are two documents of a release, possibly
in two exports, and are counted as two. The document index does not say that two records are the
same article: that grouping lives in the corpus's native export and in the analysis tables. A count
of articles (works) therefore **cannot be read from this index** and must not be reported from a
`documents` field. Whether a release holds one version per article or several is decided by its
selection policy (§16 Q6), not here; a grouping key in the index is open (§16 Q11).

| Field | Content |
|---|---|
| `document_id` | the corpus's own id; opaque; the same string as in the analysis tables |
| `export_id` | the member that delivers it |
| `outlet_id`, `country_id` | as in the analysis contract §5.2; the outlet is registered under the country |
| `date`°, `date_basis`°, `cohort`° | §7.2 |
| `tokens_counted`° | counted tokens under the release's denominator; `not_available` while a corpus cannot count under it |
| `audio_ms`° | duration of the recording in milliseconds; `not_applicable` for a written document, and only for one |
| `source_sha256`° | SHA-256 of the preserved source the document derives from (`anchors.source_kind`): the raw audio master; the extracted text of the document version. It binds the release to preserved material that the release does not contain |
| `text_type_tokens`° | **typed written release only** (§8.1.5): `{<text type>: <words>}` for exactly the release's `text_types` — the words of the document's in-scope units of each type; same state as `tokens_counted`; its `body` equals `tokens_counted` |

### 7.2 `crosscorpus-date-semantics/v1`

- `date` is a **calendar date in the outlet's local time**, `YYYY-MM-DD`, of the event that
  `date_basis` names (a broadcast; a publication).
- `date_basis` is a value of the release's own closed vocabulary (`vocabularies.date_basis`),
  written as the corpus writes it. The contract does not rank or translate bases.
- **A date and its basis are known together or not at all.**
- `cohort` is the calendar quarter of `date`, `YYYY-Qn`, and is **derived from it, in both
  directions**: it is `known` exactly when `date` is, and then is the quarter that contains it; when
  `date` is not known, `cohort` has the same state as `date`. A known date without its cohort is an
  objection (`DOCUMENT_INCONSISTENT`) like a cohort without a date: otherwise a dated document would
  sit in an "unknown cohort" cell and would satisfy a filter on its date but not on its quarter. A
  cohort is a property of the material (a *corpus cohort*), never of processing.
- A retrieval date, crawl date, ingest date, export date or file date **is never a `date`**. A
  document without a defensible date has `date_state` `unknown` (CO.RA.PAN: `UNDATED`) and belongs
  to no cohort; it is not assigned one by default.
- Time of day, time zone and weekday are not part of this contract; they stay in each corpus.

### 7.3 Counting and coverage

Token counts are counts under the denominator the release names — `crosscorpus-token-denominator/v1`
(analysis contract §6.3) or `/v2` (§8.1.4) — and nothing else: a release that cannot count under
that rule says `not_available`; it does not deliver another count under the same field name. Rates
are not stored; a study forms them from counts and names the denominator. The counts by text type
of a typed release (`text_type_tokens`) are summed type by type under the same rules.

The **sum of a stateful count** over a set of documents is: `known` with the sum, if every
document's value is known; otherwise `null` with the documents' common state if they share one,
and with `not_available` if they do not. A partial sum is never reported as a total.

The sum over **no documents** (a study population that selects nothing from a corpus; a release
without documents) is `known` and `0` — unless the release cannot have that count at all, and then
it is `null` with the state that says so: `tokens_counted` in a release whose
`token_denominator_state` is not `known` takes that state; `audio_ms` in a written release is
`not_applicable`. An empty set never turns a count that does not exist into a zero.

Coverage — schema [`schemas/release-coverage.schema.json`](schemas/release-coverage.schema.json),
stored as `COVERAGE.jsonl` — has one record per cell
`country_id × outlet_id × cohort(+state) × date_basis(+state)` that contains at least one document,
with `documents`, `tokens_counted`° and `audio_ms`° summed as above. It is **fully determined by
the document records**: every check re-derives it and objects to any difference
(`COVERAGE_MISMATCH`). A study reads coverage; it never reconstructs it from file names.

Coverage along `production_mode`, speaker or section needs the unit level and therefore the
analysis bundle; it is not part of this table (§16).

## 8. Anchors: what ids and positions refer to

The two corpora keep their own internal models. The contract records, per release, what its ids
are — it does not translate one corpus's units into the other's.

| `anchors` field | spoken (CO.RA.PAN) | written (CO.PRE.PAN) |
|---|---|---|
| `document_kind` | `recording` | `document_version` |
| `unit_kinds` (subset of) | `turn`, `contribution_unit` | `title`, `subtitle`, `heading`, `paragraph`, `list_item`, `quote_block`, `caption`, `unstructured_text` |
| `text_types` (optional) | — never | §8.1.3: present exactly in a *typed* release |
| `producer_kinds` (subset of) | `speaker_occurrence`, `station_speaker` | — none defined in v1 (§16) |
| `source_kind` | `audio_master` | `extracted_text` |
| `source_included` | `false` | `false` |
| `offset_reference`° | what a character offset is an offset into | the same, for the unit text |
| `time_reference`° | the timeline that `start_ms` / `end_ms` refer to | `not_applicable` |

Rules:

- A turn, a contribution unit, a paragraph, a technical segment boundary and a linguistic unit are
  **different things**. No kind of one modality is valid in a release of the other; none is named
  "utterance" or "segment"; a boundary an instrument made is not promoted to a linguistic one by
  being listed here (analysis contract §5.4).
- The three levels `document`, `unit`, `producer` are the levels of the analysis tables. They say
  where an id sits in a corpus's own hierarchy, not that the things at one level are comparable
  across corpora.
- Ids below the document are stable **within a release** only (analysis contract §6.1).
- Source audio and fetched pages are never part of a release (`source_included` is `false` in v1).
  A document is tied to its preserved source by `source_sha256`.

### 8.1 Written text types — `crosscorpus-text-types/v1` (third revision)

**This subsection is the only normative source of the text-type semantics of both contracts.** The
analysis contract's units, sentences, tokens and their fields refer to it; nothing here restates
those tables. It concerns written releases only and changes nothing for speech.

#### 8.1.1 The scientific stock and the population a study reads are different things

The scientific stock of a press document is **every editorial text part that can be identified
reliably**, typed, in document order, and every part of it is linguistically annotated. That a
part is annotated does **not** put it into every study: which parts a study reads is chosen at the
analysis level, as a *text population* (§8.1.5), with its own denominator. Choosing another
population never needs another annotation. The default population is the running text alone.

Text type is one dimension. Document quality, CORE eligibility, genre and section, origin (agency,
AI) and provenance are **other** dimensions; none is folded into a text type and none is implied by
one. The absence of an optional type in a document is not a defect.

#### 8.1.2 Text types, unit kinds and surfaces

| `text_type` | Unit kinds | Surface | Annotated | Default denominator |
|---|---|---|---|---|
| `title` — the headline | `title` | `title` | yes | no |
| `subtitle` — subtitle, *bajada*, dek, standfirst | `subtitle` | `title` | yes | no |
| `subheading` — a heading inside the running text | `heading` | `secondary` | yes | no |
| `body` — the running text: paragraphs, lists, quotations, loose text | `paragraph`, `list_item`, `quote_block`, `unstructured_text` | `primary` | yes | **yes** |
| `caption` — a caption of this document's image or video, **only when reliably attached** | `caption` | `secondary` | yes | no |
| — (no text type) | any written kind | `auxiliary` | **never** | no |

- The order of the rows is the **canonical order** of text types; every list of text types in this
  contract is written in it.
- A unit has **exactly one** text type, the one its unit kind gives, and lies on that type's surface.
  The types therefore partition the editorial units of a document.
- `secondary` is a surface of written text only: annotated editorial text set apart from the running
  text (subheadings, captions). It is never part of the default denominator.
- `auxiliary` holds what is not part of the scientific text stock: non-editorial material
  (navigation, advertising, recommendations of other articles, page controls, embedded posts of other
  platforms) and an optional part that is **not reliably attached** (left out by a conservative
  extraction, with its reason recorded by the corpus). An auxiliary unit has no text type, is never
  `in_scope`, has no words and no sentences, and is in no population.
- A **credit** (photographer, agency) is not text of the stock: it is metadata or provenance of the
  corpus and is not a unit.
- Speech has none of this: a spoken unit lies on `primary`, has no text type, and no spoken release
  declares text types (§8.1.3).

#### 8.1.3 Typed and untyped releases

A written release is **typed** when its anchors declare `text_types`: a non-empty list in canonical
order, containing `body`, each type with at least one of its unit kinds among `anchors.unit_kinds`.
In a typed release every document carries `text_type_tokens`° (§7.1) and the totals carry their sums.
A release without the declaration is **untyped**: its documents and totals carry no counts by type,
and its units keep the meaning they had before this revision (a heading on `primary`, no
`secondary`). A spoken release is never typed. Any other combination is `TEXT_TYPE_INCONSISTENT`.

A typed release whose counts are not yet available is still typed: it says so by its declaration,
with `token_denominator` `null` and every count `not_available` (§9.5).

`subtitle` may be declared by a written release, typed or not (the subtitle request of
2026-11-15): in both it lies on `title` and is never counted in the default denominator.

#### 8.1.4 `crosscorpus-token-denominator/v2`

> A token **counts** when it is a word — a parser token that is not punctuation — on the `primary`
> surface of a unit whose `scope_status` is `in_scope`, **where the surface of a written unit is the
> one §8.1.2 assigns**.

It is the rule of `crosscorpus-token-denominator/v1` (analysis contract §6.3), word for word, over
the surfaces of §8.1.2. For written text the difference is exactly the subheadings: under v1 a
heading is running text and counted, under v2 it is `secondary` and not. For speech the two are the
same count by construction — every spoken unit is `primary` — and a spoken release may name either.

| Release | v1 | v2 | `null` (cannot count yet) |
|---|---|---|---|
| spoken | yes (as before) | yes, the same count | yes |
| written, untyped | yes (as before) | **no** — `DENOMINATOR_INCONSISTENT` | yes |
| written, typed | **no** — `DENOMINATOR_INCONSISTENT` | yes | yes |

In a typed release `tokens_counted` of a document is its `body` count and nothing else; a count that
includes any other type is `DENOMINATOR_INCONSISTENT`. A count under v1 stays a count under v1: no
release is re-counted, and no v1 count is ever read as a v2 count.

#### 8.1.5 Text populations — `crosscorpus-text-population/v1`

A **text population** is a non-empty set of text types of a typed release, written in canonical
order. Its **denominator** over a set of documents is the sum, over the documents and over the
population's types, of `text_type_tokens`:

- `text_type_tokens[t]` of a document is the number of **words** (the word rule of §8.1.4: parser
  tokens that are not punctuation, the same tokenizer and the same rule for every type) in the
  document's `in_scope` units of type `t`. Out-of-scope units are annotated and counted nowhere.
- Because every in-scope editorial unit has exactly one type, **no word is counted twice**, whatever
  the combination; the counts of the five types sum to every word of the in-scope stock.
- `["body"]` is the **default population**; its denominator is `tokens_counted` under v2.
- A population of a type the release does not declare does not exist — it is refused
  (`TEXT_TYPE_INCONSISTENT`), never counted as zero. A declared type absent from a document is a
  known zero.
- The sum over documents follows §7.3 (a count is known only when every document's is; over no
  documents a known zero, or the state by which the release cannot count).

A study names its population per typed input (§10.1); the population, the release pin and the frozen
ids together identify its denominator. Two populations are never pooled into one denominator by
default; a combination is a population of its own (e.g. `["subheading", "body"]`).

#### 8.1.6 Document order, structure and sentence neighbours

The units of a document keep their **original order**: `order_index` is zero-based and dense over
every unit of the document, whatever its surface, auxiliary units included. Sentence neighbours
(analysis contract §6.2) follow that order with these boundaries:

- on `primary` they run across units, as before: across a paragraph break, a change of turn, and
  across an intervening subheading or caption, which is skipped (the unit order still shows it was
  there; whether a study follows a neighbour across it is the study's stated choice);
- on `title` and `secondary` of a typed release they **never leave their unit**: a title, a subtitle,
  a subheading or a caption is never the neighbour of another unit's sentence, and never the
  "sentence before" a paragraph;
- an untyped written release keeps the rule it had (one chain per surface); speech is unchanged.

What the typed units of one document imply — the words of every unit (`annotated_words`), the default
count, the counts by type, the neighbours, or the objection (`TEXT_TYPE_INCONSISTENT`,
`DENOMINATOR_INCONSISTENT`, `UNIT_ORDER_INVALID`, `ANCHOR_KIND_INVALID`) — is a pure function of the
units (`unit_id`, `unit_kind`, `surface`, `text_type`, `scope_status`, `order_index`, `tokens_words`)
and the sentences (`sentence_id`, `unit_id`, `order_index` within the unit), with the modality, the
denominator and the release's text types. Its vectors are `typed_documents` in
`conformance/VECTORS.json`; a corpus that writes `text_type_tokens` into a release derives them so.

## 9. Freeze, correction, versions

### 9.1 States of a release

```text
(building)  ──►  FROZEN  ──►  [SUPERSEDED by a later release]   (a statement of the later release)
```

- While a manifest is being built, it is not a release, has no reserved id and must not be cited.
- A release **exists** when its freeze record exists: `RELEASE_FREEZE.json`
  ([schema](schemas/release-freeze.schema.json)), naming `corpus_id`, `release_id`,
  `release_manifest_sha256`, `frozen_at`, `frozen_by`. It is written after the manifest, by an
  explicit act of a person, after a check with every export present has passed.
- A `provisional_export` has no freeze record and is not a release. It exists so that a corpus
  without release machinery can hand over a pinned state honestly. A `RELEASE_FREEZE.json` beside a
  provisional export claims a release that does not exist: a check objects (`FREEZE_MISMATCH`) to
  its **existence**, whatever it says — the record is not read, so a record that names exactly this
  manifest is refused like any other. It is neither ignored nor accepted.

### 9.2 Immutability

After the freeze, nothing the freeze transitively names changes: not the manifest, not a pinned
record set, not a member export. A check that finds the manifest digest different from the freeze
record objects (`FREEZE_MISMATCH`). Human-readable release notes are not named by the manifest; an
erratum is a new, dated note beside the release, never an edit of the release.

### 9.3 Correction

- A corrected export is a **new export object** with a new `export_id`. The old object stays where
  it is, because an earlier release names it.
- A correction reaches users through a **later release** with a new `release_id`, whose
  `previous_release` names the predecessor by id and digest and whose `changes` account for every
  difference of membership: `added`, `replaced` (old → new, with a reason), `removed` (with a
  reason). A check given both releases objects to an unaccounted difference
  (`MEMBERSHIP_INCONSISTENT`) and to a predecessor that is not the named one
  (`PREVIOUS_RELEASE_MISMATCH`).
- A release is never withdrawn by deletion. If a release must not be used any more, that is said
  in a dated notice beside it and in the next release's notes; its manifest and exports stay.
- A new pipeline version does not by itself change a release or make one obsolete (forward-only;
  backfill is a separate decision in both repositories).

### 9.4 Versions of the contract

- Every document names its `contract` and its `schema`. An implementation of
  `crosscorpus-release/v1` **refuses by name** (`CONTRACT_VERSION_UNSUPPORTED`) any document of
  another contract or schema version. It never reads one "as far as it goes".
- While the contract is a draft, a revision of `v1` is identified by its bundle digest (§14). After
  adoption, any change that alters the meaning of a field, a digest or a verdict is `v2`; a
  release frozen under `v1` stays a `v1` release and stays checkable by a `v1` implementation.

### 9.5 A freeze is an identity statement, not a completeness statement

The **immutable identity** of a release and the **completeness of its annotation and analysis
layers** are two different statements, and a freeze makes only the first.

- A release — of any `release_kind` — **may be frozen while token counts are `not_available`**. The
  state is then explicit at all three levels (`tokens_counted_state` in every document, in every
  coverage cell and in `totals`), `token_denominator_state` is not `known`, and `analysis_layer` says
  whether a projection exists.
- From such a release **no token rate follows**, and it claims no readiness for token-based analysis:
  a study over it has `not_available` token totals, and a cross-corpus rate needs `known` counts on
  both sides.
- A count never appears without its denominator (§5.2 rule 2), and a partial sum never appears as a
  total (§7.3): a release in which only some documents are counted has `not_available` totals, not
  the sum of the counted ones.
- **Counts or annotations that arrive later make a new corpus state**: a later release (§9.3), with a
  new `release_id`. A frozen manifest, record set or export is never completed or amended in place.

Status of this subsection: it is the position both projects have recorded separately (CO.PRE.PAN:
CPD-0012 §5, a recommendation; CO.RA.PAN: D93). It becomes joint
with the adoption of the contract (§14.3) and is listed until then in §16 (Q1).

## 10. Study populations

Schema: [`schemas/study-population.schema.json`](schemas/study-population.schema.json), stored as
`STUDY_POPULATION.json`, with `SELECTED.jsonl` and `EXCLUDED.jsonl`
([record schema](schemas/study-selection-record.schema.json)).

### 10.1 What a study pins

| Field | Content |
|---|---|
| `study_id`, `population_id` | lower snake case; a study may have several populations |
| `inputs` | one entry per corpus: `corpus_id`, `release_id`, `release_manifest_sha256`, and `analysis_layer` `{state, contract, manifest_sha256}` — the analysis bundle actually read, if any; for a typed release (§8.1.3), and only for one, `text_population` `{rule: crosscorpus-text-population/v1, text_types}` — stated even when it is the default `["body"]` |
| `selection` | provenance of the choice: `kind`, `tool` (`id`, `version`), and for a declarative selection its `filters` |
| `selected`, `excluded` | pinned record sets of the frozen ids |
| `exclusion_reasons` | the closed vocabulary of this population's exclusion reasons |
| `totals` | per corpus: `selected_records`, `documents`, `tokens_counted`°, `audio_ms`°; for an input with a text population also `population_tokens`°, its denominator (§8.1.5) |
| `analysis_code` | `repository`°, `commit`° of the analysis code |

A study population is cited by `study_id`, `population_id` and the document digest of its manifest.

**What a study pins — three things, three different digests, never mixed:**

| Pin | Identifies | Where it is recorded |
|---|---|---|
| `release_id` + `release_manifest_sha256` — the *document digest of the release manifest* | the corpus state, per input corpus | `inputs[]` of the population manifest |
| `study_id` + `population_id` + the *document digest of the population manifest* (which in turn pins `selected` and `excluded` by record-set digest) | exactly the ids the study used | by whatever cites the study: a paper, an analysis record |
| `inputs[].analysis_layer.manifest_sha256` — the analysis bundle's *own seal* over its release record (`crosscorpus-analysis/v1`) | the analysis tables, **if and only if** the study reads them | `inputs[]` of the population manifest |

`release_manifest_sha256` and the bundle's `manifest_sha256` are different digests of different
documents; neither stands in for the other, and a study that reads analysis tables records both.
A study that reads no analysis tables says so (`analysis_layer.state` other than `known`). The
analysis code (`analysis_code`) is provenance beside these pins.

### 10.2 Selection records

`corpus_id`, `release_id`, `level` (`document` · `unit` · `producer`), `id_kind`, `id`,
`document_id`, `reason`.

- `id_kind` is an anchor kind **the pinned release declares** (§8). A `turn` in a written release,
  a `paragraph` in a spoken one, is an objection (`ANCHOR_KIND_INVALID`).
- `corpus_id` and `release_id` name a release the study pins (`inputs`). A record that names any
  other release cannot be resolved against anything the study pinned (`POPULATION_NOT_RESTORABLE`);
  it is not a pin mismatch, which is a statement about a release at hand (§13.1).
- `document_id` is the document the id belongs to; it must be in the pinned release
  (`POPULATION_NOT_RESTORABLE`). At level `document`, `id` is the `document_id`.
- Exactly an excluded record states a `reason`, from `exclusion_reasons`. An id is selected or
  excluded, never both, never twice.

**The frozen ids are the identity of the population; the selection is its provenance.** A
population is restored by resolving its ids against the pinned release — not by re-running a tool
and hoping for the same answer.

### 10.3 Selection kinds

| `kind` | Meaning | What a check can establish |
|---|---|---|
| `declarative_filter` | documents chosen by `crosscorpus-document-filter/v1` | the filter is re-run on the pinned document records: *selected ∪ excluded* must equal its result exactly (`POPULATION_SELECTION_MISMATCH`) |
| `external_tool` | chosen by a query or program outside this contract, recorded by `tool` id and version | that every id resolves; not that the tool would give the same ids again |
| `enumerated` | listed by hand | that every id resolves |

`crosscorpus-document-filter/v1`: per corpus a conjunction (`all`) of clauses over fields of the
document record. `country_id`, `outlet_id`, `export_id`, `cohort`, `date_basis`: `in` (a list);
`date`: `from` and/or `to` (inclusive); `tokens_counted`, `audio_ms`: `min` and/or `max`
(inclusive). **A clause on a stateful field is not satisfied by a record whose value is not
known**: an undated document is in no date range, by no default. A declarative filter selects
documents only.

A declarative selection states **exactly one filter per input corpus** (`SCHEMA_VIOLATION`
otherwise). An input without a filter would have two defensible readings — every document, or none
— and the contract assumes neither. Every document of a corpus is selected by the empty conjunction
(`"all": []`), stated; a corpus from which nothing is to be drawn is not an input.

`totals` are re-derived: the records and distinct documents always; `tokens_counted` and
`audio_ms` when the corpus's selection is at document level — below the document they are
`not_available`, because the document records cannot give them. A corpus from which no record is
selected has the sums over no documents (§7.3). `population_tokens` is re-derived in the same way
from `text_type_tokens` (§8.1.5); `tokens_counted` beside it stays the default denominator.

In an input with a text population a unit-level record names a unit kind whose text type is in the
population: a caption unit in a body population is `TEXT_TYPE_INCONSISTENT`. A text population on an
untyped or spoken input, a typed input without one, and a population of an undeclared type are
`TEXT_TYPE_INCONSISTENT`.

## 11. Distribution and archive packages

Schemas: [`package-manifest`](schemas/package-manifest.schema.json),
[`package-file`](schemas/package-file.schema.json),
[`release-pointer`](schemas/release-pointer.schema.json).

### 11.1 Principle

A package is a **copy for a purpose** of exactly one frozen release. It can be rebuilt from the
release at any time and is never a second source of truth. `package_kind`:

| Kind | Purpose | `exports` |
|---|---|---|
| `distribution` | read-only team access | `included` or `by_reference` (the exports stay in preservation) |
| `archive` | long-term deposit in a repository (LinguRep / NFDI) | `included` — an archive package is self-contained |

### 11.2 Layout and file list

```text
<package>/
├─ PACKAGE_MANIFEST.json      names the release by id and manifest digest; metadata
├─ PACKAGE_FILES.jsonl        {path, sha256, size, role} of every other file
├─ release/                   RELEASE_MANIFEST.json, RELEASE_FREEZE.json, MEMBERS.jsonl, DOCUMENTS.jsonl, COVERAGE.jsonl
├─ exports/<export_id>/…      the member exports (when included)
└─ …                          projections, documentation, schemas, licence
```

`PACKAGE_FILES.jsonl` lists every file of the package except the two that describe it, and is
pinned by the package manifest. A package is exactly its listed files: a missing, extra or
different file is an objection (`PACKAGE_INCOMPLETE`). Roles: `release_manifest`, `release_freeze`,
`release_members`, `release_documents`, `release_coverage` (under `release/`), `export_payload`
(under `exports/`), `projection`, `documentation`, `schema`, `licence`. The release inside a
package is checked as a release (§13.1) — with every export when they are included.

### 11.3 No source media, no fetched pages

`contains_source_media` is `false` in v1, and a check objects (`PACKAGE_FORBIDDEN_CONTENT`) to any
listed file whose path ends, after case folding (§4.4), in

- an audio or video suffix: `.wav`, `.flac`, `.mp3`, `.m4a`, `.mp4`, `.ogg`, `.opus`, `.aac`, `.wma`,
  `.aif`, `.aiff`, `.webm`;
- a suffix of a container of fetched pages: `.warc`, `.warc.gz`, `.arc`, `.arc.gz`, `.cdx`, `.cdxj`.

Both are the *source* of a corpus (§8: source audio and fetched pages are never part of a release),
so both are refused by the same rule and the same code. The lists are a mechanical floor, not a
definition of source material: a builder must not put source material into a package under any
name. Publishing source audio or fetched pages needs a separate legal and repository decision and a
new contract version. `metadata.source_media_statement` says, in prose,
what the release derives from and that the source is not part of the package.

A package must contain no absolute path, no credential and no transient operational state. Only
the first of these can be checked mechanically here (contract paths, §4.4); the rest is a gate of
the publishing step.

### 11.4 Citation metadata

The bibliographic metadata live in the **package manifest**, not in the release manifest: a
repository's metadata rules may change and a deposit may be re-described without a corpus state
changing. `metadata` (oriented at the DataCite kernel; the receiving repository's own template
takes precedence): `title`, `description`, `resource_type` (`Dataset`), `version` (the
`release_id`), `languages`, `creators` (`name`, `orcid`°, `affiliation`°), `publisher`°,
`publication_year`°, `identifier` (`scheme`, `value`°), `rights.licence`°, `access.level`°
(`open` · `registered` · `restricted` · `embargoed`), `related_identifiers`, `funding`,
`source_media_statement`.

A persistent identifier (DOI) is assigned **after** deposit and is therefore never in a release
manifest. It is recorded in the deposit copy of the package manifest and in the repository's
records; a later release may cite it through `related_identifiers`. Licence, access level,
publisher and identifier are institutional decisions: until taken they are `undecided` or
`not_available`, never guessed.

A pointer (`RELEASE_POINTER.json`, e.g. in a `latest/` view) names the release it stood for by id
and manifest digest and when it was generated. It is replaced, not edited, and is never an
identity.

## 12. Schemas

The files under `schemas/` are JSON Schema (draft 2020-12) restricted to this subset, so that both
repositories can evaluate them without adding a dependency and so that a general validator and a
minimal one cannot disagree:

`$schema`, `$id`, `$defs`, `$ref` (local, `#/$defs/<name>`), `title`, `description`, `type`,
`const`, `enum`, `pattern`, `required`, `properties`, `additionalProperties` (`false`), `items`,
`minItems`, `minimum`, `minLength`.

**`pattern` has one meaning, independent of the host's regular-expression library.** A pattern is
searched in the value (it is not implicitly anchored) and is written in this subset only:

- literal characters; the escapes `\\ \. \- \/ \[ \] \( \) \{ \} \* \+ \? \| \^ \$`;
- character classes `[…]` and `[^…]` of literals, ranges and `\s`;
- `\s`: exactly the 25 code points with the Unicode property White_Space — U+0009–U+000D, U+0020,
  U+0085, U+00A0, U+1680, U+2000–U+200A, U+2028, U+2029, U+202F, U+205F, U+3000; `\S` (outside a
  class): every other code point;
- groups `(…)` and `(?:…)`, alternation `|`, quantifiers `*`, `+`, `?`, `{m}`, `{m,n}`;
- `^`: the start of the string; `$`: **the end of the string — nothing may follow, not even one
  line feed**.

Nothing else exists: no `.`, `\d`, `\w`, `\b`, no look-around, no back-reference, no flag. An
implementation refuses a schema whose pattern leaves the subset, and must not hand a pattern to a
library whose `$` or `\s` differs (Python's `$` accepts a trailing line feed; ECMA-262's `\s`
includes U+FEFF and omits U+0085; Python's includes U+001C–U+001F). `conformance/VECTORS.json`
lists patterns with values and verdicts.

An implementation refuses a schema that uses any other keyword. Every object is closed
(`additionalProperties: false`): an unknown field is an objection, not an extension point. Rules a
schema of this subset cannot state — a value is null exactly when its state is not `known`; sums;
references between records — are stated in this text and enforced by the checks (§13).

## 13. Conformance

### 13.1 Checks and their order

A check reads and never repairs. It runs in ordered **phases**, and a phase in ordered **steps**
(written a, b, c below). **A step that objects ends the check**, because later steps assume what
earlier ones established; **within one step every objection is reported**, on every document and
record the step looks at. The verdict of a check is the set of codes it reports.

**Reading one document** (a manifest, a freeze record, a pointer) is always the same four steps:
(a) it exists (`REFERENCE_MISSING`) and parses strictly (`NON_CANONICAL_VALUE`); (b) it names this
contract and its schema (`CONTRACT_VERSION_UNSUPPORTED`) — a document of another version is not read
any further, so none of its other defects is reported; (c) it satisfies its schema
(`SCHEMA_VIOLATION`); (d) it satisfies the rules of this text that a schema cannot state
(`SCHEMA_VIOLATION`; for a release manifest also §5.4, `RELEASE_ID_INVALID`).

**Reading one pinned record set**, in one step per phase for all sets of that phase: it exists
(`REFERENCE_MISSING`), parses strictly (`NON_CANONICAL_VALUE`), its pin names this contract's record
schema (`CONTRACT_VERSION_UNSUPPORTED`), every record satisfies the schema (`SCHEMA_VIOLATION`), and
the set is the pinned one by count and digest (`PIN_MISMATCH`). The first of these that fails is the
objection of that set; the other sets of the phase are still read.

**Release** (`release directory`, optionally `exports root`, optionally the previous release):

1. the manifest, read as a document; step (d) includes the text-type declaration and its
   denominator (§8.1.3, §8.1.4: `TEXT_TYPE_INCONSISTENT`, `DENOMINATOR_INCONSISTENT`);
2. the three pinned record sets (`MEMBERS`, `DOCUMENTS`, `COVERAGE`);
3. (a) membership (§6.1, §9.3: `MEMBERSHIP_INCONSISTENT`, `PREVIOUS_RELEASE_MISMATCH`) and documents
   (§7.1, §7.2: `DOCUMENT_INCONSISTENT`; §8.1.5: `TEXT_TYPE_INCONSISTENT`, `DENOMINATOR_INCONSISTENT`);
   (b) coverage (`COVERAGE_MISMATCH`) and totals (`TOTALS_MISMATCH`);
4. if exports are required or supplied: every member export is present (`EXPORT_MISSING`), is a
   tree of contract paths (`PATH_INVALID`) and has the named tree digest, file count and size
   (`EXPORT_TREE_MISMATCH`);
5. the freeze: for a `provisional_export`, no freeze record exists (`FREEZE_MISMATCH`, §9.1; the
   record is not read). Otherwise the freeze record is read as a document — it is required
   (`REFERENCE_MISSING`) — and names this manifest by corpus, id and digest (`FREEZE_MISMATCH`).

**A release that something else names** — a study input, the release of a package, a pointer —
by `corpus_id`, `release_id` and `release_manifest_sha256` is checked in this order:

- (a) its manifest is read as a document, steps (a)–(c); if that objects, **those codes** are the
  result: its identity cannot be established;
- (b) its `corpus_id`, `release_id` and document digest are compared with the pin. If they differ,
  the result is `RELEASE_PIN_MISMATCH` **and nothing else**: what else is wrong with a release that
  is not the named one is not the referrer's matter;
- (c) if they agree, the release check runs (without exports for a study and a pointer; with them
  for a package that includes them), and **its codes are reported as they are**. A release that has
  the pinned digest and does not verify — a record set edited, the freeze record missing — is not a
  pin mismatch, and is not reported as one.

**Study population**:

1. the manifest, read as a document;
2. every input: its release is available (`REFERENCE_MISSING`) and is checked as a named release;
   and the two pinned record sets (`SELECTED`, `EXCLUDED`);
3. every input's text population against its release (§8.1.5, §10.3: `TEXT_TYPE_INCONSISTENT`) and
   every record (§10.2: `POPULATION_NOT_RESTORABLE`, `ANCHOR_KIND_INVALID`,
   `POPULATION_SELECTION_MISMATCH`, `TEXT_TYPE_INCONSISTENT`). A record that names no pinned release
   is reported once (`POPULATION_NOT_RESTORABLE`) and not examined further;
4. the declarative selection re-derived (`POPULATION_SELECTION_MISMATCH`) and the totals
   (`TOTALS_MISMATCH`).

**Package**:

1. the manifest, read as a document;
2. the file list, read as a pinned record set;
3. every listed path (`PATH_INVALID`, including two listed paths that differ only by letter case),
   forbidden content (`PACKAGE_FORBIDDEN_CONTENT`) and roles (`PACKAGE_INCOMPLETE`);
4. the files on disk are exactly the listed ones (`PACKAGE_INCOMPLETE`; a tree that cannot be
   listed: `PATH_INVALID`);
5. the release inside it, as a named release.

**Typed document** (§8.1.6; a function, not a file check): the modality, denominator and text types
(`TEXT_TYPE_INCONSISTENT`, `DENOMINATOR_INCONSISTENT`), every unit's kind (`ANCHOR_KIND_INVALID`),
surface, type and scope (`TEXT_TYPE_INCONSISTENT`), the order of units and sentences
(`UNIT_ORDER_INVALID`) — every objection of these is reported — and then the counts and neighbours.

The codes above are the closed vocabulary of this contract version. The third revision added
`TEXT_TYPE_INCONSISTENT`, `DENOMINATOR_INCONSISTENT` and `UNIT_ORDER_INVALID`.

### 13.2 Reference fixtures and vectors

`fixtures/` holds, for each corpus, a synthetic archive package (a frozen release with two exports
and three documents, one of them undated) and a study population with one filter and one stated
exclusion; `fixtures/joint/` holds one population over both corpora below the document level.
`fixtures/coprepan_typed/` (third revision) holds a typed written release (three documents, one
without any optional type, one undated), its default population (`study/`, body), four further
populations over the same ids (`studies/`: titles, captions, body with subheadings, titles with
subtitles) and one population of spoken documents beside written captions.
**Everything in them is invented**; the stub files inside the exports are not instances of any
native export format.

[`conformance/VECTORS.json`](conformance/VECTORS.json) holds what every implementation must
reproduce: the canonical JSON and digests of fixed values; the digests of the fixtures; schema
**patterns** with values and whether each value matches (§12); and a list of **cases** — a target, a
check, a list of declared manipulations of a copy of `fixtures/`, and the exact set of codes the
check must then report. The operations are described in the file.

The expected set of codes of a case, and the verdict of a pattern vector, are **written from this
text**, not copied from the output of an implementation; the digests of the fixtures are computed,
and are confirmed by the second implementation. The cases of an earlier draft revision are kept
unchanged in later ones (§17).

An implementation conforms to this bundle when, in its own repository's test suite, it reproduces
every digest and every case verdict. Passing proves **reproducible identity and technical
robustness** of the mechanics on synthetic data. It proves nothing about any real export and is no
scientific validation of either corpus.

## 14. One contract, two repositories

### 14.1 The bundle and its digest

The contract a repository works against is this directory, byte for byte. Its identity is the
**bundle digest**: the tree digest (§4.5) of this directory. All bundle files are LF and are stored
verbatim (no line-ending conversion: the bundle is marked `-text` for git).

### 14.2 How both repositories obtain and pin it

- **One canonical home.** The bundle is edited in exactly one place: CO.RA.PAN,
  `contracts/crosscorpus-release-v1/`. (The canonical home of `crosscorpus-analysis/v1` stays
  CO.PRE.PAN.)
- **The other repository holds a verbatim copy** at the same relative path, taken from a named
  commit of the canonical home, and never edits it. No new shared package and no third repository
  exist for this.
- **Each repository records the digest it works against** in its own tracked pin file (CO.RA.PAN:
  `config/crosscorpus/contract_pins.json`), and its test suite recomputes the digest of its copy
  and fails on any difference. A copy can therefore not drift silently: an edit in the wrong place
  fails that repository's own tests.
- **Same version** means: the two pin files hold the same bundle digest. A study or a release
  record that needs to say which contract revision it was checked against quotes that digest.
- Each repository **implements the checks itself**, in its own code base and conventions; the
  implementations share no code and are held together by `conformance/VECTORS.json`.

### 14.3 From draft to adopted

1. The canonical home changes the bundle; its pin changes with it, in the same commit.
2. The other repository takes the new copy and moves its pin, in one commit that also runs the
   vectors against its implementation.
3. **Freeze of the contract**: when both implementations pass the same bundle digest and both
   projects have recorded the adoption (a decision record in each: `D…` in CO.RA.PAN, `CPD-…` in
   CO.PRE.PAN, each quoting the digest), the status in both pin files becomes `ADOPTED`. From then
   on the bundle of `v1` does not change (§9.4).

## 15. Technical decisions taken in this draft

Each is a decision of this draft, open to review until adoption; none is a scientific decision.

| # | Decision | Reason |
|---|---|---|
| T1 | The release contract is a separate contract id in the existing `crosscorpus-` namespace and **extends** `crosscorpus-analysis/v1` by reference | one specification per subject; the analysis contract already owns tables, states, denominator |
| T2 | No self-hash: the manifest has no `manifest_sha256` field (the plan's §6.4 sketch and the analysis contract's release record have one) | a field excluded from its own digest needs a special rule in every implementation; recording the digest in the referrer needs none and cannot be circular |
| T3 | Digests are taken over canonical content, not over the file bytes of contract documents | line endings and pretty-printing have broken byte pins before in CO.RA.PAN (autocrlf); a content digest cannot break that way |
| T4 | No fractions in hashed documents; durations in integer milliseconds | a float has no single serialisation across languages; the plan's `audio_hours` becomes `audio_ms` |
| T5 | Members, documents and coverage are pinned record sets beside a small manifest, not inline lists | the manifest stays small and of constant size as the corpus grows |
| T6 | A member is bound by a tree digest over **all** files of the export, in addition to its native id | the native CO.RA.PAN id does not cover the provenance manifest (§6.2) |
| T7 | The form of `release_id` after the corpus prefix is not unified | the two projects' forms differ (`YYYY-MM` vs `YYYY.n`) and nothing needs them equal; unifying would rename a frozen id form on one side |
| T8 | Citation metadata and the DOI live in the package / deposit record, not in the release manifest | a DOI exists only after deposit; bibliographic wording may change without a corpus state changing |
| T9 | The frozen ids are the identity of a study population; the selection is provenance | a query re-run later may not return the same ids; ids always can be resolved |
| T10 | Coverage is derived from the document records and checked, not delivered independently | a coverage table that can disagree with the data is worse than none |
| T11 | Schemas in a small JSON Schema subset, evaluated by each repository's own code | neither repository depends on a schema library (CO.PRE.PAN has no runtime dependency at all) |
| T12 | The implementations share vectors, not code; the bundle has one canonical home and is pinned by digest | the operator's constraint: no shared package, no third repository; copies must not drift |
| T13 | A schema `pattern` is written in a small portable subset with its own meaning of `$` and `\s` (§12) | the two implementations disagreed on a value with a trailing line feed (Python `$`); ECMA-262 and Python disagree on `\s`. A pattern that means two things is not a schema |
| T14 | A named release is identified first and checked second; a release that is the named one reports its own codes; `RELEASE_PIN_MISMATCH` means only "not the named release" (§13.1) | the two implementations reported a pinned-but-broken release differently. A pin that matches is not a pin mismatch, and the release's own code says what is wrong |
| T15 | A selection record that names no pinned release is `POPULATION_NOT_RESTORABLE` (§10.2) | it is a defect of the population, not of a release at hand; the first text already listed only the population codes for that phase |
| T16 | A freeze record beside a `provisional_export` is an objection by its existence and is not read (§9.1) | "has no freeze record" is normative. Ignoring it would let a provisional state lie beside a document that says FROZEN; checking its content would treat it as a release |
| T17 | A cohort is known exactly when its date is (§7.2) | a cohort is a pure function of the date; allowing a known date in an "unknown cohort" makes coverage cells and filters disagree between producers |
| T18 | A declarative selection has exactly one filter per input (§10.3) | an input without a filter can be read as "all" or as "none"; neither is assumed |
| T19 | The sum over no documents is known zero, or the state by which the release says the count cannot exist (§7.3) | the first text did not define it and the two implementations differed (`not_available` vs zero) |
| T20 | Fetched-page containers are refused in packages like source media; letter case is full case folding (§4.4, §11.3) | fetched pages are the source of the press corpus as audio is of the radio corpus; `lower()` and `casefold()` are not the same function |
| T21 | `documents` counts document versions; an article count is not derivable from the release index; no grouping key is added in this revision (§7.1, Q11) | the distinction is needed now; a grouping key needs CO.PRE.PAN's native identity model and is not invented from here |
| T22 | A freeze is an identity statement; token counts may be `not_available` in a frozen release (§9.5) | both projects recorded this position; neither corpus can count under the shared denominator today |
| T23 | The text-type semantics live in **one** place, §8.1 of this bundle; the analysis contract refers to it (an exception to T1, for this subject only) | the bundle is the only artefact both repositories pin by digest and check by shared vectors; the analysis contract is a single-repository proposal. Two texts defining the same types would be two normative sources |
| T24 | A new surface `secondary` for annotated editorial text outside the running text; `auxiliary` keeps only what is not in the stock | the change request of 2026-11-28; `auxiliary` mixed editorial captions with navigation, and captions could not be studied |
| T25 | The text type is stated on every unit **and** fixed by its unit kind (one table), not a derived layer | a study selects by type without a mapping of its own; a layer would be a second source of the same fact (the change request's `text-type` layer is not taken). The redundancy is checked, not trusted |
| T26 | The default denominator is versioned (`/v2`) instead of re-reading `/v1`; v1 stays valid for untyped and spoken releases, and a typed release must not name it | the meaning of a written count changes (subheadings); an id that kept its name while changing its count would make every earlier count ambiguous. No release is re-counted |
| T27 | A typed release states the words **by type** per document (`text_type_tokens`), and a study states its population and its own denominator (`population_tokens`) beside the unchanged default (`tokens_counted`) | the change request's `tokens_counted = 0` on secondary units is kept only as the *default* contribution (analysis level); the real counts of every type must exist, or a caption study has no denominator |
| T28 | A population of an undeclared type is refused, not zero; a declared type missing from a document is a known zero | "this release carries no captions" and "this article has no caption" are different facts |
| T29 | On `title` and `secondary` a sentence neighbour never leaves its unit; on `primary` it runs across an intervening subheading or caption, which the unit order still shows | the old studies read a title as the previous sentence of the body (analysis contract §3, row 17); the running text is still one text |
| T30 | The revision is **additive**: every field it adds is optional, every case and fixture of revisions 1 and 2 is unchanged, and a revision-2 checker refuses a typed document by schema instead of reading it | releases frozen under revision 2 stay valid as they are; a document of the new model cannot be read under the old one by accident |

## 16. Open — not decided here

Nothing below is guessed in this draft. Each item names who decides.

| # | Item | Kind |
|---|---|---|
| Q1 | Whether a release may be frozen while `tokens_counted` is `not_available`. **Stated in §9.5** (yes; identity and completeness are separate; no rate follows; later counts are a later release). Recorded separately by both projects; **joint only with the adoption of the contract** | joint — pending adoption |
| Q2 | What a study pins. **Settled in the text (§10.1)** and in CO.PRE.PAN by CPD-0012 §2, which amends CPD-0008 §7 and the analysis contract §8: release id + release manifest digest; the population by the digest of its manifest; the analysis bundle's own `manifest_sha256` where its tables are read. Nothing further is open on the wording | closed in the draft — pending adoption |
| Q3 | Producer anchors for press (author, byline): no id and no vocabulary exists in CO.PRE.PAN; `producer_kinds` is empty for `written` | CO.PRE.PAN |
| Q4 | CO.PRE.PAN's native export object: **decided there** (CPD-0011, `coprepan-export/v1`, one outlet's document versions, `export_id` `cpx1-…`). The fixture keeps the invented `coprepan-fixture-export/v1`; no real export exists yet. Open there: partitioning over time, the annotation layer, the date parser | CO.PRE.PAN — decided, not yet exercised on real material |
| Q5 | Coverage below the document (`production_mode`, speaker, section): needs the analysis bundle; a second coverage table on that level is not specified | joint |
| Q6 | The selection policy *document*: only its pin is specified. What a policy must contain, and the scientific population of the first release of either corpus (boundary, eligibility), are not specified | scientific, per corpus and joint |
| Q7 | Licence, access level, publisher, identifier model (version DOIs, concept DOI, parent record) and the metadata template of LinguRep | institutional |
| Q8 | Columnar storage (Parquet) of record sets and projections. The digests are defined on content and do not depend on it; a Parquet file's *byte* digest is not stable across writers and must not be used as identity | technical |
| Q9 | A machine-readable notice for a release that must no longer be used (§9.3 specifies only that it is a dated note) | joint, technical |
| Q10 | Whether the corpus ids of this contract ever grow beyond `corapan`, `coprepan` | joint |
| Q11 | A grouping key in the document index for the versions of one work (press: the document a version belongs to), so that works can be counted at release level. Today the index counts versions only (§7.1). Needed before a press release holds several versions per document and a study counts articles from the index | CO.PRE.PAN proposes, joint |
| Q12 | Whether a preserved copy of an export must be byte-identical to the export a release names, or whether a release may name the preserved form as its own object. Observed in CO.RA.PAN (2026-10-08): the preservation copy of every EXPORT_READY bundle differs from the workspace bundle in one file, so the two have different tree digests | CO.RA.PAN, technical |
| Q13 | Counts by text type when only some types of a document are annotated (one state per document for all types in this revision); coverage cells by text type (derivable from the document index, not stored) | joint, technical |
| Q14 | Which text populations a cross-corpus comparison may set beside a spoken population (e.g. body vs. professional speech): §8.1 makes every written population countable; it does not make a written and a spoken population the same kind of thing (analysis contract §13, §14 H1) | scientific, per study |
| Q15 | Whether a pull-quote box repeating body text is `body` (`quote_block`) or auxiliary: a rule of CO.PRE.PAN's codebook, not of this contract | CO.PRE.PAN |

## 17. Draft revisions

While the contract is a draft, a revision is identified by its bundle digest (§9.4), which the pin
files and the run reports record; this text cannot contain its own (§4.3).

| Revision | Canonical-home commit | Bundle digest | Content |
|---|---|---|---|
| 1 | CO.RA.PAN `0a5f41dec2399369488c29f7cef37b053de28bcd` (2026-10-08) | `4fb72acf27abf09b29dba9de22b241471d0eb5fde3c9e75cc638d646426dbbe0` | first draft: text, ten schemas, fixtures, 52 cases. Reproduced by CO.PRE.PAN's independent implementation (52 of 52) and adopted **locally** there (CPD-0012). Reconstructable from that commit |
| 2 | the commit that introduces this section; digest in `config/crosscorpus/contract_pins.json` and in the run report of 2026-10-08 (contract reconciliation) | recorded by the referrers | settles the four readings on which the implementations differed (T13–T16) and the points the first text left open (T17–T21); states Q1 (§9.5) and Q2 (§10.1); refuses fetched-page containers. **Schemas:** the `text` pattern is rewritten into the portable subset (same strings accepted, except those the two regex dialects disagreed on). **Fixtures: unchanged**, with unchanged digests. **Vectors:** the 52 cases unchanged, 41 cases and 30 pattern vectors added, two operations added (`set_json`, `refreeze`) |

| 3 | the commit that introduces this row (2026-11-28, typed written text); digest in `config/crosscorpus/contract_pins.json` and in the run report of 2026-11-28 | recorded by the referrers | adds §8.1 (written text types, the surface `secondary`, `crosscorpus-token-denominator/v2`, text populations, document order and neighbours) and the written unit kind `subtitle` (§8; the request of 2026-11-15); T23–T30; Q13–Q15. **Schemas:** optional `anchors.text_types`, `totals.text_type_tokens`°, document `text_type_tokens`°, study `inputs[].text_population`, `totals[].population_tokens`°. **Codes:** `TEXT_TYPE_INCONSISTENT`, `DENOMINATOR_INCONSISTENT`, `UNIT_ORDER_INVALID`. **Fixtures:** those of revision 2 unchanged byte for byte; `coprepan_typed/` added. **Vectors:** the 93 cases unchanged, revision-3 cases and `typed_documents` added. Verdicts changed on documents of revision 2: a release naming `crosscorpus-token-denominator/v2` was refused there and is accepted here where §8.1.4 allows it (spoken; typed written); a written release declaring `subtitle` likewise. No document that was conformant under revision 2 is refused |

A revision changes verdicts on documents that were conformant before only where §15 says so. A
local adoption that quotes an earlier digest (CPD-0012 quotes revision 1) does not carry over: it is
renewed against the digest of the revision then in force (§14.3).
