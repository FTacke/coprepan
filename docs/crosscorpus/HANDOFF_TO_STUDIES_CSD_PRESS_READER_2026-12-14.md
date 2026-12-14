# Handover to the studies repository: reading CO.PRE.PAN's CSD working states (2026-12-14, version 1)

**For:** the studies session building the corpus-neutral R/DuckDB reader (`panhispanic_studies`, branch `feat/csd-reader`).
**From:** CO.PRE.PAN, branch `arch/crosscorpus-dataset`.
**Status:** every state named here is a **working state**, not a release. Nothing is adopted, activated or cleared for any
use beyond reading for reader development. No data leaves this machine.

This answers the four questions of your message of 2026-12-14. Section 5 lists what is still to come.

---

## 1. Contract revision, branch, stores

| Question | Answer |
|---|---|
| Contract | `crosscorpus-scientific-dataset/v1`, **draft text revision 3.1, vector set 3** (CO.RA.PAN commit `c41b23804`; bundle sha256 `837b52eb2fcf7733ef29b2e4c0ac3f41f52a3493ea5ac5481cb0d033e9543487`). CO.PRE.PAN status: `IMPLEMENTED_NOT_ADOPTED`. Readable manifest revisions: 2 and 3. |
| Your vendored revision 2 | Our states are written under revision 3 (`contract_revision: 3`). Your reader needs the revision-3 manifest fields; see §3.1. |
| Branch | `arch/crosscorpus-dataset`. Read the latest pushed commit; the state ids below name their manifests. |
| Catalogue form | Yes, §6.2: `segments/<sha>.json` (header, hoisted binds) plus `segments/<sha>.parts.parquet`. |
| State labels | Every state is `freeze_kind: "working_state"`. Nothing named here is a release. |
| Stores | Qualification stores in a session scratch area on this machine. They are **not durable** (a cleanup can remove them) and not a shared location. The paths are given in the message that announces this handover, not here. Treat them as read-only, and copy a state if you need it to persist. |

### 1.1 States you can read now

| Store | State | What it is |
|---|---|---|
| trial | `trial-1` | the first 200 documents of the pinned ledger, built from the native layer objects (no relations: too few documents) |
| trial | `trial-1-core2` | `trial-1` with a revised `documents/core` layer (qualification scenario; same rows, new layer version) |
| trial | `trial-1-ner2` | `trial-1-core2` with a revised `tokens/ner` layer |
| package | `trial-1` in `pkg/data` | a physically minimised INTERNAL BagIt + RO-Crate package of `trial-1` with 100 of the 200 documents. `data/` is itself a conforming store; `data/views.sql` uses the root placeholder `${PACKAGE}` |

Full-stock states (`full-1`, about 29 thousand documents) and the incremental replay chain (`replay-<ledger line>`) follow;
see §5.

## 2. The corpus specification

The normative form is the `CORPUS_SPEC.json` inside every state's release directory (`releases/<state>/CORPUS_SPEC.json`,
read-only, its digest in the manifest). Read it from there, never from this text. Its source is
`src/coprepan/csd/press.py` (`spec_json`), spec name `coprepan-press-csd/1-dev`. A summary:

| | |
|---|---|
| document | `document_id` = the **document version id** (`{corpus}:doc:{work}:v:{version}`). The press work id is the column `editorial_id`. |
| cluster | `country_id` + `publication_month`; `undated` is a value of its own (`cluster_null`). `publication_month` lies in the `publication_date` layer of `documents`. |
| anchors | natural keys: units `unit_id`, sentences `sentence_id`, tokens `token_id` (`{dvid}:UNIT|SENT|TOKEN:{i}`); `documents` and `relations` anchor on `row_ix` |
| tables, kind, layers | `documents` (release_wide): `document` (base), `provenance`, `core`, `publication_date`, `metadata` (PROVISIONAL), `extraction`, `nlp` · `units` (per_document): `unit`, `block`, `unit_text` · `sentences`: `sentence` · `tokens`: `token`, `ner` · `relations` (release_wide, one part per subject document): `reuse` (text-reuse/2, PROVISIONAL) · `decisions`, `exclusions`, `outlets`: **`corpus_scoped`** (see §3.2) |
| JSON columns | typed `json` in `TYPES.json`, stored as JSON text (field metadata `csd_type=json`) |

