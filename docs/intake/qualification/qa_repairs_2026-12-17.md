# Source qualification 2026-12-17: first qualification and repairs

Run: `ops/qualification-intake-2026-12-17`. Authority: `DOA-2026-12-17-1` (first qualification, waves `qa-1`, `qa-2`) and
`DOA-2026-12-17-2` (capped re-qualification, wave `qr-1`), both transcriptions of the operator's brief of 2026-12-17.
Everything below is read from the evidence of the two canaries and from the answers they preserved in the runtime workspace
(`PRESERVATION_PENDING`); no further request was made to write this document. Figures are **measured** unless marked otherwise.

## What was asked, and what it cost

| Wave | Run | Outlets | Transport requests | Answers |
|---|---|---:|---:|---|
| `qa-1` | `acq1-20261217T164056479982Z-2a01dde62ab1` | 9 | 48 (12 item, 36 other) | 200: 39, 301: 1, 403: 4, 404: 2 |
| `qa-2` | `acq1-20261217T172142133931Z-0ee900555b11` | 8 | 53 (6 item, 47 other) | 200: 47, 403: 4, 404: 1, connection error: 1 |

101 of the 936 requests the brief grants for qualification, 101 of the 8,000 for the whole run. A canary reads at most 8 non-item
requests (three of them kept for what a channel names) and 6 item pages per outlet of this authorisation; the 18 per outlet are therefore
reached only by the second qualification, not by one canary.

## Per outlet

| Outlet | First qualification | Cause (evidence) | Repair | State |
|---|---|---|---|---|
| `mx_noroeste` | 6 item pages, 20 + 20 feed entries (two city feeds) | `rss/portada.xml` answers 404 | channel disabled; nothing else needed | **qualified**: 6 articles, 54 to 955 body words, publication date from JSON-LD in the quarter |
| `sv_diario_el_mundo` | 6 item pages, 127 candidates qualified by the allow rule written offline | none | none | **qualified**: 6 articles, 230 to 499 words, JSON-LD dates in the quarter; no feed or sitemap exists (listing only) |
| `bo_lostiempos` | 6 item pages, 60 candidates qualified by the allow rule | registered `rss.xml` answers 404; the robots-named sitemap sits on the apex host, whose robots file is unreachable (connection error) | `rss_001` disabled; the amendment's `/ultimas-noticias` listing is read | **qualified** (listing route): 6 articles, 211 to 524 words, Open Graph dates in the quarter; sitemap route open (apex host) |
| `cr_crhoy` | 1 feed request: `/feed/` answers 404; the three sitemaps named by the outlet's own robots file were never requested (the per-outlet budget of non-item requests was spent) | dead feed registered first | `rss_001` disabled, so the first read is now a sitemap | re-qualification `qr-1` |
| `cr_delfino_cr` | 6 listing pages read (`/hoy?pagina=N`), 115 candidates listed, none requested (no allow rule) | listing rule missing; the robots file names `sitemap.xml` and `sitemaps/news.xml` | allow rule `^/20YY/MM/<slug>`; two sitemaps and `/hoy` registered | re-qualification `qr-1` |
| `cr_el_mundo` | `/costa-rica/` read (31 listed), `/page/2/` answers 403 (held for that address) | listing rule missing; robots file names `sitemap_index.xml` | allow rule (section + slug); sitemap index registered | re-qualification `qr-1` |
| `uy_el_telegrafo` | 7 archive pages read (256 listed), a registered deep page answers 301 | listing rule missing; robots file names `sitemap_index.xml`, Crawl-delay 10 | allow rule `^/20YY/MM/<slug>`; sitemap index registered; deep page disabled | re-qualification `qr-1` |
| `cu_diario_de_cuba` | `/cuba` answers a Cloudflare "Attention Required" page (held for that address; not worked around) | access control on that address | none for that address; the robots file names a sitemap, a different address that answers for itself | re-qualification `qr-1` (one request to that sitemap decides) |
| `cr_el_observador` | 6 listing pages read, 90 candidates, none requested | listing rule missing; both registered pages are deep pages that return the same 55 articles as the first page (51 to 55 of 55 links identical) | allow rule (root slug); first page of the section registered; the two deep pages disabled | re-qualification `qr-1` |
| `cu_cibercuba` | 3 day-archive pages read, 429 candidates, none requested | listing rule missing; robots file names `sitemap.xml` and allows `sitemap.xml?page=*` | allow rule `^/noticias/YYYY-MM-DD-…`; sitemap registered | re-qualification `qr-1` |
| `mx_chiapas_paralelo` | 7 listing pages read, 84 candidates, none requested | listing rule missing; robots file names `sitemap.xml` and `news-sitemap.xml` | allow rule (`/noticias[/<section>]/YYYY/MM/<slug>`); both sitemaps registered | re-qualification `qr-1` |
| `pr_claridad` | 6 listing pages read, 61 candidates, none requested | listing rule missing; pages 2 and 3 of a category return the first page's 24 links | allow rule (root slug, navigation pages rejected by name) | re-qualification `qr-1` (technical only: weekly, movement-aligned; see below) |
| `pr_es_noticia` | 4 listing pages read, 95 candidates, none requested | listing rule missing; a registered deep page repeats the first page's articles (76 % overlap); robots file names `wp-sitemap.xml` | allow rule (root slug); sitemap registered; deep page disabled | re-qualification `qr-1` |
| `uy_diario_cambio` | 6 listing pages read, 106 candidates, none requested; robots file answers a plain 403 (a robots file that is not available: nothing held by it) | listing rule missing; registered pages are deep (`?page=14`, `index.php/rurales?page=2`) and overlap 60 % | allow rule (root slug); `/locales`, `/policiales`, `/politica` registered; the two deep pages disabled | re-qualification `qr-1` |
| `bo_la_razon` | 1 request: the robots address answers a **bot challenge** (403) | access control, origin held (`access-hold-scope/1`) | none: not worked around, not asked again. Another origin of the same publisher exists in the registry (`la-razon.com`); it is **not** used, because it would reach what the held origin withholds | **blocked** (operator decision if wanted) |
| `ni_la_prensa` | 1 request: robots address answers a **bot challenge** (403) | access control, origin held | none; the second domain `laprensa.com.ni` is not used for the same reason | **blocked** |
| `sv_la_prensa_grafica` | three registered channels answer 403 (WAF page) and the robots file disallows this client everywhere | access control on every registered channel | none | **blocked** |

