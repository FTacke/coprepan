# CPD-0062 — `crosscorpus-scientific-dataset/v1` text revision 4.0 adopted jointly; CSD clean baseline

| Field | Value |
|---|---|
| Date | 2026-12-15 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Adoption state | **adopted jointly, not activated** (2026-12-15). Operator records: this record and CO.RA.PAN's D211. The pin status is `ADOPTED` |
| What is active | the vendored bundle at CO.RA.PAN `3c1c190a61b113c839be16e6c2bb7285cbbd2efd` (text 4.0) as the text the CSD implementation (`src/coprepan/csd/`) follows. **Not active:** any productive use (scheduled intake, migration, a release under the contract, replacement of the native export) |
| Decided by | the operator, in the brief of 2026-12-15 ("Die gemeinsame Adoption des CSD-Vertrags 4.0 wird hiermit ausdrücklich autorisiert"), executed by the commissioned agent. **Binds CO.PRE.PAN only**; CO.RA.PAN records its side in D211 |
| Kind | architecture · cross-corpus contract · release history |
| Builds on / amends / supersedes | builds on CPD-0061 (text 3.3, stack), whose pin entry becomes `previous_revisions[0]`; supersedes nothing |
| Does not change | the bundle (copied byte for byte, never edited); every scientific rule, gate and threshold; the native export and layers; Session D's processing |
| Run report | `docs/agent-runs/2026-12-15_coprepan-csd-phase3-closure.md` (addendum 3) |

## Context

CO.RA.PAN published the final text 4.0 bundle (D211). The operator's brief of 2026-12-15 authorises the joint adoption, the
integration of the binding rules into every regular reader, verification and qualification path (including R4.10), the
targeted conformance qualification, and informing CO.RA.PAN and Studies. The same day a cross-corpus decision, CSD Clean
Baseline & Storage Integration, was taken.

## Decision

Adopt text 4.0 unchanged as the bundle `7150c214…`, pin it (`ADOPTED`, 3.3 kept as `previous_revisions[0]`), integrate the
rules below, qualify, and record the clean baseline. Nothing is activated, merged, migrated or deleted.

## Alternatives considered

- **Declare `references` in the press spec now:** rejected for the existing development states (it changes the spec sha and
  needs a `spec_change`); it is done at the start of the clean baseline instead, where it costs nothing.
- **Keep `full-1` as a predecessor and migrate it:** excluded by the clean-baseline decision.
- **Leave R4.4/R4.5 to the seal alone:** rejected; a withdrawal leaves a referencing part's segment unchanged, so an old PASS seal would stay valid. The reader checks declared references itself.

## Adoption record

| | |
|---|---|
| Contract | `crosscorpus-scientific-dataset/v1`, text revision 4.0 (adds section 15: R4.1, R4.2, R4.4, R4.5, R4.7, R4.8, R4.9, R4.10) |
| Taken from | CO.RA.PAN commit `3c1c190a61b113c839be16e6c2bb7285cbbd2efd`, read only through git |
| Files | `CONTRACT.md` blob `b02dcde1`, `conformance/VECTORS.json` blob `39b8d351` (unchanged), `conformance/VECTORS_REV4.json` blob `16ebcdaa` |
| Bundle digest | `7150c214ebb0a3717ad2b19b9eeb51949b7c358ad48a177aca43aa986aed4f33` (our `release_contract.tree_digest`). The digest `cdf736a6…` of the earlier bundle is void |
| Previous | text 3.3, CO.RA.PAN `6e1beef88`, bundle `38a5128e…`, CPD-0061 / D209 |

## What is integrated in the reader, verification and qualification paths

- **Revision semantics.** A manifest records `contract_revision` 3, or 4 when the frozen spec declares `references` (§15.8). Revisions 2, 3, 4 are readable; any other (5) is refused in `check_release`, `verify`, `views.connect` and `check_seal`.
- **R4.2 / R4.9** groups: key uniqueness and the reader gate `release.groups_problems`; sorted group keys in the writer.
- **R4.4** relation targets: every bound row of a release-scope relation layer names a member (a withdrawn target is R4.5's finding, not counted twice). A finding fails the verification; no seal is written.
- **R4.5** declared references: the spec's `references` (`{table, layer, column, path?, rule}`, rule `recompute|null|remove_row`) is frozen with the state. Verify gives `WITHDRAWN_REFERENCES`; the reader (`views.view_sql`) checks the declaration itself, because a withdrawal moves only the withdrawn document's own segments and an old PASS seal stays valid. Without a reduced reading the reader refuses; with one it exposes `csd_references` and `csd_reference_findings`. A state without a declaration reports "references undeclared" and never claims a pass. `archive.package` refuses a state with reference findings.
- **R4.8** copy-bound evidence: unchanged (implemented since 3.3 work; vectors map to the existing copy-binding tests).
- **R4.10** sealed epochs at `provenance/registry/epoch-<kkkk>.jsonl`, ordered by the parsed k; unpadded names accepted; a missing epoch, a gap or a duplicate fails closed; the old `registry/` location is refused.

## Not decided here

Productive activation, migration, deletion of any stock, storage integration and cleanup (coordinated separately), and:

- **R4.3 stays deferred.**
- **R4.5 point 1** (the legal reach of a withdrawal over fetch and work ids) **stays open**. Nothing here decides it.

## Interpretation points reported to CO.RA.PAN (for the next text, not changes of their code)

1. **Package versus store epochs.** §10 puts the source registry prefix at `data/provenance/registry/epoch-<kkkk>.jsonl` in a package; R4.10 puts a store's own sealed epochs at the same relative path. Resolution here: a store whose `provenance/CSD_RELEASE.json` exists is a package payload and has no sealed epochs of its own (its chain is one open epoch).
2. **SUBSET packages and R4.4.** R4.4 is skipped for a package whose `package_derivation.kind` is `SUBSET`, because a selection may name left-out members. This is an interpretation, to be confirmed.

## CSD Clean Baseline & Storage Integration (cross-corpus decision of 2026-12-15)

- No lasting migration or preservation of earlier development releases. **`full-1` is a temporary development stock.**
- The new binding release history **starts without a predecessor release**.
- Scientific processing results (ledger, native stock) are kept in full.
- Storage integration and controlled cleanup are **coordinated separately**. This record deletes and migrates nothing.
- Consequence: `references` can be declared in the press spec at the start of the baseline without a `spec_change` or a broken incremental chain.

## Qualification (measured, this repository)

See the closing report, addendum 3: the cases of `VECTORS_REV4.json` run as tests (`tests/test_csd_store.py`, `tests/test_csd_vectors.py`); a read-only check of R4.4 on the three releases of the preserved `full-1` copy (29,633 documents, 2,552 relation rows, no finding; `check_release` clean; references undeclared; no verify was run on that copy).

## Validation debt

Unchanged in kind: no release frozen under the contract, no gate validation of the CSD build, S8 open, nothing activated.
