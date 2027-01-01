# CO.PRE.PAN scientific dataset (CSD): implementation, data model and interfaces

**Status: IMPLEMENTED ON A BRANCH, NOT ADOPTED, NOT ACTIVE.**
- **Branch:** `arch/crosscorpus-dataset`. No merge to `main`.
- **Contract:** `crosscorpus-scientific-dataset/v1` DRAFT, text revision 3.3 (CO.RA.PAN commit `6e1beef88`, which includes the §4.2 json-text correction, the §6.2 catalogue-form clarification, the §5/§6/§7 clarification of format value, `seq` and `row_start`, the §6.1 `compacted_from` clarification and the §7 naming of manifest keys, with further binding entries allowed; bundle sha256 `38a5128ee82f25812af5af344318eda418d6a8e3ca52dc35358554b093dce398`), vector set 3.

**§7 manifest keys (since `7295f1012`; further entries since `6e1beef88`).** The reader knows `SEGMENTS`, `PARTS`, `DOCUMENTS` and `GROUPS`, and refuses a release that names any other binding entry.
- **Writer:**
  - `binding: {SEGMENTS, PARTS, DOCUMENTS: {file, rows, sha256}}`, plus `GROUPS` when the release has corpus-scoped tables (our proposed extension);
  - `layers[l].versions`, `admission_status` (`status` repeats it);
  - `tables[t].doc_column`, equal to `CORPUS_SPEC.json`.
- **Reader:**
  - checks the SHA-256 and row count of every binding file before reading it;
  - refuses a release without `binding`;
  - accepts our earlier `binding_files` only for our own corpus (`corpus = coprepan`, implementation `coprepan-csd/…`), labelled `pre-naming`, without row check. Every state in the session stores is of this kind;
  - takes the document column from the frozen `CORPUS_SPEC.json` and refuses a manifest that repeats it differently.
- **Test:** `test_section_7_manifest_keys`. Our compaction names in `compacted_from` exactly the inputs whose parts went into that output; an unchanged input is named nowhere (test `test_compacted_from_names_exactly_the_contributing_inputs`). Both `STORE.json` and `CSD_RELEASE.json` carry `format = crosscorpus-scientific-dataset/v1`, and the reader refuses any other value in either file. This implementation has no pre-v1 stores of its own, so it reads none.
  - **Revision 3.2 (packages):**
    - a package's `data/` is a full single-release store;
    - a package's materialised segments are named `DERIVED_SEGMENT`;
    - copy state (`COPY_ID`, `EVIDENCE.jsonl`) stays out of every payload;
    - `PACKAGED` and `MINIMISED` carry the release's whole content and digests;
    - `SUBSET` is a selection (fewer members or tables) with its own digests and a recorded selection decision, and is
      never accepted as the release.
  - **Revision 3.3:**
    - §6.5 working states and releases, including specification continuity (`spec_change`);
    - §3.3 admission status;
    - §3.5 layer metadata, `csd_layers`, and leaving out stand-off layers by four refusal routes;
    - §7 deduplication of segments by id;
    - §10 `epoch-<kkkk>.jsonl`, read in epoch order;
    - §4.2 (correction): stored json text is compact JSON in the delivered key order. Ours does exactly this
      (`types.py`, no key sorting); identities use the canonical form. Readers compare json values parsed, never as text.
  - **What is not implemented:** a declared instrument version (`binds.instrument`, §3.3). This corpus declares none, and a
    specification that declares one is refused. Everything else is followed. Its canonical home is CO.RA.PAN;
  the vendored copy is at [`contracts/crosscorpus-scientific-dataset-v1/`](../../contracts/crosscorpus-scientific-dataset-v1/CONTRACT.md)
  and is pinned in `config/crosscorpus/contract_pins.json`.
- **Adoption:** none. Neither repository has adopted the contract. Adoption needs an operator decision.
- **Production:** nothing runs in production. No release exists on real data: every real state is a `working_state`.
  `release.freeze_release` freezes a release from a working state under a recorded decision. It is exercised only on
  synthetic test data.
