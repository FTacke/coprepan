# Outlet-profile side table `coprepan-outlet-profile/v1`

Date: 2026-12-27. Status: implemented, not consumed by CSD or Studies. Decision: [CPD-0080](../decisions/CPD-0080_source-population-and-admission.md)
(metadata), [CPD-0064](../decisions/CPD-0064_operator-decisions-on-the-fourteen-new-sources-and-source-profiles.md).

## 1. What it is, who produces it, where it lies

One row per **registered** outlet of `config/outlet_registry.json`, with every dimension stated, the basis of each value's
evidence and the date it was assigned. It is a **side table**: the CSD `outlets` table and the analysis contract are pinned
and unchanged, and no release is read, changed or rewritten.

| | |
|---|---|
| Repository | `coprepan` (CO.PRE.PAN) |
| Command | `python scripts/export_outlet_profiles.py [--require <file>] [--out-dir <dir>]` |
| Code | `src/coprepan/outlet_profile.py` |
| Place | `config/outlet_profiles/`, tracked in git (metadata only) |
| Name | `coprepan-outlet-profile-v1_<sha256 of the registry file>.json` |
| Producer commit | the commit that adds the file to `config/outlet_profiles/` (`git log --diff-filter=A -- <file>`) |

The file is immutable: it is never replaced, and there is no "latest" file. A consumer **pins the file by its SHA-256**
(printed by the command) and records producer commit and digest with its result.

```
schema            "coprepan-outlet-profile/v1"
join_key          "outlet_id"
time_basis        the sentence of §2
columns           the column names, in order
registry_sha256   digest of the registry file the rows were read from
rows              [{<columns>}], in outlet_id order
```

## 2. Time assumption and coverage

**Values are those of the named registry version. They are assumed constant over the whole period a study covers; there are
no validity dates.** An outlet that changed owner, rhythm or seat has one value. `<column>_assigned_on` is the date the value
was recorded, not the date from which it holds. A change is a new registry version and therefore a new file.

**Coverage.** An `outlet_id` is permanent: a renamed outlet keeps its id (names are a dated history in the registry), and an
outlet that is no longer collected stays registered. The registry has no "retired" state. So every outlet of a release has a
row. To check it, pass the ids of the release's `outlets` table with `--require` (one per line; a header line `outlet_id` and
`#` comments are ignored). One missing id refuses the whole export (exit 1) and writes nothing. A consumer must treat a
missing row as an error, never as a value.

Join: `rows.outlet_id` = `outlet_id` of the CSD `outlets` table and of the document tables. Rows of outlets without
documents are normal.

## 3. Columns

`outlet_id`: the registry's permanent id (join key). `country_id`: the two-letter country of that id, the country whose
journalistic tradition the outlet continues and whose public it addresses (CPD-0080 point 1), not necessarily its seat.

Every other column `X` below comes with `X_basis` (§5) and `X_assigned_on` (ISO date, or `not_assigned`).

`unverified` (for `outlet_type`: `unknown`; for `admission_condition`: `none_recorded`) means **not documented**. It is never
"no", never a default category and never the opposite of another value. A query that selects by a value reports how many
outlets are undocumented in that column.

### `outlet_type`

The older registry field, kept unchanged because it feeds `outlet_kind` of the analysis contract. It mixes reach, format and
ownership; prefer `media_type` and `institutional_control`.

| Value | Definition |
|---|---|
| `national_reference` | a nationally read general-interest title regarded as a reference medium |
| `popular_tabloid` | a popular, mass-market title of tabloid character |
| `regional` | a title whose coverage is centred on a part of the country |
| `digital_native` | founded as a digital publication |
| `state_official` | an official medium of the state |
| `news_agency` | a news agency |
| `broadcaster_website` | the news site of a radio or television broadcaster |
| `unknown` | not documented |

### `regional_general_daily` (is it a regional general-interest daily newspaper?)

| Value | Definition |
|---|---|
| `yes` | documented as all three: regional coverage, general interest, daily |
| `no` | documented as not being one (for instance national, or a weekly) |
| `unverified` | not documented |

### `exile_press` (is it produced from exile or founded in exile?)

| Value | Definition |
|---|---|
| `yes` | the newsroom works from exile, or the outlet was founded or is based abroad by or for people who left the country it covers |
| `no` | documented as not being exile press |
| `unverified` | not documented |

### `weekly_press` (is it a weekly?)

| Value | Definition |
|---|---|
| `yes` | documented as appearing as a weekly |
| `no` | documented as not a weekly |
| `unverified` | not documented |

### `admission_condition` (a constraint on what of the outlet may be admitted; a decision, not an observation)

| Value | Definition |
|---|---|
| `none_recorded` | no outlet-specific condition is recorded |
| `own_editorial_material_only` | only material proven to be the outlet's own editorial output is admissible |

### `institutional_control` (what kind of organisation the outlet belongs to or is published by)

| Value | Definition |
|---|---|
| `commercial` | a privately owned business run for profit |
| `nonprofit` | a not-for-profit organisation (foundation, association, NGO) |
| `cooperative` | a cooperative owned by its members, such as its employees |
| `trade_union` | the organ of a trade union or trade union federation; says nothing about government direction |
| `university` | a university or a body of a university |
| `religious` | a church, religious order or religious organisation |
| `party` | a political party |
| `state` | the state, a government body or a state-owned company |
| `unverified` | not documented |

