# Qualification import: amendment 1 (2026-12-19, second Session E run)

Amends [`qualification_import_design_2026-12-19.md`](qualification_import_design_2026-12-19.md). Status unchanged: **PROPOSED, nothing activated, no unit written.**

## 1. What the operator's brief of the second run changes

The brief ("Aufnahme wissenschaftlich geeigneter Artikel aus den drei im vorherigen Bericht identifizierten Qualifikationsläufen ist grundsätzlich freigegeben") answers open question 1 of the design
in principle: the commission covers scientific processing of exactly the three runs `qa-1`, `qa-2`, `qr-1`. It sets the conditions the design already enforces (fully preserved and verified raw data;
clear provenance and regular admission; the same quality and date requirements as the regular intake; no bypass of contract or authorisation semantics; no holdouts; no re-fetch; incremental processing).
Question 2 is **not** answered: the older canaries (before 2026-12-08) stay out; taking them is a backfill.

"In principle" is not a record. `unit_admissions` and the CSD press accept a unit only when `intake_authorizations()[intake_id] == authorization_id`, and that function reads only tracked
`config/intake/authorizations/*.json` of kind `DELEGATED_INTAKE_AUTHORIZATION` with an `intake.intake_id`. The authorisation chain therefore still needs one tracked record; I did not create it (below).

## 2. The concrete blockers (each one decision, none a technical obstacle)

| # | Blocker | Who decides | State |
|---|---|---|---|
| B1 | The **form of the authorisation record**. The existing kind demands `plan`, `ceilings >= 1` and `excluded_outlets` (`intake.validate_authorization`) although no request is made; filling them with empty or invented values would bend the record's meaning (which is exactly what the brief forbids: no bypass of authorisation semantics). The alternative is a new kind (suggested name `DELEGATED_ADMISSION_AUTHORIZATION`) and a one-line extension of `intake_authorizations()` (which the press check calls too). | operator, with the exchange owner | open |
| B2 | `plan_sha256` of the unit is defined for an intake plan; for a canary run the design carries the frozen baseline's manifest digest (a semantic stretch). The contract allows no other field. | exchange/v1 owner | open (design question 3) |
| B3 | Whether the ledger (`RAW_PRESERVED` + `master` + `RAW_VERIFIED` digest equal to the sealed local pack) is acceptable `verification`, or the unit needs a re-read at the preservation root by Session D. | exchange/v1 owner, Session D | open (design question 4); Session D (`coprepan-a8`) has no objection from the preservation side |
| B4 | `qr-1` has 18 items still `PRESERVATION_PENDING`; a unit is write-once per run, so `qr-1` waits for the weekday `preserve-deferred` run (CPD-0036; 2026-12-19 is a Saturday). Not decided by anyone: the design assumes it waits. | Session D's schedule | external, as agreed |

Session D confirmed that the `qr-1` promotions come from the existing `canary_driver preserve-deferred` path and do **not** carry `applied_from_receipt` / `verified_by` (those exist only on worker-applied packs); the builder reads neither key.

## 3. Prepared so that the decision is one step

* `scripts/qualification_import.py census` (read-only) shows today what a unit would contain; `build-unit` renders the unit **outside** the workspace; both are tested (34 tests).
* **Draft authorisation (not tracked, not valid):** if the operator picks the new kind, the record would carry `kind: DELEGATED_ADMISSION_AUTHORIZATION`, `authorization_id: DIA-<date>-<n>`,
  `issued_by` the operator, `issued_to` the commissioned agent, `valid_until`, `policy_versions`, a `source` block that transcribes the clause of the brief verbatim, the three run ids, the three `DOA-2026-12-17-*`
  ids they adopt, `intake.intake_id` (the id the unit directory carries), and conditions: only these runs; only `RAW_PRESERVED`-verified items; no document processed before; scope `scientific-processing/3`
  (`fetched_from` 2026-12-08); no holdout; no re-fetch; holds apply; `qr-1` only once all its 2xx items are preserved. The code change is the single `kind` in `intake_authorizations()` plus its test.
* Expected content (census 2026-12-19, before any change): `qa-1` 12 and `qa-2` 6 items deliverable (`bo_lostiempos`, `mx_noroeste`, `sv_diario_el_mundo`, 6 each), `qr-1` 30 waiting + 18 pending. Of these, `mx_noroeste`'s six
  are expected to end `UNSURE` (the outlet's `access_unclear`, see the consolidation result): admission is not acceptance; the regular gates run on them unchanged.

## 4. Why the record was not created now

A record changes what the press and the processor accept for every later unit of that kind, and its first use writes processing rows and a stock row that steer the next acquisition (`runs_accounted`).
The brief's own rule for a missing contract decision is to prepare and name the blocker; B1 to B3 are such decisions. Nothing about the qualification pages is lost by waiting: the packs are sealed and
the builder is idempotent.
