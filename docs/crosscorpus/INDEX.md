# Cross-corpus analysis contract — component index

**Status: TECHNICAL PROPOSAL WITH A CONFORMANCE PROTOTYPE. JOINT DECISION WITH CO.RA.PAN OPEN
(master plan O-6). NO EXPORT OF CORPUS MATERIAL EXISTS. NOTHING VALIDATED.** *(Status of the first contract, `crosscorpus-release/v1`,
as of 2026-10-08. Corrected 2026-12-22: "nothing activated" is false for the scientific dataset contract, see §1b: it is activated
and in productive use since 2026-12-17.)*
Governing decision:
[CPD-0008](../decisions/CPD-0008_cross-corpus-analysis-contract-and-phase3-layer-architecture.md).
Current state: [`docs/STATUS.md`](../STATUS.md).

Entry point for: the shared analysis tables, the value states, the token denominator, the
compatibility view, the comparability of measure families, and the designs of the shared-text
equivalence test and the tense bridge.

---

## 1. Documents

| Document | Content |
|---|---|
| [`ANALYSIS_CONTRACT.md`](ANALYSIS_CONTRACT.md) | the contract: evidence from both repositories, O-6 proposals, tables, tokens and counting, value states, release semantics, compatibility view, NLP alignment, equivalence and bridge designs, comparability matrix, hypotheses, proposal to CO.RA.PAN |
| [`../architecture/PHASE3_SCIENTIFIC_ARCHITECTURE.md`](../architecture/PHASE3_SCIENTIFIC_ARCHITECTURE.md) | COPREPAN's text layers from extraction to the contract export |
| [`SUBTITLE_UNIT_KIND_CHANGE_REQUEST_2026-11-15.md`](SUBTITLE_UNIT_KIND_CHANGE_REQUEST_2026-11-15.md) | CO.PRE.PAN's request to add the written unit kind `subtitle` to `crosscorpus-release/v1` §8 (CPD-0039); proposed, not applied. *2026-11-28: answered by draft revision 3 (§8 there), taken here by CPD-0047* |
| [`TEXT_TYPES_CHANGE_REQUEST_2026-11-28.md`](TEXT_TYPES_CHANGE_REQUEST_2026-11-28.md) | CO.PRE.PAN's request for typed written text in the joint contracts (CPD-0045). *2026-11-28: answered by draft revision 3 (§8.1 there; the `text-type` layer convention not taken, T25) and the analysis amendments A1–A6; taken here by CPD-0047* |
| [`RELATION_MATCH_CLASS_CHANGE_REQUEST_2026-11-15.md`](RELATION_MATCH_CLASS_CHANGE_REQUEST_2026-11-15.md) | CO.PRE.PAN's request to add an optional, versioned match class (`exact` · `near_identical` · `contained`) to the relations of `crosscorpus-analysis/v1` §5.6 (CPD-0040); proposed, not applied |
| [`HANDOFF_CORAPAN_RELEASE_R3_ADOPTION_2026-12-07.md`](HANDOFF_CORAPAN_RELEASE_R3_ADOPTION_2026-12-07.md) | What CO.RA.PAN still has to do for the joint adoption of release contract draft revision 3 (its `main` pins revision 2) |

### 1b. The joint scientific dataset contract `crosscorpus-scientific-dataset/v1` (added 2026-12-15; branch `arch/crosscorpus-dataset`)

**Status: text 4.0 adopted jointly on 2026-12-15 (CPD-0062 here, D211 at CO.RA.PAN; text 3.3 before it: CPD-0061, D209) and
ACTIVATED at CO.PRE.PAN on 2026-12-17 by operator decision (recorded retrospectively in
[CPD-0069](../decisions/CPD-0069_csd-contract-activation-recorded-retrospectively.md); pin `activated: true`): release
`coprepan-csd-2026-12-17.001` is frozen, the CSD cycle, backup and preserve tasks run. Validation debt stays open (CPD-0069).
R4.3 deferred, R4.5 point 1 open. Text 4.1 (CPD-0071, a clarification) and **text 4.2 ([CPD-0074](../decisions/CPD-0074_csd-contract-text-4-2-holding-key.md), the optional manifest key `holding`; CO.RA.PAN D223) are in force**; releases frozen here from 2026-12-26 on state `holding: PRESS`. (CO.RA.PAN's joint status file `CSD_V1_ADOPTION.json` still reads `NOT_ACTIVATED`; that is
its side to correct.)** The contract text itself still carries its pinned "DRAFT" header line until the next text revision. Canonical home: CO.RA.PAN. A
verbatim pinned copy is at [`contracts/crosscorpus-scientific-dataset-v1/`](../../contracts/crosscorpus-scientific-dataset-v1/CONTRACT.md);
CO.PRE.PAN's own implementation is in `src/coprepan/csd/`.

