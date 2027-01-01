# 2026-12-30/31 — CO.PRE.PAN: Q1 readiness, coverage and diversity, qualification and integration (Session D, night run)

```text
Status:              PARTIAL
run_started_at:      2026-12-30T20:40:00+01:00 (order received, about)
timezone:            Europe/Berlin
Kind:                discovery and technical qualification (live canaries), implementation, planning
EXTERNAL_API_USAGE = PUBLISHER_REQUESTS  (authorised qualification canaries only, section 2; no paid provider)
```

Order: the operator's brief of 30.12.2026 (evening): prepare the 2027-Q1 collection — discovery **and** technical
qualification, adapter work, integration, validation; target 2.5 M and ceiling 3 M qualified BODY words per country and
quarter; no publisher contact, no bypass of an access control, no unscheduled mass collection. Addendum of 31.12. (late
morning): prepare the CO.PRE.PAN side of the shared NLP version change of both corpora, merged only inactive.

## 1. Result

- **99 outlets registered and probed**, **article pages received from 78**, **47 confirmed** by the screening below; 46 of them
  were added to the Q1 collection set (one held back). With the outlets already planned, the scenario has **139 outlets** in 20
  countries (plan of 30.12.: 92).
- **Composition** improves clearly for Cuba (largest share 57 % → 24 %, at target), Nicaragua (51 % → 38 %, still below target)
  and somewhat for Guatemala, Honduras and Puerto Rico. **It does not improve measurably for Uruguay, El Salvador and Bolivia**:
  their new outlets have no volume estimate yet.
- **Volume** under the binding rule: about 48 M words a quarter at the 2.5 M target (central); 138 M unthrottled is not pursued.
- **Collection is not released.** Window 1 needs the operator's quarter release; the plan and release template are ready.
- **The shared linguistic annotation 1.3.0 is merged and pushed, inactive** (section 7).

- **The ceiling of 3 M is enforced exactly in the release path** (CPD-0095, merged and pushed on 31.12. about 20:00; tested
  on invented data only, section 6).

`PARTIAL` because: the outlets rest on an AI screening only. (The canary packs of the night were copied to the share on 01.01.,
section 8.)

## 2. Discovery and qualification

Two kinds of candidates: **45 newly discovered outlets** (wave p1: Nicaragua, Cuba, Uruguay, 21; wave w5: Peru, Guatemala,
Puerto Rico, Honduras, El Salvador, 24) and the **54 prepared candidates** of waves w2 to w4 (Uruguay, Bolivia, El Salvador,
Mexico, Chile, Costa Rica). Every wave: registration, canary a (listings only), allow rules written from the preserved
listings, canary b (article pages, at most five per outlet). Delegated authorisations DOA-2026-12-31-1 to -10. Registration is
no admission.

| Wave | Countries | Registered | Canary b article pages |
|---|---|--:|---|
| p1 | ni, cu, uy | 21 | yes (crashed at the 56th item; 6 uy not reached) |
| w2 | uy, bo, sv | 24 | yes |
| w3 | cl, mx, cr, sv, bo | 24 | yes |
| w4 | cr | 6 | yes (5 outlets; `cr_noticias_repretel` lists programmes only) |
| w5 | pe, gt, pr, hn, sv | 24 | yes |

Confirmed per country: bo 2, cl 4, cr 3, cu 3, gt 2, hn 4, mx 3, ni 4, pe 3, pr 3, sv 8, uy 8. Publisher requests of this run's
canaries (from their receipts): 872 requests including 275 article requests, plus canary q1-p1-b, which ended in an error after
55 article requests and left no receipt.

Screening: an outlet is **confirmed** when article pages were received, dated and read in an **AI text review of at most five
pages** (model agents, not a human review, no second human check). Ownership and orientation were recorded only with evidence;
otherwise `unknown`. Held back on purpose: `pr_semanario_vision` (three of four pages read as municipal press releases).

No publisher was contacted. No access control was bypassed: a 403, a bot challenge, an unreachable or refusing robots.txt, a
paywall or a crawl delay above the limit ends the matter for that outlet; it is held or left without rule.

## 3. Coverage and diversity, before and after (central estimate, steered to the target)

