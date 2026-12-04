# 2026-12-04 — CO.PRE.PAN: CORE requalification on the reserve, metadata qualification and scientific production readiness

**Status:** `PARTIAL` — the CORE and metadata **agent references are built** and the joint expert review package is ready; the
expert check (the brief's human input control) is **not yet performed**, so nothing is sealed and nothing is scored; regular
processing is implemented and **INACTIVE**; paywall diagnosis done on development data with a proposal for a minimal real access
check · `EXTERNAL_API_USAGE = NONE` (agents ran inside the session; no paid external model API)

| Field | Value |
|---|---|
| Kind | validation (frozen precision, agent references, review package) + development study + implementation + qualification design. **No** activation, **no** publisher request, **no** scoring before the seal, **no** change in CO.RA.PAN or `panhispanic_studies` |
| Start | `main` = `origin/main` = `8824fab` (report of the previous Session_E run), clean; Session_D's local arming commits `80aee32`, `9ee8a47` on the main checkout (intake `in3-20261204-1h`); own worktree `worktrees/coprepan/requalification`, branch `phase4/core-requalification-metadata` |
| Brief | "Session_E – CO.PRE.PAN_v3: CORE-Nachqualifikation, Metadaten und wissenschaftlicher Produktionsabschluss" (2026-12-04) |
| Decisions | [CPD-0052](../decisions/CPD-0052_core-requalification-on-the-reserve-and-metadata-qualification.md), [CPD-0053](../decisions/CPD-0053_regular-scientific-processing-scope-inactive.md) |
| Evidence | [CORE precision](../intake/validation/CORE_REQUALIFICATION_PRECISION_2026-12-04.md), [metadata design](../intake/validation/METADATA_QUALIFICATION_DESIGN_2026-12-04.md), [paywall diagnosis](../intake/quality/paywall_diagnosis_2026-12-04.md) |

## 1. Preflight and coordination

- Rules read: `AGENTS.md`, `docs/STATUS.md`, CPD-0045/0046/0050, the CORE requalification design and freeze of the morning.
- Session_D coordination (peer messages): decision numbers CPD-0052/0053 for Session_E, CPD-0051 and CPD-0054+ for Session_D;
  integration files kept to the registry rows; Session_D integrates first; no interference with intake, storage or backup (this run
  read the workspace only, and the intake ran 15:48:51–16:48:51 local).
- Contract adoption (§8): CO.RA.PAN `origin/main` (`378e3d091`) still does **not** contain revision 3 (`949711cb3` only on
  `contract/crosscorpus-text-types-r3-2026-11-28`). Not jointly adopted; the fail-closed rules stay; nothing changed in CO.RA.PAN.

## 2. CORE requalification (§3)

**Before opening** (commit `6c7c7d4`, pushed 15:53:08; reserve opened 15:54:40): the [precision](../intake/validation/CORE_REQUALIFICATION_PRECISION_2026-12-04.md)
adds the differentiated evaluation the brief asks for, as classes over every `/4` ACCEPT:

| class | reference | `/5` | counts as |
|---|---|---|---|
| K1 corrected false accept, rejected | no | REJECT | correction |
| K2 corrected false accept, withheld | no | UNSURE | correction |
| K3 reference unsure | unsure | REJECT/UNSURE | neither (reported apart) |
| K4 new false reject | yes | REJECT | harm |
| K5 previously correct accept now withheld | yes | UNSURE | cost |
| K6 unchanged accept / K7 `/4` not accepting | — | — | — |

The frozen rule of CPD-0050 is reported **as written** (it counted K3 among corrections) and the precised rule beside it; the effect on
the remaining BODY population (words in positive CORE under `/4` and `/5`) and the outlets and countries that lose all positive CORE
are part of the score. The candidate `/5` and the acceptance criteria are unchanged (digest check in the precision record).

**Reference** (CORE-only instructions `agent-annotator-core/1`; the CORE paragraph verbatim from agent-annotator/2): 154 reserve
documents materialised (package `b431f62eeb4fffcebbc11173`, outside git), annotator A Opus, B Sonnet, adjudicator Opus, at most four
cases per context, no `/4` or `/5` output in any context; transcript audit clean.

| reference | yes | no | unsure | agreed | adjudicated | escalations |
|---|---|---|---|---|---|---|
| CORE | 119 | 28 | 7 | 145 | 9 | 0 |

**Expert check — prepared, not performed** (it may not be skipped): 39 items (20 random clear cases, seed 20261204; all 9 adjudicated
and every declared-not-free case), gate 0 material errors among the random items. **Scoring is blocked** in code until the reference is
sealed and committed; then `/4` and `/5` are scored as a pair and the reserve is consumed. State:
`AGENT_REFERENCE_NOT_YET_EXPERT_CHECKED`.

## 3. Paywall diagnosis (§4) — development data only

[Diagnosis](../intake/quality/paywall_diagnosis_2026-12-04.md) of es_el_mundo, cr_la_nacion, es_el_correo, ar_perfil, es_abc,
uy_ladiaria, co_semana, uy_el_observador on 610 development pages. **Resolved from the stored pages:** es_abc and es_el_correo
(article-level statement; on not-free pages the stated body is delivered but hidden — median visible share 0.10 / 0.13; a real wall)
and uy_el_observador (a visible wall prompt on all 43 not-free pages): `/5` is right there. **Not resolvable from stored HTML:**
es_el_mundo and ar_perfil (constant, site-wide statement; text visible), co_semana, cr_la_nacion, uy_ladiaria (article-level
statement, text visible in the stored page; any wall is applied client-side). **No new candidate** (no generous reclassification; the
reserve was not used for rule development). A **minimal real access check** (5 outlets x 6 development URLs = 30 page loads, no
login, ≥ 20 s per outlet, 30 min) is proposed for authorization; no publisher request was made.

## 4. Metadata qualification (§5) — agent-based

Independence shown: every metadata rule file was last changed on 2026-11-15 (`31bf09c`, `fde3e2f`, `7640bcf`), the holdout was
acquired on 2026-11-28; no holdout finding entered metadata development. The 70-case blind control of 2026-11-15 is **not** reused.
Frozen before any reference (`6c7c7d4`): per component construct, unit, evidence, classes, sample, acceptance and limits.

| component | construct / unit | annotators | agent reference (unchecked) | expert check |
|---|---|---|---|---|
| M1 IPTC / section mapping | section-map/1, table level: 313 entries | A Opus, B Sonnet | correct 283, defensible 28, incorrect 2 | incorrect/unsure + 10 random correct |
| M2 per document | 156 holdout cases: section (Q-SEC), declared types, genre, AI disclosure (declared vs none_declared; never "human"), agency credit and role | A Sonnet, B Haiku, adjudicator Opus | 156 cases, 22 adjudicated | 20 random; gate 0 material errors on Q-SEC, Q-AI, Q-AGENCY |
| M3 text reuse / dedup | pairs, strata exact, near-identical, contained, shared agency template, topical | A Sonnet, B Haiku | 16 pairs: exact 7, near-identical 2, shared source partial 1, unrelated 6 | 10 random pairs |

Limit found: the independent pair population holds no near-identical or contained relation found by the machine, so M3 can qualify
at most `exact`; the two near-identical reference pairs sit below the machine's threshold (possible misses, reported after scoring).
**Acceptance**: gates pass and no systematic error class (one cause behind ≥ 3 errors) → qualified with stated coverage; otherwise the
component stays **provisional enrichment**. Until scored, all metadata layers are provisional.

## 5. Joint expert review package

One self-contained local page, `<workspace>/review/joint_review_2026-12-04/review.html` (outside git: it holds publisher text): 87
items (CORE 39, metadata 48), gates separate, answers saved locally and split back per component
(`scripts/joint_review_package.py split`). After that, seal, commit and score are mechanical commands (§11).

## 6. Agent effort

| workflow | agents | tokens |
|---|---|---|
| CORE reference (A, B, adjudication) | 78 | 5.50 M |
| metadata references M1–M3 | 89 | 6.66 M |
| adjudications, table and reuse rounds | 31 | 1.39 M |
| **total** | **198** | **≈ 13.55 M** |

No full BODY re-annotation: CORE used a single-question packet, metadata packets carry metadata evidence only.

## 7. Canary of Session_D (§6)

**Processed — a real but very small production proof.** Session_D's handover (file outside git, `work/session_d_handover/in3-20261204-1h.json`):
intake `in3-20261204-1h` (COMPLETED, verification PASS, disarmed clean), run `acq1-20261204T144921485739Z-f169f88c9340`, **3**
RAW_PRESERVED admissible items (cr_la_nacion, do_listin_diario, ve_el_nacional), declaration "Session_D, 2026-12-04T15:56:52+00:00:
no part of run … is a holdout or reserve". Session_D reports the small number as a planning limit of its intake (backlog 0, poll
interval 3600 s). Independently checked here: all three fetch records belong to that run, are 2xx items and `RAW_PRESERVED`; with the
run allowed, the scope finds exactly these 3 eligible; without it, 0 (the holdout register protects the run by its start time).