| Document | Content |
|---|---|
| [`CSD_PRESS_IMPLEMENTATION_AND_INTERFACES.md`](CSD_PRESS_IMPLEMENTATION_AND_INTERFACES.md) | implementation, data model, physical storage, interfaces for operation (written 2026-12-15 as "prepared, not activated"; activated 2026-12-17, CPD-0069), reader |
| [`CSD_PRESS_DICTIONARY_CHECK_2026-12-24.md`](CSD_PRESS_DICTIONARY_CHECK_2026-12-24.md) | the ten press dictionary entries of the studies project checked against release 2: definition, column, values, limits (technical check, no scientific validation) |
| [`CSD_PRESS_CODEBOOK_coprepan-csd-2026-12-22.001.md`](CSD_PRESS_CODEBOOK_coprepan-csd-2026-12-22.001.md) | code book 1.0 for users of a package of release 2: coded values with counts and meanings, also as `.csv`; stands beside a package, not part of its identity |
| [`CSD_PRESS_CODEBOOK_coprepan-csd-2026-12-26.001.md`](CSD_PRESS_CODEBOOK_coprepan-csd-2026-12-26.001.md) | code book for users of a package of release 3, also as `.csv`; no validation of any value |
| [`CSD_PRESS_LIMITATIONS_coprepan-csd-2026-12-26.001.md`](CSD_PRESS_LIMITATIONS_coprepan-csd-2026-12-26.001.md) | release 3: what changed against release 2, listed doubtful documents (`_documents.csv`), what the rules miss, no human validation |
| [`CSD_PRESS_SUPPLEMENTS.json`](CSD_PRESS_SUPPLEMENTS.json) | the files that travel with a release as `supplements` of a distribution offer, with size and SHA-256; the producer names them with `--supplement` at an offer change |
| [`CSD_PRESS_OD20_FACTS_coprepan-csd-2026-12-22.001.md`](CSD_PRESS_OD20_FACTS_coprepan-csd-2026-12-22.001.md) | measured facts for the press-study decision (Studies OD-20): time and outlet concentration, reuse, what was validated and how, outlet limits; no decision |
| [`CSD_PRESS_CONTENT_AND_STORAGE_AUDIT_2026-12-24.md`](CSD_PRESS_CONTENT_AND_STORAGE_AUDIT_2026-12-24.md) | release 2: what lies outside the article text, what it costs on disk, assessment and recommendation for future releases |
| [`CSD_PRESS_QUALIFICATION_2026-12-14.md`](CSD_PRESS_QUALIFICATION_2026-12-14.md) | qualification items 1–16 and performance on a pinned real data state; evidence in [`csd_qualification/`](csd_qualification/) |
| [`CSD_STORAGE_P1_P5_AND_NATIVE_LAYER_RETENTION_2026-12-14.md`](CSD_STORAGE_P1_P5_AND_NATIVE_LAYER_RETENTION_2026-12-14.md) | storage packages P1–P5, retention and native-layer retention (assessment, no migration) |
| [`CSD_REV4_PROPOSAL_CORPUS_SCOPED_AND_TABLE_DELTA_2026-12-14.md`](CSD_REV4_PROPOSAL_CORPUS_SCOPED_AND_TABLE_DELTA_2026-12-14.md) | CO.PRE.PAN's proposal for revision 4 (`corpus_scoped` tables, table deltas), with [vectors](CSD_REV4_PROPOSAL_VECTORS_2026-12-14.json) |
| [`HANDOFF_TO_STUDIES_CSD_PRESS_READER_2026-12-14.md`](HANDOFF_TO_STUDIES_CSD_PRESS_READER_2026-12-14.md) | handover to the studies reader: states, reader rules, reference digests |

### 1a. The joint release contract `crosscorpus-release/v1` (added 2026-10-08)

A second cross-corpus contract exists beside the analysis contract. It was drafted in CO.RA.PAN,
which is its canonical home; this repository holds a **verbatim, pinned copy** and its own
implementation of the checks.