"Before" is the plan of 30.12. (92 outlets); "after" adds the outlets confirmed in this run. Estimates from pre-Christmas
measurements; **outlets without a volume estimate add no words and no share** (column 3), so uy, sv, pe, cl, mx, pr and bo are
understated. Effective number = 1 / sum of squared word shares. Location: capital / other region / abroad / unknown.

| Country | Outlets | no volume estimate | Words, M (central) | Effective number | Largest share | capital/region/abroad/unknown (after) |
|---|--:|--:|--:|--:|--:|--:|
| ar | 6 | 0 | 2.50 | 6.0 | 17% | 2/2/0/2 |
| bo | 2 → 4 | 2 | 2.50 | 1.59 | 75% | 0/2/0/2 |
| cl | 3 → 7 | 4 | 2.50 | 2.58 | 52% | 1/3/0/3 |
| co | 4 | 0 | 2.50 | 4.0 | 25% | 2/1/0/1 |
| cr | 3 → 6 | 3 | 2.50 | 2.98 | 35% | 1/0/0/5 |
| cu | 4 → 7 | 1 | 1.49 → 2.50 | 2.41 → 4.97 | 57% → 24% | 4/0/2/1 |
| do | 4 | 0 | 2.50 | 4.0 | 25% | 2/0/0/2 |
| ec | 5 | 0 | 2.50 | 4.9 | 21% | 2/1/0/2 |
| es | 4 | 0 | 2.50 | 3.15 | 37% | 0/1/0/3 |
| gt | 5 → 7 | 0 | 2.50 | 4.12 → 4.88 | 31% → 28% | 5/1/0/1 |
| hn | 4 → 8 | 2 | 2.50 | 2.32 → 2.44 | 48% → 46% | 4/0/0/4 |
| mx | 11 → 14 | 4 | 2.50 | 9.19 | 11% | 1/10/0/3 |
| ni | 6 → 10 | 0 | 1.03 → 1.40 | 2.44 → 4.06 | 51% → 38% | 1/1/5/3 |
| pa | 7 | 1 | 2.50 | 5.9 | 18% | 6/0/0/1 |
| pe | 6 → 9 | 4 | 2.50 | 3.55 | 41% | 3/3/0/3 |
| pr | 5 → 8 | 2 | 2.50 | 2.6 → 2.85 | 42% → 40% | 2/2/0/4 |
| py | 3 | 0 | 2.50 | 3.0 | 33% | 3/0/0/0 |
| sv | 3 → 11 | 7 | 2.30 → 2.32 | 2.02 → 2.06 | 66% → 65% | 2/1/0/8 |
| uy | 3 → 11 | 8 | 1.93 | 1.11 | 95% | 1/6/0/4 |
| ve | 4 | 0 | 2.50 | 4.0 | 25% | 3/0/0/1 |

- Totals (M words per quarter, low / central / high): before 40.9 / 46.8 / 48.9, after 42.3 / 48.1 / 50.0 at the 2.5 M target;
  with the 3 M ceiling instead: before 45.9 / 54.4 / 57.7, after 47.4 / 56.4 / 59.4. Unthrottled central supply 138 M → 141 M
  (not pursued).
- Below the target (central): before cu, ni, sv, uy; after ni (1.40 M), sv (2.32 M), uy (1.93 M). Low case after: bo, cr, cu,
  hn, ni, pe, pr, sv, uy.
- Institutional control is `unknown` for most outlets; the table states no institutional diversity beyond location. State media
  and official statements (ni, cu) are marked in the outlet notes, not classified by orientation.

## 4. Updated Q1 plan

`docs/intake/wave/Q1_2027_PLAN_2026-12-31.md` (supersedes the plan of 30.12.; the recommendation to collect unthrottled is
withdrawn). Central estimate per quarter, scenario with the new outlets: about 97,000 accepted documents, 126,000 item requests
(about 1,450 a day), 53–72 GB of pages, layers, CSD and tables, 0.4–0.5 h processing a day. Steering is `quota-sampling/1`
(CPD-0092), applied by every plan derivation of 2027-Q1. The exact cut of the corpus (`quarter-selection/1`) is applied when a
release is frozen (CPD-0095, section 6). The release template names 165 outlets; a plan takes an outlet only when it is also in the collection
set `config/intake/collection/2027-Q1.json`. **Nothing is released.**

