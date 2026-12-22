# 2026-12-22 — CO.PRE.PAN: the 48-hour wave `in9b-20261220-48h`, closed, and the receipt-throughput proof against `in8`

```text
Status:              PASS for the wave and its close-out: ran to its deadline, drained, finalizer verification PASS (nine of nine checks), disarmed and read back on origin/main, worker stopped, readiness post-disarm READY.
                     The performance goal is met with one exception: criterion 1 (no wait above 120 s) FAILS in one of 46 cycles (493 s, section 4).
                     It does not claim: resilience against a real outage of the share (one short outage fell into a window without transfers); that the 47 units are backed up (every unit file says backup_state NOT_YET);
                     that the scientific yield is a forecast.
run_started_at:      2026-12-20 11:09:28 (Europe/Berlin), start of the intake
run_ended_at:        2026-12-22 17:20:27, removal of the scheduled task; report written afterwards
timezone:            Europe/Berlin
Kind:                operation (armed acquisition under delegated authorisation, close-out) + measurement
EXTERNAL_API_USAGE = NONE. Publisher requests: 19,909 by the controller under DIA-2026-12-20-1; none outside it, none after the deadline.
Branch / worktree:   ops/in9b-48h-closeout, worktrees/coprepan/in9b-closeout (this report only)
```

## 1. Brief

Operator order of 2026-12-19/20: end `in8` early, take over the receipt-throughput optimisation, run a 48-hour wave with at most 40,000 requests as the production proof, compare it with `in8`; no further acquisition
without a separate authorisation. Order of 2026-12-22: close the intake, then the consolidation, the second release and the Observatory (reported separately).

## 2. Result

| | |
|---|---|
| Request phase | 47 cycles in 48 h; the last request ended 2026-12-22 10:45 local, the deadline was 11:09 |
| Requests | **19,909 of 40,000** (15,202 item, 4,707 other); at most 11,668 in any 24 h (limit 16,185) |
| Fetched | **14,612 item pages 2xx** from 75 of 77 outlets in 20 countries; 0 controller errors, 0 restarts |
| Preservation | 18,803 of 18,803 answers with a body `RAW_PRESERVED`, all from the worker's receipts; 3,038 packs re-hashed on the share |
| Units | 47 of 47 published; 14,612 of 14,612 items processed, 0 units refused |
| Disarm | 11:09:08 local, commit 85ff171 on origin/main; task removed 17:20:27; worker stopped with `--require-drained` (0/0) |
| Finalizer | 12:36 to 17:19 local, 16,941.5 s of timed stages, of them 16,797.7 s recovery diagnosis |
| Hold | `cr_el_mundo` in the night to 22 December: the publisher answered 403. The controller stopped asking; 112 pages were fetched before. The hold is kept |

The budget was not the limit. From cycle 2 on, the time between the last answer of a cycle and the first request of the next adds up to 19.2 h: the cycles ran out of eligible candidates, above all at night, and waited for
the next hourly poll. A larger budget alone would not have fetched more.

## 3. Comparison with `in8`

| | in8 (5 h 24 min, old code) | in9b (48 h, optimised) |
|---|---|---|
| `pre_cycle_seconds` | 6.7, 39.6, 91.2, 96.4, 93.3, 92.4 | **median 4.6**, above 20 s in 5 of 47 cycles, maximum 96.7 |
| Receipt backlog at the cycle starts | grew every cycle: 57 to 298 | stable at about 65 outside the night window; up to 439 seen after it, worked off within about half a day |
| Applied while the cycle runs | not present | 1,792 packs in 8,458 s (4.7 s a pack) |
| Units published before the deadline or stop | 0 of 6 (one burst after the stop) | **42 of 47**, normally one a cycle |
| From a unit's last fetch to its publication | median 170 min (54 to 325) | **median 84 min** (55 to 458) |
| From publication to the last processed row | 91 min for all six | median 17 min (at most 386, night window) |
| Worker, seconds a pack | median 18.3, maximum 29.2 | median 24.1, maximum 93.4 |
| Cycle period | about 65 min | median 61.0 min (59.6 to 70.7) |
| Finalizer | 7,847 s | 16,942 s |
| BODY words per item request | 367.5 | 385.8 |

