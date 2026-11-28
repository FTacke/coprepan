# CPD-0047 — `crosscorpus-release/v1` draft revision 3 (typed written text) taken over locally; analysis amendments A1–A6

| Field | Value |
|---|---|
| Date | 2026-11-28 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| Adoption state | **taken locally; the joint adoption is pending** (contract §14.3; pin status `DRAFT`) |
| What is active | the pinned copy of draft revision 3 (bundle `683f08f2e4894902e476f4bd7b79f6c721c7dc0e36aea2a0e60d14102d6ee667`) and this repository's checks against it; the amendments A1–A6 in the canonical `crosscorpus-analysis/v1` text and validator; the typed analysis export. **Not active:** any release under revision 3 — none may be built before the joint adoption (only a fixture may be typed) |
| Decided by | the commissioned agent of the session of 2026-11-28 that implements CO.PRE.PAN's step of CO.RA.PAN's adoption package (`docs/crosscorpus/HANDOFF_COPREPAN_TEXT_TYPES_R3.md` there, §5–§6 step 2), under the parent session's brief: take the bundle verbatim, implement independently from the contract text, move the pin **only once every vector passes**, keep the status `DRAFT`. Subject to the operator's review. **It binds CO.PRE.PAN only** |
| Kind | architecture · cross-corpus contract |
| Execution | `contracts/crosscorpus-release-v1/` (80 files, verbatim); `config/crosscorpus/contract_pins.json`; `src/coprepan/release_contract.py` (text types, denominator matrix, text populations, `typed_document`), `src/coprepan/analysis_contract.py` (A6), `src/coprepan/analysis_export.py` (typed bundles), `src/coprepan/release_export.py` (typed fixture releases, text populations; fail closed); `tests/test_release_contract.py`, `tests/test_crosscorpus_text_types.py`, `tests/test_release_export.py` |
| Builds on / amends / supersedes | builds on CPD-0008 (the analysis contract), CPD-0011, CPD-0012, CPD-0034, CPD-0039 (the `subtitle` kind and its change request), CPD-0045 / CPD-0046 (`text-types/2`, the typed stock). **Supersedes in part CPD-0034**: its adoption record (revision 2, `429f55eb…2255`) is replaced for what is in force by the record below; CPD-0034 stays the record of the revision-2 adoption. **Amends CPD-0008** by A1–A6 (applied to `docs/crosscorpus/ANALYSIS_CONTRACT.md`) |
| Does not change | the bundle (never edited here); the joint status (`DRAFT`); `crosscorpus-token-denominator/v1` (word for word); the native export object `coprepan-export/v1` and its `extraction/1` input; `text_types.py` and every module pinned by the holdout freeze (`HOLDOUT_FREEZE_2026-11-28.json`), which are imported, not changed; any stage state, gate or threshold; anything in CO.RA.PAN |
| Run report | written by the parent session of 2026-11-28 (this record was written by its sub-run, which writes no report of its own) |
| Evidence | `tests/test_release_contract.py` against the pinned revision-3 bundle (§Evidence below); `tests/test_crosscorpus_text_types.py`; `tests/test_release_export.py`; the full suite in the worktree |

Validation debt: conformance on synthetic fixtures only, as under CPD-0012 and CPD-0034. No real typed release and no real
annotation exist (CO.PRE.PAN has no annotator); handoff gate PG4 is open. Listed in `docs/STATUS.md` §6.

## Adoption record (local)

