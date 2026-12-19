# CPD-0067 — Access detection consolidation: no CORE version adopted, page signals recorded, the qualification import prepared

| Field | Value |
|---|---|
| Date | 2026-12-19 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | nothing in production changes. `src/coprepan/page_signals.py` holds development signals in **no** ruleset; `content-quality/5` and `article_html/0.4.2` stay adopted and byte-identical; `/6` stays unqualified, `/7` and `article_html/0.4.3` stay candidates; the holds `SH-2026-12-04-1/-2` stay. **Debt / not done:** no live observation (not feasible at the brief's budget); no independent test panel (no rule that one could test); the qualification import still lacks its authorisation record; no per-outlet extractor switch. |
| Decided by | the operator's brief of 2026-12-19 (Session E, second run: access detection, the two held outlets, the qualification runs, production readiness); its own rules: no lowering of gates, no new CORE version activated on technical tests alone, holds until an explicitly reasoned release |
| Kind | diagnosis · development signals · recommendation |
| Execution | `src/coprepan/page_signals.py`, `tests/test_page_signals.py` |
| Builds on / amends | CPD-0054 (`/6`, the 2026-12-07 access check), CPD-0057 (`/5`, §4.6), CPD-0066 (requalification, `/7`, `0.4.3`), CPD-0065 (asynchronous preservation) |
| Does not change | `config/monitoring/source_holds.json`, any adoption, stock, ledger, unit or workspace file |
| Run report | [`2026-12-19 access consolidation`](../agent-runs/2026-12-19_coprepan-access-detection-consolidation.md) |
| Evidence | [`access_consolidation_2026-12-19/`](../intake/quality/access_consolidation_2026-12-19/ACCESS_CONSOLIDATION_RESULT.md), [`qualification_import_design_amendment_1_2026-12-19.md`](../intake/qualification_import_design_amendment_1_2026-12-19.md) |

## Context

Three outlets lose yield to access classification: `uy_ladiaria` (1,332 documents `UNSURE`), `es_el_mundo` (397 `UNSURE`, 16 false `paid_teaser` rejections) and `mx_noroeste` (18 of 21 `UNSURE`). The brief asked
for the causes from preserved evidence and for qualified improvements, preferring the existing candidates `/6` and `/7` to a new variant, and it lets a narrowly bounded live observation (18 transport requests per outlet) happen
only after a formal authorisation, otherwise the offline scope is to be completed.

## Decision

1. **The live observation is not made.** Its budget is below one rendered page (274 requests for 16 pages on 2026-12-07, 17.1 on average), a plain request shows only what the pack already holds, and complete stored text is no
   evidence of free access. The offline scope was completed.
2. **No CORE version is adopted, and no new variant was built.** Offline, the stored pages decide: for `uy_ladiaria` only the positive class (7 of 1,428 pages state "Artículo libre" in three agreeing places; the 3 ledger accepts
   among them already pass `/5`); for `es_el_mundo` nothing (three agreeing statements that are identical on all 507 pages, including 64 `NLPremium` pages); for `mx_noroeste` nothing (the publisher states "not free" on all 18,
   the paywall is an external object that is not stored). The expected additional CORE yield of any defensible offline rule is **0 documents**. `/6` stays unqualified, `/7` a candidate.
3. **Development signals are recorded as functions in no ruleset** (`page_signals`): `short` without the stated end (`es_el_mundo`, 17 of 507 pages REJECT → UNSURE), betting density (`co_el_nuevo_siglo`, 2 of 389), the brand-content
   disclosure sentence (`cr_la_nacion`, 15 pages), a truncated tail (routes to `UNSURE` only), the "libre" class of `uy_ladiaria`, the premium markers of `es_el_mundo`. Each was derived on the pages it is measured on, for most of them no
   unexposed positive case exists, so none is qualified and the holds do not move.
4. **The extractor and CORE pins** (adoption, processing, stock, export, CSD press, scope) have no per-outlet switch; a `0.4.3` row would be refused by the replay checks. The switch and a scope-version rule are a Dataset/CSD decision.
5. **Production consistency:** batchwise scientific processing is consistent with the asynchronous preservation (units only after `RAW_PRESERVED` and sealed packs, written whole, incremental and idempotent); two points for Session D (publish
   trigger when a derive failed; stock freshness gate for `/6` plans).
6. **Qualification articles:** the operator approves the admission of `qa-1`, `qa-2`, `qr-1` in principle; the authorisation record is not created because its form is a contract decision (amendment 1, B1–B3).

## Alternatives considered

- Reading `abierto` (`es_el_mundo`) or the declared-not-free-but-complete page (`uy_ladiaria`) as free: up to 482 and 1,332 additional accepts on evidence that does not discriminate or has shown walls (2 of 3 `not libre` pages withheld live). Refused.
- A plain-HTTP "access check" with the brief's 18 requests per outlet: shows the stored bytes again. Refused as no evidence.
- A new `content-quality/8` that bundles the signals: refused; the brief asks not to develop a further variant needlessly, and nothing here is qualified.
- Writing the authorisation record by filling the existing kind's `plan`/`ceilings` with placeholders: refused (authorisation semantics).

## Not decided here

- Whether a rendered live observation is wanted, with which budget and meter design (D4); whether an article readable within a free quota or after a free account counts (the switch `metered_counts_as_free` stays off).
- The lift of either hold (D1, D2) and a per-outlet extractor switch with a scope-version rule (Dataset/CSD sessions).
- The form of the authorisation record for the qualification import, `plan_sha256` and the `verification` evidence (amendment 1, B1–B3); the older canaries (a backfill).
- Session D's two points: the idle-tail publish trigger when a pack failed to derive, and the stock freshness gate for `/6` plans.

## Consequences

Nothing changes for the stock, the CSD or the next intake plan. `cr_la_nacion` and `co_el_nuevo_siglo` stay out of plans. The open decisions are D1–D4 in the requalification folder's `OPERATOR_DECISIONS.md` and the two points for Session D.
