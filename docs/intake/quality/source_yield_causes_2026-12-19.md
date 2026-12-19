# Why these outlets give almost no scientific yield (read-only analysis, 2026-12-19)

> Written by a delegated analysis agent (Session E, CPD-0066) from stored evidence only; the scratch scripts `p1..p18.py` it names were not versioned (reproducible from the
> sources listed). One reading needs correcting by the requalification: for `cr_la_nacion` (not in this table) the per-page access class settles the question, see
> [`REQUALIFICATION_RESULT.md`](../validation/source_requalification_2026-12-19/REQUALIFICATION_RESULT.md). For `uy_ladiaria`, `es_el_mundo` and `mx_noroeste` the page states only
> "not free" without a class; the 1,332 + 397 + 18 `UNSURE` documents are not decided by stored bytes, and the requalification's metered finding (0 of 12 judged CORE) is
> evidence against reading a bare declaration as free, not a measurement of these outlets.

Data only from stored evidence: `scientific/processing.jsonl` (last row per fetch_id), the stock `scientific/stock/history/20261219T080432Z.json`,
`intake/in7-20261218-24h/{selection.jsonl,state.json,report/measurement.json,report/plan.json}`, `discovery/{candidates,qualifications,events}.jsonl`,
and stored pages re-extracted with `article_html/0.4.2` + `access-features/1` + `content-quality/5` (scratch `e7/an_all.jsonl`, `e7/an_new.jsonl`,
`e7/pages/`). Scripts: `e7/s2/p1..p18.py` (names below). "ws-words" = whitespace tokens of extracted BODY (approximate; the stock uses
`crosscorpus-token-denominator/v2`, so stock figures are quoted as stock). Nothing was changed or requested.

## 1. The mechanism behind (a), (b) and mx_noroeste: `content-quality/5` access rule

`access_decision` (src/coprepan/content_quality.py:314-358): page declares the article not free (JSON-LD `isAccessibleForFree:false` or `hasPart` marked not
free) and neither a visible wall prompt nor a BODY shorter than 90 % of the stated `articleBody` -> `access_unclear` (UNSURE) -> never positive CORE ->
`DONE_NOT_CORE`. If wall prompt or short BODY -> `paid_teaser` (REJECT). The code comment itself says several outlets mark every page so (CPD-0050).

| outlet | docs in ledger | DONE_ANNOTATED (stock words/docs) | UNSURE access_unclear | REJECT | pages declaring not-free | visible wall prompt hits | BODY complete? |
|---|---:|---|---:|---|---:|---:|---|
| uy_ladiaria | 1,352 | 3 (3,633 words) | 1,332 (+17 `too_short`, 1 `not_running_prose` also access_unclear) | 2 `too_short` | 1,421 of 1,428 stored pages (99.5 %), all with `hasPart cssSelector .paywalled-content` | 0 | median 748 ws-words (p10 313, p90 2,184); no stated `articleBody` exists, so no ratio |
| es_el_mundo | 420 | 2 (441 words) | 397 (+5 `too_short`) | 16 `paid_teaser` | 505 of 507 pages (99.6 %), no `hasPart` | 0 | median body 710 vs stated 714 ws-words (ratio median 1.0) |
| mx_noroeste (in7) | 21 | 1 (657 words) | 18 (+1 `too_short`) | 1 `too_short,live_coverage` | 19 of 21 (`hasPart .jupiter-paywall-content`; 2 pages state `true`) | 0 | median 278 ws-words on UNSURE docs; no stated body |

Sources: ledger counts `p6.py`; page features `e7/sum_access.py`, `p12.py`, `p14.py`, `p18.py`. Words behind the verdict (ws-words, `p14.py`): ladiaria 1,333,235 in
UNSURE docs vs 3,531 annotated; es_el_mundo 346,649 vs 440; mx_noroeste 7,702 vs 643.

