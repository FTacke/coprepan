# CPD-0055 — Autonomous reference control, and what CORE and the metadata components are qualified for

| Field | Value |
|---|---|
| Date | 2026-12-07 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | `autonomous-reference-control/1` as the control of the 2026-12-04 agent references; the CORE reference and the M1 and M3 references `SEALED_AFTER_AUTONOMOUS_CONTROL`; the `exact` relation of `text-reuse/2` qualified within its evidence. **Debt / not done:** no human control (`NOT_PERFORMED`); the adoption of `content-quality/5` is the operator's; the M2 reference is unsealed and its layers stay provisional; section-map/1 has two wrong entries |
| Decided by | the operator's brief of 2026-12-07 (Session_E, "Autonome Referenzkontrolle, wissenschaftlicher Qualifikationsabschluss und Paywall-Diagnose", §3–§5): no personal control by the operator; gates revised openly and versioned before the control; method details are the commissioned agent's |
| Kind | scientific method · validation |
| Execution | `scripts/autonomous_control.py`, `scripts/core_requalification.py score`, `scripts/metadata_qualification.py score`; `tests/test_autonomous_control.py` |
| Builds on / amends | replaces the **control step** of CPD-0052 (precision §4, metadata design §5); candidates, references' construction, constructs, material-error definitions, thresholds and decision rules unchanged |
| Run report | [`2026-12-07 autonomous control, qualification and access check`](../agent-runs/2026-12-07_coprepan-autonomous-control-and-access-check.md) |
| Evidence | [design](../intake/validation/AUTONOMOUS_REFERENCE_CONTROL_1.md) ([freeze](../intake/validation/AUTONOMOUS_CONTROL_FREEZE_2026-12-07.json)); [reader instructions](../intake/validation/AGENT_CONTROL_READER_1.md); [round 1](../intake/validation/qualification_2026-12-07/control_record_round1.json), [M2 repair](../intake/validation/qualification_2026-12-07/control_repair_M2.json), [round 2](../intake/validation/qualification_2026-12-07/control_record_round2.json); [sealed CORE](../intake/validation/qualification_2026-12-07/core_reference_sealed.json), [sealed metadata](../intake/validation/qualification_2026-12-07/metadata_reference_sealed.json); [CORE result](../intake/validation/qualification_2026-12-07/core_result.json), [metadata result](../intake/validation/qualification_2026-12-07/metadata_result.json) |

## Context

CPD-0052 left the CORE and metadata references unscored, waiting for a check by the operator of 87 items. The operator decided on
2026-12-07 that these tasks are to be checked autonomously from the evidence, with independent agents and adjudication, and that
the change is to be made openly and before any new check or candidate evaluation.

## Decision

1. **The control** (frozen in commit `ea0cd03`, before any reading): a blind checker (Sonnet) on the annotators' own evidence;
   mechanical observations; blind adjudication (Opus) of two judgements in random order; 0 material errors among the random items
   of each component; one repair with a new disjoint random control, a second failure leaves the reference unsealed. The human
   gate is `NOT_PERFORMED`, not passed. The references are agent references, agent-controlled — never human gold.
2. **Result.** CORE: 20 of 20 random confirmed; 2 targeted values corrected (`no` → `unsure`). M1 and M3 passed. M2 failed
   (one section level that only the page's breadcrumb states), was repaired (7 affected cases, 1 corrected) and **failed again**
   in the new control (one AI value that turns on a publisher keyword the instructions do not settle).
3. **CORE, `/4` against `/5`** (154 reserve documents): corrections K1+K2 = 7, K3 = 7, new false rejects K4 = 0, correct documents
   withheld K5 = 3; false accepts among accepted, outlet-weighted, 7.9 % → 3.3 % (difference −4.6 points, 95 % −6.1 to −3.2);
   96.9 % of the reference's CORE body words kept. The precised rule recommends `/5`. **Eight outlets keep no positive CORE on the
   reserve**; for `es_eldiario_es` (2) and `es_el_mundo` (1) the withheld documents are `yes` in the reference. By the rule frozen
   with the control, **the adoption is the operator's decision**; this record adopts nothing. The interim rule of CPD-0050 stays
   (positive CORE only where `/4` and `/5` both accept), so what is annotated and exported is the same as under `/5`.
4. **Metadata, component by component.**
   - section-map/1 (M1, 313 entries): 282 correct, 29 defensible, 2 incorrect (`nuestra palabra` → editorial;
     `infraestructura` → `medtop:04000000`). **Not qualified**; the mapped layers stay provisional. A corrected table would be a
     new version with its own check.
   - text reuse (M3): `exact` 7 of 7 confirmed (95 % lower bound 0.65) — **qualified for precision only**. `near_identical` and
     `contained`: no pair existed in the frame — **not qualified**. Two of three pairs below the threshold are the same text:
     **no recall claim**.
   - section label, declared types, genre, AI disclosure, agency credit (M2): **not qualified**; no layer was compared, so the
     156 cases stay unused for a later, better-specified control.
5. **Independence as it was:** separate contexts, blinded; transcript audit: no reader or adjudicator opened a reference, an
   annotator answer or a candidate output (one adjudicator listed its own output directory, one wrote its answers by script). One
   model family throughout and the checker's model also annotated: a shared systematic error would pass unnoticed.

## Alternatives considered

- **Repeat M2 controls until one passes** — rejected: that redeclares a failed gate.
- **Escalate the deciding AI case so that M2 does not fail** — rejected for this run: the adjudicator decided it, the gate counts
  it. The rule itself is a question for the next version (below).
- **Compare the M2 layers with the unsealed reference "for information"** — rejected: it would consume the cases for a later
  qualification.
- **Adopt `/5` here** — rejected: whole-outlet losses not explained by the evidence are reserved to the operator.

## Not decided here

- Whether `content-quality/5` becomes the adopted CORE definition (recommendation: adopt it — it is what the interim rule already
  does; alternative: keep `/4` adopted with the interim rule until the successor candidate `content-quality/6` of
  [CPD-0054](CPD-0054_live-access-check-and-content-quality-6-candidate.md) has been tested independently).
- For a later metadata control: whether a publisher's AI keyword without any visible statement is an AI declaration, and whether
  a `WebPage` node counts among the article's declared types (adjudicators read it differently).
- section-map/2.
