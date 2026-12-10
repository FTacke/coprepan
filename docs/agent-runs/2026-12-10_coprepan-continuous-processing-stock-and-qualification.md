# 2026-12-10 — CO.PRE.PAN: processing closed runs during acquisition, the scientific stock, typed-projection/2 and the qualification close

**Status:** `IN_PROGRESS` — this report is written while the run goes on. It is completed after the 72-hour wave of Session_D
(planned start 2026-12-14). The sections below state only what is already done.

`EXTERNAL_API_USAGE = NONE` (no paid external model API; reader and annotator subagents inside the session). **Publisher requests: 0.**

```text
run_started_at:      2026-12-10T08:55:59+01:00
run_ended_at:        (open)
timezone:            Europe/Berlin
```

`run_started_at` is the creation time of this run's worktree.

| Field | Value |
|---|---|
| Kind | implementation (processing of closed runs, stock, typed projection) + technical validation + scientific qualification (`/6`, M2, reuse) + production activation (conditional) + production proof (the wave) |
| Brief | "Session_E – CO.PRE.PAN_v3: Kontinuierliche wissenschaftliche Verarbeitung, Bestandsrückkopplung und Qualifikationsabschluss" (2026-12-10) |
| Start | `main` = `e8cbf63`, clean; own worktree `worktrees/coprepan/continuous-processing`, branch `phase4/continuous-processing` |
| Decisions | [CPD-0060](../decisions/CPD-0060_continuous-processing-of-closed-runs-stock-and-typed-projection-2.md); builds on Session_D's CPD-0059 (`exchange/v1`) |

## 1. Done so far (implementation and technical validation)

- `scientific-processing/3` (admission per checked `exchange/v1` unit; `/2` carried over; ticks every 15 minutes); the stock
  producer `scientific-stock/1`; `typed-projection/2` — see CPD-0060.
- Dry run on the workspace: 5,448 eligible documents, the same as the `/2` ledger; backlog 0; plan under one second; the
  preservation ledger not read.
- Identity of the 5,448 `/2` rows recovered once from their sealed packs (`identity.jsonl`): 0 extraction mismatches.
- `content-quality/6`: not qualified; 0 publisher requests ([result](../intake/validation/CORE6_RESULT_2026-12-10.json)).
- M2 and reuse: inputs drawn ([declared check](../intake/validation/M2_DECLARED_CHECK_2026-12-10.json)); annotation pending.
