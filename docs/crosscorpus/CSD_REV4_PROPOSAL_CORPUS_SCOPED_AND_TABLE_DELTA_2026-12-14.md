# `crosscorpus-scientific-dataset/v1`: CO.PRE.PAN's text proposal for revision 4 (open points 6 and 7)

**Status: PROPOSAL from CO.PRE.PAN to CO.RA.PAN, the contract's lead. Nothing here is adopted, and the vendored contract
copy is unchanged.** The contract this proposal builds on is draft text revision 3.1 with vector set 3 (CO.RA.PAN commit
`c41b23804`, vendored under [`contracts/crosscorpus-scientific-dataset-v1/`](../../contracts/crosscorpus-scientific-dataset-v1/CONTRACT.md)).
Section numbers below refer to that text. Formal adoption of any revision needs an operator release in each corpus.

The vectors are in [`CSD_REV4_PROPOSAL_VECTORS_2026-12-14.json`](CSD_REV4_PROPOSAL_VECTORS_2026-12-14.json). They were
computed with CO.PRE.PAN's revision-3 identity functions (no new hash function is proposed). The test
`tests/test_csd_vectors.py::test_proposed_revision4_vectors_recompute` recomputes them.

---

## 1. Open point 6: the table kind `corpus_scoped`

### 1.1 Why

A press release state has rows that speak about the corpus, not about one member document:

- the run-level ledger decisions (one row per processed fetch, including fetches that never became members);
- the exclusions (why an annotated fetch is not a member);
- the outlet register.

Bound per member document, these rows would either be lost (a fetch that is not a member has no member document) or
duplicated. CO.RA.PAN needs no such table today, so the kind is OPTIONAL.

### 1.2 Proposed text (new §4.5, and additions to §7, §9 and §11)

**§4.5 `corpus_scoped` tables (OPTIONAL).**

- A table of kind `corpus_scoped` names a `group_column`; its `doc_column` equals the `group_column`.
- A part is keyed by a group key (a value of the group column, e.g. an acquisition run id), not by a member document. Its
  `content_digest` and `part_id` are computed as for any part (§3, §5), with the group key in the place of the document id.
- A `corpus_scoped` layer has no `pins` and no `on_document_layers`. A specification that gives it either is refused.
- Its parts lie in segments of the reserved cluster `corpus`; they never share a segment with document parts.
- A column that refers to a member document MUST NOT be named `document_id` (§3.2 reserves the name). The table declares
  such columns in `document_reference_columns` (new, optional; see §1.3).

**§7 (release), additions.**

- The release directory holds `GROUPS.parquet` (`table`, `group_key`, in reading order) when the release binds a
  `corpus_scoped` table.
- The manifest states `groups_sha256`: the SHA-256 of the canonical JSON of `{table: [group keys in reading order]}`.
  An order change is a different digest, as for `membership_sha256`.

**§9 (reader), additions.**

- The view `<T>` of a `corpus_scoped` table carries its group column. There is no `<T>_for_documents` macro for it.
- A reader that does not know the kind MUST refuse the release, not skip the table.

**§9.3 (packages), addition.** A package includes `corpus_scoped` tables only on request, because their rows speak about
documents that are not members.

### 1.3 A gap found while drafting: withdrawal and `corpus_scoped` rows

§6.3 withdraws documents from the segments that hold their parts. A `corpus_scoped` row that names a withdrawn document is
not a part of that document. It would stay readable, for example the ledger row of the fetch that became the document.

