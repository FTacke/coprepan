# 2026-12-07 — CO.PRE.PAN 24-hour intake wave `in4-20261208-24h`

**Status:** `PARTIAL` — the wave ran, verified and disarmed cleanly; the yield was cut short by its total budget (below).

`EXTERNAL_API_USAGE = NONE` (no paid external model API). **Publisher requests: 8,000** (6,280 item, 1,720 other), all inside the
one authorised wave; none after its deadline. Nothing in CO.RA.PAN or panhispanic_studies was changed.

Briefs of 2026-12-07: "24-Stunden-Intake und operative Produktionsqualifikation" and "Erhebungsmaximierung, Quartalslogik und
24-Stunden-Intake"; instruction of 2026-12-08 to raise the total ceiling (see §6). Decision: [CPD-0056](../decisions/CPD-0056_quarter-scoped-collection-and-dynamic-intake.md).

## 1. What was done

| | |
|---|---|
| Replaced before arming | `in3-20261208-24h` and `DIA-2026-12-07-1` (never started) by `in4-20261208-24h` (`intake-controller/4`, sha256 `e8df0470…ced44`) and `DIA-2026-12-07-2` — one wave, not two |
| Code | `quarter.py` (quarter-scope/1, `8aaf18b`), `quarter_intake.py` and the `/4` cycle in `intake.py` (`cf2701a`); plan and record `035c19b`; full suite on the arming state: 2,444 passed (Session_E's merged state 2,480) |
| Arming | commit `9777e32`, baseline `2f1fb86`; started 2026-12-08T08:06:28+01:00 by the scheduled start task (07:40, all gates), deadline 2026-12-09T08:06:28+01:00 |
| Run | 24 cycles, 24 runs; the budget of 8,000 requests was exhausted in cycle 16 (2026-12-08T23:05Z); cycles 17–24 asked nothing |
| Finalisation | `COMPLETED`, verification `PASS` (7 checks), finalised 2026-12-09T08:27:40Z (the read-back of 7,403 bodies took 83 min beside the daily backup); disarmed cleanly, disarm commit `fb10fb7` on `origin/main`; scheduled task removed |
| After | spool drained (35 packs from the night, 0 left); incremental backup `BACKUP_VERIFIED` (13,616 objects) |
| Hand-over to Session_E | `coprepan_workspace/work/session_d_wave/handover_in4-20261208-24h.json` (outside git): run ids, every item answer with ledger state and quarter class; declared not a holdout |

Boundary semantics: the quarter is that of the original publication date as a calendar date in the outlet's time zone
(`quarter-scope/1`); Q4 2026 for every cycle of this wave (no quarter turn occurred).

## 2. Yield (§9, first group)

All numbers are the finalizer's (`receipt.json`, `measurement.json`) or the controller's cycle records, unless marked.

| Question | Answer |
|---|---|
| Unique candidates first listed during the wave | 25,779: 3,194 dated new inside the window, 15 new without a date, 803 undated at the first poll, 21,767 older than the window |
| Captured | 5,954 item answers; 5,850 answered 2xx; 5,834 technically usable; 5,951 `RAW_PRESERVED` |
| Of these, selected as | 5,716 `CURRENT` (5,480 by publication date, 236 by a date in the URL path) and 238 `UNKNOWN_PLAUSIBLE` (recent change, to be dated from the page) — all in tier *new*; selection log `selection.jsonl` |
| Quarter backlog captured | **0** — the budget was spent on new articles before any backlog budget existed |
| Already present before the wave | 4,933 candidates already requested in earlier runs, not asked again |
| Outside the quarter (not requested) | at the end 22,861 `EARLIER` (known older, never fetched); the future class was empty |
| Unclear dates (not requested) | 3,106 `UNKNOWN`, and 7,952 `UNKNOWN_PLAUSIBLE` not yet clarified (cycle-24 record) |
| Unprocessed new, and why | at the last asking cycle at least 135 known new candidates remained (a lower bound: the cycle's own count of 229 due, 94 asked); articles published after the budget ran out (23:05Z, 00:05 Berlin) were never discovered, because polls stopped too. The count of these is not known |
| Coverage per country (item answers 2xx) | ar 1,061 · bo 124 · cl 223 · co 388 · cr 186 · cu 62 · do 658 · ec 375 · es 557 · gt 270 · hn 98 · mx 16 · ni 42 · pa 295 · pe 334 · pr 187 · py 322 · sv 109 · uy 266 · ve 277 |
| Coverage per outlet | 71 of 77 outlets with at least one 2xx item; the most: ar_clarin 428 requested, ar_la_nacion 323, do_diario_libre 246; per-outlet detail in `measurement.json` |
| Six outlets without an item | ec_el_comercio: `robots.txt` unreachable (16 deferrals, 0 requests); the other five (hn_el_heraldo, pa_el_siglo, pa_panama_america, py_noticias_cde, py_ultima_hora): channels read (8–20 requests each), nothing due in the current quarter — their entries were undated, older or already requested (the per-outlet reason is not itemised by the measurement) |

**No claim of complete coverage of published articles is made:** the population of articles published in the quarter is not
evidenced. The statement is coverage of the *discovered* candidates that were classed current, and only up to the budget: after
00:05 Berlin nothing was discovered or asked.

## 3. Bottlenecks (§9, second group)

| Candidate | Finding |
|---|---|
| Transport budget (8,000) | **the binding limit.** Exhausted in cycle 16 of 24; with it the backlog stayed at 0 and the evening and night publications of the Americas were missed |
| Outlet and origin limits | not binding at the end: at most 464 transport calls for one outlet (ceiling 900) and one origin (1,000), 435 item requests (720). The hourly limit of 30 per outlet did bind in the first cycles (cycle 1: 1,373 new due of 3,003 listed) |
| Crawl delays, one request at a time | enforced by the fetcher throughout (10 s per origin, stricter crawl delays); not examined separately as a limit on yield, since the budget ended the wave first |
| Discovery limits | not examined |
| Processing speed | the preservation step of a cycle took 6–15 min (median about 14 min), once 27 min (cycle 7); a cycle about 55–70 min. The item window was never the limit, the budget was |
| No more candidates | no: 24,460 current-quarter candidates remained unrequested at the end |
| Holds | none new during the wave; the 25 holds in force at the start were kept; one `robots.txt` unreachable (ec_el_comercio) |
| Date uncertainty | 11,058 candidates unclassifiable or unclarified (3,106 + 7,952); the largest sitemaps carry no dates (py_ultima_hora 14,693 entries, hn_el_heraldo 1,888) |
| Storage | not limiting: 395 MB of packs in the wave; spool 35 packs overnight, drained |

## 4. Operability (§9, third group)

- **Preservation and backup:** direct to NEW_FS while the share gate was open; 35 packs spooled in the quiet window and drained
  afterwards; 7,403 of 7,403 bodies `RAW_PRESERVED` and read back; backup `BACKUP_VERIFIED`.
- **Accounting:** every request is counted from the evidence (`used_from_evidence`), including transport calls per outlet and
  origin; `budget_respected` `PASS`.
- **Resume:** the controller fell once (2026-12-08T15:08Z): Windows refused `os.replace` of `state.json` while another process
  held it open (the tick's own read, or this session's monitor reading the file every minute — not proven). The scheduled tick
  started a new process within 4 minutes; it resumed at 4,956 requests used with the original deadline; no data lost, no
  second budget. The interruption of requests lasted about 25 minutes. After that the monitor never opened the file.
- **Errors:** 1 on record (that fall). Answers by class are in the final report (7,292 × 200, 11 × 404, 13 failed transports);
  16 `robots.txt` deferrals, all of ec_el_comercio.
- **CO.RA.PAN coexistence:** at each of my reads of the advisory it was `SHARE_NORMAL`, `CONTINUE`, probe 0.7 s; no pause was
  needed. This is sampled, not continuous, observation. The daily backup ran beside the finalisation without incident.
- **Throughput and reserves:** 8,000 requests in about 16 hours, about 500 an hour; headroom remained in the cycle time, none
  in the budget.

## 5. Defects found (for the next controller version, none changes this wave's evidence)

1. **New-article reserve.** Articles published in the 24 hours before the start (3,003 at cycle 1) are tier *new* and bypass the
   backlog budget; they used the budget that later publications needed. Spread them, or reserve for the cycles to come first.
2. **Estimator.** `new_listed_since_last` counted the first polls' stock (2,209 in cycle 2), so the new-article reserve was
   overestimated for several cycles (no effect here, the budget was spent anyway).
3. **`state.json` replace** needs a bounded retry on `PermissionError` (Windows).
4. **`left_unrequested` for new** shows 0 in the cycle that hit the ceiling because refused candidates are popped from the
   list; they stayed due in the evidence. The count above is therefore a lower bound.
5. **Finalisation** read-back took 83 min for 7,403 bodies; it should not compete with the daily backup.

## 6. Instruction to raise the total ceiling to 20,000

Not applicable to the running wave: the budget is part of the pinned plan; a change blocks the intake, a record and a plan are
written once and one start per record. It ran on unchanged at 8,000 with its original end. The higher ceiling is prepared for
later intakes: [`in4-24h-20k_PREPARATION_2026-12-08.md`](../intake/wave/in4-24h-20k_PREPARATION_2026-12-08.md) and the draft plan
`docs/intake/wave/in4-24h-20k-draft_plan.json`. 20,000 is a ceiling, not a target. **No further intake is authorised.**

## 7. Recommendation for an autonomous quarterly intake (§9, last)

- Keep the quarter rule and the tiers; fix defects 1–4 before the next run, with a test each.
- Expect a standing backlog: 24,460 current-quarter candidates remained unrequested, about 49 hours of requests at this wave's
  rate of 500 an hour, before the new publications of those days. A recurring intake must be planned for that.
- Give date clarification a budget of its own and a date parser for undated sitemaps (11,058 candidates wait on it).
- Run the finalisation read-back after the daily backup, not beside it.
- Activation of any recurring acquisition remains the operator's decision.

## 8. Sibling sessions and git

- Session_E merged onto `035c19b` (`a42670f`) before the arming and left `main` untouched until "disarmed" (reported 2026-12-09).
- This run's report and the preparation of the 20,000 ceiling are published after the disarm; code state is on `main`.
- Commits: `8aaf18b`, `cf2701a`, `035c19b` (mine); arming `9777e32`, baseline `2f1fb86`, disarm `fb10fb7` (the operator
  tooling); the report and preparation follow.
