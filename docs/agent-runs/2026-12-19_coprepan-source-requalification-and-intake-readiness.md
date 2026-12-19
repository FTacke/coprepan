# 2026-12-19 — CO.PRE.PAN scientific source requalification and intake readiness (Session E)

```text
Status:              PARTIAL. Both BODY repairs are qualified as candidates (criteria L1, L2 met); the CORE criterion (L3) is NOT met for either
                     outlet, so both scientific deferrals of CPD-0048 stay. Nothing is adopted, activated or lifted.
                     It does not claim: that the candidates are in production (the extractor is fixed to article_html/0.4.2 in adoption,
                     scientific_processing, scientific_stock and the CSD press); that the reference is human gold (it is an agent reference,
                     two annotators plus an adjudicator, same model family); that the brand-content rule of content-quality/7 was tested
                     (it was derived from the finding); that /6 is qualified (it is not); that any qualification article was admitted
                     (no unit was written).
run_started_at:      2026-12-19 (Europe/Berlin), first clock reading kept; not read at the true start
run_ended_at:        2026-12-19, see the merge commit
timezone:            Europe/Berlin
Kind:                analysis + development candidates + independent offline requalification + documentation
EXTERNAL_API_USAGE = NONE (no external API; the annotators and adjudicators were Claude subagents of this workflow, run locally).
                     Publisher requests: NONE. No crawl, feed, sitemap fetch. Workspace: read only. No unit, ledger row or stock row written.
Branch / worktree:   sci/source-requalification-2026-12-19, worktrees/coprepan/source-requalification
```

## 1. Brief

`Session E – CO.PRE.PAN Scientific Source Requalification & Intake Readiness`: repair the open scientific source problems (`cr_la_nacion`, `co_el_nuevo_siglo`,
the missing yield of `uy_ladiaria`, `es_el_mundo` and low-yield new sources), improve access detection (content-quality/5, /6), develop with Session D a regular
path for scientifically suitable qualification articles into the working state, and prepare scientific processing for the next larger acquisition.
No publisher request, no new acquisition, no unauthorised reprocessing, no backfill.

## 2. Result

* **Causes found** (from the preserved pages only).
  `co_el_nuevo_siglo` is a Drupal site: the article text sits in repeated `paragraph--type--free-text` components, each under its own parent; the adopted
  extractor chooses one container and loses the others (BODY recall 0.679).
  `cr_la_nacion` is an Arc/Piano site: each page states its access class in three agreeing places (dataLayer `Visibility`, `content_restrictions.content_code`,
  tag `article_<class>`): free 35, metered 787, premium 259, register 42 stored pages; 15 of the 35 free pages are `/brandvoice/` paid content.
  `/5` accepts no metered/premium/register page of the fresh sample, but it accepts sponsored brand content.
* **Candidates** (development, lifecycle candidates, in no default): `article_html/0.4.3` with `body-templates/2` (repeated Drupal components of one article read
  whole; 9 added boilerplate digests of the same ≥5-unrelated-articles rule) and `content-quality/7` (the page's own platform access class, a brand-content address
  rule, the free-quota switch `metered_counts_as_free` **off**). A first, broader component rule changed 154 pages of other outlets and was withdrawn before any fresh page
  was opened (recorded in the module docstring).
* **Independent requalification** ([result](../intake/validation/source_requalification_2026-12-19/REQUALIFICATION_RESULT.md)): 52 fresh documents
  (cr 32, co 20), a sealed agent reference committed before any prediction was scored (sha256 `7e27e54f…`), frozen criteria L1–L4 fixed in the design before the sample was
  opened.

