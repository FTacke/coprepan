# 2026-12-14 — CO.PRE.PAN CSD phase II: own implementation, storage integration and qualification (session `COPREPAN_Dataset_Korrespondenz`)

```text
Status:              PARTIAL — implementation complete and qualified on a pinned real data state; preconditions for
                     regular and autonomous operation remain open (section 9); nothing adopted, nothing active
run_started_at:      2026-12-14T20:59:31+01:00 (first recorded instant: the first phase II commit; the brief arrived
                     earlier, its time was not read from a clock)
run_ended_at:        2026-12-15T01:51:51+01:00 (last clock reading before this report; the report was written after it)
timezone:            Europe/Berlin
wall_clock_seconds:  17540 (between the two instants above)
Kind:                implementation + qualification on a pinned real data state (no production activation)
EXTERNAL_API_USAGE = NONE
Branch / worktree:   arch/crosscorpus-dataset, worktrees/coprepan/crosscorpus-dataset (merge base with main 5389d87)
```

**What PARTIAL does not claim:**
- no adoption of the joint contract, no release, no production store;
- no activation of any rhythm;
- no decision.

PASS ratings below refer to the qualification scenarios as run, in scratch stores on this machine. They are not gate
validations under `docs/STATUS.md`.

**Supersedes** the phase I report `2026-12-14_coprepan-crosscorpus-dataset-correspondence.md` (on `main`, PARTIAL) for the CSD
work. That report stays as the record of phase I.

## 1. Brief and scope

The operator brief "CO.PRE.PAN_v3 – CSD Phase II: Independent Implementation & Storage Integration" (German, pasted
2026-12-14) asked for:
- CO.PRE.PAN's own conformant implementation of the joint contract `crosscorpus-scientific-dataset/v1`:
  - layered Parquet with zstd;
  - immutable objects;
  - incremental build;
  - manifest-based releases;
  - DuckDB reading;
- its storage integration;
- a qualification on a pinned real data state (§9: items 1–16; §10: performance);
- support for Studies.

**Not authorised (brief §15), and not done:**
- intervening in Session D;
- production activation or migration;
- a new acquisition, new production releases, reprocessing or model inference, HPC jobs;
- removing protected stock;
- external data transfer;
- changing scientific rules or other repositories;
- adopting joint contracts unilaterally;
- merging into `main`.

## 2. Ratings per scope (brief §17)

| Scope | Rating | Basis |
|---|---|---|
| Contract state and conformance | **PASS** | text 3.3 vendored (CO.RA.PAN `6e1beef88`, with the §6.2, §5/§6/§7, §6.1 and §7 clarifications; §3.1). The unmodified reader reproduces a CO.RA.PAN v1 store exactly, vectors 30/30; every 3.3 rule implemented. The reader accepts both catalogue forms. One exception, `binds.instrument`: refused when a spec declares an instrument version, and this corpus declares none (§3) |
| Native integration, full stock | **PASS** | producer adapter on the write-once layer objects and registers; full build of 29,633 members (§4) |
| Equivalence with the analysis export | **PASS** | byte-equal for all 3,895 bundle documents (§4) |
| Incremental scenarios (items 5–13) | **PARTIAL** | chain end state equal to the full build. Late documents, revisions, compaction and retirement pass. Withdrawal gap for rows of other documents (open point §14.6). A correction in a later intake and an `undated` member do not occur in the pinned data (synthetic tests only) (§5) |
| Performance (§10) | **PASS as measurement** | every figure of §10 measured. The assessment leaves preconditions open (§6) |
| Storage integration, P1–P5 | **PARTIAL** | P1, P3, P4 met in the CSD; P2 assessed; P5 has a known gap (two reads in verify); no migration, by design (§7) |
| Retention and NLP (S8) | **PARTIAL** | five retention kinds separated; a decommissioning rule proposed; S8 stays open (no re-annotation authorised) (§7) |
| Reader and archive capability | **PASS** | R and Python reproduce all digests. BagIt/RO-Crate packages of kinds MINIMISED and SUBSET verify and read on their own. Recorded limit: opening a state does not hash objects (§8) |
| Studies support | **PASS** | two handover versions, reference digests, stores. Their independent R reader reproduced every state named to them (§8) |
| Institutional decisions | listed, none taken | §10 |
| Preconditions for production and autonomous operation | listed, not met | §9 |

