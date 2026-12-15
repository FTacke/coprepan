# CO.PRE.PAN scientific dataset (CSD): qualification on a pinned real data state (2026-12-14)

**Scope:** Phase II brief, §9 (qualification items 1–16) and §10 (performance).
**Branch:** `arch/crosscorpus-dataset`.
**Status:**
- Every state named here is a **working state** in a qualification store in session scratch. There is no frozen release and
  no pseudo-production release.
- Nothing is adopted or activated.
- Every number is **measured** on this machine unless marked otherwise. Its evidence file is named, under
  `docs/crosscorpus/csd_qualification/`.

## 0. Pinned data state and environment

| | |
|---|---|
| Ledger | the processing ledger cut to 42,996 lines, sha256 `9a2d52d1…` (pinned copy; the live ledger is not read) |
| Sources | the write-once native layer objects and registers of the workspace (read-only) |
| Analysis export for equivalence | bundle `coprepan-0000.9` of 2026-12-10, 3,895 documents (manifest sha256 `ddac2d7e…0145`) |
| Contract | `crosscorpus-scientific-dataset/v1`, draft text 3.3 (CO.RA.PAN `b84685d25`, with the §4.2 json-text correction), vector set 3. Text 3.3 was vendored during this qualification. States built before then carry manifests without the 3.3 layer fields (`admission_status`, `table`); the reader handles both. Afterwards (2026-12-15) the pin moved to `d0cdde412`, which adds the §6.2 catalogue-form clarification, then to `3eda709fe`, which names the v1 format value and requires `seq`/`row_start`, then to `b8e5b68cb` (§6.1 `compacted_from`), then to `7295f1012` (§7 manifest keys), and then to `6e1beef88` (further binding entries, an unknown one refused). The states measured here carry the pre-naming `binding_files` form, which our reader accepts for our own corpus, with label `pre-naming`. The measurements here stand: no data, identity or written form changed. The reader now also accepts the embedded-parts catalogue form and checks the parts-table hash on location lookups (run report §"§6.2 re-vendoring") |
| Python | 3.12.10; duckdb 2.0.1, pyarrow 26.0.1 (hash-checked offline install, `config/stack/csd-requirements.txt`) |
| R | 4.6.0; duckdb 2.0.0, DBI, jsonlite |
| Machine | 63 GB RAM, shared with heavy jobs of other sessions. Timings are therefore upper bounds, not clean benchmarks |

## 1. Results by item

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Vectors | **PASS**: 30 of 30 vector tests (set 3), plus the rev-4 proposal vectors recomputed | `tests/test_csd_vectors.py` |
| 2 | Full build | **PASS**: 29,633 members, 786 segments, 482,798,891 bytes, 50,675,025 rows, 2,932 s. Verify PASS | `full-1_build`, `full-1_verify_*` |
| 3 | Equivalence with the analysis export | **PASS**: byte-equal for all 3,895 bundle documents and their 686,834 units, 95,473 sentences and 2,364,607 tokens; 0 missing; 66 outlet lines equal | `full-1_equivalence` |
| 4 | Preservation of extra information | **PASS**: see §3 | `full-1_extra_information` |
| 5 | Incremental additions | **PASS**: an 8-state replay chain; the final state is identical to full-1 (all 386,884 part ids, membership, order, rows); every state verifies PASS (§4) | `replay_chain_report` |
| 6 | Late documents | **PASS**: all 3,625 documents added after the first cut fall into clusters already written; the end state still equals full-1. **Limit:** the `undated` cluster has no member on real data (undated documents are held before the build), so it is exercised only synthetically | `replay_chain_late_documents` |
| 7 | Corrections | **PARTIAL**: 5 superseded versions (corrections as new versions) are handled within an intake; the end states agree. A correction arriving in a *later* intake does not occur in the pinned data; only the synthetic test covers it (`test_reuse_delta_correction_withdrawal`) | `full-1_build`, `replay_chain_report` |
| 8 | Dedup and relation changes | **PASS**: relations grow per intake (2,219 → 2,552; subjects 1,270 → 1,432) and the final relation parts equal the single build's (1,432 of 1,432) | `replay_chain_report` |
| 9 | Single layer revision | **PASS**: §2.1 | `full-1_revisions` |
| 10 | Corpus-wide layer revision | **PASS**: §2.1 | `full-1_revisions` |
| 11 | Withdrawal and exclusion | **PASS with a recorded gap**: §4.3. Exclusions: 13,358 rows in full-1. **Gap:** 1 relation row of another document still names a withdrawn one (rev-4 `on_withdrawal`, not implemented) | `replay_chain_lifecycle`, `full-1_extra_information` |
| 12 | Compaction with historic resolution | **PASS**: 121 staging segments → 783 cluster-pure; all 8 states keep their digests and verify PASS (§4.3) | `replay_chain_lifecycle` |
| 13 | Retirement in isolated stores | **PASS**: 121 inputs retired, digests equal, 8 × PASS; retiring a sole copy refused (§4.3) | `replay_chain_lifecycle` |
| 14 | BagIt/RO-Crate packaging and independent readability | **PASS**: §2.2 | `full-1_package_*` |
| 15 | R/DuckDB queries | **PASS**: nine queries, digests equal between R and Python on full-1, both revision states and the whole-content package; 8 of 8 applicable on the SUBSET package | `full-1_queries_*`, `full-1_package_*_queries_*` |
| 16 | Missing, corrupt, contradictory or incompatible artefacts | **PASS with a recorded limit**: §2.3 | `faults_trial-1` |