| Thing | Where | Status |
|---|---|---|
| The bundle: text, schemas, fixtures for both corpora, vectors | [`contracts/crosscorpus-release-v1/`](../../contracts/crosscorpus-release-v1/CONTRACT.md) | `DRAFT` in its canonical home; **adopted by CO.PRE.PAN** (CPD-0012); not adopted by CO.RA.PAN; not jointly frozen. *2026-11-14: the copy is draft revision 2, adopted locally by CPD-0034; still `DRAFT`, not jointly adopted*. *2026-11-28: the copy is draft revision 3 (typed written text, 80 files), taken locally by CPD-0047; still `DRAFT`, not jointly adopted* |
| Pin | `config/crosscorpus/contract_pins.json` — bundle digest `4fb72acf27abf09b29dba9de22b241471d0eb5fde3c9e75cc638d646426dbbe0` (draft revision 1, CO.RA.PAN commit `0a5f41dec`) | equalled CO.RA.PAN's pin when read on 2026-10-08 (morning). **No longer equal (found 2026-10-22):** CO.RA.PAN pins draft revision 2 (`429f55eb1992be7adf230b501e9ecf80ba944478b3a91a31943f3cfef9442255`, its commit `374d2e44e` of 2026-10-08, "not yet taken by CO.PRE.PAN"); see below. *2026-11-14: the pin here names revision 2 (`429f55eb…2255`, `revision: 2`; revision 1 under `previous_revisions`), so both pins name the same digest again*. *2026-11-28: the pin here names revision 3 (`683f08f2…e667`, `revision: 3`, taken from CO.RA.PAN `ac46e2ff`; revisions 1 and 2 under `previous_revisions`); CO.RA.PAN's `main` still checks against revision 2 until its step 3* |
| CO.PRE.PAN's implementation and native export object | [`docs/release/INDEX.md`](../release/INDEX.md) | conformant with every digest and all 52 cases of revision 1; revision 2 (93 cases, 30 pattern vectors) not run here. *2026-11-14: conformant with every digest, all 93 cases and all 30 pattern vectors of revision 2 (CPD-0034)*. *2026-11-28: conformant with every digest, all 127 cases, 23 typed-document vectors and 30 pattern vectors of revision 3 (CPD-0047)* |

**The two revisions (dated note 2026-10-22, consistency audit).** Revision 2 keeps the fixtures and the 52 cases of revision 1
and adds 41 cases, 30 pattern vectors and rules on points the two implementations read differently (among them a freeze
record beside a provisional export, sums over no documents, release-forbidden suffixes checked by the check itself, the
portable pattern subset). Its §17 says a local adoption that quotes an earlier digest does not carry over. CPD-0012 quotes
revision 1. So the joint check "same digest on both sides" does not hold, and the readings of this repository's checker at
those points are those of revision 1. Taking revision 2 over (copy, pin, the new cases, a renewed local adoption) is a
decision that has not been taken; the audit changed neither the copy nor the pin. Evidence: CO.RA.PAN
`config/crosscorpus/contract_pins.json` (`draft_revision: 2`, `other_side.pinned_revision: 1`); digests recomputed with this
repository's tree-listing algorithm (audit report §E).

**Revision 2 taken over (dated note 2026-11-14; the current state — the note above is history).** The bundle was copied
verbatim from CO.RA.PAN commit `374d2e44e` (every file from its git blob, blob id and SHA-256 checked; CO.RA.PAN read only, none
of its code run); its digest, recomputed with this repository's `bundle_digest`, is `429f55eb…2255`. Of the revision-2 vectors,
the unchanged checker passed 84 of 93 cases and 29 of 30 patterns — the divergences CO.RA.PAN's handoff (§8.3 there) expected,
except the letter-case cases (already conformant: `casefold`, and listed paths were already compared) and the study input
without a filter (already refused, for another reason). The checker was changed to the revision's rules (CPD-0034 §3) and now passes all 93 cases and all 30
pattern vectors; only then was the pin moved. The local adoption is renewed against `429f55eb…2255` (CPD-0034; CPD-0012's
adoption record superseded in part). **The bundle remains `DRAFT` and is not jointly adopted**: the joint adoption (contract
§14.3 step 3 — both adoption records quoting this digest, both pins `ADOPTED`) is a separate joint act and needs CO.RA.PAN's
adoption record, which does not exist. CO.RA.PAN's pin file still records this side as revision 1 (`other_side.pinned_revision: 1`,
`local_adoption` CPD-0012; read at its commit `58307cb2a` on 2026-11-14); updating it is CO.RA.PAN's matter, not done from here.

