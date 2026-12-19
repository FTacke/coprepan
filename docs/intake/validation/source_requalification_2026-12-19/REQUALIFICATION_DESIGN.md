# Targeted requalification of two deferred sources (`source-requalification/1`)

**Status: FROZEN with the commit that adds it, before any fresh page of this design is read, annotated or predicted.**
Authority: operator brief of 2026-12-19 (Session E, "Scientific Source Requalification & Intake Readiness", §2, §3, §5, §6);
[CPD-0048](../../../decisions/CPD-0048_scientific-adoption-of-the-body-extraction-and-deferrals.md) §3 (a deferral is lifted by "a repaired
version with its regression and an independent requalification"); [CPD-0045](../../../decisions/CPD-0045_typed-text-stock-agent-references-baea-and-source-maintenance.md)
(agent references, never human gold); [CPD-0057](../../../decisions/CPD-0057_adoption-of-content-quality-5-free-reading-quotas-publication-date-and-processing-2.md)
(`content-quality/5`, free reading quotas); [`autonomous-reference-control/1`](../AUTONOMOUS_REFERENCE_CONTROL_1.md) (what an agent control is and is not).
No publisher request is made by this design. No human gold exists for either outlet; every reference below is an agent reference,
agent-controlled, one model family, **not human-validated** (stated limitation).

## 1. What is requalified

| Outlet | Hold | Reason of the hold | Question |
|---|---|---|---|
| `co_el_nuevo_siglo` | `SH-2026-12-04-1` | BODY recall 69.6 %, precision 63.5 % on its two qualification cases | does a repaired BODY extraction reach the soft-warning thresholds on fresh documents? |
| `cr_la_nacion` | `SH-2026-12-04-2` | two paid teasers accepted as CORE; BODY precision 84.2 % | (a) BODY on fresh documents, (b) does the CORE decision accept a page that the reference calls not CORE? |

Not requalified here: `content-quality/6` (it rests on a live access check that this run may not repeat; no stored-page
reference can test it), any other outlet, any new outlet.

## 2. Populations (ids only in the repository; page text stays outside it)

- **Frame** per outlet: its documents in the scientific ledger (`<ws>/scientific/processing.jsonl`: admitted, verified, preserved), from no run listed in
  `config/validation/holdout_runs.json`, in no development population (`development_population_2026-11-16.json`) and in no earlier control. Frame sizes and
  strata are in [`SAMPLE_DESIGN.json`](SAMPLE_DESIGN.json).
- **Fresh set** (the requalification): drawn first, seed `20261219`, per stratum without replacement, sorted by fetch id, **not opened by the repairer** before
  the repair is committed: `co_el_nuevo_siglo` 20 documents at random; `cr_la_nacion` 32 documents in four strata of the page's own access class
  (`content_restrictions.content_code` of the Arc page state, read from the stored page by a pattern fixed before the draw): free 10, metered 12, premium 6,
  register 4. The strata of `cr_la_nacion` are a **non-probability** component for CORE (they exist to test the accept decision on every access class);
  BODY measures are word-weighted over the cases as drawn, not population estimates.
- **Development set**: 16 further documents per outlet (seed `20261220`, from the frame minus the fresh set) plus the one `cr_la_nacion` page the lead read
  before the draw. The repairer may read these and every other stored page outside the fresh set. The structural statistics of the access class over the whole frame
  were computed before the draw (declared here: they inform the class list, not any label).
- The frame statistics and the fresh-set digest (`fresh_sha256` per outlet in `SAMPLE_DESIGN.json`) are committed with this file.

## 3. Reference

Per fresh case, `agent-annotator/2` instructions with the codebook `gold-body-codebook/3` point 4.6 (free reading quota) on the packet of
`agent-reference-packet/v2` (`gold_review.stated`: the page's own JSON-LD access statements are in its header). Annotator A: `claude-sonnet-5-5` in a fresh context;
annotator B: a second fresh context with a different effort setting (not a different model: stated limitation). Triggers and adjudication by `claude-opus-5-5`
as in `agent_reference.py` (X/Y blind). The sealed reference is committed **before** any prediction is computed. Nothing from a candidate, a layer or a
machine decision enters a packet.

## 4. Candidate and baseline

Baseline = the adopted `article_html/0.4.2` + `content-quality/5` + the outlet's current decision. Candidate = the repaired versions committed before the
fresh set is opened (named in the run report with their commit). Predictions are computed once, from the committed reference.

## 5. Lift criteria (fixed here, not changed after the fresh set is seen)

An outlet's hold is closed **only if all hold** on its fresh set:

- **L1 BODY.** Word-weighted recall ≥ 0.90 **and** precision ≥ 0.90 of the candidate against the sealed reference (the thresholds that defined a failing case in the
  soft warning of CPD-0046), and at most 25 % of the cases fail (a case fails with recall < 0.90 or contamination > 10 % of its included BODY).
- **L2 Regression.** The repaired extraction changes no BODY block of any stored development-population page outside the repaired outlets, and the full test suite
  passes. Any difference elsewhere is reported by outlet; it blocks the adoption of the version until read.
- **L3 CORE.** Among fresh pages that the candidate CORE decision accepts, the reference calls none `no`; and the decision never accepts a page of a stratum
  the reference rejects (counted per class). False rejects among reference `yes` are reported, not gated.
- **L4 Not evidence.** A pass closes the deferral under the brief's authority; it does not claim human validation, a release or an unseen-outlet transfer.

If any criterion fails, the hold **stays** and the result is reported as a measured negative.

## 6. Out of scope

No reprocessing of any document: after a closed hold the regular tick processes what is admitted from then on; the existing held rows are listed, not rewritten.
No new acquisition, no change of any plan, authorisation or policy.
