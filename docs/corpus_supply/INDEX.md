# Corpus Supply — component index

**Status: NORMATIVE TARGET — REGISTRY SCHEMA AND AN UNREVIEWED PROPOSAL.** The registry schema,
its validator and the legacy importer exist (§15). The legacy import has been run (§16): the
registry holds **82 outlets with 352 channels: five registered for the canary on 2026-10-08
(§18), 77 proposed**. For the 77 no attribute beyond what the legacy database held is filled. No supply snapshot and no
acquired material exist. Governing decision:
[CPD-0001](../decisions/CPD-0001_strategy-c-greenfield-core-and-foundation-principles.md) §5.
Current state: [`docs/STATUS.md`](../STATUS.md).

*Status note 2026-10-22 (consistency audit): the paragraph above is the state of 2026-10-08.* Since 2026-10-09 the registry holds
126 outlets, 114 of them registered by record (92 by rule for a bounded qualification, CPD-0025) and 12 proposed, in 20
countries; the whole known stock of 145 outlet hypotheses has one disposition each
(`config/source_discovery/qualification_dispositions_2026-10-09.json`); an intake-readiness file of 87 outlets exists
(`config/intake/intake_readiness_2026-10-10.1.json`); and real material of the canaries and intakes is preserved
(`docs/STATUS.md` §5d–§5g). Still none: a supply snapshot, a target population per cell, a section-capture policy. This index
stops at CPD-0020 (§20).

*Status note 2026-12-17 (Session_Discovery):* the passive research inventory of 2026-12-17 and its derived candidate inventory
and qualification program are in [`research/`](research/) and `config/source_discovery/portfolio/`
(report: `docs/agent-runs/2026-12-17_coprepan-discovery-source-portfolio.md`). They prepare a live qualification and register nothing.

Corpus supply answers: which outlets, in which countries, over which time, with which mix — and
how that is monitored. Its aim is **coverage by design**: a transparent, controlled and
documentable supply. It is *not* statistical representativeness of "the press of a country", which
has no enumerable population.

---

## 1. Why this exists

The legacy corpus was shaped by crawlability, not by design (audit §7.2, measured 2026-10-06):

- In 9 of 18 countries one outlet supplies at least 99 % of the tokens. A "country effect" there
  cannot be told from a house style.
- 96 % of the tokens are from three months (2025-12 to 2026-02); there is no temporal overlap with
  either radio corpus.
- Which outlets have data was decided by whether a flat feed existed and the generic extractor
  coped. The registry had no field for outlet type, ownership or region, so the mix cannot even be
  described.
- Genre mix differs by country as an artefact of per-outlet section capture.
- Syndicated copy crosses country cells undetected.

## 2. The supply cell

The unit of supply is the **corpus cell**:

```text
country × outlet × corpus cohort
```

- **corpus cohort** — the calendar quarter of the *publication date in the outlet's local time*
  (the CO.RA.PAN cohort rule, with the press date basis). A property of the material; derived on
  demand, never stored as an editable opinion.
- **processing cohort** — a batch of work (a run, a wave). A property of the work; it has no field
  that could hold a publication time, and it is never a batch boundary of the corpus.
- **Provenance is never an admission filter.** Material is not excluded from the corpus merely
  because it was first acquired by a canary, a pilot or a qualification run.

## 3. Publication date and its basis

Every date carries its basis. CO.RA.PAN 3.0 ranks its bases (broadcast date strong, publication
date as fallback, else undated); the press analogue below is a **proposed** ranking, not yet
validated on data:

| Rank | Basis | Source |
|---|---|---|
| 1 | structured metadata of the article | JSON-LD, OpenGraph, HTML meta |
| 2 | channel document | `pubDate` / `lastmod` of the feed or sitemap entry the URL was found in |
| 3 | URL pattern | a date encoded in the path, per outlet rule |
| — | `unknown` | belongs to no corpus cohort |

The ranking and the exact basis tokens are frozen with the extraction metadata schema (Phase 3).
What is decided now:

