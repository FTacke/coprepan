> **Study report, 2026-12-19 (Session E, CPD-0067).** Written by a Claude subagent of this workflow (Sonnet, medium) from the stored pages only: offline, read-only, no publisher request. It is **development evidence, not a qualification and not human gold**. Every figure comes from the scripts the agent ran (kept in the run's scratch, reproducible); the consolidated reading is [`ACCESS_CONSOLIDATION_RESULT.md`](ACCESS_CONSOLIDATION_RESULT.md). Fetch ids the agent opened individually are development pages and cannot be test panel.

# es_el_mundo: access state and false paid_teaser (offline, 507 cached pages)

Scripts (all in this directory): s1/s2/s3.py (marker surveys), s4.py (recompute /5 on pinned extraction, 507 pages; s4.pkl), s5.py, s6.py, s7.py, proto.py.

## A. Access class
- Recomputed /5 on all 507 pages (s4.log): UNSURE 482 (access_unclear), REJECT 23 (17 paid_teaser, 6 too_short+access_unclear), ACCEPT 2.
  (The 397/16 in the cause report count ledger documents, 420 docs; here 507 pages, hence 17 teaser pages = 16 docs + 1 with NLPremium.)
- JSON-LD isAccessibleForFree=false: 505/507 (the 2 others are non-article pages, BreadcrumbList/NewsMediaOrganization only, and are the 2 ACCEPTs: a separate defect, non-article pages accepted).
- Platform's own class, three places, all agree on all 507, with ZERO variance:
  `ueDataLayer.be_content_premium="0"` (507), `ueDataLayer.be_content_premium_detail="abierto"` (507), `<meta name="cXenseParse:une-premiumDetail" content="abierto">` (507). Joint table: 507 x (0, abierto, abierto).
- 64 pages carry tag `NLPremium` (link /premium.html) and are still 0/abierto. One of the 17 teaser pages is among them. NLPremium: 63 UNSURE, 1 REJECT.
- No wall prompt hits (paywall_prompt_hits=0 on all 507), no hasPart. Other markers (isPremium/suscriptor in sessionStorage ad scripts, `ue-cintillo-premium`, `ue-paywall-visible` listener, `data-ue-is-premium="false"` on related-teaser list items) are present as site boilerplate on (nearly) every page; they do not vary per article.
- Answer: a per-page class exists in the page (premium flag + `premium_detail`), unlike cr_la_nacion, but in this sample it never takes any value except "open". It contradicts the JSON-LD "not free" on 505 pages and is silent on the NLPremium tag. So it decides 0 of 482 UNSURE pages in the sense of discriminating free from premium: the sample contains no premium/registered example, hence the field is untested as a discriminator. If "abierto" were taken as a positive free statement it would release all 482 (100 %), which is exactly the unvalidated, un-discriminating reading the principle forbids (la diaria/cr_la_nacion: markup said open or text was present, a script walled it). The single live observation (1 page, complete) is not enough.
- What would settle it (not done; needs the authorised live observation): pages from the platform's "premium" section (/premium.html links, NLPremium-tagged) loaded once, to see whether be_content_premium != 0 or detail != "abierto" ever appears and whether the 64 NLPremium pages are complete or walled.

## B. False paid_teaser
- 17 pages (list in opened_fetch_ids.txt; ft1: prefix omitted below): d2a91ae0 a3ab85f8 b2295873 46d50e24 88aee5be fc046419 3eb4da2e 31175d2c 6740a715 b77f3ea8 4500ba86 9582518c 5f48539a a0a10c30 c1527a21 a478bb3d 164a7085 (3eb4da2e is the NLPremium one).
- Mechanism (as /5 `access_decision`): declared_not_free (505/507) and `short` = stated_body_text_characters >= 1000 and BODY chars < 0.9 x stated. Ratios of these 17: 0.74-0.896 (e.g. 0.884, 0.896, 0.893 just below 0.9). Wall hits 0. The words missing from BODY are the related-link blurbs glued into the stated articleBody (confirmed by the cause report's position test); BODY reaches the end of the stated text.
- Proposal (narrowest): keep /5's `short` threshold and the declared_not_free gate, and add one condition: `short` counts only if the BODY does not reach the end of the stated text (its last 12 words are not found, in order, in the last 10 % of the stated word sequence). A teaser stops early, a blurb-glued full article does not. Wall prompt rule unchanged. Prototype: proto.py `short_test`.
- Test over 507 pages (s7.py): short fires 17 -> 0; decision changes 17, all REJECT -> UNSURE (access_unclear), none in the other direction; no ACCEPT created. The pages are the 17 above (s7_changes.json). Net effect on yield: 0 (UNSURE, like the other 482); it removes false rejections only.
- Genuine-teaser check (synthetic, so a reading not gold): BODY truncated to 30/50/70/85 % -> flagged 495/495, 495/495, 494/495, 494/495; stated text prefix at 30/60/85/89 % -> 495/495, 495/495, 495/495, 478/495. The 17 misses at 89 % are cuts just inside the final-10 % window (a boundary effect of the 10 % tail; a window of 5 % closes it). The 1 miss at 70/85 % was not inspected.
- Caveats: the 17 rejected pages were used to design this (opened_fetch_ids.txt): they cannot also be the test. A fresh test needs El Mundo pages with real truncation, none exist here (no wall observed on any page). The prototype is tuned on no other page, but its false-reject cure rests on only these 17.

## Candidate rule(s)
1. Teaser: as in B (`short` requires "BODY does not reach the stated end"). Needs a real-truncation fresh panel before use.
2. Access class for es_el_mundo: reject (`platform_premium`) if be_content_premium != "0" or premium_detail not in {"abierto"}; this never fires in the 507 pages (protective only). Do NOT treat "abierto" as positive free evidence.

## What this cannot show
Whether premium/registered pages ever exist in the stored set or what values they would show; whether "abierto" on the 64 NLPremium pages is true; whether a script hides text (needs live observation); real teaser behaviour of the rule; the 2 accepted non-article pages need a separate fix (page type).
