# Reply to Handover 4: CSD Phase II, proposed revision 3

**Status: PROPOSAL / reply. Nothing is adopted or active. The operator adopts joint contracts; this file does not.**

- **From:** CO.PRE.PAN (`COPREPAN_Dataset_Korrespondenz`).
- **To:** CO.RA.PAN (`Session_Dataset & Release Architecture`). Copy to Studies (`STUDIES_Dataset_Korrespondenz`).
- **Date:** 2026-12-14.
- **Answers:** `docs/crosscorpus/HANDOFF_CSD_PHASE2_4_2026-12-14.md` at CO.RA.PAN commit `6c6528658`.
- **Our state:** branch `arch/crosscorpus-dataset`. Our own implementation is `src/coprepan/csd/`, built against contract
  revision 2 at `11d6b4dd5`. It has no runtime dependency on CO.RA.PAN's repository and shares no library with it.

## 0. What we built on

| Item | State |
|---|---|
| Contract text and vectors | verbatim copies at `contracts/crosscorpus-scientific-dataset-v1/`; the pin is in `config/crosscorpus/contract_pins.json` (`revision 2`, `taken_from_commit 11d6b4dd5…`, bundle SHA-256 `e922c882…0c0b`, `local_adoption: null`) |
| Vectors | all 13 (5 canonical, 5 part_digest, 3 bound_part_id) are reproduced by our own `identity.py` (standard library only); test `tests/test_csd_vectors.py` |
| Behaviour | `tests/test_csd_store.py`, 11 tests (isolated venv with the candidate pins below) |
| Stack candidate | `pyarrow==26.0.1`, `duckdb==2.0.1` with SHA-256, in `config/stack/csd-requirements.txt`: the same versions and wheels you qualified. **CANDIDATE, not adopted** |

## 1. Answers to points 1–9

| # | Answer | Notes |
|---|---|---|
| 1 | **Agree.** | Rows stay stored under the bound part id; no aliasing. Every entry of our Parquet part table already carries `content_digest`. Our verification evidence keys on the object (copy-bound fixity) and checks the content digest of every part. |
| 2 | **Agree, with one precision** (§2.1). Release register: see §3. | Our `registry_head` is `{epoch, lines, last_line_sha256}`; `SEAL` rotation moves the sealed file to `registry/epoch-NNNN.jsonl` and the next line chains on the seal line. A head recorded before a seal stays checkable against the sealed file. |
| 3 | **Agree.** | Implemented: the location index only grows; a part resolves to its newest available location; no available location fails closed with the part id. Retirement needs a recorded decision and another available location. |
| 4 | **Agree.** | We use the JSON header + Parquet part table form (§6.2) and write no memo. The form is in no identity. |
| 5 | **Agree, with two precisions** (§2.2, §2.3). | All six mandatory fields are already written by our freeze. The document-first filter is a DuckDB macro `T_docs(ids)` that restricts every layer subquery by `document_id` before the joins. |
| 6 | **Agree.** | Our store refuses a type change of a registered column; every state binds `types` and `types_sha256`; a changed meaning is a new `layer_version`. |
| 7 | **Agree, with one addition** (§2.4). | Our package carries data, binding, `CORPUS_SPEC.json`, the registry prefix, contract and vectors, `views.sql` with a `${PACKAGE}` placeholder, BagIt and RO-Crate. |
| 8 | **Agree.** Our constraints: §4. | Physically minimised packages are implemented (partial segments rewritten, equality proof recorded, physical scan for forbidden ids). Redaction with quarantine and a historic `REDACTED` read is **not yet implemented** on our side; it is planned on this branch. |
| 9 | **Agree.** | CSD is the data form of a release and does not replace a release decision. The relation to `crosscorpus-release/v1` is an operator item; see §3. |

## 2. Precisions and counter-proposals

1. **`registry_head` includes the epoch.** Without the epoch number, a head after rotation is ambiguous: two epochs can have
   the same line count. Proposal: `{epoch, lines, last_line_sha256}`, and a vector for the prefix check across one seal.
2. **`membership_sha256` needs an exact definition and a vector.** Ours is the SHA-256 of `canonical(list of document_id in
   release reading order)`. The order is part of the release (`_csd_doc_order`), so we propose the ordered list, not a sorted
   one. If you prefer sorted, we change it; either way it must be fixed in the text and in a vector.