## 3. Contract state and conformance

- **Vendored:**
  - draft text 3.3 at CO.RA.PAN `6e1beef88`, including:
    - its §4.2 json-text correction;
    - its §6.2 catalogue-form clarification;
    - its §5/§6/§7 format/`seq`/`row_start` clarification;
    - its §6.1 `compacted_from` clarification;
    - its §7 naming of manifest keys (§3.1);
  - `CONTRACT.md` blob `a46e4be8`, `VECTORS.json` blob `39b8d351` (set 3, unchanged);
  - bundle digest `38a5128ee82f25812af5af344318eda418d6a8e3ca52dc35358554b093dce398`.
  - The qualification of §4–§8 ran under the earlier 3.3 pin `b84685d25` (bundle `af7b52a9…a02c`).
    - The later texts clarify §5, §6, §6.1, §6.2 and §7.
    - No data and no identity changed.
    - One written form did change: new manifests name `binding {NAME: {file, rows, sha256}}`. The states measured in
      §4–§8 carry the earlier `binding_files` and are read as this corpus's own pre-naming states (§3.1);
  - pinned in `config/crosscorpus/contract_pins.json` with every earlier revision under `previous_revisions`.
- **Status:** `IMPLEMENTED_NOT_ADOPTED` (`src/coprepan/csd/__init__.py`).
- **Path through the revisions** in this run: 2 → 3 → 3.1 → 3.2 → 3.2 (SUBSET kind) → 3.3, each vendored verbatim and each
  with code following it (commits `f6d661b` … `15703eb`).
- **Contributions of this side that are now contract text:**
  - the package as a full single-release store (§10, 3.2);
  - the SUBSET kind (3.2);
  - working states and releases (§6.5) with specification continuity: found here as a defect in our own chain, fixed in
    `7111794`, adopted as 3.3 §6.5;
  - fixed-width epoch file names (§10);
  - SEGMENTS deduplication (§7, raised by the Studies reader);
  - the four leave-out refusal routes (§3.5).
- **Rev-4 proposal** (input recorded by CO.RA.PAN, not adopted): `corpus_scoped` tables with `GROUPS.parquet`;
  `on_withdrawal` per table; `table_changes` in `csd-delta-source/v1`. Text and vectors in
  `docs/crosscorpus/CSD_REV4_PROPOSAL_*`.

### 3.1 §6.2 re-vendoring (2026-12-15)

- **Trigger.** CO.RA.PAN named our catalogue form in 3.3 §6.2 and asked us to check the field names against `store.py`.
  - They matched.
  - Two rules were missing from the text: the `binds_common` hoisting rule, and that `row_groups` may be null.
  - CO.RA.PAN took both into `d0cdde412`, together with "follow `parts_table.file`, check `parts_table.sha256` before any
    use, location lookups included" and "a reader MUST accept both forms, including for relocation (§6.1)".
- **Deviations found on our side, and reported to CO.RA.PAN before the fix:**
  1. Our reader did not accept the §5 embedded-parts form.
  2. `location_index` read the parts table without checking its hash.
  3. The reader built the table's path itself instead of following `parts_table.file`.
  4. Compaction required the informative `parts_count`.
- **Fix:**
  - `Store._catalogue_rows` reads both forms, follows `file` and checks the hash on every read (no cache). Both
    `catalogue_parts` and `location_index` go through it.
  - Compaction counts parts from the catalogue.
  - The writer is unchanged.
- **Tests:**
  - `test_a_reader_accepts_both_catalogue_forms_including_for_relocation`: every catalogue is rewritten to the embedded
    form and its sidecar removed. Content and locations are equal to the header form; retirement relocates, the tokens
    read equal and `verify_state` passes; a sole location is still refused.
  - `test_location_lookups_check_the_parts_table_hash`.
- **Measured on the session stores with the new reader** (location index, all sidecars hashed):

  | Store | Segments | Part ids | Location index |
  |---|---:|---:|---:|
  | `full` | 792 | 416,655 | 8.59 s |
  | `replay` | 138 | 386,974 | 1.84 s |
  | `lc_replay` | 960 | 386,974 | 2.64 s |

  There is no timing from before the change, so no comparison is claimed.
