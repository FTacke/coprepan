# CO.PRE.PAN integration of `morph_post`: built, tested and merged, inactive — 2026-12-31

```text
run_started_at:      unknown
run_ended_at:        2026-12-31T11:33:08Z
```

The start was not read from a clock; the end is the clock reading taken when this report was written.

**Status: `PARTIAL`** — kind: implementation, prepared and not active. Built, tested, merged into `main` and pushed; **not** claimed: a
rehearsal of a write on real data, or anything about linguistic quality.

**Merge (coordinating session, 31.12.).** `feat/shared-linguistic-annotation` (`9fa4034`, with the rule it adds to `AGENTS.md`, confirmed
by the user) is in `main` as `38f5aa7`: merge gate GREEN, 1566 passed, 0 failed, 10 skipped. `feat/morph-post-writer` is in `main` as
`2937a5f`: merge gate GREEN, 989 passed, 0 failed, 1 skipped. The complexes branch is local and **not** merged; it gained one commit,
`8ee0872` (the punctuation flag named as derived from the form; Studies confirmed the definition; 26 passed).

`EXTERNAL_API_USAGE = NONE`

**Brief.** Order of the project lead of 31.12.2026: build and qualify what is still missing for productive integration of the shared
Linguistic Annotation on the CO.PRE.PAN side (LA-P2 in [MORPH_POST_LAYER.md](../nlp/MORPH_POST_LAYER.md)), with no activation, backfill or
release. Carried out by a sub-agent of the coordinating session.

**Repository state at start.** `9fa4034` (branch `feat/morph-post-writer`, own worktree). `main` moved to `82e9748` during the run with
canary evidence and arm/disarm commits only; none touches a file of this run.

## Changes

| Branch | Commit | Bundle | Content |
|---|---|---|---|
| `feat/morph-post-writer` | `cb2ba4d` | 1.0.0 (`d01cad98…`, pinned) | writer, intake wiring, release selection and freeze gate, backfill; every switch off |
| `feat/morph-post-writer` | `1e6ec14` | 1.0.0 | measured size and cost |
| `feat/morph-post-writer` | the commit of this report | 1.0.0 | this report |
| `feat/morph-post-complexes` (off `1e6ec14`, local) | `c8d641b`, `0d8aac1` | **1.1.0 candidate** (`77531a9e…`, CO.RA.PAN `fdadf52705`) | verbal complexes as a second layer, own switches all off, `PROVISIONAL`; its measured figures |

The candidate branch is not to be merged before the canonical home says the bundle is final. A first candidate named to this run
(`7fad5e49cf`) was discarded before anything was built on it.

No linguistic rule was written or changed here. No stored data, release, plan, authorisation or productive path was changed; the primary
checkout and the other worktrees were not touched (the CO.RA.PAN worktree `shared-la` was read, and its bundle copied).

**One departure from the wording of the order:** the layer of a new document is computed where the document enters the Corpus Supply
Database (`csd/press_incremental`), not in `nlp_annotation`: `token_id` exists only there. With the switch off the intake is the intake of
before (tested: same specification; no type, table or result key added).

**One assumption of the candidate layer:** the stored tokens carry no `is_punct`; the press states it as "every character is Unicode
punctuation". It agrees with all tokens of the bundle's reference parses.

## Measured

Read only, from the real store (head `w-20261230T231201`), one process at low priority; computed in memory, thrown away.

| | release `coprepan-csd-2026-12-26.001` | head |
|---|---|---|
| documents / tokens | 48,064 / 30,165,968 | 48,471 / 30,388,764 |
| `morph_post` rows | **852,627** (the documented figure) | 858,418 |
| `verbal_complexes` / members (candidate) | 2,906,916 / 3,334,607 | 2,927,753 / 3,358,509 |
| documents that could not be computed | 0 | 0 |

Time: `morph_post` alone 145 s plus 24 s to read the head, peak memory 2.0 GB; both layers over the release 720 s (memory not taken).
Sizes, from 2,000 documents written to a scratch store, **extrapolated**: `morph_post` about 12 MB objects and 16 MB catalogues; the
candidate's tables about 100 MB and 23 MB; bound parts from 633,095 to about 730,000, with both layers about 875,000. A backfill is
expected to take under 10 minutes (`morph_post`) or 15 to 20 minutes (both). Details: [MORPH_POST_LAYER.md](../nlp/MORPH_POST_LAYER.md)
section 8, and section 9 on the candidate branch.

