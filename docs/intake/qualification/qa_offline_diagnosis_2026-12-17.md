# Offline diagnosis of 12 outlets — 2026-12-17

Basis: preserved evidence only (request log, packs, scientific stock history `20261217T144931Z`, processing log, `in5-20261214-72h` plan/state). No request was made. All counts are MEASURED from those stores on 2026-12-17. Machine-readable twin: `qa_offline_diagnosis_2026-12-17.json`.

Repair classes: **a** fix offline, live check only inside the normal qualification; **b** known technical repair, needs a capped live requalification (≤ 18 transport requests per outlet); **c** blocked or unsuitable under the current policy (documented, not circumvented).

| Outlet | Cause | Stock (docs) | Class |
|---|---|---|---|
| cr_crhoy | Dead feed `/feed/` (404) ordered first; both robots-declared sitemaps were never requested (`canary_budget_exhausted`) | 0 | b |
| bo_lostiempos | Dead `rss.xml` (404); the only other channel is a tag listing; no rule; date is in the article URL (`/<section>/<YYYYMMDD>/<slug>`) | 0 | b |
| sv_diario_el_mundo | Listing paginates (200), no allow rule; no date in URL or on the listing | 0 | a |
| cu_5_de_septiembre | `/robots.txt` answers 302 to the apex, then the HTML home page; policy defers on parse error | 0 | c |
| cu_periodico26 | Same (Joomla home page at `/robots.txt`) | 0 | c |
| pa_panama_24_horas | `/robots.txt` is a cookie/refresh interstitial (client-side access gate) | 0 | c |
| ve_analitica | Worked in October (22 items). On 2026-11-15 a Cloudflare challenge on the feed and a robots file with `ai-train=no` (Art. 4 DSM reservation) | 0 (22 pages preserved, unprocessed) | c |
| cu_14ymedio | Productive; Cuba concentration (one outlet) | 415 in Q4 | a (no repair) |
| mx_el_universal | Productive; 100 % of the Mexico stock; 24 HELD_PUBLICATION_DATE | 1,063 | b (other MX outlets, Oct/Nov route) |
| ni_nicaragua_investiga | Feed holds 13 entries; 63 documents, no October | 63 | b |
| pr_metro_puerto_rico | Productive | 700 | a (no repair) |
| pr_noticel | Listing of 700 entries, only 63 item pages in 72 h; candidate rule to be checked | 72 | a |

## Per outlet

**cr_crhoy.** Three runs (2026-10-09, 11-14, 11-15). The one fetch that succeeded was `https://www.crhoy.com/feed/` → 404. The two sitemap channels (`https://crhoy.com/sitemap.xml`, `https://crhoy.com/sitemaps/sitemap-news.xml`, both declared in robots.txt, which allows all) were never requested because the budget was spent on the dead feed. Repair: drop the feed, put the news sitemap first, requalify.

**bo_lostiempos.** `rss.xml` is 404. `/etiqueta/pagina-siete` is a Drupal tag page (links are taxonomy terms). robots: Crawl-delay 10 (binding, below the 60 s limit), Disallow `/search/`, `/*?q=`; `Sitemap: https://lostiempos.com/sitemap.xml`. Section pages carry dated article URLs, so the date source is the URL. Repair: `/ultimas-noticias` and `sitemap.xml` as channels, rule from preserved listing bytes.

**sv_diario_el_mundo.** `…/nacionales`, `?page=2`, `?page=3` all 200 and different. Article links `/nacionales/<slug>`, `/el-mundo/<slug>`, `/economia/<slug>`; no sitemap in robots (Disallow `/app/*`, `/scripts/*`, `/search`). The date must come from the article page and is not yet measured. Repair: allow rule from the preserved listing, then an item sample.

**cu_5_de_septiembre, cu_periodico26.** Both answer `/robots.txt` with a redirect to the apex host and then with their HTML home page. Under `robots.on_parse_error = defer` nothing is requested. The www→apex redirect would be a legitimate origin amendment, but the HTML answer would still be a parse error. Changing that policy is an operator decision, not a repair.

**pa_panama_24_horas.** `/robots.txt` returns a 1,496-byte page with `<meta http-equiv='refresh'>` and a script that sets a cookie (`dhd2=…`). Getting past it means running the origin's challenge. That is circumvention of an access control. Blocked.

**ve_analitica.** October: feed 200 with 12 items per answer, 22 item pages 200. 2026-11-15: the feed answers a Cloudflare "Attention Required" page, and robots.txt is a Cloudflare-managed file with `Content-Signal: search=yes,ai-train=no,use=reference` and an express reservation of rights under Art. 4 of Directive 2019/790. The challenge is not passed. The reservation is for the operator to weigh.

**Productive five.** 14ymedio (415 docs in Q4, Oct 75 / Nov 161 / Dec 155), El Universal (1,063; Oct 14 / Nov 174 / Dec 806; 24 HELD_PUBLICATION_DATE), Nicaragua Investiga (63; no October; the feed holds 13 entries), Metro PR (700), NotiCel (72; no October; 63 of 700 listed entries requested in 72 h). Their issue is concentration and month balance, not reachability.

## Decisions for the parent

1. `cu_5_de_septiembre`, `cu_periodico26`: operator decision on `robots.on_parse_error`. Until then DEFERRED.
2. `ve_analitica`: operator decision on the 2026-11-15 content-signal reservation and the Cloudflare gate; whether the 22 preserved October pages are processed.
3. `pa_panama_24_horas`: none; blocked by a client-side access gate.

This diagnosis reads stored bytes only. It does not claim any outlet is reachable or productive today.
