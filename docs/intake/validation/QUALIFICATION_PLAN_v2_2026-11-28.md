# Independent qualification with agent references — plan v2 (CPD-0045)

**Status: `ACCEPTED` and `FROZEN` (2026-11-28, operator decision Q1; the freeze record
[`HOLDOUT_FREEZE_2026-11-28.json`](HOLDOUT_FREEZE_2026-11-28.json) pins this file by digest, CPD-0046).** The operator's decisions
of 2026-11-28, binding and applied here before any holdout page exists:

- **Q1:** plan v2, codebook v2 and the instructions accepted with the precisions of codebook §4; the initial expert check stays
  as §3 below. The control sample is a **pragmatic qualification of the procedure**, not a precise error-rate estimate: with 20
  random clear cases and 0 material errors, the one-sided 95 % upper bound of a material error rate is about 14 % (rule of
  three: 3/20 = 15 %); the check detects a procedure that errs in 10 % of clear cases with probability 88 %, not one that errs in
  2 %. These limits are reported with every result.
- **Q2:** the paywall rule (codebook §4.6) is applied directly by annotators and adjudicators; it is no BAEA question.
- **Q5 / V1:** replicability on the qualified outlets, with document- and time-disjoint new articles. **V4:** the primary estimand
  is **outlet-equal-weighted** (`weight_outlets`); document-weighted results (`weight_documents`) are reported beside it.
  **V5:** an outlet-disjoint study is deferred; **no generalisability to arbitrary new newspapers is claimed.**
- **Sample (§5 amended):** up to 4 documents per qualified outlet are acquired and drawn in replicates (seed `20261128`);
  **replicates 1 and 2 are qualified**; replicates 3 and 4 are a **protected reserve** -- recorded by fetch id only, never
  materialised, annotated or evaluated without a separate operator approval. Missing documents are reported, never replaced.
- **Workflow (§2 amended):** the compact packet `agent-reference-packet/v2` in one input file with `agent-annotator/2`
  (§2 steps 1--2 read accordingly); adjudication per case with every item in one bundle (`agent-reference-adjudication/v2`);
  the reference counts `possible_body_loss` apart, and the exclusion audit draws up to half its items from it.

Supersedes the reference procedure of [plan v1](BODY_CORE_VALIDATION_PLAN_2026-11-16.md) (CPD-0044): the
operator no longer annotates 81–162 pages; independent Claude annotators build an **agent reference**, uncertainty is found by
evidence and settled by adjudication, conservative exclusion or BAEA, and a compact **initial expert check** tests the procedure
once. Frozen as the pre-registration on the operator's approval and before any holdout page is read; then never edited.

**Kept from v1:** document- and time-disjoint holdout of the corpus's qualified outlets, registered in
`config/validation/holdout_runs.json` before any read and invisible to development; the model-independent text view `docview/1`
and the inert original; stable segment and word identities; frozen sampling design; the reference sealed before any prediction;
design-based estimators (`survey_stats`); candidate against the realistic baseline (`article_html/0.3.0` + `content-quality/3`).

## 1. What is measured, apart

| Dimension | Measure | Reference |
|---|---|---|
| BODY completeness | word recall of the `body` population; cases with a missed span | agent reference |
| BODY precision | foreign words in the BODY; cases with foreign material | agent reference |
| text-type mixing | words of another text type (subheading, title, subtitle, caption) in the BODY | agent reference |
| optional text types | recall / precision of title, subtitle, subheading, caption units (`text-types/1`) | agent reference |
| document / CORE eligibility | CORE false accepts among accepts, false rejects among reference `yes` | agent reference (+ BAEA) |
| robustness within known sources | descriptive by outlet and section; SOFT WARNING when both cases of an outlet fail | agent reference |
| transfer to new sources | only if an outlet-disjoint component is acquired (V5 of CPD-0044, unchanged) | — |
| reliability of the agent reference | material errors in the expert check's random part; agreement A–B; trigger yield | **human** (expert check) |
| quality of escalation | share of items escalated; operator overrides of adjudications in the targeted part | human |
| operator effort | measured time of the expert check and BAEA | human |

## 2. The reference procedure

1. **Packets** (`agent-reference-packet/v1`): the text view and the page's own statements, nothing else.
2. **Two independent annotators** per case — role A (`claude-opus-5-5`) and role B (`claude-sonnet-5-5`), each a fresh subagent
   context that may read only its packet, the codebook (`gold-body-codebook/2`) and the instructions (`agent-annotator/1`).
   Different models reduce, but do not remove, shared bias.
