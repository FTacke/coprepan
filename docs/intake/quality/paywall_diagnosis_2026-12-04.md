# Paywall and access diagnosis, eight outlets (CPD-0052, brief 2026-12-04 §4)

Evidence: [`paywall_diagnosis_2026-12-04.json`](paywall_diagnosis_2026-12-04.json), produced offline by
[`scripts/study_paywall_diagnosis.py`](../../../scripts/study_paywall_diagnosis.py) on the **development population
2026-11-16 only** (no holdout, no reserve page was read for it). Counts and ratios only; no page text in git.

What was measured per outlet and per access statement (`isAccessibleForFree` of the page's JSON-LD): whether the statement is
constant over the outlet's pages (a site-wide policy) or varies (an article-level statement); the `hasPart` paywall selectors and
whether the marked element exists in the page; visible wall prompts; paywall technology named in scripts or classes; the BODY of
the qualified extractor against the stated `articleBody`; and the share of the stated body that is visible in the page view
(`docview.segments`, hidden segments excluded).

## Findings

| outlet | pages | statement | per page | paywall markup | stated body visible (median) | stated body mostly invisible | reading |
|---|---|---|---|---|---|---|---|
| es_abc | 82 | not_free 75, free 7 | varies | `.paywall` (75) | not_free 0.104, free 0.965 | 72 of 75 | article-level statement; text shipped in the HTML but hidden on not_free pages: a real wall |
| es_el_correo | 80 | not_free 76, free 4 | varies | `.paywall` (76) | not_free 0.127, free 1.0 | 76 of 76 | same as es_abc (same publisher group technology) |
| uy_el_observador | 63 | not_free 43, free 20 | varies | `.article-body` (43) | 0.982 | 0 | visible wall prompt on all 43 not_free pages: a real wall; REJECT of /5 stands |
| es_el_mundo | 81 | not_free 81 | constant | none | 1.0 | 0 | site-wide statement; full text visible on every page; the premium header class is on all pages and does not discriminate |
| co_semana | 78 | not_free 69, free 9 | varies | `.paywall` (69) | 0.938 / 0.953 | 0 | article-level statement, but the text is visible in the stored page in both groups |
| cr_la_nacion | 83 | not_free 82, free 1 | varies (1 page) | `.article-body-wrapper` (82) | 1.0 | 0 | stated body is a stub (extracted BODY median 13x the stated length); the visible text is complete in the stored page |
| uy_ladiaria | 70 | not_free 68, free 2 | varies | `.paywalled-content` (68) | no stated body | -- | the marked element holds the visible text; no stated body to compare |
| ar_perfil | 73 | not_free 73 | constant | `.supercontenedor` (67), `#app-body` (6) | no stated body | -- | site-wide statement; marked element absent in 67 of 73 pages |

The regex "fusion paywall" matches the publishing platform on every outlet and carries no information; "premium class" is
discriminating on no outlet.

## What this decides and what it does not

1. **es_abc, es_el_correo, uy_el_observador**: the development evidence supports the access repair of content-quality/5 (paid
   teaser / wall). For es_abc and es_el_correo, the full text is delivered in the HTML but hidden from the public reader; the
   stored page is not a public display of the article. No reclassification.
2. **es_el_mundo, ar_perfil**: the statement is site-wide (constant on all pages). A constant `not_free` is not evidence about
   the individual article. Where the full text is visible in the stored page (es_el_mundo), the statement alone does not show a
   wall. Whether the live page shows the text to an anonymous reader cannot be decided from the stored HTML: the wall, if any, is
   applied by client-side script after load.
3. **co_semana, cr_la_nacion, uy_ladiaria**: article-level statements whose text is nevertheless visible in the stored page. The
   stored HTML cannot tell whether a client-side wall hides it afterwards (metered or script-applied wall).
4. **No new candidate.** A rule "statement not free and stated body mostly invisible -> paid teaser" would only restate what /5
   already does for es_abc and es_el_correo. For the five unresolved outlets no rule can be derived from the stored pages
   without guessing, and a generous reclassification is excluded by the brief. content-quality/5 stays frozen; its
   requalification on the reserve (CPD-0052) decides /5 against /4 independently of this diagnosis.
5. Outlet and country effects: the unresolved outlets come from five countries (es, ar, co, cr, uy), so a wrong access reading
   would not be an outlet artefact only but could shift country shares. Under the interim rule (CPD-0050) their pages are not positive
   CORE where /5 does not accept them; the scoring on the reserve reports which outlets and countries lose positive CORE.

## Proposal: a minimal real access check (needs operator authorization; not performed)

The open question for the five outlets is one fact per page: *does an anonymous reader see the full text?* Only a rendering
check can answer it. Proposal for a single bounded authorization:

- **Scope**: 5 outlets (es_el_mundo, ar_perfil, co_semana, cr_la_nacion, uy_ladiaria) x 6 article URLs each = **30 page loads**,
  URLs drawn from the development population (seed recorded before the draw), never holdout or reserve URLs.
- **Method**: one headless browser load per URL, no login, no cookies kept between outlets, no consent automation beyond what
  is needed to see the page, default robots and terms check; record only: visible word count after load and after 10 s, presence
  of a wall prompt, the access statement; screenshots stay outside git.
- **Rate**: one request at a time, at least 20 s between loads of the same outlet; total under 30 minutes; executed under the
  existing acquisition gates as a separate, named run (not intake, not a crawl).
- **Use**: development evidence only. If a site-wide statement turns out to coexist with a free display, a content-quality/6
  candidate may be drafted on that evidence and must be qualified separately; nothing changes by the check itself.
- **Not included**: publisher requests, logins, any page of the holdout or reserve, any storage of page text in git.
