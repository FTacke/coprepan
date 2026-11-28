# 2026-11-28 — CO.PRE.PAN qualification close, contract take-over and production readiness

**Status:** `PARTIAL` — the independent extraction qualification is complete and scored; the local take-over of the release
contract revision 3 is §6; what stays open needs operator decisions or a weekday share gate (§11) · `EXTERNAL_API_USAGE = NONE`

| Field | Value |
|---|---|
| Kind | reference close + independent qualification result + contract take-over + readiness assessment. **No** activation, **no** publisher request, **no** reserve access |
| Start | `main` = `origin/main` = `952a552`, clean; worktrees `qualification-close` (branch `phase3/qualification-close`) and `contract-r3` (branch `contract/text-types-r3`) |
| Brief | "CO.PRE.PAN_v3 – Qualifikationsabschluss, Vertragsadoption und Produktionsbereitschaft" (2026-11-28) and the operator's confirmation the same evening ("Ja, Referenzgate akzeptiert …") |
| Decisions | [CPD-0046](../decisions/CPD-0046_holdout-qualification-freeze-precisions-and-compact-agent-workflow.md) (the qualification), CPD-0047 (contract revision 3, §6) |
| Evidence | [`holdout_2026-11-28/`](../intake/validation/holdout_2026-11-28/): `expert_check_result.json`, `agent_reference_final_2026-11-28.json`, `qualification_result_2026-11-28.json`, `qualification_breakdown_2026-11-28.json` |

## 1. Preflight

`main` clean at `952a552`; no newer decision than CPD-0046; four foreign worktrees untouched. The practice reviewer on port 8766
(PID 17716, package `practice_2026-11-16`) was identified and stopped; the expert review's answers (`baea_events.jsonl`, 46
events) were untouched. No CO.PRE.PAN branch or session had taken the contract revision 3 (pin at revision 2). CO.RA.PAN read only
(its integration branch `contract/crosscorpus-text-types-r3-2026-11-28`, commit `ac46e2ff`).

## 2. The expert check and the reference gate

| Part | Items | Confirmed | Corrected | Material errors |
|---|---:|---:|---:|---:|
| random control (clear cases) | 20 | 19 | 1 — H056, 2 words `foreign` → `unsure` (a video index page; the operator confirmed it has no article text) | **0** |
| targeted audit (8 page-type strata) | 14 | 14 | 0 | 0 |
| exclusion audit | 10 | 9 | 1 — H008, a 2-word excluded segment is `body` | 0 |
| BAEA | 0 | — | — | — |

- **Gate (frozen, unchanged): `PASSED`** — 0 material errors among the 20 random clear cases; accepted by the operator.
- **Classes:** no material reference error; two minor deviations (2 words each); no scientific precision arose; no candidate
  error belongs here.
- **Completeness and consistency:** all 44 items answered, none left open. One item (H107-x040) was answered three times, the
  last answer counts (the frozen rule). Every confirmed case check carries the "outside checked" confirmation (33 of 33).
- **Operator effort, as measured:** the 46 answers fall between 20:11:54 and 20:19:11 (**7.3 minutes**). Median gap between
  answers: 11 s per random case check, 5 s per targeted check, 3 s per exclusion audit. The time before the first answer is not
  recorded. The scenario had assumed 1.5–2 h. The gate is formally met and accepted. How deeply the outside of each article
  region was read cannot be shown from the record, and the 14 % bound (one-sided 95 %, 0 of 20) assumes each case was checked in
  full.
- **Final reference** ([`agent_reference_final_2026-11-28.json`](../intake/validation/holdout_2026-11-28/agent_reference_final_2026-11-28.json),
  sha256 `69b1fa97…f7a`): the checked reference plus the operator's two corrections, applied by `agent_reference.finalize`.
  Each changed segment has basis `expert_corrected` and a line naming the item, the event, the old and the new label. The checked
  reference stays byte-identical beside it. Committed (`5aa7eee`) **before** any prediction.

## 3. The independent qualification (156 primary cases, 78 outlets, frozen design)

Predictions of the three frozen systems were made after the final reference was committed. Extractors, `predict_page`,
`gold_score` and `survey_stats` are byte-identical to the freeze record. Since the freeze only additive tooling changed (the
expert-check draw, `finalize`, the `--reference` route of `predict`/`score`). The protected reserve was not touched. Estimates
are design-based with outlets as strata (78 strata, 156 units, df 78).

