# `crosscorpus-scientific-dataset/v1` — canonical scientific dataset and release (shared core)

**Revision 4 (text 4.2). The adoption and activation status is kept outside this text, in `docs/crosscorpus/CSD_V1_ADOPTION.json`.**

Text 4.2 (2026-12-25, additive; contract revision and every vector unchanged) names the manifest key `holding` in §7. Releases frozen
before it stay valid and unchanged; no verdict, digest or identity of an existing state changes.

Text 4.1 (2026-12-24, clarification; contract revision and every vector of revisions 3 and 4 unchanged) adds §4 points 6 and 7: what a column
registered as `null` means and when it gets its type, and that `part_id`, `document_id` and `row_ix` are no layer columns. It describes how both
implementations read existing states; no verdict, digest or identity of an existing state changes. New vectors:
`conformance/VECTORS_TEXT_4_1.json`. States frozen under text 4.1 record the same `contract_revision` as before. Found when CO.PRE.PAN's verifier
read a CO.RA.PAN package.

Revision 4 (2026-12-15, CSD Phase III closure) adds §15. It takes the points R4.1, R4.2, R4.4, R4.5, R4.7, R4.8, R4.9 and R4.10 of CO.PRE.PAN's proposal (`CSD_REVISION_4_PROPOSAL_2026-12-15.md`, their branch `arch/crosscorpus-dataset`); **R4.3 (table-level deltas, a binding by reference) is deferred** on both sides (§14 point 9). Vector set 4 is `conformance/VECTORS_REV4.json`; `VECTORS.json` (revision 3) is unchanged. A state records `contract_revision: 4` only if it uses a rule of §15 that changes a verdict (a `references` declaration); every other state keeps `3` and stays readable by a revision-3 reader unless it carries `GROUPS` (§15.8). Adoption of the text is not activation: neither repository may activate it without its own operator decision, and neither may change the other's code.

Revision 3.3 (text only; vector set 3 unchanged):
- §3.3 / §3.5: a layer's scientific identity, instrument, payload version, admission status and validation status are kept
  apart;
- an optional declared instrument version enters `binds`;
- releases may leave out stand-off layers;
- §6.5 working states and releases. This covers the continuous CSD build
(CSD Phase II addendum): a release is frozen from a working state under a recorded decision, the freeze reads no source and adds
no part, and readers refuse working states unless they opt in. Agreed in principle with CO.PRE.PAN.
- §4.2 (correction, 2026-12-15): a `json` column holds compact JSON text with the delivery's key order, not canonical text.
  Byte equivalence (§9.1) needs that order; identities are canonical. Readers compare `json` values parsed, never as text.
  Found by the Studies reader: the same part id holds `{"MID":65,"LOW":28}` in one store and `{"LOW":28,"MID":65}` in another.
- §6.2 (clarification, 2026-12-15): the header-plus-Parquet catalogue form now names its fields (`parts_table`,
  `binds_common`, per-part `binds`). Readers MUST accept both catalogue forms. Found by the Studies reader on a CO.RA.PAN
  store with retired segments.
- §5 / §6 / §7 (clarification, 2026-12-15): the v1 `format` value `crosscorpus-scientific-dataset/v1` is named for
  `STORE.json` and `CSD_RELEASE.json`, and any other value is refused. Development stores written before it are pre-v1:
  readable by their own corpus, labelled, and no conformance test. `seq` (store-wide, in registry order) and `row_start`
  are required in a v1 store. Found by CO.PRE.PAN's cross-check of two CO.RA.PAN Phase I stores.
- §6.1 (clarification, 2026-12-15): `compacted_from` lists exactly the inputs that contributed parts to that output, and
  never an unchanged input. CO.RA.PAN's prototype listed every input of the (table, layer) run; fixed.
- §7 (clarification, 2026-12-15): the manifest keys a reader may rely on are named: `binding` with
  `{file, rows, sha256}` per binding file (checked before any read), `tables` with the document column taken from
  `CORPUS_SPEC.json`, and `layers[l].versions`. Earlier forms are allowed only for a corpus's own pre-naming stores. Found
  by CO.PRE.PAN's cross-check of `v1_1207b`. Further binding entries (e.g. revision 4 `GROUPS`) MAY be named in the same
  form. Every entry is checked, and an unknown entry makes a reader refuse the release.

Revision 3.2 settles two differences that the two implementations and the Studies reader found:
- §10: the package's `data/` is a **full store** holding one release (`STORE.json`, `releases/<id>/`, its own chain with
  one event per packaged segment), so the unchanged store verifier and reader run on it. The 3.1 wording had left this
  open. Also new: `DERIVED_SEGMENT` for materialised segments, the optional `TYPES` event (§6), and copy state never in
  a payload.
- §7: `contract_revision` is the integer `3`.
- §10: package kinds. `PACKAGED` and `MINIMISED` keep the release's members, tables and digests. `SUBSET` is a
  selection whose digests describe the package.

Revision 3.1 (same evening): text-only clarifications from CO.PRE.PAN's independent reproduction of every revision-3 vector,
including the reader vector (their branch `arch/crosscorpus-dataset`, commit 4f791f6):
- the base-layer and status defaults, §11;
- the package registry layout, §10 (`data/` is a store with its own chain; the source prefix is provenance);
- `types_file_sha256`, §7.
The vector set is unchanged: `VECTORS.json` stays revision 3, byte-identical to the copy CO.PRE.PAN vendored. A text
revision 3.x uses vector set 3.

