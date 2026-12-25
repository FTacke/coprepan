# Access losses at leading outlets: causes, candidate repairs, open questions (2026-12-25)

**Status: study and candidates. Nothing is adopted, activated or re-processed.** The rule in force stays `content-quality/5`
(CPD-0057) on `article_html/0.4.2` (CPD-0048). The study read stored material only: no network, nothing written to the workspace.

## 1. Basis and limits

- **Ledger**: 65,715 fetches (last row per fetch), ending 2026-12-23. **Release**: `coprepan-csd-2026-12-22.001`, 47,091 documents.
- **Cause study**: every `access_unclear` and `paid_teaser` page of the 19 outlets that have `access_unclear` (11,466 pages)
  re-extracted from the sealed packs, plus up to 150 accepted pages per outlet (2,041). Hidden-text shares come from a sample of up
  to 40 loss pages per outlet; platform classes from the full population of the outlet concerned.
- **"Leading"** is not circulation or rank (the registry records neither). Outlets are ordered by access loss and by how much the
  country stratum depends on them.
- **Not observed**: what a reader sees today. Stored HTML is what the server sent; no script was run. No page was judged by a human.

## 2. Per outlet (documents, ledger)

| outlet | stored | accepted | access_unclear | paid_teaser | other reject | held, CORE ok | access loss | share of country: stored / released |
|---|--:|--:|--:|--:|--:|--:|--:|--|
| co_semana | 2557 | 467 | 1945 | 12 | 133 | 0 | 77 % | 47 % / 23 % |
| ar_la_nacion | 2144 | 287 | 1347 | 5 | 505 | 0 | 63 % | 31 % / 7 % |
| uy_ladiaria | 1352 | 3 | 1332 | 0 | 17 | 0 | 99 % | 41 % / 0.4 % |
| es_el_correo | 1193 | 86 | 1015 | 5 | 87 | 0 | 85 % | 20 % / 4 % |
| uy_el_observador | 1087 | 0 | 162 | 831 | 94 | 0 | 91 % | 33 % / 0 % |
| cr_la_nacion (on hold) | 1033 | 0 | 932 | 0 | 68 | 33 | 90 % | 48 % / 0 % |
| es_eldiario_es | 1372 | 563 | 674 | 105 | 30 | 0 | 57 % | 23 % / 24 % |
| es_abc | 883 | 160 | 663 | 19 | 29 | 12 | 77 % | 15 % / 7 % |
| co_el_espectador | 1450 | 591 | 512 | 129 | 218 | 0 | 44 % | 27 % / 29 % |
| ar_perfil | 776 | 149 | 601 | 0 | 26 | 0 | 77 % | 11 % / 4 % |
| es_el_mundo | 420 | 2 | 397 | 16 | 5 | 0 | 98 % | 7 % / 0.1 % |
| es_la_vanguardia | 2058 | 1523 | 237 | 154 | 108 | 36 | 19 % | 35 % / 65 % |
| pa_la_prensa | 770 | 557 | 172 | 0 | 39 | 2 | 22 % | 18 % / 17 % |
| gt_prensa_libre | 1737 | 1539 | 92 | 30 | 76 | 0 | 7 % | 54 % / 54 % |
| hn_el_heraldo | 1698 | 948 | 30 | 0 | 719 | 1 | 2 % | 41 % / 28 % |
| ar_clarin | 1798 | 1434 | 28 | 1 | 335 | 0 | 2 % | 26 % / 36 % |
| mx_noroeste | 21 | 1 | 18 | 0 | 2 | 0 | 86 % | 1 % / 0.1 % |
| mx_el_universal | 1953 | 1837 | 1 | 0 | 95 | 20 | 0 % | - |
| pa_midiario | 616 | 507 | 1 | 0 | 108 | 0 | 0 % | - |

Totals: 10,159 `access_unclear` and 1,307 `paid_teaser`. The other 67 outlets in the ledger have neither.

## 3. Causes of the 11,466 access losses

