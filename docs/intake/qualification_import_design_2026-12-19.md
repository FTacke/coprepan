# Admission of closed qualification runs into regular scientific processing: design

**Status: PROPOSED, 2026-12-19. Nothing here is activated.** The builder (`src/coprepan/qualification_import.py`,
`scripts/qualification_import.py`) computes and renders; it writes no unit into the workspace, appends no ledger row and calls no
processing. The unit schema below is `exchange/v1` as it is (`src/coprepan/exchange.py`); the contract owner has not reviewed this use
of it. Counts are *measured* on 2026-12-19 on the runtime workspace, read-only; they change as packs are promoted.

## 1. Facts found (code and data, not memory)

1. **Why the qualification pages are not processed today.** `config/validation/holdout_runs.json` has `protected_from =
   2026-11-28T11:00Z`: every run that started later is treated as a holdout run unless *admitted*. `scientific_processing.eligible`
   admits a run only through (a) an intake with `state.json` that is completed, verified, cleanly disarmed and authorised
   (`admitted_runs`), (b) an `exchange/v1` unit (`unit_admissions`), or (c) `allow_runs` of the scope. The canaries have no
   `state.json` of an intake and no unit. Their pages sit in sealed packs, `RAW_PRESERVED` or still pending, with no processing row.
2. **The two authorisations do not match any unit.** `DOA-2026-12-17-1` (waves `qa-1`, `qa-2`) and `DOA-2026-12-17-2` (wave `qr-1`) are
   `DELEGATED_OPERATOR_AUTHORIZATION` records in `config/operator_authorizations/`. They authorise the *requests* of the waves, keeping
   the answers sealed and `PRESERVATION_PENDING`, and the later promotion of exactly those packs. They say nothing about scientific
   processing, stock or CSD, and exclude "production activation" and "a 24-hour intake". `valid_until` (12-19, 12-20) bounds the requests.
   `unit_admissions` and the press (`csd/press_incremental._load_unit`) both demand
   `scientific_processing.intake_authorizations()[unit.intake_id] == unit.authorization_id`; that function reads only
   `config/intake/authorizations/*.json` of kind `DELEGATED_INTAKE_AUTHORIZATION` and the key `intake.intake_id`. No such record names a
   qualification run or a `DOA-*` id (the census prints this). **Any unit built today is refused by `plan`.**
3. **Scope.** `scientific-processing/3`: `fetched_from = 2026-12-08T00:00Z`, `admit_units = true`, carries `/2`. Every canary before
   `qa-1` (2026-10-08 .. 2026-11-15, 20 runs, one of them, `wave-c2`, without fetch records) lies before `fetched_from`; `hr-1..hr-6` are listed holdout runs. Only `qa-1`, `qa-2`,
   `qr-1` can reach the scope. Taking an older canary is a backfill, which is a decision (AGENTS.md section 11), not a consequence.
4. **A unit is write-once per run and says every 2xx item of the run is `RAW_PRESERVED`** (`exchange.py` docstring; `write_unit`
   raises `FileExistsError`). `qr-1` has 18 pending 2xx items (`cu_cibercuba`, `mx_chiapas_paralelo`, `pr_claridad`, 6 each); a unit
   of its 30 preserved items would close the run for the 18.
5. **A pack a unit names is no longer a legacy pack** (`legacy_records` skips named packs). Items of such a pack that the unit leaves
   out are never read again by the legacy route.
