# Press panel qualification, result 2 (2026-12-14): CO.RA.PAN's CSD prototype CLI on the press panel

**Status: DEVELOPMENT MEASUREMENT. PARTIAL — the first press run of the shared engine; not a joint PASS.** Nothing active, no merge, no data
transfer. All figures **measured 2026-12-14** on this workstation unless marked *derived* or *scenario*. Builds on
[result 1](PANEL_QUALIFICATION_RESULT_1_2026-12-14.md) (own scripts, same panel).

## 1. Setup

- Engine: CO.RA.PAN's prototype, **commit `8430e5a5f`** (branch `arch/scientific-dataset-release-2026-12-14`, contract revision 1), exported
  with `git archive` into this session's scratchpad (their repository only read); run with `pyarrow` 26.0.1 / `duckdb` 2.0.1 in the scratch
  venv. Their working tree had further uncommitted changes at the time; only the named commit was run.
- Press adapter (corpus-specific, mine, scratchpad `build_press_source.py`, not versioned): the typed-bundle panel of result 1
  (1,866 documents of 66 outlets, state 2026-12-10) → `csd-directory-source/v1` with release-wide `documents` and **per-document files** for
  units, sentences and tokens (rows re-serialised in the CSD profile; source hash = hash of that serialisation). Spec:
  `coprepan-typed-projection-2/dev-0`, cluster `country_id` × `publication_month` (`undated`), natural-key anchors (`unit_id`,
  `sentence_id`, `token_id`), stand-off layers `metadata` (section/region/programme columns; **PROVISIONAL**, so a working state) and
  `counted` (tokens), base layers `document`, `structure`, `nlp`.
- Scenario: release 1 = the oldest 80 % of the panel by (date, id) = **1,492 documents**; release 2 = delta source (`csd-delta-source/v1`):
  **374 documents added, 1 withdrawn** (omission), written with `--staging`; then `compact`.
- Not the final stock: the source is the bundle of 2026-12-10 (see result 1). Layer-object source adapter **not built**.

## 2. Results

| Step | Measured |
|---|---|
| ingest release 1 (cluster-pure, 6 table-layer pairs) | 8,952 parts, 2,227,380 rows, 4,476 source files read, **90 segments, 16.69 MB**; total 17.8 s, of which the one-time type survey 9.0 s |
| byte-equivalence release 1 | `all_equal = true` for documents, units, sentences, tokens (1,492 / 268,371 / 38,747 / 958,639 rows); verify 6.5 s |
| delta intake release 2 (staging) | 3.0 s; **only the delta's 1,122 source files read**; 2,244 parts new, **8,946 parts carried from release 1 without reading anything**; **6 staging segments, 3.34 MB** |
| compaction (staging + cluster segments → cluster-pure) | 96 → 90 segments, 20.03 MB → 19.85 MB, 5.5 s; no frozen manifest touched |
| byte-equivalence release 1 **after** compaction | `all_equal = true` (same row counts) |
| byte-equivalence release 2 (delta + withdrawal + compaction) against the full expected state | `all_equal = true` for all four tables (1,865 documents; 322,905 / 46,913 / 1,167,529 units / sentences / tokens) |
| registry | no problems (`registry_problems: []`) |

Derived: the delta rate is about 8 ms per added document (3.0 s / 374), so a 120-document intake would take roughly 1 s *if* the fixed
cost does not grow with store size (not shown; the store holds 2 releases only).

**Metadata overhead (the Q3 question), measured on disk after the compaction:**

| | bytes |
|---|---|
| live segment data (release 2, 90 compacted segments) | 19.85 MB |
| all segment objects incl. superseded small segments, not yet retired | 37.10 MB (the old segments stay until a recorded retirement decision) |
| segment catalogues (`segments/*.json`) | 6.57 MB |
| source memo (`SOURCE_MEMO.jsonl`, optional) | 8.67 MB |
| registry (`REGISTRY.jsonl`) | 0.21 MB |
| release manifests | 0.23 MB |

At about 249 rows per part, catalogues alone are about 33 % of the live data, and memo plus catalogues about 77 %. The engine's own figure
`metadata_bytes` is 12.5 MB for 20.0 MB of segments after release 2 (62 %). **For press this is the limiting inefficiency of the draft**, not
the Parquet data. *Scenario, not measured:* at about 240,000 parts (30,000 documents × 6–8 table-layer pairs) the JSON catalogues would be
of the order of 100–150 MB; their form (one JSON per segment listing every part with its `binds`) is not a columnar index.

## 3. Findings and proposals to CO.RA.PAN

1. **A–D are confirmed working on press data**: staging intake, delta source, location index through compaction, byte-equivalence kept for
   old and new releases, withdrawal by omission. Their synthetic tests are matched by a real press panel.
2. **E (new): catalogue and memo overhead.** Proposal: store the catalogue's part table as Parquet (`part_id`, `document_id`, `rows`,
   `row_start`, `anchor`, `binds` columns with the layer constants hoisted to the segment header), and make the source memo optional *and
   compactable* (it is redundant once a delta source is used). Decide before v1; this is a press-visible cost and will also grow with
   CO.RA.PAN's parts.
3. **F (new): compaction doubles storage until a retirement decision** (37.1 MB vs 19.9 MB live). That is by design (decision-gated, nothing
   deleted) but belongs in the retention rules of both repositories (storage plan, CO.PRE.PAN's P1–P5 text still missing).
4. The 9 s type survey at first intake is one-time per column set; a registered schema (`TYPES.json`) should be shippable with a spec so that
   a first intake of a new corpus does not survey.

## 4. Not shown

CO.PRE.PAN's full volume (30,000 documents; a larger panel only with agreement); intake from layer objects (the real adapter); real
acquisition-unit batches and their cluster spread; a layer revision on the CLI (the stand-off `counted` layer was only ingested, not revised);
the `retire`, `package` (BagIt/RO-Crate) and R/DuckDB views paths (the views file was written, no query run); concurrency; a recorded decision
for retirement; any statistical comparison with the present 360,000 layer files.