- **a** — technical: the rule misreads the page.
- **b** — extraction: the BODY is not the article.
- **c** — the page or the publisher shows a restriction beyond the bare "not free" declaration.
- **d** — **not decidable from stored bytes**: declared not free, full text in the markup, no wall shown.

| outlet | n | a | b | c | d | how established |
|---|--:|--:|--:|--:|--:|---|
| co_semana | 1957 | 0 | 9 | 0 | 1948 | platform content code: one value on all 1,945 unclear pages, another on 461 of 467 accepted. The live check of 2026-12-07 saw 5 pages of the unclear class complete (one visit each). The 9: text only in embedded JSON |
| ar_la_nacion | 1352 | 0 | 0 | 0 | 1352 | platform class separates unclear (1,347/1,347) from accepted (287/287); metering is configured in the page |
| uy_ladiaria | 1332 | 0 | 0 | 0 | 1332 | per-article declaration only; the live check found 2 of 3 "not free" pages withheld (n = 3), so it leans towards c |
| es_el_correo | 1020 | 0 | 0 | 1020 | 0 | BODY hidden in the stored page (inline `display:none`): 39 of 40 sampled pages more than half hidden, median 86 %; the count is extrapolated |
| es_abc | 682 | 0 | 0 | 682 | 0 | the same: 39 of 40, median 88 % (estimate); a publisher field separates losses from accepted pages |
| cr_la_nacion | 932 | 0 | 0 | 932 | 0 | the publisher's own class (metered 668, premium 233, register 31); 40 of 40 sampled pages hidden. Also under hold SH-2026-12-04-2 |
| uy_el_observador | 993 | 930 | 0 | 0 | 63 | a hidden template read as a shown wall (section 5.1) |
| es_eldiario_es | 779 | 0 | 0 | 106 | 673 | publisher premium flag set (106), with a visible members-only notice; not set (673): full text, no prompt |
| co_el_espectador | 641 | 0 | 0 | 129 | 512 | 129 locked (publisher tier and gate attribute, subscriber badge, no metered part); 512 free tier with a meter gate, full text in the page |
| ar_perfil | 601 | 0 | 0 | 1 | 600 | publisher paywall type separates the classes; the live check saw one of the two large classes only (3 pages, complete) |
| es_el_mundo | 413 | 16 | 0 | 0 | 397 | 16 false teasers (related-link text in the stated body); the declaration is site-wide |
| es_la_vanguardia | 391 | 0 | 0 | 153 | 238 | 153 carry the publisher's subscribers-only article badge (screen-reader text; full text in the markup) |
| pa_la_prensa | 172 | 0 | 0 | 172 | 0 | a per-article paywall meta value on 172 of 172 losses, on none of 150 accepted; a label, no wall observed |
| gt_prensa_libre | 122 | 0 | 0 | 51 | 71 | 51 carry an in-article subscribers-only heading |
| five others | 79 | 0 | 0 | 0 | 79 | declaration only |
| **sum** | 11,466 | **946** | **9** | **3,246** | **7,265** | |

**c** rests on publisher labels or hidden markup, not on a live observation. **d** is the large block and no offline rule resolves it.
Publisher class names are the publishers' own; their exact meaning is not documented in the stored data.

## 4. Representativeness

The loss removes hard news far more than soft sections.

- Politics, accepted of stored: es_el_correo 0/84, es_eldiario_es 0/127, ar_la_nacion 0/121, co_el_espectador 2/94; es_abc national
  news 6/255; co_el_espectador judicial 0/105, world 0/106, Bogotá 0/114.
- Countries: Uruguay releases 720 of 3,337 stored (uy_ladiaria 3, uy_el_observador 0); Spain 2,332 of 5,926, 65 % of it La
  Vanguardia; ar_la_nacion falls from 31 % of Argentina's candidates to 7 % of its releases.

Without any policy change: repair the defects below, report coverage and exclusions by outlet and section with every release, and
make no representativeness claim for the outlets above.

## 5. Technical defects and the candidates

All are candidates beside the adopted versions; no frozen or adopted module changed.