6. **The preservation ledger carries what a unit needs**: `DISCOVERED`/`FETCH_PLANNED` name the run, `FETCHED` the pack, `RAW_VERIFIED`
   the verified pack digest, `RAW_PRESERVED` the `master` path. The request log gives kind, outcome, status, URL and candidate; the
   pack gives `fetch_started_at`; the feed dates come from the discovery tables (`AcquisitionContext`, the legacy route's own source).

## 2. The path (every step an existing mechanism)

```
closed canary run (result COMPLETED, frozen baseline)
  -> qualification_import census / build-unit      (read-only; proposal written OUTSIDE the workspace)
  -> review by the exchange owner; the operator issues the intake-authorisation record (not built here)
  -> a person copies <out>/intake/<intake_id>/units/<run_id>.json into <workspace>/intake/<intake_id>/units/   (not built here)
  -> scientific_processing.tick: unit_admissions (authorisation + pack bytes), plan, eligible, run -> processing.jsonl rows
        (extraction, publication-date quarter rule, content-quality/5, holds, NLP; ``delivery`` names intake, run and unit digest)
  -> scientific_stock.write (after a RAN tick)      and      csd_press cycle (incremental: the ledger cursor, then _load_unit)
```

No step is new except the unit file. There is no side door: extraction, CORE, the quarter rule, source holds, reservations, the
holdout protection of everything *not* named by the unit, `PAUSE_IO` and the quiet window are applied by the same code as for every
document. The builder does not read a page's text.

## 3. The unit (`coprepan-acquisition-unit/v1`, exactly `exchange.UNIT_KEYS`; the contract allows no other field)

| Field | Value for a qualification run | Source |
|---|---|---|
| `schema`, `holdout` | `coprepan-acquisition-unit/v1`, `false` | contract |
| `intake_id` | proposed by the operator (no default in code); names the directory `intake/<id>/units/` | argument; must match the record |
| `run_id` | the canary run id (file stem) | `runs/<id>/run.json` |
| `authorization_id` | the `DIA-*` id of the intake-authorisation record that adopts the runs | argument; checked against `intake_authorizations()` |
| `plan_sha256` | manifest digest of the run's frozen baseline (`configuration.baseline_id`) | the canary's nearest thing to a plan; **a semantic stretch, question 3** |
| `closed_at` | the run's `finished_at` | `runs/<id>/result.json` |
| `quarter_scope` | `null` (a canary records none; the date rule then falls back to the fetch time, as for every legacy document) | `run.json` |
| `verification` | `PASS`, `VERIFICATION_METHOD`, `checked_at` | see below |
| `backup_state` | `NOT_YET` | as the controller |
| `counts` | `item_fetches` = item records of the run; `items_2xx` = `raw_preserved` = delivered items | request log, ledger |
| `packs` | `{pack_id, sha256, bytes}` of the sealed local pack, computed by the builder | `packs/<id>.warc.gz` |
| `items[]` | `fetch_id, pack_id, outlet_id, requested_url, fetch_started_at, status, candidate_id, feed_published, selection=null` | ledger, request log, pack record, discovery tables |

Provenance of the authorisation chain: unit (`authorization_id`, `plan_sha256`) -> intake record (names the `DOA-*` ids, checked by
the builder as text) -> `DOA` record (digest in the frozen baseline `canary.authorization`). The `verification` block states "promoted
to the preservation root and re-read there; ledger state RAW_PRESERVED". The builder asserts this **from the ledger** (state
`RAW_PRESERVED` with a `master` path, `RAW_VERIFIED` digest equal to the sealed local pack's digest); it does not itself re-read the
copy at the preservation root (question 4).

## 4. Gates (each enforced in `qualification_import` and exercised by `tests/test_qualification_import.py`)

| Gate | Enforced by |
|---|---|
| Preserved and verified only (precondition 1) | ledger state `RAW_PRESERVED` with a promotion record; the pack holds **only** `RAW_PRESERVED` fetches; sealed; its digest equals the ledger's verified digest; no other run shares it. A pack with any pending fetch is **never opened** (the loader hashes and scans only packs that pass the ledger check). One unverified 2xx item blocks the run's unit. |
| Authorised origin (2) | `check_authorization`: the (intake, authorisation) pair is recorded in the repository; the record names every adopted `DOA-*`; each run's operator authorisation is adopted. A mismatch refuses the whole batch before a byte is written. |
| Regular admission (3) | the unit goes through `unit_admissions` + `plan` + `tick`; verified by a test that a rendered unit is admitted by `SP.plan` and that the run is not due without it. Listed holdout runs are never delivered. |
| No double processing (4) | a fetch with **any** row (any state, any scope version) in `processing.jsonl` is not delivered; `FAILED` rows stay with the regular retry. |
| Incremental takeover (5) | only the ledger rows and `delivery` fields the tick writes; the builder never touches stock or store. |
| No re-acquisition (6) | no network import; no request; only workspace reads. `before_scope_fetched_from` items are never delivered (no backfill). |
| Nothing written into the workspace | `assert_outside`: `--out` inside the workspace or the repository is refused (also via `..`); writes use `exchange.write_unit` (validated, write-once). |

Left out and counted, never deleted: not item, outcome not fetched, non-2xx, already processed, pending, before scope, holdout.
Delivered and **labelled by the tick, not dropped**: outlets under a scientific hold (`--exclude-held` omits them on request) and
documents an open reservation holds (`eligible` applies the register at every plan; leaving them out would lose them, fact 5).

## 5. Idempotence

1. A fetch with a ledger row is excluded at build time and, independently, `plan` never re-issues a terminal row (`last_state` over
   `scientific-processing/3` and `/2`). Two independent checks.
2. Building twice from the same facts renders the same unit apart from `verification.checked_at`; the second build finds the file,
   compares without that field and reports `UNCHANGED`; a different unit for the same run is a `CONFLICT` and is not written (a unit
   is never rewritten). Running `build-unit` after the tick has processed the items yields `NOTHING_TO_DELIVER`.
3. `unit_admissions` records each unit file once by digest (`units_checked.jsonl`); an identical file is not re-checked.

## 6. What is NOT done

No unit is written into the workspace; no authorisation record is created; no scope, `allow_runs` or holdout change; no existing source
file is modified (one line in `tests/suites/foundation_contract.txt` registers the test); no processing, stock or CSD run; no
request. Older canaries (before `fetched_from`) and `hr-*` are not admitted. `wave-c2` (no fetch records, run not COMPLETED) yields
nothing. No decision record is written, and `docs/STATUS.md` is not changed (nothing exists that is activated).

## 7. Risks

- **Authority stretch.** A `DOA` authorises requests. Adopting its runs for scientific processing is a new act that only the operator
  can make; the builder checks that a record says so and decides nothing.
- **Partial run.** `qr-1` yields nothing until its 18 pending items are promoted; then the same command yields a unit of up to 48 items (if every one of them verifies).
- **Steering.** After processing, `scientific_stock.write` counts these documents (`runs_accounted`) and the next intake plan reads the
  stock: the qualification outlets will appear in it. That is the intended effect, but it is a consequence for acquisition.
- **Holdout protection.** The unit lifts the start-time protection for exactly its run. Whether `qa-1/qa-2/qr-1` pages may enter
  development views is the holdout owner's call (CPD-0044/0046); the builder lists no run of the holdout register.
- **Same URL, new fetch.** If a qualification re-fetched a page already processed under another fetch id, both rows exist; the stock
  and the press count the document once by `document_id` (not changed here). The qualification's item selection fetched only pages
  never fetched before, which makes this unlikely, not impossible.
- **Cost.** Rendering reads the whole discovery table for feed dates (about 45 s on this workspace). Census does not.
- **Packs** are hashed once at build and once by the first `tick` (`pack_mismatches`); they are small (qualification caps).

## 8. Census 2026-12-19 (measured; `census_qualification.json` in the run's scratch, not versioned)

| Run | fetches | deliverable now | waiting for run | left out |
|---|---|---|---|---|
| qa-1 (`acq1-20261217T164056...`) | 36 | 12 | 0 | not item 24 |
| qa-2 (`acq1-20261217T172142...`) | 44 | 6 | 0 | not item 38 |
| qr-1 (`acq1-20261217T181459...`) | 110 | 0 | 30 | not item 62, pending 18 |
| all 29 canary runs | 2,544 | 18 | 30 | before scope 1,060, holdout listed 716, not item 687, pending 18, non-2xx 12, not fetched 3 |

Already processed: 0 of these. Held-outlet and reserved documents among the candidates: 0. Deliverable now: `bo_lostiempos` 6,
`mx_noroeste` 6, `sv_diario_el_mundo` 6. Waiting for `qr-1`: `cr_crhoy`, `cr_delfino_cr`, `cr_el_mundo`, `pr_es_noticia`,
`uy_el_telegrafo` (6 each). Pending: `cu_cibercuba`, `mx_chiapas_paralelo`, `pr_claridad` (6 each).

## 9. Open questions (real ones)

For the **operator**:

1. Does the commission cover scientific processing of the qualification pages, and under which record? Without a
   `DELEGATED_INTAKE_AUTHORIZATION` (or a new kind) naming the intake id, the `DIA` id and the `DOA` ids, `unit_admissions` and the press
   refuse any unit.
2. May the older canaries (before 2026-12-08) enter? That is a backfill needing its own decision; this design excludes them.

For the **exchange/v1 owner**:

3. `plan_sha256` is defined for an intake plan. May it carry the frozen baseline's manifest digest for a canary run, or does the
   contract want another field or a unit kind of its own? (The contract allows no additional field.)
4. Is the ledger (`RAW_PRESERVED` + `master` + `RAW_VERIFIED` digest = sealed local pack) acceptable evidence for `verification`, or does
   the unit need a re-read at the preservation root by Session D?
5. May a unit of a run be built when the run has pending 2xx items (a second unit file per run is impossible), or must `qr-1` wait?
   The design assumes: it waits.
6. Authorisation form: a record of the existing kind needs `plan`, `ceilings >= 1` and `excluded_outlets` (`intake.validate_authorization`)
   although no request is made; a new kind needs a one-line extension of `intake_authorizations()` (and of the press check, which calls
   the same function). Which one? The id kind `qi`/`DIA` naming also needs `TERMINOLOGY_AND_NAMING.md`.