**Revision 3 taken over (dated note 2026-11-28; the current state — the notes above are history).** Draft revision 3 adds
**typed written text** (§8.1 of the contract): the text types `title · subtitle · subheading · body · caption`, each fixed by
its unit kinds and lying on one surface (`secondary` new, for subheadings and captions), `crosscorpus-token-denominator/v2`
(written: body alone; typed written ⇒ v2, untyped written ⇒ v1, spoken either), text populations
(`crosscorpus-text-population/v1`, `population_tokens`), unit order and sentence neighbours, the written kind `subtitle`, and
the codes `TEXT_TYPE_INCONSISTENT`, `DENOMINATOR_INCONSISTENT`, `UNIT_ORDER_INVALID`. It is additive: every revision-2 fixture is
byte-identical and the 93 cases are unchanged. The bundle (80 files) was copied verbatim from CO.RA.PAN commit `ac46e2ff` on its
integration branch `contract/crosscorpus-text-types-r3-2026-11-28` (every file from its git blob, the blob id re-checked; CO.RA.PAN
read only, none of its code read or run); its digest, recomputed with this repository's `bundle_digest`, is
**`683f08f2e4894902e476f4bd7b79f6c721c7dc0e36aea2a0e60d14102d6ee667`**. The checker, changed independently to the revision's
text, passes all **127 cases, 23 `typed_documents` vectors and 30 pattern vectors**; only then was the pin moved (`revision: 3`;
revision 2 under `previous_revisions`). The analysis contract carries the amendments A1–A6 ([`ANALYSIS_CONTRACT.md`](ANALYSIS_CONTRACT.md)
§5.3, §5.4, §6.2, §6.3, §10) and its validator their checks; the analysis export writes typed bundles. Local take-over and
adoption record: [CPD-0047](../decisions/CPD-0047_crosscorpus-release-revision-3-local-take-over.md) (CPD-0034's adoption record
superseded in part). **Still `DRAFT`, not jointly adopted, and no release may be built under revision 3 before the joint
adoption** (the release builder refuses a typed release that is not a fixture). Next, in CO.RA.PAN (handoff §6 steps 3–4): observe
this pin, merge its integration branch into its `main`, record its adoption quoting the same digest; then the joint adoption
(`ADOPTED` in both pin files). A reading that differs from CO.RA.PAN's is reported back and settled in a revision 4, never by
editing the copy; CPD-0047 lists five observations, none of which blocked.

**The analysis contract and the radio side (dated note 2026-10-22).** CO.RA.PAN's D116 (2026-10-16) retired speech mode from
its regular processing and made the communicative situation type (`PRESENTATIONAL` / `INTERACTIONAL` / `UNDETERMINED`, over
professional-speaker core turns) its main annotation; its D101 reads a stored `prerecorded` as `unknown`. The shared field
`production_mode` of this contract (§4.2 of the contract) takes its spoken values from speech mode. The contract text is
unchanged; whether and how it is versioned is a joint decision (O-6), recorded as a debt in `docs/STATUS.md` §6.

How the two contracts relate: the release contract defines a release, its exports, freeze,
coverage, study populations and packages; the analysis contract defines the tables a study reads.
An analysis bundle is a **projection** of a release. The release contract takes the namespace, the
value states, the date rules, the unit kinds, `release_kind`, the pin shape and the token
denominator from the analysis contract unchanged, fills its two open items (coverage; the place of
the selection policy) and replaces one sentence of it (what a study pins: CPD-0012 §2).

## 2. What exists

| Thing | Code | Test |
|---|---|---|
| Contract vocabularies, table schemas, validator (fail closed), manifest sealing, storage of a bundle | `src/coprepan/analysis_contract.py` | `tests/test_analysis_contract.py` |
| The denominator rule `crosscorpus-token-denominator/v1` | same (`counts_in_denominator`) | same |
| Compatibility view builder; four demonstration queries | same | same |
| COPREPAN adapter: registry rows, identity, extraction records and a *supplied* annotation → a bundle | `src/coprepan/analysis_export.py` | same |
| A press fixture (through the real extractor and id code) and a radio fixture (modelled on CO.RA.PAN 3.0 as observed) | `tests/support_crosscorpus.py` | same |

A bundle on disk: `release.json`, one `<table>.jsonl` per table, `layers/<layer id>.jsonl`,
`compatibility.jsonl`. `write_bundle` refuses a non-conformant bundle; `read_bundle` refuses one
whose hashes do not hold.