## Checks

- Branch `feat/morph-post-writer`: `test_csd_linguistic_layers.py` 14 passed. Modules `shared_annotation`, `repository_contract`,
  `csd_restate`, `csd_store`, `csd_work_index`, `targeted_reprocessing`, `csd_cross_repository`, `csd_vectors`: first run 385 passed,
  3 failed (tests that replace `press.load_spec` by a function without arguments; repaired in the calling code), then
  `csd_linguistic_layers`, `csd_restate`, `csd_store`, `targeted_reprocessing` 135 passed. After the repair: `csd_ops_repairs`,
  `csd_cycle_escalation`, `csd_lasting`, `csd_nlp_accounting`, `csd_distribution`, `csd_retention`, `csd_backup_verify`,
  `csd_cross_repository`, `shared_annotation`, `repository_contract` 395 passed.
- Branch `feat/morph-post-complexes`: `csd_linguistic_layers`, `shared_annotation`, `repository_contract`, `release_contract`,
  `csd_restate`, `csd_store`, `csd_work_index`, `targeted_reprocessing`, `csd_cross_repository`, `csd_vectors`: 749 passed.
- LA-P2 acceptance on 100 documents: conformance of the bundle, resumption after an interruption, a second run writes nothing, token
  and NER rows the same by digest; the same for the candidate layer on its branch, with `morph_post` parts not rebound.

**Not run by the sub-agent:** the gate (`scripts/gate_v1.py`; the merge gate above was run afterwards) and `csd_preserve`,
`csd_backup_retention`, `csd_preservation_exclusion`, `csd_supplements` outside that gate. No write-mode backfill, freeze or
`verify --full` on real data or a copy of it; their times are estimates. The growth of the backup's verification register was not
measured. The Observatory export was read in the code, not run.

## Open

- **Timing:** activation is not needed before 04.01.2027: the layer is computed from stored tokens, so documents collected earlier are
  completed by the backfill. If new Q1 documents are to carry it from their first intake, LA-P3 and `introduce` have to come before.
- **Before LA-P4:** rehearse steps 4 to 6 of the runbook on a copy of the store and its work index.
- **Before LA-P5:** the release's data dictionary (supplements) needs the new columns; the draft `crosscorpus-release/v1` names no such
  table.
- **Operator:** LA-P3, LA-P4, LA-P5, each a recorded decision (CPD) with the component digests; for the complexes the review LA-1, the
  final bundle and then the change of the admission status.

## Working tree and gates

Worktree `worktrees/coprepan/la-p2` kept (the complexes branch is only local). Gates of the corpus untouched.

## Recommended next run

The rehearsal of the backfill on a copy of the store.

## Follow-up the same day: the form the Studies reader reads

Written after the merge into `main` (`2937a5f`); the sections above describe the state before it.

- **Fault of the merged form, found by a review of another session and reproduced:** Studies' reader (`62c0751`) refused a release
  carrying `morph_post` (`phs_morph_layer_version`). It reads a **stand-off layer of `tokens`** and the layers `morph_post` and
  `morph_post_documents`; the merged code made a table of its own and named the document layer `morph_post_document`. The CSD tests
  checked the writer against itself only. No state or release with that form exists (all switches off).
- **Repaired** on `fix/morph-post-standoff` (from `main`; `a9a07b0`): rows, values and content digests as before; a layer part also
  binds its token part; a release leaves the layer out as a stand-off layer (contract section 3.5). A test now states the manifest
  names Studies asks for. 798 targeted tests passed; Studies' `phs_check_morph_layer` PASS on a release built by this writer.
- **Complexes** (`feat/morph-post-complexes`, `eacda3f`): the same repair, and the names Studies and the radio use (layer `vc` over
  `verbal_complexes` and `verbal_complex_members`, `verbal_complex_documents`). The press specification now allows one layer in
  several tables only as the base layer of each. 805 targeted tests passed.
- **Test release for Studies** (scratch folder of the run, invented text, pinned parser): both Studies checks PASS. Its complexes
  state `ACCEPTED_WITH_LIMITATION` by a replacement in memory, because no release takes `PROVISIONAL`; the code is unchanged.
- **Seen in that text, for the reference sample LA-1** (rules of the bundle, not changed here): in *habían, antes de la reunión,
  presentado* the *de* of *antes de la reunión* is a member (particle) of the complex.