- **The fetch instant is never a publication date** and never routes a record into a cohort.
- Publication timestamps are converted with the outlet's registered **IANA time zone**. An outlet
  without a registered zone is a refusal — neither UTC nor the workstation's zone is a defensible
  substitute. DST gaps and folds resolve to named outcomes, not silently.
- Run/operator time, outlet-local publication time and fetch/processing time are three distinct
  fields, never substituted for one another.

## 4. Outlet registry attributes

All with an explicit `unknown`:

| Attribute | Values / content |
|---|---|
| `outlet_id`, `country_id`, display name(s) with validity | [naming](../architecture/TERMINOLOGY_AND_NAMING.md) §5 |
| `outlet_type` | `national_reference`, `popular_tabloid`, `regional`, `digital_native`, `state_official`, `news_agency`, `broadcaster_website` |
| `outlet_group` | publisher group — the handle for ownership and syndication analyses |
| seat `city`, `region`, scope | |
| orientation | optional, sourced |
| `editorial_profile` (CPD-0064) | optional object: `regional_general_daily`, `exile_press`, `weekly_press` = `yes`/`no`/`unverified`; `admission_condition` = `none_recorded`/`own_editorial_material_only`. Metadata only: no rule, admission or hold; absent = `unverified`. CPD-0080 adds `institutional_control`, `editorial_control`, `media_type`, `publication_rhythm`, `thematic_profile` (optional). [naming](../architecture/TERMINOLOGY_AND_NAMING.md) §5.5.1; side table: [OUTLET_PROFILE_INTERFACE](OUTLET_PROFILE_INTERFACE.md) |
| `access_model` | `open`, `metered`, `hard_paywall` |
| `medium` | `print_and_web`, `web_only` |
| editions, `web_origins[]` | |
| `timezone` | IANA zone |
| channels | each with id, kind, URL history and health state |
| `legacy_aliases[]` | every observed legacy slug variant, per country code |
| `same_outlet_basis` | the recorded basis for treating domains/editions as one outlet |

The registry is versioned in git and is the source of truth; a runtime never derives an id from a
display name. The vocabulary values above are the audit's proposal and are frozen by the Phase-1
registry schema.

Which outlet types count as "press" for the default release is an open scientific question (master
plan §13, O-5). The registry records the type either way.

## 5. Outlet eligibility

An outlet is eligible when it (a) publishes original editorial content in Spanish for the country
cell, (b) has at least one channel that passes the output probe, (c) is reachable without bypassing
an access control, and (d) can be dated on a strong basis for most of its articles. Eligibility is
**recorded with evidence**, not decided ad hoc in a UI.

## 6. Orientation targets

Targets steer acquisition. They are **not admission gates and not quotas**.

Per country:

- several independent outlets — at least three, from at least two publisher groups;
- at least one national reference outlet and at least one outlet of another type (regional,
  popular or digital-native);
- no single outlet above half of a country-cohort cell **at release time** — enforced by the
  release selection view, not by discarding data at ingest;
- continuous coverage: every calendar week of a cohort represented for the core outlets.

Each number addresses a confound named in §1; the numbers are to be justified against the studies'
sparse-cell thresholds before they are frozen (Phase 6). Until then they are orientation, and a
round number is not its own justification
([methodology](../methodology/TRANSFORMATION_AND_VALIDATION_PRINCIPLES.md) §4).

## 7. Preserve first, balance later

> Acquisition takes everything a qualified channel offers and labels it. Selection and balancing
> happen as documented, versioned views at release time.

- Material is **never discarded at crawl time to force a target distribution**, and never to make
  cells equal. A later study must be able to choose a different balance from the same preserved
  material.
- Balancing and study selection belong to versioned release and selection views.
- "Preserve first" is not "acquire everything": what is acquired follows the registry and the
  acquisition policy; what has been legitimately acquired is preserved intact.

## 8. Channel health

A channel has a state (`ACTIVE`, `EMPTY`, `FAILING`, `BLOCKED`) with last success and freshness.
The legacy feed feedback loop (deactivation after empty runs) becomes this state; a state change is
ledgered and reversible, never a silent permanent deactivation.