| outlet | BODY candidate 0.4.3 (recall / precision / failing cases) | BODY adopted 0.4.2 | L1 | L2 | L3 (CORE) |
|---|---|---|---|---|---|
| `co_el_nuevo_siglo` | 1.000 / 0.992 / 0 of 20 | 0.679 / 0.991 / 18 of 20 | met | met | **not met**: `/5` and `/7` accept all 20; the reference says yes 18, no 2 (an unlabelled betting advertorial; a text that breaks off mid-sentence) |
| `cr_la_nacion` | 0.9994 / 0.982 / 0 of 32 | 0.9996 / 0.972 / 1 of 32 | met | met | **not met**: of the 10 free-class pages `/5` and the frozen `/7` accept, 5 yes and 5 no (all five are `/brandvoice/`); the 12 metered pages: 0 yes, 10 no, 2 unsure; premium 6 and register 4: all no, `/7` rejects them |

  L2: 4,716 of 4,759 development pages of the other outlets unchanged; the 43 that differ are all of the two outlets (co 39, cr 4, templates only).
  A post-hoc brand-content rule accepts exactly the 5 correct pages of cr (0 false accepts) — declared as derived from the finding, **not evidence**.
  The real yield of `cr_la_nacion` is about 18 documents of 1,034.
* **Holds:** `SH-2026-12-04-1` and `SH-2026-12-04-2` **unchanged** (frozen rule: any failing criterion leaves the hold). `config/monitoring/source_holds.json` was not touched.
* **Access detection** (§3): `/6` stays unqualified (a live access check that no stored page can test). `/7` is a candidate; metered pages are never counted as free.
* **Yield causes** ([document](../intake/quality/source_yield_causes_2026-12-19.md)): `uy_ladiaria` 1,332 of 1,352 UNSURE `access_unclear` (declared not-free site-wide, complete
  text, no wall); `es_el_mundo` 397 UNSURE and 16 false `paid_teaser` rejections from related-link blurbs inside stated `articleBody`; `mx_noroeste` 18 of 21 UNSURE;
  `cr_el_observador`, `sv_diario_el_mundo` low volume only; `uy_diario_cambio` 4 documents `HELD_PUBLICATION_DATE`; `uy_el_telegrafo` 0 requests (archive channels, month-only URL
  dates); `pr_es_noticia` 4,000 sitemap candidates `older_than_window`. Described, not applied.
* **Qualification articles into the working state** ([design](../intake/qualification_import_design_2026-12-19.md), `src/coprepan/qualification_import.py`,
  `scripts/qualification_import.py`, 34 tests): a builder renders closed `exchange/v1` units from verified, preserved runs; census 2026-12-19: `qa-1` 12 and `qa-2` 6
  deliverable, `qr-1` 0 (30 waiting + 18 pending); deliverable now: `bo_lostiempos`, `mx_noroeste`, `sv_diario_el_mundo` (6 each). **No unit was written**, and any unit is refused
  today because `DOA-2026-12-17-1/-2` authorise requests, not scientific processing. The qualification pages are not yet processed (`protected_from` 2026-11-28). No re-acquisition,
  no preservation bypass.
* **Decision record:** [CPD-0066](../decisions/CPD-0066_source-requalification-of-co-el-nuevo-siglo-and-cr-la-nacion.md), `ACTIVE_WITH_VALIDATION_DEBT`.

## 3. Scientific readiness per source

| source | verdict | reason / blocker |
|---|---|---|
| `co_el_nuevo_siglo` | **PARTIAL** | BODY repaired (candidate); hold stays (L3: 2 of 20 accepted pages the reference rejects); no per-outlet extractor switch exists → decision D1 |
| `cr_la_nacion` | **PARTIAL** (low yield) | BODY sound; CORE needs the platform class and a brand-content rule; yield ≈ 18 of 1,034 documents → decision D2 |
| `uy_ladiaria` | **BLOCKED** | declared not-free site-wide, no per-page access class; not decidable from stored bytes (access policy) |
| `es_el_mundo` | **PARTIAL** | access not decidable per page; 16 false `paid_teaser` rejections are a described `/5` defect, not repaired |
| `mx_noroeste` | **PARTIAL** | 18 of 21 UNSURE; same access cause; 6 qualification articles deliverable once authorised |
| `cr_el_observador`, `sv_diario_el_mundo` | **PASS** (quality) | low volume only (selection budget) |
| `uy_el_telegrafo`, `pr_es_noticia` | **BLOCKED** (selection) | selection-rule issues described, not applied |
| `uy_diario_cambio` | **BLOCKED** | no date statement → publication-date quarter rule |
| qualification import | **PARTIAL** | design and builder ready; blocked on authorisation (D3) and on the pending preservation of `qr-1` |