| path | result |
|---|---|
| `scientific_pipeline.py run` (full path incl. export; work dir `work/session_e_canary_2026-12-04/`) | 3 extracted; `/4` ACCEPT 3; `/5` ACCEPT 2, UNSURE 1 (cr_la_nacion, `access_unclear`); 3 annotated, 0 NLP failures; 1,328 tokens (BODY 1,023); 0 replacement characters; analysis bundle **VALID** (`bdee0926…d642d`); model load 23 s, 7.4 s wall for 3 documents |
| `scientific_processing.py run --only … --allow-run …` (named run; ledger `<workspace>/scientific/processing.jsonl`) | DONE_ANNOTATED 2, **HELD_SCIENTIFIC 1** (cr_la_nacion: hold `SH-2026-12-04-2` of CPD-0048, interim CORE `NOT_POSITIVE`); metadata stored as PROVISIONAL; 3.2 s processing, 15 s with model load |
| the same named run again | processed 0, backlog 0 — idempotent, no double annotation |
| regular run (no `--only`) | **refused**: `scientific-processing/1 is INACTIVE` (exit 2) |
| identities | the NLP fingerprints of the two paths agree for both annotated documents (`e57afd69…`, `b40120b6…`): deterministic |

Finding: `scientific_pipeline.py` is a measurement tool and annotates and exports every document of its sample, the held cr_la_nacion
item included; the regular path (`scientific_processing.py`) applies holds and the interim rule. A release export must be built from
the regular path's ledger, not from the measurement tool (recorded; no release is built). Not shown by this canary: throughput at
volume, errors and resumption under load, interaction with a running acquisition or preservation drain (the intake had finished),
behaviour under PAUSE_IO or a quiet window (tested offline only). Three documents prove the path end to end on real intake, not its
production capacity.