**Verdict:** the controller's takeover of the receipts is no longer the bottleneck, and the science sees the material during the wave. The limit has moved: outside the night window the backlog is one cycle's worth of packs, and
the worker itself became slower per pack (the share, shared with CO.RA.PAN's running batch).

**Memory** was not recorded by any component, so there is no comparison. Two single observations: a peer session saw about 10 GB of commit for the intake on 22 December; the finalizer's working set was 5.4 GB at 14:14.

## 4. Findings

1. **Criterion 1 fails once (cycle 47, 493 s).** The start pass explains 28 s. The rest coincides with a shortage of memory on the host: CO.RA.PAN's session reported 1.4 GB of free commit at about 10:22 local, and the CSD cycle
   that began at 10:12 took 1,183 s instead of a median of 78 s. That the shortage caused the delay is an inference from the timing. No request was lost to the budget; the cycle still ran its candidates.
2. **The night window of CO.RA.PAN (01:15 to 07:45) stops transfers, processing and units.** All 52 `BLOCKED` ticks of the scientific processing carry this reason. Both nights the backlog rose to about 400 packs. This is the rule, not a
   fault; it sets the longest latencies above.
3. **Share outage on 22 December, about 06:53 to 07:24:** VPN down, reconnected by the operator. The controller went on and lost nothing. The outage lay inside the night window, so it proves nothing about CPD-0068. The old
   `intake_operator.py status` could not run without the share.
4. **The finalizer took 4.7 h**, almost only for the recovery diagnosis, which re-hashes the masters on the share. It grows with the holdings and with the load on the share; meanwhile the intake holds the ledger.
5. **Two older intakes carry a FAIL** in `preservation_readback_and_fixity`: in5 (`pk1-pe_diario_uno-20261213-001`) and in7 (`pk1-cu_trabajadores-20261218-002`, `pk1-ec_el_comercio-20261217-000`), each `NotPreserved`. The present check
   accepts packs that hold only failed answers and therefore have no body on the share. Whether these three are such packs was not examined here.

## 5. Scientific yield

Stock 2026-Q4 from `20261220T090433Z.json` (before the start) to `20261222T153435Z.json`:

| | before | after | gain |
|---|---|---|---|
| Qualified BODY words | 18,357,347 | 24,221,986 | **+5,864,639** |
| Documents | 35,733 | 47,093 | +11,360 |

* **Decisions on the 14,612 fetched documents:** 11,368 annotated (77.8 %), 3,145 not CORE (21.5 %), 99 held for the publication date. CORE itself: 11,415 ACCEPT, 1,622 REJECT, 1,575 UNSURE.
* The annotated documents hold 5,870,958 words. The stock grew by 6,319 words and 8 documents less, because it counts one version of a document.
* **Largest losses** (documents without acceptance of all fetched): `co_semana` 506 of 595, `es_eldiario_es` 275 of 460, `hn_el_heraldo` 255 of 576, `es_el_correo` 228 of 254, `es_abc` 221 of 295, `co_el_espectador` 205 of 349,
  `ar_la_nacion` 177 of 224. `uy_diario_cambio`: 44 of 44 held, no usable publication date.
* **Smallest gains by country:** `ni` +18,442 (23 pages from two outlets), `uy` +91,072, `bo` +94,010, `sv` +130,997. For Nicaragua the wave shows a lack of sources, not of requests.
* The CSD press ran 215 cycles in this time, all `OK`.

The full balance by country and outlet belongs to the report of the consolidation.

## 6. For the next wave (recommendation, nothing started)

More hours or requests do not help where candidates are missing (`ni`, `uy`, `bo`, `sv`); further qualified outlets do. The outlets with the largest losses use requests without yielding corpus text; their allocation is a selection decision.

## 7. Verification

`preservation_worker_supervisor.py stop --require-drained`: STOPPED, inbox 0, receipts 0. `preservation_worker.py readiness --phase post-disarm`: READY. `measure_async_gain.py`: criteria 2 to 5 PASS, 1 FAIL, 6 NOT_MEASURABLE there
(Session E's reader proof is recorded in its report on `in8`). No code changed in this run, no test was run. The figures of sections 3 to 5 come from the receipt, the state, the unit files, the request log, the tick and cycle logs and the stock
snapshots, read once and read-only.

## 8. Closing facts

* **Committed on:** `ops/in9b-48h-closeout` (this report). **Published on `main`** with `scripts/publish_run_report.py`; pushed with the publication.
* **Untouched:** all access holds and scientific deferrals, policies, plans, the registry. External acquisition is disabled. No further intake is authorised.