## 4. Open operator decisions

Only three ([OPERATOR_DECISIONS.md](../intake/validation/source_requalification_2026-12-19/OPERATOR_DECISIONS.md)): **D1** lift of `SH-2026-12-04-1` (recommended: yes, only together with a per-outlet
extractor switch built with the Dataset/CSD sessions); **D2** adoption of `/7` or leaving `cr_la_nacion` held (recommended: leave it held, plan nothing on it); **D3** the authorisation form for the qualification
import and the exchange owner's questions in the design.

## 5. Coordination

Session D / `coprepan-a8`: D changes nothing on `main`; I merged `main` (asynchronous preservation, CPD-0064/0065) into the branch before integrating; only `RAW_PRESERVED` packs may be admitted; the ledger
hash-chain semantics are unchanged; the unit builder, schema and authorisation field stay with this session; `coprepan-a8` tells this session when the first `RAW_PRESERVED` transition with `applied_from_receipt`
is written. The 70 qualification fetches stay `PRESERVATION_PENDING` until a weekday `preserve-deferred`.

## 6. Method deviations and incidents (declared)

* Annotators ran one fresh context per batch of four cases, not per case (the design said per case); some B annotators and adjudicators did not re-read the identical instructions for later cases of a batch.
* Same model family for annotators and adjudicators; Opus adjudicators in batches of six; 55 adjudicated items, none escalated. The reference is an agent reference, never human gold.
* 10 of 104 annotation files were refused by the validator (span offsets out of range; doubt options that were not codebook values) and corrected by the same agents; no CORE or label judgement changed.
  Credit spans of three cases were dropped. All 104 were then ingested.
* The package's `source.html` is sanitised, so the platform class is computed from the decoded page at materialisation and stored in the sealed design.
* Earlier in the session: a `git fetch` was run inside the read-only `corapan` repository (fetch only, no working-tree change); scratchpad files were deleted by a CO.RA.PAN cleanup (all reproducible).
* A list `.remove` in `content_quality_7.py` broke the deletion-guard test; replaced by a list comprehension.

## 7. Verification

| check | result |
|---|---|
| new tests: `test_body_components` 5, `test_content_quality_7` 5, `test_qualification_import` 34 | pass |
| `tests/test_repository_contract.py` (after the registry, index and status rows) | 148 passed |
| full suite on the tree merged with `origin/main` (4d945f0), without `-x` | 2730 passed, 20 skipped, 0 failed (11 min 38 s); no tracked file modified afterwards |
| an earlier full run with `-x` | stopped at the deletion-guard test (list `.remove`), fixed and re-run as above |

## 8. Closing facts

State at the time of writing (the order is: commit, merge, push, publish, remove the worktree last; the last step cannot be recorded in a file that
precedes it and is confirmed in the operator message):

* **Report published on `main`:** with `scripts/publish_run_report.py` (status PARTIAL, ref `sci/source-requalification-2026-12-19`); a report on `main` is not a merge.
* **Committed on:** branch `sci/source-requalification-2026-12-19` (created from `main` b2530ad; `origin/main` 4d945f0 merged into it, no conflict beyond the suite manifest, resolved by keeping both sets).
* **Merged into `main`:** yes, as a normal merge commit (no force, no history rewrite). Merged content: development candidates and tests, the sealed reference and result documents, CPD-0066, the
  qualification import design and builder. **Not** merged as an effect: no hold lifted, no adoption, no production default changed.
* **Pushed:** `main` and the branch, without force.
* **Worktree removed:** `scripts/worktree_closure.py remove` as the last step (HEAD in `main` and in a remote-tracking ref, report on `main`).
