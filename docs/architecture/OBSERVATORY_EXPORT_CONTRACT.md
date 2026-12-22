# Observatory export: `coprepan-observatory-status/v1` and `coprepan-observatory-composition/v1`

Date: 2026-12-22. Producer: CO.PRE.PAN (`src/coprepan/observatory_export.py`, `scripts/observatory_export.py`).
Consumer: the Panhispanic Media Corpus Observatory in the CO.RA.PAN repository
(`src/corapan_playground/observatory/coprepan_current.py`).

CO.PRE.PAN owns the figures and the counting rules. The Observatory only shows what these files say.

## 1. Files

Directory `<RUNTIME>/observatory/`, every file written atomically (temporary file, then replace):

| File | Content | Rewritten |
|---|---|---|
| `coprepan_observatory_status.json` | everything except the CSD composition | on every export |
| `composition/<perspective_key>.json` | the aggregate of one CSD perspective | only when its key is new |
| `stock_series.json` | cache of the stock series (internal, not read by the consumer) | when a stock snapshot is new |

`perspective_key` is the release id for a release, and `ws-<first 16 hex of membership_sha256>` for the working state. The
key of a working state therefore does not change when a cycle writes a new state with the same members. A composition file also
records `layers_key` (sha256 over the sorted `table, layer, segment, layer_version` of `SEGMENTS.parquet`); the file is reused
only when `membership_sha256` and `layers_key` are both equal. Files of working states that are no longer referenced are removed;
files of releases stay.

## 2. Rules

- Read-only on every source. The export writes only below `<RUNTIME>/observatory/`.
- No scan of `ledgers/preservation.jsonl`, `scientific/processing.jsonl`, `discovery/`, `requests/`, `csd/store/EVIDENCE.jsonl`,
  `csd/index.sqlite` or the pack directories. No access to the preservation share, no network, no recursive size scan.
- A block that cannot be read is `{"available": false, "reason": "<cause>", "source": "<path>"}`. A missing value is `null` with a
  reason next to it, never `0`. One failed block never prevents the others.
- Every block has `available`, `source` (path relative to its root) and `as_of` (the time of the data, UTC, not of the export).
- Stock, CSD working state and release are separate populations and are never added or mixed.
- No article text, title or URL.

## 3. `coprepan_observatory_status.json`

