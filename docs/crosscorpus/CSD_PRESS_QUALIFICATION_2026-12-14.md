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
| Contract | `crosscorpus-scientific-dataset/v1`, draft text 3.3 (CO.RA.PAN `b84685d25`, with the §4.2 json-text correction), vector set 3. Text 3.3 was vendored during this qualification. States built before then carry manifests without the 3.3 layer fields (`admission_status`, `table`); the reader handles both |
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
| 5 | Incremental additions | PENDING: replay chain running (§4) | `replay_*` |
| 6 | Late documents | PENDING (replay chain) | |
| 7 | Corrections | PARTIAL so far: the full build carries 5 superseded versions (corrections as new versions). The replay chain is pending | `full-1_build` |
| 8 | Dedup and relation changes | PARTIAL so far: 2,552 relations over 1,432 subjects in full-1; per-intake relation changes pending (replay) | `full-1_build` |
| 9 | Single layer revision | **PASS**: §2.1 | `full-1_revisions` |
| 10 | Corpus-wide layer revision | **PASS**: §2.1 | `full-1_revisions` |
| 11 | Withdrawal and exclusion | PARTIAL so far: on the trial store (withdrawal: reader refuses, reduced reading lists 13 parts, verify reports WITHDRAWN_PARTS, intake and freeze refused). Exclusions: 13,358 rows in full-1. Withdrawal on the replay store is pending | `lifecycle_trial_dryrun`, `full-1_extra_information` |
| 12 | Compaction with historic resolution | PENDING: the trial store had no staging segments; to be run on a copy of the replay store | |
| 13 | Retirement in isolated stores | PENDING, as 12 | |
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

PENDING: the replay chain at ledger lines 38000 → 40000 → 42000 → 42500 → 42900 → 42950 → 42990 → 42996, with staging, is
running. This section will give, per intake:
- time;
- parts new and reused;
- bytes written;
- segment growth;
- catalogue growth;
- the incremental verify cost;
- a comparison of the final binding with full-1.

The lifecycle (compaction, retirement, withdrawal) will run on a copy of the final replay store.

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
- **Freeze:** about 11–14 s, writing the whole binding. Per-intake growth is pending (replay chain).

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
5. **`corpus_scoped` withdrawal gap.** Withdrawing a document does not yet reach rows naming it in `corpus_scoped` tables.
   This is addressed by the rev-4 proposal (`on_withdrawal` per table), not yet implemented in the reader.