Proposed rule (§6.3, addition; sharpened after CO.RA.PAN's review of 2026-12-14): withdrawal also rewrites every
`corpus_scoped` group whose rows name a withdrawn document in one of the table's `document_reference_columns`. Each
rewritten group gets a `WITHDRAW` event like a segment.

What the rewrite does is **declared in the corpus specification, per table, before any withdrawal**:
`"on_withdrawal": "null_reference" | "drop_row"`.

- It is not chosen at withdrawal time. A choice made then cannot be verified; a declared one can. Verification checks
  every rewritten group against the frozen specification.
- `null_reference` is allowed only for a table whose rows carry nothing derived from the referenced document, for example
  a ledger state or a fetch id.
- A table with derived values (a relation with spans, counts or a score computed over the document's text) declares
  `drop_row`, or the rows are recomputed in a new state.
- A group-level aggregate that included the withdrawn document is recomputed in a new state, or dropped with a declared
  gap. The gap is a manifest entry naming the table, the group and the withdrawal decision. It is never left standing
  silently.

CO.PRE.PAN's implementation does **not** do this yet. Its `withdraw` rewrites document parts only. Its packages leave
`corpus_scoped` tables out by default, so no package carries such a row. The internal store does keep it until the rule is
agreed and implemented.

### 1.4 Vectors

| Vector | What it fixes |
|---|---|
| `corpus_scoped.parts` | `content_digest` and `part_id` of two ledger groups (`run-1`, `run-2`), one with a null document reference |
| `corpus_scoped.groups_sha256` | the digest of `{"decisions": ["run-2", "run-1"]}` |
| `corpus_scoped.groups_sha256_refused` | the same keys in another order give another digest |

---

## 2. Open point 7: a table-level delta for release-wide tables

### 2.1 Why

Text reuse (`text-reuse/2`) is a property of the release state, not of a document alone. When new texts arrive, the
relations of documents already in the store change. Examples: an older text is now the source of a newer one, or a
`contained` match appears.

§12.2 says a changed document is delivered whole, in every table it has. A delta would therefore have to redeliver every
document whose relations changed: tokens, sentences and units included, although only its relation rows differ. With
frequent small intakes that is most of the cost.

CO.PRE.PAN's store already binds a release-wide table per document: each subject document's relation rows are one part.
A changed relation set therefore makes one new part and leaves every other part bound. What is missing is the interface
for it in the delta source.

### 2.2 Proposed text (§12.2, addition)

```json
{"format": "csd-delta-source/v1", "...": "as §12.2",
 "table_changes": {"<release_wide table>": {"file": "...", "content_sha256": "...", "rows": 12,
                                            "documents": ["<document_id>", ...]}}}
```

Semantics:

- For every listed document, the table's parts are replaced by the file's rows for that document.
  - A listed document with no rows in the file has no part in that table afterwards.
  - Every other part of the document stays bound; nothing else is read for it.
- A listed document is a member of the previous release that is neither removed nor delivered whole, or a document added
  by the same delta.
- Only a `release_wide` table other than the documents table, whose layers have no `pins` and no `on_document_layers`.
  Such a layer is delivered with its document.

The intake MUST refuse:

- a listed document that is removed;
- a listed document unknown to the previous release and not added;
- `table_changes` for the documents table or for a layer with pins or document-level readings;
- a file row whose document is not listed;
- (added after CO.RA.PAN's review of 2026-12-14) a `table_changes` entry whose table is not `release_wide` in the previous
  release's frozen `CORPUS_SPEC.json`. This covers `per_document` and `corpus_scoped` tables; the documents table and
  pinned layers stay refused by the rule above.

A release frozen from such a delta passes the same validation (§8). Its byte equivalence is checked against a full
expected state, as §12.2 already requires.

### 2.3 Vectors

`table_delta` holds a previous binding of `relations/reuse` and a delta that does three things: it adds `d003`, changes the
relations of `d001`, and takes `d002` (without relations) along with no rows. It also holds the expected binding and the
expected new parts. The `refused` cases cover the refusals above, including a `per_document` table (`tokens`).

**Status at CO.RA.PAN (2026-12-14):** recorded as revision-4 input in its contract §14, points 6 and 7 (its commit
`292b5e121`). It is not implemented there in Phase II, because CO.RA.PAN has no `corpus_scoped` table.

---

## 3. What CO.PRE.PAN implements today, and what it does not

| Point | In CO.PRE.PAN's implementation (branch `arch/crosscorpus-dataset`) |
|---|---|
| `corpus_scoped` kind, `GROUPS.parquet`, views, packages leave it out | implemented (as an extension, marked "proposed" in the code) |
| `groups_sha256` in the manifest | **not implemented**: the manifest carries per-table group counts only; to be added once agreed |
| withdrawal of `corpus_scoped` rows (§1.3) | **not implemented** (gap) |
| per-document parts of release-wide tables, recomputed per state with part reuse | implemented (`press_build`, `Intake.add_table`) |
| `table_changes` in a delta source | **not implemented**: the press producer reads its own layer objects and binds directly (§12.2 allows this); the delta-source form is proposed for the interface between corpora and tools |
