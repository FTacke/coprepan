# CPD-0053 — Regular scientific processing of new intake: versioned scope, ledger and refusals (INACTIVE)

| Field | Value |
|---|---|
| Date | 2026-12-04 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | implementation `IMPLEMENTED`; the scope itself is `INACTIVE` (validation debt: a real canary run through it). Nothing in production: the scope `scientific-processing/1` is `INACTIVE` and the regular run refuses; a **named** run (`--only <fetch ids>`) is possible for canaries and tests |
| Decided by | the operator's brief of 2026-12-04 (Session_E, §7): preparation only; activation after a real canary, a confirmed safe storage operation and the joint operational release |
| Kind | operations · scientific method |
| Execution | `config/scientific/processing_scope.json`, `src/coprepan/scientific_processing.py`, `scripts/scientific_processing.py`; `tests/test_scientific_processing.py` |
| Builds on | CPD-0048 (BODY), CPD-0049 (normalisation, NLP), CPD-0050 (interim rule), CPD-0052 (metadata provisional); the holdout register (CPD-0046); the preservation ledger and resource policy (CPD-0035, CPD-0051) |
| Run report | [`2026-12-04 CORE requalification, metadata and production readiness`](../agent-runs/2026-12-04_coprepan-core-requalification-metadata.md) |

## Context

The scientific path (CPD-0048 to CPD-0050) runs on named samples only. New intake (Session_D) needs a path that finds admissible,
safely stored documents by itself, never touches the holdout, does not annotate twice, and yields to CO.RA.PAN and to storage
operations — prepared now, activated only by the operator.

## Decision

1. **Eligibility** (detected automatically from the workspace): item fetches with a 2xx response, state `RAW_PRESERVED` in the
   preservation ledger, fetched from 2026-12-04T00:00Z; never a run the holdout register lists; a run protected only by its start
   time is eligible when the scope (or a named run) lists it in `allow_runs` on its owner's not-a-holdout declaration.
2. **Per document**: extractor 0.4.2 → `/4` and `/5` (interim rule) → editorial metadata as **PROVISIONAL** enrichment → scientific
   holds → NLP (CO.RA.PAN instrument) only with positive CORE; write-once layer store.
3. **Ledger** `<workspace>/scientific/processing.jsonl` per scope version: terminal states DONE_ANNOTATED, DONE_NOT_CORE,
   HELD_SCIENTIFIC, ESCALATED; FAILED is retried and escalates after 3 attempts. Idempotent and resumable: a document with a
   terminal row under the scope version is not processed again; a new scope version is a change decision, not a silent reprocess.
4. **Limits**: at most 500 documents per run, 6 threads, stops on PAUSE_IO and in quiet windows; CO.RA.PAN keeps priority through
   the shared resource policy.
5. `/5` is not adopted by this scope; it applies the interim rule only. Unqualified metadata stays provisional.

## Alternatives considered

- **Hook processing into the intake controller** — rejected: couples Session_D's acquisition to scientific failures; processing reads
  only what preservation has confirmed.
- **Reprocess everything on a scope change** — rejected: a broad reprocess is not authorized; a new version is a change decision.
- **Process every run after 2026-11-28 by default** — rejected: the holdout register protects them by start time; only a declared run
  is read.

## Not decided here (the operator's decision)

- activation (`status: ACTIVE`) — after the real canary, a confirmed safe storage operation and the joint operational release.