Layer statuses are labels of this working specification, taken from the repository's records. They are not decisions.

## 3. Where our reader behaviour differs from CO.RA.PAN's

### 3.1 Revision 3 (both corpora; your vendored revision 2 lacks these)

- Before any binding file is parsed: the manifest must be the one the registry's `RELEASE` event recorded (`csd_manifest_sha256`, or `manifest_sha256` in older events).
- `contract_revision` must be readable.
- The binding files, `CORPUS_SPEC.json`, `TYPES.json` (`types_sha256`), `membership_sha256` and the `registry_head` must hold. Any failure stops the reading (fail closed).
- `<T>_for_documents(doc_ids VARCHAR[])` (§9) replaces any earlier document macro.

### 3.2 CO.PRE.PAN only

| Behaviour | Where |
|---|---|
| natural-key joins: stand-off layers join the base on `document_id` + the table's anchor (`unit_id`, `sentence_id`, `token_id`), not on `row_ix` | `views.py` `consumer` |
| `relations` is a `release_wide` table with one part per subject document, recomputed per state; its rows name `target_document_id`. A target may lie outside the state (`target_in_state`) | spec |
| `corpus_scoped` tables (`decisions`, `exclusions`, `outlets`): an extension proposed for revision 4 (`docs/crosscorpus/CSD_REV4_PROPOSAL_CORPUS_SCOPED_AND_TABLE_DELTA_2026-12-14.md`); `GROUPS.parquet` and the view `csd_groups`; no `_for_documents` macro; `_csd_doc_order` is -1. A reader that does not know the kind should refuse the state, not skip the table | `release.py`, `views.py` |
| packages leave `corpus_scoped` tables out by default | `archive.py` |
| withdrawal: a state binding parts of a withdrawn document fails closed unless the reader declares a reduced reading. Then those parts are left out and listed in `csd_withdrawn` (`table`, `layer`, `document_id`, `part_id`) | `views.py` |
| retired segments: parts are read from their newest available location and listed in `csd_relocated` | `views.py` |

The `undated` cluster changes nothing for a reader: it is a cluster value.

## 4. Readers and queries

- **Python reader:** `coprepan.csd.views.connect(store_root, state)` and `view_sql(..., root_placeholder="${PACKAGE}")`.
  The SQL is plain DuckDB SQL; R runs it unchanged.
- **R:** `scripts/csd_press_queries.R <views.sql> <root> <queries.sql> <out.json>`. It runs on R 4.6.0, duckdb 2.0.0, DBI and jsonlite, and needs nothing from Python.
- **Queries:** `scripts/csd_press_queries.sql`, nine named queries:
  - `documents_by_country_month`
  - `counted_tokens_by_outlet`
  - `second_person_plural_per_million`
  - `upos_by_text_type`
  - `entity_types`
  - `reuse_relations`
  - `core_decisions`
  - `ledger_states`
  - `first_ten_documents_tokens`
- **Digest rule:** each result row as `to_json`, joined by newlines in result order, SHA-256, computed inside DuckDB. Python and R results therefore compare exactly.
- **Reference values (measured):** for the package of `trial-1`, both readers gave the same digests for the 7 queries that run:
  - Python 3.12.10 with duckdb 2.0.1;
  - R 4.6.0 with duckdb 2.0.0.

  The digests are in `docs/crosscorpus/csd_qualification/package_trial-1_queries_{R,Python}_2026-12-14.json`. The two
  failing queries fail in both readers: the trial has no `relations`, and the package leaves `corpus_scoped` tables out.
- **Filters the press studies will need** (from the analysis contract):
  - counted tokens: `tokens.counted`;
  - text type: `units.text_type`, or the denominator `crosscorpus-token-denominator/v2`, where written text counts body only;
  - country and month: the cluster columns;
  - outlet: `documents.outlet_id`;
  - CORE: `documents.core_decision`.

  Your study inventory decides which of these you need. Nothing here decides a scientific question.

## 5. To follow (a second version of this handover)

- the full-stock state `full-1`, its verification, its byte equivalence with the analysis export of 2026-12-10, and the query
  reference values (R and Python) on it;
- the replay chain (incremental states at ledger lines 38000 … 42996) for reader tests across states;
- the paths of the stores, in the announcing message.