Outlets of the brief that were never asked, as the offline diagnosis of 2026-12-17 found: `cu_5_de_septiembre`, `cu_periodico26` (the robots address
answers the home page, which cannot be parsed: the policy defers; the operator decides on `robots.on_parse_error`), `pa_panama_24_horas` (a client-side
cookie/refresh gate: entering it would be circumvention), `ve_analitica` (Cloudflare challenge and an Art. 4 reservation in the robots file).
`cu_14ymedio`, `ni_nicaragua_investiga`, `pr_metro_puerto_rico`, `pr_noticel` and `mx_el_universal` are productive in the stock and the plan of `in5` and needed no qualification.

## Findings that are general

1. **Deep pagination is not an archive.** On `cr_el_observador`, `pr_claridad`, `pr_es_noticia` and `uy_diario_cambio` a listing's later pages return the current articles,
   not older ones; older articles are reached by a sitemap or a dated archive (`cu_cibercuba`, `uy_el_telegrafo`, `mx_chiapas_paralelo` paginate for real).
   Registered deep-page channels are therefore disabled where the evidence shows duplication, and the sitemap each outlet's own robots file names is registered instead.
2. **A dead feed registered first hides the working sitemaps** (`cr_crhoy`): channels are read one per kind in the order rss, atom, sitemap, … and a canary's per-outlet
   budget of non-item requests is small. Disabling the dead channel (the mechanism of finding F6) restores the order.
3. **A listing without an allow rule requests nothing.** That is by design; the allow rules of this run were written from the preserved listing bytes and each is
   held against every same-host link those pages named (`tests/test_qa_candidate_rules.py`).
4. **Access controls are recorded, not repaired**: `bo_la_razon`, `ni_la_prensa`, `sv_la_prensa_grafica`, one address of `cu_diario_de_cuba`, one of `cr_el_mundo`.

## Special strata

`pr_claridad` (weekly, movement-aligned), `cu_cibercuba` (exile-founded, aggregation risk), `mx_chiapas_paralelo` (syndication risk) and `cu_diario_de_cuba` (exile-founded) are
qualified **technically** only. No scientific criterion is extended to them: whether such titles belong to the corpus is not decided by this run, and they are kept out of the
targeted intake wave until the operator has decided (see the run report).