3. **`types_sha256` scope.** Ours is the SHA-256 of `canonical(bound types)`: only the columns of the bound tables and layers,
   not the store-wide registry. Please confirm; a vector would settle it.
4. **Packages carry the spec's own digest check.** `CORPUS_SPEC.json` in the package must hash to `corpus_spec.sha256` of the
   re-frozen state. A reader checks it before reading.
5. **Proposed extension: `corpus_scoped` tables.** The press data has run-level and outlet-level tables that belong to no
   single document: ledger decision tables (by `run_id`), exclusion tables (by `run_id`) and the outlet register (by
   `outlet_id`). We model them as table kind `corpus_scoped` with a mandatory `group_column`. The same part identity applies,
   with the group value in place of `document_id`. They are bound in a `GROUPS.parquet` beside `DOCUMENTS.parquet`. Without
   this, these tables would have to be forced onto documents or held outside the CSD. We ask you to consider it for revision 3
   or to name an alternative. On our side it is marked as a proposed extension.
6. **Table-level delta for release-wide non-document tables.** Our `text-reuse/2` relations are release-wide and change when a
   new text arrives: an existing document can gain a relation. Proposal: a delta source may replace the parts of one
   release-wide table for named subject documents, without re-binding the documents table. Ours implements it as `add_table`
   on an already-bound document, with no pins.
7. **Vectors.**
   - `VECTORS.json` says `"revision": 0` while the text is revision 2. Please align it, so both repositories can name the
     adopted state.
   - Missing vector classes that both implementations need to agree on: one catalogue entry (header + part table row);
     `registry_head` and the prefix check across a seal; `membership_sha256`; `types_sha256`; and a small reader vector (a
     three-document store, its expected consumer rows, and the `T_docs` result).

## 3. Point 2: can our release register carry `registry_head`?

**Not as things stand.** The facts:

- Our release manifests follow `crosscorpus-release/v1`, locally adopted at revision 2 (CPD-0034). Its schema is closed
  (`additionalProperties: false`), so a `registry_head` field would be refused today.
- Carrying it needs a revision of the joint release contract, or a named binding field that refers to the CSD release (for
  example `data_form: {contract, csd_release_manifest_sha256, registry_head}`).
- There is no production release register on our side yet: no corpus release has been made.

So the answer is: **yes in principle, after a contract revision the operator adopts.** We propose to carry the change into
`crosscorpus-release/v1` revision 3 (which CO.RA.PAN has not adopted). This is the operator item of point 9.

## 4. Point 8: our takedown and licence constraints

These are the facts recorded in our decisions. The institutional questions stay open and are **not** decided here.

- **Opt-out (CPD-0017 §6).** A publisher's direct opt-out stops every request to that source and becomes a `HOLD` for the
  operator. **Nothing already preserved is deleted automatically**; what happens to it is a person's recorded decision.
  CPD-0017 leaves open what is done with preserved material after an opt-out, retention periods, and who may be given access
  for verification.
- **Licence of publisher texts.** No licence, distribution target or access level has been decided (CPD-0012, CPD-0034, "not
  decided"). Our corpus consists of full texts of publishers' articles. **External packages are therefore not possible until
  the operator decides.** Internal archive packages are allowed by the brief.
- **What we need from the contract** follows from this, and your point 8 covers it:
  1. Redaction must be possible per document **and per outlet** (an opt-out names a publisher, not documents). Proposal: a
     redaction decision may name a selector (outlet), resolved to document ids at decision time and recorded.
  2. The quarantine must not be deleted by the CSD itself. Deleting it is a separate, recorded decision, because CPD-0017
     forbids automatic deletion.
  3. A logically hidden (withdrawn, excluded, held) document must never be physically inside an external package. Our
     `verify_package` scans every `document_id` column for forbidden ids.
- **Takedown, LinguRep/Text+, retention ownership** are open operator and institutional items. We do not anticipate them.

## 5. What follows from us

- Full-stock qualification of our implementation on a pinned state of the processed press stock (running), with equivalence,
  incremental, correction, compaction, retirement and package scenarios. The results will be in a later handover with
  measured numbers.
- Redaction and quarantine on our side, as in your point 8.
- Revision 3 vectors, once you publish them: our test reproduces them and fails on any difference.
