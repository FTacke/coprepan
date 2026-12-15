# CPD-0061 — `crosscorpus-scientific-dataset/v1` text revision 3.3 and the CSD stack taken over locally

| Field | Value |
|---|---|
| Date | 2026-12-15 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Adoption state | **adopted jointly, not activated** (2026-12-15). Both operator records exist: this record and CO.RA.PAN's D209 (`ADOPTED_JOINTLY_NOT_ACTIVATED`, commit `987a87b75`). The pin status is `ADOPTED`. See "Status in four parts" and "Amendment: joint adoption" |
| What is active | the vendored bundle at CO.RA.PAN `6e1beef88e9983e0e0989fa933ed5ae5a4b6c48d` as the text this repository's CSD implementation (`src/coprepan/csd/`) follows, and the two library pins of `config/stack/csd-requirements.txt` as the CSD stack. **Not active:** any productive use. That covers a scheduled intake, the 15-minute rhythm, a migration, a release under the contract and any replacement of the native export. Every state built stays a `working_state` labelled as development |
| Decided by | the commissioned agent of the session of 2026-12-15 (CSD Phase III), under the operator's brief for that phase. The brief's §2 authorises the coordinated take-over of 3.3 and of the stack (PyArrow 26.0.1, DuckDB Python 2.0.1) **if the preflight confirms both unchanged**, with the take-over and the exact pins documented under the repository's rules. Subject to the operator's review. **It binds CO.PRE.PAN only** |
| Kind | architecture · cross-corpus contract · stack |
| Scope | the CSD implementation on branch `arch/crosscorpus-dataset` and its development states |
| Builds on / amends / supersedes | builds on CPD-0008, CPD-0047 (the release contract's local take-over, which this record mirrors), CPD-0049 (the NLP instrument whose output the CSD carries), CPD-0060 (the processing ledger the press intake reads); supersedes nothing |
| Does not change | the bundle (never edited here; the "Status: DRAFT" header line inside `CONTRACT.md` is pinned text and is corrected only by the next text revision); the release contract `crosscorpus-release/v1` and its pin; the native export and the native layer objects (kept in full; retention unchanged); every scientific rule, gate and threshold; Session D's processing (scope, schedule, ledger); anything in CO.RA.PAN |
| Run report | `docs/agent-runs/2026-12-15_coprepan-csd-phase3-scalable-operation.md` |
| Evidence | the preflight below; `tests/test_csd_vectors.py` and `tests/test_csd_store.py` against the pinned bundle; the Phase II run report `docs/agent-runs/2026-12-14_coprepan-csd-phase2-implementation-and-qualification.md` §3.1 (cross-checks against CO.RA.PAN's v1 store) |

Validation debt: the readers were qualified on development stores only (Phase II and Phase III). No state has been frozen as a release, there is no gate validation of the CSD build, and S8 is open. Listed in `docs/STATUS.md`.

## Adoption record (local)

| | |
|---|---|
| Contract | `crosscorpus-scientific-dataset/v1`, revision 3, text revision 3.3. It includes the §4.2 json-text correction, the §6.2 catalogue forms, the §5/§6/§7 format, `seq` and `row_start`, the §6.1 `compacted_from` and the §7 manifest keys with further binding entries |
| Taken from | CO.RA.PAN commit `6e1beef88e9983e0e0989fa933ed5ae5a4b6c48d` (branch `arch/scientific-dataset-release-2026-12-14`), read only through git |
| Files | `CONTRACT.md` blob `a46e4be8`, `conformance/VECTORS.json` blob `39b8d351` (vector set 3) |
| Bundle digest | `38a5128ee82f25812af5af344318eda418d6a8e3ca52dc35358554b093dce398` |
| Stack | `pyarrow==26.0.1 --hash=sha256:9379f0d1056cad6866c4697aec83a15830202ec7e0bd52f8bd508b316260fa61`, `duckdb==2.0.1 --hash=sha256:67a7dab509897ec1f1d46283783edb8fdc005f02fde6e263fb77a8a3bf7f1b85` (CPython 3.12, win_amd64); installed only into an environment of its own from a wheelhouse, never into the shared interpreter, and never a runtime dependency of the package |

## Status in four parts (Phase III closure, 2026-12-15)

The closure brief authorises the adoption of 3.3 and asks for it to be completed with CO.RA.PAN. Each side can only record
its own adoption. The four parts are therefore kept apart, in the wording agreed with CO.RA.PAN's Dataset session (message of
2026-12-15):

| Part | Status |
|---|---|
| (a) Local take-over | **done** on both sides. CO.PRE.PAN: this record (`src/coprepan/csd/`). CO.RA.PAN: `src/corapan_playground/scientific_dataset/` on its branch `arch/scientific-dataset-release-2026-12-14` |
| (b) Joint status | **ADOPTED** (2026-12-15): both operator records exist, this record and CO.RA.PAN's D209 (`docs/decisions/2026-12-15_D209_csd_contract_3_3_joint_adoption_and_stack.md`, commit `987a87b75`, status `ADOPTED_JOINTLY_NOT_ACTIVATED`). The joint status file is `docs/crosscorpus/CSD_V1_ADOPTION.json` at the canonical home, outside the bundle. Text, bundle digest and stack are the same on both sides. The pin status is `ADOPTED` |
| (c) Validation debt | **open on both sides.** CO.PRE.PAN: nothing frozen under the contract in production, no gate validation of the CSD build, S8 open. CO.RA.PAN: no release frozen under the contract in production; readers and release path qualified on development stores and shadow releases only (D209) |
| (d) Productive activation | **not activated** on either side; not authorised |

Reader compatibility with revision-4 withdrawal semantics: a reader of text 3.3 does not know the declared reference rules
(R4.5). It reports such a reference as undeclared and never gives a full PASS for it (vector `references-undeclared`;
`docs/crosscorpus/CSD_REVISION_4_PROPOSAL_2026-12-15.md` §R4.5). The legal reach of a withdrawal on fetch and work ids is not
decided here or in the proposal.

## Context

Phase II (2026-12-14/15) built CO.PRE.PAN's own implementation of the contract and cross-checked it against CO.RA.PAN's. Through six re-vendorings, the text moved to 3.3 at `6e1beef88`, and both writers and both readers implement it. Phase II left the take-over open because its brief excluded any adoption of shared contracts. The Phase III brief authorises the take-over, provided the preflight finds the text and the stack unchanged.

## Preflight (2026-12-15, measured)

- CO.RA.PAN, read only: no commit touches `contracts/crosscorpus-scientific-dataset-v1` after `6e1beef88`. The later commits on the branch, `7b06f25ec` and `8bbb7e278`, change run reports only.
- The vendored copy here: the blobs and the bundle digest above, unchanged since commit `6d747a0` of this branch.
- CO.RA.PAN's `pyproject.toml` extra `csd` on the same branch: `pyarrow==26.0.1`, `duckdb==2.0.1`. The pins here are the same versions with the same wheel hashes.
- No CO.PRE.PAN decision after CPD-0060 exists on `main` or on Session D's branch, and none conflicts.
- CO.RA.PAN's Dataset session confirmed the same state and records its local take-over the same way.

## Decision

1. CO.PRE.PAN works against text revision 3.3 at `38a5128e…3dce398`. The pin (`config/crosscorpus/contract_pins.json`) names this record as `local_adoption`. Its status was `DRAFT` until the joint adoption, and is `ADOPTED` since (amendment below).
2. The CSD stack is the two pins above. `config/stack/csd-requirements.txt` names this record; the pins are unchanged.
3. Only a `working_state`, labelled as development, may be frozen under it. A `release` stays refused until a release decision exists (contract §6.5). CO.PRE.PAN has none and none is authorised.
4. A later text revision (3.4 or 4) is a new decision, never a silent re-vendoring.

## Alternatives considered

- **Keep the bundle vendored without a take-over (Phase II state).** Rejected: the Phase III brief authorises the take-over, and leaving it open would keep a passing implementation without a record of what it follows.
- **Adopt jointly now.** Not possible: a joint adoption needs both sides' records and the operators' decision, and neither side's brief authorises it.

## Consequences

- The pin file and the stack file name CPD-0061. The tests are unchanged.
- No productive path changes.

## Amendment: joint adoption (Phase III closure, 2026-12-15)

The Phase III closure brief (§10) asks for the 3.3 adoption to be completed with CO.RA.PAN. CO.RA.PAN's operator authorised
the joint adoption in its own closure brief (§10). D209, its operator record, was pushed as commit
`987a87b757b02d68d7747b2ea53b2a1dc80f2607` on `arch/scientific-dataset-release-2026-12-14`. It was read here through git
only and cites this record as CO.PRE.PAN's. With both records in place:
- the pin's status becomes `ADOPTED` (`config/crosscorpus/contract_pins.json`), with `joint_adoption` naming both records;
- the bundle, its blobs and its digest are unchanged; the joint status lives outside the bundle;
- activation is not part of the adoption: (d) stays "not activated", and every state built stays a development
  `working_state`; a `release` stays refused until a release decision exists.

The alternative "adopt jointly now" above was not possible when this record was first written, because neither brief
authorised it then.

## Not decided here

- Revision 4: `corpus_scoped` tables, `GROUPS`, table-level deltas, corpus-wide relations and declared withdrawal semantics. It is being prepared jointly (`docs/crosscorpus/CSD_REVISION_4_PROPOSAL_2026-12-15.md`).
- Productive activation, the 15-minute rhythm, migration, any release, and the decommissioning of native artefacts (S8 open).