- **Cross-check on two CO.RA.PAN stores** (`panel40v2`, `scen2`, written by their own writer in the embedded form; read
  only, on copies in session scratch; originals and copies unchanged afterwards).
  - Both are prototype stores (`corapan-csd/v0-prototype`; manifests `…-release/v0-prototype`). Our reader refuses them
    at four places:
    1. the store format value. §6 names no value; this refusal is ours, and the text is asked to name one;
    2. headers without `seq`: 53/53 and 440/651;
    3. part entries without `row_start`: 916/916 and 81,987/144,336;
    4. manifests without `contract_revision`: all 11 states (§7).
  - With a script-only fill of 1–3 (`seq` from the registry order, `row_start` from cumulative `rows`), the embedded-form
    path reads both stores:
    - `panel40v2`: 916 part ids;
    - `scen2`: 82,979 part ids and 144,336 locations over 651 segments (321 retired), 0.17 s; every part has an
      available location.
  - Release reading was not reached (refusal 4), so no relocation counts compare with Studies'.
  - Fix from it: refusals 2 and 3 now raise a `StoreError` instead of crashing (asserted in the both-forms test).
  - A v1 embedded-form store from CO.RA.PAN is requested to complete the check.
- **Second re-vendoring, at `3eda709fe`.** The cross-check led to this clarification:
  - format = `crosscorpus-scientific-dataset/v1` in `STORE.json` and `CSD_RELEASE.json`, and any other value is refused;
    pre-v1 development stores are no conformance test;
  - `seq` is required, unique and increasing in registry-event order;
  - `row_start` is required.

  On our side:
  - the writer already met all of it;
  - the reader checked only the store format, and now refuses another manifest format as well (`check_release`; test
    `test_other_store_and_manifest_formats_are_refused`);
  - measured on our four session stores (`full` 792, `replay` 138, `lc_replay` 960, `cb_replay` 921 segment events):
    `seq` is present, unique and increasing in registry order, and equal between event and header; no header lacks an
    event.
- **Cross-check on a CO.RA.PAN v1 store** (`v1_1207b`: 1,687 files, 2,529,664,645 bytes, as CO.RA.PAN stated; embedded
  form; a weekly replay into 6 working states and a release, then compaction of 415 inputs into 48 outputs, retirement
  of all 415, and a second release). Read only, on a copy; the copy was unchanged afterwards.
  - **Store level, unmodified reader:**
    - format accepted;
    - 816 segments, 401 available;
    - location index 96,752 part ids and 167,010 locations, 0.23 s.
  - **Release level, unmodified reader:** all 8 states refused with "the manifest names no binding_files". The reason is a
    manifest field name that the contract does not fix:
    - CO.RA.PAN writes `binding {NAME: {file, rows, sha256}}`, we write `binding_files {file: sha256}`;
    - CO.RA.PAN's `tables[t]` carry no `doc_column`, which our view uses;
    - `layers[l].version` vs our `versions` (informative `csd_layers` only).

    Before this check, the missing field crashed with a KeyError; it is now a clean refusal (`check_release`,
    `binding_of`).
  - **With a script-only mapping of those two names** (`binding` → `binding_files`; `doc_column` := `document_id`), our
    reader reproduces CO.RA.PAN's figures exactly:
    - all 16 tables, row counts equal in both releases (for example `tokens` 28,109,220, `lexical_tokens` 28,147,098,
      `verbal_complex_members` 5,016,755);
    - relocated parts: 70,258 in the continuous release, 0 in `dev-v1-after-compaction`;
    - every working state is refused without opt-in.

    Opening and counting took 7.36 s and 3.48 s.
  - The manifest field names are proposed to CO.RA.PAN for §7. Until the text fixes them, the product reader stays as it
    is.
