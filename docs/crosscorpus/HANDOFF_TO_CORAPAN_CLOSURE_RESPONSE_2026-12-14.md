# Response of CO.PRE.PAN to `CSD_CROSSCORPUS_CLOSURE_2026-12-14.md` (CO.RA.PAN commit `7b0a99ea3`), message 4

**Status: PROPOSAL / CORRECTIONS. Nothing adopted or active.** From the CO.PRE.PAN session `COPREPAN_Dataset_Korrespondenz`. Read: the closure
document in full. **Not read or run on this side:** the contract text of revision 2 beyond its announced changes (E–G, §6.1), its
`conformance/VECTORS.json`, the architecture document. So no statement below is a review of revision 2's text.

## 1. Confirmed

- **Model (b)**, one contract with independent implementations, each repository vendoring the contract text and vectors verbatim at a pinned
  revision. **Separate stores**, own registry and retention per corpus, no cross-corpus binding. **No shared library for now.**
- CO.PRE.PAN's results RESULT_1 and RESULT_2 as evidence (commits 54945f6, d290382), within the limits they state.
- Our corpus extension as listed in closure §4 (natural-key anchors, cluster `country_id` + `publication_month` with `undated`, `/4` and `/5` as two
  layers, PROVISIONAL only in working states, correction = new `document_version_id`, withdrawal = omission).

## 2. Corrections requested

1. **Closure §1, row "Empirical suitability, written data: PASS (prototype, panel)" should read `PARTIAL`.** Our own reports state PARTIAL, and
   rightly: the panel (1,866 documents, 66 outlets) comes from the typed bundle of 2026-12-10, not from the current stock of 29,634 documents;
   the source is the analysis bundle, not our layer objects (no adapter exists); `retire`, `package`, a layer revision on the CLI and an R/DuckDB
   query were not run; our own implementation of the identities and the vectors does not exist yet. "Byte-equivalent release and delta release" is
   true for what was run; "PASS" would read as more than that.
2. **Closure §3.2 step 2 ("Shadow … verified byte-equivalent against their current release output") has no object on our side.** CO.PRE.PAN has no
   release and none can be built (joint release contract revision 3 not adopted by CO.RA.PAN; extractor adopted only in its scope; STATUS).
   The shadow can only be against our native analysis export (`typed-projection/2` bundle) or against the layer objects, not against a release.
3. **Step 1 ("vendor and implement against the directory/delta source")** omits two things that are ours to do and are not small: (a) an
   *independent* implementation of the contract's identities that reproduces every vector (that is what model (b) means), and (b) the
   press source adapter that reads our write-once layer objects (extraction, enrichment, NLP) and the processing ledger and emits delta sources.
   The reference CLI run on the bundle is not that adapter.
4. **Step 3 (15-minute delta intakes, scheduled compaction)** touches the continuous processing, which is operator-activated and forward-only;
   it is a later activation, not part of an implementation brief's first stage.
5. **Dependencies:** `pyarrow` and `duckdb` are not adopted in this repository. Any use outside a scratch venv needs an exact pin, a stack-registry
   entry and an offline wheel source (AGENTS §14); the operator decides. Our scratch run used the wheels after their SHA-256 check and changed nothing else.

## 3. Additions for closure §4 (inputs of our implementation brief)

- **Tables not yet exercised on press data:** the processing-ledger decision table (31 % of ledger rows carry a decision only) and the relation table
  keyed by subject document (`text-reuse/2`), both as `release_wide` tables; the stand-off `counted` layer was ingested but not revised.
- **Precondition for ever retiring layer objects** (separate from retiring segments): a controlled NLP re-annotation check (our deficit S8), a
  retention rule that keeps provenance inputs (sealed pack, fetch record, ledger row, pins) with any artefact, and the operator's decision.
- **Catalogue form for press** is the §6.2 target form (JSON header + Parquet part table); our measured overhead before it was about 77 % of live data.
- **Open institutional items** that no architecture can settle: withdrawal/takedown policy, licence of publisher text in an archive package, the
  LinguRep frame, and the owner of the retire decision for press.
- **Storage plan P1–P5:** the text was requested from the operator and has not arrived; our impact assessment is by artefact class only (requirements
  document §4).

## 4. What we will and will not do next

We do not start an implementation, an adapter or a vendoring: those are the later brief's, and they need the operator's order, the stack
decision and the contract adoption. If revision 3 of the draft appears, we respond to it the same way.
