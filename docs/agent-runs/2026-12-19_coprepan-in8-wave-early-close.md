# 2026-12-19 — CO.PRE.PAN: the wave `in8-20261219-72h` (first production run of the asynchronous preservation worker), ended early by order, drained, finalised and disarmed (Session D)

```text
Status:              PASS for what ran and for the close-out: stopped by the stop path, backlog drained to 0, finalizer verification PASS, disarmed and read back on origin/main.
                     The wave is NOT a complete 72-hour wave: the operator ended it after 5 h 24 min of request time (3,815 of 60,000 requests) to replace it by a 48-hour wave on the optimised
                     controller. It does not claim: any scientific yield (words, stock, country balance are Session E's figures and report); that the worker is proven for a full 72 hours; that
                     the 295 packs are backed up (the weekday backup task is not yet run on them: every unit says backup_state NOT_YET).
run_started_at:      2026-12-19 16:06:36 (Europe/Berlin) arming; request phase 16:09:46; stop requested 21:30:38; controller ended 21:34:53; finalizer 22:24:30 to 00:35:21 (2026-12-20)
run_ended_at:        2026-12-20 00:36 (disarm commit c376ace on origin/main), report written afterwards
timezone:            Europe/Berlin
Kind:                operation (armed acquisition under delegated authorisation, then close-out) + measurement
EXTERNAL_API_USAGE = NONE (no external API). Publisher requests: 3,815 transport requests by the controller under DIA-2026-12-19-1 (plan `in8-20261219-72h`, policy canary/2026-10-10.1); none outside it.
                     PRESERVATION share: written by the supervised worker only (D-W5). No hold lifted, no access policy changed, no code or policy change while armed.
Branch / worktree:   ops/in8-72h-wave, worktrees/coprepan/in8-wave (nothing on it beyond main; it carries this report)
```

## 1. Brief

First: complete the acquisition readiness, then run the 72-hour wave `in8` as the first production proof of the asynchronous preservation worker (limits 60,000 requests in all and 20,000 in 24 hours; D-F1 kept;
no hold lifted). Later, while the wave ran: the operator ordered the receipt-throughput work (a branch, not applied while armed) and finally **"Warte nicht bis zum regulären Ende von in8"**: end the acquisition through
the stop path, work off every receipt, pack and unit, verify, finalise, disarm, then take over the optimisation and start a new 48-hour wave.

## 2. Result

| | |
|---|---|
| Armed / started | 2026-12-19 16:06:36 (arming commit 410a4b9, baseline 9ba4869, baseline sha `67032712d4506bad24799f00d2ef2da47d58534ed846dfa9417c10d95dd95de8`) |
| Request phase | 6 cycles (about 65 min each, request-saturated), **3,815 transport requests**, 3,018 item requests, **2,868 item pages 2xx**, 71 outlets with items; 0 errors, 0 restarts, no hold arose, `SHARE_NORMAL` throughout |
| Stop | `intake_operator.py stop` at 21:30:38; the controller finished its request and ended at 21:34:53 (status `STOPPED`, "a stop was requested") |
| Drain | 358 packs pending at the end of the request phase; worked off by the task's tick (about 8 packs a minute with the old code) until inbox 0 and receipts 0 at about 22:24 |
| Units | 6 exchange units (`acq1-*`, 72 / 646 / 626 / 691 / 648 / 185 items = 2,868, 295 packs), **all published in one burst at 22:24** (closed 21:24:22Z to 21:24:28Z), none earlier |
| Finalizer | 22:24:30 to 00:35:21 (7,846.8 s of timed stages), verification **PASS**, outcome `STOPPED` |
| Disarm | commit **c376ace** on origin/main (`external_acquisition disabled`), task removed (00:36:40), worker stopped with `--require-drained` (inbox 0, receipts 0), `readiness --phase post-disarm` READY |

Items by country (item requests, not words): pa 463, pe 272, co 266, uy 253, cl 211, mx 209, cr 159, py 152, pr 147, bo 121, ve 120, ec 117, cu 103, ar 101, sv 101, es 51, do 48, hn 47, ni 40, gt 37 (sum 3,018).

