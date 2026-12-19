# Result of the targeted requalification of `co_el_nuevo_siglo` and `cr_la_nacion` (2026-12-19)

Design: [`REQUALIFICATION_DESIGN.md`](REQUALIFICATION_DESIGN.md) with [amendment 1](REQUALIFICATION_DESIGN_AMENDMENT_1.md), frozen before any
fresh page was opened. Sample: [`SAMPLE_DESIGN.json`](SAMPLE_DESIGN.json) (52 fresh documents: 20 `co_el_nuevo_siglo`, 32 `cr_la_nacion` in
four strata of the page's own access class). Reference: [`REFERENCE_2026-12-19.json`](REFERENCE_2026-12-19.json) (sealed, committed `8a34d9e` before any
prediction). Results: [frozen candidate](RESULT_FROZEN_CANDIDATE_2026-12-19.json), [post-hoc with the brand-content rule](RESULT_POSTHOC_BRANDVOICE_2026-12-19.json),
[L2 regression](L2_REGRESSION_2026-12-19.json). **The reference is an agent reference, not human gold** (CPD-0045).

## Verdict per criterion (the criteria as frozen)

| | `co_el_nuevo_siglo` (SH-2026-12-04-1) | `cr_la_nacion` (SH-2026-12-04-2) |
|---|---|---|
| **L1 BODY** (recall ≥ 0.90, precision ≥ 0.90, ≤ 25 % failing cases) | **met** — candidate `0.4.3`: recall 1.000, precision 0.992, 0 of 20 cases failing. Adopted `0.4.2` on the same pages: recall **0.679**, precision 0.991, **18 of 20** failing | **met** — candidate: recall 0.9994, precision 0.982, 0 of 32 failing. Adopted `0.4.2`: 0.9996 / 0.972, 1 of 32 failing (it already met L1) |
| **L2 regression** (no BODY change on development pages of other outlets; full suite) | **met** — 4,759 development pages compared: 4,716 identical; the 43 that differ are all pages of these two outlets. (A first, broader version of the rule changed 154 pages of other outlets, was withdrawn, and was never run on a fresh page.) Full suite: see the run report | same |
| **L3 CORE** (no accepted page that the reference calls `no`; no accepted stratum the reference rejects) | **not met** — both rule sets accept all 20; the reference calls 2 of them `no`: one unlabelled single-operator betting advertorial, one page whose stored text breaks off mid-sentence. Neither is a fault of the extraction. | **not met by the frozen candidate** — 5 of the 10 `free`-class pages it accepts are `/brandvoice/` paid content that both annotators called sponsored (`content-quality/5` accepts them as well). No `metered`, `premium` or `register` page is accepted by `/5` or by `/7` |
| Hold | **stays** (frozen rule: any criterion failing) | **stays** |

"Met only post hoc" is not "met": the brand-content address rule in `content-quality/7` was derived from this very finding. With it, the 32 fresh
pages give 5 accepted, all reference `yes`, and 0 false accepts — **not evidence**, because the fresh set made the rule. An untouched confirmation set
(the remaining `free`-class pages, fewer than 15) was not drawn: a closure would need `/7` adopted in production, which no rule here can do.

## What the independent annotators say about access (the brief's question)

| class (page's own field) | pages | reference `yes` | `no` | `unsure` | `/5` | `/7` |
|---|---:|---:|---:|---:|---|---|
| `free` | 10 | 5 | 5 (all `/brandvoice/`) | 0 | accepts all 10 | accepts the 5 `yes` (post hoc) |
| `metered` | 12 | **0** | 10 | 2 | 11 `UNSURE`, 1 `REJECT` | same; **switch on would accept 9 `no` + 2 `unsure`** |
| `premium` | 6 | 0 | 6 | 0 | 5 `UNSURE`, 1 `REJECT` | 6 `REJECT` (`platform_premium`) |
| `register` | 4 | 0 | 4 | 0 | 2 `UNSURE`, 2 `REJECT` | 4 `REJECT` (`registration_required`) |

The article text of metered, premium and register pages sits in segments the stored page marks hidden; the annotators, applying codebook §4.6 to the stored page and the page's own
class, did not find free reading evident in any of the 12 metered pages. So the question "may `metered` count as free within the quota?" has an answer in the evidence: **no
metered page of this sample was CORE** — the switch (`metered_counts_as_free`) stays off, and there is nothing for the operator to turn on. (This is a sample of 12 of 721 and
agent judgement of stored pages; it is not an observation of what a reader sees.)

Consequence for yield (not a defect): of the stored `cr_la_nacion` pages, 35 are `free` class and 15 of those are `/brandvoice/`; the outlet's CORE yield under `/5` is 33 accepted
of 1,034 documents, of which 15 are sponsored. The real yield of `cr_la_nacion` is about 18 documents.

## Process, as it happened (deviations declared)

- Annotators: Sonnet, role A at effort medium and role B at effort high, **one fresh context per batch of four cases** (the design said per case); several role B agents and
  one adjudicator read the identical frozen instructions only for the first case of their batch. Both are the same model family. Opus adjudicators (blind to every rule output), batches of six cases.
- 10 of 104 annotation files were refused by the validator (character offsets of credit spans out of range; one doubt with a non-codebook option) and were corrected by the same agent with the
  validator's message and, twice, the segment's length; three credit spans were dropped instead. No CORE answer or label judgement was changed after a refusal.
- 55 adjudicated items, 0 escalated, 0 pending operator questions. CORE items routed to the adjudicator (disagreement, or `unsure` from both): `C002`, `C004`, `C018`, `C023`, `C027`, `K018`.
- The candidate CORE columns are page-level (`content-quality` assessed page by page); corpus-level duplicate and template rules are not applied and not claimed.
- Reading statistics over all 3,447 stored pages of the four outlets, fresh pages included, were computed before the draw (declared in the design).