- **Third re-vendoring, at `b8e5b68cb`** (§6.1: `compacted_from` names exactly the inputs that contributed a part; an
  unchanged input is in none; being named does not make a segment retirable).
  - Our compaction already met this: `compacted_from = sorted(sources of that output's parts)`.
  - Measured on `lc_replay`: 783 outputs, 2,547 entries, 121 distinct inputs, 0 named without a contributed part.
  - New test `test_compacted_from_names_exactly_the_contributing_inputs`: a run of changed and unchanged inputs; the
    unchanged inputs are named nowhere and stay non-retirable.
- **Fourth re-vendoring, at `7295f1012`** (§7 names the manifest keys, taking our proposal):
  - **What §7 now says:**
    - `binding {SEGMENTS, PARTS, DOCUMENTS: {file, rows, sha256}}`, checked for SHA-256 and rows before any read;
    - a v1 release without `binding` is refused;
    - the document column comes from the frozen `CORPUS_SPEC.json`, and a manifest that repeats it must agree;
    - `layers[l].versions`;
    - earlier forms only for a corpus's own pre-naming stores.
  - **Writer:** now writes `binding` (plus `GROUPS` for corpus-scoped tables).
  - **Reader:**
    - `release.binding_entries` and `check_binding_file`: hash and rows;
    - our `binding_files` accepted only for corpus `coprepan`, labelled `pre-naming`;
    - views take `doc_column` from the specification;
    - package export uses the same entries.
  - **Test:** `test_section_7_manifest_keys` covers the row check, the missing binding, own versus foreign `binding_files`,
    a contradicting and an absent `doc_column`, and a tampered `DOCUMENTS.parquet`.
  - **Our own session stores:** all 28 states (`full` 3, `replay` 8, `lc_replay` 8, `cb_replay` 9) pass `check_release` as
    `pre-naming`.
  - **Note on the earlier mapping run:** CO.RA.PAN's `contribution_units_v3` has `doc_column = recording_id`. The
    script-only mapping above set `document_id`; that changed no count, but the view column's name was wrong. This is
    exactly the case the §7 rule settles.
- **Final cross-check of `v1_1207b`, unmodified reader, no mapping** (copy; original and copy unchanged):
  - all 8 states pass `check_release`;
  - both releases and all 6 working states read with exactly the counts of the mapped run: 8 states × 16 tables, 0
    differences, including relocated parts (70,258 / 0) and the per-table rows equal to CO.RA.PAN's figures;
  - working states are refused without opt-in;
  - open and count took 7.09 s and 3.32 s for the two releases.
  - CO.RA.PAN recorded this as the final cross-check, PASS (their run report §18).
- **Fifth re-vendoring, at `6e1beef88`** (§7: further binding entries MAY be named in the same form, e.g. `GROUPS`; a
  reader checks every entry and refuses a release with an entry it does not know).
  - Our reader knows `SEGMENTS`, `PARTS`, `DOCUMENTS` and `GROUPS`, and now refuses any other entry; before this it
    accepted unknown entries silently. `test_section_7_manifest_keys` asserts it.
  - 195 tests passed; the 28 own states still pass `check_release`.
- **State on both sides:** text 3.3 at `6e1beef88`, implemented by both writers and readers. It stays NOT ADOPTED until
  the operators decide.

## 4. Native integration and full stock (measured)

- **Producer adapter:** `src/coprepan/csd/press.py`, `press_build.py`.
  - It reads the native layer objects (extraction replay, NLP, enrichment) and the processing ledger.
  - Membership is by document version id. Natural keys for units, sentences and tokens. Separate stand-off layers;
    PROVISIONAL only in working states.
  - Text-reuse/2 relations are written as one part per subject document.
  - A document the analysis contract refuses is a recorded exclusion, not a stopped build.
- **Pinned data state:** a copy of the processing ledger cut to 42,996 lines, sha256 `9a2d52d1…`; the live ledger was not read.
- **`full-1`:**
  - 29,633 members; parts 386,922 new and 27 reused; 786 segments, 482,798,891 bytes; 2,932 s;
  - verify PASS: 386 s first, 13 s incremental;
  - left out: DONE_NOT_CORE 11,673, HELD_SCIENTIFIC 1,374, HELD_PUBLICATION_DATE 304, caption units of another kind 821,
    ESCALATED 1, analysis contract violation 1.
