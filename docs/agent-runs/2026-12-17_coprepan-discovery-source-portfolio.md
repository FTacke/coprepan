# 2026-12-17 — CO.PRE.PAN discovery: source portfolio and qualification preparation (session `Coprepan_Discovery`)

```text
Status:              PASS for the offline scope (transfer, reconciliation, inventory, program, tests);
                     the live qualification is NOT done and NOT authorised (by the brief)
run_started_at:      not read from a clock at the start; first clock reading 2026-12-17T14:01:36+01:00 is the last one taken
                     before this report was written, not the true end
run_ended_at:        last clock reading after the push of the work commit (see the branch)
timezone:            Europe/Berlin
Kind:                diagnosis + implementation of a not-activated offline tool + documentation (no production activation)
EXTERNAL_API_USAGE = NONE
Network:             none: no publisher request, no feed or sitemap fetch, no search, no external API
Branch / worktree:   discovery/2026-12-17-source-portfolio (from main b9eb43d), worktrees/coprepan/discovery-portfolio
```

**What the status does not claim.** No route of the 203 works, no new source is eligible or independent, no yield is expected
(`words_expected = NOT_YET_MEASURABLE` everywhere), nothing is registered, authorised, probed or lifted. A research hit is a
hypothesis from passive research of a third party; an ordinal "balance value" is a reading of stated components, not a forecast.

## 1. Operator brief and scope

Brief `CO.PRE.PAN_v3 – Session_Discovery: Source Portfolio & Qualification Preparation` and its binding completion criteria
(all 145 known hypotheses reconciled; all 102 research records and 203 addresses assessed; per record a disposition, a next step
and the approval need; nothing passed over silently; qualified, held, to-be-qualified and unsuitable sources kept apart;
structure by country, newspaper, channel, priority and expected contribution to balance; incrementally continuable).
Authorised: offline analysis, transfer of the research, implementation and targeted offline tests of a not-activated discovery
extension, documentation, preparation of the qualification. Not authorised: publisher probes, crawler requests, live
collection, lifting a hold, production activation, changes in other repositories.

## 2. State at the start

- `main` `b9eb43d` (CPD-0063 executed), clean except two untracked research files in the checkout root.
- Other worktrees (not touched): `continuous-processing`, `crosscorpus-dataset` (CSD clean baseline), `legacy-archive-contract`,
  `legacy-freeze`, `newfs-phase-b`, `newfs-phase-d`. This run works in its own worktree and its own branch.
- `config/acquisition_policy.json`: `external_acquisition = disabled`. Acquisition gates are open (`docs/STATUS.md` §5).
- Reference repositories: not touched.

## 3. Transfer of the research (verbatim)

| File in the root of the main checkout | Canonical place | sha256 (identical at both places) |
|---|---|---|
| `CO.PRE.PAN_Source_Discovery_2026-12-17.json` (820,743 bytes) | `config/source_discovery/research/` | `c41cb497…da1ac` |
| `CO.PRE.PAN_Source_Discovery_2026-12-17.md` (222,296 bytes) | `docs/corpus_supply/research/` | `9d59ee92…2631` |

Both are LF, no BOM; `cmp` and `git hash-object` agree between source and copy; the pins are in
`config/source_discovery/portfolio/inputs.json` and enforced by a test. The two root files are removed from the root of the
main checkout only after the commit and a repeat of that comparison (§10).

**What was read.** The framing (header, §1, §1a, §2, §3), the whole Costa Rica section and §5/§6 of the Markdown were read line by
line. The other 19 country sections were not read line by line in Markdown: the JSON, of which the Markdown is a rendering, was
consumed programmatically in full (all 102 records with every field, 203 routes, 145 baseline hypotheses, 20 country cells). The
two files were compared structurally: 102 record headings equal the 102 research ids, all 203 route URLs occur in the Markdown,
the priority of each heading equals the JSON. This is a structural check, not a proof that every sentence agrees.

## 4. Reconciliation with the repository (measured: 39 checks in four groups plus one git check, mismatches: none)

