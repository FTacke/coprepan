# Architecture Index — which document is authoritative

**Purpose.** Answer one question: *which document is authoritative for X, right now?* This index
is the only map of authority in the repository. A document appears in exactly one of §1–§3, §5,
§6.

**How authority is determined.** By the decision that governs a document and by the status line in
its header — never by its age, its length or its file name.

**Reading order.** [`AGENTS.md`](../../AGENTS.md) → [`docs/STATUS.md`](../STATUS.md) → this index →
the document for your area → the decisions it cites.

**Nothing listed here is implemented** unless `docs/STATUS.md` says so. "Normative target" means:
this is what is to be built and what work is measured against; it does not mean it exists.

---

## 0. Component entry points

One entry point per subsystem. A component index holds the current rules, state and navigation of
its area.

| Subsystem | Entry point | Implementation state |
|---|---|---|
| Storage, preservation, provenance | [`docs/storage/INDEX.md`](../storage/INDEX.md) | root resolution with the identity check (T2), promotion, spool, ledger, layer store, pre-copy and backup tools; PRESERVATION primary on the institutional share since 2026-10-18 with a verified BACKUP (2026-10-19); LEGACY holding PRESENT (2026-10-20); no production write on the new primary yet |
| Corpus supply (registry attributes, cohorts, targets, monitoring) | [`docs/corpus_supply/INDEX.md`](../corpus_supply/INDEX.md) | registry schema; 126 outlets: 114 registered by record, 12 proposed (`docs/STATUS.md` §3) |
| Identity (id serialisation, canonical URL key, identity tables) | [`docs/identity/INDEX.md`](../identity/INDEX.md) | serialisation, URL key, document and version assignment; identity tables of the real material of the canaries and intakes in the runtime workspace (CPD-0028 §2); no alias rule, no syndication cluster |
| Acquisition (run, discovery, fetcher, policy gate, crawler identity, fetch record, pack; bounded intake) | [`docs/acquisition/INDEX.md`](../acquisition/INDEX.md) | built and tested offline; used against real outlets in bounded canaries, waves and intakes 2026-10-08 to 2026-10-11 (`docs/STATUS.md` §5a–§5g); not activated (`external_acquisition` `disabled` outside an armed run) |
| Extraction (record, blocks, metadata, replay) | [`docs/extraction/INDEX.md`](../extraction/INDEX.md) | contract, a baseline extractor (`EXPERIMENTAL`), an evaluation harness and a gold-sample design; no gold; nothing validated or adopted |
| Admission labels | [`docs/admission/INDEX.md`](../admission/INDEX.md) | the technical label only, offline; no content-level label |
| NLP, enrichment, LLM policy | [`docs/nlp/INDEX.md`](../nlp/INDEX.md) | not started |
| Correction and ambiguity marking of verb morphology (`morph_post`), open linguistic tasks | [`docs/nlp/MORPH_POST_LAYER.md`](../nlp/MORPH_POST_LAYER.md) | prepared, not active: rules, module and tests; activation, backfill and release are operator releases (O-13) |
| Cross-corpus analysis contract | [`docs/crosscorpus/INDEX.md`](../crosscorpus/INDEX.md) | a technical proposal with a validator, COPREPAN's adapter and synthetic fixtures; not adopted by CO.RA.PAN |
| Release (native export object, release manifest and freeze, package, study population) | [`docs/release/INDEX.md`](../release/INDEX.md) | export object and release mechanics built and tested offline on synthetic pages; no corpus export can be built (no adopted extractor); no release exists |
| Legacy system and legacy corpus | [`docs/legacy/INDEX.md`](../legacy/INDEX.md) | rules in force; freeze manifest built and verified (O-10); preserved copy (LEGACY tree `coprepan`) and restore check done 2026-10-20 (CPD-0032); study loader open |

Normalisation has no component index yet: until its first implementation run it is specified in the target
architecture (§1). The run that starts implementing it creates its `docs/<component>/INDEX.md`
and adds it here.

**Contracts this repository does not own.** [`contracts/crosscorpus-storage-v1/`](../../contracts/crosscorpus-storage-v1/CONTRACT.md)
is a verbatim, digest-pinned copy of the joint storage contract (revision 2), whose canonical home is the CO.RA.PAN repository;
it is in force here by CPD-0015 and CPD-0031 and is never edited here.
[`contracts/crosscorpus-release-v1/`](../../contracts/crosscorpus-release-v1/CONTRACT.md)
is a verbatim, digest-pinned copy of the joint release contract, whose canonical home is the
CO.RA.PAN repository. It is normative here by CPD-0012 and is never edited here. *Since 2026-11-14 the
copy is draft revision 2, locally adopted by CPD-0034 (still `DRAFT`, not jointly adopted).* *Since 2026-11-28 the copy is
draft revision 3 (typed written text, §8.1; `683f08f2…e667`), taken locally by CPD-0047 — still `DRAFT`, not jointly adopted,
and no release may be built under it before the joint adoption. Its §8.1 is the only normative source of the written text
types for both cross-corpus contracts; the analysis contract refers to it (amendments A1–A6).*

## 1. Core — authoritative

| Document | Scope | Status | Governed by |
|---|---|---|---|
| [`AGENTS.md`](../../AGENTS.md) | agent and developer rules | NORMATIVE | — |
| [`docs/STATUS.md`](../STATUS.md) | what is planned / implemented / validated / activated; open gates | AUTHORITATIVE for the current state; self-checked by the test suite | — |
| [`TARGET_ARCHITECTURE.md`](TARGET_ARCHITECTURE.md) | stages, stage contracts, common rules, identity, extraction and release design | NORMATIVE TARGET — not implemented | CPD-0001 |
| [`PHASE3_SCIENTIFIC_ARCHITECTURE.md`](PHASE3_SCIENTIFIC_ARCHITECTURE.md) | order and boundaries of the text layers from extraction to the contract export; where human gold attaches | NORMATIVE TARGET — partly implemented; nothing validated | CPD-0008 |
| [`TERMINOLOGY_AND_NAMING.md`](TERMINOLOGY_AND_NAMING.md) | terms, human-facing names, identifiers, vocabularies, legacy naming | NORMATIVE | CPD-0002 |
| [`docs/methodology/TRANSFORMATION_AND_VALIDATION_PRINCIPLES.md`](../methodology/TRANSFORMATION_AND_VALIDATION_PRINCIPLES.md) | how transformations are developed, evaluated and validated; evidence rules; forward-only evolution | NORMATIVE | CPD-0001 §8 |
| [`docs/plans/COPREPAN3_FOUNDATION_MASTER_PLAN.md`](../plans/COPREPAN3_FOUNDATION_MASTER_PLAN.md) | goal, scope, phases, gates, open operator and institutional decisions, next run | ACTIVE PLAN | CPD-0001, CPD-0002 |

## 2. Decisions — active

Registry and rules: [`docs/decisions/README.md`](../decisions/README.md).