| | |
|---|---|
| Contract | `crosscorpus-release/v1`, **draft revision 3** — typed written text (§8.1). Status in the canonical home: `DRAFT`, third revision, implemented and conformant in CO.RA.PAN **on its integration branch only**, not on its `main`, **not adopted** there |
| Bundle digest | **`683f08f2e4894902e476f4bd7b79f6c721c7dc0e36aea2a0e60d14102d6ee667`** |
| Bundle taken from | CO.RA.PAN commit `ac46e2ff6a38a9da1ff08c454e7666533c4e6e02` (branch `contract/crosscorpus-text-types-r3-2026-11-28`), read only through `git show` / `git cat-file`: every one of the 80 files written from its git blob, its blob id re-checked on the written bytes; the tree digest recomputed here with `release_contract.bundle_digest` |
| Copy and pin | `contracts/crosscorpus-release-v1/` (80 files, LF, `-text`; 5 files changed against revision 2: `CONTRACT.md`, `conformance/VECTORS.json`, the schemas `release-manifest`, `release-document`, `study-population`; `fixtures/coprepan_typed/` added, 31 files); `config/crosscorpus/contract_pins.json` (`revision: 3`, `files: 80`; revision 2 under `previous_revisions` with CPD-0034, revision 1 with CPD-0012) |
| CO.PRE.PAN implementation | `src/coprepan/release_contract.py` at the commit that introduces this record — written from the contract text; CO.RA.PAN's implementation was not read |
| Earlier revisions | revision 2 (`429f55eb1992be7adf230b501e9ecf80ba944478b3a91a31943f3cfef9442255`, CPD-0034), revision 1 (`4fb72acf…dbbe0`, CPD-0012). Their adoptions do not carry over (contract §17); this record renews the local adoption |

**This is CO.PRE.PAN's local take-over and nothing more.** The bundle stays `DRAFT`. **No release of either corpus may be
built under revision 3 before the joint adoption** (contract §14.3; handoff §6 step 4): `release_export.build_release` refuses
a typed release of any kind but `fixture` while the pin is not `ADOPTED` (`release_contract.jointly_adopted`). What
CO.RA.PAN must do next (handoff §6):

3. observe this pin (`other_side` in its pin file: revision 3, `683f08f2…e667`, local adoption CPD-0047, the commit of this
   record), merge its integration branch into its `main` with its release gate green there, and record its adoption (a
   D-decision quoting `683f08f2…e667`);
4. the **joint adoption**: both adoption records quote the same digest, both suites are green, and the status becomes
   `ADOPTED` in both pin files. Only then may a release of either corpus be built under revision 3; this repository's pin is
   moved to `ADOPTED` by a decision of its own then.

## Context

On 2026-11-28 CO.PRE.PAN asked CO.RA.PAN, the canonical home, for typed written text in the joint contracts
(`docs/crosscorpus/TEXT_TYPES_CHANGE_REQUEST_2026-11-28.md`, CPD-0045) and had asked for the `subtitle` kind on 2026-11-15
(CPD-0039). CO.RA.PAN answered both with draft revision 3 (its D182): §8.1 defines the text types `title · subtitle ·
subheading · body · caption`, each fixed by its unit kinds and lying on one surface (`secondary` new for subheadings and
captions), `crosscorpus-token-denominator/v2` (written: body alone), text populations with their own denominators, unit order
and sentence neighbours; three codes are added. It differs from the request where the request asked for a `text-type` layer
(the type is a unit field fixed by the kind, T25) and for a contract `v2` (a draft revision of v1, §9.4). CO.RA.PAN's
handoff names what this repository has to change (§5 there) and the order of pins (§6), and proposes the analysis-contract
amendment A1–A6 for this repository's canonical copy.

## Alternatives considered

- **Keep revision 2 and answer with a revision 4 first**: rejected — every case, typed vector and pattern vector passes as
  the text reads (§Evidence); no reading had to be settled by a new revision. The observations below are recorded for the
  canonical home, none blocks.
- **Wait for CO.RA.PAN's `main` before taking the revision**: rejected — the handoff's order (§6) has CO.PRE.PAN take and
  check the bundle first, so that CO.RA.PAN can observe a passing second implementation before it merges and adopts.
- **Take CO.RA.PAN's implementation**: rejected — the contract is held by two implementations written separately (§14.2); its
  code was not read.
- **Deliver `text_types.words` as `text_type_tokens`**: rejected — it counts letter words (`[^\W\d_]+`, the CORE gate's
  definition), not parser word tokens; a numeral is a word under the denominator and no letter word. The two stay apart and a
  test proves that the export never calls it.
- **Make `text_type` / `tokens_words` required on every analysis unit**: rejected — the amendment keeps an untyped bundle
  valid as it is; a typed bundle requires them, an untyped or spoken bundle may carry them (`text_type` then
  `not_applicable`).