- **Ceiling of a quarter** ([CPD-0095](../decisions/CPD-0095_the-quarter-ceiling-in-the-release-path.md)): a release is cut to at
  most 3,000,000 qualified BODY words per country and quarter from 2027-Q1 (`quarter_ceiling`); a release may then be frozen
  from a `<state>.cut-…` working state.
  An undated member fetched before 2027 (outlet's zone) stays; fetched later, or without a fetch time, it is left out and
  counted in `readings.quarter_selection.undated_left_out`.

## 1. What it is

A second, independent implementation of the joint contract (CO.RA.PAN has the first). The two share the contract text and its
vectors, not code: no runtime dependency on CO.RA.PAN's repository, no shared library (contract open point 5). Every identity
is reproduced from the vectors by CO.PRE.PAN's own code (`tests/test_csd_vectors.py`, reader vector in
`tests/test_csd_store.py`).

## 2. Modules (`src/coprepan/csd/`)

| Module | Contract | What it does |
|---|---|---|
| `identity` | §3, §5, §6.4, §7 | canonical JSON, content digest, bound part id, membership and types digests, catalogue entry check, registry head check across epochs. Standard library only |
| `types` | §4 | logical types and their Arrow form; JSON columns as compact JSON text |
| `spec` | §11 | `CorpusSpec`: the explicit form (base columns listed) and the §11 form (implicit base, `layer_patterns`, default `PRODUCTION`) |
| `store` | §5, §6, §6.1, §6.3 (storage), §6.4 | segments, catalogue in JSON header + Parquet parts form (§6.2), location index, retirement, quarantine, registry epochs, `COPY_ID` |
| `intake` | §3–§5, §12 | documents → parts → segments (cluster-pure or staging); reuse of stored parts; refusal of withdrawn documents |
| `release` | §7, §8 | `freeze` (validation rules, binding files, `CORPUS_SPEC.json`, `TYPES.json`, mandatory fields), `check_release`, `binding_of` |
| `views` | §9 | DuckDB SQL: layer views, consumer view per table, `<T>_for_documents(doc_ids)`, reduced reading (`csd_withdrawn`) |
| `compaction` | §6.1 | staging segments → cluster-pure segments, part ids kept, rows compared before registration |
| `withdrawal` | §6.3 | legally required removal: decision + basis, rewrite, quarantine, `WITHDRAW` events |
| `verify` | §9.2 | release, registry, referential, fixity (copy-bound, rotating), content (keyed on content digest), equivalence coverage |
| `archive` | §9.3, §10 | BagIt + RO-Crate package; physically minimised; `package_derivation`; provenance; `views.sql` with `${PACKAGE}` |
| `press` | §11 (corpus part) | CO.PRE.PAN's corpus specification and the per-document row producer on the native objects |
| `press_build` | — | builds a working state from a pinned ledger: incremental, with a work-directory memo |
| `press_qualify` | §9 | byte equivalence against an analysis export bundle |
| `restate` | §3.3, §6.5 | a declared admission-status change of named layers: parts re-bound, rows byte-identical (proven), `spec_change`, the work index's head moved (CPD-0063) |
| `copying` | §9.2 | `copy_store`: the controlled copy without copy state; the new copy gets its own `COPY_ID` and is verified in full |
| `backup` | — | the daily verified copy on D: (`BACKUP_VERIFIED.json`, retention by count) |
| `preserve` | — | the local-first transfer of that verified copy to PRESERVATION (`PRESERVE_VERIFIED.json`), the pending protection job and the backlog status (§5.1) |
| `distribution` | §10 | the two calls of an operator tool: the releases held by verified BACKUP copies, and a verified package of one (§5.2) |

Command line: `scripts/csd_press.py` (`build`, `verify`, `equivalence`, `refreeze`, `restate-status`, `sizes`, `backup`, `preserve`, `preserve-status`, `releases`, `package`). Development environment:
`scripts/csd_dev_env.py` (see §8).

## 3. Data model (`coprepan-press-csd/1-dev`)

- **Document** = `document_version_id` (contract §2). The press work id is `editorial_id`. A correction is a new version, so a
  new document. In a state, the newest version of a work wins; older versions are not members.
- **Cluster** = `country_id` + `publication_month`, with `undated` as a value of its own.

