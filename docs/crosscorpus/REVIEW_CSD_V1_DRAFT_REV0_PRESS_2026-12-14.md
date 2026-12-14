# Press review of `crosscorpus-scientific-dataset/v1` draft revision 0 (CO.RA.PAN, commit `e30c75869`)

**Status: REVIEW / PROPOSAL.** Reviewed text: CONTRACT.md §1–§14 and handover 2, read-only from CO.RA.PAN's worktree. Not run: its
code, its vectors and its CLI (no `pyarrow`/`duckdb` here; the wheels are not available as files). Findings are from reading the text
against the CO.PRE.PAN data model. Labels as in the handover: *measured*, *derived*, *scenario*.

## Verdict by section

| § | Verdict | Note |
|---|---|---|
| 3 identities (canonical JSON, part digest, bound part id) | **accept in principle** | independently reproducible with the standard library; vectors needed for our own check (not yet run) |
| 4 types, one registered type per column | accept | press value states are separate `<field>_state` columns, so null vs absent is not needed as a distinction |
| 7 release, withdrawal by omission | accept | matches our label-not-delete rule; the withdrawal *policy* stays open |
| 8 validation, 9 equivalence | accept | PROVISIONAL refusal and layer-version rules meet PR-4, PR-5 |
| 10 archive profile | accept as design | text in a package is gated by the open licence question (PR-12) |
| **5 cluster-pure segments** | **objection (A)** | see below |
| **12 directory source / source memo** | **objection (B)** | see below |
| **14.2 compaction** | **blocking for press (C)** | see below |
| 11 naming of `document_id` | **correction (D)** | see below |

## A. Cluster-pure segments multiply tiny segments at press cadence

§5 forbids a segment from spanning two cluster values; the press cluster is `country_id × publication_month`. One intake of the
72-hour wave carried about 120 documents per 15-minute tick [derived: 479 ledger rows per hour ÷ 4 ticks; documents, not ledger rows,
would be fewer] from outlets of many countries and, by publication date, of the current and sometimes the previous month. Segments per
intake = (table-layer pairs) × (cluster values touched). **Scenario, not measured:** 10 pairs × 20 clusters = up to 200 segments per
intake, of a few documents each, 96 intakes per day. That makes the segment catalogue and the hash-chained registry the dominant cost
(PR-1 again, one level up). **Proposal:** distinguish *staging segments* (written by an intake, may span clusters, bound as `PARTIAL`
or by part id) from *cluster-pure segments* (produced by compaction; what a release normally binds). The cluster rule then applies to
compaction output only.

## B. A growing `release_wide` JSONL source defeats the source memo

§12/§6 save intake cost when an unchanged source file is bound without reading it. The press analysis bundle is one release-wide file
per table (`tokens.jsonl` 2.0 GB, `units.jsonl` 0.5 GB [measured]) that **changes with every intake**, so the memo never hits and each
15-minute intake would re-read and re-hash gigabytes. The press needs an **incremental source**: either per-document files (the
`per_document` kind of §12, which the draft already has) or a *delta* source naming only new or changed documents plus a pointer to the
previous release state. **Proposal:** make delta intake (`--previous` + a manifest listing added/changed/removed `document_id`s)
a first-class, specified interface rather than a CLI flag, and let the press adapter read the layer objects directly, not the
analysis bundle. That adapter is corpus-specific and ours.

## C. Compaction must not break old bindings or double storage

The draft says releases bind part ids, not segments, and leaves compaction open (§14.2). A release lists segments in `SEGMENTS.parquet`;
if compaction replaces small segments, either every earlier release must be rebound (changing its manifest) or the small segments
stay forever and the data is stored twice. **Proposal:** a store-level, append-only **part → (segment, row range) index** that a
reader resolves; releases reference part ids and their `ALL`/`PARTIAL` mode only; compaction appends index entries and never touches
a frozen manifest; superseded small segments become retirable *after* a recorded retention decision (never automatically). Content
identity of part ids is unchanged because they do not depend on the segment.

## D. `document_id` in the dataset is our `document_version_id`

§2 is right that the unit of membership is `document_version_id`. In CO.PRE.PAN, `document_id` already means the *work* (URL-derived;
versions share it) and `editorial_id` in the analysis contract groups versions. The spec adapter must map dataset `document_id` :=
`document_version_id` and carry our `document_id` as an ordinary column. The contract text should avoid reading "document_id" as
a corpus's own term (a note in §2 suffices). Otherwise `earlier_version_of` and correction scenarios will be misread.

## Smaller points

1. §5 row-group rule (≥ 1 M rows): at current volume a (country, month) cluster holds on the order of 10⁵–10⁶ tokens
   [scenario: 18.9 M tokens in 72 outlets, mostly December, divided over about 20 countries]; the documents table is far smaller. Keep it
   a SHOULD for tokens and exempt small tables explicitly.
2. §8.4 pins: our natural pins per document are the extraction fingerprint, the NLP fingerprint and the scope version; they differ per
   document, which is fine since the rule is per document. Confirm that a pin may be absent for non-annotated documents (31 % of ledger
   rows carry a decision only, [measured]).
3. §6 `REGISTRY.jsonl`: one event per segment; at the volumes of A it needs a rotation or a summarising event. Fixity of the registry
   itself (anchor) is not specified.
4. §11 table column "CO.PRE.PAN": correct as a draft; add the ledger decision table as its own release-wide table (PR-9) and the
   relation table keyed by subject document, as agreed.
5. Stand-off layers over a *base* produced by a later extraction: a correction yields a new document version and therefore new parts of
   every layer; reuse across versions does not occur for the text-dependent layers, only for release-scoped readings.

## What I will not claim

No byte-equivalence, compression or timing result exists for press. The press qualification (panel from the typed bundle and the layer
objects) is blocked on the wheels and on a decision whether the press adapter reads layers or the bundle.