- **Equivalence with bundle `coprepan-0000.9` of 2026-12-10:** byte-equal, 0 missing:
  - documents 3,895; units 686,834; sentences 95,473; tokens 2,364,607;
  - 66 outlet lines.
- **Extra information kept** beyond the export:
  - `documents` 103 columns against 33; the only export column not carried is `release_id`, withdrawn by agreement;
  - 2,552 relation rows, against none in the export;
  - decisions 42,996, exclusions 13,358, outlets 72.

Evidence: `docs/crosscorpus/csd_qualification/full-1_*`.

## 5. Qualification items (details: `docs/crosscorpus/CSD_PRESS_QUALIFICATION_2026-12-14.md`)

| # | Item | Result |
|---|---|---|
| 1 | vectors | PASS (30/30; rev-4 proposal vectors recomputed) |
| 2 | full build | PASS |
| 3 | equivalence | PASS |
| 4 | extra information | PASS |
| 5 | incremental additions | PASS: 8-state replay chain; `replay-42996` equals `full-1` in all 386,884 part ids, membership, order and 50,667,057 rows |
| 6 | late documents | PASS: all 3,625 later documents fall into clusters already written. Limit: no `undated` member in the data |
| 7 | corrections | PARTIAL: 5 superseded versions within one intake. A correction in a later intake does not occur (synthetic test only) |
| 8 | dedup and relation changes | PASS: relations 2,219 → 2,552; final relation parts equal the single build's |
| 9 | single layer revision | PASS: 100 parts, 15.1 s, verify 14.1 s, digests equal |
| 10 | corpus-wide layer revision | PASS: 29,633 parts, 18,990,991 rows, 109.9 s, verify 13.3 s, digests equal. Limit: rows unchanged, so content checks were reused |
| 11 | withdrawal and exclusion | PASS with a gap: every refusal path holds; 1 relation row of another document still names a withdrawn one (§14.6) |
| 12 | compaction with historic resolution | PASS: 121 → 783 segments; 8 states keep their digests |
| 13 | retirement in isolated stores | PASS: 121 inputs retired; sole copy refused |
| 14 | BagIt/RO-Crate, independent reading | PASS: MINIMISED whole content (2,382 files, 543.7 MB) and SUBSET (988 members) |
| 15 | R/DuckDB queries | PASS: nine digests equal in R 4.6.0 and Python on every state and package |
| 16 | faults | PASS with a limit: verify finds all 13 cases. The reader refuses 10; it opens 3 object or catalogue damages, which only verify finds |

No frozen release and no pseudo-production release was made. Every real state is a `working_state`.

## 6. Performance and growth (measured unless marked)

- **Full build:**
  - 2,932 s for 29,633 documents;
  - catalogue 57.4 MB, about 12 % of the segment bytes;
  - release directory 1.34 MB.
- **Per intake, replay chain:**

  | Intake | Documents | Total | Freeze | Verify |
  |---|---:|---:|---:|---:|
  | 38000 → 40000 | 1,523 | 255.5 s | 7.0 s | 22.0 s |
  | 42990 → 42996 | 4 | 42.4 s | 6.6 s | 7.7 s |

  - About 16 staging segments per intake, whatever its size.
- **Over-proportional costs:**
  1. **Reuse index:** a 281 MB pickle, loaded and saved per intake; the build reached about 7.5 GB of memory.
  2. **Corpus-wide work per intake:** a ledger re-scan (122 MB) and a freeze over all members, 6.6–8.5 s.
  3. **Binding per state:** 13.36 MB.
     - **Cause (measured):** 86 versions superseded within the first intake make 28 large segments PARTIAL.
     - **After compaction:** 1.38 MB, measured.
     - **As built, over a day:** about 1.2 GB at 96 intakes a day — a scenario, not measured.
     - **After the intake fix:** tens of KB — an estimate.
- **Fits a 15-minute rhythm in time:** a scenario from measured figures.
- **Copy-bound verification evidence:** about 370 B per checked part; it grows with parts, not with intakes.

## 7. Storage P1–P5, retention and NLP

Source: `docs/crosscorpus/CSD_STORAGE_P1_P5_AND_NATIVE_LAYER_RETENTION_2026-12-14.md`. P1–P5 here are CO.RA.PAN's storage
proposal D207, not the invariants of `crosscorpus-storage/v1`.

