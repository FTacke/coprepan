# `crosscorpus-scientific-dataset/v1` — canonical scientific dataset and release (shared core)

**Status: DRAFT (revision 2) — PROPOSAL. NOT ADOPTED, NOT ACTIVE in either repository.** Written 2026-12-14 by CO.RA.PAN
(lead) with CO.PRE.PAN's requirements (their handover of 2026-12-14, R1–R8). Revision 1 (same day) answers CO.PRE.PAN's review
of revision 0 (their `REVIEW_CSD_V1_DRAFT_REV0_PRESS_2026-12-14.md`, commit 473ecd2):
- (A) staging segments, §5;
- (B) delta source, §12.2;
- (C) compaction with a location index, §6.1;
- (D) the term `document_id`, §2;
- the smaller points, §5, §6 and §8.4.

Revision 2 (same day) takes up CO.PRE.PAN's press panel run of this prototype's CLI (their
`PANEL_QUALIFICATION_RESULT_2_CSD_CLI_2026-12-14.md`, commit d290382):
- (E) catalogue overhead, §6.2;
- (F) storage during compaction, §6.1;
- (G) delivered type registry, §4. Neither repository may activate it, and neither
may change the other's code. Adoption is an operator decision recorded in each repository. The prototype implementing it
is `src/corapan_playground/scientific_dataset/` (development only). Evidence is in the run report
`docs/agent-runs/2026-12-14_canonical-scientific-dataset-release-architecture.md`.

The key words MUST, MUST NOT, SHOULD and MAY are used as in RFC 2119.

## 1. Purpose and scope

The contract defines one canonical, incrementally growing **scientific dataset store** per corpus. A **release** is a small,
immutable **binding** over parts that the store already holds. It is a freeze: nothing is materialised. The same store
serves analysis (DuckDB/Parquet readers in Python and R) and long-term archiving (BagIt + RO-Crate package).

The contract has two parts:

- the **shared core** (§2–§10): identities, segment format, binding, validation, reader semantics, archive profile. It knows
  nothing about audio, diarisation or press.
- the **corpus extension** (§11): each corpus states its tables, layers, anchors, versions, pins, cluster key and size measure
  in a machine-readable **corpus specification**.

Out of scope: how a corpus produces its data (pipelines, models, human review), and the release *decision* (population,
policy, gates). Those stay corpus-specific. `crosscorpus-release/v1` and `crosscorpus-storage/v1` are independent of this
contract and unaffected by it.

## 2. Terms

| Term | Meaning |
|---|---|
| document | the unit of membership. In this contract, `document_id` always names this unit, whatever a corpus calls it. CO.RA.PAN: the recording (`document_id`). CO.PRE.PAN: `document_version_id`; the press `document_id` (the work) and `editorial_id` are ordinary columns. A corpus adapter maps its unit to `document_id` and states the mapping in its corpus specification |
| table | a consumer table (e.g. `tokens`), `release_wide` (one source file) or `per_document` (one source file per document) |
| layer | a named column group of a table with one producer, one version and one validation status. Each table has one **base** layer; the others are **stand-off** layers |
| anchor | how a stand-off row finds its base row: `(document_id, row_ix)` (ordinal in the document's base part) or a natural key (e.g. `token_id`) |
| part | the rows of one layer of one table for one document |
| segment | an immutable Parquet file holding many parts of ONE (table, layer) |
| binding | the set of (table, layer, document) → part of a release |
| release / working state | a frozen binding: `release` (publishable, strict validation) or `working_state` (development states, may bind `PROVISIONAL` layers) |

## 3. Identities

### 3.1 Canonical JSON

`canonical(v)` = JSON with keys sorted, separators `,` and `:`, non-ASCII unescaped (UTF-8), NaN/Infinity refused. This is
Python `json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)`. Numbers are formatted
as Python formats them: integers exactly, and floats as the shortest repr that round-trips (`1e-07`, `1e+21`, `0.1`). Both
current implementations are Python. Any other implementation MUST reproduce the `canonical` vectors.

### 3.2 Content digest of a part

```
H = SHA-256 over:
  "csd-part/v1\n" + document_id + "\n" + layer + "\n" + canonical(sorted(columns)) + "\n"
  then, per row in order:  canonical([row[c] for c in sorted(columns)]) + "\n"
```

`columns` are the layer's columns, without `document_id`. For a stand-off layer with a natural-key anchor, the anchor columns
are included. The table name is not part of the digest, so identical column groups of two tables are one part.

### 3.3 Bound part id

```
part_id = hex(SHA-256("csd-bound-part/v1|" + content_digest + "|" + canonical(binds) + "|" + (anchor_part_id or "")))[:40]
binds   = {"layer_version": ..., "status": ..., <pin>: <value>, ..., "on:<layer>": <documents-table part id of that layer>}
```

A part's identity therefore states its content, the version and status of its layer, the pins it was computed against (e.g.
export id, NLP artefact id), the document-level readings it was computed on, and the base part it anchors on. The same content
computed on another reading is another part.

