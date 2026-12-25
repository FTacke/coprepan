# CPD-0071 — `crosscorpus-scientific-dataset/v1` text 4.1: `null` column types and structural columns

| Field | Value |
|---|---|
| Date | 2026-12-24 |
| Status | `ACTIVE` |
| Decided by | the operator, in the order of 2026-12-24 ("Research Readiness"): the direction of points 2a and 2b of CO.RA.PAN's proposal is confirmed and the joint adoption of the clarification is authorised, provided existing releases and scientific identities stay unchanged and no further normative change is needed |
| Kind | contract clarification, jointly adopted (CO.RA.PAN D220) |
| Builds on / amends | CPD-0062 (text 4.0), whose bundle becomes `previous_revisions[0]` |
| Does not change | contract revision 4, `VECTORS.json`, `VECTORS_REV4.json`, any release, package, digest, part id, verdict, scientific rule, layer or row |

## Context

On 2026-12-24 our verifier could not read a CO.RA.PAN package: its catalogues name the structural columns among a layer's columns, and a column without a registry entry was read like one registered `null`. Neither case was said in the contract. CO.RA.PAN, the canonical
home, wrote the clarification (`docs/crosscorpus/2026-12-24_PROPOSAL_csd_type_registration.md` there); CO.PRE.PAN checked it independently before taking it over.

## Decision

1. The bundle of CO.RA.PAN commit `6f45362a90e9ea03770c56c9a587fb74786ba059` is vendored **byte for byte** (four files, tree digest `3e3baa9a0098d573fbd7f32c202ed0920cee1d2d75b13b8fdad737dee3b00e99`): `CONTRACT.md` with section 4 points 6 and 7, and the new
   `conformance/VECTORS_TEXT_4_1.json`.
2. **`null`** means "no type observed yet", is no seventh type, is stored and read as `json`, and takes one of the six types before a value is written. A column that holds values under `null` is never typed otherwise than `json`.
3. **`part_id`, `document_id`, `row_ix`** are structural columns, no layer columns; a catalogue may name them; a reader removes them before a content digest. Any other column without an entry is an error.

## What changed in the implementation

* The verifier already applied point 3 (commit d64db1c). `Store.register_types` now refuses to type a `null` column otherwise than `json` when a segment of its table holds values of it. Our writer refuses a value under `null` while writing, so no stored data can be affected.
* `press_qualify` and `restate`, internal tools, still read a missing registry entry as JSON text. The intake registers every column, so no such column arises in our store; the verifier is the place that refuses it.

## Compatibility, checked

Both current release packages verify under the clarified rules without a change of any file (CO.PRE.PAN release 2 with our verifier; CO.RA.PAN's release with a copy of it, run by the CO.RA.PAN session). States keep the `contract_revision` they recorded. Packages built
before this date carry the 4.0 text under `data/contract` and remain valid.

## Alternatives considered

* **Keep the reading rules implicit:** rejected; two implementations had read the same catalogue differently.
* **Rewrite the values held under `null` with a concrete type, in a new release:** rejected; a clarification needs no new release, and both columns are uniform in the current one.
* **A looser type check in the verifier:** rejected; a missing registry entry stays an error.

## Not decided here

Whether CO.RA.PAN's writer switches to the registration step (it ships switched off there; its record says so).

## Addendum 2026-12-24: a column already written under `null` becomes `json` or `str`

A local restriction of this implementation's writer, agreed with the CO.PRE.PAN session on 2026-12-24 (not an operator decision). The contract text, the vendored bundle and the vectors are unchanged.

`Store.register_types` let a `null` column whose stored values were all `null` become `int`, `bool`, `float` or `list_str`. Segments written under `null` carry the column as text. A state that binds such a segment together with a later `int` segment returns the number as text (`"5"` instead of `5`), and both
verifiers pass. From now on, once a segment of the table carries the column, it can only become `json` or `str` (`str` only while no segment holds a value, as before). Before any segment carries it, every type stays allowed.

Effect to know about: a numeric (or boolean, or list) column that starts empty ends as `json`. Its values read back with their own type; its registry type no longer says which.

Beside this, a store of another implementation is refused for writing (`STORE_OF_OTHER_CORPUS`). Verification refuses a manifest `doc_column` that differs from the frozen specification, as reading already did. No release, digest or verdict of an existing state changes.