### Is there a per-page access class (like cr_la_nacion's `content_code`)?
- **uy_ladiaria**: yes, but binary and almost constant. JSON-LD `isAccessibleForFree` is `"True"` on 7 of 1,428 pages (all columns/culture items; 4 ACCEPT, 3 REJECT `too_short`:
  the only 3 annotated + 2 short in the ledger) and `"False"` on 1,421 (`p13.py`, `p12.py`). The wrapper `<div class="article-body article-container paywalled-content">` is in
  every page, including the free ones (template constant, so it is not a class). No Piano/Arc/Zephr/Poool tag, no `Visibility`/`content_restrictions`/metered field.
  `LDUser.subscriber` is a client-side user variable, not an article class. "Suscribite" occurs only in the site header, "Exclusivo para suscriptores" only in the comments tooltip (`p7.py`, `p8.py`).
  Whether an anonymous reader gets this complete text (soft wall by script) is **unknown**; the stored HTML has the full text and no wall prompt.
- **es_el_mundo**: no per-page access field of the cr_la_nacion kind. `isAccessibleForFree:false` is site-wide (505/507). `data-ue-is-premium` is `false` on every page that has it (482) and
  absent on 25: a constant, not a class (`p9.py`). The only per-article premium signal is the keyword `NLPremium` in `keywords`/`news_keywords` on 64 of 507 pages (12.6 %): 63 UNSURE, 1 REJECT;
  its stored bodies are complete (median 1,048 ws-words vs stated 1,044). `ue-c-cover-content--is-premium` on 2 pages. Piano/cXense tags are present on all pages (loaded scripts, no per-page value).
  Meaning of `NLPremium` (paid vs free-with-registration) is not stated in the stored data: **unknown**.
- **mx_noroeste**: yes, binary: `isAccessibleForFree` `false` + `hasPart .jupiter-paywall-content` (an element present in the page) on 19/21; `true` on 2/21 (`p18.py`).

### es_el_mundo `paid_teaser` (16 docs) is not a teaser
Of 17 `paid_teaser` pages (507-page dump) 16 have no stated-body blocks and BODY = 80-89 % of the stated text (e.g. 657 vs 742). The words missing from BODY are inline "Leer mas"
related-link blurbs glued into the stated `articleBody` ("masCine. ...", "masLiga Endesa. ..."), positions 0.16-0.35 to 1.0; first/last-10 % tests: 15 of 15 analysable have the last missing word in the final 10 % (`p10.py`, `p11.py`).
Only 1 of the 17 carries `NLPremium`. So the `short` test (BODY < 0.9 x stated) fires on related-link text, not on a wall; visible wall hits are 0. Without it these 16 would be UNSURE like the others (same yield).

### What would repair it (described only, nothing applied)
| outlet | type | repair candidate | what it needs |
|---|---|---|---|
| uy_ladiaria, mx_noroeste | policy/codebook §4.6 | an operator decision on "publisher declares not free, complete text served, no wall shown": today UNSURE; only the 7 + 2 pages that state `true` are positive | operator decision; evidence about what an anonymous reader sees (a rendered-page check) is not in the stored bytes |
| es_el_mundo | policy + rule | same decision; plus the `NLPremium` keyword as the only separable class (64 pages) | operator decision; meaning of the keyword |
| es_el_mundo | rule/extractor | the `short` test counts inline related-link text of `articleBody` as missing BODY; 16 docs | a normalisation of stated text (rule change, not applied) |
| none of them | acquisition | not an acquisition problem: 1,332 + 397 + 18 complete pages already stored | - |

## 2. Newly qualified outlets in in7 (24 h): losses per outlet

Fetch -> document -> annotated, from `report/measurement.json` and `scientific/processing.jsonl`; "first listed" = discovery candidates first listed after 2026-12-17T23:23 (`p3.py`, `p2.py`).

