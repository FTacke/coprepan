> **Study report, 2026-12-19 (Session E, CPD-0067).** Written by a Claude subagent of this workflow (Sonnet, high) from the stored pages only: offline, read-only, no publisher request. It is **development evidence, not a qualification and not human gold**. Every figure comes from the scripts the agent ran (kept in the run's scratch, reproducible); the consolidated reading is [`ACCESS_CONSOLIDATION_RESULT.md`](ACCESS_CONSOLIDATION_RESULT.md). Fetch ids the agent opened individually are development pages and cannot be test panel.

# uy_ladiaria: what the stored pages say about access (offline, 1,428 cached pages)

Scripts (all in this directory): `s1_core5.py`, `s5_features.py` (writes `feats.jsonl`), `s6_tab.py`, `s7_ctx.py`, `s8_gt_compare.py`,
`s9_more.py`, `s10_pill.py`, `s11_variance.py`, `s12_docs.py`, `s13_ledger.py`. Opened individually: `opened_fetch_ids.txt` (10 pages: the 4 live-loaded
ones and the 7 pages that state "libre", 1 overlap). Everything else is aggregate counts.

## 1. What /5 reads and the distribution (`s1_core5.py`, `s13_ledger.py`)
/5 reads, per page: JSON-LD `isAccessibleForFree` of the article node -> `declared_not_free`; `hasPart` items marked not free -> `paywalled_parts`; visible wall
prompts -> `paywall_prompt_hits`. On the 1,428 stored pages: `declared_not_free` True 1,421 / False 7; `paywalled_parts` 1 on the same 1,421; `paywall_prompt_hits` 0 on all 1,428;
`stated_body_blocks` 0 on all. Hence declared -> no prompt, no short body -> `access_unclear` (UNSURE).
Page level /5: UNSURE 1,403; REJECT too_short + access_unclear 17; REJECT not_running_prose + access_unclear 1; REJECT too_short 3; ACCEPT 4.
Ledger (1,352 documents = 1,352 of the 1,428 pages; the other 76 are not in `processing.jsonl`): UNSURE access_unclear 1,332 (DONE_NOT_CORE; all >= 150 body words),
REJECT too_short + access_unclear 14, REJECT too_short 2, REJECT not_running_prose 1, ACCEPT 3 (DONE_ANNOTATED). So 1,332 / 1,352 = 98.5 % end UNSURE; 1,349 / 1,352 are not CORE.
Neither /6 (semana/perfil only) nor /7 (www.nacion.com only) touches this host.

## 2. Platform markers: tabulation over all 1,428 pages (`s5_features.py`, `s6_tab.py`, `s11_variance.py`)
Constant on all 1,428 (carry no information): `LDArticle.paywall: false` (the code comment says it is true "when the signupwall blocked this article (no credits left or
restricted article)"; it is set client-side, the delivered value is always false); `LDArticleConfig.signupwallEnabled: false`, `isSubscriber: false`, `isAuthenticated: false`,
`LDUser.is_authenticated = false`; `<div class="article-body article-container paywalled-content">` wrapper and JSON-LD `hasPart cssSelector .paywalled-content`; `og:*`/`robots`
metas; `dataLayer` carries only `isSubscriber/isLoggedIn: false` in a newsletter-popup helper. No Piano/Zephr/Evolok/Poool field, no meter or credit counter, no `data-*`
access attribute (0), no id/class containing wall/premium/restrict/exclusiv/lock/member. "suscri" occurs in the header on 1,428 pages. "Exclusivo para suscriptores" (177 audio
tooltips, 117 comment tooltips) and "ya tengo cuenta ... crear una cuenta" are site-wide widget text, not a per-article statement. "para continuar leyendo", "crear una cuenta",
"cuenta gratuita", "contenido exclusivo", "iniciar sesion" as visible article text: 0 pages (the walls seen live on 2026-12-07 are not in the stored HTML). "socios"/"registr"/
"exclusiv" hits are ordinary prose (club members, "se registro", "exclusivamente").
Class tokens with 1-99 % prevalence (94): only layout, section, footnotes, comments, image, author/date, newsletter widgets; none access-related.

**The one per-page access marker** (found by the 'lento' page): three agreeing statements on exactly the same 7 pages, 0 disagreements:
JSON-LD `isAccessibleForFree: "True"` (7), `<body class="... is-public ...">` (7), and a visible block `<section class="ld-is-public">` with pill `aria-label="Articulo libre"`
and the text "Articulo de acceso libre a todo publico. Es posible gracias a quienes financian nuestro trabajo con su suscripcion de pago" (7). Cross-tab: JSON-LD True x is-public = 7/7,
False x not is-public = 1,421/1,421. The 7: 6 in `lento` (3 `lento-editorial` ACCEPT, 3 `lento-ediciones` of 22 words REJECT too_short; 2 of these 7 are among the 76 not in the ledger), 1
`deporte` (literary, 2,283 words, ACCEPT). 7 / 1,428 = 0.5 %. The platform thus has a binary statement: "libre a todo publico" or silent.
By section (pages): deporte 255, politica 177, justicia 79, le-monde-diplomatique 75, opinion 69, trabajo 65, salto 65, mundo 61, cultura 59, educacion 56, lento 48 (magazine),
maldonado 45, economia 45, salud 42, paysandu 41, colonia 39, humor 31, ciencia 27, feminismos 27, futuro 25, rivera 17, ambiente 15, libros 14, others <= 10. Marker "libre" only in
lento (6/48) and deporte (1/255). Magazine/long-form sections (lento, le-monde-diplomatique, futuro, libros) show no marker beyond that.

## 3. Ground truth, n = 4 (`s8_gt_compare.py`, fetch ids from the plan; live result `access_check_2026-12-07.json`)
| plan pos | section | live | JSON-LD | body is-public / pill | LDArticle.paywall |
|---|---|---|---|---|---|
| 1 | lento/reportaje | walled, "exclusive" block (visible 0.0004, stored 2,779 words) | False | no | false |
| 2 | trabajo | complete (0.968) | False | no | false |
| 3 | lento/editorial | complete (1.0) | True | yes / yes | false |
| 4 | paysandu | registration wall after 26 % (live phrase "para continuar leyendo") | False | no | false |
Reading: the "libre" statement coincides with the one article the publisher says is free and which was free; the three non-libre pages split 1 complete / 2 walled with
identical stored markers (all constants above; differences are layout only). n = 4 (3 non-libre, 1 libre) can validate nothing; it shows only that the stored non-libre pages are not
uniform in what a reader sees, that the stored text was complete in all four although two were walled live (complete stored text is no access evidence), and that there is no stored marker separating the
walled pair from the complete one. The walls are client-side (live-only) and depend on reader state (credits) and an article flag that the stored copy does not reveal. A meter order
effect (pos 4 was the third non-libre load in a fresh profile) is also possible and unmeasured.

## 4. Does anything separate free from walled? Rule and effect
- **Positive (free): yes, narrowly.** The platform's own statement "Articulo libre" (triple agreement: JSON-LD True + body `is-public` + visible pill) is a stated free class, like
  cr_la_nacion's. 7 pages, 5 in the ledger (3 ACCEPT, 2 REJECT too_short). It is already what /5 accepts (JSON-LD True), so a rule that requires the three to agree changes **0** of the
  1,352 documents (0 UNSURE -> ACCEPT) and only hardens the existing accept.
- **Negative (walled): no.** Absence of "libre" says "not open to everyone", not "withheld": the codebook (4.6, CPD-0057) lets an article readable complete within a free quota be CORE and
  excludes only an exhausted quota, hidden text, teaser, mandatory registration. Page 2 was readable complete; page 4 was cut by a registration wall; page 1 was exclusive. Which of these a given
  non-libre page is depends on reader state/article flag not in the stored bytes. A REJECT rule for the 1,332 would assert a restriction the data do not show (1 of 3 non-libre live loads was
  complete) and gains nothing for CORE yield (UNSURE and REJECT are both no CORE). A heuristic by section (e.g. lento/reportaje) rests on one page: not defensible.
- **Share moved:** UNSURE -> ACCEPT: 0 of 1,332 (0.0 %); UNSURE -> REJECT: 0 recommended (the maximum would be 1,332 = 98.5 %, not defensible). The 1,332 `access_unclear` documents stay UNSURE.
  The only route to more yield for la diaria is evidence about the free quota (how many non-libre articles an anonymous reader gets and which are flagged exclusive): a live observation, not
  stored bytes. If measured, the stored page is still no per-page decider; it would be a quota rule, which the codebook leaves open (CPD-0057 point 2 is about actual readability).

## Candidate rule(s)
1. `uy_ladiaria` (host `ladiaria.com.uy`): class `libre` iff JSON-LD article node `isAccessibleForFree` is true AND `<body>` has class token `is-public` AND the page contains `ld-public-pill`
   with `aria-label="Artículo libre"`. Missing/disagreeing -> no class (= /5). Effect on the current stock: 0 documents moved (the 3 ledger ACCEPTs already are). Optional value: it documents the
   positive evidence by three agreeing places, as /7 does for cr_la_nacion.
2. No rule for the not-libre pages: they remain `access_unclear` (UNSURE).

## What this cannot show
- Whether any non-libre page is free to an anonymous reader (quota, credit counter, exclusive flag are JS/server state outside the stored copy; n = 3 non-libre live loads, 1 complete).
- That "libre" pages are always complete or that the pill cannot appear on pages restricted later (7 pages, 1 live load).
- Anything about the 76 pages outside the ledger beyond the counts above; anything about Brecha (not in this corpus).
- Scale of a possible quota rule: no number exists, none is invented here.