1. **A hidden element counted as a shown wall** (`content-quality/5` searches the page minus scripts and styles). On
   uy_el_observador the matched prompt stands in a `hidden` template, also on pages that declare themselves free.
   Candidate `content-quality/8` (`access-features/2`): subtrees hidden by the `hidden` attribute or inline `display:none` /
   `visibility:hidden` are not searched; `aria-hidden` is not read. An element is dropped only when its own end tag closes it.
2. **El Espectador: comment list or footer taken as the article.** The article is split into a shown and a metered gate part, so a
   long comment list or the footer terms can outscore both.
3. **El Espectador: opening paragraphs missing from the BODY** (affects released text): the short shown part is dropped beside the
   long metered one. Candidate `article_html/0.4.4` for 2 and 3, built on 0.4.2: the two parts are read together on pages that
   carry both. **It adds no hidden text, and metered text only where the page declares itself free.** Consequence: where a page
   declares itself not free and 0.4.2 took comments or footer, the record stays as it is (defect 2 not repaired there). A locked
   gate without a metered part is not touched.
4. **Brand content accepted** (not an access loss): co_semana `/hablan-las-marcas/`, 38 documents accepted and in the release;
   uy_el_observador `/brand-studio/` is not matched either. `content-quality/8` treats both sections as `sponsored`.
   **Left out: the footnote form** ("*Contenido elaborado con el apoyo de …", as the last BODY block). The form is exact, but it
   states support, not payment, and it also stands on accepted co_semana pages outside the brand section; that these are all paid
   content cannot be shown without a human judgement.
5. **Known, unchanged**: es_el_mundo false teasers (16 pages; no yield).

Also seen, not repaired: 9 co_semana pages carry their text only in embedded JSON and yield a copyright footer as BODY.

## 6. What the candidates change (measured 2026-12-25)

**Coverage**: all 65,715 fetches of the ledger, 86 outlets, re-extracted from the stored packs; 0 errors; the adopted extraction's
payload hash and the adopted page-level decision equal the ledger's on all of them. Decisions are page-level, as regular
processing takes them. `article_html/0.4.4` was run on every co_el_espectador page and on every 50th page of the other outlets
(2,728 pages of 74 outlets); on the 1,534 of them without the gate every block is identical to 0.4.2's.

**`content-quality/8` on `article_html/0.4.2`: 969 verdicts change, in two outlets.**

| outlet | from → to | pages | ledger class before | cause |
|---|---|--:|---|---|
| uy_el_observador | UNSURE → ACCEPT | 141 | access_unclear | hidden template; declared free; all in the quarter in force |
| uy_el_observador | REJECT → UNSURE | 768 | paid_teaser | hidden template; declared not free, so still not admitted |
| uy_el_observador | UNSURE → REJECT | 21 | access_unclear | `/brand-studio/` |
| co_semana | ACCEPT → REJECT | 38 | **accepted, all 38 in the release** | `/hablan-las-marcas/` |
| co_semana | UNSURE → REJECT | 1 | access_unclear | `/hablan-las-marcas/` |

The hidden-element rule finds fewer wall prompts on 1,027 pages, all of uy_el_observador, and more on none; no other outlet's
verdict moves. 69 further uy_el_observador rejections keep their verdict with other reasons. The only currently accepted pages
that lose `ACCEPT` are the 38 brand documents.

**A limit of the hidden-element rule**: the template on uy_el_observador carries a class name for readers who are not signed
in, so for pages declared not free a script may well show it. Those 768 pages move to `UNSURE`, never to `ACCEPT`.

**`article_html/0.4.4`: the BODY changes on 257 pages, all co_el_espectador** (of 1,194 pages with both gate parts).

- By ledger class: 230 `access_unclear`, **19 accepted (all 19 in the release)**, 8 other rejections. 408 blocks (15,860 words)
  are added, **none removed**; median 63 added words per changed page, at most 167.
- Checked independently of the extractor: no added block lies outside the unhidden text of a gate part, and no metered block is
  added on a page that does not declare itself free (233 of the changed pages do not).