*Amended 2026-10-07 (CPD-0007 §7).* Health is **derived** from the discovery evidence when asked
for and not stored: `HEALTHY` · `DEGRADED` · `STALE` · `FAILING` · `DISABLED` · `UNKNOWN`
(`src/coprepan/channel_health.py`). "Readable, nothing new" is `STALE` — information, not a fault.
Health switches no channel on or off: that is the registry's and the policy's decision, and a
change there is a reviewed commit. The four state names above are superseded by these six.

## 9. Syndication and duplicates

Exact duplicates and near-duplicate / syndication clusters are recorded as relations
([target architecture](../architecture/TARGET_ARCHITECTURE.md) §6), per cell and across cells.
Whether a release keeps one representative or all is a selection-view decision. Agency credit
lines are kept as typed blocks, so agency copy can be labelled rather than lost.

## 10. Supply monitoring

A regenerable snapshot plus frozen, named snapshots. Per cell: fetched, preserved, admitted,
tokens; top-outlet share and effective number of outlets; days covered; date-basis mix; section and
article-type mix; duplicate and syndication rate; channel health; admission-label counts.

- An unmeasured axis reports **`NOT_YET_MEASURABLE`** — a `0` is a measurement claim.
- The snapshot is decision support, not an optimiser.
- Frozen snapshots pin their files by hash and are never edited.

## 11. Priority logic for expansion

1. countries where CO.RA.PAN acquires and press has no second outlet;
2. countries with no press at all in the legacy corpus (Ecuador, Nicaragua — registered outlets, no
   yield: they need archive/index discovery, not new names);
3. missing outlet types within a country;
4. depth in outlets already qualified.

Archive backfill follows the pattern census → select → arm → run → reconcile.

## 12. Legacy as seed

The legacy database holds the curated starting knowledge: 82 outlets in 20 countries, 352 feeds
with type, origin, score, status and failure reason, 771 discovery runs (audit §3). It seeds the
outlet registry and the channel list. Import is read-only against the legacy repository, records
every observed slug variant as an alias, and assigns `outlet_id` by review — it does not inherit
the legacy slugs as ids. See [`docs/legacy/INDEX.md`](../legacy/INDEX.md).

## 13. Open

| Item | Kind | Where |
|---|---|---|
| Population: which outlet types enter the default release | scientific | master plan §13, O-5 |
| Shared country list with CO.RA.PAN (Puerto Rico, United States, Equatorial Guinea) | scientific | master plan §13, O-5 |
| Orientation-target numbers and their rationale | scientific, Phase 6 | this document §6 |
| Registry schema and vocabulary freeze | **done 2026-10-07** (§15) | master plan §11 |
| Complete legacy-slug → `outlet_id` mapping | **proposed 2026-10-07** for the names in the legacy database (§16), `mapping_status: hypothesis`; open: human review; names that exist only in directories or exported files | master plan §11 |
| **Human review of the registry proposal** — final ids, one-outlet questions, attributes, time zones, URL rules, registration | **gate before any acquisition**; review package delivered 2026-10-07 | §16, §17 |
| Value set of `scope`; form of `orientation` | not frozen: free text with `unknown` | §15 |
| Channel health state | **built 2026-10-07** as a derived report, not a registry field and not a stored state; open: thresholds, and what an operator does with a state | §8 |
| Outlet rules for candidate qualification; use of an outlet's robots sitemaps | registry content, by review; none exists | [acquisition](../acquisition/INDEX.md) §11 |

## 14. Milestones

- 2026-10-06 — supply model recorded (repository bootstrap). Nothing implemented.
- 2026-10-07 — Foundation Core I: registry schema `coprepan-outlet-registry/v1` frozen and
  validated by code; legacy importer built and tested on a synthetic database. The import itself
  was not executed. Run report:
  [`docs/agent-runs/2026-10-07_foundation-core-i.md`](../agent-runs/2026-10-07_foundation-core-i.md).
