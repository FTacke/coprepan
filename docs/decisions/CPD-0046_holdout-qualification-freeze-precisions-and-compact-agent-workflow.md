# CPD-0046 — The holdout qualification: operator decisions applied, codebook precisions, the compact agent workflow, the freeze and the acquisition

| Field | Value |
|---|---|
| Date | 2026-11-28 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | frozen before the first holdout request: [`HOLDOUT_FREEZE_2026-11-28.json`](../intake/validation/HOLDOUT_FREEZE_2026-11-28.json) (versions, document and code digests, sampling, reference workflow, expert check, escalation and evaluation rules); `text-types/2`; `agent-annotator/2`; `agent-reference-packet/v2` and the adjudication bundle; codebook v2 with the precisions of its §4 (`ACCEPTED`); plan v2 (`ACCEPTED`); the holdout register's protection by start time; `prepare-holdout --materialise` (reserve by id only). **Not done here:** the qualification result, the expert check's answers, any approval or activation |
| Decided by | the operator's brief of 2026-11-28 ("CO.PRE.PAN_v3 – Unabhängige Extraktionsqualifikation und initiale Expertenprüfung", decisions Q1, Q2, Q3, Q5); implementations are the commissioned agent's |
| Kind | scientific method · validation · operations |
| Execution | `src/coprepan/text_types.py`, `validation_holdout.py`, `agent_reference.py`, `gold_review.py` (`stated` access statements), `gold_score.py` (unit text), `baea.py`; `scripts/agent_reference.py` (v2 inputs, adjudication bundles, the expert check with derived strata and the exclusion audit), `scripts/gold_review.py prepare-holdout`; `config/validation/holdout_runs.json`; `tests/test_holdout_qualification.py` |
| Builds on / amends / supersedes | builds on CPD-0023 (delegated authorisation), CPD-0036 (deferred preservation), CPD-0044, CPD-0045; amends CPD-0045: `text-types/1` → `/2`, `agent-annotator/1` → `/2`, packet v1 → v2 for new work (v1 stays readable) |
| Does not change | every extractor, gate, status and threshold; the candidate, baseline and predecessor; the joint contracts and pins (the text-types change request is handled in a separate CO.RA.PAN session); the acquisition policy other than the switch; preservation and retention rules; frozen evidence |
| Run report | [`2026-11-28 holdout qualification`](../agent-runs/2026-11-28_coprepan-holdout-qualification-and-expert-check.md) |
| Evidence | [freeze record](../intake/validation/HOLDOUT_FREEZE_2026-11-28.json), [token trial](../intake/validation/agent_trial_2026-11-28/token_trial_v2.json), [plan v2](../intake/validation/QUALIFICATION_PLAN_v2_2026-11-28.md), [codebook v2 §4](../intake/validation/GOLD_CODEBOOK_2.md) |

## Context

CPD-0045 built the agent-reference workflow and left plan v2, codebook v2 and the instructions proposed; the holdout acquisition
was blocked. On 2026-11-28 the operator accepted them (Q1) with precisions, decided the paywall question of the trial as a rule
(Q2), commissioned the holdout acquisition for the 81 qualified outlets (Q3) and fixed the claims (Q5: V1 replicability on the
qualified outlets, V4 outlet-equal primary estimand, V5 deferred).

## Alternatives considered

- **A new codebook version for the precisions** (`gold-body-codebook/3`): rejected — the label vocabulary is unchanged and the
  codebook has never been used on a holdout; the precisions are a dated section (§4) and the freeze pins the file's digest, as the
  quote-box rule was added before. A change after the freeze is a new version.
- **A `credit` label**: rejected — a credit is metadata, `foreign` for every text population; a span marks it inside a caption.
- **Registering holdout runs only after the waves**: rejected — between the first request and the listing, development tooling
  could read the pages. The register's `protected_from` makes every later run a holdout run from its first request.
- **Shrinking the agent cost by one annotator or by candidate-preselected passages**: rejected by the brief.

## Decision

1. **Codebook precisions** (codebook §4; implemented): credits are metadata (`text-types/2` splits mixed caption/credit blocks,
   records `credits`); absence of an optional part is not an error, an unrecognised present part is an omission of its type;
   conservative exclusion of unclear optional parts, with `possible_body_loss` counted per case and audited first; the paywall
   rule Q2 in the codebook, the instructions and the packet (the page's `isAccessibleForFree` statements).
2. **Compact workflow** (development trial: same labels, 48–56 k instead of 57–79 k tokens per annotation, one file read): one
   input file per case (instructions, codebook, `agent-reference-packet/v2`); the stated articleBody replaced by deterministic
   per-segment marks and counts; one adjudication bundle per case with every item and both readings. Two annotators (Opus A,
   Sonnet B) in fresh contexts stay.
3. **Freeze** before the first holdout request: the record names every version and digest; nothing it pins changes before the
   qualification result.
4. **Sample**: 4 per outlet acquired and drawn (seed 20261128); replicates 1–2 qualified; 3–4 a protected reserve (ids in the
   sealed design only).
5. **Expert check**: 20 random clear cases shown over the **whole** view (BODY missed outside the proposed region must be seen),
   targeted strata derived from the agent reference (no extractor), an exclusion audit of 10 items, the remaining BAEA items;
   each item names its part (random control, targeted audit, exclusion audit, BAEA).

## Not decided here (the operator's decision)

The expert check's answers; whether the procedure passes its gate; any use of the reserve; the qualification result, approval
and activation; an outlet-disjoint study.