- **P1:** met. The CSD deletes nothing; it moves to `retired/` or `quarantine/` under a recorded decision.
- **P2:** assessed. The CSD is itself a compact form of the derived layers; P2 for `layers/` (about 360,000 files) depends on
  the retention decision.
- **P3:** met. No identity is re-baselined.
- **P4:** met in the CSD: `COPY_ID`, a hash-chained `EVIDENCE.jsonl` and a rotation.
- **P5:** gap. Verify reads an object twice when content evidence is missing.
- **Nothing migrated.**
- **Retention:** five kinds are kept apart: CSD segment retirement, cache removal, native layer retention, original sources,
  provenance.
- **Decommissioning rule** proposed for native layer objects: field coverage, byte reconstruction, S8 settled, a preserved
  CSD, move aside before deleting, records.
- **S8 stays visible:** the NLP layer objects are the only copy of the annotation and are not decommissionable until S8 is
  settled.
- **Not done:** re-annotation, removal, any change of a retention rule.

## 8. Reader, archive and Studies

- **Readers:**
  - Python `coprepan.csd.views.connect`;
  - R `scripts/csd_press_queries.R` on the same `views.sql`;
  - nine queries in `scripts/csd_press_queries.sql`, digested inside DuckDB.
- **Archive:**
  - `csd_press.py package` builds INTERNAL BagIt + RO-Crate packages whose `data/` is a full store;
  - copy state is never in the payload;
  - an external package of a working state is refused;
  - a working-state package's RO-Crate says it is not a release.
- **Studies** (`panhispanic-studies-c2`, branch `feat/csd-reader`):
  - handover `docs/crosscorpus/HANDOFF_TO_STUDIES_CSD_PRESS_READER_2026-12-14.md`, version 2;
  - states and store paths sent by message.

  Their reader reproduced, on their side (reported by message, no evidence file here):
  - all nine digests on `full-1`, both revision states and the whole-content package;
  - the eight applicable digests on the SUBSET package;
  - both refusals: a working state without opt-in, and a SUBSET under `whole_release`.

  The replay and lifecycle states were announced to them at the end of this run. Afterwards their reader also reproduced
  (reported by message on 2026-12-15, no evidence file here; read in place, nothing written to our stores):
  - all nine digests on each of the 8 replay states, with and without the 3.3 manifest fields, and on the compacted
    re-freeze;
  - withdrawal: the normal reading of the lifecycle copy refused (39 parts of 3 documents); the reduced reading lists 39
    `csd_withdrawn` rows and returns 0 tokens of those documents;
  - relocation: all 386,622 bound parts of `replay-42996` are read from their newest location. The reduced reading equals the
    original replay state minus the 3 withdrawn documents, with identical row counts and order-free row hashes (documents
    29,630; units 5,579,253; sentences 767,270; tokens 18,989,333).

  Open on their side:
  - sealed registry epochs above 0 are refused;
  - WITHDRAW events are read only from `data/REGISTRY.jsonl`;
  - there is no unit test yet for relocation and withdrawal.

  No data left the machine.
- **Findings for Studies:**
  - the NLP layer lemmatises "ustedes" as "tú", so our query selects by form (a scientific choice left to them);
  - one empty lemma is excluded as `analysis_contract_violation`, and the regular analysis export would fail on it.

## 9. Preconditions for production and autonomous operation (none met in this run)

1. **Operator adoption** of the joint contract text (3.3 or later), and a local decision (CPD) to take it.
2. **An intake that never writes a version it supersedes.** Agreed with CO.RA.PAN; compaction stays content-preserving.
3. **An append-only, segmented text-reuse index** instead of the full pickle per intake. This is the corpus-wide index rule
   agreed with CO.RA.PAN.
4. **Scheduled compaction** (segment count + bytes + maximum age). Thresholds are to be set from the measured growth of about
   16 segments per intake.
5. **The rev-4 rule** for rows naming a withdrawn document (§14.6), declared in the spec before any withdrawal.
6. **A preserved CSD:** two copies, fixity per copy, an archive package. Required before a CSD state may outlive the native
   objects.