Revision 3 (2026-12-14, CSD Phase II) answers points 1–9 of handover 4
(`docs/crosscorpus/HANDOFF_CSD_PHASE2_4_2026-12-14.md`). It takes over CO.PRE.PAN's precisions from their reply
(`HANDOFF_TO_CORAPAN_CSD_PHASE2_REPLY_HANDOVER4_2026-12-14.md`, their branch `arch/crosscorpus-dataset`, commit 1f8097a) and
Studies' reader requirements:
- content digest in the catalogue, §5;
- withdrawal versus retirement and exclusion, §6.3;
- registry epochs and heads, §6.4;
- self-describing releases (spec, types, membership, head, readings), §7;
- document-first macros, §9;
- separated and incremental verification, §9.2;
- minimised packages, §9.3;
- package completeness, §10;
- new vector classes, §13;
- open points, §14.

Earlier revisions: written 2026-12-14 by CO.RA.PAN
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
| layer | a named column group of a table with one producer, one version and one admission status (§3.3). Each table has one **base** layer; the others are **stand-off** layers. The layer key is a technical name; it is part of the content digest (§3.2) and is therefore never renamed under a frozen part. A layer's scientific identity, instrument and validation status are metadata (§3.5) |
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

(Text revision 3.3.) `status` in `binds` is the layer's **admission status** in the dataset: `PROVISIONAL` (a working state
only, §6.5) or an admitted value. It is not a scientific validation verdict. A validation or release decision about an
unchanged layer MUST NOT change its parts; it is recorded as layer metadata (§3.5). Values already bound (e.g.
`ACCEPTED_WITH_LIMITATION`) stay as they are in their part ids. A limitation they encoded belongs, from the next
specification revision on, in `validation` (§3.5).

When a corpus declares a layer's **instrument version** (§3.5), `binds` also carries `"instrument": "<instrument id>@<version>"`,
so that a new instrument invalidates exactly that layer's parts. Without that declaration, `binds` has no `instrument` key, and
earlier part ids are unchanged. Vector set 3 declares none.

### 3.5 Layer metadata: scientific identity, instrument, validation (text revision 3.3)

A corpus specification MAY give each layer, besides `version`, `status`, `pins`, `inputs`, `on_document_layers` and `scope`:

| Field | Meaning | In a part's identity? |
|---|---|---|
| `area` | the corpus's scientific architecture area (a corpus-defined vocabulary) | no |
| `scientific_id` | the canonical scientific identity of the layer; several technical layers MAY share one (e.g. the parts of one annotation spread over tables) | no |
| `role` | what the layer is, e.g. `annotation`, `population_definition`, `structure`, `source_payload`, `release_reading` | no |
| `instrument` | `{"id", "version"?}`: the instrument producing the layer; `version` as `{"constant"}` or `{"meta": <documents column>}` | `version` only, as `binds.instrument` |
| `validation` | `{"status", "basis"}`: the scientific validation / release status and the decision or evidence it rests on | no |

The release manifest repeats this metadata per layer (`layers.<layer>`, with `admission_status` and, for a declared instrument
version, the `versions` seen). A reader MUST offer it in a way that does not require knowing the corpus, e.g. a
`csd_layers` relation. The contract fixes no area vocabulary and no annotation subject. A corpus that declares no metadata
conforms.

A release MAY leave out stand-off layers of its working state. Such a layer MUST NOT be a base layer. Nothing the release
keeps may depend on it by any route of the specification:
- `inputs`;
- `on_document_layers`;
- a `pins` column or a `version` / `instrument` meta column that lies in it;
- a cluster, size or meta column that lies in it.

The release's corpus specification then does not hold it, and the release does not bind its parts. This is how a layer that is not admitted (e.g. a research-specific annotation) never
becomes a precondition of a release.

### 3.4 Segment id

The SHA-256 of the segment file's bytes. The file is stored as `objects/<first two hex>/<sha256>.parquet` and is never
rewritten, renamed or deleted by an intake.

## 4. Rows and types

1. Every row of a table MUST carry the same key set. An absent key and a `null` value are not distinguishable after storage,
   so the intake MUST refuse mixed key sets.
2. Every (table, column) has exactly ONE registered logical type: `bool`, `int` (int64), `float` (float64), `str`, `list_str`,
   `json`. A `json` column is stored as compact JSON text (separators `,` and `:`, UTF-8 unescaped) of the value as
   delivered; its Parquet field metadata says `csd_type=json`. Object key order is the delivery's: byte equivalence (§9.1)
   of a table under an ordered serialisation profile needs it. Key order is no part of any identity (§3.1: digests use
   `canonical`), so two stores, or two builds from deliveries that order keys differently, MAY hold different text under
   the same part id; within one store a reused part keeps the text it was first written with. Readers and comparisons MUST
   compare `json` values parsed (or in `canonical` form), never as text. A producer SHOULD deliver `json` values key-sorted;
   its stored text is then canonical.
3. A source MAY deliver a `TYPES.json`. It is registered like a survey result, and conflicts are refused; the survey is then
   skipped for the tables it covers.
4. A value that does not fit its registered type MUST be refused. Changing a registered type is an explicit schema evolution:
   a new column or a new table version, never a silent widening. A new column MUST be registered (surveyed) before it is
   ingested.
