# 2026-11-28 — CO.PRE.PAN holdout qualification: decisions applied, freeze, acquisition, agent reference, expert check prepared

**Status:** `PARTIAL` — everything up to and including the operator's initial expert check is done (**gate passed: 0 material
errors in 20 random clear cases**, §14); the candidate evaluation, any qualification and activation are not part of this run
(brief §10) · `EXTERNAL_API_USAGE = NONE` (Claude subagents of this session; no paid external model API)

| Field | Value |
|---|---|
| Kind | operator decisions applied + freeze + authorised holdout acquisition + agent reference + expert-check preparation. **Not** a qualification result, **not** an activation |
| Start | `main` = `origin/main` = `ecb3507`, clean; worktree `C:\dev\panhispanic_media_corpora\worktrees\coprepan\holdout-qualification`, branch `phase3/holdout-qualification` |
| Brief | "CO.PRE.PAN_v3 – Unabhängige Extraktionsqualifikation und initiale Expertenprüfung" (2026-11-28), decisions Q1, Q2, Q3, Q5 |
| Decision | [CPD-0046](../decisions/CPD-0046_holdout-qualification-freeze-precisions-and-compact-agent-workflow.md) |
| Evidence | [`holdout_2026-11-28/`](../intake/validation/holdout_2026-11-28/) (acquisition, sample, agent effort, agreement, the sealed agent reference, the expert-check draw), [freeze record](../intake/validation/HOLDOUT_FREEZE_2026-11-28.json), [token trial](../intake/validation/agent_trial_2026-11-28/token_trial_v2.json) |

## 1. Preflight (2026-11-28, 12:49 local)

`main` clean at `ecb3507`; four foreign worktrees untouched; the holdout register empty; the acquisition switch `disabled`; the
newest authorisation `DOA-2026-11-15-1` (expired). The 81 outlets: 72 `QUALIFIED` + 9 `QUALIFIED_WITH_LIMITS` of the weekend matrix
of 2026-11-15; the source-hold register empty. Free space C: 275 GB. CO.RA.PAN busy (capture, diarisation evaluation, waves); its
advisory `SHARE_SLOW` / mode `NORMAL` at every check of the run (no stop condition); no `PAUSE_IO`. No change to canonical contracts
or pins (the text-types change request stays with the CO.RA.PAN session).

## 2. Decisions implemented (before the freeze)

- **Codebook precisions** ([codebook v2 §4](../intake/validation/GOLD_CODEBOOK_2.md), now `ACCEPTED`): credits are metadata —
  `text-types/2` splits a credit off a mixed caption block (`span`) and records it under `credits`; a bare credit is never a unit;
  absence of an optional part is no error; possible BODY loss counted apart (`possible_body_loss`) and audited first; order,
  identity, typing and provenance kept. Checked against the implementation (tests).
