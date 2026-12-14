# 2026-12-14 — CO.PRE.PAN contribution to the joint scientific dataset architecture (session `COPREPAN_Dataset_Korrespondenz`)

```text
Status:              PARTIAL — first working segment; the run is open for further correspondence
run_started_at:      2026-12-14 (first clock reading in this session; start time not recorded to the minute)
timezone:            Europe/Berlin
Kind:                diagnosis + requirements + correspondence (no implementation, no validation, no activation)
EXTERNAL_API_USAGE = NONE
Branch / worktree:   arch/crosscorpus-dataset, worktrees/coprepan/crosscorpus-dataset (start: main 5389d87)
```

**What PARTIAL does not claim:** no joint architecture decision, no empirical qualification, no PASS of the shared contract.

## 1. Scope actually done

Preflight (AGENTS, STATUS, release/identity/crosscorpus indices, run report 2026-12-10 §9–10); read-only reading of CO.RA.PAN's
`sci-dataset-arch` worktree (report, `spec.py`) and of its handover 1; read-only census of the workspace ledger and layer
directories (`census.py`, scratchpad, no writes); press requirement catalogue; panel identification; storage-impact assessment; message
1 to CO.RA.PAN. Not done: any prototype, Parquet/DuckDB measurement, directory-source run (pyarrow and duckdb not installed; CO.RA.PAN's
CLI not yet published), P1–P5 evaluation (text not found in the repository).

## 2. Sources

`docs/STATUS.md` (1–425 read), `docs/release/INDEX.md`, `docs/identity/INDEX.md`, `docs/crosscorpus/ANALYSIS_CONTRACT.md` §5–6,
`docs/crosscorpus/INDEX.md`, run report 2026-12-10 §9–10, `src/coprepan/analysis_export.py` (symbols), `layer_store.py`; read-only:
CO.RA.PAN `docs/agent-runs/2026-12-14_canonical-scientific-dataset-release-architecture.md`, `scientific_dataset/spec.py`, handover 1.

## 3. Results (measured 2026-12-14, read-only)

42,996 ledger rows; 29,423 annotated non-reused documents of 72 outlets; tokens per document median 520 / p95 1,402 / p99 2,376 / max
14,574; BODY words median 415 / p95 1,166; layer files extraction 142,572 (1.46 GB), enrichment 128,961 (341 MB), NLP 88,911 (8.67 GB).
Details and labels in the handover and the requirements document.

## 3a. Later in the run (same day)

Handover 2 of CO.RA.PAN read; contract draft rev 0 reviewed from the text ([review](../crosscorpus/REVIEW_CSD_V1_DRAFT_REV0_PRESS_2026-12-14.md): objections A–C, correction D; CO.RA.PAN
takes them into its prototype, answer announced as handover 3). The operator ("Fortfahren") allowed the wheel install: `pyarrow` 26.0.1 and `duckdb` 2.0.1 from CO.RA.PAN's wheelhouse,
SHA-256 of both matched handover 2 §5, installed `--no-index --no-deps` into an isolated scratch venv (production interpreter and repository untouched). A panel of 1,866 documents (66 outlets)
from the typed bundle of 2026-12-10 (not the final stock) was measured: [result 1](../crosscorpus/PANEL_QUALIFICATION_RESULT_1_2026-12-14.md). Headline: tokens JSONL 991 MB → Parquet/zstd 13.2 MB (gzip 40.5 MB);
per-document files or row groups 2.5–183× larger; cluster-pure intake 3.75× more segments than staging; stand-off layer revision 6–11 % of the tokens segment; queries 11–75× faster than JSONL.
Not run: CO.RA.PAN's CLI and vectors, compaction, layer-object comparison. Scratch data (about 1.3 GB panel, about 0.4 GB outputs) remain in the session scratchpad, outside git.

### 3b. CSD CLI on the press panel (handover 3, engine commit `8430e5a5f`)

