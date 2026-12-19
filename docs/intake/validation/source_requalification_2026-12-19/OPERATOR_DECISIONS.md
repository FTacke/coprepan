# Operator decisions still open after the requalification of 2026-12-19

Only what cannot be settled by evidence or by the brief's own authority. Everything else in this run was decided by the frozen criteria and is in
[`REQUALIFICATION_RESULT.md`](REQUALIFICATION_RESULT.md) and [CPD-0066](../../../decisions/CPD-0066_source-requalification-of-co-el-nuevo-siglo-and-cr-la-nacion.md).

## D1 — `co_el_nuevo_siglo`: lift the scientific deferral `SH-2026-12-04-1`?

**Evidence.** BODY of the candidate `article_html/0.4.3` on 20 fresh pages against a two-annotator, adjudicated agent reference: recall **1.000** (adopted `0.4.2`: 0.679, 18 of 20 cases failing),
precision 0.992, 0 failing cases; 4,716 of 4,759 development pages of the other outlets unchanged (the 43 that differ are all of this outlet and `cr_la_nacion`). CORE: the reference calls 18 pages
`yes` and 2 `no` (an unlabelled single-operator betting advertorial; a page whose stored text breaks off mid-sentence); `/5` accepts all 20.

**Question.** The frozen criterion L3 ("no accepted page that the reference calls `no`") is not met, though neither case is of the repaired path and 2 of 20 is within the error rate measured for `/5` on
all outlets (3.3 % of accepted pages, wide interval at n = 20). Do you accept the BODY evidence (L1, L2) and treat the two as the ordinary CORE error?

**Recommendation: yes — lift, but only together with a production switch.** Today the extractor is fixed to `0.4.2` in `adoption`, `scientific_processing`, `scientific_stock` and the CSD press
(which re-extracts on its own with `0.4.2`); lifting without a per-outlet switch would admit the defective BODY of this outlet into the stock. The switch is a coordinated change with the Dataset/CSD sessions
(a small `extractor_for(outlet)` plus the CSD press constants), not built here.

## D2 — `cr_la_nacion`: adopt `content-quality/7` as the CORE rule and lift `SH-2026-12-04-2`?

**Evidence.** The page's own access class settles access: 0 of 22 `metered`/`premium`/`register` pages were accepted by `/5`, and the independent annotators judged none of 12 `metered` pages CORE.
The accepted `free`-class pages: 5 `yes`, 5 `no` — all five `no` are `/brandvoice/` paid content, which `/5` accepts. `/7` rejects `premium` and `register` outright and, with the brand-content address
rule (derived from this finding, so **not tested by it**), accepts exactly the 5 `yes`. The outlet's real yield is about 18 documents of 1,034.

**Question.** Adopt `/7` (platform class + brand-content rule) after it passes its own untouched test — or leave the outlet held and stop planning acquisition on it?

**Recommendation: leave the hold and plan nothing on this outlet; adopt `/7` only if a wider need appears** (the same address rule can be a general `/5` successor). The yield does not justify a CORE-rule adoption for one outlet.

## D3 — Admission of the qualification articles (`qa-1`, `qa-2`, `qr-1`) into regular processing

**Evidence.** [`qualification_import_design_2026-12-19.md`](../../qualification_import_design_2026-12-19.md): a builder renders closed `exchange/v1` units from verified, preserved runs; nothing is written to the workspace.
The `DOA-2026-12-17-*` records authorise the requests, not scientific processing, so any unit is refused today. Measured: 18 items deliverable now, 30 waiting for `qr-1`, 18 pending (`qr-1` cannot be a unit before they are promoted).

**Question.** Does the commission cover scientific processing of these three runs, and under which authorisation form (the existing `DELEGATED_INTAKE_AUTHORIZATION` record kind or a new one)? The exchange owner must also say whether `plan_sha256` may carry the baseline digest and whether the ledger suffices as verification.

**Recommendation: yes, via an ordinary `DELEGATED_INTAKE_AUTHORIZATION` record naming the three runs once `qr-1` is fully promoted** — at most 66 articles of eleven outlets (18 now, 48 after `qr-1`) is small; the older canaries (before 2026-12-08) stay out, as that would be a backfill.

Not asked: `metered_counts_as_free` (stays off — the evidence is against it); `/6` (stays unqualified: it rests on a live access check that cannot be repeated and no stored page can test it).

## Update of the second run (2026-12-19, access detection consolidation, CPD-0067)

D1 and D2 are unchanged: the new signals (betting advertorial, brand-content disclosure sentence, truncated tail) are development signals without an unexposed positive case and do not move L3.

**D3 is narrower now.** The operator brief of the second run approves the admission of the three runs in principle, so the question "does the commission cover it" is answered. What remains is
the form of the authorisation record (existing kind bent, or a new kind), `plan_sha256` and the `verification` evidence: [`qualification_import_design_amendment_1_2026-12-19.md`](../../qualification_import_design_amendment_1_2026-12-19.md) §2 (B1-B3). `qr-1` waits for the weekday `preserve-deferred` run.

**D4 (new): a rendered live access observation for `uy_ladiaria`, `es_el_mundo`, `mx_noroeste`?** Not done under the brief: its limit of 18 transport requests per outlet buys about one rendered page (274 requests for 16 pages on 2026-12-07, 17.1 on average, 21 to 55 for a first load), and one page cannot show a meter or reader-state wall. If the observation is wanted, the operator has to set a budget that covers several pages per outlet and a design that reads a meter (repeated visits of one browser profile). **Recommendation: only for `uy_ladiaria`** (1,332 held documents; the others are 397 and 18, and the class statement of `es_el_mundo` is a constant) and only after the policy question is answered that an article readable within a free quota or after a free account counts (CPD-0057 section 4.6 says quota yes; `metered_counts_as_free` stays off today). Without it the three outlets stay `UNSURE`: the expected CORE gain of any offline rule is 0 documents ([result](../../quality/access_consolidation_2026-12-19/ACCESS_CONSOLIDATION_RESULT.md) section 6).

Not an operator decision but open for Session D: M1 (publish trigger when a pack failed to derive) and M2 (stock freshness gate not applied to `intake-controller/6`), see the result section 5; for the Dataset/CSD sessions: a per-outlet extractor switch and a scope-version rule (result section 4).