## 2. Details

### 2.1 Layer revisions (items 9, 10)

Both scenarios re-issue a layer under a new layer version with unchanged rows; no instrument runs. Each new working state is
frozen from the previous state, verified incrementally, and its nine query digests are compared with `full-1`'s.

| Scenario | Parts | Rows | Bytes written | Revision (of which freeze) | Verify | Digests |
|---|---:|---:|---:|---:|---:|---|
| `documents/core` for 100 members (`full-1-core-subset`) | 100 | 100 | 7,696 | 15.1 s (11.2 s) | PASS, 14.1 s | equal |
| `tokens/ner` corpus-wide (`full-1-ner-all`) | 29,633 | 18,990,991 | 28,134,710 | 109.9 s (11.7 s) | PASS, 13.3 s | equal |

**Limit.** The verification reused all 386,884 content checks, because content evidence is keyed on `content_digest` and the
rows did not change. A revision with changed rows is not exercised here; its content checks would run for the changed parts
only.

The freeze takes about 11 s whatever the size of the change, because a freeze writes the whole binding.

### 2.2 Packages (item 14)

| Package | Kind | Members | Files | Payload bytes | Build | `verify_package` | Readers |
|---|---|---:|---:|---:|---:|---|---|
| whole content, with `corpus_scoped` tables | MINIMISED (749 segments copied, 37 rewritten) | 29,633 | 2,382 | 543,690,467 | 73.6 s | ok, 319.4 s | R and Python: all nine full-1 digests |
| subset, every 30th member (a test selection, not a clearance) | SUBSET (745 segments rewritten) | 988 | 2,258 | 34,437,933 | 53.0 s | ok, 18.9 s; 28,645 non-members checked absent | R and Python equal on 8; `ledger_states` fails in both by design (no `decisions`) |

- **Whole-content package:** its `membership_sha256` and `types_sha256` equal those of `full-1`.
- **Reader refusals (measured):**
  - `full-1` is refused without the working-state opt-in;
  - the SUBSET package is refused when the whole release is asked for;
  - both open otherwise (29,633 and 988 documents).
- **Studies' R reader** (`panhispanic_studies`, `feat/csd-reader`) reproduced, independently:
  - all nine digests on full-1, the two revision states and the whole-content package;
  - the eight on the SUBSET package;
  - both refusals.

  It reported this by message on 2026-12-14; this repository has no evidence file of it.

**Cost of a subset.** The subset rewrites 745 segments for 988 documents, so it has 2,258 files for 34 MB: a part-selective
package is file-heavy. A per-cluster selection would rewrite fewer segments. This is an observation, not a decision.