- **Map a caption typed from a block of another kind (a `module_caption` paragraph) to the unit kind `caption`**: rejected
  for now — §8.1.2 fixes the type by the unit kind, and which kind such a block has is a codebook question (cf. Q15); the
  typed export refuses it (fail closed) until that is decided.
- **Allow a typed provisional export or release now**: rejected — revision 3 is not jointly adopted.

## Decision

1. **CO.PRE.PAN works against draft revision 3.** The copy is its bundle verbatim; the pin names `683f08f2…e667`; code
   reaches it only through `release_contract.load_contract`, which refuses any other copy.
2. **The checks follow the contract text** (`release_contract.py`), no vector special-cased:
   - §8 / §8.1.2: `subtitle` is a written anchor kind; the table of text types, unit kinds and surfaces is stated once
     (`TEXT_TYPES`, `TEXT_TYPE_KINDS`, `TEXT_TYPE_SURFACE`) and read by the analysis validator and the export;
   - §5.2 rule 6, §8.1.3, §8.1.4 (manifest, phase 1): a typed release is written, declares a non-empty list in canonical order
     containing `body`, each type with one of its kinds among `unit_kinds`, and carries `totals.text_type_tokens` with its
     state; an untyped release carries none (`TEXT_TYPE_INCONSISTENT`); the denominator follows the matrix — spoken v1 or v2,
     untyped written v1, typed written v2, `null` always (`DENOMINATOR_INCONSISTENT`); a name that is neither stays
     `SCHEMA_VIOLATION` as before;
   - §7.1, §8.1.5 (documents, phase 3a): a typed release's documents carry `text_type_tokens` for exactly the declared types in
     the state of `tokens_counted` (`TEXT_TYPE_INCONSISTENT`), whose count is the `body` count (`DENOMINATOR_INCONSISTENT`);
     no other release's documents carry them;
   - §7.3 (totals): `text_type_tokens` summed type by type, with the rules of stateful sums and of sums over no documents;
   - §8.1.5, §10.1, §10.3 (study): a text population is written in canonical order (phase 1, `SCHEMA_VIOLATION`); a typed
     input states one, an untyped or spoken input none, and no undeclared type; a unit record names a kind whose type is in
     the population (phase 3, `TEXT_TYPE_INCONSISTENT`); `population_tokens` is re-derived from `text_type_tokens` beside the
     unchanged `tokens_counted` (phase 4, `TOTALS_MISMATCH`);
   - §8.1.6 (typed document): `typed_document(modality, denominator, text_types, units, sentences)` — every objection of the
     declaration, the units and the order, or the words, the default count, the counts by type and the neighbours.
3. **The analysis contract is amended by A1–A6** in its canonical text (`docs/crosscorpus/ANALYSIS_CONTRACT.md`, the replaced
   sentences quoted) and in its validator (`analysis_contract.py`): `SURFACES` + `secondary`; `text_type`° and `tokens_words`
   on units, `text_type_tokens`° on documents of a typed bundle; spoken units on `primary`; the denominator named consistently
   with the typing; the checks of §8.1.6 by the release contract's own `typed_document` on the bundle's tables (A6.5: the
   same verdicts, counts and neighbours as the `typed_documents` vectors).
4. **The export.** `analysis_export.export_bundle(..., typed=True)` takes the surfaces from `text-types/2`
   (`text_types.units`; the handoff named `/1`, which CPD-0046 superseded by `/2` — credits split off): title/subtitle →
   `title`, subheading/caption → `secondary`, body → `primary`, any other block → `auxiliary`; every typed unit is annotated
   within its own unit (a caption without its credit: its `span`); auxiliary blocks are never annotated; `counted` stays
   `word and primary`; `tokens_words` and `text_type_tokens` are **parser word tokens**; the bundle names v2. The untyped
   export keeps the role surfaces and v1. `release_export`: `build_release(..., text_types=…)` declares the types and states
   every count by type `not_available` (a `coprepan-export/v1` export has no annotation; the denominator stays `null` — a typed
   release with counts would name v2); `subtitle` is refused (an `extraction/1` export has no such kind); a typed release of
   any kind but `fixture` is refused until the joint adoption. `build_study_population(..., text_populations=…)` writes the
   population of every typed input (default `["body"]`, written out) and its `population_tokens`.