The vocabulary has no value for a trade union or a social movement; such an outlet stays `unverified`.

### `editorial_control` (who directs the editorial line, as far as documented)

| Value | Definition |
|---|---|
| `government_directed` | **an organ**: the publisher's own words or equivalent documentation make the outlet an organ of the government, the state or the ruling party, so that speaking for that institution is part of its function (for instance an official gazette) |
| `state_aligned` | **not an organ**: documented as following the government's line (through ownership, funding or an independent assessment) without being a declared organ of it |
| `not_government_directed` | documented as neither. Never derived from the outlet calling itself independent |
| `unverified` | not documented. A state owner alone does not establish direction |

### `media_type` (the journalistic form of the outlet)

| Value | Definition |
|---|---|
| `newspaper` | a newspaper in print or in origin, including its website, whether or not print continues |
| `news_magazine` | a periodical news magazine |
| `digital_native` | a news outlet that began as a digital publication |
| `broadcaster` | the news output of a radio or television broadcaster |
| `news_agency` | a news agency; not collected as a source of its own (CPD-0080 point 7) |
| `unverified` | not documented |

### `publication_rhythm` (how often the outlet publishes its editions)

| Value | Definition |
|---|---|
| `continuous` | publishes around the clock without an edition cycle |
| `daily` | a daily edition (most days of the week) |
| `weekly` | a weekly edition; its website may update more often |
| `periodical` | less often than weekly, or irregular |
| `unverified` | not documented |

### `thematic_profile` (the outlet's subject range)

| Value | Definition |
|---|---|
| `general` | general-interest news |
| `business_economy` | mainly business and economy |
| `investigative` | mainly investigative reporting |
| `other_specialised` | another specialisation |
| `unverified` | not documented |

Political orientation is not a column: the registry holds no structured, evidenced orientation for any registered outlet.

## 4. Where values come from

A value is set only by a dated record `config/registry_review/*_profile_assignment_*.json` (`outlet_type`: by a registration
record) with its evidence. A registry value no record assigns refuses the export. `claims_to_check` in a record assigns
nothing. No value was reviewed one by one by the operator.

## 5. `<column>_basis`

| Value | Definition |
|---|---|
| `preserved_page` | the publisher's own words on a page this project fetched and preserved (the record quotes them with the `fetch_id`) |
| `third_party_research` | research about the outlet by others or by an external research delivery, including publisher pages as indexed by a search engine; no page was fetched by the project |
| `search_result` | a public web search of an agent run of this project; no page of the outlet was fetched |
| `operator_statement` | a decision or statement of the operator (used for `admission_condition`) |
| `not_documented` | the value is unset |

A self-description (`preserved_page`) is what the publisher says, not an independent verification. For records written before
evidence items carried a basis, it is derived from the source they cite (`outlet_profile.py`).

## 6. What a next contract revision would need (CSD / Studies)

1. a new CSD contract revision that adds the fields (each with its closed vocabulary and the undocumented value) to the
   outlet field list in `src/coprepan/csd/press.py`, and the matching change in the shared contract;
2. a decision whether `media_type` replaces or stands beside `outlet_kind` (`outlet_type` keeps its values today);
3. new CSD states only; sealed releases stay as they are and are joined with this table;
4. Studies: join by `outlet_id`, filter by value, state the undocumented share, pin the digest of the file used.

## 7. `coprepan-outlet-profile/v2`: the feature table with evidence and validity (2026-12-30)

A new table beside v1; the v1 file stays as released. Implemented, not consumed by CSD or Studies; no registry, contract,
plan or collection change. Code: `src/coprepan/outlet_feature_table.py`; command:
`python scripts/export_outlet_profiles.py --features`.

| | |
|---|---|
| Name | `coprepan-outlet-profile-v2_<sha256 of the registry file>_2026-12-30.json`; never replaced, pinned by SHA-256 |
| Coverage | every outlet of that registry state exactly once, registered and proposed (`registration_status`) |
| Later outlets | have no row. Read with `outlet_feature_table.cell`: `unknown`, status `not_covered_by_this_version`, never a value or default. A reader of the raw file does the same |
| Row | `outlet_id`, `country_id`, `registration_status`, `features` (the ten columns of §3), `open_claims` |
| Cell | `value`, `status`, `basis`, `assigned_on`, `evidence_dated`, `valid_from`, `valid_to`, `validity`, `in_registry`, `evidence` |

**Status.** `publisher_self_description`, `research_claim`, `search_claim` (none of the three is an independent
verification), `operator_decision`; `unknown`, `no_condition_recorded` and `not_covered_by_this_version` state no property.

**Time.** No validity start or end is known for any value: `valid_from` and `valid_to` are `unknown`. `evidence_dated` is
the date the evidence carries (preserved pack, cited file or stated retrieval), `assigned_on` the date of recording.
Neither is a start of validity.

**Supplement.** `config/registry_review/outlet_feature_supplement_2026-12-30.json` holds values that exist in v2 only
(`in_registry` false): profile statements of the research delivery of 2026-12-17, each with its quote, which the build
checks. Reading used: Tageszeitung or Tagespresse = newspaper and daily; Zeitung = newspaper; allgemein or
generalistisch = general; national or supra-regional = not a regional general daily. No operator reviewed them. A value
that a registry assignment record states supersedes a supplement value. A query restricted to registry values filters on
`in_registry`.

**Open claims** (claims to check, and labels of the passive search of 2026-10-09) are listed per outlet and set no value.