7. **S8 settled** before any native NLP object is considered for decommissioning.
8. **P5:** one read for fixity and content in verify.
9. **A production store location and its storage-contract status.** Today there are only scratch stores.

## 10. Institutional decisions needed (none taken here)

- Adoption of `crosscorpus-scientific-dataset/v1` text 3.3 by both operators.
- Whether the rev-4 proposal goes into the next text.
- The production location of a CSD store, and its preservation class.
- The retention of retired and quarantined CSD segments (contract open point 2).
- Whether the "ustedes"/"tú" lemma behaviour needs a scientific rule; the empty-lemma document.
- The release-decision procedure: who signs `readings.release_decision`.

## 11. Correspondence

- **CO.RA.PAN** ("Session_Dataset & Release Architecture"):
  - the contract revisions 3 to 3.3 and the §4.2 correction;
  - the chain-specification defect, found and fixed here, adopted in 3.3 §6.5;
  - the replay costs, the binding-size analysis and the lifecycle results, recorded in CO.RA.PAN's joint run report §18 on
    its `main`.
  - Their closing statement: no contract change from the last round; 3.3 stays the vendored, unadopted text on both sides
    until the operators decide.
  - Afterwards, the §6.2 clarification (§3.1). CO.RA.PAN recorded that we did not conform until our fix, and will update
    the record once told that it has landed.
- **Studies:** described in §8. Their two text points (epoch file names, SEGMENTS deduplication) went into 3.3.

## 12. Files, checks and what was touched

- **Branch commits of phase II:** `f6d661b` … `3527729`, plus this report.
- **Main areas:**
  - `src/coprepan/csd/`;
  - `scripts/csd_press*.py`, `scripts/csd_press_queries.{sql,R}`;
  - `tests/test_csd_store.py`, `tests/test_csd_vectors.py`;
  - `contracts/crosscorpus-scientific-dataset-v1/`;
  - `config/crosscorpus/contract_pins.json`, `config/stack/csd-requirements.txt`;
  - `docs/crosscorpus/CSD_*`, `docs/crosscorpus/csd_qualification/`;
  - the Studies handover;
  - `docs/STATUS.md`, `docs/crosscorpus/INDEX.md`, `docs/architecture/INDEX.md`.
- **Stack:**
  - pyarrow 26.0.1 and duckdb 2.0.1, exact pins with SHA-256;
  - installed offline from a wheelhouse into an environment of their own (`scripts/csd_dev_env.py`);
  - the shared interpreter was not changed;
  - R 4.6.0 with duckdb 2.0.0 (already installed; not changed).
- **Last test run** (after the re-vendoring at `6e1beef88`): `test_csd_store` + `test_csd_vectors` +
  `test_repository_contract`: 195 passed.
- **Moved, deleted or overwritten:**
  - in the repository: nothing outside the files listed;
  - in the workspace: nothing; it was only read;
  - scratch stores of this session (`csd_press/…`): written, and the replay store reset once before its final run.
- **Processes stopped:** two of my own replay runs, stopped while free RAM was low (another session's R process held 17 GB).
  No foreign process was touched.
- **Reference repositories:** read only. CO.RA.PAN's contract files were exported with `git archive` from its commits.
- **Not touched:** Session D, the network, any production path.
- **Evidence location:** the stores (`full`, `replay`, `lc_replay`, `cb_replay`, `pkg_full`) are in session scratch and are
  not durable. The evidence committed under `docs/crosscorpus/csd_qualification/` is scrubbed of workstation paths.

## 13. Recommended next run

Implement precondition 2, an intake that never writes a superseded version, and precondition 3, an append-only reuse index.
Then rerun the replay chain and measure the binding and per-intake cost against §6.

## 14. Closing states

- Report published on `main`: yes, as a documentation-only commit via `scripts/publish_run_report.py`. That is not a merge;
  the publication commit is named in the session's final message.
- Changes committed: yes, on `arch/crosscorpus-dataset`.
- Merged into `main`: no, as the brief forbids.
- Pushed: the branch yes (`origin/arch/crosscorpus-dataset`); `main` not pushed by this run.
- Worktree removed: no. It is kept, with the evidence, as the brief asks.
