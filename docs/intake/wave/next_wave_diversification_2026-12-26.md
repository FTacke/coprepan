# Next wave: diversification of the weakly balanced national subcorpora (2026-12-26)

```text
Status:   PREPARED, NOT ARMED
Nothing was started, registered, qualified, requested or reprocessed. No plan file in config/intake/plans/, no authorisation
record, no scheduled task. No network. The runtime workspace was only read.
```

**State of 2026-12-27 (decision-ready, still not armed).** The draft plan was validated again, offline: registry, policy
`canary/2026-10-10.1`, and the access holds derived the same day from every preserved answer
(`scripts/derive_access_holds.py`: 19 held origins, 20 held URLs). None of its seven outlets is held. Expected yields are those of
section 4.1 (nothing new was measured: no acquisition has run since).

**If the operator says "arm"** (about 30 minutes until the first request, most of it the test suite the start command runs):

1. copy the draft to `config/intake/plans/in10-<start date>-72h.json` with that `intake_id`; commit it once;
2. write `config/intake/authorizations/<date>_72h-in10.json` (`coprepan-intake-authorization/v1`): the operator's words, the
   plan's SHA-256 (canonical record, not the file bytes), ceilings 259,200 s, 3,000 transport requests, 1,500 per 24 h, the
   per-outlet and per-origin ceilings of the plan; commit it once;
3. from the main checkout: `python scripts/intake_operator.py start --authorization <record>`; before it, tell the sessions that
   run CO.RA.PAN and the workspace check.

**Latest start for the full 72 hours inside Q4: Monday 28 December, about midnight.** A later start yields proportionally less
(Tuesday noon: about five sixths; Wednesday noon: about half); from 1 January no Q4 article is requested. The intake's end is
also the first productive run of the incremental closing check (CPD-0077); without an intake there is none.

Operator decisions of 2026-12-26 that bind this document: (1) diversify the weakly balanced national subcorpora first, especially
Mexico, Chile, Uruguay, Nicaragua, El Salvador and Bolivia; (2) examine registered and qualified sources first; (3) no new costly
or large acquisition without approval; (4) **publishers are never contacted**, neither for permission nor about access
restrictions; restrictions are respected, nothing is circumvented; remaining gaps are accepted and offset later by other media.

**Overruled by decision (4)** (marked there under CPD-0075): the "ask the publisher for written permission" option of
[`coverage_gaps_and_mitigation_2026-12-25.md`](../quality/coverage_gaps_and_mitigation_2026-12-25.md) (section 2, metered or
registration walls), question Q4 of [`access_losses_2026-12-25.md`](../quality/access_losses_2026-12-25.md), and "ask the
publisher" in section 7 of the run report of 2026-12-25 on qualification and activation.

## 0. Time limit that governs everything

`quarter-scope/1` requests only articles of the current quarter. **2026-Q4 ends on 31 December**, and from 1 January the
controller requests no Q4 article. A wave that is to add October to December material has Monday 28 to Thursday 31 December
(weekdays; the maintenance pause covers weekends). Later, Q4 back-collection needs its own authorisation.

## 1. State (working corpus, head `w-20261225T204436Z-reprocess`; measured)

48,388 documents, 24,767,492 counted BODY words. Source: the observatory composition record of that head and the publication
dates of a copy of the CSD index. "n_eff" is 1 / sum of squared outlet shares of words. "Days" are distinct publication days with
a document.

| country | documents | words | outlets contributing | largest outlet | share | n_eff | Oct / Nov / Dec (words) | days | share of documents on the 7 busiest days |
|---|--:|--:|--:|---|--:|--:|---|--:|--:|
| ni | 420 | 311,358 | 3 | ni_confidencial | 78.7 % | 1.55 | 8 / 35 / 57 % | 47 | 38 % |
| uy | 720 | 344,257 | 3 | uy_montevideo_portal | 84.0 % | 1.37 | 10 / 17 / 73 % | 26 | 54 % |
| bo | 1,052 | 523,724 | 3 | bo_el_deber | 78.0 % | 1.58 | 8 / 16 / 76 % | 39 | 54 % |
| sv | 1,031 | 571,010 | 3 | sv_el_diario_de_hoy | 84.3 % | 1.37 | 14 / 12 / 74 % | 55 | 40 % |
| mx | 1,745 | 814,766 | 2 | mx_el_universal | 99.9 % | 1.00 | 1 / 12 / 87 % | 31 | 68 % |
| cl | 2,105 | 1,189,577 | 3 | cl_la_tercera | 84.6 % | 1.37 | 10 / 9 / 81 % | 28 | 56 % |

