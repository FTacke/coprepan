# `crosscorpus-scientific-dataset/v1` — revision 4: CO.PRE.PAN's proposal text (2026-12-15)

**Status:** PROPOSAL. This is CO.PRE.PAN's text for the joint revision 4, written against the point list agreed with
CO.RA.PAN's Dataset session on 2026-12-15. That session had no draft and no numbering of its own and added points R4.2(b) and
R4.5(c). It is not part of the vendored bundle and does not change 3.3. The canonical home (CO.RA.PAN) takes, reworks or refuses
each point. **Nothing here is adopted.** Adoption is a joint act of both operators (CPD-0061, "Not decided here").

Implemented on CO.PRE.PAN's side as a candidate, outside the 3.3 specification digest:
- `withdrawal.reference_findings`;
- `verify_state(..., references=)` with the outcome `WITHDRAWN_REFERENCES`;
- `press.REFERENCES`;
- the handling of withdrawals in `press_incremental`;
- the vectors `docs/crosscorpus/csd_rev4_reference_vectors.json`, which `tests/test_csd_store.py::test_revision_4_candidate_reference_vectors` runs.

## R4.1 `corpus_scoped` tables

3.3 already carries `kind: corpus_scoped` and `group_column` in the manifest's `tables` (CO.PRE.PAN's `decisions`,
`exclusions` and `outlets` since Phase II), but its text names neither. Proposed text:

> A table of kind `corpus_scoped` holds facts about the corpus state, not about one member document. Its parts are keyed by a
> **group key** (the value of `group_column`, e.g. an acquisition run or an outlet). A group is bound like a document's part.
> Rules 1–5 of §8 apply with "group" for "document". A group key is never a member, and a group part never carries a document
> pin or an `on:` reading. A reader exposes the table without document order and without the `_for_documents` macro. A delta
> (§6) may carry, restate or drop a group. A group that is dropped is not "withdrawn": withdrawal (§6.3) concerns documents.

## R4.2 `GROUPS` binding entry and digest

(a) **Digest.** The fourth binding entry `GROUPS {file, rows, sha256}` lists `(table, group_key)`. It is checked like
`SEGMENTS`, `PARTS` and `DOCUMENTS` before any read: SHA-256 and row count. A manifest whose `groups` names a table without
`GROUPS`, or the reverse, is refused. CO.PRE.PAN already writes and checks it (3.3 allows further binding entries). Revision 4
makes it mandatory when a `corpus_scoped` table is bound.

(b) **Order.** The rows are ordered by `(table, group_key)` in code-point order, so that the digest does not depend on the
order of delivery. CO.PRE.PAN's incremental writer does this; the Phase II writer kept the order of delivery.

## R4.3 Table-level deltas

Measured in Phase III: each intake restates only the changed relation subjects and groups. The **binding** of a complete state,
however, is O(members): `DOCUMENTS` lists every member, and `PARTS` lists every part of a `PARTIAL` segment. Proposed for
discussion, not yet implemented:

> A manifest may bind a table by reference: `binding_carried: {table: {from_state, from_manifest_sha256}}` means that
> the table's binding is the named earlier state's binding for that table. That state must be in the same store and lie on this
> state's `previous_release` chain, and the reader resolves it with the same checks. A table bound by reference counts as
> unchanged.

Open: whether readers and packages must then follow chains (cost against bytes), and how retirement keeps the referenced binding
readable. **CO.PRE.PAN does not ask for this point now.** The measured binding cost is in the Phase III report; R4.3 can wait
for a corpus where that cost matters.

## R4.4 Corpus-wide text-reuse relations

> A `release_wide` table whose layer has `scope: "release"` (text reuse) is a function of the **membership** of the state. A row
> may name another member (`target_document_id`). A state restates a subject's part whenever the membership changes a pair of
> that subject. Every target named by a bound row is a member of the same state; `target_in_state` is then always true and
> remains only as a check.

CO.PRE.PAN's incremental intake restates exactly the subjects whose pairs changed (Phase III report §3).

## R4.5 References to withdrawn documents (declared semantics)

**The case.** After a withdrawal of document A (§6.3), a later state still binds B's relation part, whose row names A in
`target_document_id`. 3.3 verifies such a state `PASS`. Measured: `test_a_reference_to_a_withdrawn_document_is_found`, vector
`ref-stale-relation`. A logical filter in a reader does not help: an archive package carries B's bytes to the outside.

(a) **Declaration.** The corpus specification declares every column that holds a document id of the corpus:

```json
"references": [
  {"table": "relations",  "layer": "reuse",     "column": "target_document_id",                 "rule": "recompute"},
  {"table": "exclusions", "layer": "exclusion", "column": "document_version_id",                "rule": "null"},
  {"table": "exclusions", "layer": "exclusion", "column": "detail", "path": ["newer"],          "rule": "null"}
]
```

(b) **Rules**, declared before any withdrawal:
- `recompute`: the producer restates the referring part without the withdrawn document;
- `null`: the value becomes null and the row stays;
- `remove_row`: the row is dropped.

Any other value refuses the specification.

(c) **Machine check per reference column.** A state or a package passes only if no bound row names a withdrawn document in a
declared column or JSON path. `verify` reports the findings per column (`WITHDRAWN_REFERENCES`, never `PASS`), and the reader
refuses such a state unless the caller declares a reduced reading. A package (§10) is never built from such a state.

(d) **Withdrawal itself** stays as in 3.3 (rewrite, quarantine, `WITHDRAW` event). The next state of the producer applies the
rules. A frozen state from before the withdrawal keeps failing closed.

**Open (needs both sides):**
1. Identifiers that are not document ids of the corpus can still point to the withdrawn text: fetch ids, work ids and addresses
   in press `decisions` and `documents.provenance`; CO.RA.PAN's recording ids. Does a withdrawal reach them? This is a legal
   question as much as a technical one.
2. Should a declared reduced reading apply `null` and `remove_row` logically in views?
3. Can a specification gain a `references` declaration without a declared specification change (§5)? CO.PRE.PAN proposes not:
   it is a change.

## R4.6 Conformance vectors

Proposed vectors for the canonical home's `VECTORS.json`:
- the eight reference cases of `csd_rev4_reference_vectors.json`;
- for R4.2:
  - `groups-digest-mismatch` (refuse);
  - `groups-entry-missing-while-groups-declared` (refuse);
  - `groups-unordered` (refuse, R4.2(b));
  - `group-bound-but-not-listed` (refuse; 3.3 freeze already does this);
- for R4.4:
  - `relation-target-not-member` (refuse).

## Reader compatibility

- A 3.3 reader of a revision-4 state: `GROUPS` is a known further entry and is checked. A `references` key in the specification
  is opaque to it. A 3.3 reader therefore reads a revision-4 state, but cannot see stale references. The revision must say that
  only a revision-4 reader may claim `PASS` for a state with declared references.
- A revision-4 reader of a 3.3 state: no declaration exists, so nothing is checked. It reports "references undeclared", not
  `PASS` on references.
