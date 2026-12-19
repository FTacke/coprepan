# The next larger acquisition (`in8`): a plan that is not armed (2026-12-19)

**Status: DRAFT, NOT ARMED.** No plan file was written to `config/intake/plans/`, no authorisation record exists, nothing was started.
This document recommends duration, budget and allocation; the plan, its digest and the authorisation record (a new `DIA`) are the
operator's acts. Run report: [`docs/agent-runs/2026-12-19_coprepan-acquisition-readiness-async-preservation.md`](../agent-runs/2026-12-19_coprepan-acquisition-readiness-async-preservation.md).

## 1. Basis (measured; label per line)

| Quantity | Value | Label |
|---|---|---|
| BODY words after `in7`, 20 countries | 17,248,117 = 43.1 % of 40,000,000 | measured (`in7` accounting, stock `20261218T233653Z`; Session E's stock may be newer: re-read it before arming) |
| deficit to 2,000,000 words per country (Q4) | 22,823,479 words; `ar` 0 | arithmetic on the line above |
| yield per item request | 335 BODY words (`in7`, whole wave); the 72 h wave `in5`: about 13.4 M words from 37,481 item pages (about 357) | measured, two waves; **not a forecast**: yield falls as the reachable stock is used |
| the reachable October and November stock | `in7` opened 18,622 words / 29 documents of them | measured; the reachable archives hold little: the amount that can still be reached is **unknown** |
| `in5` (72 h) protection limits as run | 20,000 requests per 24 h; 60,000 in total; 900 transport and 720 item requests per outlet; 1,000 transport and 800 item requests per origin; maximum use in any 24 h 17,489 | plan `in5`, receipt |
| `in7` (24 h) as run | 8,000 per 24 h; 7,700 in total; 500 / 400 per outlet; 550 / 450 per origin | plan `in7` |
| holds in force | `bo_opinion`, `hn_criterio`, `ni_despacho_505`, `py_noticias_cde` (access); `SH-2026-12-04-1` and `-2` (scientific; the outlets may still be acquired) | `config/monitoring/source_holds.json`; **not touched** |

## 2. Recommendation

* **Duration: 72 hours**, with the protection limits of `in5` unchanged (20,000 per 24 h, 60,000 total, the per-outlet and per-origin limits above).
  The per-outlet and per-origin limits are totals **per wave**; a longer wave under them would be a change of a publisher protection limit, which is
  not proposed. Within 72 h the arithmetic is this: 22.8 M words at 335 words per item request need about 68,000 item requests; a 72 h wave can
  make at most about 38,000 item requests (`in5`), i.e. about 12.9 M words **at the in7 yield** (arithmetic, not a forecast). One wave cannot close the
  deficit; whether a second is useful is read from the first wave's yield curve, not assumed.
* **Request budget:** the `in5` total of 60,000, not more. The 20,000 per 24 h suffice in volume (maximum use 17,489 in `in5`); the pace is the controller's
  (95 % of the hourly budget), not the ceiling. Do not raise a ceiling to chase a deficit.
* **Controller:** `intake-controller/6` with the preservation worker running before the first cycle (design §8.1); coverage-based allocation, the country furthest
  behind first, as in `/5`. The 4,000 + 1,000 per-origin and per-outlet limits bind the same way.
* **Derive:** `python scripts/derive_intake_plan.py --base config/intake/plans/in7-20261218-24h.json --intake-id in8-<date>-72h --controller intake-controller/6
  --duration-seconds 259200 --total-requests 60000 --requests-per-window 20000 --item-requests-per-outlet 720 --item-requests-per-outlet-hour 360
  --item-requests-per-origin 800 --transport-requests-per-outlet 900 --transport-requests-per-origin 1000 --items-per-outlet-cycle 360
  --backlog-items-per-outlet-cycle 360 --out <plan>` (a dry run on 2026-12-19 into a scratch file: 81 outlets, 128 channels, 20 countries; the file was not kept).
  Re-run it from the then-current `main` (registry, candidate rules and the `in7` baseline digest all changed on 2026-12-19; the new wave needs its own baseline).

## 3. Allocation

| Aim | How it is covered | State |
|---|---|---|
| the largest country deficits first | the controller's coverage ordering (furthest behind first) | exists; deficits (words to 2 M): `uy` 1.79 M, `cr` 1.79 M, `ni` 1.74 M, `bo` 1.62 M, `sv` 1.62 M, `cu` 1.49 M, `pr` 1.38 M, `mx` 1.38 M |
| October and November | the quarter-scope selector takes the backlog by month; since this run month-only URLs (`/YYYY/MM/`) are *plausible* and ranked by date evidence (`quarter.py`, `url_path_month`) | new, offline-tested; effect on yield **not measured** |
| newly qualified sources | in the derived plan (81 outlets include them); `mx_noroeste` has an allow rule since this run | new rule evidenced by 9 article URLs; its fit to the whole listing is **not verified** |
| `uy_el_telegrafo`, `pr_es_noticia` | selection repairs (month path; sitemap `lastmod` ranks candidates, never counts as a publication date) | `es_noticia`'s sitemap may carry no `lastmod`: unknown |
| `uy_diario_cambio` | stays `HELD_PUBLICATION_DATE`; no reliable date source; a request plan exists, **no request is made** | needs authorisation |
| avoiding concentration | the largest outlet's share of a country's BODY words is reported per wave (`intake_wave_accounting.py`); the per-outlet limits bind; `fair_clarify_slots` (a minimum share per outlet and at most half of the clarify slots to one) exists and is tested but is **not wired** into `intake_adaptive.cycle` | the wiring is a controller-allocation change; it is recommended for after `in8` has measured the clarify tier (the cause of the starvation is a hypothesis) |
| parallel preservation and scientific processing | the worker (receipts) and Session E's 15-minute tick; units after each apply step | designed and offline-qualified; **production proof is `in8` itself** |
| publisher protection | unchanged | verified by no change to the policy, plans or limits |

Countries whose growth depends on a held or blocked source: `cr` (`cr_la_nacion`, one hold; four outlets run), `uy` (`uy_ladiaria` BLOCKED by the access
policy; `uy_diario_cambio` HELD), `ni` (`ni_despacho_505` access hold), `mx` (`mx_noroeste`: 18 of 21 pages `access_unclear`, an operator question). The
words these countries can gain in a wave are bounded by that, not by the request budget.

## 4. Acceptance of the proof (read from the wave's own records)

`scripts/measure_async_gain.py --intake <id>` computes design §9's criteria 1 to 6 as PASS / FAIL / NOT_MEASURABLE from the intake's own records; the `in7`
baseline it compares with (longest wait before a first request 5,874 s, acquisition lost 15,708 s: measured in the `in7` receipt; the finalizer's about 3 h:
approximate) is labelled in its output and overridable. The wave's yield, the clarify tier and the concentration are read from `intake_wave_accounting.py`.

## 5. What the operator still decides (and nothing else)

1. **Arm `in8`**: name the plan, write its `DIA` record with the plan's digest, choose the weekday window (a weekday, outside CO.RA.PAN's quiet windows;
   not a weekend, when no maintenance runs).
2. **D-W5**: start the worker (and optionally register `scripts/install_preservation_worker_task.ps1 -Install`; the task is written, never run, logon trigger only).
3. Optional, not blocking: D-F1 (the finalizer's local audit, three hours in `in7`); Session E's D1 to D3; the three registry questions of CPD-0064
   (`mx_noroeste`, `pr_es_noticia` daily or not; `mx_chiapas_paralelo`; whether the profile reaches the pinned exchange and CSD tables).