- 2026-10-07 — legacy import executed on a copy of the legacy database (§16). Run report:
  [`docs/agent-runs/2026-10-07_foundation-architecture-and-core-pipeline.md`](../agent-runs/2026-10-07_foundation-architecture-and-core-pipeline.md).
- 2026-10-07 — registry review package generated; a uniform id convention proposed (§17). Nothing
  registered. Run report:
  [`docs/agent-runs/2026-10-07_discovery-acquisition-readiness-offline-e2e.md`](../agent-runs/2026-10-07_discovery-acquisition-readiness-offline-e2e.md).
- 2026-10-07 — channel health as a derived report; candidate qualification; a canary planner that
  proposes registered outlets for diversity (it selects none today: none is registered). Run report:
  [`docs/agent-runs/2026-10-07_pre-canary-completion-legacy-freeze-phase3-readiness.md`](../agent-runs/2026-10-07_pre-canary-completion-legacy-freeze-phase3-readiness.md).
- 2026-10-08 — five routine outlets registered for the canary, each by a registration record
  (§18; CPD-0013). The planner now selects exactly these five. Run report:
  [`docs/agent-runs/2026-10-08_registry-policy-storage-real-acquisition-canary.md`](../agent-runs/2026-10-08_registry-policy-storage-real-acquisition-canary.md).

## 15. Registry schema `coprepan-outlet-registry/v1`

File: [`config/outlet_registry.json`](../../config/outlet_registry.json) — `{"schema", "outlets"}`,
outlets in `outlet_id` order. Code: `src/coprepan/registry.py`. Every field is required; a value
that is not known is the token `unknown`, never an omission.

| Field | Content |
|---|---|
| `outlet_id`, `country_id` | [naming](../architecture/TERMINOLOGY_AND_NAMING.md) §5; `country_id` must be the id's country |
| `registration_status` | `proposed` · `registered`. Only a registered outlet resolves (`Registry.resolve`). A registered outlet has at least one web origin and no open review note |
| `display_names[]` | `name`, `valid_from`, `valid_to` (ISO date, `unknown` or `not_applicable`) |
| `outlet_type` | `national_reference` · `popular_tabloid` · `regional` · `digital_native` · `state_official` · `news_agency` · `broadcaster_website` · `unknown` |
| `access_model` | `open` · `metered` · `hard_paywall` · `unknown` |
| `medium` | `print_and_web` · `web_only` · `unknown` |
| `outlet_group`, `city`, `region`, `scope`, `same_outlet_basis` | text, `unknown` when not known |
| `timezone` | IANA zone name or `unknown` (form checked; an outlet without a zone cannot be dated, §3) |
| `editions[]` | text |
| `web_origins[]` | normalised `scheme://host[:port]`; the first is the canonical origin of the URL key |
| `url_rules` | `version`, `significant_query_params[]`, `strip_path_prefixes[]`, `strip_path_suffixes[]` — [identity](../identity/INDEX.md) §3 |
| `channels[]` | `channel_id`, `kind` (`rss` · `atom` · `sitemap` · `sitemap_index` · `section_page` · `archive` · `unknown`), `url_history[]` (`url`, `valid_from`), `legacy_observed` |
| `legacy_aliases[]` | `country_code`, `slug` (exactly as observed), `observed_in`, `mapping_status` (`hypothesis` · `human_audited`) |
| `legacy_observed` | the legacy rows an entry was proposed from, verbatim; `{}` otherwise |
| `review_notes[]` | what a reviewer still has to settle |
| `orientation` | optional, free form, sourced |

**Legacy import** (`src/coprepan/legacy_registry_import.py`, §12): copies the legacy database file
to a work directory outside the legacy tree, reads only the copy, and writes a registry of
`proposed` outlets plus a review report with the legacy-name → `outlet_id` table and everything it
could not resolve. Proposed ids are `{country_id}_{ASCII slug of the legacy code}`; legacy sources
that fold to one proposed id are listed together with a review note, not silently merged as a
fact. Legacy country codes resolve through
[`config/legacy_country_codes.json`](../../config/legacy_country_codes.json) (`hypothesis`); a code
not listed there is reported as unresolved. Attributes the legacy database does not hold stay
`unknown`. Only the names in the database's `sources` table are visible to it; variants that exist
only in directory names or exported files are not covered.