5. **Earlier evidence stays verifiable.** Revision 3 is additive (T30): the fixtures of revision 2 are byte-identical (their
   tree digests, computed from this repository's revision-2 copy at `5aa7eee`, are asserted), its 93 cases are the first 93 of
   revision 3 unchanged and pass, the 30 pattern vectors are unchanged. Nothing built or frozen under revision 2 exists outside
   the test suite; no stored artefact of this repository names a release digest that would move.

## Evidence

Measured 2026-11-28 on one workstation, worktree `contract-r3`:

| Check | Result |
|---|---|
| bundle digest recomputed (`release_contract.bundle_digest`) | `683f08f2e4894902e476f4bd7b79f6c721c7dc0e36aea2a0e60d14102d6ee667` = the handoff's |
| `canonical_json` (4), `record_sets` (3), fixture digests of `corapan`, `coprepan`, `coprepan_typed` (incl. its 5 further populations), `joint` | all reproduced |
| conformance cases | **127 of 127** give exactly their expected codes (13 of the 34 new ones conformant) |
| `typed_documents` vectors | **23 of 23** (codes; and counts and neighbours where expected) |
| pattern vectors | **30 of 30** |
| reference denominators of the typed fixture (handoff §4) | `["body"]` 93, `["title"]` 15, `["caption"]` 6, `["subheading", "body"]` 101, `["title", "subtitle"]` 36; joint: coprepan 6 beside `tokens_counted` 40 |
| revision 2 unchanged | the three fixture trees and the 93 cases have revision 2's digests |

The unchanged revision-2 checker was not run against the new bundle here; the first run of the changed checker passed every
vector, so no vector-by-vector divergence count of an intermediate state exists.

## Report-back observations (for the canonical home; none blocks, none needs a revision 4 now)

1. **Code of a sentence that names no unit of the document** (§8.1.6, `typed_document`): the text lists the order of units
   and sentences under `UNIT_ORDER_INVALID`; no vector covers a sentence whose `unit_id` is not a unit of the document. Read
   here as `UNIT_ORDER_INVALID`.
2. **`typed_document` with a `null` denominator**: the text makes the result a function of the denominator but no vector has
   `null`. Read here: the words of every unit and the neighbours are given, `tokens_counted` and `text_type_tokens` are `null`
   (a release that cannot count says so, §8.1.3).
3. **A text type listed twice**: `anchors.text_types` `["body", "body"]` is read as not "in canonical order" →
   `TEXT_TYPE_INCONSISTENT` (§8.1.3), while the study vector `coprepan-typed-study-population-type-twice` expects
   `SCHEMA_VIOLATION` for the same shape in `text_population` (phase 1 of the study). Both follow the text; the asymmetry
   (the schemas carry no `uniqueItems`, which the subset lacks) may deserve a sentence.
4. **Sentence `order_index` in the analysis tables**: the `typed_documents` input orders sentences within their unit; the
   analysis contract keeps a sentence's `order_index` dense per document and surface (A4 does not change it). The validator
   derives the within-unit position and checks in a typed bundle that a surface's sentence order follows the unit order.
5. **Untyped written units in `typed_document`**: the text says an untyped release keeps the meaning it had; read here as no
   surface rule beyond "no `secondary`" and "no text type", and no auxiliary rule (the earlier export refused annotation on
   auxiliary blocks; the earlier validator did not check it).

## Not decided here

- The joint adoption and the pin status `ADOPTED` (CO.RA.PAN's steps 3–4 above).
- Which unit kind a caption typed from a block of another kind has (`module_caption`); CO.PRE.PAN's codebook (with Q15).
- Moving the native export `coprepan-export/v1` to `extraction/2`+ (needed before a typed release can declare `subtitle`).
- An annotation layer of the export and any real count; the contract's Q13–Q15; the `production_mode` debt (D116).
