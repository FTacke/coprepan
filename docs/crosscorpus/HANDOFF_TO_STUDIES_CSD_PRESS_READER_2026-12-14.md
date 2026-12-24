# Handover to the studies repository: reading CO.PRE.PAN's CSD working states (2026-12-14, version 2)

**For:** the studies session building the corpus-neutral R/DuckDB reader (`panhispanic_studies`, branch `feat/csd-reader`).
**From:** CO.PRE.PAN, branch `arch/crosscorpus-dataset`.
**Status:** every state named here is a **working state**, not a release. Nothing is adopted, activated or cleared for any
use beyond reading for reader development. No data leaves this machine.

Version 2 replaces version 1 (same file, earlier commit). It adds:

- the full-stock state `full-1` and its reference values;
- the layer-revision states;
- the packages of `full-1`;
- the contract text 3.3 (vendored on 2026-12-15) and its reader rules.

Section 6 lists what is still to come.

---

## 1. Contract revision, branch, stores

| Question | Answer |
|---|---|
| Contract | `crosscorpus-scientific-dataset/v1`, **draft text revision 3.3, vector set 3** (CO.RA.PAN commit `6e1beef88`, with the §4.2 json-text correction, the §6.2 catalogue-form clarification, the §5/§6/§7 clarification of format, `seq` and `row_start`, the §6.1 `compacted_from` clarification and the §7 naming of manifest keys, with further binding entries allowed; bundle sha256 `38a5128ee82f25812af5af344318eda418d6a8e3ca52dc35358554b093dce398`).

**Manifest keys:**
- Every state named in this handover was frozen before the §7 names were fixed. Its manifest carries `binding_files {"<NAME>.parquet": sha256}`; §7 allows that only as our own pre-naming form.
- States frozen from now on carry `binding {NAME: {file, rows, sha256}}` (plus `GROUPS` for corpus-scoped tables).
- A table's document column is the `doc_column` of the release's `CORPUS_SPEC.json`. 3.3 was first vendored on 2026-12-15 at `b84685d25` (bundle `af7b52a9…a02c`), replacing 3.2 (`e3dc2e8d8`). It was re-vendored the same day at `d0cdde412`, `3eda709fe`, `b8e5b68cb`, `7295f1012` and `6e1beef88`. A reader checks every binding entry and refuses one it does not know; ours know `GROUPS`. Only text changed; the data did not, and every store named here already carries the v1 format value and a store-wide `seq`. CO.PRE.PAN status: `IMPLEMENTED_NOT_ADOPTED`. Manifests carry `contract_revision: 3`. |
| States and 3.3 | The states named here were frozen before 3.3 was vendored. Their manifests lack `layers.<l>.admission_status` and `table`; read `status` and the tables' layer lists instead. Our `csd_layers` does this. |
| Branch | `arch/crosscorpus-dataset`, latest pushed commit. |
| Catalogue form | §6.2: `segments/<sha>.json` (header with `parts_table {file, sha256, rows}` and `binds_common`) plus `segments/<sha>.parts.parquet`. The field names are those of the 3.3 §6.2 clarification. |
| Stores | Qualification stores in a session scratch area on this machine. They are **not durable** and not a shared location. The paths are in the message that announces this handover. Treat them as read-only; copy a state if you need it to persist. |

### 1.1 States you can read

| Store | State | What it is |
|---|---|---|
| full | `full-1` | **the full stock**: 29,633 members of the pinned ledger (42,996 lines), built from the native layer objects. 786 segments, 482,798,891 bytes, 50,675,025 rows (measured). |
| full | `full-1-core-subset` | `full-1` with `documents/core` re-issued under a new layer version for 100 members. Qualification scenario: same rows, new version. |
| full | `full-1-ner-all` | `full-1-core-subset` with `tokens/ner` re-issued corpus-wide. Same rows, new version. |
| package (whole) | `full-1` in `<package>/data` | INTERNAL BagIt + RO-Crate package of `full-1`, with the `corpus_scoped` tables carried. Results follow in the announcing message once measured. |
| package (subset) | `full-1` in `<package>/data` | INTERNAL package of kind **SUBSET**: 988 members (every 30th), no `corpus_scoped` tables. It is a test selection, **not an institutional clearance**. |
| trial | `trial-1`, `trial-1-core2`, `trial-1-ner2` | as in version 1 (200 documents). |

The trial package of version 1 was built before the 3.2 package kinds existed. Do not use it for new tests.

## 2. The corpus specification