**BODY, the default population — primary estimand: each outlet equal weight** (document-weighted within 0.2 points throughout)

| Measure | Candidate `0.4.2` + `cq/4` | Baseline `0.3.0` + `cq/3` | Difference (paired) |
|---|---|---|---|
| word recall | **97.2 %** [94.7, 99.8] | 94.8 % [90.5, 99.2] | +2.4 pts [−0.7, +5.5] |
| word precision | **97.0 %** [95.8, 98.2] | 95.4 % [94.1, 96.7] | — |
| contamination share of the output | 3.0 % | 4.6 % | **−1.6 pts [−2.2, −1.0]** |
| foreign material in the output | 1.5 % [0.9, 2.1] | 3.0 % [2.2, 3.9] | — |
| other text types mixed into BODY | 1.5 % [0.5, 2.6] | 1.6 % [0.5, 2.6] | — |
| cases with a missed span (≥ 1 run) | 7.9 % [4.4, 13.5] (11 of 140) | 9.3 % | — |
| cases with any contamination | 40.4 % [33.0, 48.2] | 62.8 % [55.0, 70.0] | — |

- **Paired by case:** candidate better in 60 cases, worse in 1, identical in 95. The one loss is H149 (`cu_trabajadores`): 242 of
  850 BODY words missed; the predecessor 0.4.1 misses them too, so this is no new defect of 0.4.2.
- **Predecessor 0.4.1:** identical to 0.4.2 except recall 97.0 %. The 0.4.2 repair does not regress on the holdout.

**Optional text types (candidate; the baseline is the same within one point — the typed stock does not depend on the BODY
extractor)**

| Type | Cases with reference words | Recall | Precision |
|---|---:|---|---|
| title | 149 | 86.2 % [84.0, 88.5] | 88.1 % [85.9, 90.2] |
| subtitle | 105 | 84.2 % [81.3, 87.0] | 92.3 % [88.4, 96.2] |
| subheading | 73 | **31.9 %** [8.2, 55.6] | 79.7 % [67.4, 92.0] |
| caption | 87 | **50.2 %** [42.7, 57.7] | 79.9 % [72.5, 87.3] |

**CORE eligibility** (paywall rule Q2 applied as decided: 10 cases have reference CORE `unsure` — publisher markup alone was not
taken as proof of a restriction — and stay outside the CORE error rates, never reclassified)

| Measure | Candidate | Baseline |
|---|---|---|
| false accepts among accepted | 6.3 % [3.2, 11.9] (8 of 127) | identical |
| false rejects among reference `yes` | 0.0 % [0.0, 3.1] (0 of 119) | identical |

The 8 false accepts: 5 public teasers or truncated paid articles (`cr_la_nacion` ×2, `es_abc`, `ar_el_tribuno`,
`uy_el_observador`), 1 press release, 1 service list, 1 gallery. This is a **candidate error class** (the CORE gate has no
paywall-teaser signal). It is recorded and **not** repaired on the holdout.

