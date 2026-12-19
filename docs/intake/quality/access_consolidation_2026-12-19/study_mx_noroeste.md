> **Study report, 2026-12-19 (Session E, CPD-0067).** Written by a Claude subagent of this workflow (Sonnet, medium) from the stored pages only: offline, read-only, no publisher request. It is **development evidence, not a qualification and not human gold**. Every figure comes from the scripts the agent ran (kept in the run's scratch, reproducible); the consolidated reading is [`ACCESS_CONSOLIDATION_RESULT.md`](ACCESS_CONSOLIDATION_RESULT.md). Fetch ids the agent opened individually are development pages and cannot be test panel.

# mx_noroeste access analysis (offline, n is small)

Scripts: `e8\noroeste\n1.py` (recompute /5 per page, rows.json), `n2.py` (aggregate marker counts), `n3.py`/`n4.py` (context of two pages).
Opened individually: 00689eb2 (declared not free), 8c05edd7 (declared free) -> `opened_fetch_ids.txt` (suffixes). Everything else aggregate.

## Volume
- 27 stored 2xx item fetches (all located); 21 are ledger documents (in7-20261218-24h: all IN_QUARTER), 6 fetches (7 pack runs, 17-18 Dec) have no ledger document.
- Ledger 21: 1 ACCEPT (DONE_ANNOTATED, 8c05edd7, body 3,873 chars), 18 UNSURE `access_unclear` only, 1 REJECT `too_short` + `access_unclear` (aed7643b, 726 chars), 1 REJECT `too_short` (2898e2ec, 251 chars, declared free). Recomputed /5 decisions = ledger decisions for all 21.
- The 6 non-ledger pages: 5 UNSURE access_unclear, 1 REJECT too_short (declared free, 252 chars). So quarter + quality gates leave 1 of 21 positive; 19 reach the access rule and all 19 stop there (18 + the one already rejected for length).
- Honest yield: n = 21 documents (27 pages). Any percentage is from tiny n; a rule can change at most 18 documents here.

## (1) Which signal produces UNSURE
All 24 pages declaring not free (19 ledger + 5 other) have: `declared_not_free=True`, `paywalled_parts=1` (hasPart `.jupiter-paywall-content`), `paywall_prompt_hits=0`, `stated_body_text_characters=0` (no JSON-LD articleBody, so `short` cannot fire). Prompts/short-body play no role; the declaration alone (declared + hasPart) causes `access_unclear` on 18/18 UNSURE documents. BODY length of the 18: 1,055 to 8,948 chars (extracted, complete-looking), none short.

## (2) Per-page platform markers (27 pages)
- JSON-LD `isAccessibleForFree`: false on 24, true on 3 (two of them <260 chars, the third the ledger ACCEPT).
- Perfectly coincident with it: `hasPart ... cssSelector .jupiter-paywall-content` AND the body wrapper `<div class="article-body jupiter-paywall-content">` on exactly the 24 "false" pages; the 3 "true" pages have a plain `article-body` and no hasPart. So the platform (Jupiter, own CMS) does set a per-page class, binary, and the page-level markup agrees with JSON-LD (two places, same value).
- Template-constant, not per page: GTM only (no Piano/Zephr/Poool/Arc tag; no dataLayer access field, no meta tags with access class); a `template[data-header-session]` loading object `sesion-paywall-nota` from an external manifest (`media.noroeste.com.mx/site-objects/sesion-paywall-nota/manifest.json`), identical inline starter script on free and not-free pages; "Resumen IA y audio: exclusivos para suscriptores" label + dialog on all pages (about the AI summary/audio, not the article). The meter/registration logic lives in that external object (not stored): what it does to the text for an anonymous reader is NOT in the stored bytes. (My `meter` regex hit 1-2 pages; substring noise, e.g. "parameter", not checked individually.)
- Distribution: free-declared 3/27 (11 %), not-free 24/27 (89 %); ledger 2/21 vs 19/21.
- Do they decide free vs restricted per page? They decide what the publisher declares per page (binary, consistent). They do not show what the reader sees: no page shows a wall prompt (0/27), and a script-driven wall (the external paywall object) is exactly the la diaria / cr_la_nacion situation.

## (3) 2026-12-07 live check
Says nothing: mx_noroeste is absent from `access_check_2026-12-07.md/.json` and `config/access_checks/*` (grep). `content_quality_6` verified hosts are semana and perfil only; `content_quality_7` has no Noroeste platform class (no per-page stated class exists beyond the binary declaration).

## (4) Would a defensible rule move any of the 18?
Under the binding principle: complete text + no wall prompt is not evidence of free access; the only available non-text evidence is the publisher's own declaration, which here says NOT free on every one of the 18 (and the hasPart names the very element that holds the text). No positive statement of free access, no meter-declared "free quota" class (unlike cr_la_nacion's stated class, /7), no live observation. Therefore no defensible offline rule moves any of the 18: they must stay UNSURE (0 of 18). The only pages declaring free (3) are already positive (1) or too short (2).
Possible routes, all outside offline scope: (a) an operator decision on "declared not free, complete text served, no wall shown" (same as la diaria; would move 18 of 21 + 5 of 6 non-ledger at most, and would contradict the declaration); (b) a bounded rendered anonymous-page check of the external `sesion-paywall-nota` behaviour on a fresh, unopened Noroeste sample, which could establish whether a script hides or truncates the text; per-outlet request budget 18. With n=18 declared pages, a check of even ~6-9 fresh pages would only suggest, not prove, outlet-wide behaviour, and the declaration is page-level so a single observed free reader would still not clear a page that declares not free.

## Candidate rule(s)
None for Noroeste. Retain /5 behaviour (UNSURE) unless an operator decision or a live rendered observation is available. If a live observation shows complete text to anonymous readers on a fresh sample, the candidate would be a host-level, observation-bound clause analogous to /6 (conditions: host www.noroeste.com.mx observed; declared-not-free only; paywall_prompt_hits == 0; stated/short test passes; hasPart class present) -- that is /6's mechanism, which also needs the operator's call that "declared not free but shown complete" counts as free.

## What this cannot show
- What an anonymous reader is shown (external `sesion-paywall-nota` object not stored); no live observation of this outlet exists.
- Anything outside n=27 pages / 21 documents, all from 17-18 Dec RSS fetches (one 24 h window); the later quarter volume of Noroeste is unknown; the 31 section-page candidates are DEFERRED (no allow rule) and not stored, so true full-quarter volume cannot be derived from this sample.
- The `meter` marker noise and whether any page has per-page free quota semantic: not found, not proven absent in unstored scripts.