### 2.3 Faults (item 16)

Thirteen fault cases on copies of the trial store, plus an unchanged control.

| Case | Verify | Reader |
|---|---|---|
| control | PASS | opens |
| segment object missing | FAIL (referential) | refuses |
| segment object, one byte flipped | FAIL (fixity, content) | **opens** |
| catalogue parts table, one byte flipped | FAIL (referential) | **opens** |
| catalogue header missing | FAIL (referential) | **opens** |
| manifest edited; unknown contract revision; binding file edited; TYPES or CORPUS_SPEC contradict; registry line edited; registry truncated; RELEASE event missing; release directory missing (9 cases) | FAIL (release) | refuses |

**Recorded limit.** The reader checks the release, binding and registry before reading; it does not hash segment objects.
Damage to an object or to the catalogue is found by `verify`, not by opening. This is by design (opening stays cheap), so
a consumer must rely on a verified state. Studies' reader offers an `objects` verification on open.

## 3. Preservation of extra information (item 4)

What `full-1` keeps beyond the analysis export (measured; `full-1_extra_information`):

- **`documents`:**
  - 103 columns in full-1 against 33 in the export;
  - about 70 more columns: provenance, extraction, NLP, metadata and publication-date evidence, and the CORE decision with its reasons;
  - the one export column not carried is `release_id`. It is constant within a release, and was withdrawn by agreement with CO.RA.PAN.
- **`units`:** 14 more columns (block role and text; the normalized-text layer `nt_*`).
- **`tokens`:** the NER columns `ent_iob`, `ent_type`.
- **`relations`:** 2,552 rows in full-1; the export's `relations.jsonl` is empty.
- **`corpus_scoped` tables:**
  - `decisions`: 42,996 rows, one per ledger line;
  - `exclusions`: 13,358 rows;
  - `outlets`: 72 rows.
- **Members:** 29,633 in full-1, against 3,895 in the export.

Every stand-off layer is also readable on its own (`layer_<table>__<layer>`), with its own version.

## 4. Incremental chain (items 5–8, 11–13)

The pinned ledger was cut at lines 38000 → 40000 → 42000 → 42500 → 42900 → 42950 → 42990 → 42996. Each cut was built as one
intake with staging, continuing from the previous working state (`csd_press.py build --staging --previous`). Each state was
then verified in chain order: the first fully, the rest incrementally. The run took place on 2026-12-14/15. The cuts after
38000 ran on code with the 3.3 changes, so their manifests carry the 3.3 layer fields. Part ids are not affected.

### 4.1 Cost per intake (measured; `replay_chain_report`)

| Cut | Members | Documents read | Parts new / reused | MB written | Segments written | Total s | Freeze s | Verify s | Content checked / reused |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 38000 | 26,008 | 26,013 | 339,617 / 27 | 403.6 | 27 | 3,099.6 | 12.8 | 247.3 | 339,579 / 0 |
| 40000 | 27,531 | 1,523 | 19,892 / 1,460 | 26.2 | 16 | 255.5 | 7.0 | 22.0 | 19,892 / 339,564 |
| 42000 | 28,944 | 1,413 | 18,457 / 1,533 | 24.9 | 16 | 197.4 | 7.8 | 21.4 | 18,457 / 359,436 |
| 42500 | 29,284 | 340 | 4,445 / 1,614 | 5.9 | 16 | 74.6 | 7.6 | 10.7 | 4,445 / 377,886 |
| 42900 | 29,547 | 263 | 3,432 / 1,635 | 4.6 | 16 | 68.4 | 7.8 | 9.8 | 3,432 / 382,327 |
| 42950 | 29,594 | 47 | 614 / 1,646 | 1.0 | 16 | 45.0 | 8.1 | 8.1 | 614 / 385,757 |
| 42990 | 29,629 | 35 | 463 / 1,647 | 0.9 | 16 | 46.2 | 7.7 | 8.2 | 463 / 386,369 |
| 42996 | 29,633 | 4 | 54 / 1,653 | 0.4 | 15 | 42.4 | 6.6 | 7.7 | 54 / 386,830 |