| ID | Decision | Status |
|---|---|---|
| [CPD-0001](../decisions/CPD-0001_strategy-c-greenfield-core-and-foundation-principles.md) | Strategy C and the foundation principles | `ACTIVE` |
| [CPD-0002](../decisions/CPD-0002_terminology-and-naming-model.md) | Terminology and naming model | `ACTIVE` |
| [CPD-0003](../decisions/CPD-0003_id-serialisation-and-canonical-url-key.md) | Id serialisation and canonical URL key | `ACTIVE` |
| [CPD-0004](../decisions/CPD-0004_legacy-component-dispositions.md) | Legacy component dispositions | `ACTIVE` |
| [CPD-0005](../decisions/CPD-0005_core-pipeline-contracts.md) | Core pipeline contracts (run, fetch record, pack, identity, extraction, layers) | `ACTIVE_WITH_VALIDATION_DEBT`; amended by CPD-0006 §1 |
| [CPD-0006](../decisions/CPD-0006_discovery-transport-policy-gate-and-readiness.md) | Discovery, HTTP transport, policy gate, crawler identity, readiness contracts | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0007](../decisions/CPD-0007_refetch-qualification-admission-labels-and-evaluation-instruments.md) | Legacy freeze manifest; candidate qualification; re-fetch lifecycle and plan; conditional requests; channel health; technical admission labels; extractor lifecycle; evaluation harness; canary preflight | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0008](../decisions/CPD-0008_cross-corpus-analysis-contract-and-phase3-layer-architecture.md) | Cross-corpus analysis contract (technical proposal; binds COPREPAN only) and the Phase-3 layer architecture | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0009](../decisions/CPD-0009_single-writer-recovery-and-operation-semantics.md) | One writer per workspace; recovery after interruption; operation semantics (at-least-once requests, exactly-once evidence identity); chained ledger records; exclusive binding on the preservation root | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0010](../decisions/CPD-0010_evidence-classes-chained-evidence-and-rebuildable-identity.md) | Evidence classes: chained primary evidence with anchored heads; derived candidates and identity tables checked against and rebuildable from the evidence | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0011](../decisions/CPD-0011_native-export-object-and-release-layer-mapping.md) | The native export object `coprepan-export/v1` and its mapping into a release | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0012](../decisions/CPD-0012_local-adoption-of-crosscorpus-release-v1-and-study-pin-semantics.md) | CO.PRE.PAN's adoption of the joint release contract `crosscorpus-release/v1` (binds CO.PRE.PAN only; not jointly frozen); what a study pins | `PARTIALLY_SUPERSEDED` (2026-11-14: its adoption record of revision 1, by CPD-0034); amends CPD-0008 §7 |
| [CPD-0013](../decisions/CPD-0013_canary-registration-and-canary-acquisition-policy.md) | Registration by record and the canary subset (O-11); acquisition and schedule policy of the first real canary (O-1); `Crawl-delay` may bind (policy schema `v2`) | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0014](../decisions/CPD-0014_crawler-identity-and-storage-roles-with-interim-preservation.md) | Crawler identity and its public page (O-2); storage roles shared with CO.RA.PAN, role separation, interim primary preservation root, planned move to the university file system | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0015](../decisions/CPD-0015_joint-storage-contract-and-outage-spool-in-the-acquisition-path.md) | Joint storage-management contract `crosscorpus-storage/v1` in force (pinned copy, own implementation, shared cases); the outage spool wired into the acquisition path | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0016](../decisions/CPD-0016_canary-driver-budgets-and-canary-baseline.md) | The staged canary driver, budgets of real requests, the canary-scope baseline, the arming protocol | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0017](../decisions/CPD-0017_scientific-tdm-acquisition-and-robots-policy.md) | Scientific TDM acquisition and robots policy: three layers, the research override, access controls that end a path | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0018](../decisions/CPD-0018_classical-extractor-candidates-of-the-first-comparison.md) | The classical extractor candidates of the first comparison, their pins (extra `phase3`, not a runtime dependency) and wrappers | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0019](../decisions/CPD-0019_canary-findings-repair-budget-reservation-and-source-discovery-inventory.md) | Repair of the first canary's findings F1–F7; hop-wise budgets with a part reserved for index expansion; the source-discovery inventory and its analytic flags; second and extended canary | `ACTIVE_WITH_VALIDATION_DEBT`; amends CPD-0016 §1–§2 |
| [CPD-0020](../decisions/CPD-0020_candidate-budget-order-listings-new-outlets-and-operator-workflow.md) | Candidate budget newest-first; HTML listings (pagination, dates, waiting candidates); an index read incrementally; outlets new to the registry; the consolidated qualification overview; the operator's canary workflow | `ACTIVE_WITH_VALIDATION_DEBT`; amends CPD-0019 §7, §9 |
| [CPD-0021](../decisions/CPD-0021_operator-workflow-hardening.md) | The operator's canary workflow after its review: scope shown before `ARM`, disarming read back from file, HEAD and remote, `--disarm-only`, an incomplete run keeps its evidence | `ACTIVE_WITH_VALIDATION_DEBT`; amends CPD-0020 §7 |
| [CPD-0022](../decisions/CPD-0022_delegated-operator-authorisation.md) | Delegated operator authorisation: a direction with a design; the history of the refusal | `SUPERSEDED` by CPD-0023 |
| [CPD-0023](../decisions/CPD-0023_delegated-operator-authorisation-in-force.md) | Delegated operator authorisation in force: the authorisation record (`config/operator_authorizations/`), `src/coprepan/delegation.py`, the delegated mode of `scripts/canary_operator.py`; the interactive mode unchanged | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0024](../decisions/CPD-0024_wave-limits-cap-the-canary-budget.md) | A wave's limits cap the canary budget; a canary under a wave may be one to fifteen outlets | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0025](../decisions/CPD-0025_comprehensive-source-qualification.md) | Qualification of the whole source stock: dispositions by rule (`scripts/build_qualification_proposal.py`), registration amendments (`scripts/amend_registration.py`), nameless query in the URL key, scope of allow rules, `utm_` removal, waves of up to 24 outlets | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0026](../decisions/CPD-0026_identity-rebuild-after-url-rules-v2-classifier-3-and-origin-amendments.md) | Identity rebuild adopted after a URL-rule amendment; access-control/3; four origin amendments; the access-restriction review | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0027](../decisions/CPD-0027_access-holds-have-a-scope-and-a-refused-robots-address-is-not-a-refused-origin.md) | Scoped access holds (`access_control.hold_scope`), the robots address by RFC 9309 §2.3.1, holds re-derived in both directions, the block-page class; policy `canary/2026-10-10.1` | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0028](../decisions/CPD-0028_confirmation-of-the-open-points-of-cpd-0025-to-cpd-0027.md) | Forward-only confirmation of the open points of CPD-0025 (threshold), CPD-0026 (identity adoption; review in `docs/identity/identity_adoption_review_2026-10-10.json`) and CPD-0027 (access policy in an intake; El País excluded) | `ACTIVE` |
| [CPD-0029](../decisions/CPD-0029_the-bounded-timed-intake.md) | The bounded, timed intake: `src/coprepan/intake.py` (plan, budgeted fetcher, selection, controller, finalizer), `src/coprepan/intake_report.py` (measurement, anomaly flags, review package), `scripts/intake_operator.py` (plan, start, tick, status, stop, import-report); records in `config/intake/` | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0030](../decisions/CPD-0030_newfs-target-identity-and-verified-pre-copy.md) | NEW_FS: the PRESERVATION root's identity is checked at every resolution (T2), the pre-copy tool, the verified pre-copy to the institutional share; cutover 2026-10-18 (Phase C), BACKUP 2026-10-19 (Phase D) | `ACTIVE`; amends CPD-0014 §6/§8 |
| [CPD-0031](../decisions/CPD-0031_crosscorpus-storage-revision-2-legacy-archive-holding.md) | `crosscorpus-storage/v1` revision 2 taken over: the archive holding LEGACY | `ACTIVE`; decision 3 superseded by CPD-0032 |
| [CPD-0032](../decisions/CPD-0032_legacy-holding-activated-legacy-system-and-frozen-press-corpus.md) | CO.PRE.PAN's LEGACY holding activated: the legacy system and its frozen press corpus archived as tree `coprepan` | `ACTIVE`; supersedes CPD-0031 decision 3 |
| [CPD-0033](../decisions/CPD-0033_bounded-shared-io-corapan-priority-and-incremental-backup.md) | Bounded shared I/O with CO.RA.PAN's priority: resource policy, share gate, sibling advisory (caution only), `PAUSE_IO`, floors; manifest index of a promotion; verified local read after preservation; `intake-controller/2`; the incremental backup with stated evidence reuse and fixity rotation | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0034](../decisions/CPD-0034_local-adoption-of-crosscorpus-release-v1-revision-2.md) | `crosscorpus-release/v1` draft revision 2 taken over and the local adoption renewed against it (93 cases, 30 pattern vectors reproduced); not a joint adoption | `PARTIALLY_SUPERSEDED` (2026-11-28: its adoption record, by CPD-0047); supersedes in part CPD-0012 (its adoption record) |
| [CPD-0035](../decisions/CPD-0035_weekday-maintenance-calendar-transfer-priority-and-bounded-catch-up.md) | Weekday maintenance calendar enforced in code; backup outcomes and health by missed weekday slots; no automatic FULL run; CO.RA.PAN slow or recovering holds new transfers; bounded catch-up, drain and cache warm-up | `ACTIVE_WITH_VALIDATION_DEBT`; amends CPD-0033 |
| [CPD-0036](../decisions/CPD-0036_deferred-local-preservation-for-qualification-waves.md) | A qualification wave may defer its preservation to the runtime workspace (no target contact, honest PRESERVATION_PENDING, local verification; later promotion behind every gate of shared storage); a wave may read up to four channels; channel-selection/2 | `ACTIVE_WITH_VALIDATION_DEBT`; amends CPD-0024 |
| [CPD-0037](../decisions/CPD-0037_incremental-workspace-checks-and-interleaved-intake.md) | Workspace checks that scale with what is new (anchors, verified packs not re-hashed on the fast path, a rotating fixity audit, the full audit after any finding and weekly); canary-driver/8; intake-controller/3 interleaves outlets with allowances per outlet and a drain period | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0038](../decisions/CPD-0038_candidate-article-extractor-and-content-quality-gate.md) | A candidate article extractor (`article_html/0.1.0`) and a candidate content-quality gate (`content-quality/2`), measured in two blind controls; not binding — the scientific activation is the operator's | `PARTIALLY_SUPERSEDED` by CPD-0039 (open question 2, `machine_text`) |
| [CPD-0039](../decisions/CPD-0039_text-surfaces-iptc-provenance-and-core-quality.md) | CORE is text quality, not origin or metadata; IPTC Media Topics / Genre as reference taxonomies; candidates: `extraction/2` (unit kind `subtitle`, `ai_summary` module), `article_html/0.2.0`, `section-map/1`, scope / genre / AI / agency / text-reuse layers, `content-quality/3` | `PARTIALLY_SUPERSEDED` (components are candidates; three preferred candidates by CPD-0040, the CORE gate by CPD-0042) |
| [CPD-0040](../decisions/CPD-0040_phase3-repair-title-surface-agency-roles-text-match-and-blind-control.md) | Phase-3 repair: `article_html/0.3.0` (title chosen among the `h1` blocks, bounded subtitle paths, BODY identical), `agency-credit/2` (role and declared use apart), `text-reuse/2` (exact / near-identical / contained), `editorial-metadata/2`; a frozen blind control | `PARTIALLY_SUPERSEDED` (components are candidates; extractor and envelope by CPD-0041) |
| [CPD-0041](../decisions/CPD-0041_body-selection-contamination-status-and-no-llm-stage.md) | BODY selection block by block: `article_html/0.4.0` on `extraction/3`, the pinned `body-templates/1` table, `body-quality/1`, `agency-credit/3` / `editorial-metadata/3`; no LLM stage; a frozen BODY control | `PARTIALLY_SUPERSEDED` (components are candidates; extractor and contamination status by CPD-0042) |
| [CPD-0042](../decisions/CPD-0042_body-control-evaluated-and-bounded-repairs.md) | The BODY control evaluated (operator gold apart from verified and assessed answers; 0 false deletions); `article_html/0.4.1`, `content-quality/4` on `content-features/2`, `body-quality/2` | `PARTIALLY_SUPERSEDED` (components are candidates; the preferred extractor by CPD-0043) |
| [CPD-0043](../decisions/CPD-0043_final-body-candidate-and-local-reviewer.md) | The final BODY/CORE pass: `article_html/0.4.2`, the end of development, the open questions measured; the local reviewer `body_review` and a prepared, unreviewed validation package | `PARTIALLY_SUPERSEDED` (components are candidates; §5 by CPD-0044) |
| [CPD-0044](../decisions/CPD-0044_independent-body-core-validation-design-and-gold-reviewer.md) | The independent BODY/CORE validation: development population recorded, the 120 package diagnostic only, plan and codebook (proposed), model-independent gold (`docview/1`, `gold_review`), design-based scoring, holdout separated from development; acquisition `BLOCKED` | `PARTIALLY_SUPERSEDED` (tooling; the reference procedure by CPD-0045) |
| [CPD-0045](../decisions/CPD-0045_typed-text-stock-agent-references-baea-and-source-maintenance.md) | The typed editorial stock, agent references with adjudication and BAEA, the initial expert check, codebook v2, source profiles, drift and maintenance; [architecture](TEXT_TYPES_AND_SOURCE_MAINTENANCE.md) | `ACTIVE_WITH_VALIDATION_DEBT` (implemented; plan proposed) |
| [CPD-0046](../decisions/CPD-0046_holdout-qualification-freeze-precisions-and-compact-agent-workflow.md) | The holdout qualification: decisions applied, codebook precisions, the compact agent workflow, the freeze and the acquisition | `ACTIVE_WITH_VALIDATION_DEBT` (frozen; result open) |
| [CPD-0047](../decisions/CPD-0047_crosscorpus-release-revision-3-local-take-over.md) | `crosscorpus-release/v1` draft revision 3 (typed written text) taken over locally (127 cases, 23 typed-document vectors, 30 pattern vectors reproduced); analysis amendments A1–A6; typed export; no release under it before the joint adoption | `ACTIVE_WITH_VALIDATION_DEBT` (taken locally; joint adoption pending); supersedes in part CPD-0034 (its adoption record); amends CPD-0008 |
| [CPD-0048](../decisions/CPD-0048_scientific-adoption-of-the-body-extraction-and-deferrals.md) | Scientific adoption of `article_html/0.4.2`, `body-quality/2`, `text-types/2`, `content-quality/4` for the BODY default population of the qualified outlets, with stated limits; title and subtitle as populations with stated quality, subheading and caption not; deferrals of live tickers, `co_el_nuevo_siglo`, `cr_la_nacion` (scientific holds, not acquisition holds) | `ACTIVE_WITH_VALIDATION_DEBT` (adopted scientifically; not activated for production) |
| [CPD-0049](../decisions/CPD-0049_text-normalisation-and-nlp-with-the-corapan-instrument.md) | `text-normalization/1` and the NLP stage with CO.RA.PAN's canonical instrument (`es_dep_news_trf` 3.8.0, spaCy 3.8.15, `es_core_news_lg` NER sub-layer), `press-unit-free-segmentation/v1`, typed normalised export; 0 differences against CO.RA.PAN's own annotator on shared text | `ACTIVE_WITH_VALIDATION_DEBT` (implemented, technically qualified; not activated) |
| [CPD-0050](../decisions/CPD-0050_core-access-repair-content-quality-5-and-requalification-design.md) | `content-quality/5` (access rule Q2: paid teasers rejected, unclear access UNSURE; galleries, index pages) as a candidate; the interim rule (no positive CORE where free access is not evident); the frozen requalification design on the protected reserve (not opened) | `ACTIVE_WITH_VALIDATION_DEBT` (candidate; requalification open) |
| [CPD-0051](../decisions/CPD-0051_storage-decoupling-slow-share-and-spool-on-d.md) | Storage decoupling: slow-but-usable share, throttled maintenance, the spool on D: | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0052](../decisions/CPD-0052_core-requalification-on-the-reserve-and-metadata-qualification.md) | CORE requalification on the reserve (precision, CORE-only agent reference) and the metadata qualification (M1-M3 agent references); joint expert review package; paywall diagnosis | `ACTIVE_WITH_VALIDATION_DEBT` (expert check, seal and scoring open) |
| [CPD-0053](../decisions/CPD-0053_regular-scientific-processing-scope-inactive.md) | Regular scientific processing: versioned scope, ledger, refusals; INACTIVE | `ACTIVE_WITH_VALIDATION_DEBT` (not activated) |
| [CPD-0054](../decisions/CPD-0054_live-access-check-and-content-quality-6-candidate.md) | The authorised live access check of five outlets; `content-quality/6` development candidate | `ACTIVE_WITH_VALIDATION_DEBT` (candidate only) |
| [CPD-0055](../decisions/CPD-0055_autonomous-reference-control-and-qualification-outcomes.md) | Autonomous reference control; what CORE and the metadata components are qualified for | `ACTIVE_WITH_VALIDATION_DEBT` (adoption of `content-quality/5` open) |
| [CPD-0056](../decisions/CPD-0056_quarter-scoped-collection-and-dynamic-intake.md) | Collection of the current calendar quarter only; the dynamic intake `intake-controller/4` | `ACTIVE_WITH_VALIDATION_DEBT` (run once; four defects open) |
| [CPD-0057](../decisions/CPD-0057_adoption-of-content-quality-5-free-reading-quotas-publication-date-and-processing-2.md) | `content-quality/5` adopted; free reading quotas; publication date and quarter; `scientific-processing/2` | `ACTIVE_WITH_VALIDATION_DEBT` (processing `ACTIVE` since 2026-12-09) |
| [CPD-0058](../decisions/CPD-0058_reservation-content-quality-6-test-and-metadata-repairs.md) | Reserved documents; the `/6` test; `section-map/2`; second metadata control | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0059](../decisions/CPD-0059_adaptive-quarterly-intake-and-parallel-processing.md) | Adaptive quarterly intake `intake-controller/5` (target words per country; limits over any 24 h) and `exchange/v1` for processing in parallel | `ACTIVE_WITH_VALIDATION_DEBT` (offline only until the wave has run) |
| [CPD-0060](../decisions/CPD-0060_continuous-processing-of-closed-runs-stock-and-typed-projection-2.md) | Processing closed runs during acquisition (`scientific-processing/3`); the scientific stock; `typed-projection/2`; the `/6` outcome | `ACTIVE_WITH_VALIDATION_DEBT` (`/6` not qualified; production proof pending) |
| [CPD-0062](../decisions/CPD-0062_csd-contract-4-0-joint-adoption-and-clean-baseline.md) | Joint adoption (with CO.RA.PAN D211) of CSD contract text 4.0, reader rules R4.x integrated, clean baseline; nothing activated | `ACTIVE_WITH_VALIDATION_DEBT` (pin `ADOPTED`) |
| [CPD-0063](../decisions/CPD-0063_csd-metadata-and-reuse-accepted-with-limitation.md) | CSD layers `metadata` and `reuse` `ACCEPTED_WITH_LIMITATION` (operator), applied by a declared restatement (`restate-status`, rows byte-identical); decoupled from the ledger's `PROVISIONAL` label | `ACTIVE_WITH_VALIDATION_DEBT` (limitations unchanged) |
| [CPD-0064](../decisions/CPD-0064_operator-decisions-on-the-fourteen-new-sources-and-source-profiles.md) | Operator decisions on the 14 newly registered sources (registration confirmed, no admission or independence claim) and on source profiles (regional dailies flagged, Chiapas Paralelo conditional, exile-Cuban press and weeklies distinguishable) | `ACTIVE` |
| [CPD-0067](../decisions/CPD-0067_access-detection-consolidation-no-core-version-adopted.md) | Access-detection consolidation: no live observation, no CORE version adopted, development signals in no ruleset (`page_signals`), extractor pins and Session D consistency documented, qualification import blocked on the authorisation form | `ACTIVE_WITH_VALIDATION_DEBT` (nothing adopted) |
| [CPD-0069](../decisions/CPD-0069_csd-contract-activation-recorded-retrospectively.md) | Retrospective record: CSD contract text 4.0 activated at CO.PRE.PAN since 2026-12-17 (operator addenda; release `coprepan-csd-2026-12-17.001`); pin `activated: true`; validation debts stay listed | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0070](../decisions/CPD-0070_csd-preservation-what-a-preserved-copy-is.md) | CSD preservation: file fixity and required states make a preserved copy; historical states listed as not verified; resumable, no re-transfer of the same content | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0071](../decisions/CPD-0071_csd-contract-text-4-1-null-types-and-structural-columns.md) | CSD contract text 4.1: `null` column types and structural columns; no release, digest or verdict changes | `ACTIVE` |
| [CPD-0072](../decisions/CPD-0072_fixity-rotation-by-due-date.md) | Preservation backup: the fixity rotation follows the due dates of the cycle, no fixed number per run | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0073](../decisions/CPD-0073_content-quality-9-and-article-html-0-4-4-adopted.md) | `content-quality/9` and, for El Espectador, `article_html/0.4.4` adopted; named documents reprocessed | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0074](../decisions/CPD-0074_csd-contract-text-4-2-holding-key.md) | CSD contract text 4.2: the manifest key `holding`; press releases state `PRESS` | `ACTIVE` |
| [CPD-0075](../decisions/CPD-0075_no-publisher-contact-accept-access-gaps-diversify.md) | Publishers are never contacted; access gaps accepted and offset by other media; diversification priority | `ACTIVE` |
| [CPD-0076](../decisions/CPD-0076_population-decisions-and-content-quality-10.md) | Population decisions, codebook/4, `content-quality/11` adopted; named documents reprocessed | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0077](../decisions/CPD-0077_incremental-closing-check-and-weekly-complete-integrity-check.md) | Closing check of an intake: the record in full, packs and layers by what is new or affected; weekly complete check on its own; no gate | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0078](../decisions/CPD-0078_backup-of-the-workstation-only-state.md) | Backup of the workstation-only runtime state to the second disk and the share; layers included because their full recovery is not proven | `ACTIVE` |
| [CPD-0079](../decisions/CPD-0079_csd-backup-incremental-verification-and-state-plan-dependencies.md) | CSD backup copy verified incrementally and resumably, unchanged states carried up to 30 days; working-state plan keeps every dependency and fails closed (`csd/backup_verify.py`, `csd/lifecycle.py`; description: [storage index §24](../storage/INDEX.md)) | `ACTIVE_WITH_VALIDATION_DEBT` (no production run) |
| [CPD-0080](../decisions/CPD-0080_source-population-and-admission.md) | Source population: exile, state, business, university, weekly, investigative and regional media admitted with recorded properties; news agencies not for now; no minimum volumes or ceilings; outlet-profile side table in [OUTLET_PROFILE_INTERFACE](../corpus_supply/OUTLET_PROFILE_INTERFACE.md) | `ACTIVE` |
| [CPD-0081](../decisions/CPD-0081_content-quality-12-and-own-editorial-material-gate.md) | `content-quality/12` for El Observador (adopted, human check owed) and the own-editorial-material gate; [result](../intake/validation/CQ12_RESULT_2026-12-27.md) | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0082](../decisions/CPD-0082_no-follow-up-wave-after-in10-year-end-gap.md) | No follow-up wave after `in10`; the year-end collection gap is accepted | `ACTIVE` |
| [CPD-0083](../decisions/CPD-0083_csd-backup-rotation-suspended.md) | Automatic removal of older CSD backup copies suspended; [retention proposal](../storage/DECISION_PAPER_CSD_BACKUP_RETENTION_2026-12-28.md) open | `ACTIVE` |
| [CPD-0087](../decisions/CPD-0087_csd-backup-retention-daily-and-weekly.md) | CSD backup retention: 14 daily and 8 weekly verified copies, never the last copy of a file or state; effective after merge, real run and dry run | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0084](../decisions/CPD-0084_release-gate-fails-on-pin-skips-and-record-paths.md) | Release gate fails on pin skips; record files do not stop an intake; verdicts only by registered reviewers | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0085](../decisions/CPD-0085_closing-stock-of-the-previous-quarter.md) | Closing stock of the previous quarter beside the history (`scientific_stock.write_closing`) | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0086](../decisions/CPD-0086_test-scope-by-recorded-inputs.md) | Test scope by recorded inputs (`scripts/gate_v1.py`, `config/gate_policy_v1.json`) | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0088](../decisions/CPD-0088_utc-marked-publication-times.md) | A publication time marked as UTC is converted to the outlet's zone (`quarter.parse_date_statement`) | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0089](../decisions/CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md) | One lasting CSD copy per medium, supplemented; one working state a day (`csd/lasting.py`, `csd/idle.py`) | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0090](../decisions/CPD-0090_quarter-release-of-the-collection.md) | A release of the collection for one quarter; each window keeps its own record inside it (`quarter_release`) | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0091](../decisions/CPD-0091_article-html-0-4-5-page-furniture-candidate.md) | Page furniture out of the BODY: candidate `article_html/0.4.5` (`extraction_widgets`); adoption open | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0092](../decisions/CPD-0092_quota-steering-by-sampling-and-a-ceiling-per-country.md) | Quota steering: a plan's `quota` block samples before fetching (`quota`), target 2.5 M and ceiling 3 M words per country from 2027-Q1, exact cut in `quarter_selection` (not yet in a release) | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0093](../decisions/CPD-0093_unattended-collection-windows.md) | Unattended operation: schedule, collection set, the scheduler's tick, safety rules, status file (`intake_schedule`, `scripts/intake_scheduler.py`) | `ACTIVE_WITH_VALIDATION_DEBT` |
| [CPD-0068](../decisions/CPD-0068_local-first-operation-against-share-outages.md) | Local-first operation against share outages: dual-copy bounds, start without the share (`DEFERRED_LOCAL`), disarm at acquisition end, one ledger-writer lock, worker spool release and `ensure`, local units (`LOCAL_VERIFIED`) processed but never exported before `RAW_PRESERVED`; storage index §23 | `ACTIVE_WITH_VALIDATION_DEBT` (merge after in9b) |
| [CPD-0066](../decisions/CPD-0066_source-requalification-of-co-el-nuevo-siglo-and-cr-la-nacion.md) | Requalification of `co_el_nuevo_siglo` and `cr_la_nacion`: candidates `article_html/0.4.3` and `content-quality/7`, the two holds stay, the qualification-article import proposal | `ACTIVE_WITH_VALIDATION_DEBT` (nothing adopted) |
| [CPD-0065](../decisions/CPD-0065_asynchronous-preservation-worker-and-finalizer-reads.md) | Preservation worker with receipts (`src/coprepan/preservation_worker.py`, `scripts/preservation_worker.py`), `intake-controller/6` without share transfer when handing over, bounded finalizer reads; design `docs/intake/preservation_async_design_2026-12-19.md`; offline only, not activated | `ACTIVE_WITH_VALIDATION_DEBT` (offline only until the production proof) |
| [CPD-0061](../decisions/CPD-0061_csd-contract-3-3-and-stack-local-take-over.md) | Local take-over and joint adoption (with CO.RA.PAN D209) of CSD contract text 3.3 and the CSD stack pins (PyArrow 26.0.1, DuckDB 2.0.1); nothing activated | `ACTIVE_WITH_VALIDATION_DEBT` (adopted jointly with CO.RA.PAN D209, pin `ADOPTED`; not activated; no operator decision on productive use) |

