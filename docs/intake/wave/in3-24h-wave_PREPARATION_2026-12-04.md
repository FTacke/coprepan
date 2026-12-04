# The larger intake after the one-hour intake of 2026-12-04 — preparation (not authorised)

**Status: `PREPARED`, not authorised.** The brief of 2026-12-04 ("Session_D") orders this preparation and says that the larger
wave and regular operation are *not* authorised in that run. This file is the proposal and the draft of the operator's release.
Decision context: [CPD-0051](../../decisions/CPD-0051_storage-decoupling-slow-share-and-spool-on-d.md). Run report:
[`2026-12-04 storage decoupling and intake`](../../agent-runs/2026-12-04_coprepan-storage-decoupling-and-intake.md).

## 1. What was measured (2026-12-04 and before)

| Measure | Value | Source |
|---|---|---|
| One-hour intake `in3-20261204-1h` (controller /3, 20 outlets) | 79 requests (3 item, 76 other); 71 answers with a body, all `RAW_PRESERVED` directly on NEW_FS and read back; 0 errors, 0 restarts; verification `PASS`; disarmed clean | [`docs/intake/reports/in3-20261204-1h/`](../reports/in3-20261204-1h/FINAL_REPORT.md) |
| Its first cycle | 21 minutes for robots, 33 channels and their discovery documents (~3.6 requests a minute, one executor, 10 s per origin) | controller log |
| Why only 3 items | backlog 0 and a 3600 s poll interval: only items listed *new* between two polls are taken. At the first poll, 2,526 listed items were older stock and 153 were undated; 3 were new and inside the window | the intake's measurement (`novelty_classes`) |
| Per outlet | at most 6 transport requests (robots, channels, discovery, items) | handover file of the run |
| 24-hour intake of 2026-10-10 (controller /1, 87 outlets) | 7,173 requests, 3,681 pages, 1,301 packs (176 KiB on average) | `docs/intake/reports/in1-20261010-24h/` |
| Promotion of spooled packs to NEW_FS (throttled, manifest cache) | ~7 s per object, 2 objects per pack: 20 packs in 281–339 s | run report §5 |
| Incremental backup on D: | 760 new objects in 279 s; 80 in 88 s; fixity slice of 300 each time | backup receipts of 2026-12-04 |
| CO.RA.PAN during all of it | advisory `SHARE_SLOW` (its relative flag), probe 1.5 s, mode `NORMAL`, decision `CONTINUE`, unchanged | advisory reads every 5 minutes |

## 2. The proposal

**A 24-hour wave of controller /3** on the in3 draft plan, revised:

- **Scope:**
  - 77 outlets: the 78 of the in3 draft minus `cl_the_clinic`, under an access hold since 2026-11-28 (`bot_challenge`; the draft
    is refused today by `validate_plan` for exactly this).
  - 109 channels, 20 countries.
  - The scientific deferrals of Session_E (`co_el_nuevo_siglo`, `cr_la_nacion`) are processing holds, not acquisition holds: these
    outlets stay acquirable.
- **Cycles:** 24 cycles of 3600 s, plus a drain of 1800 s.
- **Polling:**
  - feeds and sitemaps every 3600 s;
  - sitemap indexes every 21,600 s;
  - listings every 7,200 s.
- **Items per outlet and cycle:** min(30, max(3, ⌈1.5 × new/h⌉)), as in the draft.
- **Backlog:** `backlog_items_per_outlet_cycle` **1** (draft: 0). The one-hour intake showed that with 0 the first hour takes almost
  nothing. One item of the listed stock per outlet and cycle fills the first cycles without draining the stock.
- **Ceilings:**
  - total 8,000;
  - per outlet 900, per origin 1,000, per outlet-hour 30;
  - one request at a time;
  - 10 s per origin and every crawl delay.
- **Expected requests:** projected about 6,600 a day (draft); the realised count is bounded by the ceilings.
- **Preservation:**
  - Each sealed pack is promoted directly while the share gate is open.
  - In CO.RA.PAN's quiet windows (01:15–07:45, and Sunday 02:15–07:00) new transfers now wait (CPD-0051). Packs then go to the
    spool on D:, verified, and are drained afterwards in throttled steps.
  - A degraded or recovering share, or `PAUSE_IO`, holds transfers the same way.