## 3. Rules

- The contract is an analysis layer. No stage of the pipeline reads it; nothing internal is
  shaped to look like the other corpus.
- No bare null: a stateful field carries its state.
- A compatibility alias never appears in a canonical table.
- A derived layer is its own table with its own version and validation status.
- Counts and rates name their denominator.
- **A fixture is marked as a fixture** (`release_kind: fixture`, a release id with year `0000`)
  and proves implementability only.
- CO.RA.PAN is not changed from here. What it would need is a proposal (contract §15).

## 4. Open

Contract §16. In short: adoption by CO.RA.PAN; the two legs of the tense bridge; the equivalence
run; columnar storage. The coverage schema is given by the release contract (§7.3 there); of the
selection policy only its pin is specified.

Release contract: its joint freeze (CO.RA.PAN's adoption record; both pins `ADOPTED`); its §16 Q1
(CO.PRE.PAN's recommendation: CPD-0012 §5), Q3, Q5–Q10; the proposals of the
[run report](../agent-runs/2026-10-08_crosscorpus-release-v1-coprepan-second-implementation.md) §8.
Noted so that it is not found late: the analysis tables carry `production_mode_share` as a
fraction; a fraction is not a canonical value of the release contract (§4.1 there). No conflict
today — no release document holds a share — but analysis tables could not be pinned as record sets
of the release contract in that form.

**Shared linguistic annotation** (2026-12-31): one implementation for both corpora, bundle `crosscorpus-linguistic-annotation/v1`, home CO.RA.PAN (D245), here
[CPD-0094](../decisions/CPD-0094_one-linguistic-instrument-for-both-corpora.md). Prepared, not active.

**NLP layer, verb forms with a wrong lemma** (reported by the Panhispanic Studies session on 30.12.2026, their PHS-D035; not
reproduced here). `es_dep_news_trf` 3.8.0 has no label for the second person of the imperfect subjunctive, so `-ras`/`-ses`/
`-rais`/`-seis` forms are read as first or third person and the rule lemmatiser returns the form itself (`hubieras`, `hubieses`,
`tuvieras`, `fueras`). Reported for release `coprepan-csd-2026-12-26.001`: 54 unambiguous verbal forms of `haber` under another
lemma; the person tag is wrong as well. Studies corrects when reading; no release is changed (its files of record stay as they
are). Candidate for a versioned post-lemma correction in the next planned annotation version. Also reported, then not checked for
press text: voseo presents (`acordás`, `sabés`, `tenés`) tagged as preterites. The facts on the press annotation for the
morphological audit of Studies, with counts on release 3, are in
[the handover of 30.12.](NLP_HANDOVER_COPREPAN_2026-12-30.md).

## 5. Milestones

- 2026-10-07 — contract proposed (CPD-0008), validator and COPREPAN adapter built, two synthetic
  fixtures conformant, invalid bundles refused. Stage 12 `PARTIAL`. O-6:
  `TECHNICAL_PROPOSAL_READY` · `JOINT_DECISION_OPEN`.
  Run report: [`docs/agent-runs/2026-10-07_phase3-crosscorpus-analysis-contract.md`](../agent-runs/2026-10-07_phase3-crosscorpus-analysis-contract.md).
- 2026-10-08 — joint release contract `crosscorpus-release/v1` taken verbatim from CO.RA.PAN and
  pinned; CO.PRE.PAN's own implementation reproduces the bundle's digests and all 52 cases; local
  adoption CPD-0012; study pin semantics of CPD-0008 §7 amended. Not jointly frozen.
  Run report: [`docs/agent-runs/2026-10-08_crosscorpus-release-v1-coprepan-second-implementation.md`](../agent-runs/2026-10-08_crosscorpus-release-v1-coprepan-second-implementation.md).
- 2026-11-14 — draft revision 2 of `crosscorpus-release/v1` taken over verbatim and pinned (`429f55eb…2255`); own checks
  conformant with all 93 cases and 30 pattern vectors; local adoption renewed (CPD-0034). Still `DRAFT`; not jointly adopted.
- 2026-11-28 — draft revision 3 (typed written text) taken over verbatim and pinned (`683f08f2…e667`); own checks conformant
  with all 127 cases, 23 typed-document vectors and 30 pattern vectors; analysis amendments A1–A6 applied; typed analysis export;
  local adoption renewed (CPD-0047). Still `DRAFT`; not jointly adopted; no release under it before the joint adoption.