## 3. Component specifications — active

The component indexes of §0. Each is authoritative for its own area, under the core documents and
the decisions above.

Machine-checked contracts:

| Contract | Code | Test |
|---|---|---|
| Lexical naming rules | `src/coprepan/naming.py` | `tests/test_naming.py` |
| Stage list and status vocabulary; `docs/STATUS.md` assertions | `src/coprepan/stages.py` | `tests/test_repository_contract.py` |
| No absolute path in tracked logic/config; decision registry consistency; fixture size; suite membership | — | `tests/test_repository_contract.py` |
| No network and no storage root in tests | `tests/conftest.py` | `tests/test_test_guards.py` |
| Logical storage targets and fail-closed root resolution | `config/storage_targets.yml`, `src/coprepan/storage_roots.py` | `tests/test_repository_contract.py`, `tests/test_storage_roots.py` |
| Id serialisation and canonical URL key (CPD-0003) | `src/coprepan/identity.py`, `src/coprepan/canonical.py` | `tests/test_identity.py` |
| Outlet registry schema `coprepan-outlet-registry/v1`; legacy import | `config/outlet_registry.json`, `src/coprepan/registry.py`, `src/coprepan/legacy_registry_import.py`, `config/legacy_country_codes.json` | `tests/test_registry.py` |
| State machine and ledger (ledger before state) | `src/coprepan/ledger.py` | `tests/test_ledger.py` |
| Promotion semantics, no deletion path, outage spool | `src/coprepan/preservation.py`, `src/coprepan/outage_spool.py` | `tests/test_preservation.py` |
| Write-once layer store (fingerprint, artifact id) | `src/coprepan/layer_store.py` | `tests/test_layer_store.py` |
| Acquisition run and fetch record (CPD-0005 §2–§3) | `src/coprepan/acquisition.py` | `tests/test_acquisition_pack.py` |
| Sealed WARC pack with derived, bound index | `src/coprepan/pack.py` | `tests/test_acquisition_pack.py` |
| Document identity tables and relations (CPD-0005 §4) | `src/coprepan/document_identity.py`, `src/coprepan/jsonl.py` | `tests/test_core_pipeline.py` |
| Extraction record; baseline extractor (CPD-0005 §5) | `src/coprepan/extraction.py` | `tests/test_extraction.py` |
| Stage order and gates of the core section; replay | `src/coprepan/core_pipeline.py` | `tests/test_core_pipeline.py` |
| No deletion call outside the named places (nine modules, each its own temporary, probe, staging or torn-tail file, or its own superseded export file), over every module of `src/` | — | `tests/test_preservation.py` |
| The export for the Panhispanic Media Corpus Observatory: status file and CSD compositions, read-only on every source, no access to the PRESERVATION share: [`OBSERVATORY_EXPORT_CONTRACT.md`](OBSERVATORY_EXPORT_CONTRACT.md); **implemented, its scheduled task is not registered** | `src/coprepan/observatory_export.py`, `scripts/observatory_export.py`, `config/observatory/qualification.json` (curated figures with their sources) | `tests/test_observatory_export.py`, `tests/test_observatory_export_csd.py` (the latter skipped without pyarrow/duckdb) |
| Discovery: parsers, events, candidates, budgets (CPD-0006 §2) | `src/coprepan/discovery.py` | `tests/test_discovery.py` |
| Policy gate: nothing allowed by default; the tracked canary policy is decided and denies everything until armed; a binding `Crawl-delay` | `src/coprepan/policy.py`, `config/acquisition_policy.json` | `tests/test_policy.py`, `tests/test_fetcher.py` |
| Every registered outlet has a registration record and agrees with it | `config/outlet_registry.json`, `config/registry_review/*_registration_*.json` | `tests/test_registry.py` |
| Robots evidence (RFC 9309 parser) | `src/coprepan/robots.py` | `tests/test_policy.py` |
| Crawler identity: no default, placeholders refused | `src/coprepan/crawler_identity.py`, `config/crawler_identity.json` | `tests/test_policy.py` |
| HTTP transport: limits, redirects, retries, policy before transport | `src/coprepan/fetcher.py` | `tests/test_fetcher.py` |
| HTTP acquisition run and request log; the complete offline canary | `src/coprepan/http_acquisition.py` | `tests/test_offline_e2e.py` |
| Pack interoperability with an independent reader (warcio 1.7.5) | `src/coprepan/pack.py` | `tests/test_warc_interoperability.py` |
| Preservation-target readiness; capacity model; baseline manifest (`PRE_FREEZE` as committed) | `src/coprepan/preservation_target.py`, `capacity.py`, `freeze.py` | `tests/test_readiness.py` |
| Registry review package equals what the generator produces from the tracked registry | `src/coprepan/registry_review.py`, `config/registry_review/outlet_review_package.json`, `docs/corpus_supply/REGISTRY_REVIEW_PACKAGE.md` | `tests/test_readiness.py` |
| Tests reach at most a literal loopback address | `tests/conftest.py` | `tests/test_test_guards.py` |
| Tracked registry proposal agrees with its review report | `config/outlet_registry.json`, `config/registry_review/` | `tests/test_registry.py` |
| Legacy freeze manifest: builder, verifier; the tracked manifest is self-consistent | `src/coprepan/legacy_freeze.py`, `docs/legacy/freeze/coprepan-legacy-2026-06/` | `tests/test_legacy_freeze.py` |
| Candidate qualification; candidate lifecycle and fetch plan; the tracked schedule policy plans nothing | `src/coprepan/candidate_filter.py`, `src/coprepan/schedule.py`, `config/candidate_rules.json`, `config/schedule_policy.json` | `tests/test_schedule.py` |
| Channel health as a derived report | `src/coprepan/channel_health.py` | `tests/test_schedule.py` |
| Conditional requests, permanent redirects, robots sitemaps, re-fetching end to end | `src/coprepan/fetcher.py`, `src/coprepan/http_acquisition.py` | `tests/test_refetch_e2e.py` |
| Technical admission labels; extractor lifecycle; evaluation harness and review package | `src/coprepan/admission.py`, `src/coprepan/extraction.py`, `src/coprepan/extraction_eval.py` | `tests/test_admission_eval.py` |
| Wrappers of the classical extractor candidates (CPD-0018): pins equal the extra, refusal without the pinned tool; with the tools: record shape, determinism, blinding | `src/coprepan/extractor_candidates.py`, `scripts/phase3_review_package.py` | `tests/test_extractor_candidates.py` (tool tests skipped outside the `phase3` environment) |
| Canary planner and fail-closed preflight (`NOT_READY` as committed) | `src/coprepan/canary.py` | `tests/test_canary.py` |
| One writer per workspace; diagnosis and repair after an interruption | `src/coprepan/exclusive.py`, `src/coprepan/recovery.py` | `tests/test_crash_recovery.py` (real process kills) |
| Concurrent writers: no lost record, no double binding, no two layer answers | `src/coprepan/jsonl.py`, `ledger.py`, `preservation.py`, `layer_store.py` | `tests/test_concurrency.py` (real processes) |
| Chained primary evidence (request log, discovery inputs and events, qualifications, labels); heads at run close; candidates and identity tables derived and rebuildable | `src/coprepan/jsonl.py`, `evidence.py`, `identity_rebuild.py`, `recovery.py` | `tests/test_evidence_integrity.py` |
| No false success: preserved, sealed, promoted, version, 304 and replay refuse when what they claim is broken | `src/coprepan/core_pipeline.py`, `recovery.py` | `tests/test_integrity_invariants.py` |
| Cross-corpus analysis contract: schemas, value states, denominator, manifest, compatibility view; conformance of a press and a radio fixture; invalid bundles refused | `src/coprepan/analysis_contract.py`, `src/coprepan/analysis_export.py` | `tests/test_analysis_contract.py` |
| Joint release contract `crosscorpus-release/v1`: the copy is the pinned bundle; a drifted copy is refused; the bundle's digests, all vector cases and (revision 2) all pattern vectors reproduced by this repository's own checks | `contracts/crosscorpus-release-v1/`, `config/crosscorpus/contract_pins.json`, `src/coprepan/release_contract.py` | `tests/test_release_contract.py` |
| Native export object `coprepan-export/v1`; export → release member → manifest → freeze → package → study population; no corpus export without an adopted extractor | `src/coprepan/release_export.py` | `tests/test_release_export.py` |
| Storage roles stay apart (no shared or nested root, a backup never on the primary's volume), nothing falls back, a preservation root can be switched without a new identity | `src/coprepan/storage_roots.py`, `config/storage_targets.yml`, `.env.example` | `tests/test_storage_architecture.py`, `tests/test_storage_roots.py` |
| Crawler identity is the decided one; the public crawler page in the repository says what the identity says | `config/crawler_identity.json`, `web/coprepan/` | `tests/test_policy.py` |
| The canary driver: stages, real-request budgets, refusals, outage and interruption, receipt; end-of-canary verification and O-4 measurement | `src/coprepan/canary_driver.py`, `src/coprepan/canary_evidence.py`, [`docs/canary/RUNBOOK.md`](../canary/RUNBOOK.md) | `tests/test_canary_driver.py`, `tests/test_canary_evidence.py` |
| The findings of the first canary, each as a regression: coded robots file, the Sucuri challenge and the hold, foreign candidates, hop-wise budgets and index expansion, DOCTYPE in CDATA, the disabled 404 channel, candidate-budget coverage (CPD-0019) | `src/coprepan/robots.py`, `access_control.py`, `discovery.py`, `discovery_coverage.py`, `http_acquisition.py`, `canary_driver.py` | `tests/test_canary_findings.py` |
| The source-discovery inventory is the join of its evidence files; the registration proposal of the extended canary applies to a copy and gives a canary the driver can pin | `config/source_discovery/`, `config/registry_review/extended_canary_proposal_2026-10-09.json`, `scripts/build_source_discovery_inventory.py`, `scripts/apply_registration_proposal.py` | `tests/test_source_discovery.py` |
| Feed families, the newest-first candidate budget, paginated and dated HTML listings, incremental index reading, a listing outlet end to end — on synthetic documents (CPD-0020) | `src/coprepan/discovery.py`, `candidate_filter.py`, `http_acquisition.py`, `canary_driver.py` | `tests/test_source_structures.py` |
| The operator's workflow run against a real temporary git repository with a bare remote, a failure injected at every step: after any outcome the switch is off in the file, HEAD and remote, or the tool says so and exits 2 (CPD-0021) | `scripts/canary_operator.py` | `tests/test_canary_operator.py` |
| The qualification overview is the join of its inputs; an outlet new to the registry enters only by an applied proposal and never by collision; the operator's workflow accepts a confirmation from a terminal only | `config/source_discovery/source_qualification_overview_*.json`, `config/registry_review/wave_c_proposal_2026-10-09.json`, `scripts/consolidate_source_discovery.py`, `scripts/apply_registration_proposal.py`, `scripts/canary_operator.py` | `tests/test_source_expansion.py` |
| No heredoc or here-string in a shell command (AGENTS §5), enforced by a hook | `scripts/hooks/block_heredocs.py`, `.claude/settings.json` | `tests/test_block_heredocs_hook.py` |
| The research-TDM layer of the policy gate; access controls as observed evidence | `src/coprepan/policy.py`, `src/coprepan/access_control.py`, `src/coprepan/fetcher.py` | `tests/test_research_tdm_policy.py` |
| Joint storage contract `crosscorpus-storage/v1`: the copy is the pinned bundle; the decision functions against the shared reference cases (CPD-0015, CPD-0031) | `contracts/crosscorpus-storage-v1/`, `config/crosscorpus/contract_pins.json`, `src/coprepan/storage_contract.py` | `tests/test_storage_contract.py` |
| The pre-copy of the PRESERVATION primary and the identity check of the PRESERVATION root (T1/T2; CPD-0030) | `src/coprepan/preservation_migration.py`, `src/coprepan/storage_roots.py` | `tests/test_preservation_migration.py` |
| The BACKUP of the PRESERVATION primary: produced from the primary, write-once, verified, restorable, on another volume (CPD-0030 Phase D, CPD-0032 for LEGACY) | `src/coprepan/primary_backup.py`, `scripts/preservation_backup.py` | `tests/test_primary_backup.py` |
| Delegated operator authorisation: the record, its check, the operator tool's delegated mode (CPD-0023) | `src/coprepan/delegation.py`, `scripts/canary_operator.py` | `tests/test_delegated_operator.py` |
| Source inventory after qualification, intake readiness, access-restriction review are what their builder gives from the tracked evidence (CPD-0025, CPD-0026) | `config/source_discovery/`, `config/intake/` | `tests/test_source_qualification.py` |
| The bounded intake: controller, budgets, deadline, restart, finalizer; the operator tool and its disarming (CPD-0029) | `src/coprepan/intake.py`, `src/coprepan/intake_report.py`, `scripts/intake_operator.py` | `tests/test_intake.py`, `tests/test_intake_operator.py` |
| Unattended operation (CPD-0093): slots and their states, the window written under the quarter release, the start called unchanged, disarming only of its own arming | `src/coprepan/intake_schedule.py`, `scripts/intake_scheduler.py`, `config/intake/schedules/`, `config/intake/collection/` | `tests/test_intake_scheduler.py` |
| The closing check of an intake and the weekly complete check of the workspace (CPD-0077); nothing verified between two checks; neither is a gate | `src/coprepan/integrity.py`, `src/coprepan/recovery.py` (scope), `scripts/integrity_check.py`, `scripts/install_integrity_task.ps1` (written, not run) | `tests/test_integrity_check.py` |
| The backup of the workstation-only runtime state (CPD-0078): incremental, resumable, restorable, share rules kept, nothing deleted | `src/coprepan/state_backup.py`, `scripts/state_backup.py`, `scripts/install_state_backup_task.ps1` | `tests/test_state_backup.py` |
| Page signals of the access/CORE studies (reaches-stated-end, betting density, truncated tail, brand disclosure, la diaria "libre", El Mundo premium class); **in no ruleset, none qualified** (CPD-0067) | `src/coprepan/page_signals.py`, `docs/intake/quality/access_consolidation_2026-12-19/` | `tests/test_page_signals.py` |
| Source requalification candidates (`article_html/0.4.3`, `body-templates/2`, `content-quality/7`), their independent test, and the qualification-article import builder; **candidates and proposal, nothing adopted or activated** (CPD-0066) | `src/coprepan/extraction_body.py`, `config/extraction/body-templates_2.json`, `src/coprepan/content_quality_7.py`, `src/coprepan/qualification_import.py`, `scripts/source_requalification.py`, `scripts/qualification_import.py`, `docs/intake/validation/source_requalification_2026-12-19/`, `docs/intake/qualification_import_design_2026-12-19.md` | `tests/test_body_components.py`, `tests/test_content_quality_7.py`, `tests/test_qualification_import.py` |
| Access-loss candidates (`content-quality/8` on `access-features/2`, `article_html/0.4.4`) and the study they answer; **candidates, no decision, no independent test, nothing adopted or activated** | `src/coprepan/content_quality_8.py`, `src/coprepan/extraction_gate.py`, `docs/intake/quality/access_losses_2026-12-25.md` | `tests/test_content_quality_8.py`, `tests/test_extraction_gate.py` |
| The human check of the rules changed on 2026-12-25/26 (`content-quality/9`–`/11`, `article_html/0.4.4`): stratified sample by rule and outlet, blind, one reviewer; design-weighted scoring that reports nothing while an answer is missing; **prepared, not reviewed; no result** ([guide](../intake/validation/README.md) §5) | `src/coprepan/rules_check.py`, `scripts/rules_check.py`, `src/coprepan/body_review.py`, `docs/intake/validation/RULES_CHECK_2026-12-27/` | `tests/test_rules_check.py`, `tests/test_body_review.py` |
| The preservation worker and the controller's hand-over (receipts, apply, derive), the finalizer's bounded reads; **offline, not activated** (CPD-0065) | `src/coprepan/preservation_worker.py`, `scripts/preservation_worker.py` (with `readiness`), `scripts/preservation_worker_supervisor.py`, `scripts/install_preservation_worker_task.ps1` (written, not run), `scripts/measure_async_gain.py`, `src/coprepan/intake.py` (`intake-controller/6`), `scripts/simulate_preservation_modes.py`, the controller's receipt throughput (ledger view, derivation session; **offline, not merged**: `docs/intake/receipt_throughput_2026-12-19.md`, `scripts/measure_receipt_throughput.py`) | `tests/test_receipt_throughput.py`, `tests/test_preservation_worker.py`, `tests/test_preservation_worker_cli.py`, `tests/test_preservation_worker_supervisor.py`, `tests/test_preservation_worker_operations.py`, `tests/test_preservation_worker_readiness.py`, `tests/test_measure_async_gain.py`, `tests/test_intake_async_preservation.py`, `tests/test_finalizer_io.py`, `tests/test_finalizer_bodyless.py`, `tests/test_simulate_preservation_modes.py` |
| Shared I/O is bounded and yields to CO.RA.PAN; no regular cycle reads the whole primary; the incremental backup reuses hash evidence only as stated (CPD-0033, storage index §21) | `config/resource_policy.json`, `src/coprepan/resource_policy.py`, `src/coprepan/preserved_index.py`, `src/coprepan/primary_backup.py`, `scripts/preservation_backup.py`, `scripts/preservation_audit.py` | `tests/test_resource_isolation.py` |

## 4. Open decisions and gates

| Register | Scope |
|---|---|
| Master plan §13 (O-1 … O-12) | operator and institutional decisions |
| `docs/STATUS.md` §5 | gates blocking production crawling |
| "Open" section of each component index | technical and scientific open points of that area |
| "Not decided here" of each decision | what a decision deliberately left open |

Nothing in these registers is a defect. They are the honest boundary of what is known.

## 5. Historical and external evidence — not normative

| Document | What it is | Standing |
|---|---|---|
| Architecture, Migration, Corpus Supply & Naming Audit, 2026-10-06 — in `corapan_playground`, `docs/agent-runs/2026-10-06_coprepan3-architecture-and-migration-audit.md` | the diagnostic run whose findings this foundation consolidates | historical evidence. Cited as "audit §n". Where it differs from a document of §1–§3, that document governs. Its measurements are of 2026-10-06 and are quoted with that date. |
| [`docs/agent-runs/`](../agent-runs/README.md) | one report per run | historical records; never specifications |
| [`docs/legacy/ARCHAEOLOGY.md`](../legacy/ARCHAEOLOGY.md) | reconstruction of the legacy system and its failure mechanisms, 2026-10-07 | historical evidence; the evidence base of CPD-0004 and CPD-0005 |
| [`config/registry_review/`](../../config/registry_review/) | review report of the legacy registry import; the generated review package | evidence of one import run and a recommendation for review; neither is a registration |
| [`config/source_discovery/`](../../config/source_discovery/), [`docs/corpus_supply/SOURCE_DISCOVERY_INVENTORY.md`](../corpus_supply/SOURCE_DISCOVERY_INVENTORY.md) | the legacy discovery audit, prediscovery research files, the replay of the first canary's answers, and the inventory that joins them (2026-10-09) | evidence and a reading aid; research entries are hypotheses; nothing in them is a registration |
| [`config/source_discovery/portfolio/`](../../config/source_discovery/portfolio/), [`config/source_discovery/research/`](../../config/source_discovery/research/), [`docs/corpus_supply/research/`](../corpus_supply/research/) | the research inventory of 2026-12-17 (transferred unchanged, pinned), its review layer, and the derived candidate inventory and qualification program (2026-12-17) | evidence and a prepared, ordered proposal; research entries are hypotheses and nothing in them is a registration, an authorization or a measurement of an outlet |
| [`docs/corpus_supply/research/external_2026-12-27/`](../corpus_supply/research/external_2026-12-27/), [`scripts/convert_deep_discovery_2026_12_27.py`](../../scripts/convert_deep_discovery_2026_12_27.py) | the delivery of 2026-12-27 (unchanged, pinned) and its deterministic conversion into the portfolio's research format; current portfolio outputs `2026-12-27.1` | third-party research is data; a proposed identifier or route is a hypothesis, never adopted as fact |
| [`docs/corpus_supply/REGISTRY_REVIEW_PACKAGE.md`](../corpus_supply/REGISTRY_REVIEW_PACKAGE.md) | the review package as a page | generated; a recommendation, not normative |
| Documentation inside the legacy repository | legacy design and run notes | historical; partly describes layouts the legacy code no longer writes |
| Documents of `corapan_playground` (storage targets, retention policy, evolution policy, corpus supply, NLP index, methodology) | the CO.RA.PAN 3.0 sources that principles here were adapted from | authoritative *for CO.RA.PAN 3.0*. Here: reference. A rule binds this repository only where a document of §1–§3 states it. |

## 6. Proposals — non-normative

A proposal document carries `STATUS: PROPOSAL / OPEN` in its header and is listed here until a decision adopts or rejects it.

| Proposal | Where | Status |
|---|---|---|
| Joint scientific dataset contract `crosscorpus-scientific-dataset/v1`: a pinned copy of the draft text 3.3 and CO.PRE.PAN's own implementation. It covers layered Parquet segments, manifest-based working states and releases, a DuckDB/R reader and BagIt/RO-Crate packages | [`contracts/crosscorpus-scientific-dataset-v1/`](../../contracts/crosscorpus-scientific-dataset-v1/CONTRACT.md), [`src/coprepan/csd/`](../../src/coprepan/csd/__init__.py), [`docs/crosscorpus/CSD_PRESS_IMPLEMENTATION_AND_INTERFACES.md`](../crosscorpus/CSD_PRESS_IMPLEMENTATION_AND_INTERFACES.md), [`docs/crosscorpus/CSD_PRESS_QUALIFICATION_2026-12-14.md`](../crosscorpus/CSD_PRESS_QUALIFICATION_2026-12-14.md) | `DRAFT`, **not adopted** in either repository, **not active**. Branch `arch/crosscorpus-dataset` only (CSD phase II, 2026-12-14/15). No decision exists. Qualified on a pinned real data state in a scratch store |

## 7. Maintaining this index

- A new authoritative document is added here in the run that creates it; a new decision is added
  to §2 and to the decision registry in the same run.
- A document appears in exactly one of §1–§3, §5, §6. When a document is superseded it moves to §5
  with a pointer to its successor; its text is kept and gets a supersession notice in its header.
- A conflict between two authoritative documents is recorded and raised, not resolved by picking
  one.
- Do not add a second authoritative document for a topic that already has one.