**By page type** (descriptive; either annotator's types): news reports (105) R 99.2 % / P 98.4 %; opinion (18) 98.3 / 96.0;
agency (18) 100 / 96.7; feature (16) 97.4 / 94.0; interview (8) 98.8 / 98.5; recipes (5) 96.9 / 92.5. Weak: **live tickers**
(4) R 59.6 %; **sports with tables** (1) R 60.3 %; galleries (7) P 78.3 %; paywall teasers (8) R 77.0 %.

**By outlet** (two cases each, descriptive): SOFT WARNING (both cases fail) for 6 outlets. In 4 of them (`ar_perfil`,
`hn_el_heraldo`, `pa_metro_libre`, `pr_metro_puerto_rico`) the reference has no BODY (index or video pages) and the extractor
still emits a few words (3–76), which only matters if CORE accepted them. Two are real extraction problems: **`co_el_nuevo_siglo`**
(R 69.6 %, P 63.5 %; the baseline is worse) and **`cr_la_nacion`** (P 84.2 %, 2 of the CORE false accepts).

**A further limit:** 3,425 words that the reference marks `unsure` were included by the candidate. They count neither for nor
against it (about 4 % of the output).

## 4. Scientific assessment (qualification result ≠ adoption)

**Result of the independent qualification (V1, on the 78 qualified outlets with documents; no claim for new newspapers, V5
deferred):**

1. **BODY (default population): qualified.** High recall and precision, significantly less foreign material than the baseline
   at no measurable loss of recall, one paired loss in 156. Precision of the estimate: ±2.6 points (recall), ±1.2 (precision).
2. **Title and subtitle: usable as optional populations with stated quality** (recall about 85 %, precision 88–92 %): studies on
   them must report it.
3. **Subheading and caption: not qualified as populations** (recall 32 % and 50 %). They stay in the typed stock as units, but
   no study should treat them as complete.
4. **CORE: false rejects are not observed; false accepts are 6.3 %, mostly paid teasers.** Qualified for exclusion decisions;
   for inclusion it is qualified only with the known paywall bias.

**Recommendation for later adoption (the operator's decision):** adopt `article_html/0.4.2` + `content-quality/4` +
`body-quality/2` for the BODY default population. Targeted deferrals instead of a block:

- live-ticker pages;
- the outlets `co_el_nuevo_siglo` (extraction) and `cr_la_nacion` (paywall teasers accepted).

The CORE paywall bias should then be repaired on **development** data, either a teaser/`isAccessibleForFree: false` signal or
an interim rule treating such markup as CORE `unsure`. That repair needs a new independent check: a new holdout acquisition, or
the reserve with the operator's approval. Subheading and caption detection is a development item, not a blocker for BODY.

## 5. Repairs

Done in scope:

- the final-reference step (`finalize`) and `predict`/`score --reference`, with tests;
- the descriptive breakdown script (`scripts/study_holdout_qualification.py`);
- the practice reviewer stopped.

No candidate repair: none is allowed on the holdout.

## 6. Cross-corpus contract take-over (revision 3) — CO.PRE.PAN's step 2 done; joint adoption pending

[CPD-0047](../decisions/CPD-0047_crosscorpus-release-revision-3-local-take-over.md), commit `a5fdd68`. It was implemented by a
subagent of this session in its own worktree and checked independently by this session.

**Bundle:**
- `contracts/crosscorpus-release-v1/` (80 files) taken from CO.RA.PAN `ac46e2ff`, the branch
  `contract/crosscorpus-text-types-r3-2026-11-28`.
- Every file is blob-identical (re-checked here with `git hash-object` against CO.RA.PAN's blobs).
- Tree digest **`683f08f2e4894902e476f4bd7b79f6c721c7dc0e36aea2a0e60d14102d6ee667`**, recomputed by CO.PRE.PAN's own function.

**Conformance:**
- 127 of 127 cases, 23 of 23 typed-document vectors, 30 of 30 pattern vectors, every digest.
- The handoff's reference denominators (93, 15, 6, 101, 36; joint 6 beside 40).
- Revision 2's fixtures and case digests are asserted unchanged.

**Implementation in CO.PRE.PAN, independent of CO.RA.PAN's code:**
- `release_contract` covers the text-type table, the §8.1.4 denominator matrix (v1/v2), text populations and `typed_document`.
- `analysis_contract` implements A6.
- `analysis_export` takes typed units from `text-types/2`; a caption uses its span, without the credit.
- `text_type_tokens` are **parser word tokens**, kept apart from the internal letter-word count and tested apart.
- `release_export` refuses a typed release of real material until the pin is `ADOPTED`.
- `docs/crosscorpus/ANALYSIS_CONTRACT.md` has A1–A6 applied.

**Pin and safeguards:**
- Pin moved to revision 3 in the same commit, status `DRAFT`; revision 2 is kept under `previous_revisions`.
- The holdout-frozen files are untouched (checked).

**Report-back points**, recorded in CPD-0047 and not blocking:
- 5 readings of what the text leaves open, among them a text type listed twice: `TEXT_TYPE_INCONSISTENT` in a manifest,
  `SCHEMA_VIOLATION` in a study.

**Next, not in this repository:**
- CO.RA.PAN observes this pin, merges its integration branch into its `main` with its release gate green, and records its
  adoption.
- Only then are both pins `ADOPTED`.
- Until then no release of either corpus may be built under revision 3.

## 7. Preservation and backup

- **Pending on C: (single copy):** 190 packs `PRESERVATION_PENDING`.
  - 110 from the weekend qualification of 14/15 November (DOA-2026-11-14-2, -15-1), never promoted.
  - 80 from the holdout (DOA-2026-11-28-2).
  - Not deleted; holdout references, review answers and the reserve ids lie in the package (outside git) and, without publisher
    text, in git.
- **Promotion not allowed now:** gate `SCHEDULED_PAUSE` (Saturday). The next calendar slot is Monday 30 November, 08:00
  Berlin.
- **Primary backup:** last verified run **2026-11-13**. Every weekday attempt since 16 November (10 attempts) was
  `DEFERRED_RESOURCE_PRIORITY` because CO.RA.PAN's advisory reports the share as `SHARE_SLOW`.
- **The same rule holds the deferred promotion** (`maintenance_hold`). If the advisory stays `SHARE_SLOW`, Monday's slot will be
  held again.
- **Authorisation:**
  - The weekend packs have a standing authorisation for their later promotion (DOA-2026-11-14-2).
  - The holdout record DOA-2026-11-28-2 quotes "Lokale Preservation gemäß bestehenden Regeln für die Wochenenderhebung" but
    does not name the promotion as an action. I read that conservatively: the holdout packs' promotion needs the operator's
    explicit word.
- Nothing was promoted in this run.

## 8. Production readiness by component

| Component | Implemented | Technically tested | Scientifically qualified | Productively activated | Shown in the real production path |
|---|---|---|---|---|---|
| discovery & acquisition | yes (`canary_driver` /8, `intake` controller /3) | yes, offline | n/a | **no** (switch off; gate O-1 open) | 24-h intake 10/11 Oct (controller /1); canary waves Nov (/6–/7); controller /3 never live |
| source qualification & holds | yes | yes | technical matrix only (72 + 9) | holds applied at plan time; source-hold register unused | weekend 14/15 Nov, holdout 28 Nov |
| extraction BODY | yes (0.4.2) | yes | **yes (holdout, §4)** | no (CANDIDATE) | offline on stored pages only |
| CORE eligibility | yes (cq/4) | yes | **yes, with the paywall bias (§4)** | no | offline only |
| typed text stock | yes (`text-types/2`) | yes | title/subtitle with stated quality; subheading/caption no | no | no |
| normalisation | **no** (`NOT_STARTED`) | no | no | no | no |
| NLP & linguistic annotation | contract code only; **no annotator** (`NOT_STARTED`; spaCy only planned) | validator on synthetic fixtures | no | no | no |
| IPTC, genre, origin, provenance | yes | yes, offline | no (a 70-case blind control waits for the operator) | no | no |
| dedup & text reuse | yes (identity tables, `text-reuse/2`) | yes | no | identity tables are canonical state | identity on real intake; text reuse study-only |
| export & release | yes (fail-closed) | yes (contract vectors) | no | no (no release; contract not jointly adopted) | no |
| source monitoring & drift | yes | yes | no | no (needs a running intake) | one development run |
| autonomous diagnosis, adapters, re-qualification | partly (agent references, workflow specified; outlet adapters not built) | trial + holdout | the reference procedure passed its expert check | no | no |
| scheduling, resumption, errors | yes (`incremental_check`, `recovery`, `outage_spool`) | yes (crash points) | n/a | partly | the 24-h intake finalised and resumed |
| preservation & backup | yes | yes | n/a | backup task scheduled weekdays | **backup deferred since 16 Nov; 190 packs single copy (§7)** |
| coexistence with CO.RA.PAN | yes (resource policy, advisory, calendar, PAUSE_IO) | yes (simulated) | n/a | yes | observed live in the waves; never measured under share load |

## 9. Proposal for regular autonomous operation (from measured capacity)

**Measured capacity:**
- 24-h intake (October): 7,173 requests in 24 h, about 5/min.
- Waves: 1.5–1.9 requests/min per wave; about three quarters of their wall time was the whole-workspace recovery check, which
  the incremental check of CPD-0037 replaces.
- Holdout: about 3/min.

**Plan:** the existing draft `in3` (controller /3, interleaved, `validate_plan` PASS with the 24 access holds):
- 78 outlets, 110 channels, hourly cycles;
- per cycle min(30, max(3, ⌈1.5 × new/h⌉)) items per outlet;
- ceilings: 900 per outlet, 1,000 per origin, 8,000 per day; projected about 6,600 requests/day (about 280/h);
- 10 s per origin and every crawl delay; one executor.

**Rhythm:** the first weeks weekdays only, 07:30–23:00 Berlin, outside CO.RA.PAN's night window. The weekend stays CO.RA.PAN's.
Preservation and backup run each weekday after 07:30 under the share gate.

**Monitoring:**
- source profiles and drift weekly per outlet;
- a hold is opened automatically on a drift anomaly or an access signal, with no publisher request until it is diagnosed;
- an agent-reference re-qualification sample each quarter (one new document per outlet; double annotation; a random check of
  20 by the operator).

**Escalate to the operator only for:**
- a hold open longer than 7 days, or one that would need a new rule;
- a new access restriction or paywall;
- a BAEA question (a scientifically relevant reference question);
- a re-qualification sample with a material error;
- backup or preservation overdue for more than 3 weekdays;
- a measurable impairment of CO.RA.PAN.

**Before regular operation, in this order:**
1. backup current and the 190 packs promoted;
2. the operator's adoption decision (§4);
3. a bounded end-to-end canary: about 20 outlets for 2 hours under controller /3, from acquisition through preservation,
   extraction 0.4.2, CORE and the typed stock to a dry-run export, with the switch on only for its run;
4. a 24-h wave under `in3`;
5. regular operation.

The release path additionally needs an NLP annotator and the joint contract adoption.

## 10. Tests, commits, push

**Tests:**
- Contract branch: full suite **2,315 passed**, 15 skipped, 0 failed (the subagent's run).
- Re-checked here: contract, typed-text, export and repository tests, 509 passed.
- Final integrated state (contract revision 3 + qualification close): full suite **2,315 passed**, 15 skipped, 0 failed.

**Commits on `main`:**
- `5aa7eee`: the final reference, before any prediction.
- `a5fdd68`: contract revision 3.
- `377a04d`: the qualification result and breakdown.
- This report, STATUS.

All are fast-forward and pushed. Publisher texts, packages, predictions and transcripts stay outside git.

## 11. Open blockers and the operator's decisions

**Real blockers (not solvable autonomously):**
1. **Backup and preservation.** The primary has had no verified backup since 2026-11-13, and 190 packs exist in one copy. The
   gate holding both is CO.RA.PAN's persistent `SHARE_SLOW` advisory. CO.PRE.PAN must not override it (CO.RA.PAN has priority).
2. **No NLP annotator** (stage `NOT_STARTED`). Choosing and installing one needs network access for packages and models, and a
   scientific choice. Without it there is no linguistically annotated release.
3. **Joint contract adoption:** CO.RA.PAN's steps 3–4, done in the CO.RA.PAN session.
4. **Normalisation** `NOT_STARTED`. This is defined only together with the NLP stage.

**The operator's decisions, in order of urgency:**
1. **Share and backup:**
   - Check whether the share is really slow, or whether CO.RA.PAN's advisory is stale or oversensitive. This is CO.RA.PAN's
     instrument.
   - Or authorise a single backup and preservation window despite `SHARE_SLOW`.
   - Confirm that the 80 holdout packs may be promoted together with the 110 weekend packs.
2. **Scientific adoption (§4):**
   - `article_html/0.4.2` + `content-quality/4` + `body-quality/2` for the BODY default population.
   - Title and subtitle with stated quality; subheading and caption not as populations.
   - Deferral of live tickers, `co_el_nuevo_siglo` and `cr_la_nacion`.
   - The interim CORE handling of `isAccessibleForFree: false` pages (9 cases).
3. **The CORE paywall repair:** on development data, then a new independent check (a new holdout, or the reserve with your
   approval).
4. **NLP annotator:** choice and permission to install it.
5. **Production ladder (§9):** a new authorisation record for the bounded end-to-end canary under controller /3 (about 20
   outlets, 2 h, weekday, `SHARE_NORMAL`), then the `in3` 24-h wave, then regular operation. Gate O-1 (schedule policy,
   opt-out, retention) is to be closed with it.
6. **Pending reviews, independent of this run:** the 70-case phase-3 blind control (IPTC, genre, provenance).

**Recommendation:**
- **Adoptable now (scientifically):** BODY extraction and CORE exclusion with the stated limits; title and subtitle as typed
  populations.
- **Technically missing for regular operation:** a current backup and the pending packs promoted, a short end-to-end canary
  under /3, and the activation decision.
- **Missing for a release:** the NLP annotator, normalisation and the joint contract adoption.
- **The canary needed:** one bounded end-to-end canary (§9 step 3), no wider.
- **You must release explicitly:** decisions 1, 2 and 5; 3 and 4 when convenient.