## 8. Regular scientific processing (§7, CPD-0053)

Implemented, tested, **INACTIVE**: versioned scope `config/scientific/processing_scope.json` (`scientific-processing/1`); new admissible
documents detected automatically (item, 2xx, `RAW_PRESERVED`, fetched from 2026-12-04, never a listed holdout run, a start-time-protected
run only by `allow_runs` on its owner's declaration); a per-version ledger `<workspace>/scientific/processing.jsonl` (idempotent,
resumable, no double annotation; FAILED retried, ESCALATED after 3 attempts); limits 500 documents per run, 6 threads, stops on
`PAUSE_IO` and in quiet windows; the interim CORE rule (`/5` not adopted); metadata as PROVISIONAL enrichment. The regular run
refuses while INACTIVE; `status` on the real workspace before the canary: eligible 0, backlog 0; after it, the ledger holds the
3 canary rows under `scientific-processing/1`, so an activation would not process them again.

## 9. Readiness per component

| component | implementation | technical validation | scientific qualification | adoption | activation | real production proof |
|---|---|---|---|---|---|---|
| BODY extraction 0.4.2 | yes | yes | yes (CPD-0046) | yes (CPD-0048) | no | canary: 3 real documents |
| CORE `/4` | yes | yes | yes, with 6.3 % false accepts | yes | no | — |
| CORE `/5` | yes | yes | **open** (reference built, expert check pending) | no (interim rule) | no | — |
| normalisation, NLP | yes | yes (0 differences to CO.RA.PAN) | instrument is CO.RA.PAN's | yes (CPD-0049) | no | canary: 2 annotated, 0 failures |
| metadata M1–M3 | yes | yes | **open** (references built, expert check pending) | provisional | no | — |
| analysis export | yes | yes | — | local only (contract not jointly adopted) | no | canary bundle VALID (measurement tool) |
| regular processing | yes | tests | — | — | **INACTIVE** | — |