3. **Validation** (`check_annotation`): view digest, ranges, labels, span bounds, free-text limits — a refused annotation goes back
   once for correction.
4. **Triggers** (`triggers`, evidence-led): disagreement runs; stated doubts; the publisher's articleBody contradicting an agreed
   decision (punctuation-blind word comparison); hidden text marked as BODY; CORE or source-state differences. Agreement is not
   proof: the evidence triggers fire on agreed labels too.
5. **Routing** (`route`): BODY words (≥ 8) or CORE at stake → an **adjudicating agent** (fresh context, both annotations and the
   evidence, nothing of any extractor), who decides or **escalates** a scientifically relevant, page-unsettleable question to BAEA;
   only optional parts or a few words → **conservative exclusion** (left out as `foreign`, basis recorded).
6. **Resolution** (`resolve`): the agent reference `agent-reference-body/v1` — per segment the label and its basis (`agreed`,
   `adjudicated`, `conservative_exclusion`, `baea_pending`), CORE, source state; sealed by digest, without publisher text,
   marked `not_human_gold`.

## 3. The initial expert check (once, before the qualification result is used)

Fixed now, drawn after the agent reference of the holdout exists and before any prediction:

| Part | Size | Purpose |
|---|---|---|
| random **clear** cases (no routed item) | 20 | bounds the material error rate of the reference where the procedure is most confident |
| targeted constellations | 2 each of: live / updates, structured (recipe, tables), interview, opinion, paywall-hidden text, page with captions, page with subheadings, script-only text | the procedure on hard page types |
| conservative-exclusion audit | 10 excluded segments | whether exclusion costs article text |
| BAEA items | all escalated | the scientific questions themselves |

A **case check** shows the reference's text types over the article region; the operator confirms or marks wrong segments with
the right label (`baea.py`, item kind `case_check`). Effort (*scenario assumption*, to be measured): 2–3 min per case check,
about 1 min per audit item and per BAEA item → **about 1.5–2.5 h** for the whole check, independent of the number of outlets.

## 4. Acceptance and escalation criteria (frozen before qualification)

- **Material reference error**: in a checked case, a segment of at least 8 words typed `body` that is not running text, or not
  typed `body` that is; or a wrong CORE decision. *HARD GATE on the procedure*: harm — a wrong reference biases every candidate
  measure; metric — material errors among the 20 random clear cases; threshold — **0**; why — with 20 cases a procedure that errs
  materially in 10 % of clear cases is detected with probability 88 % (15 %: 96 %); a continuous estimate from 20 cases would be too
  wide to act on. On **≥ 1** material error: the error class is analysed, codebook and instructions get a new version, the affected
  class is re-annotated, and a **new** random check of 20 is drawn (never the same cases).
- **Escalation**: an adjudicator escalates only questions that change BODY words or CORE and cannot be settled from the page; a
  BAEA answer that states a rule (e.g. paywall-hidden stored text) is recorded as a decision and applied by version, not case by
  case.
- **Candidate result**: no hard gate (principles §4); the operator weighs harms in the order of plan v1 §7 against the baseline,
  with the BAEA answers and the expert check.
- No criterion is changed after holdout results are seen.

## 5. Sample design

The operator's effort no longer grows with the sample; the agents' does (measured in the trial: 57–80 k tokens per annotator per
case, 58–83 k per adjudication). **Recommendation: 4 documents per qualified outlet** (~324, in replicates 1–4; replicate 1 alone
remains a valid sample) — a zero rate's upper bound falls to about 1.2 % (2 per outlet: 2.3 %), and outlet-level systematic defects
show in up to four cases. The holdout acquisition commission must allow ≥ 6 item requests per outlet (CPD-0044 preparation: 4).

## 6. Separation

Development (all 4,759 stored pages, every trial) · independent qualification (holdout runs only) · agent reference (sealed before
predictions) · human control (expert check, BAEA) · production activation (a separate decision). The development trial of
2026-11-28 is development evidence: it informs the procedure, it qualifies nothing.

## 7. Evidence from the development trial (2026-11-28)

[`agent_trial_2026-11-28/`](agent_trial_2026-11-28/): six random cases of the BODY control with the operator's verdicts — two
annotators agreed on the text type of 100 % of the words; 86 of 89 control blocks match the operator, CORE 6 of 6; the 3 differing
blocks (18 words) are one quote box with name and role (case B03), now a codebook rule; three procedure defects were found and
fixed (source-state options refused, a merged decision overwriting a subheading, a source-state escalation blanking labels), and
the stated-body comparison was made punctuation-blind after an adjudicator found a false trigger. One BAEA item: whether
paywall-hidden stored text counts as visible (source state, CORE).