The reused parts are the corpus-scoped tables and the relations, carried over unchanged.

**Store after the chain:**

| | Files | Bytes |
|---|---:|---:|
| Segments | 138 | 467.4 MB |
| Catalogue | 276 | 54.0 MB |
| Release directories (8 states) | 56 | 106.7 MB |
| Copy-bound evidence (`EVIDENCE.jsonl`, about 370 B per checked part) | — | 142.5 MB |
| Registry | — | 73 KB |

### 4.2 The end state equals the single build

`replay-42996` against `full-1`:
- membership digest, member order, types and specification are equal;
- all 386,884 part ids are equal, in each of the 17 table/layers;
- 50,667,057 rows on both sides.

**Late documents** (`replay_chain_late_documents`): every document added after the first cut, 3,625 in all, lands in a
country/month cluster already written, mostly 2026-10 to 2026-12. No member is `undated`.

### 4.3 Lifecycle on an isolated copy (`replay_chain_lifecycle`)

- **Compaction:**
  - 14 table/layers; 121 staging segments became 783 cluster-pure segments (57 clusters);
  - 455 MB read, 463 MB written, 168.6 s;
  - all 8 states verify PASS and keep their nine query digests.
- **Retirement:**
  - 121 inputs retired under a qualification decision, 9.9 s;
  - digests equal; 8 × PASS;
  - retiring a sole copy is refused (205 parts without another location).
- **Withdrawal** of 3 documents:
  - 58 segments affected, 39 replacements, 41.2 s;
  - the normal reading is refused (39 parts of 3 documents);
  - a reduced reading lists them in `csd_withdrawn` (39 rows) and returns no token of them;
  - verify reports `WITHDRAWN_PARTS`; an intake and a freeze refuse the documents;
  - **1 relation row of another document still names a withdrawn one**: the recorded `relations`/`corpus_scoped` gap.

### 4.4 Binding size (`replay-42996_*`)

Each state's release directory holds its full binding. For `replay-42996` that is 13.36 MB, of which `PARTS.parquet` is
12.6 MB.

**Why it is large.** By contract a segment in mode ALL is bound whole, and PARTS lists only parts of PARTIAL segments. Here,
28 of 134 segments are PARTIAL. They hold 303,404 bound parts but leave only 86 unbound. The 86 are versions superseded
within the first intake: their parts were already flushed to a staging segment before the later version replaced them. One
unbound part makes a 26,000-part segment PARTIAL.

**After compaction** (`csd_press_compacted_binding.py`: the state re-frozen on a compacted copy):

| | Before | After |
|---|---:|---:|
| Binding | 13.36 MB | 1.38 MB |
| `PARTS.parquet` | 12.6 MB | 0.60 MB |
| Parts listed | 303,404 | 21,627 |
| Segments ALL / PARTIAL | 106 / 28 | 740 / 56 |

- Part ids and digests are unchanged; the freeze takes 8.45 s.
- The remaining PARTIAL segments are the clusters into which compaction carried the same 86 never-bound parts.
- **Estimate** (not measured): without them only the relation and group partials remain, about 1,543 parts listed.
- **Fix, not done here:** never write a version the same intake supersedes. Agreed with CO.RA.PAN on 2026-12-15, compaction
  stays content-preserving: having it drop never-bound parts would interact with retirement's sole-copy check and with
  unfrozen intakes.

## 5. Performance (§10)

| Measure | Value |
|---|---|
| Full build | 2,932 s: documents 2,821.6 s, segment close 78 s, freeze 14.1 s, corpus tables 5.9 s, relations 3.2 s; 14 buffer flushes |
| Volume | 786 segments, 482,798,891 bytes; parts 386,922 new, 27 reused |
| Catalogue overhead | 1,572 files, 57,415,501 bytes, about 12 % of the segment bytes; release directory 7 files, 1.34 MB; registry 362 KB |
| Verify | first run 386 s, 482.8 MB read; incremental 13 s (fixity 43 checked / 743 reused by rotation; content 386,884 reused) |
| Query | open 0.34 s (R), 0.96 s (Python); nine queries each under a few seconds |
| Equivalence | 51.3 s |
| Packaging | whole content 73.6 s + verify 319.4 s; subset 53.0 s + verify 18.9 s |
| Reuse index | 867,976 postings, 2,554 pairs; pickle 281 MB, load 6.6 s, save 3.9 s; the build process reached about 7.5 GB at 24,000 documents |

