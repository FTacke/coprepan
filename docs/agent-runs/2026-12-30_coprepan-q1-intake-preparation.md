# 2026-12-30 — CO.PRE.PAN: preparation of the productive 2027-Q1 intake (Session D)

```text
Status:              PARTIAL
run_started_at:      2026-12-30T19:15:00+01:00 (order received, about)
timezone:            Europe/Berlin
Kind:                offline analysis + implementation (not merged) + planning
EXTERNAL_API_USAGE = NONE
```

Order: the operator's brief of 30.12.2026 (evening): close the year-end integration and prepare the productive Q1 intake —
suitability of the newly qualified outlets, an updated collection plan with rhythm and qualification waves, a release for the
quarter, the open source questions, operation and backup, the word-count contract with Studies. No new external request, no
publisher contact, no productive Q1 collection.

`PARTIAL`: the plan is ready for release and the code is tested on its branch, but **not merged** (agreed: the incremental CSD
backup of the audit session is merged first), and nothing is released.

> **Later the same evening (30.12., about 20:40)** the operator's order replaced the unthrottled volume plan of this report by a
> target of 2.5 M and a ceiling of 3 M BODY words per country and quarter and extended the preparation (discovery,
> qualification, unattended windows). The volume figures and the open release question below are no longer current; the report
> of the night run of 30./31.12. carries the state.

## 1. Result

- **Plan for release:** `docs/intake/wave/Q1_2027_PLAN_2026-12-30.md` with annexes in `docs/intake/wave/q1_2027/`.
  First window: 92 outlets, 137 channels, 20 countries (dry run, not written to `config/`).
- **Release for the quarter (CPD-0090):** `coprepan.quarter_release`; `intake_operator.py start` checks a window record that
  names a release against it. The template is unissued and is refused by the check as it stands.
- **Plan derivation:** target words per country as a budget argument, `--poll-seconds`, `--item-allowance`. In the dry run the
  nominal listing polls fall from about 2,600 to 1,200 a day.
- **Suitability of the 14 MX/NI outlets:** all recommended, with marks (reprints, agency share, dating, an AI-summary notice in
  the text body of Pulso). Sample of five pages per outlet; imprint pages were not preserved.
- **Sources:** El Telégrafo is a real paywall, no extraction error. Diario Cambio's dates are in the preserved listings. Chiapas
  Paralelo has a review protocol; no verdict was recorded.
- **Waves 2 to 4:** 54 candidates ready in three proposal files; none of them is in Cuba or Nicaragua.

## 2. Coverage and capacity (estimates from pre-Christmas measurements)

13 weeks: 81 / 138 / 183 million words (low / central / high); 95 million with the throttle at 2 million per country.
Nicaragua about 1.0 million (central), of which only about 0.4 million rests on a measured outlet. Uruguay about 1.9 million,
95 % from one outlet. The binding limit is disk `C:`: 148 to 199 GB unthrottled against about 170 GB above the intake floor,
shared with CO.RA.PAN.

## 3. Checks

| check | result |
|---|---|
| merge gate on `8507ad4` (quarter release) | GREEN, 974 passed, 0 failed, 1 skipped |
| merge gate on `0b23cfe` (plan, plan options) | GREEN, 813 passed, 0 failed, 0 skipped |
| `tests/test_derive_intake_plan.py` | 7 passed |
| dry derivation of window 1 | 92 outlets, nothing left out |

No full suite was run: nothing was merged and nothing armed.

## 4. Coordination

- **Cross-Corpus Audit:** owns the switch to the incremental CSD backup (its branch, CPD-0089). Agreed: my verdict on the 22:20
  backup, then its merge and switch, then my merge; all before 04.01. It adds the BAEA/v1.1 pointer itself.
- **Studies (NLP morphology):** proposed a second named count `crosscorpus-word-count/v1` (tokens with a letter or digit).
  Answered: nothing speaks against it; the scientific stock and the 2-million target stay on
  `crosscorpus-token-denominator/v2`; first as a stand-off layer; adoption is the project lead's. Their figure (1.26 % of
  counted tokens without letter or digit) was not re-measured here. Later the same evening Studies reported the proposal in
  its `main` as `phs-word-count/v1` (Unicode L* and N*), and a plan for the NLP post-correction that starts only on the
  project lead's release and CO.PRE.PAN's adoption; neither was reviewed here.

## 5. Not done

No plan, release or authorisation record in `config/`; no registration; no own-material verdict; no reviewer registered; no
publisher request. Not built: a start task for the windows, the adaptation of the wave-protocol builder, the date rule for
Diario Cambio, a delay for El Telégrafo, an extraction rule for Pulso.

## 6. Closing state

| state | |
|---|---|
| report published on `main` | by this publication |
| changes committed | yes, branch `sci/q1-intake-preparation` (`8507ad4`, `0b23cfe`) |
| merged into `main` | **no** |
| branch pushed | yes |
| worktree removed | **no** (`coprepan/integration`, needed for the merge) |