## 5. Adapters and extraction

**Repaired on `main`** (each with a test):

- Fetcher: a link with a letter outside ASCII raised `UnicodeEncodeError` (it ended canary q1-p1-b after 55 item requests and
  would have ended an intake window the same way). Links are now sent percent-encoded; robots rules are compared in the same
  form (9604f80).
- Preservation: applying receipts failed when the worker still held an inbox file open (a real race, seen in a full suite run);
  the file is now left for the next pass (f1fd5a0).
- Publisher-specific allow rules for the article addresses of the newly registered outlets (waves p1, w2, w3, w4, w5), written
  from the preserved listings, reviewed, with tests; two outlets key their articles by the query part.

**Candidates, not adopted and not active:** `article_html/0.4.5` (CPD-0091, page furniture out of BODY; AI block review) and
`0.4.6` (five defect classes of new outlets' first pages). `0.4.6` needs a human look before adoption; neither is in effect.

**Open defects, by AI text review** (323 pages of 78 outlets: 22 outlets OK, 30 OK with note, 26 DEFECT):

- Wrong or cut article: `cr_guana_noticias` (appended articles, 4 of 4 pages), `cl_ciper` (nested DOCTYPE, 3 of 4),
  `sv_gatoencerrado` (fragments), `pe_diario_sin_fronteras` (footer instead of article), `cu_giron` (lead missing),
  `cr_ameliarueda_com` (ad split drops paragraphs), `cr_semanario_universidad` (four of five pages start mid-article; the
  sample is from the world section and reads as agency copy).
- Page furniture or foreign text in BODY: `bo_el_alteno`, `bo_la_patria`, `pr_wapa`, `mx_por_esto`, `mx_perimetral`,
  `cl_el_desconcierto` (duplicated highlights), `cl_el_mostrador` (newsletter box, AI-assisted digest pages),
  `cr_pz_actual`, `hn_reporteros_de_investigacion` (subscription box, noted), `sv_ysuca` and `sv_periodico_el_pais_santa_ana`
  (about-us text).
- Not news or not own material: `bo_urgente_bo`, `ni_radio_nicaragua`, `cr_san_carlos_digital` (press releases, official
  statements, advertorials), `gt_agencia_ocote`, `gt_concriterio`, `pr_radio_isla`, `sv_alharaca`,
  `uy_diario_cronicas_mercedes`, `cr_la_republica` (subscription box, promotional bank material).
- No publication date derivable: `bo_unitel` (JSON-LD without time zone), `cl_diario_concepcion` (visible Spanish date and URL
  path), `cr_ameliarueda_com` (inline JSON). Each needs a publisher-specific date rule.
- Stale or unusable listings: `sv_revista_factum` (listing 2023–24).
- Source notes: `uy_correo_de_punta_del_este` carries a hidden spam link (compromised page), `mx_zonadocs` reprints other
  media, `uy_la_prensa` serves a paywall stub on some pages, `cu`/`ni` official statements, `cr_monumental` carries
  syndicated copy and appends a second story to some write-ups.

## 6. Unattended operation

On `main`, inactive until a quarter release exists: the window scheduler with its schedule and collection set (CPD-0093), quota
steering (CPD-0092), the lasting CSD copy (CPD-0089, audit session's work; on 31.12. about 17:55 it switched the preservation
task to `--lasting`). Window 1 is started by hand on 04.01.; the first
unattended start is 08.01. 08:00 at the earliest. **Not proven:** registration of the scheduled task, a start from the task, a
power cut. The Observatory `collection` block is not built. Undated candidates become `UNKNOWN` in the next window.
Load-sensitive tests (deferred preservation, concurrent table appends, crash recovery, the loopback end-to-end test) failed
sporadically this night and pass alone; a failing suite on the arming commit stops an unattended start.

**Ceiling per country.** Plans and releases without the quota block or above 3 M are refused; during collection no article of a
country is started once accepted and expected words reach the ceiling minus max(30,000, a day's budget), counted over all
windows of the quarter through the scientific stock. This brake is an estimate.

**Exact cut (CPD-0095, on `main`, 03d6bbe).** Built on the evening of 31.12. after the audit session relayed that the operator
wants the ceiling enforced exactly. Freezing a press release cuts each quarter and country from 2027-Q1 to at most 3 M BODY words
(`quarter-selection/1`, ordered by `editorial_id`), records what was left out, and an independent check in freeze and verify
refuses a release above the ceiling. The stock itself is not cut and nothing is deleted. Undated documents fetched before 2027
stay; later ones are left out with a stated reason. **Proven on invented data only**; on the real release
`coprepan-csd-2026-12-26.001` a read-only count found no member in a quarter with a ceiling and no undated member. Not covered:
`analysis_export.export_bundle` (freezes no release). Native v1 releases holding 2027 material are refused, not cut.

**Start on 01.01.:** not prepared. The plan starts window 1 by hand on 04.01.; the release template is valid from 04.01. The
read-only check of the scheduler on 31.12. gave `ready: false` (no quarter release), with a probe plan of 138 outlets and 198
channels for 08.01.

## 7. Shared linguistic annotation (addendum of 31.12.)

- On `main`, **inactive** (all switches off): one pinned bundle and its adapter (`coprepan.shared_annotation`, CPD-0094, rule in
  `AGENTS.md`); `morph_post` as a stand-off layer of stored tokens with its writer, release checks and backfill (LA-P1, LA-P2).
  Details and measured sizes: `docs/agent-runs/2026-12-31_coprepan-morph-post-integration.md` and
  `docs/nlp/MORPH_POST_LAYER.md`.
- The press draw of Studies (72 documents of `coprepan-csd-2026-12-26.001`, `panhispanic_studies`
  `tools/morphology/baea/vc1/drawn_documents.json`, sha256
  `ecd64a8cb11055979947732cc5c4facd380c87d4bb140a437fdf0e15b8f41ec7`) has to be left out of a later extraction qualification.
- **Final state: bundle 1.3.0 is merged and pushed, inactive** (merge commit 077bbb1; gate GREEN, exit 0, 1585 passed, 0 failed,
  0 skipped; all switches off). Bundle `fc81fdbb…`, instrument `89096932…`, complexes `corapan3-verbal-complex/v3.2`
  (`c85ebde1…`), copied from CO.RA.PAN commit `4c77f49301` (in CO.RA.PAN `main`); the tree of
  `contracts/crosscorpus-linguistic-annotation-v1` is `e1e5e54053ad4f825a49a051b47989f2b21da3e7` in both repositories. It adds the
  `verbal_complexes` / `verbal_complex_members` / `verbal_complex_documents` tables beside `morph_post`. Intermediate states
  1.2.0 (never merged) preceded it on the same day. The gerund rules for seguir, llevar and venir are approved by the project
  lead (LA-11, recorded in the pinned `INSTRUMENT.json`), not qualified by expert review; the layer status is
  `ACCEPTED_WITH_LIMITATION`. The release manifest states version and status only; who approved what, with which limits, is in
  the pinned instrument.
- Measured read-only on release `coprepan-csd-2026-12-26.001` (48,064 documents, 30,165,968 tokens): 852,627 `morph_post`
  rows (145 s + 24 s, 2.0 GB peak); with rules v3.1, 2,919,710 complexes with 3,334,450 members, no failure (608 s); **v3.2 was
  not measured on the real stock**. Sizes are estimates from an earlier candidate: about 12 MB objects and 16 MB catalogues for
  `morph_post`, about 100 and 23 MB for complexes; incremental backup copies new objects once; the Observatory is unaffected
  (code read). No renewed fetch, extraction or parser run is needed.
- **Backfill rehearsed on a copy of the real store** (31.12. about 20:15–20:58, switches set only in a throwaway checkout,
  real store and index read only): both layers, write mode, verify, freeze and release verify passed with no failure. 48,471
  documents: 858,418 `morph_post` rows, 2,927,723 verbal complexes (`v3.2`, first measurement on real stock). Backfill 22.5
  minutes, all steps about 35 minutes, peak 5.9 GB private memory; 396 new files (208 MB) for the backup, work index +246 MB.
  The backfill holds the writer lock longer than one cycle interval, so publisher and cycle tasks have to be stopped for it.
  Details and runbook corrections: `docs/nlp/MORPH_POST_LAYER.md` sections 7 and 8.
- **Not proven:** new documents through an intake with the switch on (LA-P3 end to end), interruption and resumption on the real
  volume, the way back, the Studies reader on the rehearsal release, the data dictionary's new columns, the extra join cost.
- **Timing, relayed by the Studies session (31.12. about 20:20, not said to this session by the operator):** the project lead
  decided that final NLP activation and the joint backfill wait until the radio punctuation work is finished, with no single
  components early and no interim backfill. Activation, backfill and release (LA-P3 to P5) are the operator's in any case. Under
  that decision Q1 documents from 04.01. would be taken in without the layers and get them by a later backfill from their stored
  tokens (no new fetch or parser run).
- **Later, also relayed by Studies (31.12. late evening):** the press text does not change in the common NLP step; activation
  and backfill wait for one consolidated decision of the project lead (plan, inactive: `panhispanic_studies`
  `docs/nlp_dev/CONSOLIDATED_PLAN.md`, `main` ed7ce7a, not read by this session). Studies states that it read some released
  press units of `coprepan-csd-2026-12-26.001` as local training text for its radio punctuation work.
- Test release on invented text for Studies: CSD root
  `D:\ClaudeTmp\claude\s\263906026761\scratchpad\la-p2\fixture_release_1.3.0\ws\csd\store`, `coprepan-csd-2099-01-01.001`,
  manifest `35e6167e…`; Studies reads it with 14/14 (`morph_post`) and 19/19 (complexes).
- Not independent for a later extraction qualification (drawn by Studies): `tools/morphology/gerund/drawn_documents.json`
  (sha256 `743d6a67f831c88fcfa6bd2202d87b7eff24ed12f04644229ba3b7066e53042e`) and `drawn_documents_2.json` (sha256
  `d5a2b23edebd0cdbb4772c5a4418c0e3a88fa96ef72c23b0abb77479efe4b400`) in Studies `main`.
- Information from Studies (`docs/nlp_dev/RESULTS_2.md` section 7): lemma rules for press and radio are ready for expert
  validation; they would arrive only through a later version of the shared instrument, after validation and a decision of the
  project lead.

## 8. Preservation and backup

- **The packs of the night's canaries are on the share** (01.01., after the audit session freed it;
  `preserve_qualification_backlog.py` over the 11 receipts of `acq1-2026123*`): 159 pending packs, all preserved, none still
  pending. The first pass stopped short by three after one transfer broke off (`io_error: OSError`, promotion of
  `pk1-cr_la_republica-20261231-001`) and the share gate backed off; the repetition after the back-off preserved them. The cause
  is not established; the audit session was removing old folders on the share during the first pass.
  The packs of the crashed canary q1-p1-b have no receipt and stay pending.
- CSD: the backup of 30.12. 22:20 reported `COPIED` with nothing removed. The preservation task of 31.12. 12:00 had refused
  (CPD-0089: task without `--lasting`); the audit session switched it in the late afternoon. As that session reported at
  19:55, its run of the evening ended on its time budget, not on an error: 5,782 files (1.69 GB) on the share, 8,166 open.
- **First incremental backup of the lasting copy, 31.12. 22:20: passed** (read from `COPREPAN_CSDBackup.log` and the task):
  task result 0, `SUPPLEMENTED`, 16 new files (43.6 MB), 13,962 files (3.94 GB) held, 0 moved, 0 conflicts, 0 damaged,
  0 only in the copy; verification complete and ok (513 states carried).
- A first attempt to preserve during the night was too slow for the time limit and was stopped by this session; the ledger was
  checked and is intact.

## 9. Checks

Merge gates (`gate_v1.py merge`, on the tree that was pushed), all GREEN: rules of wave p1 407/0 (red once before: a test in no
suite); preservation fix with the w3/w4 proposals 970/0; registration w3 1176/0 (13 skipped); w3 allow rules and collection set
1566/0 (10 skipped); `morph_post` writer 989/0 (1 skipped); stand-off form 917/0; registration w4 1556/0 (13 skipped).

Canary suites on the arming and disarmed trees: red several times under load, each failure passing alone (deferred
preservation, concurrency table appends, crash recovery `WorkspaceBusy`, loopback end-to-end `FETCH_FAILED`), and once for a
real race (two-process preservation, fixed). The first start of q1-w3-a stopped on the arming suite before any baseline or
request; the same record was run again as `docs/canary/RUNBOOK.md` section 10 allows.

The first start of q1-w4-a stopped the same way (one crash-recovery test under load; alone 32 passed); it was run again with
the same record and completed. After the last canary: disarmed, `HEAD` = `origin/main`, 4220 tests passed on the disarmed tree.
Allow rules of wave w4: merge gate 1179/0 (10 skipped). Shared annotation 1.3.0: merge gate 1585/0. Collection entries of
wave w4: merge gate 925/0. Quarter cut (CPD-0095): merge gate 1663 passed, 0 failed, 1 skipped (the log does not name it),
tree `15d958ee481a1538`, commit 03d6bbe.

## 10. Deficits and open decisions

**Deficits**

- Below 2.5 M: ni, sv, uy (central); concentration uy (one outlet about 95 % of the estimate), bo, sv.
- 38 of the 139 outlets of the scenario have no volume estimate (6 of the 92 before); it is measured in the first window.
- No screening verdict is a human review; ownership and orientation are mostly `unknown`.
- Six Uruguayan outlets of wave p1 (Agesor, El Acontecer, Florida Noticias, FM Gente, InfoRocha, Radio Montecarlo) got no
  article canary (q1-p1-b ended in the fetcher defect above).
- No rule (held or unreadable): `ni_mosaico_csi` (bot challenge; its terms forbid reproduction), `ni_vos_tv`, `cu_vanguardia`,
  `cu_periodico26`, `uy_el_pueblo_salto`, `uy_teledoce_telemundo`, `bo_correo_del_sur`, `bo_el_dia`, `bo_el_potosi`,
  `uy_hoy_canelones`, `gt_la_voz_de_xela`, `pr_la_semana`, `pe_rpp`, `hn_tunota`, `mx_riodoce` (bot challenge),
  `cl_la_prensa_austral` (robots unreachable). `sv_el_faro` answers articles with 403 and is held.

**Decisions of the operator**

1. Quarter release with the additional outlets (plan of 31.12., section 1).
2. Two agent reviewers for Chiapas Paralelo and Amapola in the reviewer register (empty today).
3. Register the scheduler task; unattended from 08.01.; a second start attempt per slot; extend the Windows update pause
   (ends 10.01.).
4. A new article canary for the six Uruguayan outlets (at most five articles each; the wave rule needs a new commission).
5. Adoption of `article_html/0.4.5` / `0.4.6` (0.4.6 after a human look).
6. la diaria: admit texts delivered in full to anonymous readers?
7. LA-P3 to LA-P5 (activation, backfill, release of the linguistic layers) and the status of the complex layer.
8. `StartWhenAvailable` off on the CSD tasks (audit session's tasks).
9. Admission of state media and of official statements (ni, cu).
10. Start of collection on 04.01. as planned, or earlier (needs a release valid from that day and a session).
11. Releases of one quarter (CPD-0095): when the stock grows, a document of an earlier release can drop out of a later one;
    keep earlier members instead, and which release of a quarter is the quarter's corpus?

## 11. Closing states

- Qualification, rules, evidence, collection set, Q1 plan and the linguistic layers: committed, merged, **pushed** to `main`
  (up to 9c9108b; the quarter cut up to 03d6bbe). Every canary ended disarmed: `external_acquisition` is `disabled` in the file, in `HEAD` and on `origin/main`.
- No corpus release, no activation of a linguistic layer, no backfill, no scheduled task registered, nothing deleted that
  existed before this run.
- Worktrees of this session (`integration`, `q1-qualification`, `q1-steering`, `q1-scheduler`, `q1-adapters`, `la-p2`,
  `quarter-cut`): closed with `worktree_closure.py` except `integration`, which the follow-up run of 01.01. still uses.
- This report: published on `main`; updated on 01.01. with the preservation of section 8.
