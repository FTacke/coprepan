# Qualification of `content-quality/9` and `article_html/0.4.4` — design, frozen before sampling (2026-12-25, CPD-0073)

Operator brief of 2026-12-25 (evening): qualify `content-quality/8` and `article_html/0.4.4` independently on real samples; a
targeted live observation of problem publishers (in particular Semana, La Nación, Perfil) is authorised; access rules stay
binding, nothing is circumvented; on success the improvements may be activated and the affected articles re-processed.

`content-quality/9` is `/8` plus the rules the quality screen of 2026-12-25 led to (module
[`content_quality_9.py`](../../../src/coprepan/content_quality_9.py)). The adopted rule stays `content-quality/5` until the
criteria below are applied.

## What is independent here, and what is not

- **Judges.** Reviewers are agents that did not write any rule and do not see any rule's verdict. They are AI reviewers: **no
  result of this design is a human validation.**
- **Documents.** For the access rule the documents were fetched after `/6` was written (fetched from 2026-12-12 on) and are not
  among the cases of the 2026-12-10 qualification. For every other rule **no unexposed document exists**: the rules were derived
  by screens over the whole stored corpus. Their samples are random, not held out.
- **Access.** Only the live observation can show it. It is an observation of one day.

## Samples

Change set: every fetch of the ledger (latest row), re-extracted with `article_html/0.4.2`, decided by `/5` and by `/9`,
page-level. Dates by `publication_date`, only pages published in the quarter of their acquisition. Samples are the first *n* by
`sha256("cq9-2026-12-25\n" + family + "\n" + fetch_id)`.

| stratum | frame | n | reviewers |
|---|---|--:|---|
| `access:<host>` (Semana, Perfil, La Nación AR) | fetched ≥ 2026-12-12, `/5` `UNSURE` for `access_unclear` alone, `/9` `ACCEPT` | 30 per host | two + adjudication, then live |
| `hidden` (El Observador) | `/5` not `ACCEPT`, `/9` `ACCEPT` | 30 | two + adjudication; 10 of them live |
| `exclude:<family>` | `/5` `ACCEPT`, `/9` not: paid section, gambling, notice, lottery, horoscope, exchange rate, weather, brand section | 20 (all if fewer) | one |
| `label:<label>` | `/5` `ACCEPT`, `/9` not, for a paid label alone | 10 (all if fewer) | one |
| `include:<kind>` | pages the three corrected false exclusions newly accept | 20 (all if fewer) | two + adjudication |
| `body044` | El Espectador pages whose BODY `article_html/0.4.4` changes | 40 | one, comparing both BODY versions |

## The questions a reviewer answers

From the stored page, blind to verdicts: is it an article of running prose that the outlet presents as its own editorial content
(codebook `gold-body-codebook/3`)? Is it advertising, sponsored or a brand's content? Is it a service listing (lottery numbers,
horoscope, rates, weather) rather than an article? Is the extracted BODY complete? For `body044`: is every added block part of
this article's text?

## Acceptance — applied per family, failing families are dropped, not repaired

| family | criterion |
|---|---|
| access host | 30 documents; content: at most 1 `no` and at most 3 `unsure`; live: all shown complete, no wall at any position of one sequence in one browser profile that is never reset (the criteria of CPD-0058) |
| `hidden` | content: at most 1 `no`, at most 3 `unsure`; live: none of the loaded pages withheld |
| `exclude:*` | at most 1 judged a genuine editorial article (at most 0 where n < 10) |
| `label:*` | at most 1 judged not paid content (at most 0 where n < 5) |
| `include:*` | at most 1 `no` |
| `body044` | at most 1 page with an added block that is not article text; no block removed on any changed page |

A host with fewer than 30 documents is **incomplete**, not passed. An unresolved or unobservable page is not a pass. Zero
withheld of 30 bounds the share of withheld documents at about 9.5 % (one-sided 95 %): no proof that a host never walls.

## Live observation

The instrument of the access checks of 2026-12-07 (`scripts/access_check.py`, unchanged), with the two extra wall phrases of
CPD-0058: headless Chromium, the browser's own user agent followed by the project's identity, robots read and obeyed (no research
override), one load at a time, at least 20 s between loads of one host, no login, nothing clicked but an ordinary consent. A
host's sequence stops at its first walled page, at an access control or at a robots refusal. Caps: 30 page loads per access
host, 10 for El Observador and 10 for El Espectador (are the opening paragraphs of 0.4.4 shown?); 110 loads and 3,000 transport
requests in all, 900 per access host, 300 for each of the other two; one block of at most 100 minutes.

## Amendment 1 — round 2 for La Nación AR (written after round 1, before its own sample)

Round 1, content: `access:www.lanacion.com.ar` failed (3 of 30 judged `no`, all daily city weather forecasts built from one
template). The family is repaired once and tested on a **disjoint** sample, as CPD-0060 did with its second control.

- Added rules, host `www.lanacion.com.ar` only: `weather_template_ln` (`/clima-en-...-hoy-cual-es-el-pronostico`) and
  `exchange_rate_template_ln` (`/economia/... -hoy-a-cuanto-cotiza | -hoy-precio-cotizacion`), both `service_page`.
- Sample: 30 documents of the access frame under the repaired rule, none of round 1, same salt with the stratum name
  `access2:www.lanacion.com.ar`, two blind reviewers as before, adjudication where they differ. Case files hold the full text.
- Exclusion check of the two new families: up to 20 pages each that `/5` accepts and the rules now reject, one reviewer.
- Criteria unchanged. A second failure is final: the host is not qualified.
- The live observation of round 1 stands for the access question (it asks what a reader is shown, not what kind of page it is).