[Result 2](../crosscorpus/PANEL_QUALIFICATION_RESULT_2_CSD_CLI_2026-12-14.md): 1,492-document release 1 and a delta release 2 (+374, −1) through CO.RA.PAN's prototype with a press
adapter of mine (scratch): byte-equivalence `all_equal` for release 1 (before and after compaction) and release 2 (delta + withdrawal + compaction); delta intake 3.0 s reading only the delta
(8,946 parts carried unread); compaction 96 → 90 segments; **catalogues + memo are about 77 % of the live segment data** (new finding E, proposal: Parquet catalogue, optional memo).
Status of this part: `PARTIAL` (panel of the 2026-12-10 bundle, no layer-object adapter, no retire/package run). The engine stays CO.RA.PAN's; nothing of it is adopted here.

### 3c. CO.RA.PAN's decision on E–G (message; contract draft revision 2, CO.RA.PAN commit `1f2379747534e4bb1b1180f14060a00d59bf5094`, pushed on its branch, not merged; **announcement, the contract text of revision 2 was not read here**)

Correction announced with that commit: a cluster that already consists of exactly one input segment is not rewritten (output byte-identical, same SHA); it appears as `unchanged_inputs` and is not retirable.

(E) accepted as §6.2: catalogue as JSON header plus Parquet part table, segment-constant binds hoisted, form not part of identities; the source memo is OPTIONAL, compactable, dispensable
(CO.RA.PAN's own ratio: 31.4 MB catalogues + 36.9 MB memo against 1,355 MB segments, about 5 %; so no implementation there, the target form for press). (F) accepted: every retention rule MUST say when
compacted inputs are retired, by operator decision, never automatically (§6.1); on CO.RA.PAN data 420 → 211 segments in 31 s, 321 inputs retired, the full release stays byte-identical.
(G) implemented: `ingest --types TYPES.json` registers types beforehand and skips the survey (§4.3). Note for a retire test: a cluster with a single input yields a byte-identical segment and a retire of it is
refused; leave such segments out of the retire list. The press-side consequence (Parquet catalogue as the press target form, retention decision owner = operator) is open work for the implementation order.

## 4. Documents

- [handover 1 to CO.RA.PAN](../crosscorpus/HANDOFF_TO_CORAPAN_SCIENTIFIC_DATASET_PRESS_REQUIREMENTS_2026-12-14.md)
- [requirements, panel, storage impact](../crosscorpus/SCIENTIFIC_DATASET_PRESS_REQUIREMENTS_AND_QUALIFICATION_PLAN_2026-12-14.md)

## 5. Correspondence

Message 1 sent to `corapan-0e` (CO.RA.PAN's session) with the handover path. Reply from CO.RA.PAN (message, content not yet in a versioned file; binding answers announced with its handover 2): our five core points go into the
shared core; (i) a part becomes a logical concept inside a segment, binding compact (whole segments as ALL, document rows only for partly
bound segments), anchor and binds checks at freeze over the segment catalogue; (ii) a corpus-wide relation layer is partitioned by subject
document, a late older document creates new parts only for affected subjects in a new segment, the new release rebinds; (iii) layer identity
is (layer, layer_version), `/4` and `/5` side by side, `validation_status` in the binding, PROVISIONAL refused at freeze; anchor kind per table
(`row_ix` or natural key); cluster key corpus-specific; compaction a defined content-addressed operation. Directory-source format, CLI and wheel
list (file names, SHA-256) follow in handover 2; wheel transport stays an operator decision. **These are announcements, not yet contract text.**

## 6. Operator decisions and inputs needed

O1 text of P1–P5 and the deferred implementation order; O2 offline wheels pyarrow 26.0.1 / duckdb 2.0.1 (stack adoption is a recorded
decision); O5 withdrawal mechanism and licence of publisher text. Joint questions O3/O4 and S8 in the requirements document.

## 7. Closing states

Report published on `main`: **yes**, on the operator's instruction of 2026-12-14 (docs-only commit via `scripts/publish_run_report.py`; not a merge of the branch; `main` itself not pushed by this run).
Changes committed: on `arch/crosscorpus-dataset`. Merged into `main`: no. Branch pushed: yes, `origin/arch/crosscorpus-dataset`, on the operator's instruction. Worktree removed: no (kept for the joint work). Untouched: reference repositories (read-only reads
only), Session D processes, workspace data (census only read), network.