```text
python -m coprepan.legacy_registry_import --database <legacy sqlite file> --work-dir <empty dir outside the legacy tree> --registry-out <new file> --report-out <new file>
```

Registration is a review step: a reviewer sets the final `outlet_id`, completes the attributes,
clears the review notes and sets `registered`, in a commit of `config/outlet_registry.json`.

## 16. The registry proposal of 2026-10-07

Files: [`config/outlet_registry.json`](../../config/outlet_registry.json) (the proposal) and
[`config/registry_review/legacy_registry_import_2026-10-07.json`](../../config/registry_review/legacy_registry_import_2026-10-07.json)
(the review report: input fixity, counts, the legacy-name → `outlet_id` table, unresolved rows).

Measured on 2026-10-07, on a copy of the legacy database (source file SHA-256 `7fe49907…8ed5b7`,
166,174,720 bytes; WAL sibling present and copied; source unchanged afterwards):

| Quantity | Value |
|---|---|
| legacy sources → proposed outlets | 82 → 82 (no two sources fold to one id; none unresolved) |
| legacy feeds → proposed channels | 352 → 352: `rss` 146, `sitemap` 116, `sitemap_index` 82, `unknown` 7, `atom` 1 |
| countries | 20; every legacy country code is in the code table |
| outlets without any channel | 23 |
| outlets without a usable web origin | 0 |
| legacy codes with non-ASCII characters (proposed id differs from the code) | 6: `COL/elpaís`, `CUB/periódico26`, `PAN/crítica`, `PAN/díaadía`, `PAN/laestrelladepanamá`, `URY/larepública` |
| display names carried by more than one outlet | 8 (for example *El País*, *La Nación*, *La Prensa*) |
| repeat of the import | byte-identical outputs |

The real database has exactly the `sources` and `feeds` columns of the legacy model the importer
was written against; every column is carried through under `legacy_observed`.

What the reviewer has to settle, and the import could not:

1. **Ids.** Proposed ids inherit the legacy codes' two styles (`uy_el_pais` beside `co_elpais`,
   `bo_lostiempos` beside `bo_la_razon`). An id is permanent once registered: harmonise before.
2. **One outlet or two.** The import folds nothing on its own. Whether two entries are one outlet
   is a reviewer's judgement, recorded in `same_outlet_basis`.
3. **Attributes.** `outlet_type`, `outlet_group`, seat, `access_model`, `medium` and `timezone`
   are `unknown` for all 82. An outlet without a time zone cannot be dated (§3).
4. **URL rules** per outlet: additional origins (mobile, AMP), significant query parameters,
   variant markers. All proposals carry the placeholder version `proposed` and empty lists.
5. **Channels.** Proposed channel ids are mechanical (`rss_001`, …). The legacy status, score and
   failure reason are observations of a loop that deactivated healthy feeds
   ([archaeology](../legacy/ARCHAEOLOGY.md) F-9); they are not channel health.
6. **Which outlets to register at all** — registration is not owed to every legacy entry.

## 17. Registry review package (O-11: ready for human review)

Generated from the proposal by `python -m coprepan.registry_review`; a test fails when the package
and the registry drift apart.

- Page to read: [`REGISTRY_REVIEW_PACKAGE.md`](REGISTRY_REVIEW_PACKAGE.md) — summary, warnings,
  the cases that need a judgement, the legacy-name → recommended-id table, one row per outlet.
- Full data: [`config/registry_review/outlet_review_package.json`](../../config/registry_review/outlet_review_package.json)
  — per outlet the legacy identity, origins, channels with their legacy observations, unknown
  fields, warnings, a recommended action; per channel a recommended id.

**It recommends and registers nothing.** `config/outlet_registry.json` is unchanged by it: all 82
entries are still `proposed` under the ids the import produced.