Contributors (documents / words): ni: confidencial 271 / 245,114; nicaragua_investiga 94 / 39,555; despacho_505 55 / 26,689.
uy: montevideo_portal 622 / 289,180; el_telegrafo 95 / 51,444; ladiaria 3 / 3,633. bo: el_deber 738 / 408,534; opinion
189 / 70,080; lostiempos 125 / 45,110. sv: el_diario_de_hoy 886 / 481,302; co_latino 119 / 81,194; el_mundo 26 / 8,514. mx:
el_universal 1,744 / 814,109; noroeste 1 / 657. cl: la_tercera 1,684 / 1,006,862; cooperativa 250 / 95,966; la_discusion 171 / 86,749.

**Other countries that are weak.** `cr`: 938 documents, 457,322 words (third lowest), balanced (4 outlets, n_eff 3.13) but 96 %
December, no October, 90 % of documents on 7 days; `cr_el_mundo` is now held (403) and `cr_la_nacion` is deferred. `cu`
(743,158 words) and `pr` (809,313) are low in volume but not concentrated (largest 49 %). No other country has an outlet above 65 %.

## 2. Registered outlets that give little or nothing, and why

"Held" is an access hold derived from preserved answers: the outlet is not asked. These gaps are accepted.

| outlet | words | why | usable for this goal? |
|---|--:|---|---|
| mx_chiapas_paralelo | 0 | technically qualified 2026-12-17, kept out as a special stratum (CPD-0019: admission is the operator's judgement); 6 pages of `qr-1` not processed | **yes, after an operator decision** |
| mx_animal_politico | 0 | channel answers an HTTP error (legacy `http://` feed) | after a new channel is qualified |
| mx_noroeste | 657 | 18 of 21 pages declare "not free" | no (access) |
| mx_la_jornada, mx_milenio, mx_el_siglo_de_torreon | 0 | held (bot challenge / 403) | no |
| cl_biobiochile | 0 | news sitemap stale (newest entry 2025-07-22); the registered feed is on another host and was never requested | after a current channel is qualified |
| cl_the_clinic | 0 | held since 2026-11-28 (bot challenge) | no |
| cl_el_mercurio | 0 | not registered: identity open | no, until identity is settled |
| uy_ladiaria | 3,633 | declared not free; registration and subscriber walls observed 2026-12-07 | no (access) |
| uy_el_observador | 0 | a rule misreads a hidden template; 141 declared-free pages would be accepted, but the candidate rule also let advertorials through and was not adopted | only after a rule is qualified (no requests needed) |
| uy_diario_cambio | 0 | no date statement on the page: 44 of 44 held in `in9b` | no; **drop from plans** until a date source exists |
| uy_el_pais | 0 | held (bot challenge) | no |
| uy_larepublica | 0 | no evidenced channel; deferred in the portfolio | no |
| ni_despacho_505 | 26,689 | held since the 24-hour waves (rate limited) | no |
| ni_articulo66, ni_el_19_digital | 0 | held (bot challenge) | no |
| ni_la_prensa | 0 | domain change; bot challenge on the robots address | no |
| sv_la_prensa_grafica | 0 | WAF 403 and Disallow | no |
| bo_opinion | 70,080 | held (bot challenge) | no |
| bo_brujula_digital | 0 | channels current (2026-11-14: 30 + 77 entries, all recent); the 3 article requests answered HTTP 500 | **yes, after a bounded recheck** |
| bo_la_razon | 0 | domain change; bot challenge | no |
| bo_pagina_siete, bo_eldiario | 0 | closed / no evidenced channel | no |

## 3. Time coverage: what the preserved listings still offer

Method: every candidate that a preserved listing named (latest decision `QUALIFIED`), against every item request in the request
log. Listings as of 2026-12-22. A sitemap `lastmod` is not a publication date.

* **For the outlets of the current plan, every listed candidate with a stated October or November publication date (feed, news
  sitemap or URL) was already requested.** More hours on the same channels add no October or November text from those listings.
* Never requested, outlet not held and not behind an access wall:

| outlet | candidates | basis | note |
|---|--:|---|---|
| sv_el_diario_de_hoy | 1,970 (Oct + Nov) | sitemap `lastmod` | measured on the same outlet: of 121 processed pages of this kind all 121 were published in Oct/Nov, 112 annotated (not a random sample). Arithmetic: about 1,800 documents, 0.98 M words. **It raises SV's largest share from 84 % to about 94 %** |
| bo_brujula_digital | 101 (Nov) | news sitemap date | yield unknown: no processed page; recheck first |
| mx_chiapas_paralelo | 36 (Oct 23, Nov 13) | month in the URL | yield unknown; needs admission |

* Date routes registered but not read, or read only in part: `cl_la_tercera` sitemap indexes, `mx_el_universal`
  `consultas/sitemapindex.xml`, `bo_el_deber` further sitemaps (all three the dominant outlet of their country),
  `cl_biobiochile` sitemap index. What they list for October and November is **not known**. The non-dominant outlets in the plan
  (cooperativa, la_discusion, co_latino, nicaragua_investiga) have a feed only; the portfolio names unprobed listing routes for
  some (`nicaraguainvestiga.com/nacion/page/6/`, `diariocolatino.com/category/nacionales/`, `lostiempos.com/actualidad?page=1`).
* **Preserved, never scientifically processed** (zero requests): pages fetched before the processing scope begins
  (`fetched_from` 2026-12-08: the October 10-11 wave and the qualification runs), answered 200, listed with a Q4 date. Upper
  bounds, not yields (acceptance, duplicates and preservation state not examined):

| country | non-dominant outlets (pages, at most) | dominant outlet (at most) |
|---|---|--:|
| cl | cooperativa 73, la_discusion 50, the_clinic 44 (held for requests; its stored pages are not a request) | 88 |
| ni | despacho_505 37, nicaragua_investiga 34 | 54 |
| bo | opinion 58 (same remark as the_clinic) | 78 |
| sv | co_latino 38 | 72 |
| mx | none | 25 |
| uy | none usable (the stored pages belong to access-restricted outlets or to montevideo_portal) | 63 |

  This is a backfill (`AGENTS.md` section 11) over an import path that is only proposed
  ([design](../qualification_import_design_2026-12-19.md)): an operator decision, not a consequence.

## 4. The wave

### 4.1 Wave A: Q4 closing window, qualified outlets only (28 to 31 December)

Seven outlets of the `in9b` plan that are not the dominant one of their country: `bo_lostiempos`, `cl_cooperativa`,
`cl_la_discusion`, `ni_nicaragua_investiga`, `sv_diario_co_latino`, `sv_diario_el_mundo`, `uy_el_telegrafo`. Mexico has none.
Draft plan (derived offline with `scripts/derive_intake_plan.py`; **not** in `config/intake/plans/`, not armable as it stands):
[`next_wave_diversification-draft_plan.json`](next_wave_diversification-draft_plan.json): 72 h, controller 6, 10 channels,
per-outlet and per-origin protection limits unchanged, **ceiling 3,000 transport requests, 1,500 per 24 h** (proposed).

Expected, from each outlet's newly listed and annotated documents in `in9b` (48 h, 20-22 December) times 1.5, times its words per
document in the corpus. For telegrafo, whose October and November archive is used up, the basis is its newly listed candidates times the
outlet's acceptance rate; el_mundo's figure includes its first-listing stock and is rather high. The holiday week was never measured and is likely to differ.

| outlet | documents in 72 h | words | country's largest share afterwards |
|---|--:|--:|---|
| cl_cooperativa / cl_la_discusion | 76 / 52 | 29,000 / 27,000 | cl 84.6 -> 80.8 % |
| bo_lostiempos | 61 | 22,000 | bo 78.0 -> 74.8 % |
| sv_diario_co_latino / sv_diario_el_mundo | 25 / 33 | 17,000 / 11,000 | sv 84.3 -> 80.3 % |
| uy_el_telegrafo | 19 | 11,000 | uy 84.0 -> 81.4 % |
| ni_nicaragua_investiga | 10 | 4,000 | ni 78.7 -> 77.8 % |

Sum about 276 documents, 121,000 words. Requests (arithmetic): about 315 item pages at 1.35 transport requests per item (`in9b`)
plus 504 channel polls, about 900 to 1,000; the ceiling is not the limit, the outlets' output is. **The gain is small**: it lowers
concentration by 1 to 4 points and does nothing for Mexico.

### 4.2 Qualification block (before anything can change the picture)

Registered first, then unregistered candidates of the portfolio (research only, never probed). Holds are not probed.

| country | step 1: registered | step 2: propose registration, then qualify |
|---|---|---|
| mx | chiapas_paralelo (admission), animal_politico (channel) | El Sol de México, La Jornada Maya, ZonaDocs, Ríodoce |
| cl | biobiochile (current channel) | El Mostrador |
| uy | none open | Caras y Caretas, Búsqueda |
| ni | none open | Divergentes, Onda Local |
| sv | none open | El Faro (monthly edition archive listed), Diario El Salvador, Revista Factum |
| bo | brujula_digital (recheck) | Correo del Sur, La Patria, El Potosí |

Ownership, independence, exile and government status are open for several of these (CPD-0019; portfolio relations): admission is
an operator judgement. Request cap: the precedent of 18 requests per outlet, 8 of them articles (DOA-2026-11-14-2). For the 17
outlets named that need requests (all but chiapas_paralelo): **at most 306 requests**, under an hour even if serial at 10 s per
request (arithmetic). Words per outlet: unknown until qualified and run.

### 4.3 Wave B: Q1 2027, the structural remedy

A new quarter starts empty, so balance can be set from the first week instead of repaired at the end: poll all qualified outlets
of the six countries (plus `cr`) from early January in repeated weekday windows, with weekly targets per country, and add the
outlets of 4.2 as they qualify. At natural output the dominant outlets dominate again (`in9b` annotated new documents per day:
el_universal about 160, la_tercera 130, el_deber 58, el_diario_de_hoy 36, montevideo_portal 52). A cap is possible through the
per-outlet item allowance in the plan. To keep the largest outlet at 50 % of the words at measured output it would be about
(items per day): la_tercera 37, el_diario_de_hoy 19, el_deber 14, montevideo_portal 9, confidencial 2; el_universal has no
counterpart. A cap buys balance with lost text and changes the sampling frame: **operator choice**; no cap is proposed for `ni`
before a further outlet exists. Duration and budget of wave B follow from that choice and from the qualification result and are
not set here.

## 5. What needs the operator

1. **Now (expires 31 December):** arm wave A or not (plan, authorisation record with its digest, window). Recommendation: arm it
   only if it costs no attention that CO.RA.PAN needs; its gain is small.
2. The El Diario de Hoy October/November stock (about 0.98 M words, share to about 94 %): time coverage against balance.
   Recommendation under decision (1): **do not**, or only with a cap the operator sets.
3. Processing of the preserved pre-December pages (backfill decision, import path). Recommended for the non-dominant outlets.
4. Qualification block 4.2: authorisation and cap; registrations; admission of chiapas_paralelo.
5. Before wave B: whether to cap dominant outlets, and at what share.
6. Optional: one bounded read of the unread date routes (section 3) and the unprobed listing routes of the non-dominant outlets.

## 6. Limits of this document

Holds were taken from the plan history, the run reports, the `in9b` state and the preserved hold snapshot of 2026-10-10; the
driver derives the holds in force at start, and `scripts/derive_access_holds.py` was not run. Rates come from one 48-hour window.
The draft plan was validated against the registry and policy by the derive script, not against the holds of a start day.