- **Paywall rule Q2** in the codebook, the instructions and the packet (the page's own `isAccessibleForFree` statements are shown).
- **Q5** in plan v2: V1 replicability on the qualified outlets, V4 outlet-equal primary estimand with document-weighted beside it,
  V5 deferred, no generalisation claimed.
- **Holdout protection by start time** (`protected_from` 2026-11-28T11:00Z): every later run was a holdout run from its first
  request, before it was listed.
- **Token optimisation** (development data only): one input file per annotator (instructions `agent-annotator/2`, codebook,
  `agent-reference-packet/v2` — one line per segment, the stated articleBody replaced by deterministic per-segment marks); one
  adjudication bundle per case. Diagnostic trial on two development cases × two models: same labels as before, 48–56 k instead of
  57–79 k tokens per annotation. Double annotation, every segment, no preselection — unchanged.

## 3. Frozen versions

[`HOLDOUT_FREEZE_2026-11-28.json`](../intake/validation/HOLDOUT_FREEZE_2026-11-28.json), committed (`6196850`) before the first
holdout request: candidate `article_html/0.4.2` + `content-quality/4` + `body-quality/2`; baseline `article_html/0.3.0` +
`content-quality/3`; predecessor `0.4.1` + `content-quality/4`; `docview/1`, `text-types/2`, `gold-body-codebook/2`,
`agent-annotator/2`, `agent-reference-packet/v2`; digests of the codebook, instructions, plan and 13 code files; sampling (seed
20261128, 4 per outlet, replicates 1–2 qualified, 3–4 reserve); the expert check and its gate; escalation and evaluation rules.

## 4. Acquisition and authorisation balance

| Record | Waves | Transport requests | Note |
|---|---|---:|---|
| `DOA-2026-11-28-1` | hq-1..hq-4 (20–21 outlets) | **0** | never run: a wave asked up to 126 item requests, above the canary's hard ceiling of 100; the contract test refused it on the arming commit of hq-1, disarmed before any baseline or request |
| `DOA-2026-11-28-2` | hr-1..hr-6 (13–14 outlets) | **841** | every wave: arming commit, full suite (2,225 passed), baseline frozen, run, verification `PASS`, disarm read back, suite on the disarmed tree (2,225 passed) |

Ceiling 1,500; realised **841** (155, 157, 139, 122, 137, 131), 475 item requests, **462 item pages**, 81 outlets, one request at a
time, 12:55–17:40Z. Refused before sending: 19 by an outlet's exhausted budget, 8 by an observed access control, 9 deferred for an
unreachable robots file (`ec_el_comercio`, not retried). No outlet was asked twice; the window to 29.11. 23:59 was not used further.
Switch `disabled` in the file, `HEAD` and `origin/main`.

## 5. Preservation and holdout protection

795 answers `PRESERVATION_PENDING` in the runtime workspace on C: (deferred, CPD-0036); no NEW_FS or `D:` write. **Single-copy
risk:** until a later promotion the holdout raw data exist once, on this workstation's C: drive; they are not deleted. The six runs
are listed in the holdout register (`50b5f4c`); development tooling refuses them, and did so from their first request.

## 6. Realised sample

Frame 455 documents of 78 outlets (3 pages excluded as published before the development population's last fetch; 0 development
documents). Drawn 4 per outlet (2 outlets with 3), seed 20261128: **156 primary cases** (78 × replicates 1–2) in package
`59cb8fd7f67603cc5c72152e` (outside git); **154 reserve documents** (replicates 3–4), fetch ids only in the sealed design — never
materialised. **Commissioned outlets without a suitable document:** `cl_the_clinic`, `ec_el_comercio`, `pa_panama_america` —
reported, not replaced. Weights per outlet stratum (`weight_outlets = 1/n_h`, `weight_documents = N_h/n_h`).

## 7. Agent effort and optimisation

312 annotations (A `claude-opus-5-5`, B `claude-sonnet-5-5`), each in a fresh context reading one input file; 50 adjudications
(`claude-opus-5-5`), one bundle per case. Workflow-reported subagent tokens: **15.03 M** for 308 annotations (about 49 k each) +
4 single annotations + 1 re-annotation; **2.24 M** for 50 adjudications. Orchestrated as two workflows (the operator's choice).
**Independence audit** of every transcript: annotators read only their own input and wrote only their own annotation (82 agents
also computed character offsets locally on their own text); adjudicators read only their own bundle. One annotation (H076_B) was
refused by the validator (a combined doubt option); a workflow agent cannot be resumed, so the case was annotated anew in a fresh
context, the refused file kept.

## 8. Reference, adjudication and escalation balance

| | |
|---|---|
| A–B agreement | 99.7 % of the words; BODY 99.9 %, subheading 100 %, title 100 %, subtitle 99.2 %, caption 96.1 %; BODY identical in 137 of 146 cases |
| CORE | identical in 155 of 156 (118 yes/yes, 27 no/no, 10 unsure/unsure, 1 yes/unsure) |
| triggers | 245 items: 148 adjudicated (in 50 cases), 96 conservative exclusions, 1 recorded |
| adjudication | 150 decisions, **0 escalations** → no BAEA question |
| reference | 156 cases; segment bases agreed 24,689 · adjudicated 1,134 · conservative exclusion 112; CORE yes 119 · no 27 · unsure 10; possible BODY loss: 3 cases, 6 words |
| clear cases | 81 (no routed item) |

**A recurring point for the operator (not a BAEA question; Q2 applied):** nine pages show their full text but declare it not free
in their own JSON-LD (`isAccessibleForFree: false`, a `.paywall` selector). Under Q2 access is unclear, so the reference has no
positive CORE (`unsure`). Whether such markup means a real restriction is an operator precision for later; until then these cases
sit outside the CORE confusion counts. Two of them are in the targeted part of the expert check.

## 9. Error classes

No technical workflow error survived (one validator refusal, handled). No codebook precision was needed during the run. No
candidate output was produced or seen. Agent-reference errors can only be found by the expert check.

## 10. Tests

Full suite **2,225 passed**, 15 skipped (on every arming commit and every disarmed tree); new
`tests/test_holdout_qualification.py`; `tests/test_delegated_operator.py` names the never-run record. Browser check of the expert
check client (`scripts/check_baea_browser.py`, real Chrome): **11 of 11** on a copy of the holdout package.

## 11. Limits

- The control sample is a pragmatic qualification of the procedure: 20 random clear cases with 0 material errors bound the
  material error rate of clear cases at about 14 % (one-sided 95 %); they cannot show a rate of 2 %.
- Replicability on the 78 outlets with documents; no claim for new newspapers (V5 deferred).
- Agent reference, not human gold. High A–B agreement is not correctness: both models may share a bias.
- Holdout raw data in a single copy until promotion.

## 12. Git

Branch `phase3/holdout-qualification` fast-forwarded to `main`; publisher texts, packages and transcripts stay outside git.

## 13. Expert-check guide (the operator's next step)

**Start** (PowerShell):

```
cd C:\dev\panhispanic_media_corpora\coprepan
python scripts/agent_reference.py serve-baea --package C:\dev\panhispanic_media_corpora\coprepan_workspace\review\holdout_2026-11-28 --reference C:\dev\panhispanic_media_corpora\coprepan_workspace\review\holdout_2026-11-28\agent\agent_reference_holdout_2026-11-28.json
```

then open `http://127.0.0.1:8767/`. Answers are saved at once (`agent/baea_events.jsonl` in the package); closing and restarting
resumes where you stopped.

**The 44 items, marked by part:**

1. **Zufallskontrolle** (20): the whole page, the article region framed, each segment with the reference's type (left colour bar).
   Check the types inside the region **and** that no article text lies outside it (grey). "Alles richtig" only after ticking the
   box for the outside. A wrong segment: choose the right label, click the segment, "Korrigieren". This part decides the gate:
   **any** material error (≥ 8 words of BODY wrong, or a wrong CORE) → the procedure is reworked and a new random check drawn.
2. **Gezielte Prüfung** (14): the same view on hard page types (live, structured, interview, opinion, paywall, captions,
   subheadings, script text).
3. **Ausschluss-Audit** (10): one segment the reference left out; confirm the exclusion or choose the alternative. The first three
   are possible BODY losses.
4. **BAEA-Fragen**: none this time.

"Original (inert) öffnen" shows the stored page without scripts. "Diskutieren" keeps an item open with a note. Estimated effort
(scenario assumption, to be measured): about 2–3 min per case check and 1 min per audit item, **about 1.5–2 h** in all.

## 14. The expert check's result (2026-11-28, evening)

The operator answered all 44 items (46 answer events; the last answer per item counts), recorded in
[`expert_check_result.json`](../intake/validation/holdout_2026-11-28/expert_check_result.json):

| Part | Items | Confirmed | Corrected | Material errors |
|---|---:|---:|---:|---:|
| random control | 20 | 19 | 1 (H056: 2 words, `foreign` → `unsure`) | **0** |
| targeted audit | 14 | 14 | 0 | 0 |
| exclusion audit | 10 | 9 | 1 (H008: a 2-word excluded segment is `body`) | 0 |
| BAEA | 0 | — | — | — |

**Gate on the procedure: `PASSED`** (frozen: 0 material errors among the 20 random clear cases). H056 is a video index page; the
operator's note "Hier fehlt richtiger Text" was confirmed by the operator to mean that the page has no article text, as the
reference states. Limit: 0 of 20 bounds the material error rate of clear cases at about 14 % (one-sided 95 %). Observed: one small
BODY loss by conservative exclusion (2 words, H008). Not measured: the operator's time per item (the client records answer times
only). **Next, the operator's decision:** the candidate and baseline evaluation against the sealed agent reference (`gold_review
predict`/`score` in the frozen design) — not part of this run.