**Id convention proposed** (replacing the inherited legacy spelling):
`{country_id}_{ASCII slug of the display name, words separated by "_"}`. One rule, derived from
the name a reader knows; the legacy code remains an alias. On the 82 proposals it changes 21 ids
(for example `co_elpais` → `co_el_pais`, `bo_lostiempos` → `bo_los_tiempos`,
`pa_laestrelladepanama` → `pa_la_estrella_de_panama`), leaves 61 as they are, and produces no
collision. Channel ids: `{outlet_id}:ch:{kind}_{slug of the URL path}`.

What the package found (measured on the proposal, 2026-10-07):

| Finding | Outlets |
|---|---|
| routine: confirm the id, complete the attributes | 54 |
| no channel at all: find channels or leave unregistered | 23 |
| channels on hosts that are not the outlet's: check attribution | 5 |
| — of these, channels on the origin of **another outlet** (`pr_primera_hora` ↔ `pr_el_nuevo_dia`) | 1 case |
| — of these, channels on third-party or other hosts (`feeds.feedburner.com`, `feeds.elpais.com`, `api.diarioabc.com.py`, `larazon.bo`) | 4 |
| an additional origin seen on the outlet's own channels (apex or `www` variant, or plain `http`) | 6 |
| no channel that was `active` in the legacy system | 29 (including the 23 without any) |
| channels of unknown legacy type | 5 |
| plain-`http` origin | 1 |

**What remains for a human, and only for a human:**

1. Accept or change the id convention, then the 82 ids.
2. The one attribution case (Puerto Rico), and whether any two entries are one outlet.
3. For each outlet to be registered: `outlet_type`, `outlet_group`, seat, `access_model`,
   `medium`, **`timezone`**, the web origins (including the six candidates) and the URL rules.
4. Which of the 23 channel-less outlets are worth a channel search.
5. Which outlets to register first — the Phase-2 canary needs about five, from different
   countries and outlet types.

Nothing in this list can be filled from the legacy database, and none of it was looked up
elsewhere.

## 18. Registration by record; the canary subset (2026-10-08)

Decision: [CPD-0013](../decisions/CPD-0013_canary-registration-and-canary-acquisition-policy.md) §1–§2.
Record: [`config/registry_review/canary_subset_registration_2026-10-08.json`](../../config/registry_review/canary_subset_registration_2026-10-08.json).

**How an outlet is registered.** `registered` is set together with a dated registration record
(`coprepan-registry-registration/v1`) that names the authority, the rule of selection, every
attribute set with its source, the URL-rule version with its basis, the channel ids and what was
left unknown. `tests/test_registry.py` fails when a registered outlet has no record or differs
from it. A run may register a **routine case** under an operator brief that authorises it; any
case that needs a judgement is deferred to the operator.

| Outlet | Country | Time zone | Set from a named source | Channels (kinds) |
|---|---|---|---|---|
| `bo_el_deber` | bo | `America/La_Paz` | seat Santa Cruz de la Sierra; `print_and_web` | 5 sitemap, 1 rss |
| `do_diario_libre` | do | `America/Santo_Domingo` | `print_and_web` | 8 rss, 1 sitemap, 1 sitemap index |
| `hn_proceso_digital` | hn | `America/Tegucigalpa` | — (a third-party directory only) | 4 rss, 1 sitemap, 1 sitemap index |
| `py_la_nacion` | py | `America/Asuncion` | `print_and_web` | 1 sitemap |
| `ve_efecto_cocuyo` | ve | `America/Caracas` | `digital_native`, `web_only` | 4 rss, 2 sitemap index |

- Time zone: the single zone the IANA database (2026c) lists for the country.
- Sources were found by public web search on 2026-10-08 and are listed per outlet in the record.
  **No page of any outlet was fetched**: this was registry review, not acquisition.
- URL rules `v1` are the generic rules and were not derived from the outlets' URLs; the canary's
  collision diagnostic confirms or replaces them, by a new version.
- Whether a channel is alive is not known. Two comment feeds are registered channels and are
  disabled by the canary policy.
- Deferred: `cr_diario_extra` (its current official site was not confirmed).
- **A technical subset for a canary; not a sample of any country's press.**