**Corrected in the closing session (§14).** The first version typed the numbers of the 2026-12-17 baseline into the checks, so a second
research file or a legitimate registry change would have failed the build. The checks are now four groups: `FILE_INTERNAL` (11: each
research file against its own declared summary, counts measured, nothing typed in), `FROZEN_BASELINE` (20: the claims of the 2026-12-17 file
about the repository, with their expected numbers in `inputs.json` `frozen_baselines`, pinned to the evidence files as they were; if a pinned
file legitimately changes later the affected check reports `DRIFT`, not an error, and a wrong claim against unchanged evidence is still a
`MISMATCH`), `INVARIANT` (2: nothing is authorised), `OBSERVED_NOW` (6: today's repository, no expectation). Only `MISMATCH` fails. The
list below describes what the frozen and internal checks say; the numbers are those of the 2026-12-17 baseline.

Builder `scripts/build_discovery_portfolio.py` reads the research file and the repository's own evidence and checks: 145 distinct
hypotheses; registry 126 outlets, 114 registered; disposition of each hypothesis equals `qualification_dispositions_2026-10-09.json`;
registration state equals the registry (19 not in the registry); IN5 plan has 77 outlets and `in_wave_plan` equals membership;
37 registered outlets are absent from the IN5 plan (what is evidenced: absence from that plan, earlier plans were not examined); stock totals (15,397,848 counted BODY words, 29,634 documents, 72 outlets with words,
monthly 2,499,248 / 3,618,198 / 9,280,402) and every per-outlet word count equal the scientific result of 2026-12-14; the two scientific holds
equal `config/monitoring/source_holds.json`; the 17 October access holds equal the readiness hold list; `known_status` of each record equals its hypothesis; 203 routes
with 203 distinct URLs and `registry_url_match` equal to presence in a registry channel; no "new" source shares an origin host or a
name (within its country) with a known hypothesis; no record and no route is authorised.

**One check done once, with git, not by the builder:** the research states that nine discovery-relevant files have the same blob ids at its base and at main `b9eb43d`. All nine blob ids at `b9eb43d` equal the ones the research recorded (0 mismatches, measured 2026-12-17). It is not a build-time check because those files may change legitimately later (this very run appended a note to `docs/corpus_supply/INDEX.md`, one of the nine); the first build had it as check R19 and failed on that note, so it was removed from the builder.

One check had to be corrected before it passed: R17 first compared the 17 October-held outlets with `held_origins` only; seven of
them are held by a **URL** (`held_urls`), not by an origin. The check, not the research, was wrong.

## 5. The inventory (what it contains)

`config/source_discovery/portfolio/portfolio_inventory_2026-12-17.2.json` (version `.1`, the first build, stays as history; `.2` carries the corrections of §14; all counts below are unchanged between the two), deduplicated by stable entry keys
(`research:<id>`, `hypothesis:<outlet_id>`, `route:<sha1>`), each with an `entry_hash`.

**Research records by finding class (102):** NEW_SOURCE 32 (30 candidates plus the two deferred elTOQUE and 20minutos),
REDISCOVERY 38 (known hypotheses; one of them deferred), CHANNEL_ADDITION 19 (productive registered outlets, further routes),
SCIENTIFIC_PROBLEM 4, ACCESS_HOLD 9.
**By decision:** propose registration then qualify 46; qualify the channels of a registered outlet 16; add routes to a productive outlet 15
and 4 more with concentration limits; resolve identity then qualify 5; hold respected, no probe 9; scientific review on existing bytes 4; deferred 3.
**Routes (203, 192 distinct URL forms):** by use — listing-rule candidate 120, registered channel 22, archive candidate with a date in the
address 14, standard channel candidate 7, selective secondary 10, third-party hint to be confirmed first 8, blocked by a hold 10, not useful
until scientific requalification 7, deferred 3, evidence only 2. All `NOT_PROBED`, none authorised.
**The 145 known hypotheses (ledger):** qualified productive 59; productive with a scientific usability problem 9; access hold 21;
scientific hold 2; legal hold 1; registered, in the plan, no items 3; registered, not in the last plan 20; proposed, open 9; no evidenced channel 17;
closed 2; no origin 2; other 0. Every ledger entry names its program reference and next step; 75 of the 145 have no research record in the file and say why.

Per record: finding class, qualification state, decision, tranche and sequence, approvals, blocking conditions, October reason, flags,
a **profile proposal** (profile text, special-profile tags, publisher group, independence status, registry attributes left unknown —
not a registry record), an ordinal balance reading with its components, whether a candidate rule is needed, route keys, and the
research's own reason, next step and limitations kept verbatim (German) with the record. Hand-written judgements are in
`reviews_2026-12-17.json` (tags, publisher groups, open relations, tranche assignment, notes); everything else is derived by rule.

## 6. Findings that change the picture

1. **37 registered outlets are absent from the IN5 plan** (the first version of this report said "never in a plan", which is not evidenced: earlier plans were not examined): 17 carry an October access hold, 16 are covered by research records, **4 are covered by
   neither** (`cu_5_de_septiembre`, `cu_periodico26`, `pa_panama_24_horas`, `ve_analitica`): tranche `Q6`, the cheapest additions (no registration needed), still without any research in the file.
2. **The report's D3 list is only partly backed by its own evidence.** Of its nine "date archive" entries, only PE-R01, EC-R01, DO-R01 and UY-R01 have a
   route with a date in its address; PA-R01, AR-R01, SV-R01 and PR-R01 have paginated listings or feeds only, and the route of GT-R01 labelled
   `date_filter_archive` carries no date. They stay with their breadth tranches; `ARCHIVE_CANDIDATE_Q4` is reserved for routes with a date in the address (14 routes).
3. **October/November gap without a dated route:** of the eight countries with the lowest October plus November share (MX 18.9 %, AR 19.7 %, PY 26.0 %, UY 27.7 %, CL 31.9 %, VE 35.5 %, CO 35.7 %, BO 35.8 % — measured, stock of 2026-12-14), **MX, AR, PY, CL, VE and CO have no route with a date in its address in the research evidence**; for them October and November are reachable only through listings or feeds, or need a research increment. Costa Rica has no stock and therefore no share.
4. **Concentration limits what route work can do:** more routes of Montevideo Portal (98 % of Uruguay), Confidencial (78.8 % of Nicaragua), 14ymedio (54.7 % of Cuba) and El Universal (100 % of Mexico; October share 1.3 %) improve months at best, never outlet balance. They are marked `ADD_ROUTES_CONCENTRATION_LIMITED` and ordered last in their panel.
5. **Publisher independence is mostly open:** nine groups documented by the research (La Nación/Grupo Nación; Diario Extra/Grupo Extra; Correo del Sur and El Potosí/Editora del Sur; Primera Hora and El Nuevo Día/GFR Media; La Prensa and El Heraldo HN/OPSA; …) are counted once; for 54 records independence is open per the research's own wording and for 8 of the 32 new sources the research says nothing. Five open relations are listed (`relations_open`), among them Diario Cambio vs El Telégrafo (UY) and the La Jornada Maya brand, whose parent's origin is under an October access hold (no inference).
6. **42 records carry a special-profile tag** (weekly, university-supported, broadcast origin, state or party organ, exile or abroad-based publisher, investigative, bilingual editions, syndication risk, …); the first version counted 56 because it also tagged regional titles (corrected, §15). Tags of a separate editorial stratum are never counted as general daily news; identity flags (domain change, publisher abroad) are noted but do not exclude. **Regional general dailies are ordinary candidates** (23 records carry `REGIONAL`, 4 `NATIONAL`, 75 `NOT_ESTABLISHED`): see §14.
7. **Candidate rules:** 80 records need a candidate rule. None is written: `config/candidate_rules.json` forbids guessing a rule from an assumed URL structure; a rule is written from preserved listing bytes after Stage S2.
8. **Three route hosts differ from their outlet's origin** (a CDN host for El Mundo ES, `grupoanimal.mx` for Animal Político, an `api.` host for ABC Color): they need the identity gate first.

## 7. The qualification program (proposal; nothing authorised)

`config/source_discovery/portfolio/qualification_program_2026-12-17.2.json`. **Stage ladder:** S0 offline desk (identity, imprint, group, hold cross-check, registration or channel proposal, URL-class exclusions, rule request) → S1 authorization and policy state → S2 live channel qualification → S3 live item sample → S4 offline evaluation with Session_E (qualified BODY words per request, reuse, months) → S5 operator decision. Only S2 and S3 touch the network. **Gates:** `G_REG`, `G_LIVE`, `G_BACKFILL`, `G_HOLD`, `G_SCI`, `G_RULE`, `G_IDENT`. **Stop rules:** any 401/403/429/CAPTCHA/bot challenge/paywall stops the path and is recorded as a hold; no alternative path; no retry only to use a budget.

**Request cap:** taken from a sourced precedent, `DOA-2026-11-14-2` (≤ 18 requests per outlet including robots and redirects, ≤ 8 article requests). It is proposed for reuse and is an **upper bound for drafting, not a forecast**; the operator sets the real cap.

| Tranche | Owner | Entries | Content |
|---|---|---:|---|
| E0 existing bytes | Session_E | 4 | CR-R01 La Nación, UY-R05 la diaria, UY-R06 El Observador UY, ES-R02 El Mundo ES; no new request |
| Q1 Panel A | D | 12 | the report's twelve, **kept**: CRHoy, Delfino, El Observador CR, El Mundo CR, El Telégrafo, Diario Cambio, La Prensa NI, Nicaragua Investiga, La Razón, Los Tiempos, Diario El Mundo SV, La Prensa Gráfica; ordered by country attainment and feasibility (registered with channel first, identity cases next, registrations last) |
| Q2 breadth, weakest five | D | 20 | special strata and further titles; concentration-limited routes last |
| Q3 Panel B | D | 10 | Cuba, Mexico, Puerto Rico, P0 |
| Q3B breadth B | D | 11 | P1/P2 and special strata of the three |
| Q4 dated archives | D | 3 | PE-R01, EC-R01, DO-R01 (plus UY-R01 from Panel A); needs `G_BACKFILL` |
| Q5 breadth, other countries | D | 30 | ordered by country attainment |
| Q6 registered, absent from the IN5 plan, not researched | D | 4 | see finding 1 |
| H hold respected | hold owner | 9 | no probe, no alternative path |
| X deferred | operator | 3 | UY-R08 LARED21, CU-R08 elTOQUE, ES-R03 20minutos |

**First live authorization draft** (to be written by the operator or on his instruction): Panel A plus Panel B P0 = at most 22 outlets, **upper bound 396 requests**; of the 22, 14 first need `G_REG` (an applied registration proposal), 8 are registered; archive routes excluded.

## 8. Approvals needed, and what stays uncertain

**Needed, in this order:** (1) the operator accepts or amends the portfolio as the basis; (2) registration proposals for the entries that need `G_REG` after S0 (precedent: gate O-11); (3) a live qualification authorization with named outlets, caps, window, quiet windows; (4) `G_BACKFILL` for any archive route, with the question below; (5) hold-owner decisions for the nine hold entries (never from research evidence); (6) Session_E requalification for the four existing-bytes cases; (7) reviewed candidate rules after S2.

**Open questions that are the operator's:** how the quarter end (2026-12-31) bears on acquiring October and November material — quarter is by publication date, and the research report asks for the scope of Q4 acquisition to be clarified before the change; this run did not decide it. Whether broadcast-origin, party/state, exile and movement-aligned outlets enter the corpus as separate strata is a scientific decision, not made here.

**Uncertain, not resolved offline:** whether any of the 203 routes works, is complete, or is allowed (robots and policy state are read live); whether wave-observed holds (NI-R04, BO-R06, HN-R02) still apply today (runtime state, not offline); the legal and publisher identity of every new source; whether 'new' sources are original or syndicated; the research's search-index statements (dates, counts such as the 1,880 archive records of El Comercio EC) are third-party observations of a search index, not measurements by this project. Costa Rica has no stock, so its month balance is unknown.

## 9. Interfaces

**Session_E:** CR-R01 (hold SH-2026-12-04-2), `co_el_nuevo_siglo` (hold SH-2026-12-04-1, not a research record), UY-R05, UY-R06, ES-R02; further usability cases in the stock that are not discovery questions: `ar_la_nacion`, `ar_perfil`, `co_el_espectador`, `co_semana`, `es_abc`, `es_el_correo`, `es_eldiario_es`. Holds stay until a documented requalification; no new request for these. For every live tranche Session_E owns S4 (CORE/BODY sample, reuse and syndication).
**Session_D:** all other tranches; S0 is offline and can start now; the first live step is S1 under an operator authorization; the nine hold entries go to the hold owner. Operational blockers the research names (asynchronous preservation, body-less pack finalisation, hold feedback, URL-class filter) are D's and were not examined here.

## 10. Files, tests, tree

**Created:** `config/source_discovery/research/` (1 file, verbatim), `docs/corpus_supply/research/` (1 file verbatim, 1 generated), `config/source_discovery/portfolio/` (`inputs.json`, `reviews_2026-12-17.json`, generated inventory and program), `scripts/build_discovery_portfolio.py`, `tests/test_discovery_portfolio.py`, this report.
**Changed:** `docs/STATUS.md` (one dated paragraph), `docs/architecture/INDEX.md` (one row), `docs/architecture/TERMINOLOGY_AND_NAMING.md` (§33, new vocabulary), `docs/corpus_supply/INDEX.md` (one note), `tests/suites/foundation_contract.txt` (one line).
**Moved, deleted, overwritten:** the two root files are copied, not moved; they are deleted from the root of the main checkout after the commit and a repeat byte comparison (see the closing states). Nothing else deleted or overwritten. No historical artefact, hold, registry entry, policy, plan or evidence file was edited.
**Tests:** `python -m pytest tests/test_discovery_portfolio.py` → 14 passed (measured 2026-12-17, after the corrections of §14). The wider suite result is in §11.
**Tree classification:** every changed or untracked entry above is *committed* on the branch; nothing is left untracked or ignored.

## 11. Checks

- `python -m pytest tests/test_discovery_portfolio.py tests/test_repository_contract.py`: 156 passed (closing session).
- `python -m pytest --suite foundation_contract tests` (the suite that now includes the new test): **2615 passed, 18 skipped, 0 failed** in 630 s (measured 2026-12-17, closing session, after the corrections; the first run before them was 2611 passed). The skips are existing ones (e.g. `pyarrow` not installed for three CSD tests; applied registration proposals). An earlier run with `-x` stopped at the build-time check R19 (see §4) and was repeated in full after the fix.
- `python scripts/build_discovery_portfolio.py --check`: outputs equal a rebuild.
- No test wrote a tracked file; the full suite ran before the final report edits.

## 12. Closing states (five different facts)

First delivery (brief 1) left the work on the branch; the second operator brief of the same day (closing session, §14) asked for the
coordinated integration after a conflict check. The states below are the final ones.

- **Report published on `main`: yes**, with `scripts/publish_run_report.py publish ... --status PASS` (documentation-only commit); the
  published copy is updated with `--update` if the final state differs.
- **Changes committed:** yes, on branch `discovery/2026-12-17-source-portfolio` (first delivery `d7f41ce`, `18950d1`; closing session in the commit after them; `git log` has the hashes).
- **Merged into `main`:** yes, by a non-fast-forward merge of the branch after a conflict check: the only commit that `main` gained meanwhile (`a856172`, CSD preserve) touches `src/coprepan/csd/`, `scripts/csd_press.py`, `tests/test_csd_preserve.py` and one CSD document, none of which this branch changes; no parallel session was working in the main checkout.
- **Pushed:** `main` and the branch to `origin`: yes (the pushed `main` contains exactly the local commits that were reviewed: the CSD commit a856172 already on `origin/main`, this merge and the report publication).
- **Worktree removed:** with `scripts/worktree_closure.py remove` as the last act; the result is in the operator report.
- **Root copies:** the two research files were removed from the root of the main checkout only after the committed blobs were proven byte-identical to them (`git hash-object` and `cmp`, both files); `git status` of the main checkout is clean again.

## 13. Recommended next run (exactly one)

**Offline S0 desk review of Panel A and Panel B (22 outlets) by Session_D**: identity, imprint and publisher group from the publishers' own pages as far as passive sources allow, registration proposals for the 14 unregistered entries drafted in the existing proposal format (unknown attributes left unknown), the four Q6 outlets reviewed, hold cross-check, and a draft authorization for the first capped live qualification. No network, no registration applied; the live step follows only on the operator's authorization.

## 14. Closing session: corrections and handover for the next day

Same day, same branch, same limits (no research, no S0 round, no registration change, no request, no hold lifted, no acquisition planning).

**Corrections made, each tested (`tests/test_discovery_portfolio.py`, 14 tests):**
1. **Incremental extension is real now.** The builder separated frozen from dynamic checks (§4). A second research file is appended to
   `inputs.json` with its sha256; it is checked against its own declared summary, not against typed-in numbers; a record it re-issues
   unchanged keeps its `entry_hash` (provenance is not content); a changed record is the only one reviewed again; a record the review layer
   does not assign yet waits in tranche `U_NEW_RESEARCH_UNASSIGNED` (no live candidate, no cap, `review_state NEEDS_TRANCHE_REVIEW`);
   outputs are versioned by `output_version` (now `2026-12-17.2`; `.1` kept as history; `--delta <old inventory>` lists what changed).
   Test: a synthetic second file with one updated record (extra route) and one new record is processed; exactly the new record, its route and
   the extra route are added and exactly the updated record changed; a file that misstates its own summary is caught; a legitimately changed
   registry (one registration state, one added outlet) gives `DRIFT` and a drift list, not an error; a wrong claim against unchanged evidence is a `MISMATCH`.
   Not covered: a later file whose schema differs from the first; a route address shared by two records is keyed with the record id (not exercised).
2. **Unsupported statement corrected.** "37 registered outlets were never in a plan" is replaced by what is evidenced: absent from the IN5 plan
   (earlier plans were not examined). Changed in the builder (tranche Q6 title), the generated files, the report and the terminology table.
3. **Regional general dailies are wanted and admissible.** `REGIONAL_PRESS` and `BILINGUAL_REGIONAL` are removed from the special-profile
   vocabulary and from all records (14 records were tagged regional only). Regional orientation is a structured attribute on every record
   (`profile_proposal.regional_orientation`: `scope` `REGIONAL`/`NATIONAL`/`NOT_ESTABLISHED`, `geographic_base`, `basis`,
   `proposed_registry_attributes` {scope, region}, `separate_stratum: false`) and on every program entry (`regional_scope`), so statistics can
   filter or stratify by it. 23 records `REGIONAL`, 4 `NATIONAL` (profile text says supra-regional or nationwide), 75 `NOT_ESTABLISHED` (never read as national).
   Values come from the profile text of the record and are proposals for the registry attributes `scope` and `region`, to be confirmed at S0; all 126
   registry outlets still have `scope` and `region` unknown. Consistency checked: portfolio, profile proposals, balance (a regional record is never
   `supplementary` and loses no priority; decisions, tranches, sequence and balance values of all 102 records are identical between `.1` and `.2`),
   Panel A rule (regional dailies included; it said "special profiles excluded", which contradicted UY-R01/UY-R03 being in it), program table
   (`scope` column), STATUS.md and the terminology table. Other particularities stay flagged (weekly, broadcast origin, party or state organ,
   movement, non-profit, community, syndication risk, bilingual editions, …); `BILINGUAL_EDITIONS` (CR-R09, ES-R01, MX-R05) is a language-identification flag only.

**Handover (short).**
- State: the offline portfolio is complete and reproducible; nothing is live. Inventory and program `2026-12-17.2` in `config/source_discovery/portfolio/`.
- To continue without repeating research: append the new research file to `inputs.json`, raise `output_version`, run
  `python scripts/build_discovery_portfolio.py --write`, then `--delta <previous inventory>`; assign new records to tranches in a new review layer.
- Next run (one): offline S0 desk review of Panels A and B (22 outlets) and the four Q6 outlets by Session_D, including filling the regional
  attributes; then, only on the operator's authorization, the first capped live qualification.
- Open for the operator: first-live authorization and its cap; handling of the quarter end for October/November; whether special strata
  (broadcast, party, exile, movement) enter the corpus; a research increment for MX, AR, PY, CL, VE, CO (no dated route evidenced).

## 15. Operator report

1. **Result:** the research is transferred byte-identical and pinned; all 145 known hypotheses, 102 research records and 203 routes are reconciled with the repository (26 build-time checks and one git check, no mismatch) and carried once, each with a finding class, state, decision, next step and approvals; a qualification program in nine tranches with stage ladder, gates and stop rules is ready.
2. **Status:** PASS for the offline scope. It does not claim that any route works, any new source qualifies, any yield, or any authorization.
3. **Consequence:** four registered outlets and the whole date-archive question were not visible in the research report: Q6, and the October/November gap in MX, AR, PY, CL, VE and CO without a dated route (needs a research increment or listing-only work).
4. **Next run:** the S0 desk review of Panels A and B (§13).
5. **Files:** §10. Nothing moved or overwritten; the root copies are removed only after verification.
6. **Untouched:** the reference repositories, the other worktrees and sessions, `main`, the registry, holds, policy, plans and all frozen evidence; no network and no external API (`EXTERNAL_API_USAGE = NONE`).
