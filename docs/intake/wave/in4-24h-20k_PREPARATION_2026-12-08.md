# A 20,000 total transport ceiling for future intakes — preparation (nothing armed, nothing activated)

**Status: `PREPARED`.** The operator wrote on 2026-12-08, during the wave `in4-20261208-24h`:

> Der Operator autorisiert die Erhöhung des Gesamtbudgets der laufenden 24-Stunden-Welle von 8.000 auf 20.000 Transport-Requests.
> […] Falls sicher und regelkonform möglich, setze die Erhöhung unmittelbar um und dokumentiere sie. Andernfalls lasse die
> laufende Welle unverändert weiterlaufen und bereite das erhöhte Budget für den künftigen Dauerbetrieb vor.
> 20.000 Requests sind eine Sicherheitsobergrenze, kein auszuschöpfendes Soll.

## 1. Why the running wave was not changed

The total ceiling is part of the plan, and nothing allows a plan to change under a running intake:

| What holds the ceiling | Effect of a change |
|---|---|
| `scripts/intake_operator.py` `permission()`, read before requests: the plan file and every file the baseline pins | the intake stops (`BLOCKED`) |
| `intake.run`: the plan must be the plan of the state file | refused |
| `code_unchanged`: after arming only `docs/` may change | the controller is not resumed |
| the authorisation record and the plan are each committed exactly once; one start per record | no amendment; a new start is a new intake |

Ways around this (editing the state file or the pinned baseline, patching the running process, stopping and starting again) would
break the frozen conditions or reset the intake, which the instruction excludes. The wave runs on unchanged: 8,000 requests, the
original end.

## 2. What is prepared

- Draft plan [`in4-24h-20k-draft_plan.json`](in4-24h-20k-draft_plan.json): the wave's plan with **only** `total_requests` raised
  from 8,000 to 20,000. Unchanged: 900 transport requests per outlet, 1,000 per origin; item requests 720 per outlet, 800 per
  origin, 30 per outlet and hour; one request at a time; 10 s per origin and crawl delays; quarter scope; holds; CO.RA.PAN first.
- No code change is needed: the controller reads the ceiling from the plan, and its backlog budget grows with it by itself.
- 20,000 is a ceiling. The controller asks only what is due; it does not fill the budget.

It is a draft outside `config/intake/plans/`. A future intake needs its own plan (built against the holds and the registry of that
day) and its own authorisation record with the ceiling 20,000. **No further intake and no permanent acquisition is authorised by
this file.**

## 3. To settle before a future intake

1. **What counts as new.** `intake-controller/4` treats everything published in the 24 hours before the start as new and asks it
   without a budget. In this wave that was 3,003 candidates at the first cycle, which leaves no reserve for later publications
   when the ceiling is tight. With 20,000 this weighs less; whether such articles should be spread over the cycles is to be
   decided from the wave's measurements.
2. **Load at the higher ceiling** (preservation time per cycle, night spool, duration of the drain) is measured by no run yet.