The normative form is the `CORPUS_SPEC.json` inside every state's release directory (`releases/<state>/CORPUS_SPEC.json`,
its digest in the manifest). Read it from there, never from this text. Its source is `src/coprepan/csd/press.py`
(`spec_json`), spec name `coprepan-press-csd/1-dev`.

| | |
|---|---|
| document | `document_id` = the **document version id** (`{outlet_id}:doc:{work}:v:{version}`; *corrected 2026-12-24*, it read `{corpus}:…`). The press work id is the column `editorial_id`. |
| cluster | `country_id` + `publication_month`; `undated` is a value of its own. `publication_month` lies in the `publication_date` layer of `documents`. |
| anchors | natural keys: units `unit_id`, sentences `sentence_id`, tokens `token_id`. `documents` and `relations` anchor on `row_ix`. |
| tables | `documents` (release_wide), `units`, `sentences`, `tokens` (per_document), `relations` (release_wide, one part per subject document; `reuse`, text-reuse/2, PROVISIONAL), and the `corpus_scoped` tables `decisions`, `exclusions`, `outlets`. |
| JSON columns | typed `json` in `TYPES.json`, stored as JSON text |

Layer statuses are labels of this working specification, taken from the repository's records. They are not decisions.

## 3. Reader rules

### 3.1 Contract rules (both corpora)

- The manifest must be the one the registry's `RELEASE` event recorded, checked before any binding file is parsed.
- The binding files, `CORPUS_SPEC.json`, `TYPES.json`, `membership_sha256` and `registry_head` must hold. Any failure stops the reading.
- **§6.5 (text 3.3, implemented):**
  - A reader refuses a state whose `freeze_kind` is not `release` unless it opts in (`allow_working_state=True`).
  - It refuses an unknown `freeze_kind` even with that opt-in.
  - A `release` must carry `readings.release_decision {id, by, at}`.

  Every state above is a working state, so your reader must opt in. Our readers do: `connect(..., allow_working_state=True)`.
- **Text 3.3, further rules:**
  - SEGMENTS may list a segment once per bound layer version: deduplicate by segment id, and do not read again for
    PARTIAL rows a segment already read whole.
  - Epoch files: `epoch-<kkkk>.jsonl`, ordered by the parsed `k`; unpadded names are accepted.
  - The layer metadata of §3.5 is offered as `csd_layers`. Our columns: `layer`, `table`, `admission_status`,
    `versions_json`, `area`, `scientific_id`, `role`, `instrument_id`, `validation_status`, `validation_basis`.
  - A working-state chain continues under its previous specification unless a `spec_change` is declared.
- **Packages (§10, text 3.2):**
  - `data/` is a full store with exactly one state.
  - `package_derivation.kind` is `PACKAGED`, `MINIMISED` or `SUBSET`.
  - A SUBSET carries its own digests and a `selection` (members kept, tables left out, the decision).
  - A reader asking for the whole release (`whole_release=True`) **must refuse a SUBSET**.
  - Copy state (`COPY_ID`, `EVIDENCE.jsonl`) is never inside `data/`.

### 3.2 CO.PRE.PAN only