- **Merge:** `fix/morph-post-standoff` is merged into `main` after its merge gate; the complexes branch is not.
- **Open:** leaving a whole table out of a release (`morph_post_documents`, the complex tables) is not spelled out by contract section
  3.5, which names stand-off layers only.

## Follow-up: bundle 1.2.0 (final), on `feat/morph-post-complexes`

- **Bundle:** `crosscorpus-linguistic-annotation/1.2.0` (tree `1cfc38299b9219ddde95804e2e83ef0b1ebd91840dab4173b54a91fc3714e9b8`,
  instrument `ff2c02a0…`, complex component `00f7aa6e…`), copied byte for byte from CO.RA.PAN `425087aa9a`. CO.RA.PAN's `main` did
  not hold the commit (it is on `feat/verbal-complex-v3` and `integration/joint-version-2026-12-31`, with the same bundle tree). The
  candidate 1.1.0 is withdrawn and was never merged. Commit `5bb2f89`.
- **Status:** the complex layer is `ACCEPTED_WITH_LIMITATION` (before: `PROVISIONAL`). Basis: `INSTRUMENT.json` states the rules as
  `QUALIFIED: BAEA_EXPERT LA-1` for perfect, passive, *ir a*, *estar* + gerund (32 of 32) and *tener que, haber que, volver a,
  acabar de, empezar a, dejar de* (25 of 27); *seguir, llevar, venir* + gerund missed the criterion and are not applied. The status
  says admission, not release: all switches stay off. The release check refuses the layer where the pinned instrument does not say
  `QUALIFIED`.
- **No hard-coded version or digest** in code or tests (checked by search; the pin and the documentation name them). A successor
  arrives as a copy and a pin.
- **Measured**, read only, on the real stock (no canary running then; merge gates were): release `coprepan-csd-2026-12-26.001`
  2,919,710 complexes and 3,334,450 members in 48,064 documents, no failure, 608 s; the head's further 407 documents 20,923 and
  23,899. Sizes not measured again (section 9 of the layer document).
- **Checks:** 14 targeted test files, serially: 806 passed. Test release with invented text and the pinned parser, frozen from the
  intake state without any status substitution; `phs_check_morph_layer` 14 of 14 and `phs_check_complex_layer` 18 of 18 PASS and
  `vc_at_source` TRUE with Studies `main` `d738154` and with `shared-la` `8dfd8fa`. The known fault of the bundle shows in it
  (*habían de presentado*).
- **Not run:** the full gate; no backfill, freeze or `verify --full` on real data. Not merged, not pushed, not published on `main`.

## Follow-up: bundle 1.3.0, on `feat/morph-post-complexes`

- **Bundle:** `crosscorpus-linguistic-annotation/1.3.0` (tree `fc81fdbbf0f51c1a2cb8cde50f737d4560baa3caefc1f09a746bab8a1741edca`,
  instrument `89096932…`, complex component `corapan3-verbal-complex/v3.2` `c85ebde1…`), copied byte for byte from CO.RA.PAN
  `4c77f49301` and pinned. CO.RA.PAN's `main` did not hold the commit. The 1.2.0 of the section above was never merged.
- **What changed for the press:** *seguir, llevar, venir* + gerund are applied. The expert's review LA-1 **missed** for them (10 of
  12); the project lead approved them for the general annotation (LA-11), which is no qualification. The record is in the bundle
  (`INSTRUMENT.json` `approval`, CONTRACT.md sections 8 and 9) and in CO.RA.PAN's D245, supplement 3, at that commit.
- **Release and switch:** the own guard on the qualification sentence is gone; the bundle's `complex_release_problems()` asks
  `approval.refusal()` itself. Added: a switch of the complexes does not count where `approval.refusal()` refuses (the contract says
  the writers ask it). Status of the layer unchanged, `ACCEPTED_WITH_LIMITATION`. All switches stay off.
- **Test release** (invented sentences, pinned parser, no substitution): all eight gerund sentences gave the expected complexes,
  one of them also in a title unit. `phs_check_morph_layer` 14 of 14 and `phs_check_complex_layer` 19 of 19 PASS with the Studies
  worktree for 1.3 (uncommitted at the time, on `55d402e`). Studies `main` (`55d402e`) still reads `v3.1`: 2 of its 18 complex
  checks fail.
- **Not measured:** the real stock with `v3.2` (a canary ran). **Not run:** the full gate. Not merged, not pushed, not published on
  `main`.
