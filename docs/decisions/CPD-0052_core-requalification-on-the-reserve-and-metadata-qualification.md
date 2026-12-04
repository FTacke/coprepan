# CPD-0052 — CORE requalification on the reserve, the metadata qualification, and the joint expert review package

| Field | Value |
|---|---|
| Date | 2026-12-04 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | (validation debt: expert check pending; scoring blocked until sealed) the frozen precision of the CORE requalification and the CORE-only reference instructions; the **agent references** for CORE (154 reserve documents) and for metadata (M1 section-map table, M2 156 holdout cases, M3 16 text pairs) in state `AGENT_REFERENCE_NOT_YET_EXPERT_CHECKED`; the joint review package (87 items). **Not done:** the expert check, the seal, the scoring of `/4` against `/5`, any qualification verdict for metadata |
| Decided by | the operator's brief of 2026-12-04 (Session_E, "CORE-Nachqualifikation, Metadaten und wissenschaftlicher Produktionsabschluss", §3–§5, §9): the reserve opened **only** for this requalification; the human input control may not be skipped; method details are the commissioned agent's |
| Kind | scientific method · validation |
| Execution | `scripts/core_requalification.py`, `scripts/metadata_qualification.py`, `scripts/joint_review_package.py`, `scripts/study_paywall_diagnosis.py`; `tests/test_scientific_processing.py` (classes K1–K7, precised rule) |
| Builds on / amends | builds on CPD-0045, CPD-0046 (compact agent workflow, expert gate), CPD-0050 (requalification design, `/5` candidate, interim rule); precises CPD-0050's decision rule (below) without changing the candidate |
| Run report | [`2026-12-04 CORE requalification, metadata and production readiness`](../agent-runs/2026-12-04_coprepan-core-requalification-metadata.md) |
| Evidence | [precision](../intake/validation/CORE_REQUALIFICATION_PRECISION_2026-12-04.md) ([json](../intake/validation/CORE_REQUALIFICATION_PRECISION_2026-12-04.json)); [CORE-only instructions](../intake/validation/AGENT_ANNOTATOR_CORE_1.md); [metadata design](../intake/validation/METADATA_QUALIFICATION_DESIGN_2026-12-04.md) ([freeze](../intake/validation/METADATA_QUALIFICATION_FREEZE_2026-12-04.json)); [paywall diagnosis](../intake/quality/paywall_diagnosis_2026-12-04.md) |

## Context

CPD-0050 left `/5` a candidate with a frozen requalification design and the reserve closed; the metadata layers were assessed but
never qualified on independent cases. The operator's brief authorized the reserve for this requalification only, asked for a
differentiated evaluation before opening, an agent-based metadata qualification with frozen components, a paywall diagnosis on
development data, and a compact human expert check that may not be skipped.

## Decision

1. **Precision before opening (commit 6c7c7d4, pushed 15:53 and kept on the remote branch; on `main` as 049e74d, same content; reserve opened 15:54).** Every `/4` ACCEPT on the reserve is put in
   one of K1 corrected false accept rejected, K2 corrected false accept withheld (UNSURE), K3 reference unsure (neither correction
   nor harm), K4 new false reject, K5 correct accept withheld, K6 unchanged accept, K7 `/4` not accepting. The frozen rule of
   CPD-0050 is reported **as written** (it counted K3 among corrections); the **precised rule** counts K1+K2 as corrections, K4 as
   harm and K5 as cost, and its verdict is reported beside the frozen one. The BODY population effect (words in positive CORE
   under `/4` and `/5`) and the outlets and countries losing all positive CORE are reported. `/5` and the acceptance criteria
   are unchanged.
2. **CORE-only reference.** The full agent-annotator/2 packet is not needed for one question; the CORE and access paragraph is
   taken verbatim into `agent-annotator-core/1` with an access class (free evident, wall shown, declared not free only, unclear,
   not applicable). Annotator A Opus, B Sonnet, adjudicator Opus; at most four cases per context; no candidate output, no `/4`
   or `/5` value in any context (transcript audit clean). Result: yes 119, no 28, unsure 7; agreed 145, adjudicated 9; no
   escalation.
3. **Seal and scoring order.** The expert check (20 random clear cases, seed 20261204, plus every adjudicated case and every
   declared-not-free case: 39 items) is applied by `core_requalification.py seal`; the gate is 0 material errors among the random
   items (any corrected CORE value). Only a sealed, committed reference is scored (`score` refuses otherwise); `/4` and `/5` are
   scored as a pair. The reserve is consumed afterwards.
4. **Metadata qualification (agent-based).** Independence: every metadata rule file was last changed on 2026-11-15, the holdout
   was acquired on 2026-11-28 — no holdout finding entered metadata development. The old 70-case blind control is not reused.
   Frozen per component before any reference: **M1** the section-map/1 table at table level (313 entries; A Opus, B Sonnet);
   **M2** the 156 primary holdout cases on Q-SEC, Q-TYPE, Q-GENRE, Q-AI, Q-AGENCY (declared vs inferred kept apart; no AI
   disclosure is `none_declared`, never "human"); **M3** text reuse on pairs in strata (exact, near-identical, contained, shared
   agency template, topical only). Agent result, unchecked: M1 283 correct, 28 defensible, 2 incorrect; M2 156 cases (22
   adjudicated); M3 16 pairs (exact 7, near-identical 2, shared source partial 1, unrelated 6). M3's independent population
   contains no near-identical or contained relation the machine found, so it can qualify at most `exact`; the 2 near-identical
   reference pairs sit in the stratum below the threshold (possible misses).
5. **Joint review package**: one local page with the 39 CORE and 48 metadata items (87), gates kept separate; answers are split
   back per component. No full operator annotation.
6. **Paywall diagnosis (development only)**: no new candidate; a minimal real access check (30 page loads, five outlets) is
   proposed for authorization.

## Alternatives considered

- **Scoring before the expert check** — rejected: the brief requires the seal before candidate evaluation.
- **Re-annotating the reserve with the full packet** — rejected: one question; the CORE paragraph is identical.
- **Qualifying metadata on the 70-case blind control** — rejected: reused, not independent of the 2026-11-15 repairs.
- **A `/6` from the stored pages** — rejected: the five unresolved outlets cannot be decided without a rendering check.

## Not decided here (the operator's decision)

- the joint expert review (one sitting; page `review.html` in the workspace), after which seal, commit and score are mechanical;
- authorization of the minimal real access check;
- adoption of `/5` after the scoring; the metadata verdicts follow from the sealed gates.