```
schema            "coprepan-observatory-status/v1"
generated_at      UTC
seconds           duration of the export
blocks_seconds    {block: seconds}
definitions       {counted_unit, population, stock, working_state, release, raw_preserved, local_verified}   (short English sentences)
registry          {available, source, as_of, countries: [20 ids],
                   outlets: [{outlet_id, name, country_id, registration_status, outlet_type, region, scope,
                              editorial_profile | null}]}
stock             {available, source, as_of, generated_at, valid_until, fresh,
                   quarter, target_body_words_per_country, counting_rule,
                   totals: {body_words, documents, countries_with_material, outlets_with_material,
                            target_total, attainment, countries_at_target, missing_words},
                   countries: [{country_id, body_words, documents, outlets, attainment, missing_words,
                                largest_outlet_id, largest_outlet_share}]            all 20, a country without rows has 0 measured
                   rows: [{country_id, outlet_id, month, body_words, documents}],
                   text_reuse, beside_the_stock, completeness, pending,
                   series: [{date, body_words, documents, countries: {id: body_words}}]   last snapshot of each day, this quarter}
quarters          [{quarter, countries: [{country_id, body_words, documents, attainment}], final: bool}]
                  one entry per quarter for which a stock snapshot exists; built from the last snapshot of the quarter
intakes           {available, source, current: {...} | null,
                   history: [{intake_id, controller, status, outcome, started_at, ended_at, finalized_at, hours,
                              requests, request_budget, item_requests, item_pages_2xx, runs, outlets, holds_that_arose,
                              verification, units, raw_preserved}]}
                  an unfinished intake is `current`, with status, cycle, deadline_at, requests, request_budget, errors, holds,
                  units_published, units_waiting, finalization_waits
acquisition       {available, external_acquisition: "enabled"|"disabled", state: "INTAKE_RUNNING"|"FINALIZING"|"IDLE"}
                  IDLE with acquisition disabled is the normal state between two intakes, not a fault
processing        {available, as_of, states, core_decisions, backlog, units_admitted, units_refused, escalated, needs_a_person,
                   last_tick}
worker            {available, as_of, alive, supervisor_alive, expected, inbox, receipts_waiting, refused, heartbeat_at}
                  `expected` is false when no intake is open and the inbox is empty: a stopped worker is then normal
raw_copies        {available, raw_preserved_items, local_verified_items, source}   from the unit files; null where not derivable
csd               {available, as_of, cycle: {at, outcome, consecutive_failures, blocker, attention, refused, seconds, verify},
                   working_state: {state_id, key, membership_sha256, manifest_sha256, documents, composition_file},
                   releases: [{release_id, frozen_at, manifest_sha256, membership_sha256, documents, parts, rows, predecessor,
                               decision, contract, composition_file, verified: {outcome, at, scope} | null,
                               layers: [{layer, table, version, admission_status}],
                               backup: {state, verified_at} , preservation: {state, verified_at}}],
                   contract: {activated, status, digest, decision_record},
                   stock_difference: {stock_documents, csd_documents, difference, refused},
                   validation_debts: [{id, text, source}],
                   backup: {last_verified_at, last_attempt_at, last_attempt_outcome, unfinished_copies, age_days},
                   fixity: {...protection_status.json, or null with reason}}
qualification     {available, components: [{component, instrument, status, evidence_kind, result, limitation, source}],
                   holds: [{id, outlet_id, reason, since}], escalated, human_review: {state, reason}}
                  evidence_kind is one of HUMAN_VALIDATION, AGENT_REFERENCE, TECHNICAL_CHECK, OPERATOR_DECISION
storage           {available, volumes: [{role, path_label, free_bytes, total_bytes, floor_bytes}], policy_version, limits,
                   spool: {pending, ...}, raw_backup: {ok, at, objects, bytes, oldest_verification_age_days, restore_test},
                   measured: [{class, bytes, at, source}]}     only sizes some producer already recorded
```

## 4. `composition/<perspective_key>.json`

```
schema            "coprepan-observatory-composition/v1"
perspective       {key, kind: "release"|"working_state", state_id, manifest_sha256, membership_sha256, layers_key, frozen_at|at}
population        "CORE/BODY: documents with an accepted CORE decision, words of the text type body (parser words)"
documents, body_words
cols              ["country_id","outlet_id","quarter","month","documents","body_words","title_words","subtitle_words",
                   "subheading_words","caption_words"]
rows              one per country, outlet and month
acquired          [{month_published, month_fetched, documents, body_words}]
core              [{decision, ruleset, documents}]                a decision other than ACCEPT is shown, never counted
reuse             {available, instrument, admission_status, limitation,
                   by_class: [{relation, text_match, relations, documents, body_words}],
                   by_country: [{country_id, technical_duplicates, syndicated_documents, syndicated_body_words}]}
                  `duplicate_of` is a technical duplicate, `syndicated_copy_of` is textual reuse; they are never summed
unknown           {publication_month, outlet, body_words}          documents without a value, by field
checks            [{name, ok, detail}]                             sums equal, documents equal the manifest
seconds
```

The sums over `rows` equal `documents` and `body_words`; a file whose checks fail is still written, with `ok: false`, and the
consumer shows the failure instead of the figures.

## 5. Operation

`scripts/observatory_export.py export` runs from the scheduled task `coprepan-observatory-export` (every 15 minutes, CSD
interpreter, below normal priority). An export that fails leaves the previous files in place; the consumer sees their age in
`generated_at` and marks them as old after 60 minutes.