### 3.4 Segment id

The SHA-256 of the segment file's bytes. The file is stored as `objects/<first two hex>/<sha256>.parquet` and is never
rewritten, renamed or deleted by an intake.

## 4. Rows and types

1. Every row of a table MUST carry the same key set. An absent key and a `null` value are not distinguishable after storage,
   so the intake MUST refuse mixed key sets.
2. Every (table, column) has exactly ONE registered logical type: `bool`, `int` (int64), `float` (float64), `str`, `list_str`,
   `json`. A `json` column is stored as its canonical JSON text; its Parquet field metadata says `csd_type=json`.
3. A source MAY deliver a `TYPES.json`. It is registered like a survey result, and conflicts are refused; the survey is then
   skipped for the tables it covers.
4. A value that does not fit its registered type MUST be refused. Changing a registered type is an explicit schema evolution:
   a new column or a new table version, never a silent widening. A new column MUST be registered (surveyed) before it is
   ingested.
5. A column `schema` with one constant value per table MAY be dropped from the parts and re-added by the reader.

## 5. Segments

A segment is a Parquet file (zstd; level 9 RECOMMENDED; dictionary encoding and statistics on) with these columns:

```
part_id (string), document_id (string), row_ix (int32), <the layer's columns in sorted order>
```

Rows of one part are contiguous and in source order (`row_ix` = 0..n-1). Parts are written in catalogue order, so a part
occupies the row range `[row_start, row_start + rows)` of its segment.

Row groups SHOULD be ≥ 1 M rows or ≥ 64 MiB in memory, wherever a segment has that many rows; small tables are exempt.
Writing one row group per part is non-conforming, because compression collapses (see the run report). Integer columns SHOULD
use `DELTA_BINARY_PACKED`; on the measured data this makes stand-off layers about 25× smaller.

Segments are of two kinds:

- **Cluster-pure segments** never span two values of the corpus's **cluster key**. Late material of an old period becomes a new
  segment of that period. A writer SHOULD rotate a segment when its documents reach the corpus's size bound.
- **Staging segments** (catalogue `cluster: "mixed"`) MAY span clusters. An intake MAY write one staging segment per
  (table, layer) instead, so that a small, frequent intake does not produce one tiny segment per cluster. Compaction (§6.1)
  turns staging segments into cluster-pure segments.

Each segment has a catalogue `segments/<sha256>.json`: `{segment, seq, table, layer, columns, rows, bytes, cluster, intake,
written_utc, compacted_from?, parts: [{part_id, document_id, rows, row_start, anchor, binds, cluster}]}`. `seq` orders the
segments of a store.

## 6. Store registers

| File | Content |
|---|---|
| `STORE.json` | format, creation time |
| `TYPES.json` | the type registry (§4) |
| `REGISTRY.jsonl` | append-only, hash-chained (`previous_line_sha256` = SHA-256 of the previous line's bytes without the newline): `SEGMENT`, `COMPACTED_SEGMENT`, `RETIRE` and `RELEASE` events |
| `INTAKES.jsonl` | one receipt per intake: parts new/reused, bytes written, seconds |
| `SOURCE_MEMO.jsonl` | optional: (table, document, source content SHA-256) → content digests. An intake MAY bind an unchanged source file from it without reading it, but only if every bound part id it yields is already stored |

### 6.1 Part locations, compaction and retirement

The **location index** of a store is its set of segment catalogues. A part MAY have several locations. Its **current location**
is the available segment (object present) with the highest `seq` that holds it. The index only grows: no catalogue is changed
or removed.

**Compaction** reads the parts of segments of one (table, layer) and writes them as new, cluster-pure segments (or as one segment,
for a small table). It is content-addressed:

- the parts keep their part ids;
- every part's rows in the output MUST equal its rows in the input before the output is registered (`COMPACTED_SEGMENT` with
  `compacted_from`);
- no frozen release manifest is touched;
- a cluster whose parts are already exactly one input segment is NOT rewritten. The output would be byte-identical, so it
  would carry the same segment id and give the input no second location. Such inputs are reported as unchanged and are not
  retirement candidates.

**Retirement** moves a segment object out of service (aside, never deleted). It MUST carry a recorded decision reference, and it
MUST be refused unless every part of the segment has another available location (`RETIRE` event). Until a decision retires
the inputs, compacted data is stored twice. That is the deliberate price of never retiring anything automatically. The
duplication is bounded by the compacted inputs (CO.PRE.PAN panel: 37.1 MB against 19.9 MB live). Each corpus's retention rules
MUST state when compacted inputs are retired (an operator decision; never automatic).

