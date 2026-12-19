# 2026-12-19 — CO.PRE.PAN access-detection consolidation and scientific readiness for the next larger acquisition (Session E, second run)

```text
Status:              PARTIAL. The offline scope is complete; no CORE version is adopted and no hold is lifted; the narrowly bounded live
                     observation was NOT made (its budget buys about one rendered page); the qualification import is approved in principle
                     but its authorisation record is blocked on a form decision.
                     It does not claim: that any access rule is qualified (none could be tested: no independent reference exists for what a
                     reader sees); that the signals of page_signals.py are validated (each was derived on the pages it is measured on); that
                     the expected CORE yield improves (the defensible offline gain is 0 documents); that the extractor switch exists.
run_started_at:      2026-12-19 (Europe/Berlin), after the first Session E run of the same day; first clock reading kept
run_ended_at:        2026-12-19, see the merge commit
timezone:            Europe/Berlin
Kind:                diagnosis + development signals + documentation
EXTERNAL_API_USAGE = NONE (no external API; the study agents were Claude subagents of this workflow, run locally).
                     Publisher requests: NONE. No crawl, feed, sitemap fetch, no authorisation record created. Workspace: read only.
                     No unit, ledger row, stock row or hold changed.
Branch / worktree:   sci/access-consolidation-2026-12-19, worktrees/coprepan/access-consolidation
```

## 1. Brief

Consolidation run before the next larger acquisition: (2) the yield losses of `uy_ladiaria` (about 1,332 held), `es_el_mundo` (unclear access, false teaser detection) and `mx_noroeste` (high `UNSURE` share) from preserved evidence,
check `content-quality/6` and `/7` instead of a new variant, "complete text in the HTML is no evidence of free access", a live observation of at most 18 transport requests per outlet (54 in all) only after a formal authorisation;
(3) the remaining misclassifications of `co_el_nuevo_siglo` and `cr_la_nacion` (advertising, incomplete articles), the extractor wiring into adoption, processing, stock and CSD, holds stay; (4) the three qualification runs (approved in principle);
(5) consistency with Session D's asynchronous preservation, quantified expected gain, adoption recommendation; (6) report, merge, push, worktree closure.

## 2. Result

* **No live observation.** The only measured cost of a rendering check is 17.1 transport requests per loaded page on average (274 for 16 pages on 2026-12-07; 21 to 55 for a first load): the brief's 18 per outlet observe about one page, which cannot show a meter or a reader-state wall;
  a plain request shows the bytes the pack holds. The offline scope was completed (decision D4 documents what a useful observation would need).
* **Causes** ([result](../intake/quality/access_consolidation_2026-12-19/ACCESS_CONSOLIDATION_RESULT.md), four study reports beside it): the three outlets declare "not free" per page and show no wall in the stored copy, so `/5` has a declaration and nothing else (`access_unclear`) — correct, not a defect.
  `uy_ladiaria`: the only per-page statement is positive ("Artículo libre", 7 of 1,428 pages; the others are constant); of the 3 not-libre pages loaded live on 2026-12-07, 2 were withheld. `es_el_mundo`: three agreeing premium statements, identical on all 507 pages (64 tagged `NLPremium`).
  `mx_noroeste`: the publisher's own "not free" on all 18; the paywall is an external object that is not stored. **Expected additional CORE yield of a defensible offline rule: 0 documents.** The upper bounds (1,332 / 397 / 18) are shown with their risk, not recommended.
* **Repairable defect:** 17 false `paid_teaser` rejections of `es_el_mundo` (related-link blurbs inside the stated text): `page_signals.short_is_truncation` moves exactly those 17 of 507 pages REJECT → UNSURE, none to ACCEPT, synthetic teasers stay flagged. Not independently testable (no real truncated page in the set).
* **Held outlets:** unlabelled betting advertorial (`co_el_nuevo_siglo`, 2 of 389 pages), the platform's brand-content disclosure sentence (`cr_la_nacion`, 15 pages, 2 beyond the address rule), truncated tails (route to `UNSURE` only). Development signals, no unexposed positive case, **holds stay**.
* **No CORE version adopted, no new variant** (`/6` unqualified, `/7` candidate). The signals are functions in no ruleset (`src/coprepan/page_signals.py`, 8 tests).
* **Extractor pins:** one extractor and one CORE rule everywhere, no per-outlet switch; a `0.4.3` row would be refused by the replay checks; the switch touches six places plus a scope-version decision for the CSD sessions (result §4, with file:line).
* **Production consistency with the asynchronous preservation:** consistent (units only after `RAW_PRESERVED` and sealed packs, written whole, incremental, idempotent, the press re-checks digest and authorisation). For Session D: M1 (publish trigger when a pack failed to derive: latency only) and M2 (`intake_operator.py:365` applies the stock freshness gate to `intake-controller/5` only).
* **Qualification articles:** approved in principle by the brief. Authorisation record **not created**: its form is a contract decision (existing kind bent or a new kind, `plan_sha256`, `verification` evidence); [amendment 1](../intake/qualification_import_design_amendment_1_2026-12-19.md) names B1–B4 and prepares the draft. `qr-1` waits for the weekday `preserve-deferred`. Census unchanged: 18 deliverable, 30 waiting, 18 pending.
* **Decision record:** [CPD-0067](../decisions/CPD-0067_access-detection-consolidation-no-core-version-adopted.md), `ACTIVE_WITH_VALIDATION_DEBT`.