| outlet | first listed in in7 | QUALIFIED by allow rule | selected / item requests | 2xx docs | DONE_ANNOTATED (stock) | dominant loss | cause |
|---|---:|---:|---:|---:|---|---|---|
| cr_el_observador | 30 | 26 (3 `/author`, 1 `/seccion` rejected) | 13 (6 tier new + 7 clarify) | 13 | 13 (8,040 words, 618/doc) | 13 qualified candidates never selected; 6 listed at first poll are undated | volume, not quality: all 13 ACCEPT. Single first-page listing channel; tier `clarify` is capped (3 per outlet-cycle, none in cycles 12-15). Exact per-candidate exclusion unknown without replaying the selector |
| mx_noroeste | 71 | 40 (rss) + 31 DEFERRED | 21 (all tier new, rss) | 21 | 1 (657 words) | 20 `DONE_NOT_CORE`: 18 UNSURE `access_unclear`, 2 REJECT (`too_short`) | access class (section 1): 19/21 declare not free. 31 section-page candidates `DEFERRED: listed_by_a_listing_channel_and_no_outlet_allow_rule` (no allow rule), 19 rss candidates `older_than_window` |
| sv_diario_el_mundo | 15 | 14 | 3 (clarify, cycle 18 only) | 3 | 3 (984 words) | 11 qualified never selected | listing only, undated, so tier `clarify`; budget for it appeared only in cycle 18 (`selection.jsonl`). Quality fine (3 ACCEPT) |
| uy_diario_cambio | 115 | 52 (63 rejected: `path_prefix /index.php`) | 4 (clarify; cycles 16, 18) | 4 | 0 | 4 `HELD_PUBLICATION_DATE` (`UNKNOWN`/`no_statement`) | the 4 stored pages carry no JSON-LD, no meta date, no `<time>`, no header date; only a visible "18 de diciembre" (same on all, looks like a site date widget). Also 121 `/index.php/<slug>` article-shaped candidates were rejected by the allow rule; 90 of them have a root-slug twin among QUALIFIED, 31 do not (`p17.py`) |
| uy_el_telegrafo | 23 (3 archive channels, 46 channel documents read, 7,171 entries listed) | 21 | 0 (selection 0) | 0 | 0 | listing never opened to items | channels are kind `archive`; the quarter-scope selector gives UNKNOWN to undated candidates and upgrades to `UNKNOWN_PLAUSIBLE/new_listing` only for kinds rss, atom, section_page (`quarter_intake.py:120-122`). Item URL `/2026/11/<slug>` carries year+month only, the path-date test needs a day (`quarter.py:46`). Replay `p16.py`: 22 UNKNOWN, 1 CURRENT (a day-archive page). So 0 requests. Fix class: rule/derivation (kind, month path) - not applied |
| pr_es_noticia | 4,015 (4,000 from the wp-sitemap index, 15 from `/category/blog/`) | 4,015 | 0 | 0 | 0 | 4,000 sitemap candidates `older_than_window` (UNKNOWN/EARLIER, never asked); 15 listing candidates not selected | 6 listed at first poll (undated -> UNKNOWN). 9 listed later (14:15-22:56 UTC) are `UNKNOWN_PLAUSIBLE/new_listing` (replay `p16.py`) hence tier `clarify`; none chosen: cycles 12-15 asked only tier new, cycle 16-17 one clarify in all, cycle 18 19 clarify for 7 other outlets. Why es_noticia was not among them: **unknown** (needs the selector replayed with the request log at that turn) |

Other facts: `uy_el_telegrafo` and `pr_es_noticia` have 0 refused or failed answers (46 and 40 channel documents all 200; no robots hold, `held: null`).
Cycles 9-11 asked no items at all (waited 16,549 s in all, `wave_in7..._accounting_2026-12-19.md`), hence no clarify/backlog for these outlets in the hours they were listed.
For cr_el_observador and uy_diario_cambio the dead "deep page" channels were disabled before in7 (`qa_repairs_2026-12-17.md`), so the listing is the only route.

## 3. Summary of causes by type
| type | outlets |
|---|---|
| publisher access declaration without a shown wall -> UNSURE (policy) | uy_ladiaria (1,332 docs), es_el_mundo (397), mx_noroeste (18) |
| rule/extractor false `paid_teaser` (related-link text in stated body) | es_el_mundo (16) |
| selection (quarter scope) never requests undated candidates of archive/sitemap channels | uy_el_telegrafo (21 qualified), pr_es_noticia (4,000 sitemap + clarify budget) |
| clarify tier budget (cycle budget zero in cycles 9-15) | cr_el_observador, sv_diario_el_mundo, uy_diario_cambio |
| no date statement in the page | uy_diario_cambio (4) |
| missing allow rule on the section channel | mx_noroeste (31) |

## 4. Not decidable from stored data (named evidence)
- Whether la diaria / El Mundo / Noroeste serve the complete text to an anonymous reader: a rendered, unauthenticated page comparison (not a stored byte question).
- Why pr_es_noticia / the 13 observador candidates lost the clarify draw: replay of `quarter_intake.outlet_queue` with the request log of cycles 12-18.
- Meaning of El Mundo `NLPremium`: publisher documentation or a labelled sample.