## 10. Tests, commits

- New: `tests/test_scientific_processing.py` (12 tests: the inactive scope refuses, eligibility of new RAW_PRESERVED items outside
  the holdout, terminal rows and escalation, the precision classes K1-K7, the precised rule); suite manifest updated.
- First full run: 2,371 passed, 15 skipped, 4 failed: the record headers of CPD-0052/0053 did not have the registry's form (status
  cell with extra text, no Context section); corrected, contract tests 122 passed.
- Full suite on the state rebased onto `origin/main` (`9edcf23`, Session_D's disarm): **2,375 passed, 15 skipped, 0 failed**; no
  tracked file modified by the tests.
- Commits: freeze `6c7c7d4` (pushed 15:53:08 before the reserve was opened; it stays on the remote branch
  `phase4/core-requalification-metadata`), tooling `7f9558e`, record fix `a7d5393`; after the rebase onto Session_D's main the same
  changes are `049e74d`, `47cf121`, `ee4e240` with identical content. The remote branch was not force-pushed (refused by the
  session's permission layer; not worked around), so it keeps the original freeze commit as evidence of the order freeze -> opening.

## 11. The operator's decisions (bundled)

1. **The joint expert review** (one sitting, 87 items): open `review.html`, save the answers file; then, mechanically:
   `joint_review_package.py split` → `core_requalification.py seal` and `metadata_qualification.py seal` → commit the sealed references
   → `core_requalification.py score` and `metadata_qualification.py score`. The `/5` adoption and the metadata verdicts then follow
   from the frozen rules.
2. **Authorize the minimal real access check** (30 page loads, five outlets) — or keep the interim cost for them.
3. **Activation** of regular processing (after the real canary, a confirmed safe storage operation and the joint operational release).

## 12. Untouched

CO.RA.PAN and `panhispanic_studies` (read only); the legacy repositories; Session_D's intake, storage, backup and the main checkout's
local commits; the 156 holdout cases were read only for the frozen metadata qualification and the 154 reserve documents only for the
CORE requalification; no publisher request, no paid external API; no frozen evidence changed.

## Closing states

- **Integration:** Session_D pushed first (`9edcf23`); this branch was rebased onto it without conflicts; `main` fast-forwarded
  to the rebased branch and pushed; this report published on `main` with `publish_run_report.py`; the worktree closed with
  `worktree_closure.py remove` as the last act. Where a later line records a step differently, the later line is the fact.
- **CORE `/5`:** reference built, expert check pending, not scored, not adopted; interim rule in force. **Reserve:** opened for this
  requalification only; it counts as consumed once scored.
- **Metadata:** references built, expert check pending; all layers provisional enrichment.
- **Canary:** 3 real documents processed end to end (2 annotated, 1 held); regular processing **INACTIVE**.
- **Activation:** none. **Publisher requests:** none. **Paid external API:** none. **CO.RA.PAN, panhispanic_studies:** unchanged.
