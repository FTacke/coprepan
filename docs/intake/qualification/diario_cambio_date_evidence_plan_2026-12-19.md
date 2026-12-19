# uy_diario_cambio: why the publication date stays unknown, and the evidence an authorised run would collect (2026-12-19)

Offline analysis from the repository's code, config and documents; no request was made and no store was read. Status: the outlet stays
`HELD_PUBLICATION_DATE`; nothing was relaxed.

## What exists (measured, from `source_yield_causes_2026-12-19.md`)
The 4 stored item pages carry no JSON-LD, no meta date, no `<time>`, no header date; only a visible "18 de diciembre" identical on all four
(a site date widget). The outlet has five `section_page` channels and no rss, atom or sitemap channel; its robots address answers a plain 403.

## What the code does with each possible source
| source | accepted? | why |
|---|---|---|
| JSON-LD / Open Graph / meta / `<time pubdate>` of the page | yes, if present | `publication_date.statements`; absent on these pages |
| feed or news-sitemap `published` of the same address | yes (basis `feed`, "declared") | `decide(feed_published=)`; the join (`scientific_processing.AcquisitionContext`) takes it only from inputs of format rss, atom, sitemap_urlset; none exists for this outlet |
| sitemap `lastmod`, feed `updated` | no | modification, never a publication date |
| visible date identical across pages | no | not evidence about the article |
| date a listing teaser states (`<time datetime>` in an `<article>`) | no, today | the discovery hint exists but the join excludes html listings on purpose; admitting it is a new date basis (a decision), and the parser gives the first `<time>` of an `<article>` to every item link in that block |
| URL path | corroboration or contradiction only | the slugs carry no date |
| retrieval, first-listed or processing time | no | not article dates |

## Request plan (not a request; each step needs an authorisation)
1. Offline first, by whoever may read the preserved listing bytes of `/locales`, `/policiales`, `/politica`: do item teasers carry a per-item
   `<time datetime>`? If not, steps 2-3 are the only routes.
2. One request each for the feed a preserved page advertises (`<link rel="alternate" type="application/rss+xml">`) or `/rss.xml`; unevidenced
   in the repository (hypothesis). A feed would also register an rss channel, so that candidates carry a `published` statement.
3. A sitemap is not plannable while the robots address answers 403.
Whichever source answers, the check is the same: the stored statement for exactly the item's address, in the quarter, before any admission.

## `/index.php/<slug>` twins (report only, no change)
121 `/index.php/<slug>` candidates are rejected by the rule (`reject_path_prefixes` holds `/index.php`; `tests/test_qa_candidate_rules.py` asserts it);
90 have a root-slug twin among the qualified, 31 do not (measured). An allow pattern would create duplicate documents. The existing identity
mechanism is `strip_path_prefixes: ["/index.php"]` in the outlet's registry `url_rules` (`identity._strip_variant_markers`), which would fold
the twins into one candidate and let the 31 through the root-slug rule. It needs, before adoption: proof from the preserved bytes that both
paths serve the same document, a registry decision (version change of the url rules) and the forward-only consequence for candidate ids.
Not done here.
