# Autonomous reference control `autonomous-reference-control/1` (CPD-0055)

**Status: FROZEN with the commit that adds it, before any control reading and before any candidate or layer output on the cases.**
Digests: [`AUTONOMOUS_CONTROL_FREEZE_2026-12-07.json`](AUTONOMOUS_CONTROL_FREEZE_2026-12-07.json).

Authority: the operator's brief of 2026-12-07 (§3, §4): a personal control of the review cases by the operator is not required for
these tasks; the control is autonomous, the gates are revised openly and versioned before it starts.

## 1. What changes and what does not

It **replaces the control step** of two frozen designs: [CORE precision §4](CORE_REQUALIFICATION_PRECISION_2026-12-04.md) and
[metadata design §5](METADATA_QUALIFICATION_DESIGN_2026-12-04.md). Both documents stay as written.

- **The human gate of those designs is `NOT_PERFORMED`.** It is not passed, waived as passed, or inherited by this procedure.
- Unchanged: the candidates (`content-quality/4`, `/5`, the metadata layers and tables), the references' construction, the
  constructs and classes, the sample of 87 items, what counts as a material error, every gate threshold (0), the scoring
  questions and the acceptance and decision rules.
- A reference that passes is `SEALED_AFTER_AUTONOMOUS_CONTROL`: an **agent reference, agent-controlled**. It is not human gold and
  not human-validated. The human BODY validation of the corpus is unaffected.

## 2. The control

**Items:** the 87 of the joint review package (CORE 39; M2 26; M1 12; M3 10), random and targeted parts as drawn there.

1. **Blind reading.** A checker (`claude-sonnet-5-5`, fresh context, at most five CORE or M2 cases per context) gets the frozen
   annotator instructions of the component and the same evidence the annotators got — no reference value, no annotator answer, no
   candidate or layer output. It writes its own answer with the evidence it rests on.
2. **Deterministic checks**, written for this control and independent of the layers' code:
   CORE — a `yes` with fewer than 150 words in non-hidden segments, or with more than half of the stated body in no segment;
   M2 — a section label, a schema.org type or an agency of the reference that the packet does not contain; an AI value without an
   AI wording at the cited place, or an AI wording on a page the reference calls `none_declared`;
   M3 — identical word sequences not called `exact`; `same_text` with less than half of the shorter text aligned, or `no` with at
   least 95 % aligned and lengths within 10 %;
   M1 — each code of the entry exists in the pinned vocabulary and is current.
   A deterministic finding never changes a value by itself; it sends the item to adjudication.
3. **Adjudication** (`claude-opus-5-5`) of every item where the checker differs from the reference or a deterministic check fires:
   the adjudicator gets the instructions, the evidence, the two judgements **in random order as X and Y without saying which is
   the reference**, and the deterministic finding. It gives the value the evidence supports, `unresolvable` when the evidence
   cannot decide it, or `escalate` only for a question the codebook or the design does not settle.

**Independence, as it actually is:** separate contexts, blinded to each other and to the candidates. The checker shares its model
with one annotator of each of CORE, M2 and M3; all models are of one family. A common systematic error of these models would pass
this control — a stated limitation, not measured.

## 3. Values after control

- Checker equals reference, no finding → `confirmed`. Adjudicator supports the reference → `upheld`. Supports another value →
  `corrected` (the reference takes it).
- `unresolvable`: CORE → `unsure` (the codebook's rule for unclear evidence); M2 → the question of that case is `unresolved` and
  left out of the comparison; M3 → the pair is left out; M1 → the entry's class is `unsure`. Missing evidence is never replaced by
  a forced decision.
- **Material error** (as in the frozen designs, now judged by the adjudicator; `unresolvable` counts as one, because the reference
  asserted what the evidence cannot decide): CORE — the core value changes; M2 — Q-SEC, Q-AI or Q-AGENCY changes; M1 — a
  randomly drawn `correct` entry is not `correct` or `defensible`; M3 — the pair changes between same text and not the same text.

## 4. Gates, repair and escalation

- Per component (CORE, M2, M1, M3): **0 material errors among its random items.** Targeted items are corrected and counted; they
  do not decide the gate.
- **A failed gate is not redeclared.** One repair: name the error class; every item of that component's reference that the class
  can affect is read again blind and adjudicated; then a **new random control of the same size, disjoint** from the first (seed
  `20261208`), with the same gate. A second failure leaves the component's reference unsealed and the component unqualified.
- **Escalation to the operator** only for an undecided scientific rule. Fewer than the needed disjoint items for a re-check:
  every remaining item is controlled.

## 5. Scoring and adoption (the frozen rules, with the operator's reservation)

Sealed references are committed before any prediction. CORE and the metadata layers are then scored exactly as frozen; the code
that does it is pinned in the freeze record (changed before any scoring, to compute what the frozen designs ask: weighted
estimates Q-1 to Q-6; per-question precision of known values and coverage). Metadata errors are classified by cause (layer,
reference, ambiguous page) by an adjudicator after scoring.

**`/5` is adopted by this run only if** the precised rule recommends it (corrections K1+K2 exceed harms K4, no reason with three
or more harms) **and** no outlet or country loses all positive CORE on the reserve, except outlets whose wall is empirically shown
(stored-page evidence or the access check). Otherwise the adoption is the operator's decision (brief §5). Nothing is developed on
holdout or reserve pages.