Open of §17: items 1 to 5 for the 77 proposed outlets, unchanged.

## 19. Legacy comparison base, source-discovery inventory, priorities (2026-10-09, CPD-0019)

**The legacy audit** (`scripts/legacy_discovery_audit.py`, on a copy of the legacy database; output
`config/source_discovery/legacy_discovery_audit_2026-10-09.json`): the import of 2026-10-07 is complete — 82 sources,
352 feeds, every column equal, no loss, no fold, no duplicate (measured). What the legacy records can and cannot show:

- Per feed the database keeps one overwritten success stamp and no link from an article to the feed that listed it:
  **repetition is never provable per channel**. Channels: 6 `PRODUCTIVE_REPEATED` (by exclusion), 110
  `PRODUCTIVE_ONCE_OR_SPORADIC`, 148 `NEVER_SUCCESSFUL`, 88 `NO_EVIDENCE` (82 of them sitemap indexes the legacy
  system never expanded). The rules are in the file.
- Outlets, by rows the legacy extractor accepted (`ok`: at least 100 words): 33 `LEGACY_PRODUCTIVE_REPEATED`, 9
  `LEGACY_PRODUCTIVE_SPORADIC`, 17 `LEGACY_NEVER_PRODUCTIVE`, 23 `LEGACY_NO_CHANNEL`. The thresholds are the audit's,
  declared in the file. Of the 33, 21 had their last accepted fetch on or before 2026-02-21: repeated is not lasting.
- **"51 without an active feed" and "39 directories with `json_raw` material" are two different counts** and not
  complements: 51 counts sources without a feed row flagged active at the snapshot (8 of them are
  `LEGACY_PRODUCTIVE_REPEATED`); 39 counts directories holding at least one file (38 outlets and one unmapped
  directory). Eleven outlets have no active feed and do have files; four have an active feed and none.
- 14 of the 23 outlets without a channel have none because the legacy discovery stopped on its own TDM heuristic
  (any `robots.txt` naming an AI crawler or `noai`); that is a legacy rule, not a finding about the outlets. Under
  CPD-0017 such a line is recorded and does not by itself decide a research request.
- Ecuador and Nicaragua had no outlet with repeated accepted output.

**The inventory** (`config/source_discovery/source_discovery_inventory_2026-10-09.1.json`,
[page](SOURCE_DISCOVERY_INVENTORY.md)) joins registry, audit, prediscovery research and the first canary per outlet
(CPD-0019 §8). Research of 2026-10-09 is passive — search results and third-party pages, **no request to any
publisher** — and every address in it is a hypothesis with its evidence level. As of version `2026-10-09.1`: 82
`IMPORTED`, 79 `DISCOVERED`, 2 `QUALIFIED`, 5 `REGISTERED`, 1 `ACQUISITION_VERIFIED`, 0 `OPERATIONALLY_STABLE`. Route
classes: 67 standard channel candidate, 3 index expansion, 6 listing only, 1 held by an access control
(`hn_proceso_digital`), 2 closed (`bo_pagina_siete` 2023-06-29, `gt_elperiodico` 2023-05-15, both by research), 3
without a known route. Two outlets appear to have moved (`bo_la_razon`, `ni_la_prensa`): an origin change is a
review decision and none was made.

**Registry facts the audit and the research put on the table** (none acted on): `pr_primera_hora` carries three
channels of another outlet's domain; `uy_larepublica`'s registered origin may not be the outlet's; `ni_confidencial`
is read by third parties on the apex host; `cl_el_mercurio` is the group's free portal `emol.com`.

**Priority for expansion** (§11 made concrete; a stated scenario rule, not a measurement): country need × feasibility ×
coverage gain, in the inventory per outlet with its factors. It puts first the outlets of countries without a
productive legacy outlet for which a standard channel has evidence of today — `ec_el_comercio`, `ec_el_universo`,
`ec_primicias`, `ni_confidencial` — then outlets the legacy system never read in countries it read thinly.