5. A column `schema` with one constant value per table MAY be dropped from the parts and re-added by the reader.
6. (Text 4.1) A column that has no value when it is registered MAY be registered as `null`: "no type observed yet". `null` is not a seventh type.
   Such a column is stored and read as `json`. Before its first value is written, the column MUST be registered with one of the six types; this
   first registration is no type change in the sense of point 4. If segments of the store already hold values of the column (as JSON text), that
   type MUST be `json`. A frozen state keeps the types it was frozen with; a value it holds under `null` is read as `json`.
7. (Text 4.1) `part_id`, `document_id` and `row_ix` are the structural columns of §5, with the types stated there. They are no layer columns and need
   no entry in the type registry. The `columns` of a catalogue MAY name them; a reader removes them before it computes a content digest (§3.2) or
   looks up a type. Every other column of a segment without an entry in the registry is an error, never read as `json`.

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
written_utc, compacted_from?, parts: [{part_id, document_id, rows, row_start, anchor, binds, cluster, content_digest}]}`.
`seq` orders the segments of a store: an integer, unique in the store and increasing in the order of the segments' registry
events (`SEGMENT`, `COMPACTED_SEGMENT`, `DERIVED_SEGMENT`). It is required in a v1 store. `row_start` is required in every
part entry of a v1 store; it equals the cumulative `rows` of the segment's earlier parts.

(Revision 3) `content_digest` is the part's content digest (§3.2). A catalogue entry is valid only if
`part_id = bound_part_id(content_digest, binds, anchor)` (§3.3). This gives content identity apart from the binding: evidence
about the rows (equivalence with a source, §9.2) carries over to a re-binding of the same rows without a physical alias
(decision on open point 1, §14). Entries written before revision 3 MAY lack it; evidence for them keys on the part id.

## 6. Store registers

| File | Content |
|---|---|
| `STORE.json` | `format` = `crosscorpus-scientific-dataset/v1`, creation time; OPTIONAL `implementation` (informative). A reader MUST refuse any other format. It MAY read development stores of its own corpus written before this value was named, under their named pre-v1 values and labelled pre-v1. Such stores are not v1 stores and are no test of v1 conformance |
| `TYPES.json` | the type registry (§4) |
| `REGISTRY.jsonl` | append-only, hash-chained (`previous_line_sha256` = SHA-256 of the previous line's bytes without the newline): `SEGMENT`, `COMPACTED_SEGMENT`, `DERIVED_SEGMENT` (revision 3.2: a package's materialised segment, §9.3, with `derived_from`), `RETIRE`, `WITHDRAW` and `RELEASE` events, and OPTIONAL `TYPES` events (a change of the type registry); per epoch (§6.4). A verifier checks the chain of every event; it MUST NOT refuse an event that this list names |
| `EVIDENCE.jsonl` | (revision 3, OPTIONAL) append-only, hash-chained verification evidence (§9.2); copy state: never part of a package payload (§10) |
| `COPY_ID` | (revision 3) identity of this physical copy of the store; verification evidence is bound to it; copy state: never part of a package payload (§10) |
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
  retirement candidates;
- (3.3) an output's `compacted_from` lists exactly the input segments that contributed at least one part to it. An
  unchanged input is in no `compacted_from`. Being named in `compacted_from` does not by itself make a segment retirable:
  retirement still checks every part (below).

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
  the identities. (3.3, field names as CO.PRE.PAN writes them.) The header has no `parts`. Instead it has:
  - `parts_table`: `{file, sha256, rows}`, with `file` = `<sha256>.parts.parquet` beside the header, checked against
    `sha256` before use;
  - `binds_common`: the hoisted bind values. A key goes into `binds_common` only if EVERY part of the segment has it,
    with an identical `canonical` value;
  - optional, informative fields (`parts_count`, `row_groups`) MAY be present and MAY be `null`. A reader MUST NOT
    require them.

  The Parquet table has one row per part, in segment order: `part_id` (string), `document_id` (string),
  `content_digest` (string), `rows` (int64), `row_start` (int64), `anchor` (string, nullable), `binds` (string),
  `cluster` (string). Its `binds` is `canonical` (§3.1) of the part's binds minus the keys in `binds_common`, and `{}`
  when none is left. So no key appears in both. A part's `binds` is `binds_common` merged with its row's `binds`. A reader
  follows `parts_table.file` and MUST check `parts_table.sha256` before any use of the table, including location
  lookups. A reader MUST accept both catalogue forms, including for retired-segment relocation (§6.1).
- the source memo is OPTIONAL. It MAY be compacted (latest entry per key) or dropped. It is never needed for correctness, only
  for intake speed.

The CO.RA.PAN prototype still writes JSON catalogues. Its parts are large (79,472 parts for 110 M rows), so the overhead is
small there: release 12-07 has 31.4 MB of catalogues and a 36.9 MB memo against 1,355 MB of segments (about 5 %), and the
release binding itself is 104 KB.

### 6.3 Withdrawal (legally required removal) versus retirement and exclusion (revision 3)

Three different things that MUST NOT be confused:

| | What it does | Physical bytes | Frozen releases |
|---|---|---|---|
| **Exclusion** | a new release does not bind the document (§7) | unchanged | unchanged, read fully |
| **Retirement** (§6.1) | moves a segment aside whose every part lives on elsewhere | moved to `retired/`, never deleted | read fully (parts resolved) |
| **Withdrawal** | removes documents physically from every available segment, under a recorded decision **and** its legal basis | affected segments rewritten without them (other parts keep ids and rows); old objects, including retired copies, moved to `quarantine/` | fail closed on reading the withdrawn parts, unless the reader declares a reduced reading |

- Withdrawal records `WITHDRAW` events: segment, documents, decision, basis, replacement segment.
- An implementation MUST NOT erase the quarantine itself. Erasure is a separate operator/legal decision. CO.PRE.PAN CPD-0017
  §6: an opt-out is a HOLD and is never deleted automatically.
- A withdrawal by selector (e.g. by outlet) is resolved to document ids **at decision time**, and the resolved list is what the
  event records.
- After a withdrawal an intake MUST refuse a withdrawn document, both from a new source and when a delta would carry it from a
  previous release. A delta MUST list it as removed.
- A declared reduced reading MUST expose exactly which parts are missing (`csd_withdrawn`: table, layer, document, part).
- Verification reports such a release as `WITHDRAWN_PARTS`, never as `PASS`.

### 6.4 Registry epochs and heads (revision 3)

- `registry_head = {epoch, lines, last_line_sha256}` (line hash without the newline). Every release records the head it was
  frozen on (§7).
- A registry MAY rotate. Epoch `k` is sealed by a last line `{"event": "SEAL", "epoch": k}`. Epoch `k + 1` opens with
  `{"event": "EPOCH_OPEN", "epoch": k + 1, "sealed_head": <head of epoch k including its SEAL line>}`, whose
  `previous_line_sha256` is `null`.
- (Revision 4, R4.10) The open epoch is `REGISTRY.jsonl`. A sealed epoch `k` is `provenance/registry/epoch-<kkkk>.jsonl` (`k` zero-padded to 4 digits), relative to the store root in a store and to `data/` in a package (§10). A reader orders epochs by the parsed `k` and accepts an unpadded name; a missing epoch, a gap or a duplicate `k` fails closed.
- A head is a state of the registry iff:
  - every epoch up to its own is an unbroken chain;
  - every opening names the true sealed head;
  - its line exists and hashes as recorded.
  A head recorded before a seal therefore stays checkable after it.
- Vectors: `registry_head` in `VECTORS.json`. An implementation that never rotates has epoch 0 only and MUST refuse any other
  epoch.

### 6.5 Working states and releases (text revision 3.3)

A store holds bindings of two kinds, recorded in `CSD_RELEASE.json` as `freeze_kind`:

- **`working_state`**: the binding of what production has delivered so far, carried forward intake by intake (in effect a
  delta over the previous working state; §12.2 describes the source form). A working state is **not a release**. It MUST NOT
  be cited as a release, packaged as a release, or handed to a consumer as a release. An internal qualification package of a
  working state is allowed: it keeps `freeze_kind = working_state`, and its RO-Crate states that it is not a release.
- **`release`**: a binding frozen under a recorded release decision. The decision is in `readings.release_decision` as
  `{id, by, at}`, and an implementation MUST refuse to freeze a release without it. A release binds **exactly its members**:
  no part of a non-member, no part of a withdrawn document (§6.3).

A working-state chain continues under the corpus specification of the state it continues. A continuation under another
specification MUST be refused unless the change is declared: `spec_change = {from_spec_sha256: <the previous state's
corpus_spec.sha256>, reason}`, recorded in the new state's readings or provenance. A new layer version or new layer metadata
is such a change. The check runs before any part is written.

"Qualified" is **not** a third kind. It is evidence keyed on a part's content digest (fixity, equivalence; §9.2), held per copy.

A release frozen **from a working state**:
- MUST name that state as `previous_release`, and as `from_state` in its source provenance, so the binding is traceable;
- MUST bind only parts the working state binds, for the members the decision names;
- MUST NOT read any source or add any part. The freeze writes only the release directory and its `RELEASE` event (§7), and an
  implementation MUST refuse a freeze that would do more (e.g. if the store's catalogue changes during the freeze).

Release-wide content of the working state describes the corpus at that cut: decisions, exclusions, outlets, and the
corpus-scoped tables of the revision-4 proposal (§14, point 6). A release frozen from the state carries that content as it is.
Readers MUST NOT expect it to be filtered to the members. `readings.release_decision` is the binding record of the decision;
a top-level copy of its id is allowed for convenience.

Release-wide values (policy, registry and review states, gate summaries, the decision) are readings of the release (§7). They
are never columns of per-document parts and never part of a content digest (§3.2), so a change of one of them does not change
an unchanged document's parts.

A reader MUST refuse a binding whose `freeze_kind` is not `release` unless the caller opts in explicitly (e.g.
`allow_working_state`). An unknown `freeze_kind` is refused. A release frozen directly from a source (no working state), as
before revision 3.3, stays valid.

## 7. Release

`releases/<release_id>/`:

- `CSD_RELEASE.json`: format (`crosscorpus-scientific-dataset/v1`; other values as for `STORE.json`, §6), corpus, release id, `freeze_kind`, previous release, corpus specification name and SHA-256,
  source provenance, documents, per table (kind, base, anchor, columns, layers, serialisation profile, key order, line ending,
  schema constant, the source content SHA-256 of release-wide tables), per layer (versions, status, inputs, scope), the
  binding files with their SHA-256, segment and intake statistics, and timings.
- `SEGMENTS.parquet`: `table, layer, segment, mode (ALL|PARTIAL), parts, rows, layer_version, status`. `ALL`: the release binds
  every part of the segment. A segment MAY appear in several rows (one per bound layer version). Readers deduplicate by
  segment id before reading files (text 3.3).
- `PARTS.parquet`: `table, layer, segment, document_id, part_id`. Listed only for `PARTIAL` segments.
- `DOCUMENTS.parquet`: `document_id, doc_order, cluster`. Membership and the source order.

(Revision 3) The release directory also holds `CORPUS_SPEC.json` (the normalised specification) and `TYPES.json` (the logical
types of the **bound columns only**: `{table: {column: type}}`). `CSD_RELEASE.json` MUST carry:

| Field | Definition |
|---|---|
| `contract_revision` | (form fixed in revision 3.2) the integer revision the release was written for: `3`, or `4` for a state that uses a verdict-changing rule of §15 (a `references` declaration); text revisions 3.x and 4.x do not change it. A reader MUST refuse an unknown revision, in every read path (view, verification, read qualification) |
| `corpus_spec.sha256` | SHA-256 of the canonical JSON (§3.1) of the specification (existing field); `corpus_spec_file_sha256`: of the file bytes |
| `types_sha256` | SHA-256 of the canonical JSON of the bound types (independent of the file's formatting); `types_file_sha256`: of the file bytes |
| `membership_sha256` | SHA-256 of the canonical JSON of the list of document ids in reading order (`DOCUMENTS.doc_order`) |
| `registry_head` | `{epoch, lines, last_line_sha256}` of the registry when the release was frozen (§6.4) |
| `readings` | the release's frozen readings (e.g. human-review states, gate classification), as `{name: identity}`; MAY be empty |

(Text 3.3, named after CO.PRE.PAN's cross-check of a CO.RA.PAN v1 store.) The manifest keys a reader may rely on; other keys
are informative:

| Key | Definition |
|---|---|
| `binding` | `{SEGMENTS: {file, rows, sha256}, PARTS: {…}, DOCUMENTS: {…}}`: the three binding files of the release directory, each with its row count and file SHA-256. Further binding files MAY be named in the same form; from revision 4 `GROUPS` is a named entry (§15, R4.2). Before reading any binding file, a reader MUST check its SHA-256 and row count. It MUST check every entry, MUST refuse a release with an entry it does not know, and MUST refuse a v1 release without `binding` |
| `tables` | `{table: {kind, base, anchor, columns, layers, …}}`. A table's document column is the `doc_column` of that table in the release's `CORPUS_SPEC.json` (§11). The manifest MAY repeat it as `tables[t].doc_column`; if it does, both MUST be equal |
| `layers` | `{layer: {versions, admission_status, inputs, scope, …}}`. `versions` is the sorted list of the binding (payload) versions bound in the release. `status` MAY repeat `admission_status`. The §3.5 metadata is optional |
| `freeze_kind`, `release_id`, `corpus`, `previous_release` | as named above |
| `holding` | (text 4.2) optional. The holding every member of the release belongs to: `PRODUCTION`, `HISTORIC` or `PRESS`. A writer MUST NOT state it when members belong to more than one holding. A reader MUST NOT infer the holding from a path or a release id. Absent: nothing is stated. A reader MAY read a value only for a release the corpus names as frozen before the key existed; for any other it MUST NOT assume a single holding |

A reader MAY accept, for stores of its own corpus frozen before these names were fixed (2026-12-15), the earlier forms:
`binding_files {"<NAME>.parquet": sha256}` (CO.PRE.PAN) and `layers[l].version` (CO.RA.PAN). A v1 writer writes only the
named forms.

Releases frozen before revision 3 lack these fields. A reader treats them as pre-revision-3 and pins them by release id, the
SHA-256 of `CSD_RELEASE.json` and the expected layer versions.

A release is registered by a `RELEASE` event that carries `release_id` and the manifest's SHA-256 as `csd_manifest_sha256`
(field names fixed in revision 3.1, in store and package registries alike). A release id MUST NOT be frozen twice in one
store. **Exclusion** of a document is a new release whose binding omits it. Nothing is deleted, and earlier releases still
read it. For a legally required removal see withdrawal, §6.3.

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

(Revision 3) **Document-first reading:** per table, a table macro `<T>_for_documents(doc_ids VARCHAR[])` returns exactly the
rows of `T` for the listed documents, with the same columns. The document filter is applied inside every layer's subselect,
before the anchor join. It is additive: the views stay as they are. Reader vector: `reader` in `VECTORS.json`.

**Byte equivalence** (the qualification criterion): serialising each consumer table's rows with the table's recorded
serialisation profile, key order and line ending MUST reproduce the source's content SHA-256. For a per-document table this
holds per document; for a subset release it holds against the member documents' source lines in source order.

### 9.2 Verification is separated and incremental (revision 3)

These results are kept apart; none stands in for another:
- **release**: the manifest is the one the registry recorded; binding files, spec, types and membership digests hold; the head
  is a registry state. A failure here stops the run before any binding file is parsed.
- **registry**: unbroken chain.
- **referential**: every named segment is catalogued; every listed part is in its segment; a segment that is not available
  is either retired or withdrawn by a recorded event (otherwise it is MISSING); retired parts resolve.
- **fixity**: copy-bound object integrity.
- **content equivalence**: evidence that a part's rows equal a source, keyed on the content digest. It is reported as coverage
  and never inferred from fixity.

Fixity evidence lives in `EVIDENCE.jsonl` and is bound to `COPY_ID`. It is reused while it is younger than a corpus-set
maximum age. A deterministic rotation re-hashes `1/B` of the objects on every run regardless (bucket = first 8 hex digits of the
address mod `B`), so every object is re-hashed at least once every `B` runs.

Negative evidence is recorded and never counts as fresh. An interrupted run keeps the evidence it appended. The evidence
of another copy never counts.

## 9.3 Physical minimisation of packages that leave the store (revision 3)

A package for anyone other than the store itself MUST be **minimised**: a segment the release binds only partially, or a
retired one, is materialised as a new segment that holds exactly the bound parts' rows (same part ids and rows, new address).
A manifest filter is no protection when a transferred segment physically holds documents that were not released. The package's
`CSD_RELEASE.json` records `package_derivation` (`MINIMISED`, the SHA-256 of the release's own manifest, the segment map).
The release's own manifest and binding are kept under `provenance/`. A reader pins a minimised package by
`package_derivation.from_release_manifest_sha256`.

## 10. Archive package profile

A release is archived as a **BagIt 1.0** bag with an **RO-Crate 1.1** `data/ro-crate-metadata.json`.

(Revision 3.2, normative for both corpora) **`data/` is a full store (§6) holding exactly one release.** The unchanged store
verifier (§9.2) and store reader therefore run on it:
- `data/STORE.json` and `data/TYPES.json` (the type registry: the release's bound types);
- the release files under `data/releases/<id>/`: `CSD_RELEASE.json`, `SEGMENTS.parquet`, `PARTS.parquet`,
  `DOCUMENTS.parquet`, `CORPUS_SPEC.json`, `TYPES.json`;
- the packaged segments `data/objects/…` with their catalogues `data/segments/<sha256>.json`;
- `data/REGISTRY.jsonl`: the package store's own chain, starting with `previous_line_sha256` null. It has one `SEGMENT`
  (or `DERIVED_SEGMENT`, §9.3) event per packaged segment, optionally `TYPES` events, and ends with the `RELEASE` event whose
  `csd_manifest_sha256` is the SHA-256 of `data/releases/<id>/CSD_RELEASE.json`;
- the package's `CSD_RELEASE.json` is derived from the release's own manifest:
  - its `registry_head` is the package chain's head before the `RELEASE` event;
  - its binding names the packaged segments;
  - `package_derivation` records `kind` (`PACKAGED`, `MINIMISED` or `SUBSET`), `from_release_manifest_sha256` and
    `source_registry_head`. Further fields (e.g. a segment map, counts) MAY follow; a reader ignores fields it does not know.
  - `PACKAGED` and `MINIMISED` carry the release's whole content: every member and every bound table. Every field other
    than the binding, `registry_head` and `package_derivation` is the release's, including `membership_sha256` and
    `types_sha256`, and the store verifier checks them against the package. Minimisation (§9.3) changes where rows lie,
    never which rows are released.
  - `SUBSET` (revision 3.2) is a selection of the release: fewer members, or tables left out (e.g. corpus-scoped tables,
    which a package carries only on request). It is physically minimised as well. Its `membership_sha256`,
    `types_sha256` and bound types describe the package. The release's values stay in `provenance/CSD_RELEASE.json`,
    which `from_release_manifest_sha256` pins. `package_derivation.selection` records the members kept (count), the
    tables left out and the decision that chose them. A reader that asks for the release MUST NOT accept a `SUBSET`
    package as the release;
- provenance:
  - the release's own `CSD_RELEASE.json` and binding files under `data/provenance/`;
  - the source store's registry prefix up to `source_registry_head` in `data/provenance/registry/epoch-<kkkk>.jsonl` (`k`
    zero-padded to 4 digits, e.g. `epoch-0000.jsonl`; text 3.3), one file per epoch up to the head's, verified against that
    head when the package is built. Readers order the files by the parsed `k`, never by name, and also accept the unpadded
    names of packages built before 3.3. A pre-revision-3 release carries the
    whole chain at packaging time;
- beside the store files: `data/views.sql` (root placeholder `${PACKAGE}` = the `data/` directory), `data/CORPUS_SPEC.json`
  (a copy of the release's), `data/contract/CONTRACT.md` and `data/contract/VECTORS.json`;
- copy state (`COPY_ID`, `EVIDENCE.jsonl`, §6) MUST NOT be part of the payload. A bag copied elsewhere would otherwise claim
  the original copy's identity, and verifying would change the bag. A verifier of a package keeps its copy state and evidence
  outside the bag.
A package MUST be refused when its `CORPUS_SPEC.json` is not the specification the release names (`corpus_spec.sha256`). A
package that leaves the store is minimised (§9.3). The tag files are `manifest-sha256.txt`, `tagmanifest-sha256.txt` and `bag-info.txt` (with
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
 "references": [{"table": "...", "layer": "...", "column": "...", "path": ["..."], "rule": "recompute|null|remove_row"}],
 "documents_table": "documents", "cluster": ["<documents column>", ...], "cluster_null": "unknown",
 "size": "<documents column>|null",
 "size_per_segment": 0, "compact_tables": ["..."], "meta": ["..."]}
```