**Assessment.**
- **Reuse index:** this is the one component whose cost grows over-proportionally. Its pickle is rewritten in full per
  intake, and its memory grows with the corpus. With 15-minute intakes this cost dominates. Agreed with CO.RA.PAN: any
  corpus-wide index carried per intake must grow per batch. It must become an append-only, segmented index before any
  regular operation (a precondition, not done here).
- **Small intake, measured floor:** a 4-document intake takes 42.4 s. The intake proper is 25.7 s, of which the document pass is
  18.7 s, and the freeze 6.6 s. Most of it is corpus-proportional work:
  - re-reading the 122 MB ledger;
  - loading and saving the reuse pickle (281 MB) and the build memo (14 MB);
  - a freeze over all 29,633 members.

  This fits a 15-minute rhythm in time.
- **Segments:** about 16 staging segments per intake, whatever its size. In a regular rhythm, compaction (segment count +
  bytes + maximum age, as agreed with CO.RA.PAN) is required, not optional.
- **Binding per state** (see §4.4):
  - 13.4 MB measured as built, 1.38 MB measured after compaction;
  - about 1.2 GB a day at 96 intakes as built: a scenario, not measured;
  - the binding shrinks to tens of KB once never-bound parts are not written: an estimate.
- **Verification:** incremental verification takes 7.7–22 s, checking only new content plus a rotating fixity sample. The
  evidence grows with parts, not with intakes.
- **Freeze:** 6.6–8.5 s per state, proportional to the corpus (members, DOCUMENTS), not to the intake.

## 6. Findings

1. **Analysis contract violation in the scientific path.** One document's tokens carry `lemma=''`. The CSD build records it
   as exclusion `analysis_contract_violation`; the regular analysis export would fail on the same check.
2. **Lemma "ustedes" → "tú".** The NLP layer lemmatises second person plural as singular. A lemma-based query returns 0
   rows; our reference query selects by form. This is a scientific question, not decided here.
3. **Reader object fixity** (see §2.3).
4. **Chain specification (found by CO.RA.PAN's defect report of 2026-12-14, fixed here).**
   - **Before the fix:** a continued build (`press_build --previous`) took the specification from code and did not check it
     against the previous state's own. A changed specification would have carried the old parts into a state under the new
     specification without notice.
   - **Now:** `release.check_continuation` refuses that, both in the freeze and before an intake writes anything. A
     specification change is allowed only when declared (`spec_change`: the previous specification's digest and a reason),
     and the new manifest records it. A layer revision declares its change.
   - **States frozen before the fix:** `full-1-core-subset` and `full-1-ner-all` predate it, and their manifests do not
     record the change.
   - **No effect on the measured chains:** the specification was the same for every state of the replay chain and of full-1.
   - CO.RA.PAN's other defect (delta manifests counting only the batch) does not apply: our manifest statistics come from
     the whole binding, and per-intake figures stay in the intake receipts.
5. **Withdrawal gap for rows that name a document.** Withdrawing a document does not yet reach rows of other documents, or
   rows of `corpus_scoped` tables, that name it. Measured: 1 relation row in the replay lifecycle (§4.3). This is open point
   §14.6 of the contract: a rev-4 rule, declared in the specification before any withdrawal, to drop or recompute such rows,
   never just null them. It is a known gap, not a 3.3 defect. Not implemented.
6. **Versions superseded within one intake are written.** This makes large segments PARTIAL and the binding large (§4.4).
   The fix, not done, is in the intake.
7. **No correction across intakes and no `undated` member occur in the pinned data.** These paths are covered only by
   synthetic tests.
