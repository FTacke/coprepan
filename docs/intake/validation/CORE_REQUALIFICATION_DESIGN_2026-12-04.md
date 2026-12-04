# Independent requalification of `content-quality/5` — design (CPD-0050)

**Status: DESIGN, frozen with the commit that adds it; NOT RUN. The protected reserve is not opened** — it is opened only after
the operator approves *this* design (brief of 2026-12-04, §4). Freeze record:
[`CORE_REQUALIFICATION_FREEZE_2026-12-04.json`](CORE_REQUALIFICATION_FREEZE_2026-12-04.json) (code and rule digests).

## 1. What is measured

`content-quality/5` (CPD-0050) is `content-quality/4` plus the access rule Q2 (codebook §4.6) and two page classes. It was
written on the **development population** only, motivated by the *aggregate* error classes of the independent qualification
(CPD-0046: 8 false accepts in 127, 5 of them paid teasers). No holdout page or reference case was opened for it.

| Question | Estimand (per outlet equal weight, as CPD-0046; document-weighted beside it) |
|---|---|
| Q-1 remaining false accepts | share of reference `no` among `/5` ACCEPT, paired with `/4` on the same cases |
| Q-2 new false rejects | share of reference `yes` that `/5` REJECTs and `/4` accepted |
| Q-3 loss to UNSURE | share of reference `yes` that `/5` makes UNSURE (not admitted): the price of the interim rule |
| Q-4 paid articles | of the cases whose reference is `no` **because of access** (teaser, truncated paid text, paywall): share `/5` does not accept |
| Q-5 contradictory markup | the cases whose page declares `isAccessibleForFree: false`: reference `yes` / `no` / `unsure` against `/5` |
| Q-6 effect on the BODY population | share of reference-`yes` BODY words that remain in positive CORE under `/5` vs `/4` |

## 2. Data: the smallest independent sample that answers it

**The protected reserve of the holdout** (CPD-0046 §4): 154 documents, replicates 3–4 of the 2026-11-28 holdout acquisition,
fetch ids only in the sealed package design (outside git). It is independent of `/5`: never materialised, annotated or evaluated,
and drawn by the same frozen design as the primary cases (78 outlets, one stratum per outlet). No other independent, authorised
evidence exists (the primary holdout cases are spent for `/5`: they motivated it); a new acquisition needs publisher requests,
which this run may not make.

- **Size.** All 154. A subsample would leave outlets without a case; the per-outlet design is what makes the estimate an
  outlet-weighted one. With about 125 accepted cases the 95 % interval of a false-accept share near 3–6 % is about ±3–4 points.
- **Fallback.** If the operator prefers to keep the reserve, the same design applies unchanged to a new acquisition of 2 items
  per qualified outlet (about 156 documents, a later run with an acquisition authorisation).

## 3. Reference

The agent-reference workflow qualified by CPD-0046 (`agent-annotator/2`, `agent-reference-packet/v2`, two annotators of
different models in fresh contexts, adjudication bundles, the compact workflow), **unchanged**, with codebook v2 §4.6 (Q2) as the
CORE rule. Packets carry the page's stated access statements (`isAccessibleForFree`, as CPD-0046 built them) and never a machine
output. An expert check: 20 random clear cases of the CORE question, and **every** case whose reference CORE differs between the
two annotators or whose page declares the article not free (targeted). Gate as CPD-0046 (0 material errors in the 20 random
cases). Agent references are never human gold.

## 4. Order (no step reads what a later step decides)

1. The operator approves this design (and so the opening of the reserve for it).
2. The reserve's packages are materialised (`prepare-holdout --materialise` for replicates 3–4), the references built, checked
   and sealed — **before** any prediction.
3. Predictions of `/4` and `/5` (with `article_html/0.4.2`, `access-features/1`) on the sealed cases; code and rules as frozen.
4. Scoring with `gold_score` / `survey_stats` (design-based, outlets as strata), Q-1 … Q-6, every changed case listed.

## 5. Decision rule (fixed now; net utility, no generic floor)

Count paired changes on reference-decided cases:

- **corrections** — reference `no` (or `unsure`) that `/4` accepted and `/5` does not;
- **harms** — reference `yes` that `/4` accepted and `/5` rejects (REJECT; a harm class of its own);
- **withheld** — reference `yes` that `/5` makes UNSURE (not a harm, a cost; reported per outlet).

`/5` is recommended for adoption when corrections exceed harms and no new class of harm appears (a reason of `/5` that rejects
reference-`yes` pages systematically). The withheld cost is the operator's to weigh (CPD-0050 *Not decided here*): it is the price
of not admitting pages whose free access is not evident, and it falls on a few outlets that mark every page not free.

## 6. Known from development (not a result)

On the 4,759 development pages ([study](../quality/core_repair_study_2026-12-04.json)): of 4,075 `/4` accepts, 3,428 stay ACCEPT
(84.1 %), 48 become REJECT (47 paid teasers with a visible wall, 1 index page), 599 UNSURE (a not-free declaration without a
visible wall), concentrated in seven outlets that mark every page not free (`es_el_mundo`, `cr_la_nacion`, `es_el_correo`,
`ar_perfil`, `es_abc`, `uy_ladiaria`, `co_semana`). These are development measurements of what the rule does, not of whether it
is right.