(Revision 4) `kind` may also be `corpus_scoped` with a `group_column` (§15, R4.1). `references` is optional; it declares every column holding a document id of the corpus and the rule that applies when that document is withdrawn (§15, R4.5). Adding or changing a `references` declaration is a specification change in the sense of §5.

(Revision 3.1, made explicit after CO.PRE.PAN's reproduction of the reader vector) Two defaults the reader vector relies on:
- every column of a table that is neither listed in a stand-off layer nor matched by a `layer_patterns` entry belongs to the
  table's **base layer**;
- a layer without `status` has status **`PRODUCTION`**.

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

`conformance/VECTORS.json` (`revision` = the contract revision) holds the identity vectors: canonical JSON, content digests,
bound ids, including Unicode, floats, nested values and nulls. From revision 3 it also holds catalogue entries (valid and
refused), `membership_sha256`, `types_sha256`, registry heads across a seal (valid and refused), and a reader vector (source
rows and the expected `T_for_documents` results). An independent implementation MUST reproduce every vector. (Text 4.1) `conformance/VECTORS_TEXT_4_1.json` holds the vectors of §4 points 6 and 7. (Revision 4) `conformance/VECTORS_REV4.json` holds the data vectors of §15: the eight reference cases (R4.5), the nine groups cases and the binding order case (R4.2, R4.9), the relation-target cases (R4.4), the reader cases (unknown revision, references undeclared), the copy cases (R4.8) and the epoch cases (R4.10). The prototype's test
`tests/test_scientific_dataset_prototype_v1.py` checks the vectors and the behaviour (§4, §7, §8, §9) on a synthetic corpus.

## 14. Open points (for adoption)

1. **Closed in revision 3** (agreed by CO.PRE.PAN). Re-binding without a content change stores the rows again under the new
   bound id. Measured: 112 parts (≈ 1.2 KB) over six CO.RA.PAN releases; worst case, a corpus-wide CD re-binding, 4.7 MB
   (0.5 % of a release). No physical alias. Content identity is carried by `content_digest` in the catalogue (§5), and content
   evidence keys on it (§9.2).
2. Compaction and retirement are specified (§6.1, revisions 1–2): retirement only by recorded decision, never automatic.
   Open per corpus: the retention period of retired segments, which each corpus states in its own retention rules.
   Withdrawal is specified separately (§6.3).
3. **Closed in revision 3**: registry heads and epochs (§6.4). Open: the external anchor of the head (e.g. recorded in the
   corpus's release register). For CO.PRE.PAN, `registry_head` in its closed `crosscorpus-release/v1` manifest needs a release
   contract revision that its operator adopts.
4. LinguRep / Text+ and DSpace SAF profile details are operator questions.
5. A shared library (pinned, vendored) versus two implementations of this text. CO.PRE.PAN prefers model (b): contract plus
   vectors, vendored verbatim; a library only later.
6. **Closed in revision 4** (§15, R4.1, R4.2, R4.5). (Proposed by CO.PRE.PAN, reply to handover 4) `corpus_scoped` tables with a `group_column` (run-level ledger decisions,
   exclusions, outlets; `GROUPS.parquet`). CO.RA.PAN needs none today. Proposal: an OPTIONAL table kind in revision 4, specified
   by CO.PRE.PAN with vectors. A reader that does not know the kind MUST refuse the release, not skip the table.
   CO.PRE.PAN's text proposal and vectors (2026-12-14, their commit b18a4cb) cover points 6 and 7. They define
   `GROUPS.parquet`, `groups_sha256`, `document_reference_columns`, and withdrawal for group rows that name a withdrawn
   document. Open for revision 4: the withdrawal rule for such rows must be declared in the corpus specification before
   any withdrawal, so that verification can check it. A row whose content derives from the withdrawn document is dropped
   or recomputed; nulling the reference is not enough.
7. **Deferred** (R4.3, point 9). (Proposed by CO.PRE.PAN) A table-level delta for release-wide tables, e.g. text-reuse relations of existing documents that
   change when new texts arrive. Proposal: revision 4, as a `release_wide` table bound per group (its own parts), so a delta
   replaces only the changed groups.
8. Licence, distribution target and access level of external packages: operator decisions in each corpus. Until they are
   made, no package leaves either store (CO.PRE.PAN: none until decided).
9. **R4.3, table-level deltas (a binding by reference), is deferred on both sides.** The binding of a complete state is O(members);
   CO.RA.PAN measures a full binding validation at 0.29 s for 100,592 parts, so the cost is not yet a problem. Condition for a
   return: retirement must keep a referenced binding readable, or the reference is refused. Nothing in §15 depends on it.
10. **R4.5 point 1 stays open as a legal question**: identifiers that are not document ids of the corpus (fetch ids, work ids,
    addresses in `decisions` and `documents.provenance`) can still point to a withdrawn text. CO.RA.PAN's `document_id` is the
    recording id, so the point does not split for it; its audit of a 3,593-member release found no column naming another member.

## 15. Revision 4 rules

Written 2026-12-15 from CO.PRE.PAN's proposal and CO.RA.PAN's review. The numbering R4.n is the point list agreed by both sessions.

### 15.1 `corpus_scoped` tables (R4.1)

A table of kind `corpus_scoped` holds facts about the corpus state, not about one member document. Its parts are keyed by a
**group key** (the value of `group_column`, e.g. an acquisition run or an outlet), which sits in the document slot of a part. A group
is bound like a document's part; the rules of §8 apply with "group" for "document". A group key is never a member, and a group part
never carries a document pin or an `on:` reading. A reader exposes the table without document order and without the
`_for_documents` macro. A delta (§6) may carry, restate or drop a group. A dropped group is not "withdrawn": withdrawal (§6.3)
concerns documents.

### 15.2 The `GROUPS` binding entry (R4.2)

(a) **Digest.** The binding entry `GROUPS {file, rows, sha256}` lists `(table, group_key)`. It is checked like `SEGMENTS`, `PARTS` and
`DOCUMENTS` before any read: SHA-256 and row count. `(table, group_key)` is unique; a duplicate is refused. A manifest whose `groups`
(rows per `corpus_scoped` table) names a table without `GROUPS`, or the reverse, is refused, as is a `GROUPS` entry whose rows per
table differ from `groups`. The entry is mandatory when a `corpus_scoped` table is bound.

(b) **Order.** The rows are ordered by `(table, group_key)` in code-point order, so that the digest does not depend on the order of
delivery. A reader refuses unordered rows only in a state of revision 4 or later: states of revision 3 with unordered rows stay readable.

(c) **Every read path.** The rules of (a) and (b), and that every bound group of a `corpus_scoped` table is listed, hold in every
regular read path: view/connect, verification and read qualification. A reader that refuses in one path and passes in another is
non-conformant. Vectors: `groups_cases`.

### 15.3 Relations to members (R4.4)

A `release_wide` table whose layer has `scope: "release"` (text reuse) is a function of the **membership** of the state. A row may name
another member (`target_document_id`). A state restates a subject's part whenever the membership changes a pair of that subject. Every
target named by a bound row is a member of the same state; otherwise verification fails (`RELATION_TARGET_NOT_MEMBER`). A target that
is a withdrawn document is the case of §15.4, not counted twice.

### 15.4 References to withdrawn documents (R4.5)

After a withdrawal of document A (§6.3), a later state may still bind B's part whose row names A. A logical filter in a reader does not
help: an archive package carries B's bytes to the outside.

(a) **Declaration.** The corpus specification declares every column (and JSON path) that holds a document id of the corpus
(`references`, §11), with a rule per reference, declared before any withdrawal: `recompute` (the producer restates the referring part
without the withdrawn document), `null` (the value becomes null and the row stays) or `remove_row` (the row is dropped). Any other
value refuses the specification.

(b) **Machine check.** A state or a package passes only if no bound row names a withdrawn document in a declared column or path.
Verification reports the findings per column (`WITHDRAWN_REFERENCES`, never `PASS`), and a reader refuses such a state unless the
caller declares a reduced reading. A declared reduced reading may apply `null` and `remove_row` logically in views; it is named in the
reader call and recorded in its result. A package or an archive is never built from such a state.

(c) **Undeclared.** A state without a `references` declaration is not checked; its result says "references undeclared" and never
claims a pass on references.

(d) **Withdrawal itself** stays as in §6.3. The next state of the producer applies the rules; a frozen state from before the withdrawal
keeps failing closed. Vectors: `reference_cases`.

### 15.5 Read qualification (R4.7)

Before a scientific read, a reader qualifies the state on its copy from the copy-bound evidence alone, without opening a segment or
hashing a payload, as one of `QUALIFIED`, `STALE`, `UNVERIFIED` or `FAILED`. Missing, stale or negative evidence means refusal,
unless the caller opts in explicitly; the opt-in is recorded in the reader's result. The carrier of the evidence is left to the
implementation. The contract does not fix the reader's default before activation; at activation the default is refusal.

### 15.6 Copy identity (R4.8)

`COPY_ID` names one physical copy. The copy state binds it to the identity of the file that holds it: the file system's volume and
file identity, or the resolved path where the file system gives no file identity. Size and mtime are not a copy identity. A copy whose
`COPY_ID` file no longer has the bound identity is **inherited**: no evidence under that id counts on it, and its read qualification
is `UNVERIFIED`. The next verification sets the inherited id aside (kept, not deleted), assigns a new `COPY_ID`, binds it, and
re-establishes fixity for every object from the bytes. A move that keeps the file identity keeps the copy. A copy without a binding is
bound by its next verification; a reader MUST expose the binding status (`BOUND`, `UNBOUND` or `INHERITED`) and MAY refuse `UNBOUND`
in a strict mode. The binding is copy state and never payload; where the copy state lies outside the store (a package's `data/`, §10)
it is kept in that outside evidence root. Limits: a copy taken before the store was bound cannot be told from its original; where the
resolved path stands in for a file identity, a restore to the same path cannot be detected. Vectors: `copy_cases`.

### 15.7 Canonical order of the binding files (R4.9)

The rows of `PARTS` are ordered by `(segment, table, layer, document_id)` and those of `SEGMENTS` by `(segment, layer_version,
status)`, in code-point order. The same binding then gives the same bytes whatever path produced it. A reader does not need to check
the order of these two files (the order of `GROUPS` is checked, §15.2).

### 15.8 Compatibility

A revision-3 reader reads a revision-4 state only if it records `3`. A state that declares `references` (or uses any other rule of
this section that changes a verdict) records `contract_revision: 4`; a revision-3 reader refuses a revision it does not know (§7), so
it never claims `PASS` for withdrawal semantics it does not know. A revision-4 reader of a revision-3 state checks nothing about
references and reports "references undeclared". A state binding `corpus_scoped` tables carries `GROUPS`, which a reader that does not
know the entry refuses (§7).