## 3. What the production run showed (`scripts/measure_async_gain.py --intake in8-20261219-72h`)

| Criterion (design 2026-12-19 section 9) | Verdict | Figure |
|---|---|---|
| 1 no cycle waits more than 120 s before its first request (except cycle 1) | PASS | longest 97.2 s (in7: 5,874 s); acquisition seconds lost 0 (in7: 15,708 s) |
| 2 the controller made 0 promotions | PASS | 0 RAW_PRESERVED without a receipt, 3,594 applied from receipts |
| 3 the finalizer's receipt carries `stage_seconds` | PASS | 7,846.8 s over 5 stages |
| 4 backlog at the end below an hourly budget, `derive_backlog` empty | PASS | 0 after the drain (the cycle starts: 57, 120, 181, 226, 235, 298) |
| 5 every RAW_PRESERVED has `applied_from_receipt` and `verified_by`; chain verifies; diagnose clean | PASS | 3,594, 0 without; recovery diagnosis PASS |
| 6 Session E's reader was run on a copy first | NOT_MEASURABLE | an external record of Session E |

The worker's own figures: 419 packs promoted, 7,839 s in all, median 18.3 s and maximum 29.2 s a pack; the acquisition never waited for a promotion.

## 4. Findings

1. **The worker removed the acquisition's wait on the share, but the controller's receipt takeover became the new limit.** `pre_cycle_seconds` 6.7, 39.6, 91.2, 96.4, 93.3, 92.4 (limit 120): the controller applied only about 10 receipts a
   cycle (start pass bounded to 45 s, `APPLY_CHUNK` 10, 3.9 s to 9.6 s a pack) while 55 to 60 packs were made, so the backlog grew by about 50 a cycle and **no unit was published during the run** (a unit needs all its packs applied).
   Cause (profile on an isolated copy): the same append-only files read again for every pack (26 ledger replays for 24 packs, identity tables, label table). Fixed on `perf/receipt-throughput-2026-12-19`
   (report `2026-12-19_coprepan-receipt-throughput.md`), not applied while armed (rule).
2. **The finalizer's three hours of in7 are explained**: 7,827.5 s of the 7,846.8 s are the recovery diagnosis (the local audit of all packs with the re-hash of the masters on the share, D-F1); reading the bodies back 9.7 s,
   the records and ledger 9.3 s, the units 0.2 s. The wave's size does not change this share much; D-F1 remains the operator's decision.
3. **Unit availability** in an early close is a burst: all six units appeared when the drain ended, 0 to 5 hours after their cycle. This is the baseline against which the 48-hour wave's units are measured.
4. **Request count**: the controller's state says 3,815; the request log has 3,520 distinct finished request ids for the wave's six runs. The 295 difference was not reconciled here (the controller's figure is the one used
   for the budgets, the larger one).

## 5. Scope kept

No hold lifted (`bo_opinion`, `hn_criterio`, `ni_despacho_505`, `py_noticias_cde`; scientific deferrals `co_el_nuevo_siglo`, `cr_la_nacion`), no policy or code change during the armed time, no new source, no backfill, nothing outside
the 78 outlets of the plan; Session E's tick read units only. 3,815 of the approved 60,000 requests are used; the next wave's budget counts them (see the report of `in9`).

## 6. Open

* The scientific yield of `in8` (words by country, month and outlet; stock effect) is Session E's report; nothing of it is claimed here.
* The units' `backup_state` is NOT_YET until the next backup run covers the 295 packs.
* The 295-request difference (finding 4).

## 7. Closing facts

* **Report published on `main`:** see the publish commit that carries this file.
* **Committed on:** `ops/in8-72h-wave`; no code changed in this run (the wave ran frozen code).
* **Merged into `main`:** the branch had nothing beyond main before this report; the report reaches `main` by `scripts/publish_run_report.py`.
* **Pushed:** with the publication.
* **Worktree removed:** after the publication (closed with `scripts/worktree_closure.py remove`).
* **Untouched:** holds, `config/acquisition_policy.json` (except the operator tool's arming and disarm commits), the registry, other plans and authorisations.
