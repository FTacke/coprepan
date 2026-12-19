# Access detection and scientific yield: consolidation of 2026-12-19 (Session E, second run)

**Status: diagnosis, development signals and a recommendation. Nothing is adopted, activated or lifted.** Offline throughout; no publisher request was made. Source:
the stored pages of the four outlets (read-only, decoded copies in the run's scratch), the existing evidence of 2026-12-07 (`access_check_2026-12-07`) and of the
requalification of this morning. Study reports of the subagents: `study_*.md` in this directory. Agent figures are readings and counts, not human gold.

## 1. Was the live observation done? No — and it could not have answered the question

The brief allows at most 18 transport requests per outlet and 54 in all, side requests included, after a formal authorisation. Not used, for two reasons that hold independently:

* **The budget is below one page.** The only live check so far (2026-12-07, headless Chromium, the instrument `scripts/access_check.py`) spent 274 transport requests on 16 loaded pages
  (17.1 on average; 21 to 55 for the first load of a site, "largely the scripts that could raise a wall, which were deliberately let through"). A rendering check with 18 requests
  per outlet observes about one page. A wall that depends on a meter or on reader state (the question for all three outlets) cannot be seen on one page.
* **A plain request shows what is already stored.** Without the scripts the server sends the bytes the pack already holds; a wall that a script injects is invisible to it.
  Complete text in the HTML is, as the brief says, no evidence of free access (the same pages were complete in the stored copy and withheld live on 2026-12-07).

So the offline scope was completed and the observation is not recommended at this budget (decision D4 in `OPERATOR_DECISIONS.md` of the requalification folder).

## 2. What the stored pages can decide

| outlet | documents | `/5` today | what the page states per article | what offline rule is defensible | documents moved to ACCEPT |
|---|---|---|---|---|---|
| `uy_ladiaria` | 1,352 in the ledger | 1,332 UNSURE (`access_unclear` only), 3 ACCEPT, 17 REJECT | a class **only for the positive side**: "Artículo libre" in three agreeing places (JSON-LD, body class `is-public`, visible pill) on 7 of 1,428 stored pages; all other signals are constant on every page | `ladiaria_libre` (all three agree) hardens the 3 existing accepts; no rule for the other 1,421 pages (the wall depends on reader state, not on stored bytes) | **0** |
| `es_el_mundo` | 420 (397 UNSURE) | 482 of 507 pages UNSURE, 17 REJECT `paid_teaser`, 6 too short, 2 ACCEPT | three agreeing premium statements (dataLayer twice, one meta tag), **identical on all 507 pages** ("0", "abierto", "abierto"), including 64 pages tagged `NLPremium` | the teaser repair below; "abierto" as positive evidence is refused (it would release 482 pages on a statement that does not discriminate) | **0** |
| `mx_noroeste` | 21 ledger documents (27 stored pages, one 24-hour window) | 1 ACCEPT, 18 UNSURE, 2 REJECT | JSON-LD `isAccessibleForFree` false on 24 of 27 and the wrapper class `jupiter-paywall-content` on the same 24: the publisher's own "not free"; the actual paywall is an external object that is not stored | none: the only non-text evidence says "not free" on every one of the 18 | **0** |

Cause of the large UNSURE blocks: the publisher declares "not free" (structured data and a paywalled-part marker) and the page shows no wall prompt, so `/5` has a declaration and nothing else
(`access_unclear`). That is the correct reading of the evidence; it is not a defect to repair by lowering the gate.

### The repairable defect: false `paid_teaser` on `es_el_mundo`

`/5` rejects a page as a paid teaser when its BODY is under 0.9 of the stated article text. On this outlet related-link blurbs inside the stated text make a complete BODY look short.
`page_signals.short_is_truncation` additionally requires that the BODY does **not** reach the end of the stated text. On all 507 stored pages `short` fires 17 → 0; all 17 decisions change REJECT → UNSURE,
none in another direction, no new ACCEPT; synthetic teasers (BODY cut at 30/50/70/85 %, 495 pages) stay flagged (494 or 495 of 495), a stated-text prefix at 89 % only 478/495 (window boundary). The 17 pages designed the rule, so
they are not test evidence, and **no real truncated El Mundo page exists in the stored set**, so no independent test is possible. A correction of a false rejection, not a yield gain.

## 3. The two held outlets: remaining misclassifications

Signals found (module `src/coprepan/page_signals.py`, in no ruleset; `study_co_cr_advertorial_truncation.md`):

* **Unlabelled betting advertorial** (`co_el_nuevo_siglo` K004): every sponsor field is empty on all 389 pages, including K004; the vocabulary density is 3.09 per 100 words against 0.37 for the next highest page. The condition
  (at least 8 hits and 1.5 per 100 words) flags 2 of 389 pages: K004 and one further page found by the same lexicon. Betting only; other native advertising has no structural marker.
* **Paid brand content** (`cr_la_nacion`): the platform prints "Este contenido fue producido para un anunciante y publicado por Brand Voice." on 15 stored pages: 13 `/brandvoice/` and 2 `/revista-perfil/` pages that the address rule of `/7` misses.
* **Truncated stored text** (K018): neither outlet marks truncation. A last paragraph without terminal punctuation, at least 6 words, ending lower-case, flags 8 or 9 of 389 `co_el_nuevo_siglo` pages (by reading, about 2 of 8 are cut sentences and 5 are complete sentences without a full stop) and 13 of 1,123 `cr_la_nacion` pages (none of 10 read was cut). It can route to UNSURE, never to REJECT. For `cr_la_nacion` the CMS's own word count gives a ratio 0.97–1.47 on all pages: nothing there is shorter than the CMS says.

**None of these can be qualified.** Each rests on one or two known cases that were also used to find it; no unexposed positive page exists. They stay development signals; the holds `SH-2026-12-04-1/-2` stay.

## 4. The extractor version in adoption, processing, stock and CSD (§3 of the brief)

One extractor and one CORE rule are pinned uniformly and with no per-outlet switch: `adoption.py:11-12` (never imported), `scientific_processing.py:444-476, 671, 704`, `scientific_stock.py:198-199, 261, 293`,
`csd/press.py:80, 125-155, 254` and the constant layers `128, 131`, `csd/press_incremental.py:176-181`, `config/scientific/processing_scope.json:9-11`. A replay compares `sha256(extracted.payload)` with the row's
`extraction_payload_sha256` and raises `ExportRefused` on a mismatch (`export_candidates` 704-706, `press_incremental` 181-185, `backfill_identity` 293-295): **a `0.4.3` row would be refused today**, and
`csd/press.py` would label mixed rows `0.4.2`. A per-outlet switch therefore touches six places and a scope version: a document with a terminal row under a carried scope version is never reprocessed, and a changed scope
version needs its own decision (AGENTS.md §11; `press_incremental` then requires `rebuild`). That is a coordinated change with the Dataset/CSD sessions; it is **not built here**. (Source: subagent `asyncfit`, file:line as of main 1ebff1f.)

## 5. Consistency with Session D's asynchronous preservation (§5)

Consistent on all points that matter to the scientific side; two small points for Session D:

* Unit intakes never read the preservation ledger, the worker directory or receipts (`scientific_processing.plan` takes unit records; the ledger only for legacy documents). A unit is published only when every delivered 2xx item is
  `RAW_PRESERVED` and every pack sealed (`intake_adaptive.publish_units` 484-554); units are written whole or not at all (`write_bytes_exclusive`). No double processing (terminal rows per scope version, write-once units, `units_checked.jsonl`),
  no skipped pack (a non-sealed pack is left due and reported), the CSD press reads only new bytes of the processing ledger and re-checks the unit digest and authorisation.
* **M1 (latency only):** the idle-tail publish trigger is `if state["worker_pass"]["applied"]` (`intake.py:965`); a pack whose derivation failed does not trigger it, so the unit waits for the next trigger. No loss.
* **M2 (gap, not caused by Session D):** the start gate's stock-freshness check is `if plan["controller"] == intake.CONTROLLER_5` (`scripts/intake_operator.py:365`) while the other adaptive sites use `ADAPTIVE_CONTROLLERS`; a `/6` plan therefore starts
  without the FRESH-stock requirement (inside the intake the stock only paces: FRESH 0.95, STALE 0.5, MISSING 0.25). A one-line change that belongs to Session D or the operator.
* Unknown (not checked): whether the ledger's append is atomic against a concurrent reader (`LedgerTornTail`), which predates the worker and concerns legacy documents only; whether processing ticks keep the stock under the 12 h limit across a CO.RA.PAN night.
* The stock's `pending` counts only documents inside a unit, so a worker backlog makes it undercount; not a correctness issue.

## 6. Expected scientific gain and the adoption recommendation

| item | offline gain in CORE documents | upper bound if an operator decision changed the evidence reading | risk of that bound |
|---|---|---|---|
| `uy_ladiaria` | 0 | up to 1,332 (all `access_unclear`) if "declared not free but shown complete" counted as free | of the 3 not-libre pages loaded live on 2026-12-07, 2 were withheld by a wall (n = 3; validates nothing, shows the risk) |
| `es_el_mundo` | 0 (17 false rejections become UNSURE) | up to 397 documents (482 pages) if "abierto" counted as free | the statement is identical on all pages, including 64 `NLPremium` pages: it discriminates nothing |
| `mx_noroeste` | 0 | up to 18 documents | the publisher declares "not free" on all of them; the paywall object is not stored |
| `co_el_nuevo_siglo` | 0 until the hold is lifted | 341 ledger documents become eligible when D1 is decided and the switch exists | 2 of 20 fresh accepted pages were `no` |
| `cr_la_nacion` | 0 (the two extra brand-content pages are rejections) | about 18 documents of 1,034 | 5 of 10 accepted `free`-class pages were sponsored |

**Recommendation: adopt no CORE version.** `/6` stays unqualified (a host allow-list from a one-visit live observation of two other outlets, no untouched test); `/7` stays a candidate whose platform-class idea
is sound where a platform states a *discriminating* class (`cr_la_nacion`) and empty where it does not (`uy_ladiaria`: positive class only; `es_el_mundo`: a constant). No new variant was built: the signals of
this run are functions in no ruleset. The expected additional CORE yield of anything an offline rule can justify is **0 documents**; every non-zero figure above is an upper bound that depends on a policy
decision the evidence argues against.

## 7. What this cannot show

No reader-side observation exists for any of the three outlets beyond the 2026-12-07 pages. The stored copy contains what the server sent, not what a reader sees. All signals were derived on the pages they are
measured on, and the pages the agents opened individually (about 60) are development pages that no test panel may use. No fresh independent panel was drawn, because for none of the three outlets
a rule exists that a panel could test against an independent reference (an agent reading the same stored markers would reproduce the rule, not test it).
