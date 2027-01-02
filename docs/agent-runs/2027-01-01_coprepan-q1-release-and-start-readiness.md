# 2027-01-01 — CO.PRE.PAN: Q1 release, requalification and start readiness (Session D)

```text
Status:              IN_PROGRESS
run_started_at:      2027-01-01T09:50:00+01:00 (order received, about)
timezone:            Europe/Berlin
Kind:                operator release, technical qualification (one live canary), implementation, planning
EXTERNAL_API_USAGE = PUBLISHER_REQUESTS  (one authorised canary of six outlets, section 3; no paid provider)
```

Order: the operator's written order of 01.01.2027 — quarter release of 2027-Q1, requalification of six Uruguayan outlets,
readiness for 04.01., unattended starts from 08.01. after a successful first window, automatic repetitions, start independent of
the shared NLP work, no further large discovery.

## 1. State

- **2027-Q1 is released** (`QR-2027-Q1-1`), on `main`. 04.01.–31.03.2027, target 2.5 M and ceiling 3 M BODY words per country and
  quarter, budgets of the plan of 31.12.
- **Nothing is collected yet.** Window 1 is written and started by a session on 04.01.
- **141 outlets, 203 channels** in the dry derivation for window 1, no outlet left out.
- `intake_scheduler.py check` from the primary checkout after the merge (read-only): `ready: true`, no reasons, for the slot
  `q1-20270108T0800` (08.01. 08:00 to 10.01. 20:00, 141 outlets, 203 channels, quota block present). It says nothing about
  window 1, which is written by hand.
- The scheduled task is **not** registered (condition of the order: after a successful first window).

`IN_PROGRESS` because: window 1 and the activation of the scheduled task are still to come.

## 2. The release

`config/intake/releases/2027-Q1.json`, written once and named by digest in `config/intake/schedules/2027-Q1.json`. It quotes the
clauses of the order; it is this agent's transcription, not a signed document. Outlets: the 165 of the release template **and the
six Uruguayan outlets of wave p1**, which the template did not name; naming admits none. Limits as the template: at most 28 windows
and 850,000 authorised requests in the quarter; per window 72 hours, 40,000 requests, 20,000 in 24 hours. Conditions include the
sentence that lets the scheduled task write windows (CPD-0093), the repetition of section 5 and "the scheduled task is registered
only after the first window of the quarter has ended successfully".

## 3. Requalification of six Uruguayan outlets

Canary `q1-p1-c`, run `acq1-20270101T092812399526Z-6c2d39cea349`, under `DOA-2027-01-01-1`: 65 requests, 30 of them article
pages (five per outlet), all answered 200, robots allowed, no access restriction. Disarmed, read back in file, `HEAD` and
`origin/main`; 4175 tests passed on the disarmed tree. Preservation deferred.

AI text review of the 30 pages (this session; not a human review):

| Outlet | Verdict | Note |
|---|---|---|
| `uy_el_acontecer` | confirmed | a weather box is appended to the text |
| `uy_fm_gente` | confirmed | |
| `uy_radio_montecarlo` | confirmed | |
| `uy_agesor` | held back | no publication date derivable; comment notice in BODY |
| `uy_florida_noticias` | held back | no publication date derivable; short teasers and municipal releases |
| `uy_inforocha` | held back | no publication date derivable; mostly statements of the departmental government |

The three confirmed are in `config/intake/collection/2027-Q1.json`. The others are named by the release and can enter after a
publisher-specific date rule, without a new release.

## 4. Own material (Chiapas Paralelo, Amapola)

Two AI reviewers are registered (`agent-own-material-a`, `-b`). `mx_amapola` now carries the condition
`own_editorial_material_only` like `mx_chiapas_paralelo` (assignment record `cpd0081_amapola_profile_assignment_2027-01-01.json`):
four of five pages read earlier were declared reprints. Both are collected; none of their documents enters CORE before a verdict.
No verdict is recorded yet. Two reviewers of the same model are not independent.

## 5. Unattended operation and repetition

One repetition of a failed start, once per slot, only where it is proven that no publisher was asked (no intake state, no
baseline, start process gone, switch off and checkout clean and published), and only under the release's sentence (CPD-0093
amendment of 01.01.). Tested offline only; no real repetition, start from a scheduled task or power cut has happened. A person's
own interruption of a start that meets these conditions would also be repeated. A slot that fails counts once towards "two failed
slots in a row stop everything".

For window 1: `scripts/write_window_record.py` writes the record under the release and holds it against release and plan first;
runbook `docs/intake/wave/Q1_2027_WINDOW1_RUNBOOK_2027-01-04.md`.

## 6. Quarter change, quotas, ceiling

- **Plan:** the dry derivation as of 04.01. carries the quota block `quota-sampling/1` of 2027-Q1, target 2.5 M and ceiling 3.0 M per
  country; a window record built from it passes the checks against the release.
- **Ceiling in releases** (CPD-0095): on `main` since 31.12., proven on invented data only.
- **Scheduled tasks** on the morning of 01.01.: observatory export, preservation watch, scientific processing, CSD cycle, CSD backup
  of 31.12., primary backup and workspace integrity ended with 0; `COPREPAN_CSDPreserve` with 3 in a run started by the audit
  session (its subject).

## 7. NLP

Collection starts without the shared linguistic layers; all their switches are off. Backfill rehearsed on a copy on 31.12.
(report of 30.12.). Studies reports an L1 lemma layer on `feat/lemma-l1-1.4.0` (head ca7589e), pushed, not merged, to wait for the
seal of the shared bundle 1.4.0.

## 8. Incident

While writing documentation, this session passed Markdown with backticks inside a double-quoted `python -c` argument; the shell
executed the backtick spans. Among them were the holds, plan, record and scheduler-check scripts and an `intake_operator.py start`.
Every one failed (no environment in that shell, missing files); the start ended while loading its environment, and the release and
record would have refused it on 01.01. Checked afterwards: primary checkout clean and equal to `origin/main`, switch `disabled`,
no intake state, no scheduled task, no commit, no stray file. Only the three documents in the integration worktree were garbled;
they were restored and written again from a script file. No publisher request was made by it.

## 9. Open

- Done on 01.01. (14:07–about 15:52, after the audit session freed the share): the packs of the canaries of 30.12.–01.01. with a
  receipt are on the share, 165 of 165 pending ones (159 of `acq1-2026123*`, 6 of the Uruguayan canary). One transfer broke off
  on the first pass (`io_error`), the share gate backed off, the repetition completed. The packs of the crashed canary q1-p1-b
  have no receipt and stay pending.
- Seen by the audit session and read in `csd/status/csd_cycle_status.json` (01.01. 15:42, state `w-20261231T201201`): CSD refuses
  two documents with `analysis_contract_violation` (an empty lemma). It does not touch collection; not investigated.
- 04.01.: window 1. After it: accounting, own-material verdicts, closing stock of 2026-Q4, then register the scheduled task.
- Operator: keep the computer running and logged on; extend the Windows update pause, which ends 10.01.
- Held back: the three Uruguayan outlets above; la diaria; El Telégrafo and Diario Cambio (date rules, after window 1).
- Open from the run of 30.12.: which release of a quarter is the quarter's corpus and whether earlier members stay (CPD-0095).