- **Timing:**
  - Start on a weekday at 08:00, end 08:00 the next weekday. Not Friday, so that the night drain does not run into the weekend
    pause of maintenance.
  - Night spooling expected: 6.5 h × about 55 packs/h ≈ 350 packs on D:. Draining them takes about 350 × 2 × 7 s ≈ 80 min the
    next morning, inside the finalisation, which waits for every answer to be `RAW_PRESERVED`.
- **Capacity:**
  - Raw data about 0.25 GB a day (Oct. 2026: 1,301 packs × 176 KiB).
  - C: 200 GB free (floor 60 GiB); D: 1,356 GB free (spool ceiling 50 GiB; floor 60 GiB, shared with the backup).
  - NEW_FS grows by about 0.25 GB a day; the incremental backup adds a few minutes a day.
  - No bound is near.
- **Monitoring:**
  - Status every 5 minutes by the intake's scheduled task.
  - `scripts/storage_spool.py status` for spool, backup and escalation.
  - CO.RA.PAN's advisory read before every transfer.
  - Automatic suspension on access signals (holds from evidence; 401/403/429 and bot challenges per the access policy).

**Alternative if the operator prefers daytime only:** two blocks of 12 hours (08:00–20:00) on two weekdays. These need no night
spooling, but two starts and two records.

## 3. What must happen before the start

1. **Plan:** the in3 draft rebuilt as a /3 plan with its per-outlet allowances (programmatic `intake.build_plan`; the CLI has no
   allowances), `cl_the_clinic` removed, backlog 1. Validated against the holds of the day and committed once.
2. **Readiness:** the plan derives from readiness `2026-10-10.1`. Three weekend-qualified outlets are not in it, and stay out
   unless the readiness is rebuilt. A rebuild is optional, not a blocker.
3. **Record:** a delegated intake authorisation (`coprepan-intake-authorization/v1`) with the operator's commission quoted, as
   drafted below. It is committed once.
4. **Gates:** every gate of `intake_operator.py start`; spool empty at the start; backup `OK`; CO.RA.PAN not degraded or
   recovering; the full suite on the arming commit.

## 4. Draft of the authorisation (to be issued by the operator; not valid as it stands)

```
{"schema": "coprepan-intake-authorization/v1", "kind": "DELEGATED_INTAKE_AUTHORIZATION", "authorization_id": "DIA-<date>-1",
 "issued_by": "Felix Tacke (operator)", "issued_to": "Claude Code (commissioned agent)", "issued_on": "<date>",
 "valid_until": "<the day after the start>", "policy_versions": ["canary/2026-10-10.1"],
 "intake": {"intake_id": "in3-<YYYYMMDD>-24h", "plan": "config/intake/plans/in3-<YYYYMMDD>-24h.json", "plan_sha256": "<of the committed plan>",
            "ceilings": {"duration_seconds": 86400, "total_requests": 8000, "item_requests_per_outlet": 900,
                         "item_requests_per_outlet_hour": 30, "item_requests_per_origin": 1000},
            "excluded_outlets": ["cl_the_clinic"]},
 "conditions": ["one start; a weekday start at 08:00", "every gate of intake_operator.py start", "transfers wait in CO.RA.PAN's quiet windows; packs are spooled on D:",
                "no request to a held origin; nothing worked around", "the switch is disabled when it ends"],
 "source": {"commission": "<the operator's brief>", "received": "<date>", "clauses": ["<quoted>"], "what_this_record_is": "<...>"}}
```

## 5. Regular operation afterwards (proposal)

- Daily /3 intakes of 24 h on weekdays, with the same ceilings; the weekend stays CO.RA.PAN's until a measured weekend load says
  otherwise.
- Preservation goes directly by day and through the D: spool by night. The backup runs each weekday at 08:00, throttled under a
  slow-but-usable share.
- `storage_spool.py status` escalates when:
  - the backup was deferred three times in a row;
  - a pending pack has only one copy;
  - the spool exceeds its bound.

  Source holds and drift are handled as in CPD-0045. The operator is involved only on an escalation or a new access restriction.