- Shown part mostly missing from the BODY (of the gate pages with shown prose): accepted 7 → 1 of 382; `access_unclear`
  213 → 11 of 453 (on those 11: captions, linked paragraphs and, on one page, a glossary element taken as container). Locked pages
  (116 of 117) are unchanged by design.
- Verdicts under `content-quality/5`: **5 `REJECT` → `ACCEPT`** (declared free, in the quarter in force; recipe pages among them);
  no other verdict changes, under `/5` or `/8`.
- Not repaired: 34 gate pages with at least 150 words in the two parts still have a BODY under 150 words; 33 of them declare
  themselves not free (the restriction of section 5), 1 is declared free. Under 0.4.2 there are 37.

**Contamination seen on the way.** 9 of the added blocks (9 pages, 3 of them accepted) open like a promotion: 5 are a
recipe-submission invitation that 0.4.2 already takes on other pages, 4 are marker-led headline lines. Far more important and
**not caused or repaired by the candidate**: the adopted BODY already holds a newsletter or submission invitation paragraph on
148 accepted co_el_espectador gate pages (326 gate pages in all).

## 7. Not done

- **No independent test**: neither candidate was scored on documents it was not developed on. The measurement counts changes; it
  does not say that a changed decision is right.
- **No adoption, activation or reprocessing.** `adoption.py` is unchanged.
- The corpus rules (repeated or template bodies across documents) and the publication-date and hold gates were not re-run for
  changed pages: a new `ACCEPT` is not yet a releasable document.
- Nothing about causes **c** and **d** changes.
- `article_html/0.4.4` does not contain the changes of the `0.4.3` candidate, and `content-quality/8` not those of `/6` or `/7`.

## 8. Questions for the operator

**Q1. Articles declared not free but complete in the stored page (7,265, block d).** Codebook §4.6: countable only if an anonymous
reader is actually permitted the whole article.

- **A.** Keep excluded (status quo). No risk of counting walled text; the bias above stays.
- **B.** Authorise a new bounded live observation **per publisher class** (co_semana's code, ar_la_nacion's open-metered class,
  ar_perfil's two paywall types, co_el_espectador's meter, es_eldiario_es without the premium flag, uy_ladiaria, es_el_mundo),
  several articles in one browser profile so that a meter can show. Cost on 2026-12-07: about 17 transport requests per page load
  (274 for 16). No login, no cookie reset, no identity change. Then qualify a rule on unexposed pages.
  *Recommended*, starting with co_semana, ar_la_nacion, ar_perfil (block d of the three: 3,900 by the table in section 3).
- **C.** Adopt the `content-quality/6` candidate or host rules without that. Upper bound: co_semana 1,945 and ar_perfil 601.
  `/6` is untested, and la Vanguardia, cr_la_nacion and uy_ladiaria show that walls hide delivered text. Not recommended.

A class that passes today may be a meter: decide whether "within a free quota" may rest on first-visit observation.

**Q2. Restricted pages (block c).** Recommendation: keep them excluded. Whatever is decided in Q1 must not release pages with
hidden text: the extractor **does** put hidden paragraphs into the BODY (es_abc, es_el_correo, cr_la_nacion).

**Q3. Population.** (i) Document the gap; (ii) weight by outlet or section (cannot repair sections with 0 accepted); (iii) add or
up-weight freely readable outlets for the same country and sections (a selection change); (iv) stop requesting classes known never
to be CORE (saves budget, but changes the sampling frame).

**Q4. Permission.** *Answered 2026-12-26 (CPD-0075): no; publishers are never contacted.* Ask affected publishers for a research / text-and-data-mining permission or a licensed feed. This is the only
route to the walled text; it needs a decision on terms and a corresponding codebook clause.

**Q5. Adoption and reprocessing.** A repaired rule set is a new version; terminal rows are not reprocessed without a change
decision (`AGENTS.md` §11). Decide whether the pages the candidates would change are re-decided for the next release (the 162
declared-free uy_el_observador pages and the 38 brand documents in the study; section 6 gives the measured counts).