### 6.2 Metadata overhead

For corpora with small parts (press: about 249 rows per part), per-part metadata dominates: the JSON catalogues plus the source
memo came to about 77 % of the live segment bytes on CO.PRE.PAN's panel. Hence:

- a catalogue MAY be stored as a JSON header (segment-level fields) plus a Parquet table of its parts. Bind values that are
  constant across a segment's parts are hoisted into the header. The content is the same as in §5; the form is not part of
  the identities.
- the source memo is OPTIONAL. It MAY be compacted (latest entry per key) or dropped. It is never needed for correctness, only
  for intake speed.

The CO.RA.PAN prototype still writes JSON catalogues. Its parts are large (79,472 parts for 110 M rows), so the overhead is
small there: release 12-07 has 31.4 MB of catalogues and a 36.9 MB memo against 1,355 MB of segments (about 5 %), and the
release binding itself is 104 KB.

## 7. Release

`releases/<release_id>/`:

- `CSD_RELEASE.json`: format, corpus, release id, `freeze_kind`, previous release, corpus specification name and SHA-256,
  source provenance, documents, per table (kind, base, anchor, columns, layers, serialisation profile, key order, line ending,
  schema constant, the source content SHA-256 of release-wide tables), per layer (versions, status, inputs, scope), the
  binding files with their SHA-256, segment and intake statistics, and timings.
- `SEGMENTS.parquet`: `table, layer, segment, mode (ALL|PARTIAL), parts, rows, layer_version, status`. `ALL`: the release binds
  every part of the segment.
- `PARTS.parquet`: `table, layer, segment, document_id, part_id`. Listed only for `PARTIAL` segments.
- `DOCUMENTS.parquet`: `document_id, doc_order, cluster`. Membership and the source order.

A release is registered by a `RELEASE` event that carries the manifest's SHA-256. A release id MUST NOT be frozen twice in one
store. **Withdrawal** is a new release whose binding omits the document. Nothing is deleted.

A release names the segments it was frozen on and is never rebound. A reader resolves a part of a retired segment to the part's
current location (§6.1). The part id is the same and so are its rows, so byte equivalence (§9) is unchanged. A new release binds
current locations, which after compaction are the cluster-pure segments.

## 8. Validation (fail closed)

The intake MUST refuse to freeze a binding in which:

1. a (table, layer, document) is bound twice;
2. a stand-off part anchors on another base part than the one bound for its (table, document);
3. a part computed on a document-level layer (`on:<layer>`) names another documents-table part than the one the release binds;
4. a pin (e.g. export id, NLP artefact id) has more than one value across one document's parts. An absent pin (`null`, e.g. a
   document without annotation) is a value: it must be absent on all of the document's parts;
5. a layer has more than one version for one document;
6. (`release` only) a `PROVISIONAL` layer is bound.

The source files themselves are verified on reading: the content SHA-256 and row count stated by the source MUST match.

## 9. Reader semantics and equivalence

A conforming reader exposes, per table, the **consumer table**: the base layer `LEFT JOIN` each stand-off layer on
`document_id` + anchor, with the source's columns (plus `schema` if constant), `_csd_document_id` and `_csd_row_ix`. Rows are
ordered by `DOCUMENTS.doc_order`, then `_csd_row_ix`. Per layer, `ALL` segments are read whole and `PARTIAL` segments are
filtered to the listed part ids. The reference reader is DuckDB SQL (`views.sql`), usable unchanged from Python and R.

**Byte equivalence** (the qualification criterion): serialising each consumer table's rows with the table's recorded
serialisation profile, key order and line ending MUST reproduce the source's content SHA-256. For a per-document table this
holds per document; for a subset release it holds against the member documents' source lines in source order.

## 10. Archive package profile

A release is archived as a **BagIt 1.0** bag whose `data/` holds the release files, the referenced segments and their
catalogues, `TYPES.json`, `CORPUS_SPEC.json`, `views.sql` (root placeholder `${PACKAGE}`) and an **RO-Crate 1.1**
`ro-crate-metadata.json`. The tag files are `manifest-sha256.txt`, `tagmanifest-sha256.txt` and `bag-info.txt` (with
`Payload-Oxum` and `External-Identifier` = release id). Segment checksums are their names, so no second hashing pass of the
store is needed; a package verification re-hashes everything. Derived exports (TEI, ISO 24624 or CSV per study) are generated
from a release and are not the archival master. The repository-specific profiles (e.g. LinguRep / DSpace SAF) are an open
operator question.

## 11. Corpus extension: the corpus specification

`CORPUS_SPEC.json`:

```json
{"corpus": "...", "name": "<spec name/version>",
 "tables": [{"name": "...", "kind": "release_wide|per_document", "base": "<layer>", "doc_column": "...",
             "layers": {"<layer>": ["col", ...]}, "layer_patterns": {"<layer>": "<regex>"}, "anchor": null | ["col", ...]}],
 "layers": {"<layer>": {"version": {"constant": "..."} | {"meta": "<documents column>"},
                        "status": "PRODUCTION|ACCEPTED_WITH_LIMITATION|PROVISIONAL",
                        "pins": ["<documents column>", ...], "on_document_layers": ["<layer>", ...],
                        "inputs": ["<layer>", ...], "scope": "document|release"}},
 "documents_table": "documents", "cluster": ["<documents column>", ...], "cluster_null": "unknown",
 "size": "<documents column>|null",
 "size_per_segment": 0, "compact_tables": ["..."], "meta": ["..."]}
```

The two corpora as of this draft:

| | CO.RA.PAN | CO.PRE.PAN (from their R1–R8; to be confirmed in their qualification) |
|---|---|---|
| document | `document_id` (recording) | `document_version_id` |
| anchors | `(document_id, row_ix)` | natural keys `{dvid}:UNIT|SENT|TOKEN:{i}` |
| cluster | `cohort` (quarter) | `country_id`, `publication_month` (`undated` its own value) |
| size bound | 200 audio hours per segment | rows / bytes (their documents are small) |
| stand-off layers | CORE v3, CD, station identity, speaker sex, access, VC | content quality /4 and /5 side by side (as two layers), metadata layers (`PROVISIONAL` in working states) |
| corpus-scoped relations | — | text-reuse/2: a `release_wide` table of its own, with its own version (order-dependent; recomputed per release state) |

## 12. Directory source `csd-directory-source/v1` (intake interface)

The corpus-neutral way to hand a release state to an intake: a directory with `CORPUS_SPEC.json` and `SOURCE_MANIFEST.json`:

```json
{"format": "csd-directory-source/v1", "release_id": "...", "provenance": {...},
 "tables": {"<release_wide table>": {"file": "documents.jsonl.gz", "content_sha256": "...", "rows": 123},
            "<per_document table>": {"files": {"<document_id>": {"file": "...", "content_sha256": "...", "rows": 9}}}}}
```

Files are `.jsonl` or `.jsonl.gz`; `content_sha256` is the SHA-256 of the decompressed bytes. Stated values are verified;
for byte-equivalence verification and for the source memo they are REQUIRED.

### 12.2 Delta source `csd-delta-source/v1` (incremental intake interface)

A delta source hands over only what changed against a release state already frozen in the same store:

```json
{"format": "csd-delta-source/v1", "release_id": "...", "previous_release": "<frozen in this store>",
 "removed": ["<document_id>", ...], "provenance": {...},
 "tables": {... as §12, holding ONLY the added and changed documents (release-wide files: only their rows) ...}}
```

Semantics:

- Every other document of the previous release keeps exactly the parts that release binds; nothing is read for it.
- A changed document is delivered whole, in every table it has, and keeps its place in the documents order. Added documents
  follow in the delta's documents order.
- `removed` documents are omitted.
- The intake MUST refuse a delta whose previous release is not frozen in the store, a document that is both removed and
  delivered, a removed document unknown to the previous release, and a table whose serialisation profile differs from the
  previous release's.
- A release frozen from a delta passes the same validation (§8). Its byte equivalence is checked against a full expected state.

The delta source is the interface for frequent intakes whose release-wide source files change every time (e.g. a growing
press analysis bundle). There the source memo (§6) cannot help. A corpus adapter MAY read its own layer objects and write a
delta source.

## 13. Conformance

`conformance/VECTORS.json` holds the identity vectors (canonical JSON, content digests, bound ids, including Unicode, floats,
nested values and nulls). An independent implementation MUST reproduce every vector. The prototype's test
`tests/test_scientific_dataset_prototype_v1.py` checks the vectors and the behaviour (§4, §7, §8, §9) on a synthetic corpus.

## 14. Open points (for adoption)

1. Re-binding without a content change, for example when CD is computed on a revised CORE v3 reading and the values are
   unchanged, stores the rows again under a new part id. The alternative is content-keyed rows with the bind data only in
   the catalogue. That form is smaller but makes the rows less self-describing. Decide before v1.
2. Compaction and retirement are specified (§6.1, revisions 1–2): retirement only by recorded decision, never automatic.
   Open per corpus: the retention period of retired segments, which each corpus states in its own retention rules.
3. `REGISTRY.jsonl` growth at a press cadence (one event per segment): rotation or summary events, and an external anchor
   for the registry's own fixity (e.g. the head hash recorded in the corpus's release register).
4. LinguRep / Text+ and DSpace SAF profile details are operator questions.
5. A shared library (pinned, vendored) versus two implementations of this text. CO.PRE.PAN prefers model (b): contract plus
   vectors, vendored verbatim; a library only later.