## 3. Readiness (scope-bound)

| scope | verdict | reason / blocker |
|---|---|---|
| access detection `uy_ladiaria` | **BLOCKED** | stored bytes decide only the positive class; reader-state wall unobservable offline (D4) |
| access detection `es_el_mundo` | **PARTIAL** | false teaser rejections repairable (candidate signal), access class a constant |
| access detection `mx_noroeste` | **BLOCKED** | publisher declares "not free" on every stored page; paywall object not stored |
| `co_el_nuevo_siglo`, `cr_la_nacion` | **PARTIAL** | BODY candidates qualified (previous run); CORE leftovers have no testable rule; holds stay (D1, D2) |
| extractor wiring | **BLOCKED** (design) | no per-outlet switch; Dataset/CSD decision |
| asynchronous preservation consistency | **PASS** (read-only analysis) with M1, M2 for Session D | file:line evidence in the result; not run on the production share |
| qualification import | **PARTIAL** | design, builder and census ready; authorisation form (B1), `plan_sha256` (B2), verification evidence (B3), `qr-1` preservation (B4) |
| live observation | **NOT DONE** | budget below one page; no authorisation record created |

## 4. Open operator decisions

[`OPERATOR_DECISIONS.md`](../intake/validation/source_requalification_2026-12-19/OPERATOR_DECISIONS.md): **D1** (`co_el_nuevo_siglo` hold, with a per-outlet extractor switch), **D2** (`cr_la_nacion`), **D3** (narrower: the authorisation record form, B1–B3),
**D4** (a rendered observation for `uy_ladiaria` only, with a budget covering several pages and a meter design, after the free-quota policy question).

## 5. Method and deviations (declared)

* Five study subagents (Sonnet): `uy_ladiaria` at effort high, `es_el_mundo`, `mx_noroeste`, advertorial/truncation and the preservation-consistency read at effort medium. Their reports are development evidence; figures come from their scripts, which stay in the run scratch.
* No fresh independent panel was drawn: no rule exists that a panel could test against a reference that is independent of the stored markers. About 60 pages were opened individually by the agents and are development pages.
* The El Mundo change check was re-run by this session on the ported module and gives the same numbers as the prototype (17 → 0, 17 REJECT → UNSURE); the other signals were counted on the cached pages again (7 / 507 / 2 / 15).
* The subagent for the preservation consistency read code only; nothing was run against the production share, and a power failure of the workstation is not examined (the design says it is not qualified).
* Dates: 2026-12-19 is a Saturday; no maintenance or preservation step was triggered.

## 6. Verification

| check | result |
|---|---|
| new tests: `test_page_signals` 8 | pass |
| `tests/test_repository_contract.py` (with the registry, index, status rows and CPD-0067) | 148 passed |
| full suite on the branch (from `main` 1ebff1f), no `-x` | 2740 passed, 20 skipped, 0 failed (11 min 59 s); no tracked file modified afterwards |

## 7. Closing facts

State at the time of writing (order: commit, merge, push, publish, remove the worktree last; the last step is confirmed in the operator message):

* **Report published on `main`:** with `scripts/publish_run_report.py` (status PARTIAL, ref `sci/access-consolidation-2026-12-19`).
* **Committed on:** branch `sci/access-consolidation-2026-12-19` (from `main` 1ebff1f).
* **Merged into `main`:** yes, as a normal merge commit (no force). Merged content: `page_signals.py` and tests (in no ruleset), the study reports, the result, CPD-0067, amendment 1 and the registry/index/status entries. **Not** merged as an effect: no hold lifted, no adoption, no authorisation record, no production default changed.
* **Pushed:** `main` and the branch, without force.
* **Worktree removed:** `scripts/worktree_closure.py remove` as the last step.