| Behaviour | Where |
|---|---|
| natural-key joins of stand-off layers (`document_id` + the table's anchor) | `views.py` |
| `relations`: a target may lie outside the state | spec |
| `corpus_scoped` tables: a revision-4 proposal; `GROUPS.parquet` and view `csd_groups`; no `_for_documents` macro. A reader that does not know the kind should refuse the state, not skip the table | `release.py`, `views.py` |
| packages leave `corpus_scoped` tables out unless asked (`--include-corpus-scoped`) | `archive.py` |
| withdrawal: fails closed unless the reader declares a reduced reading; withdrawn parts are then listed in `csd_withdrawn` | `views.py` |
| retired segments: parts read from their newest location, listed in `csd_relocated` | `views.py` |

## 4. Readers and queries

- **Python:** `coprepan.csd.views.connect(store_root, state, allow_working_state=True)` and `view_sql(..., root_placeholder="${PACKAGE}")`.
  **Change of 2026-12-15 (Phase III, branch only):** `connect` now also requires a current verification seal of the state on
  this copy. Either run `verify` on the copy first, or open with `verification="unverified"` as a second explicit opt-in:
  `connect(store_root, state, allow_working_state=True, verification="unverified")`. `view_sql` and R packages are
  unchanged; the seal gate is in the Python `connect` only. Details: `CSD_PRESS_CONTINUOUS_OPERATION_2026-12-15.md` §5.1.
- **R:** `scripts/csd_press_queries.R <views.sql> <root> <queries.sql> <out.json>`; R 4.6.0, duckdb 2.0.0, DBI, jsonlite.
- **Queries:** `scripts/csd_press_queries.sql`, nine named queries. The digest rule: each result row as `to_json`, joined by
  newlines in result order, SHA-256 computed inside DuckDB.

### 4.1 Reference values on `full-1` (measured)

Python 3.12.10 with duckdb 2.0.1 and R 4.6.0 with duckdb 2.0.0 gave the same digests for all nine queries. Source:
`docs/crosscorpus/csd_qualification/full-1_queries_{python,R}_2026-12-14.json`.

| Query | Rows | SHA-256 |
|---|---:|---|
| `documents_by_country_month` | 57 | `2fc8f51965a194f544cff6d7d35401c7d52f8546356e17f45bfe5e9db2c2fe55` |
| `counted_tokens_by_outlet` | 72 | `6d70694ba219f9f7cabf02675acb748e1087a2c392649b0f227d5651e57433e5` |
| `second_person_plural_per_million` | 32 | `c8fcbaadccdb9bafad5d567190b9d69170c15f50f8f3df12e279eba0f449c60f` |
| `upos_by_text_type` | 15 | `1e0e0443f6e06b6309c474a54658517067b474972de79246314d6dcc8452ecdf` |
| `entity_types` | 4 | `dac3e5191b6616c2579718f2841cd3356d7d6eaba2ce50aa76d92da93e908662` |
| `reuse_relations` | 6 | `6f672c9bc7adc83f9bc1dac8fb9d140fb4fd0bdf5a66a2e062d0288e16f5ae31` |
| `core_decisions` | 1 | `2f2993d3dd0923229a25e9cbcfb44c76e5f99da4f1fd24b67e964340256a8958` |
| `ledger_states` | 6 | `4827fe8136b404f4f0f02bc3fa4eea41bbb438b42a63658fde537aa6d8ae1c3e` |
| `first_ten_documents_tokens` | 6735 | `d715e8671a40a9ca356cae794d51f7c7a3b11052b3a8ab2c1307bebb8dc83c47` |

`full-1-core-subset` and `full-1-ner-all` give the same nine digests (measured). Only layer versions changed, not rows. A
reader test can use this: same digests across states, but different `binds` and `content_digest` per layer.

The SUBSET package gives equal R and Python digests for 8 queries. `ledger_states` fails in both readers, by design:
`decisions` is a `corpus_scoped` table, and a SUBSET leaves it out. Source:
`full-1_package_subset_queries_{R,python}_2026-12-14.json`.

### 4.2 Equivalence with the analysis export (measured)

The members of the 12-10 analysis bundle `coprepan-0000.9` read **byte-equal** from `full-1`, 0 missing:

| Table | Rows |
|---|---:|
| documents | 3,895 |
| units | 686,834 |
| sentences | 95,473 |
| tokens | 2,364,607 |

The 66 outlet lines of the bundle are equal too; `full-1` has 72. Source: `full-1_equivalence_2026-12-14.json`.

### 4.3 Findings that concern studies

- **Lemma of "ustedes".** The NLP layer lemmatises *ustedes* as *tú*. A lemma filter for second person plural therefore
  returns no rows. Our query selects by word form (see the header of `csd_press_queries.sql`). Whether that is the right
  filter is a scientific question for the studies; this text does not decide it.
- **Empty lemma.** One document's `tokens` carries an empty `lemma` and violates the analysis contract. The build excludes
  it, as `analysis_contract_violation`, listed in `exclusions`. The regular analysis export would fail on the same check.
- **Filters** the press studies will need (from the analysis contract):
  - `tokens.counted`;
  - `units.text_type`, or the denominator `crosscorpus-token-denominator/v2`;
  - the cluster columns;
  - `documents.outlet_id`;
  - `documents.core_decision`.

  Your study inventory decides which of these you need.

## 5. What to test in your reader

1. Open `full-1` with the working-state opt-in. Then open it without the opt-in: it must be refused.
2. Reproduce the nine digests of §4.1.
3. Open the SUBSET package with `whole_release` requested: it must be refused. Then open it without that request and
   reproduce the eight digests.
4. Across `full-1` → `full-1-core-subset` → `full-1-ner-all`: the digests are equal, but the bound layer versions differ.

## 6. To follow

- The replay chain: incremental states at ledger lines 38000 … 42996, built with staging. It is running now; its states
  and per-intake costs follow in a message.
- Lifecycle states on a copy of the replay store: compaction, retirement, withdrawal.
- Text 3.3 is vendored (2026-12-15). States frozen from then on carry the 3.3 layer fields.
