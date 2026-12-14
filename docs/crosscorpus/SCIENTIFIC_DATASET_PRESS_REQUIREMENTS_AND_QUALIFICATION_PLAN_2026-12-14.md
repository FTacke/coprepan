# CO.PRE.PAN requirements, qualification panel and storage impact for `crosscorpus-scientific-dataset/v1`

**Status: PROPOSAL / WORKING DOCUMENT. Not a decision, not a specification.** Authority: none beyond `docs/STATUS.md` and the
decisions it cites. Lead architecture: CO.RA.PAN session "Session_Dataset & Release Architecture". Message 1 to that session:
[`HANDOFF_TO_CORAPAN_…_2026-12-14.md`](HANDOFF_TO_CORAPAN_SCIENTIFIC_DATASET_PRESS_REQUIREMENTS_2026-12-14.md).

## 1. Existing / decided / planned (press)

| Item | Class |
|---|---|
| layer objects (extraction, enrichment, NLP), ledger, typed export `typed-projection/2`, stock | **existing** (STATUS 2026-12-10) |
| `crosscorpus-analysis/v1` typed bundles, release contract draft revision 3 | existing locally; **not jointly adopted** |
| BODY extractor, text types, CORE `/5`, `text-types/2`, NLP instrument pin | **decided** (CPD-0048…0060) |
| metadata layers, `text-reuse/2` | existing; `PROVISIONAL`, partly qualified |
| any release, columnar store, Parquet reader, corpus export under a joint contract | **not existing** |
| historical backfill, human review layer, withdrawal mechanism, selection policy, licence/distribution of publisher text | **open** (operator / institutional); not designed around |

## 2. Press requirement catalogue (PR-n) for the shared architecture

| # | Requirement | Evidence |
|---|---|---|
| PR-1 | Binding granularity at segment / row-group level with per-document key statistics; no per-(document, layer) part | median 520 tokens, about 360,000 small layer files for about 30,000 documents |
| PR-2 | Anchors by natural key (`document_version_id`, unit/sentence/token id) **or** `row_ix`; contract offers both | identity doc, CPD-0003 |
| PR-3 | A correction is a new document version; nothing is edited; `earlier_version_of` relation; `editorial_id` grouping (open Q11) | identity doc |
| PR-4 | Layer identity includes layer version; two versions of a layer coexist (CORE `/4`, `/5`); a release binds one | STATUS 2026-12-09 |
| PR-5 | Per-binding `validation_status`; freeze refuses `PROVISIONAL` layers in a `release` | contract revision 3; STATUS |
| PR-6 | Corpus-scoped relation layer (`text-reuse`) with its own supersession rule; order-of-appearance semantics | analysis contract §5.6 |
| PR-7 | Date axis is publication date (state `unknown` allowed); acquisition and processing time are separate columns | quarter-scope/1 |
| PR-8 | Typed written text: `text_type`, `surface`, `tokens_words` in the base layer; no turn / speaker / diarisation columns forced on press | release r3 §8.1 |
| PR-9 | Ledger decision rows (including not-annotated: held, not-CORE, failed) are provenance of the dataset; each layer row carries the ledger digest | ledger states: 31 % of rows not annotated |
| PR-10 | Raw preservation stays native (WARC, sealed packs); dataset holds provenance pointers (`fetch_id`, `pack_id`, digests), never page bytes | AGENTS §10 |
| PR-11 | Forward-only: a new instrument version applies to new work; a corpus-wide re-annotation is an exception that must be representable, not routine | AGENTS §11 |
| PR-12 | No distribution of publisher text is implied; archive packaging of text is gated by an open institutional decision | STATUS §5 gates |

Common to both corpora (proposed): immutable content-addressed segments, manifest, layer/binding table, schema registry, freeze
validation, readers. Corpus-specific: layer spec and dependency graph, source adapter, partition key, relation-layer rules, consumer views.

## 3. Real data for qualification (identified; nothing copied)

All read-only from the workspace; no second working copy; no model run.
- **Panel A (shape):** typed bundle `work/session_e_continuous_2026-12-10/bundle_typed_projection_2` (2.6 GB JSONL, `tokens.jsonl`
  2.0 GB) — read in place, sample by outlet-stratified document ids (suggest about 3,000 documents, stratified by outlet and length
  decile; seed fixed in the script).
- **Panel B (layer objects):** the NLP and extraction artifacts of the same documents, to measure small-file overhead against
  segment form.
- **Scenarios** (all synthetic on the panel, nothing written to the workspace): daily batch intake (one acquisition unit); a late
  older-date batch; one correction as a new version; one layer revision (`/4`→`/5` CORE column set); one added relation set.
- **Measures:** parts/segments/metadata bytes per document, compression against JSONL, files per 10,000 documents, intake time,
  rows touched by a correction, query times (§2 of the handover).
Blocked until: pyarrow and duckdb wheels offline (operator transport) and CO.RA.PAN's directory-source CLI.

## 4. Effect on the planned storage development

The text of P1–P5 is **not in this repository** (only the preservation P-numbers of `crosscorpus-storage/v1`, a different list);
the operator's brief must supply it. From the measured census (run report 2026-12-10 §10) the assessment of *classes*:
- **Unaffected, stays:** preservation primary, backup, sealed packs, qualification evidence, decision ledgers, discovery log, models and
  pins. The dataset is a derived representation, never a second preservation.
- **Replaced in function by the dataset (candidates; nothing is deleted):** about 360,000 layer objects (extraction, enrichment, NLP)
  as the *read* form; typed JSONL exports (2.6 GB, regenerable) — only after a reproducibility proof (S8: NLP determinism is assumed,
  not shown) and a recorded decision.
- **Open dependency:** retention rules for layer objects after intake into segments cannot be set before the contract fixes
  segment immutability and the byte-level reconstruction proof; retirement of any artefact is a separate gated decision.
Recommendation for the later implementation order: contract and vectors → local qualification → columnar writer/reader for press →
only then storage consolidation of layer objects. Doing consolidation first would build a second store.

## 5. Open questions, owners

| # | Question | Owner |
|---|---|---|
| O1 | P1–P5 text and the deferred implementation order | operator |
| O2 | offline wheels for pyarrow 26.0.1 / duckdb 2.0.1; stack adoption | operator |
| O3 | part/row-range binding, relation-layer versioning, layer-version identity | CO.RA.PAN + joint |
| O4 | `editorial_id` key proposal (contract Q11) | CO.PRE.PAN (not yet done) |
| O5 | withdrawal/takedown mechanism; licence of publisher text in archive packages | operator / institution |
| O6 | NLP reproducibility check (S8) before any layer-object retirement | CO.PRE.PAN, separate authorised step |