| Table | Kind | Base layer | Stand-off layers | Anchor |
|---|---|---|---|---|
| `documents` | release_wide | `document` (the analysis export's document row) | `provenance`, `core`, `publication_date`, `metadata` (ACCEPTED_WITH_LIMITATION since CPD-0063), `extraction`, `nlp` | — |
| `units` | per_document | `unit` | `block` (extracted block, raw text), `unit_text` (normalised text, spans, normalisation record) | `unit_id` |
| `sentences` | per_document | `sentence` | — | `sentence_id` |
| `tokens` | per_document | `token` | `ner` | `token_id` |
| `relations` | release_wide | `reuse` (`text-reuse/2`, ACCEPTED_WITH_LIMITATION since CPD-0063, scope release) | — | — |
| `decisions` | corpus_scoped (proposed) | `decision`: every ledger row | — | group `run_id` |
| `exclusions` | corpus_scoped (proposed) | `exclusion`: why an annotated fetch is not a member | — | group `run_id` |
| `outlets` | corpus_scoped (proposed) | `outlet`: registry rows | — | group `outlet_id` |

- **Pins.** `nlp_fingerprint` and `extraction_payload_sha256` bind every NLP-derived part to its native object.
  `metadata_fingerprint` binds the metadata layer.
- **Statuses.** A layer's status is its admission status (§3.3/§3.5, `binds.status`): what a release may bind. Every layer of
  the press spec is `ACCEPTED_WITH_LIMITATION`. Editorial metadata and text reuse were `PROVISIONAL` until the operator
  raised them on 2026-12-17 ([CPD-0063](../decisions/CPD-0063_csd-metadata-and-reuse-accepted-with-limitation.md)); their
  limitations are recorded in `press.LAYER_NOTES`. `PRODUCTION` is used nowhere: CO.PRE.PAN has no production stack. A
  `release` freeze refuses `PROVISIONAL`.
  - **Decoupled from the ledger label.** The processing ledger writes `"status": "PROVISIONAL"` into a row's `metadata` entry
    (the enrichment's state at processing time). That label is write-once evidence and stays, also in the `decisions` rows that
    copy it. The admission status is set by a decision, never derived from the ledger.
  - **A status change is a step of its own:** `csd_press restate-status --store <store> --index <work index> --state <new id>
    --layer <l> [--layer <l>] --status <STATUS> --decision <ref>` (`restate.restate_status`). Under the writer lock it re-binds
    every bound part of the named layers from the work index's head under the new status: the rows are read back and must give
    the old content digest, and the binds must be the old ones but for the status. No row is recomputed. The new working
    state is frozen with a declared `spec_change`; the index's head and validation record move to it in one transaction, so the
    next `increment` continues and carries without a rebuild. The command then proves the rows byte-identical per layer
    (`restate.layer_rows_digest` over both states' stored cells). It is crash-safe like an intake: the journal entry, of kind
    `restate`, is committed first. An interruption before the freeze leaves the head unchanged and is redone, with parts
    already written found again. A state frozen but not committed is adopted only if it is exactly the recomputed one. An
    intake refuses to run while a restatement is begun. Refused: no decision reference, an unknown status, a layer that
    already has it, a layer other parts depend on by identity (a base layer with stand-off layers, a layer named in
    `on_document_layers`), layers of `corpus_scoped` tables, and a result that is not the code's specification
    (`press.spec_json`).
- **Base-layer rows.** They are made by the same functions as the analysis export: `scientific_processing.export_candidates`
  selects, `analysis_export.export_bundle` makes the rows. Equivalence holds by construction and is checked byte for byte
  (`press_qualify`).
- **Extraction.** It is not stored as a layer object on the scientific path. The adapter replays it from the sealed packs,
  checked against `extraction_payload_sha256`.
- **The NLP totals of a documents row are not row counts (defined 2026-12-22, audit SCIENCE-12).** `nlp_tokens`, `nlp_sentences`
  and `nlp_parser_words_by_text_type` are totals of the annotation artifact, over **every annotated unit**. The typed projection
  (`analysis_export.typed_projection`) leaves out a module caption of another block kind: the unit is annotated, kept in
  `unit_text` (normalised text, `nt_parser_words`) and exported as an `auxiliary` unit (`scope_reason non_body_block`, no
  sentence, no token row, `tokens_words 0`). So for every document
  `nlp_tokens = rows of tokens + tokens of the left-out units`, `nlp_sentences = rows of sentences + sentences of the left-out
  units`, and `nlp_parser_words_by_text_type[t]` carries the words of the left-out units under `caption` while
  `text_type_tokens` (the projected units) does not. `tokens_total`, `tokens_counted`, `text_type_tokens` and the denominators are
  row-based and unaffected. In `coprepan-csd-2026-12-17.001` this is 820 units in 395 of 29,633 documents (`block_extra.selection`
  = `body-select/1`, `excluded`, `module_caption`): 19,259 tokens (17,156 parser words and 2,103 punctuation tokens) and 1,482
  sentences, accounted for exactly in every document from the stored annotation objects. A reader that needs row counts counts
  rows; the totals say what the NLP step annotated. The identity is a build-time check (`press.nlp_accounting_problems`, raised by
  `press.document_input`) and, on a sealed state, `press.NLP_ACCOUNTING_SQL` (exact on words; no row for a state that holds it);
  `tests/test_csd_nlp_accounting.py`. The sealed release is not changed.

## 4. Physical storage

- **Segments.** One Parquet file per (table, layer, cluster), zstd level 9, dictionary encoding, delta encoding for integers.
  Every segment is write-once and read-only, addressed by its SHA-256. There are no per-document files and no per-document row
  groups.
- **Two intake modes:**
  - **cluster-pure:** one-shot or large intakes;
  - **staging (`mixed`):** small intakes. Later, `compaction.compact` makes cluster-pure segments, and `Store.retire` moves the
    inputs aside under a recorded decision.
- **Catalogue.** The writer uses a JSON header plus a Parquet part table, with binds common to all parts hoisted into the header (§6.2). No
  source memo is written. Since the 3.3 §6.2 clarification (CO.RA.PAN `d0cdde412`, 2026-12-15) the field names are the
  contract's:
  - the header has `parts_table {file, sha256, rows}` and `binds_common`;
  - `parts_count` and `row_groups` are informative only; no reader uses them (compaction counts parts from the catalogue).

  The reader accepts both forms, including for relocation after retirement:
  - the §5 header with embedded `parts`;
  - the header-plus-table form. It follows `parts_table.file` and checks `parts_table.sha256` on every read, location lookups included.

  Tests: `test_a_reader_accepts_both_catalogue_forms_including_for_relocation` and `test_location_lookups_check_the_parts_table_hash`.
- **Registers:**
  - `REGISTRY.jsonl`: hash-chained, in epochs;
  - `INTAKES.jsonl`: one receipt per intake;
  - `EVIDENCE.jsonl`: hash-chained;
  - `COPY_ID`.

## 5. Interfaces for later regular operation (prepared, not activated)

| Interface | Today | Not activated |
|---|---|---|
| Incremental intake | `press_build.build_state(..., previous=<state>, staging=True)`: new ledger lines only (memo of known fetches), the binding of unchanged members carried; text-reuse relations come from an incremental index (new texts only are added) and are written per subject document, so a subject whose relations did not change reuses its stored part, and only subjects that gained or lost a relation get a new part; a member that a hold now covers is excluded | no schedule; the 15-minute rhythm is not switched on |
| Scheduled compaction | `compaction.compact(store, table, layer)` per (table, layer); its retirement candidates need a decision | no schedule, no automatic retirement |
| Verification | `verify.verify_state` with copy-bound evidence and a rotation | no schedule |
| Withdrawal | `withdrawal.withdraw(store, documents, decision=, basis=, actor=, selector=)` | only on a recorded decision with its legal basis; none exists |
| Packaging | `archive.package(..., cleared=, external=)` | external packages need a licence and target decision (open point 8); none leaves the store |

### 5.1 Local-first protection copies (operator decision of 2026-12-17, both corpora)

The protection copy of the store is built once, locally, and moved on; it is never built a second time from the working store.

**Since [CPD-0089](../decisions/CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md) there is one lasting copy per medium** (`backup --lasting`, `preserve --lasting`, `csd/lasting.py`): each run
adds what is new to `<root>/lasting/store`, and the share is supplemented from the copy on D:. Items 1, 2 and 5 below describe the dated
copies made before the switch. Items 3, 4 and 6 hold for both; a pending job is then counted by content, not by date.

1. **BACKUP (D:, local).** `csd_press.py backup` makes the day's copy with `copy_store`, verifies it in full and writes
   `BACKUP_VERIFIED.json` (22:20). This is the only packaging step. Which dated copies stay: 14 daily and 8 weekly, with the
   protections of [CPD-0087](../decisions/CPD-0087_csd-backup-retention-daily-and-weekly.md) (never active; replaced by CPD-0089).
2. **PRESERVATION (share, asynchronous).** `csd_press.py preserve` takes the newest dated BACKUP copy that has that record,
   checks cheaply and locally that it still matches the record (copy id and binding, seals against object sizes and mtimes,
   file and byte counts; no re-hash, no read of the working store), and runs `copy_store` on it into
   `<to-root>/.staging-<date>-<token>/store` (copy only). Then the new copy is verified **on the share** (`_verify_copy`,
   policy `coprepan-csd-preservation/2`, [CPD-0070](../decisions/CPD-0070_csd-preservation-what-a-preserved-copy-is.md), since 2026-12-23), in three levels that
   are reported separately: **file fixity** — its payload is the BACKUP copy's (same files and sizes, SHA-256 of every file that is
   not content-addressed), and every content-addressed object is hashed against its name, by a state's verification or directly;
   **required states** — release-pinned, base and head states are verified on this copy (`verify_states`, each distinct object read
   once) and sealed; **historical working states** — listed as verified or not verified, verified only on an explicit budget
   (`--verify-max-minutes`, default none). The new copy gets **its own** `COPY_ID`, evidence and seals; after that the staging
   directory is renamed once to `<to-root>/<date>/` and carries `PRESERVE_VERIFIED.json` (`file_fixity`, `required_states`,
   `other_states`, `verification_complete`, the two copy ids, `protection_key`) and `FILE_FIXITY.jsonl` (the files already read).
   **No new copy** is made while the newest preserved copy holds the same releases and the same membership and layer versions of
   the newest state and is younger than 30 days: the newer BACKUP date is then `ALREADY_PRESERVED` with `covered`, and its
   additional history is stated as not on PRESERVATION.
3. **Pending protection job.** Until step 2 has succeeded the verified BACKUP copy is documented as `PENDING_PRESERVATION`
   ("D: only") in `<backup root>/preserve_state.json` and in `csd_press.py preserve-status`: attempts, last outcome and reason.
   **Full protection of a date exists only when both copies are verified.** A bounded, monitored backlog of D:-only state is
   accepted; `preserve-status` warns when the oldest unpreserved verified copy is older than `pending.max_age_hours` of
   `config/resource_policy.json` (72 h; `--backlog-hours` overrides) and exits 1.
4. **Reuse of the existing mechanisms.** The transfer starts only outside the share-protection window (default Monday to Friday
   08:00-11:30, Europe/Berlin; `--protection-window`), the policy's calendar and quiet windows (`--ignore-windows` is the
   operator's explicit order), the pause file, CO.RA.PAN's observation of the share (`COPREPAN_SIBLING_PRESERVATION_STATE`:
   degraded, slow, recovering) and the share gate's persisted back-off; the same checks run between files while it copies. It is
   paced to the policy's `backup.max_bytes_per_second` and stops at its `max_minutes`; a stop **keeps** the partial staging, and the
   next run carries the transfer on (exit 3). One run at a time (`.preserve.lock`).
5. **Restart and integrity.** An own staging leftover (owner marker) is promoted by the rename when it already holds a verified
   record; when it is a transfer, complete or not, of a BACKUP copy that still exists, it is carried on — **also when a newer BACKUP
   date exists**: missing files are copied, files already read on this copy are not read again, states with a passing seal of this
   copy are not verified again and the evidence appended so far counts (an unterminated last line of a register is dropped).
   Otherwise it is removed. The required levels have **no time budget** and the task no execution time limit; the protection window,
   the calendar and quiet windows, the pause file, CO.RA.PAN's observation and the share gate stop between files or objects. A kill
   leaves the lock of a dead process, which the next run takes over (host, pid, process start time), and the staging, which it
   resumes. A foreign staging directory is never touched; a dated
   directory without a record is reported and never overwritten (`BLOCKED_UNRECORDED_PRESENT`); a copy that failed its
   verification is kept as `.failed-<date>-<token>` for a person and blocks that date. A date with `PRESERVE_VERIFIED.json`
   is `ALREADY_PRESERVED`: nothing is copied. Retention keeps the newest `--keep` (default 7; the task runs `--keep 100000`, so nothing is thinned, CPD-0087) verified preserved copies, never the
   newest, an unrecorded directory or one that holds more than the copy, its record and the owner marker.

6. **`csd/` is no preserved object (operator addendum 2, 2026-12-17).** The CSD copies live in `<COPREPAN_PRESERVATION_ROOT>/csd`,
   inside the PRESERVATION root, but they are not preserved production objects: they have their own retention, their own
   record (`PRESERVE_VERIFIED.json`) and the backup role takes no CSD copies. The backup of the PRESERVATION primary
   (`primary_backup`, PRODUCTION holding) therefore does not enter the top-level `csd/` directory: not in the incremental
   listing (`_primary_excluded`, so the copies are neither new objects, nor changed ones, nor `MISSING_ON_PRIMARY` when
   retention removes one, and never a reason for a FULL authorisation), and not in the FULL run's baseline
   (`primary_backup.baseline_of_primary`, which passes `PRIMARY_SKIPPED_DIRECTORIES` to `preservation_migration.baseline` and
   `release_contract.tree_listing(skip_top_level=...)`; the directory is not even hashed). The migration's own baseline, its
   verification and the LEGACY holding are unchanged. Other walkers of the PRESERVATION root list manifest areas only
   (`preserved_index`, `preservation`, `preservation_target`) or walk the workspace (`recovery`, `incremental_check`,
   `outage_spool`, `canary_evidence`) and need no exclusion. The operator tools `storage_contract.py migration-inventory` and
   `migration-verify` inventory whatever root they are given and are not role-aware: a run of them on the PRESERVATION root
   would list `csd/`. Tests: `tests/test_csd_preservation_exclusion.py`.

7. **Why the verification on the share was rebuilt (2026-12-17).** The first scheduled run (12:00) copied the BACKUP copy
   (112 payload files, 527,105,395 bytes) to the staging in 5.5 min and was killed at 14:30 by the task limit inside
   `verify_state(base-1, full=True)` on the share; no evidence row had been written (they were appended at the end of a
   state). *Measured* on a local scratch copy of the BACKUP copy (operations counted per phase): one full verification of
   base-1 made **388,589** file-system metadata calls, **388,316** of them in the referential pass, where
   `store.current_location()` looked at the object of every one of the **386,884** parts (`available()` = `Path.is_file()`);
   another 1,432 came from the relation check (R4.4), which did the same per relation part. All other phases together made
   ~270 calls and read ~0.8 GB (objects 462.8 MB, catalogues). *Measured* on the share (read-only probe of the staging,
   2026-12-17): one stat costs **63-78 ms**. So the per-part look alone costs ~7.5 h per state over the share; the run could
   not finish base-1 and the next run would have removed the staging, copied again and been killed again. The fix: one look
   per object and pass (`Store.available_segments()`, `current_location(..., available=)`; in `verify` and in
   `relations.column_values`), evidence appended object by object (1 MiB write buffer), `stop` with outcome `INCOMPLETE`
   (no verdict, no seal; `VERIFIER` and the seal schema are unchanged: every evidence row still states a check that happened),
   and the bounded, resumable `_verify_copy` of items 2 and 5. *Measured* after the fix on a fresh local copy, all three
   states: 532 opens, 258 parquet reads, 35 evidence appends and ~870 stats (5,075 measured before the relation check was
   changed too, of which 4,296 were its per-part looks, now 3 x 29); base-1 hashes all 27 objects it binds and checks
   all 386,884 parts (469 s locally under concurrent load; 341 s in the BACKUP verification), base-2 and
   `coprepan-csd-2026-12-17.001` reuse this copy's evidence (6 s each locally). *Estimated* over the share (70 ms per
   metadata call, ~6 MB/s): ~2-3 min of round trips, ~1.7 GB read (~5 min), 161 MB of evidence written (~0.5 min), ~6 min CPU:
   about **15 min** (assumption-bound; the budget of 40 min leaves room, and a stop is resumed). Other per-part lookups remain
   in paths that do not run on the share copy today (`views.connect`, `archive`, `press_qualify`, `restate`); a reader that
   opens a copy over the share would meet the same cost.

The long-term roles of PRESERVATION and BACKUP are unchanged; only the order in which the copies are made and moved is.
Task: `COPREPAN_CSDPreserve` (`scripts/install_csd_tasks.ps1`, Monday to Friday 12:00; prepared, not registered). Tests:
`tests/test_csd_preserve.py`.

## 5.2 Handing a release over (operator calls)

The distribution tool itself is CO.RA.PAN's (`scripts/csd_distribution_v1.py` there); it calls two commands here and copies no packaging logic. Nothing runs by itself and no built package is kept by this repository.

* `csd_press.py releases --json` (read only, small files): per release its freeze time, manifest SHA-256, documents, and the newest verified BACKUP copy that holds it, with whether that copy verified the release's state.
* `csd_press.py package --release <id> --out <new dir>`: the whole release (corpus-scoped tables included, internal) from that copy, verified; the last output line is one JSON object `{ok, release_id, package, bag_manifest_sha256, problems}`. The package takes the name `<new dir>` only when the verification passed.

The backup root defaults to `csd_backup` beside the BACKUP root. Two builds of one release are **not** byte-identical (the package's catalogue headers, registry, `STORE.json`, RO-Crate file and derivation carry the build time): a caller that reuses a package compares the release manifest and keeps the bag digest of the build it kept. A descriptive supplement such as a code book travels beside a package, never inside it.

## 6. Reader interface (for consumers, Studies included)

- **Opening.** Python: `views.connect(store_root, state_id)`. R: execute `views.sql` of a package after replacing `${PACKAGE}`,
  or generate the statements with `views.view_sql(store, state, root_placeholder=...)`. The release check runs first; on any
  mismatch there is nothing to read.
- **Verification gate (Phase III, 2026-12-15).** `connect` now requires by default a current verification seal of the
  state on this copy (`verification="require"`): written by a successful `verify` with content checks, at most 7 days old
  (PROPOSAL), with every bound object and catalogue unchanged in size and mtime. Without it `connect` refuses. A development
  reader opts in with `views.connect(store_root, state_id, verification="unverified")`; the view `csd_access` records the
  mode. See `CSD_PRESS_CONTINUOUS_OPERATION_2026-12-15.md` section 5.1.
- **Per table `T`:**
  - `T` is the consumer view: the base layer LEFT JOIN its stand-off layers on `document_id` and the anchor, plus
    `_csd_document_id`, `_csd_row_ix` and `_csd_doc_order`. The view is not sorted; order by `_csd_doc_order, _csd_row_ix`.
  - `layer_T__<layer>` is one layer on its own.
  - `T_for_documents(doc_ids)` returns the rows of the listed documents only, in reading order. The filter is applied before
    the joins.
- **Binding.** `csd_documents` holds membership and order; `csd_segments`, `csd_parts` and `csd_groups` hold the rest.
- **JSON columns** arrive as JSON text (`views.decode_rows`, or `json_extract` in SQL).
- **Corpus-scoped tables** (`decisions`, `exclusions`, `outlets`) are keyed by their group column, not by member documents.
- **Withdrawn documents.** A state that binds withdrawn documents fails closed. `reduced_reading=True` reads the rest and lists
  what is missing in `csd_withdrawn`.

## 7. Deviations and proposed extensions

These are marked in the code and have been raised with CO.RA.PAN, which records them as contract open points 6 and 7 for
revision 4:
- table kind `corpus_scoped` with a `group_column` and `GROUPS.parquet`;
- a table-level delta for release-wide tables (`Intake.add_table`).

A reader that does not know a table kind must refuse the state.

## 8. Stack (candidate, not adopted)

- **Pins.** `pyarrow==26.0.1` and `duckdb==2.0.1` with SHA-256 hashes in `config/stack/csd-requirements.txt`. They are the
  same versions and wheels CO.RA.PAN qualified.
- **Installation.** `scripts/csd_dev_env.py create <venv>` installs them offline (`--no-index --require-hashes`) from a
  wheelhouse named by `COPREPAN_WHEELHOUSE`, into a venv of their own.
- **Shared interpreter.** It is not changed. Tests that need the stack are skipped there.
- **Adoption** needs a recorded decision.