**New outlets** are proposals only: 60 in the inventory (three per country), with the same evidence levels. Each
needs the ordinary registry steps. No token balancing is implied by any of this: preserve first, balance later (§7).

**Expansion in steps.** (1) Second canary, the five registered outlets. (2) Extended canary, twelve outlets of ten
countries — [`extended_canary_proposal_2026-10-09.json`](../../config/registry_review/extended_canary_proposal_2026-10-09.json),
to be reviewed and applied by the operator. (3) By country need, in sets of about twelve, each set a registration
proposal and a canary of its own; an outlet becomes `OPERATIONALLY_STABLE` only by repeated runs. Scheduled crawling
stays behind O-1.

Run report: [`2026-10-09`](../agent-runs/2026-10-09_discovery-source-recovery-and-acquisition-qualification.md).

## 20. Consolidated qualification overview, the research supplement, wave C (2026-10-09, CPD-0020)

**One overview over every finding:** `config/source_discovery/source_qualification_overview_2026-10-09.2.json`
([coverage report](SOURCE_COVERAGE_REPORT.md)) — per registry outlet and per outlet candidate outside the registry the analytic stages
(`RESEARCHED` → `CANDIDATE` → `TECHNICALLY_QUALIFIED` → `REGISTERED` → `ACQUISITION_VERIFIED` → `OPERATIONALLY_STABLE`), waves, review
recommendations and coverage per country. It is a reading aid over the evidence files, **not a registry**.

**The operator's research supplement** (`config/source_discovery/coprepan_prediscovery_ergaenzung_2026-10-09.json`,
[page](coprepan_prediscovery_ergaenzung_2026-10-09.md); kept as delivered; `RESEARCH_ONLY`): 19 entries, classified against the registry,
the 301 channel hypotheses and the 60 proposals — 1 identical registry channel (`ec_el_comercio`), 4 additional evidence
(`ec_el_universo`, `pr_el_nuevo_dia`, `py_abc_color` as a variant, `co_el_tiempo`), 1 new channel for an existing outlet
(`uy_el_observador`), 10 outlets already among the 60 proposals, 3 outlets no earlier file names (Diario de Cuba, El Tribuno, Expansión).
Outlet candidates outside the registry: 63.

**Not released by any of this:** `co_el_tiempo` — the publisher's RSS page restricts use (personal, non-commercial; AI): an operator decision
on licence and TDM comes before any registration. `mx_el_siglo_de_torreon` and `mx_expansion` have no current address. `sv_el_faro` publishes
in monthly editions.

**Wave C** (`config/registry_review/wave_c_proposal_2026-10-09.json`, a proposal): nine outlets that were never in the legacy system —
`ar_el_tribuno`, `bo_opinion`, `cu_14ymedio`, `cu_cubanet`, `hn_criterio`, `ni_articulo66`, `ni_nicaragua_investiga`, `pr_noticel`,
`uy_montevideo_portal` — seven countries, chosen for what the earlier waves lack: Nicaragua and Cuba, regional dailies, publisher-documented
RSS catalogues, and five HTML listings (one outlet has nothing else). Such an outlet enters the registry only by an applied proposal
(CPD-0020 §6). `country_id` is the country reported on; several of these newsrooms work from abroad, which the proposal states per outlet.

**Identity cases** (facts in the overview; none decided): `pr_primera_hora` has only channels on `elnuevodia.com`; `cl_el_mercurio`'s origin
is Emol; `ni_confidencial` is read on the apex host from exile; `bo_la_razon` and `ni_la_prensa` appear to have moved; `bo_pagina_siete` and
`gt_elperiodico` are closed. No historical article is relabelled by any of them.

**Coverage is not representativeness.** The overview counts outlets per country; owner groups, outlet types, regions and time are attributes
the registry mostly holds as `unknown`. The second canary, the recommended first wave and wave C together name 22 outlets in 15 countries
(measured from the files); Chile, Colombia, Costa Rica, Mexico and Panama are in none of them. Naming is not acquiring.

Run report: [`2026-10-09`](../agent-runs/2026-10-09_integrated-source-expansion-and-acquisition-qualification.md).
