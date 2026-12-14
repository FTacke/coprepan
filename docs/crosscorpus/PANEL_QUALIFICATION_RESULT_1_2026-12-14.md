# Press panel qualification, result 1 (2026-12-14): storage form, part granularity, intake, stand-off layer, queries

**Status: DEVELOPMENT MEASUREMENT. PARTIAL.** Not a conformance test of the CO.RA.PAN prototype (its CLI and vectors were not run), not a
decision, no activation. All figures are **measured on this panel, on this machine, 2026-12-14**, unless marked *derived* or *scenario*.

## 1. Panel and method

- Source (read-only): the typed export bundle `bundle_typed_projection_2` (`crosscorpus-analysis/v1`, state of 2026-12-10: 3,895 documents,
  66 outlets; **not** the 29,634 documents of the final stock — no export of that stock exists). Panel: up to 40 documents per outlet, ordered
  by SHA-256 of the document id (deterministic) = **1,866 documents** of 66 outlets, 323,108 units, 46,920 sentences, 1,167,823 tokens,
  22 clusters (`country_id` × publication month, `undated` own value). Panel copy: scratchpad only (about 1.3 GB JSONL), not in git.
- Tooling: `pyarrow` 26.0.1 and `duckdb` 2.0.1, installed from CO.RA.PAN's wheelhouse after the SHA-256 check against its handover 2 §5
  (both matched), `--no-index --no-deps`, into an isolated scratch venv; the production interpreter and the repository are unchanged.
  Writer: Parquet, zstd level 9, dictionary and statistics on, row groups of up to 1 M rows. Dict/list values stored as canonical JSON text.
- Scripts (not versioned, scratchpad): `panel_extract.py`, `panel_measure.py`. They write only below the scratchpad.
- Not measured: the CO.RA.PAN engine (parts, catalogues, registry), BagIt/RO-Crate, byte-equivalence of a reconstruction, any
  multi-release reuse, any model run, timings of a real intake, concurrency.

## 2. Results

**M1 — bytes by format (whole panel, one table)**

| table | rows | JSONL | gzip -6 | Parquet, one segment | Parquet, 22 cluster-pure files |
|---|---|---|---|---|---|
| documents | 1,866 | 1.99 MB | 0.11 MB | 0.11 MB | 0.32 MB |
| units | 323,108 | 252.7 MB | 3.48 MB | 0.76 MB | 1.28 MB |
| sentences | 46,920 | 31.7 MB | 1.06 MB | 0.74 MB | 0.99 MB |
| tokens | 1,167,823 | 991.0 MB | 40.5 MB | 13.2 MB | 15.2 MB |

Parquet is 3.1× smaller than gzip for tokens and 75× smaller than the JSONL. (Units and documents are dominated by repeated
`<field>_state` columns, which dictionary and run-length encoding remove.) Cluster purity costs 15 % in tokens and more in small tables at
this size (22 clusters over 1.17 M tokens, mean 53 k tokens per cluster).

**M2 — part granularity (the same panel)**

| | one segment (1 M-row groups) | one file per document | one segment, one row group per document |
|---|---|---|---|
| tokens | 13.2 MB | 37.6 MB (2.8×) | 33.1 MB (2.5×) |
| units | 0.76 MB | 16.3 MB (21×) | 11.7 MB (15×) |
| sentences | 0.74 MB | 12.8 MB (17×) | 9.4 MB (13×) |
| documents | 0.11 MB | 19.3 MB (183×) | 13.1 MB (124×) |
| files | 4 | 7,464 | 4 |

A part per document as a *file* or as a *row group* is clearly the wrong physical form for press; the part must be logical (agreed in
CO.RA.PAN's answer (i)). This confirms requirement PR-1 with a measurement.

**M3 — intake simulation (documents in publication-date order, 120 per batch = 16 batches, 4 tables)**

| form | segments | bytes |
|---|---|---|
| cluster-pure segment per batch and cluster (draft rev 0 §5) | 240 (mean 3.8 clusters per batch) | 20.8 MB |
| staging segment per batch (cluster-spanning) | 64 | 17.7 MB |
| after compaction into cluster-pure segments (M1, 22 clusters × 4 tables) | 88 | 17.8 MB (sum of the last M1 column) |

The contrast is 3.75× in segment count and 18 % in bytes between cluster-pure (20.8 MB) and staging intake (17.7 MB) at **this** panel. The compaction of
staging segments was **not run**; the 17.8 MB line is the directly written cluster-pure form (M1), shown as the size the compaction should reach. My earlier scenario of
up to 200 segments per intake (review point A) was an upper bound; measured 3.8 clusters per batch is lower, so for ten table-layers about 38
vs 10 segments per intake. Caveat: batches here follow publication date, real intakes follow acquisition units, whose cluster spread is
**not measured**. The objection A stands, with a smaller factor than assumed.

**M4 — stand-off layer: a revision of one column group (`counted` of tokens)**

| | bytes | share of the full tokens segment (13.2 MB) |
|---|---|---|
| stand-off keyed by natural `token_id` | 1.46 MB | 11 % |
| stand-off keyed by `(document_id, row_ix)` | 0.79 MB | 6 % |

A layer revision rewrites 6–11 % instead of 100 %. The natural key costs 1.8× the row-index anchor in this layer (the id strings are long);
dictionary encoding helps little as every id is unique. That is the price of PR-2 (stable keys) against the smaller anchor; the choice per
table (agreed) is right. Note: on press the row order of a version never changes after the version exists, so `row_ix` is also safe within a
version; the natural key matters for joins with external data (study populations, relations).

**M5 — queries (DuckDB, median of 3, warm cache, one thread count default)**

| query | Parquet | JSONL (`read_ndjson_auto`) |
|---|---|---|
| counted words per outlet and month (join documents) | 0.048 s | 0.529 s (11×) |
| top 20 verb lemmas, counted tokens | 0.026 s | — |
| all tokens of one document | 0.006 s | 0.448 s (75×) |

**M6 — a correction (one new document version)** touches exactly one document row, 106 unit rows, 15 sentence rows and 436 token rows in this
example (one panel document), i.e. one new part per (table, layer); nothing else is rewritten.

## 3. What this does and does not show

- It supports: columnar Parquet/zstd for press is much smaller and faster than JSONL; per-document files or row groups are not viable;
  stand-off layers pay off; a correction is one version of small rows; cluster-pure intake segments multiply segments (factor 3.75 here).
- It does not show: that the CO.RA.PAN engine meets byte-equivalence for press; behaviour at 29,634 or 77,000 documents; the metadata overhead
  of catalogue and registry (the question Q3 asked to measure *there*); the effect of real acquisition-unit order; layer-object
  (extraction/NLP artifact) comparison with the present 360,000 files — **not measured**, only the analysis bundle was a source.
- A panel of 1,866 documents is a **preselection**; larger measurements need agreement with CO.RA.PAN and a reason.

## 4. Next (dependent)

Hand over to CO.RA.PAN (result message); run its directory-source CLI on this panel once its delta source (B) and store index (C) exist; a
press adapter that reads the layer objects (not the bundle) is the corpus-specific work of the later implementation order.
