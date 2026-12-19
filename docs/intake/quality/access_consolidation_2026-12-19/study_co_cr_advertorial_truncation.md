> **Study report, 2026-12-19 (Session E, CPD-0067).** Written by a Claude subagent of this workflow (Sonnet, medium) from the stored pages only: offline, read-only, no publisher request. It is **development evidence, not a qualification and not human gold**. Every figure comes from the scripts the agent ran (kept in the run's scratch, reproducible); the consolidated reading is [`ACCESS_CONSOLIDATION_RESULT.md`](ACCESS_CONSOLIDATION_RESULT.md). Fetch ids the agent opened individually are development pages and cannot be test panel.

# adtrunc: structural signals for unlabelled commercial content and truncated bodies (co_el_nuevo_siglo, cr_la_nacion)

Offline, read-only. Data: e7 page cache (co 389, cr 1,123 pages). Scripts (all in this directory): `co_fields.py`, `co_markers.py`, `co_links.py`,
`co_bet.py`, `ad_signal.py` + `ad_eval_co.py`, `cr_gc.py`, `cr_sig.py`, `cr_perfil.py`, `cr_ad_signal.py` + `cr_ad_eval.py`, `trunc_signal.py` + `trunc_eval.py`,
`co_shape.py`, `cr_len.py`. Opened pages: `opened_fetch_ids.txt` (38 fetch ids). Everything marked "reading" is my judgement, not gold.

## 1. Unlabelled commercial / advertorial

### co_el_nuevo_siglo (Drupal 10; body = `paragraph--type--free-text` blocks in `node--view-mode-full`)
Markers searched over all 389 pages, with counts:
- `field--name-field-contenido-patrocinado` (a boolean "sponsored content" field) exists on 389/389 and is **empty on 389/389**, including K004. Not usable; the editors did not set it.
- Words `patrocin|publirreport|contenido comercial|advertorial` in body: 0 real hits (the only `patrocin` hits are that field name). `rel=sponsored`: 0. No label, no sponsor taxonomy, no `utm_` except one page (below).
- Byline: 266/389 carry `field-metaarticle-author`, 123 do not (K004 has none). Absence of byline alone is common (123), so it is not a signal.
- Outbound body links (non-site): 25 pages, hosts mostly `.gov.co`/news; two are operators: `betsson.co` (K004) and `pin-upz86.com` with `utm_source=newyear&utm_medium=pr&utm_campaign=...` (1 page; the only utm-tracked body link of the outlet).
- Betting vocabulary (apuesta/casino/cuotas/tragamonedas/...): hits per 100 words: **3.09 (K004) and 2.66 (44f3c089569bd375, "Torneo online PIN-UP Express", section Deportes, no byline)**; the next page is 0.37, then 0.28 ... (1 to 2 incidental hits in 16 other pages).

Prototype `ad_signal.py: unlabelled_betting_article(html)`: flag = betting-lexicon density >= 1.5/100 words and >= 8 hits, and no author field, and >= 1 outbound non-site body link.
- Flags **2 of 389** (K004, and the page 44f3...). Known-case recall 1/1. Precision: both flagged pages read as operator promotion (the 44f3 page is a bonus/free-spin tournament promotion with tracked operator links; K004 an unlabelled single-operator ranking), reading 2/2.
- The lexicon alone flags the same 2; the byline/link conditions add nothing on this outlet (they only make it stricter).
- Not covered: non-betting native ads. Reading of 4 further pages with no byline + a brand link (Enel, Acueducto, Comfacundi, Banco Falabella): two (Comfacundi destinations; "calendario de adviento Banco Falabella" inside a scam-awareness piece) are plausibly commercial but ambiguous; I could not find any structural marker for them. Do not rule on them.

### cr_la_nacion (Arc; story = `Fusion.globalContent`, parsed for all 1,123 pages, 0 parse failures)
- `owner.sponsored`: false on 1123/1123; `label` never carries a sponsor label (only icono video/grafico and volanta editorial names); `distributor`, `source`, `affiliation` credits: no sponsor value. Dead markers.
- Address / section: `/brandvoice/...` URL = `primary_section /brandvoice*` = any section `/brandvoice*` on the same **15 pages** (no page outside the address has a brandvoice section; 2 are in sub-section `/brandvoice/contenido-a-la-medida` as primary section).
- Byline `Redacción Brandvoice` / dataLayer `Author` brandvoice only on 6/15 (others carry journalists' names): unreliable.
- **Platform disclosure sentence** in the last `raw_html` element: "Este contenido fue producido para un anunciante y publicado por Brand Voice." present on **13 of the 15** brandvoice pages and on **2 pages outside `/brandvoice/`** (both `/revista-perfil/`: `lista-de-bodas-...`, `novex-un-aliado-...`, both opened; both bylined by a staff writer, class `free`). The address rule misses these two.
- Word hits `patrocin|publirreport|...` in body: 9 pages, 8 of them outside brandvoice; reading of those 8 + 2: all editorial uses ("patrocinio de equipos", "patrocinador del programa"), not advertorial. So the vocabulary is **not** a usable signal.
- Betting vocabulary: one page >= 8 hits (a news article on a baseball betting scheme, byline AFP): lexicon alone would be a false positive in cr.

Prototype `cr_ad_signal.py: cr_paid_content(globalContent, url)`: flag = address first segment `brandvoice` OR disclosure sentence in one of the last 3 elements (type `raw_html`).
- Flags **17 of 1123** (13 both, 2 address only, 2 disclosure only). Precision on the 17 by reading: 15 are brandvoice URL (known paid: the existing rule), the 2 Perfil are carrying the disclosure sentence itself, so they are paid by the platform's own statement. No flagged page looked editorial (the 2 address-only pages (`marchamo` and `oktober-village`) I did not read for text; they are on the paid path).
- Gain over the address rule: 2 pages (0.18% of the outlet). The sentence is the page's own statement, so it needs no inference.

## 2. Truncated / incomplete body
- **Neither outlet marks truncation on the page** (no read-more/"continúa", no missing component marker, no stated length in co). K018's source text itself ends "...que comprometen intensamente los derechos políticos" (no final period) inside a CMS `<p><span>..` block that looks pasted from a word processor; the HTML is intact and the cut is in the publisher's own data. The paste-nesting signature (nested `<span>` x3) occurs on 170/389 pages, so it does not discriminate (`co_shape.py`).
- **cr_la_nacion has a stated length**: `planning.story_length.word_count_actual`. Ratio of stored text words (text, header, list, quote) to stated: min **0.97**, median 1.00, max 1.47 over 1,123 pages; pages below 0.9: **0**. So nothing in cr is shorter than the CMS says. (This tests that the stored/extracted text matches the CMS count, which would catch parser loss, not a CMS that truncated its own text.)
- Ending test `trunc_signal.py: truncated_tail(paragraphs)`: last substantive paragraph (>= 6 words, not a sign-off like "/ENS con AFP" or a `@handle`) without terminal punctuation and ending in lower-case.
  - co: no terminal punctuation on 20 of 389 last paragraphs; the rule flags **8**; cr: 15 of 1,123 without terminal punctuation, the rule flags **13**.
  - Known case: K018 flagged (1/1).
  - Precision by reading of all 8 co flags (opened; the first 10 list had 2 sign-offs now excluded): cut mid-sentence **2** (K018; `8f34...`, ends "Señaló en el mensaje en redes"), complete sentence merely without a period **5** (4977, ef06, e41b, 08a0, 8488 pull-quote line), caption/list line **1** (9fde, "MTS CONSULTORÍA ... - Colombia"). About 2/8 correct, and the two correct ones differ from the false ones only by content, not structure.
  - cr: 13 flags, reading of 10: 0 cut sentences (5 complete sentences without period, 5 subheading/list/credit lines). Combined with ratio >= 0.97, cr shows no truncation in this stored set.
- No structural signal reaches useful precision for co truncation; endings find candidates for review only.

## Candidate rule(s)
1. co: reject reason `sponsored` when betting-lexicon density >= 1.5 per 100 body words and >= 8 hits (on the 389 pages 2 of 2 flagged, nothing else above 0.37). The byline and outbound-link conditions of the prototype are not needed and may be dropped. Do not add the `field-contenido-patrocinado` field (empty everywhere). Needs an independent panel of betting pages before use; betting only.
2. cr: extend `/7`'s `BRANDED_PATHS` rule by the platform disclosure sentence in the last `raw_html` element (+2 pages). Do not use `owner.sponsored`, label, bylines, or word lists.
3. co truncation: route a last paragraph without terminal punctuation to UNSURE (not REJECT) only if the gate may lose recall: 8 of 389 pages (2.1%), about a quarter real. A rejecting rule is not supported. cr: no signal needed (stated-length ratio shows nothing); optionally a guard `ratio < 0.9 -> UNSURE`, which flags 0 pages today.

## What this cannot show
- Two known cases (K004, K018) cannot validate any rule. For ads: K004 plus one page found by the same lexicon (2 positives, both betting, both read by me; the cr disclosure finding rests on 15+2 pages, and the 2 Perfil pages were found by reading, not predicted). For truncation: 1 known positive, plus my reading of one more.
- Every page named here is now development evidence and must not enter the fresh panel (`opened_fetch_ids.txt`, 38 ids).
- Precision statements are my readings of flagged pages; recall for non-betting advertorial or for unmarked truncated text cannot be estimated, because nothing in the stored data separates them from ordinary articles.
- A cut sentence in co is a defect of the publisher's data; the stored HTML shows no sign of it. cr's stated-length ratio does not detect text truncated by the CMS before the count is made.
