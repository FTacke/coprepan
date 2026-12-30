# Storage, Preservation and Provenance — component index

**Status (corrected 2026-12-22, cross-corpus audit finding STO-7; CSD copies updated 2026-12-24): IN OPERATION ON THIS WORKSTATION.** Root resolution,
promotion, the outage spool, the state machine with its ledger, the layer store (§13), the fetch record and the sealed WARC pack
with its promotion ([acquisition index](../acquisition/INDEX.md)) are tested code **and run against real targets**: the roots of
this workstation are configured (§19), the PRESERVATION primary is the institutional share (since 2026-10-18, §20.6), BACKUP is on
`D:` (verified since 2026-10-19, §20.8), the LEGACY holding is PRESENT (2026-10-20, §20.7), and packs of real intakes are
preserved on the share (the spool on `D:` bridges a slow or absent share, §22). The cross-corpus scientific dataset (CSD) has its
own protection path since 2026-12-17: release `coprepan-csd-2026-12-17.001` has a BACKUP copy on `D:` and a PRESERVATION copy on the
share, each verified once under its own copy id; the daily CSD backup (`COPREPAN_CSDBackup`, 22:20) did not complete from
2026-12-18 to 2026-12-21 and **completes again since the repair** (verified backups of 2026-12-22 and 2026-12-23; the four
unfinished directories of 18 to 21 December were deleted on 2026-12-23 after proof of coverage; release `coprepan-csd-2026-12-22.001`
has a verified BACKUP copy and, since 2026-12-24, a PRESERVATION copy: all files equal to BACKUP, all 6 required states verified,
502 of 505 historical working states not individually verified on the share, CPD-0070; see `docs/STATUS.md`, top block),
`COPREPAN_CSDPreserve` (daily 12:00) transfers a verified backup to the share when there is something new to protect (CPD-0070), and
the weekly `CSDReconcile` ran for the first time on 2026-12-23 (return code 0).
What this header earlier said — "no fixity schedule, no reconciliation and no backup exist; no storage root is configured; nothing
has been preserved; nothing has run against a real target" — was the state of 2026-10-08 and is **false today**. Not re-checked in
this correction: whether a fixity schedule for the raw WARC packs exists (§8 names it as Phase 2; treat it as absent until a later
section says otherwise). Governing decisions:
[CPD-0005](../decisions/CPD-0005_core-pipeline-contracts.md) §3 and
[CPD-0001](../decisions/CPD-0001_strategy-c-greenfield-core-and-foundation-principles.md) §3.
Current state: [`docs/STATUS.md`](../STATUS.md).

*Status note 2026-10-22 (consistency audit, kept for history): the 2026-10-08 sentence was already out of date then.* The joint
contract is in revision 2 (`49a3ca88…afb036`, CPD-0031; §20 still quotes revision 1's digest as the state of 2026-10-08).

This is the single entry point for: what a preservable source object is, how it is contained and
promoted, the preservation state machine, storage roles and classes, retention, fixity, backup,
capacity, and the provenance chain.

---

## 1. Principle: preservation-first

> The primary raw object of COPREPAN 3.0 is a **reconstructable fetch**, not the extracted article
> text. Extraction, normalisation and NLP are derived layers. **No derived layer may be the only
> copy of a source.**

The legacy system kept no HTML, no HTTP status, no headers and no final URL for any of its 64,932
article rows; no text can be re-extracted, verified or repaired, and its two systematic extraction
defects are permanent (audit T-1 to T-4). That is the failure this component exists to prevent.

`ACQUIRE ≠ PROCESS ≠ ADMIT`: acquiring bytes, processing them and admitting a text to a release
are three separate acts with separate state.

## 2. The fetch record

The minimal preservable unit is the **fetch record**, not the article.

| Component | Content | Tier |
|---|---|---|
| request | requested URL, method, the request headers that matter (user agent, conditional headers), reference to the discovery event | required |
| response envelope | status, final URL, redirect chain, response headers, fetch start and end as UTC instants | required |
| body | the **exact response bytes**, identified by `sha256` | required |
| policy context | robots decision and the robots.txt version consulted; access class observed (`open` / `metered` / `paywalled`); crawler version; policy version | required |
| discovery provenance | the channel document (feed or sitemap bytes) the URL was found in, itself preserved | required |
| rendered DOM, screenshot | only for outlets qualified as needing rendering | optional tier, later decision |
| linked media (images, video) | not preserved | out of scope |
| PDFs (e-paper) | not acquired in the foundation | later decision |

The body is stored as received: no transcoding, no charset repair, no decompression-recompression
that changes the identified bytes. Decoding is a recorded step of extraction.

## 3. Container: sealed WARC packs

Target container (decided as the direction; no technical contradiction was found against the
CO.RA.PAN 3.0 storage contract, which is container-agnostic — its promotion unit is "a file with a
stable identity and a manifest"):

- Bodies and their request/response records are written into **WARC packs** (one gzip member per
  record), **one pack per outlet and UTC day**, with a line-oriented index (fetch id, URL, body
  hash, pack, offset).
- A pack is appended to in the runtime workspace, then **sealed**: pack hash computed, manifest
  written. A sealed pack is never modified.
- The sealed pack is the **promotion unit** (§5). Only after verified promotion are its fetch
  records `RAW_PRESERVED`.
- Channel documents are preserved in the same way.

Why WARC: it is the standard web-archive container and keeps request, headers and body together;
packing avoids millions of small files on a network share; a sealed pack is a natural unit for
promotion, fixity and retention.

Open design points for the Phase-2 implementation (to be settled by measurement and recorded in a
decision, not assumed here): the WARC library and its pin, the compression codec, the index format,
maximum pack size and rollover, how a manifest references records. **No WARC pipeline is
implemented.**

## 4. Preservation state machine

```text
DISCOVERED → FETCH_PLANNED → FETCHED → RAW_VERIFIED → PRESERVATION_PENDING → RAW_PRESERVED
                    │
                    ├─ FETCH_FAILED(reason, retry_at)
                    ├─ REFUSED_BY_POLICY(reason)
                    └─ QUARANTINED(reason)
```

- Every transition is appended to a ledger **before** the state changes. An illegal transition
  raises.
- `PRESERVATION_PENDING` is **not** preserved. A hash disagreement means the object does not become
  `RAW_PRESERVED`.
- Extraction may only read `RAW_PRESERVED` objects.
- States are named tokens. The legacy system had seven free-text statuses in its data and five in
  its model comment.

## 5. Storage roles and root resolution

Roles (adapted from CO.RA.PAN 3.0; one role per function, never mixed):

| Role | Holds | Root |
|---|---|---|
| `REPOSITORY` | code, configuration, documentation, small fixtures, compact hash-bound evidence records. **No corpus data, no runtime state.** | the checkout |
| `RUNTIME` | open packs, ledgers in flight, frontier, caches, scratch, working layer store | `COPREPAN_WORKSPACE_ROOT` |
| `PRESERVATION` | sealed packs, manifests, tombstones, release bundles. Durable and authoritative; not a working area. | `COPREPAN_PRESERVATION_ROOT` |
| `SPOOL` | bounded local write-ahead buffer for preservation outages. Not a second archive. | `COPREPAN_SPOOL_ROOT` |
| `DISTRIBUTION` | read-only publication copy of releases. Not a source of truth. | `COPREPAN_DISTRIBUTION_ROOT` |
| `EXCHANGE` | temporary hand-over zone. Not an archive. | `COPREPAN_EXCHANGE_ROOT` |
| `BACKUP` | a second physical copy with its own verification states; never on the primary's volume | `COPREPAN_BACKUP_ROOT` — on `D:` since 2026-10-19 (§20.8) |

Deliberate difference from CO.RA.PAN 3.0: there the runtime workspace was separated from the
checkout late (its D85/D87), and an unset workspace variable still means "historical in-checkout
locations". COPREPAN 3.0 starts with the separation: **an unset root is a refusal**, there is no
in-checkout fallback, and there is nothing to migrate later.

Resolution rules:

- Roots are resolved from the environment; tracked configuration
  ([`config/storage_targets.yml`](../../config/storage_targets.yml)) holds logical roles and
  `${ENV}` references only. Concrete paths live in a gitignored `.env` or
  `config/storage_targets.local.yml`.
- **Fail closed.** Not configured → refusal. Configured but unreachable → refusal *before any byte
  moves*. Read-only → refusal. No default, no guess, **no fallback to local disk or to the
  checkout**.
- **An unreachable target is never reported as empty.** Its usage is unknown, not zero.
- No drive letter, UNC path or home directory in tracked domain logic or configuration. A test
  enforces it (`tests/test_repository_contract.py`).
- **Roles are kept apart by code, not by habit** (CPD-0014): `validate_role_separation` refuses two roles on one root or one inside another (the checkout included), and a `BACKUP` on the volume of `PRESERVATION`. A role that is not configured is `None`, not a default (`resolve_configured_roles`).
- The machine values live in the gitignored `.env`, read for `COPREPAN_*` names only; the process environment wins (`workstation_environment`).
- **These rules are the joint contract `crosscorpus-storage/v1`** (CPD-0015, §20): the same roles, states and refusals bind CO.RA.PAN, and both repositories check their code against the same reference cases.
- **Same function = same logical name on every target.** Logical area names are English, lower
  case, ASCII; no historical synonym for a data class that already has a name.

## 6. Promotion semantics

Taken over from CO.RA.PAN 3.0 unchanged in meaning (there keyed on a recording, here on a pack):

```text
sealed pack → validate → stable identity → sha256 → manifest → verified immutable master
```

- **Atomic:** copy to a `.part-<hex>` name in the destination directory, hash *the landed bytes*,
  then atomic rename. A `.part-*` file is never a master.
- **Idempotent:** a completed promotion re-verifies and writes nothing.
- **Repairing:** a manifest whose master is missing or mismatched is re-promoted and reported as
  repaired.
- **Identity conflict** (same identity, different content) is a hard refusal, never resolved
  automatically and never by deleting.
- **Duplicate** (same bytes under another identity) is recorded, not copied twice.
- **Outage spool:** if the preservation target is unreachable, a verified local copy is spooled
  and the object is `PRESERVATION_PENDING`; on return the same promotion function runs. The spool
  is bounded (free space that must remain; ceiling on spool size). A *content* refusal is never
  rerouted into the spool: spooling answers unavailability only. A crawler must not stall on a
  share outage, and must not pretend to have preserved.
- **No delete function.** The preservation code has no deletion path, enabled or disabled; a
  structural test asserts the absence.

## 7. Storage classes, retention, deletion

Classes (adapted from the CO.RA.PAN 3.0 retention policy; audio-specific classes dropped):

| Class | Content | Default |
|---|---|---|
| `acquisition_source` | sealed packs, channel documents | `retain_until_freeze`; deletion gated |
| `corpus_text_annotation` | extraction, normalisation, NLP, enrichment and release layers | regenerable by version; released layers permanent with the release |
| `provenance_manifest` | manifests, ledgers, identity tables, tombstones | permanent |
| `frozen_evidence` | gold sets, freeze inventories, completed review files, frozen predictions, evaluation results | permanent, immutable |
| `processing_workspace` | open packs, scratch, working stores | transient |
| `model_cache` | installed models | transient, reinstallable |
| `operational_log` | logs | transient |
| `unclassified` | anything not yet classified | **never cleanup-eligible** |

A file is `frozen_evidence` when a completed human decision, a freeze manifest or a published
evaluation result is bound to *those exact bytes* and could not be re-derived without them.

Retention rules:

- **Nothing is deleted by age.** Age is not a gate. An unknown never satisfies a gate.
  The present reachability of a source URL is never a reason to delete a preserved copy — link rot
  is why the copy exists.
- The default source retention must never be the destructive one.
- After a corpus release, packs holding only non-admitted fetches (galleries, home pages, binaries)
  *may* become delete-eligible through an explicit gate mechanism, with a **tombstone written while
  the bytes are still present** (identity, hash, size, reason from a closed vocabulary, decided by,
  decided at, policy version). This is the only controlled way to drop redundant raw material.
- **Named by a frozen release is a hold** (added 2026-10-08, CPD-0011; joint release contract
  §6.3). An export that any frozen release names is never deleted, overwritten or rewritten for as
  long as that release exists; neither is a pack holding a fetch such an export names as a source.
  The delete-eligibility of the rule above therefore applies only to packs that no export of a
  frozen release refers to. No retention code exists; this rule binds whatever is built.
- Derived layers are regenerable and may be pruned by version under a recorded decision.
- How long raw third-party copies may be retained at all is part of the open acquisition policy
  (master plan §13, O-1).

## 8. Fixity and backup

- Pack hashes are re-verified on a schedule and before every release. Reconciliation can rebuild
  the ledger from the target manifests.
- Backup carries digest-bound verification states: local copy verified, remote sync confirmed,
  remote restore verified. **A copy that cannot be verified is not a backup**; a refreshed backup
  does not inherit an old confirmation.
- A **restore test** is part of the Phase-2 gate.
- **The runtime workspace** (CPD-0077): the closing check of an intake re-reads the packs and layer answers that are new or
  affected; `scripts/integrity_check.py complete`, weekly, re-reads all of them and the record. The preserved masters are the
  fixity rotation's (CPD-0072). Layer answers have no second copy: they are derived and can be rebuilt locally (table in
  CPD-0077).

## 9. Provenance chain

```text
outlet → channel → discovery event → fetch → preserved source object → extraction →
normalisation → NLP → enrichment → release record
```

For any released text, the following must be answerable **from stored records alone**: which
outlet under which registry version; which URL, found when, in which channel document; fetched
when, with which status, final URL and headers; which bytes (hash) in which pack; which extractor
and version with which block decisions; which normalisation operations; which annotator, model and
model version; which enrichments under which version; which release and selection policy admitted
it.

Identity model (five identities, canonical URL key, duplicates):
[`docs/architecture/TARGET_ARCHITECTURE.md`](../architecture/TARGET_ARCHITECTURE.md) §6 and
[`docs/architecture/TERMINOLOGY_AND_NAMING.md`](../architecture/TERMINOLOGY_AND_NAMING.md) §5.

## 10. Capacity

**Raw HTML volume is not measured** — the legacy system kept none. The only figures are scenario
assumptions from the audit (§8.5), reproduced here with that label and not to be quoted as
estimates:

| Quantity | Label | Value |
|---|---|---|
| fetches per day (100 outlets × 150) | scenario assumption | 15,000 |
| compressed body size per fetch | scenario assumption | 50 KB (range considered: 20–100 KB) |
| raw volume per year | derived from the assumptions | about 270 GB (110–550 GB) |
| free space on the CO.RA.PAN preservation share, 2026-10-05 | measured there, reported by the audit | 177.62 GiB, quota mode `SHARED`, 100 GiB reserve floor |

Consequence: under any scenario row, COPREPAN raw preservation does not fit beside CO.RA.PAN on
that share for a year. **The preservation target and its capacity are a precondition for
production crawling** (master plan §13, O-3, O-4). The Phase-2 canary must measure bytes per fetch
before any capacity figure is trusted. Capacity models distinguish `measured` rates from
`configured_assumption` rates.

## 11. Open

| Item | Kind | Where |
|---|---|---|
| Preservation target (own allocation or shared with CO.RA.PAN) | institutional | master plan §13, O-3 |
| Storage capacity | institutional, then measured | master plan §13, O-4 |
| Retention period for raw third-party copies; who may access them | institutional / legal | master plan §13, O-1 |
| Durable location (role) of the non-released layer store | technical, Phase 1 — **still open**: the store takes any directory | master plan §11 |
| WARC library, codec, index format, pack rollover | **partly settled 2026-10-07 by CPD-0005 §3**: own standard-library writer (`pack-writer/1`), gzip per record, index derived at seal time and bound by the manifest. Read by warcio 1.7.5 for the written subset (§14). Still open: other tools, another codec, rollover by size, `revisit` records | this document §3, §14 |
| Wire bytes or transfer-decoded bytes as the stored body | **settled 2026-10-07 by CPD-0006 §1.2**: the payload with its content coding, without transfer coding | CPD-0006 |
| Scheduled fixity re-verification; reconciliation of the ledger from the target manifests | technical, Phase 2 — today: `pack.verify_sealed` and `preservation.verify_master` on demand | §8 |
| Reuse of the `corapan_playground` storage modules as a dependency | technical, Phase 1 — own code against the same on-disk conventions for now (§13); the consolidation question stays open | master plan §13, O-8 |
| Phase-1 gate on a **real** preservation target | needs O-3 | master plan §11 |
| Cross-process locking of ledger and layer store | technical; single writer assumed today | §13 |
| A content index for the duplicate check (today a linear scan of manifests) | technical, Phase 2 | §13 |

## 12. Milestones

- 2026-10-06 — principles and target design recorded (repository bootstrap). Nothing implemented.
- 2026-10-07 — Foundation Core I: the primitives of §13, tested on temporary directories only.
  Run report: [`docs/agent-runs/2026-10-07_foundation-core-i.md`](../agent-runs/2026-10-07_foundation-core-i.md).
- 2026-10-07 — CPD-0005: fetch record and sealed WARC pack decided and implemented; a pack and its
  index are promoted (areas `raw`, `raw_index`) and read back from the preservation root in the
  vertical canary — on temporary directories, with synthetic fixtures.
  Run report: [`docs/agent-runs/2026-10-07_foundation-architecture-and-core-pipeline.md`](../agent-runs/2026-10-07_foundation-architecture-and-core-pipeline.md).
- 2026-10-07 — CPD-0006: the stored body defined (payload with content coding, without transfer
  coding); pack interoperability checked with an independent reader (§14); preservation-target
  readiness check (§15) and capacity model (§16) built. No target chosen, no capacity measured.
  Run report: [`docs/agent-runs/2026-10-07_discovery-acquisition-readiness-offline-e2e.md`](../agent-runs/2026-10-07_discovery-acquisition-readiness-offline-e2e.md).
- 2026-10-08 — CPD-0015: the joint storage contract `crosscorpus-storage/v1` in force; the outage spool wired into the
  acquisition path; topology record and migration parameters (§20).
  Run report: [`docs/agent-runs/2026-10-08_joint-storage-contract-and-spool-wiring.md`](../agent-runs/2026-10-08_joint-storage-contract-and-spool-wiring.md).

## 13. What exists (Foundation Core I)

Tested on temporary directories. None of it has run against a real storage root.

| Mechanism | Code | On-disk contract |
|---|---|---|
| Root resolution (§5) | `src/coprepan/storage_roots.py` | reads `config/storage_targets.yml`; refusals `StorageRootNotConfigured`, `StorageRootUnusable` (relative, filesystem root, inside the checkout), `StorageRootUnreachable`, `StorageRootReadOnly`; never creates a root; `.env` is read only on request |
| Promotion (§6) | `src/coprepan/preservation.py` | master `preservation/<area>/<relative path>`; manifest `preservation/manifests/<area>/<object id>.json`, schema `coprepan-preservation-manifest/v1`; staging `<name>.part-<hex>`; landed bytes re-hashed before the atomic rename; outcomes `promoted`, `already_preserved`, `repaired`, `duplicate_recorded`; refusals `HashMismatch`, `IdentityConflict` |
| Outage spool (§6) | `src/coprepan/outage_spool.py` | bytes `preservation/pending/<area>/<relative path>`; record `state/pending/<object id>.json`, schema `coprepan-preservation-spool/v1`; both bounds of `SpoolPolicy` are mandatory, no built-in size |
| State machine and ledger (§4) | `src/coprepan/ledger.py` | one JSON object per line, schema `coprepan-ledger-record/v2` *(v1 until 2026-10-08; CPD-0009 §5)*: each record names the SHA-256 of the record before it; appended under an append lock, flushed and read back before the state changes; state is the replay of the ledger; a torn last line is quarantined to `<name>.torn-<n>`, never dropped |
| Layer store | `src/coprepan/layer_store.py` | `<root>/<stage>/<fp[:2]>/<fingerprint>/<artifact id>/{payload, manifest.json, PROMOTED}`; fingerprint schema `coprepan-layer-fingerprint/v1`; artifact id `ar1-` + 32 hex |

Notes that bind later work:

- The promotion unit is "a sealed file with an identity". Since CPD-0005 §3 that is the sealed
  pack `pk1-<outlet_id>-<YYYYMMDD>-<nnn>` under `preservation/raw/<country_id>/<outlet_id>/`, with
  its index under `preservation/raw_index/…`; the promotion functions themselves stay generic.
- The state machine is the one of §4. One edge is implemented that the diagram does not draw:
  `FETCH_FAILED → FETCH_PLANNED`, the retry that `retry_at` implies. The fetch stage (Phase 2)
  confirms or corrects it.
- A duplicate (same bytes under another identity) gets a manifest with `duplicate_of` pointing at
  the holder's master; nothing is copied.
- The preservation module contains no deletion call at all (asserted structurally). The spool
  releases its own copy only after the promoted master has been re-read and verified.
- Staging name, hash-then-rename order and manifest rendering follow the CO.RA.PAN 3.0 storage
  code as read on 2026-10-07; the manifest *fields* are COPREPAN's own (a pack is not a recording).

## 14. Pack interoperability

**Claim, exactly:** packs written by `pack-writer/1` — the record subset it writes (`warcinfo`,
`response`, `metadata`; one gzip member per record) — are read by **warcio 1.7.5**
(`ArchiveIterator`, digest checking on): every record is found, typed and addressed as written;
every payload comes back byte for byte, including empty, binary and content-coded bodies;
SHA-256 block and payload digests are verified by the reader (a record with a wrong digest is
flagged). Tested on a synthetic pack and on the pack of the offline canary after promotion
(`tests/test_warc_interoperability.py`, `tests/test_offline_e2e.py`).

**Not claimed:** WARC conformance in general; behaviour with other tools (indexers, replay
systems); anything about record types the writer does not write.

Two findings, kept as tests:

- A `Transfer-Encoding` header rendered as received would make a reader de-chunk bytes that are
  not chunked. It is written as `X-Coprepan-Orig-Transfer-Encoding` in the pack; the fetch record
  keeps it as received (CPD-0006 §1.2).
- warcio reads a **truncated** pack without complaint and returns less. Interoperability is not
  fixity: a pack is trusted because its bytes hash to its manifest, and this repository's own
  scan refuses a torn tail.

## 15. Preservation-target readiness (O-3)

**Status 2026-10-08: an interim primary is configured and qualified (§19); the long-term target is not chosen.** Original text: no target was chosen and none configured; O-3 is an institutional decision. What exists is
the contract a target must meet and the check for it (`src/coprepan/preservation_target.py`,
CPD-0006 §7).

| Check | Passes when |
|---|---|
| `usable_root` | absolute, not a filesystem root, not inside the checkout |
| `reachable` | an existing directory; otherwise its content is *unknown*, not empty |
| `target_identity` | the marker `coprepan_preservation_target.json` exists and is readable — written once by `initialise_target` when the operator takes the target into service |
| `free_space` | free bytes known and at least the required amount (an input, no default) |
| `writable`, `atomic_promotion`, `no_silent_overwrite` | a probe file can be staged, flushed, hashed, renamed atomically and re-read; an exclusive create refuses an existing name |
| `long_names` | a 190-character file name can be created |
| `case_sensitivity` | information only |
| `fixity` | up to 50 held objects per area verify against their manifests |

The probe writes a few hundred bytes into `_readiness_probe/` and removes exactly those; it never
touches `preservation/`. A report is `READY` or `NOT_READY` with every check listed.

**For the operator, to close O-3:** choose the target; set `COPREPAN_PRESERVATION_ROOT` in the
workstation `.env`; run `initialise_target` once with a target id; run `check_readiness` with the
free space the capacity model calls for; then the second half of the Phase-1 gate (promotion,
idempotence, conflict and crash recovery on that target).

## 16. Capacity model (O-4)

`src/coprepan/capacity.py` (CPD-0006 §8): a calculator whose inputs are labelled `measured`,
`estimated` or `assumed` and whose outputs carry the weakest label beneath them.
`python -m coprepan.capacity --help` lists the nine inputs; none has a built-in value.

Evidence available on 2026-10-07:

| Quantity | Value | Label |
|---|---|---|
| legacy fetch rows, total | 64,932 over 23 distinct crawl days (2025-12-18 to 2026-06-15), 53 outlets with rows | measured, on a copy of the legacy database, 2026-10-07 |
| legacy fetch rows per active crawl day | median 3,112; mean 2,823; maximum 5,986 | measured, same |
| legacy fetch rows per outlet and crawl day | median 115; maximum 367 | measured, same |
| legacy extracted text per `ok` article | mean 2,854 characters, 467 words | measured, same — **extracted text, not page size** |
| legacy stores | `json_raw` 127.0 MB (949 files); `json_raw_extended` 40.1 MB; `json_annotated` 17.0 GB (926 files) | measured, file sizes, 2026-10-07 |
| pack overhead per fetch (WARC headers + fetch record, compressed) | about 1.3 KB | measured, on synthetic exchanges with four response headers; real responses carry more headers |
| extraction record against the page it was made from | 5.2 KB for a 2.3 KB page | measured, on one synthetic page; **not a rate for real pages** |
| index row, ledger and request-log rows per fetch | of the order of 0.4 KB and 3 KB | estimated, from the record formats |
| **stored (compressed) body bytes per fetched page** | **unknown** — the legacy system kept no page | the audit's scenario assumption of 50 KB (20–100 KB) is the only figure |
| fetches per day under a registered outlet set | unknown — no outlet is registered | — |

**O-4 cannot be closed from this evidence.** The one number that dominates every scenario, the
size of a real stored page, has never been measured, and the legacy rate describes 53 outlets
under a crawl loop that fetched each URL once. What is missing, exactly: *stored body bytes per
fetch and fetches per outlet-day, measured on real outlets* — the Phase-2 canary's job. Until then
any total is a scenario, and the calculator labels it so.
- 2026-10-07 — CPD-0007: a 304 answer is preserved as its own fetch (empty body, `revalidates`),
  written to the pack as an ordinary response record — a WARC `revisit` record stays open (§11).
  Legacy freeze manifest built (legacy index §5): a manifest, **not** a preserved copy; the copy
  and its restore check need O-3. Admission labels and candidate qualifications are further
  append-only tables of the runtime workspace, whose durable home is open like that of the
  identity tables.
  Run report: [`docs/agent-runs/2026-10-07_pre-canary-completion-legacy-freeze-phase3-readiness.md`](../agent-runs/2026-10-07_pre-canary-completion-legacy-freeze-phase3-readiness.md).
- 2026-10-08 — adversarial audit with real process kills and real concurrent processes
  (CPD-0009; §17). Repaired: lost appends between processes, conflicting promotions under one
  identity, conflicting layer answers, four unrecoverable interruption states, an unchained
  ledger. One writer per workspace is now enforced.
  Run report: [`docs/agent-runs/2026-10-08_adversarial-persistence-crash-recovery-concurrency.md`](../agent-runs/2026-10-08_adversarial-persistence-crash-recovery-concurrency.md).

## 17. Interruption, concurrency and integrity (CPD-0009)

**One writer per workspace.** Every operation that writes a workspace holds its writer lock
(`src/coprepan/exclusive.py`): an operating-system lock on `<workspace>/.writer.lock`, released by
the system when the process ends. A second process gets `WorkspaceBusy` at once. The file is
empty and permanent; whether the lock is held is not readable from the file.

**After an interruption** (`src/coprepan/recovery.py`):

| `diagnose` class | Meaning | Way on |
|---|---|---|
| `CLEAN` | nothing open | — |
| `INCOMPLETE_RESUMABLE` | a step did not finish: an unsealed pack, a sealed pack without manifest, a promotion without its last transition, a run without a result, a request planned and never ended | run the step again |
| `NEEDS_REPAIR` | an append-only file ends in an incomplete record: ledger, a table, an open pack | `repair`, then run the step again |
| `DAMAGED` | lost evidence, a master or layer that does not verify, contradicting rows, a record that is not the one its id names | a person; nothing is changed automatically |

`repair` moves a torn tail into `<name>.torn-<n>` beside the file. It rewrites, invents and
deletes nothing.

**What is left behind and never read as data:** `*.part-<hex>` (an interrupted staged write),
`layers/.staging/<hex>` (an abandoned or withdrawn layer write), `*.torn-<n>` (a torn tail).
Nothing collects them; `diagnose` counts them.

**What is hashed and what is not** (single changed bits, measured 2026-10-08 on the canary
workspace, 40 per file; "noticed" = `diagnose` does not say `CLEAN`):

| File | Noticed |
|---|---|
| preserved masters; workspace pack; pack index; layer payload; layer manifest; ledger; run record | 40 of 40 in every file |
| layer marker | 199 of 200 |
| run result | 30 of 40 |
| pack manifest (`.pack.json`) | 27 of 40 |
| preservation manifests | 51 of 80 |
| identity tables | 88 of 160 |

The unnoticed changes are in fields no digest covers: descriptive fields of manifests, and whole
rows of tables that are derived (identity) or evidence without a chain (request log, discovery).
*Closed for the evidence and the derived tables by CPD-0010; see "Evidence classes" below.* What
remains is the descriptive fields of the manifests and of the run result.

**Cost of the checks** (measured 2026-10-08, one workstation, local disk; diagnostic only):
ledger append 4.1 ms, rebuild of 5,000 records 0.02 s; a pack of 1,500 fetches / 56.8 MB:
scan 0.5 s, seal 1.0 s, fixity check 0.5 s; layer store 5 ms per write, 12 ms per verified read;
`diagnose` of the canary workspace 0.02 s; the legacy freeze manifest over 18.8 GB: 143 s
(previous run). None of these is a reason to switch a check off.

**Not covered:** power failure (data the system had not written out), directory durability, a
runtime workspace on a network share, any file system but the one tested.
- 2026-10-08 — evidence classes, chained primary evidence, rebuildable identity (CPD-0010;
  §18). Run report: [`docs/agent-runs/2026-10-08_evidence-table-integrity-closure.md`](../agent-runs/2026-10-08_evidence-table-integrity-closure.md).

## 18. Evidence classes (CPD-0010)

| Class | Stores | Protection |
|---|---|---|
| `PRIMARY_EVIDENCE` | fetch records and packs, preservation masters and manifests | SHA-256 of the content |
| | preservation ledger, request log, discovery inputs and events, candidate qualifications, admission labels | **chained**: each row names the SHA-256 of the line before it (`previous_row_sha256`) |
| `DERIVED_REBUILDABLE` | discovery candidates | checked against events and request log; missing rows completed |
| | identity: documents, observations, versions, relations | rebuilt from preserved packs, ledger, URL rules, extraction; compared |
| | extraction layers | write-once, verified on read |
| `CACHE/VIEW` | pack indexes, channel health, candidate lifecycle, fetch plan | none; computed when read |

**Chain.** A change, removal, insertion, duplication or reordering of an earlier row breaks the
chain at the row after it: `ChainBroken`, and `recovery.diagnose` says `DAMAGED`; nothing repairs
it. An incomplete last line is a torn tail (`NEEDS_REPAIR`), not a break.

**Heads.** Closing a run records, for the ledger and each chained table, the row count and the
hash of the last line (`evidence_heads` in the run result, `coprepan-acquisition-run-result/v2`).
`diagnose` checks them: this covers the newest row, and rows cut from the end. Rows written after
the last close are covered at the next one.

**Identity rebuild** (`identity_rebuild.verify`, `adopt`; `diagnose(…, registry=…)`):

| Status | `diagnose` class |
|---|---|
| `CORRECT` | `CLEAN` |
| `REBUILDABLE` (absent, subset, unreadable) | `INCOMPLETE_RESUMABLE` / `NEEDS_REPAIR` |
| `CONFLICTING` | `DAMAGED`; adoption needs an explicit decision |
| `SOURCE_EVIDENCE_DAMAGED` | `DAMAGED`; nothing is rebuilt |

`adopt` moves the existing `identity/` aside to `identity.replaced-<n>` and renames the rebuild
(`identity.rebuild-<id>`) into place. Both leftovers are named by `diagnose` and never read as data.

**Single changed bits** (measured 2026-10-08, 40 per file, `diagnose` afterwards; "not noticed"):

| File | Before CPD-0010 | After |
|---|---|---|
| request log, discovery inputs, events, candidates | 40 / 40 / 40 / 40 | 0 / 0 / 0 / 0 |
| qualifications; admission labels | 39; 40 | 0; 7 (all in the last row, written after the run closed) |
| identity documents / observations / versions / relations | 15 / 22 / 4–6 / 22 | 0 / 0 / 0 / 0 |

**Cost** (measured, diagnostic): chained append 1–7 ms (lock, sync, read-back); reading and
authenticating 5,000 rows / 3.1 MB 0.02 s; heads of all tables 0.08 s.

## 19. This workstation's roots, the interim primary and the planned move (CPD-0014)

State of 2026-10-08. Physical locations are machine configuration (`.env`) and are written here as a
record of the state, not as configuration.

| Role | Root | State |
|---|---|---|
| `REPOSITORY` | `C:\dev\panhispanic_media_corpora\coprepan` | the checkout |
| `RUNTIME` | `C:\dev\panhispanic_media_corpora\coprepan_workspace` | configured; no marker (the architecture has one for the preservation role only) |
| `SPOOL` | `C:\dev\panhispanic_media_corpora\coprepan_storage` | configured; **in the acquisition path since CPD-0015** (§20.2): a target that is down leaves verified copies of the pack and its index here, `PRESERVATION_PENDING`; 0 pending records on 2026-10-08 |
| `PRESERVATION` | `D:\projects\panhispanic_media_corpora\coprepan\preservation_interim` | **`INTERIM_PRIMARY_PRESERVATION`**, target id `coprepan-preservation-interim-d`, readiness `READY` (no capacity statement) |
| `BACKUP`, `DISTRIBUTION`, `EXCHANGE` | — | `NOT_CONFIGURED` |

`D:` is a local volume of 3.8 TB that also holds CO.RA.PAN's `projects\panhispanic_media_corpora\corapan`
(untouched). **While it is the primary, `BACKUP` is not configured: `D:` is not its own backup.**

**The move to the new university file system** (not yet available; nothing here qualifies it):

```text
current primary  D:\projects\panhispanic_media_corpora\coprepan\preservation_interim
target           <NEW_FS>\projects\panhispanic_media_corpora\coprepan     (no doubled "projects" if the mount is already that root)

inventory current primary
  -> verified copy                          every path, size and SHA-256 equal (the contract's tree digest)
  -> destination verification
  -> readiness of the new root              (preservation_target.check_readiness)
  -> crash and concurrency qualification    on that file system (scripts/qualify_storage_roots.py; pytest --basetemp there)
  -> switch COPREPAN_PRESERVATION_ROOT      one variable
  -> replay and read-back                   no network
  -> the new file system is the PRIMARY
then
  -> D:\projects\panhispanic_media_corpora\coprepan\backup   made from the new primary, verified independently
```

Why this is a copy and a switch and nothing else: no id depends on the root (fetch, document and
version ids come from content and URL keys; no stored record names a root; the target marker moves
with the data), so no WARC and no evidence is rewritten — `tests/test_storage_architecture.py`
exercises it on a synthetic pack. `preservation_interim` is never renamed and declared a backup.

**Qualification procedure for a real file system** (what was run on `D:`): the readiness check on
the real root; the whole persistence, crash, concurrency, integrity and pipeline test set with
`pytest --basetemp=<a new directory on that file system>` (real process kills and real concurrent
processes there, not in a system temporary directory); and `scripts/qualify_storage_roots.py
spool-failover` for the outage spool. The probe artefacts are removed by the harness itself.

## 20. The joint storage contract `crosscorpus-storage/v1` (CPD-0015)

In force in both repositories since 2026-10-08. Normative text:
[`contracts/crosscorpus-storage-v1/CONTRACT.md`](../../contracts/crosscorpus-storage-v1/CONTRACT.md) — a verbatim
copy of the bundle whose canonical home is CO.RA.PAN, pinned in `config/crosscorpus/contract_pins.json`
(`8d17fc214076b21e47774d228e016dfe36484b29ce0ecad693456c07f9018fb3`). This repository's implementation: `src/coprepan/storage_contract.py`; checks:
`tests/test_storage_contract.py` (suite `foundation_contract`); commands: `python scripts/storage_contract.py check`,
`status`, `compare-sister`.

### 20.1 Mapping

| Contract | Here |
|---|---|
| roles `REPO`, `RUNTIME`, `SPOOL`, `PRESERVATION`, `BACKUP`, `DISTRIBUTION`, `EXCHANGE` | `REPOSITORY`, then the same names (§5) |
| holdings `PRODUCTION`, `HISTORIC` | `PRODUCTION` only. No `HISTORIC` root is configured or present; the legacy press corpus is the read-only legacy tree bound by the freeze manifest, not a preservation holding |
| configuration states | the resolver's refusals: `StorageRootNotConfigured` → `NOT_CONFIGURED` (or `NOT_DECLARED`), `StorageRootUnusable` → `UNUSABLE`, `StorageRootUnreachable` → `UNREACHABLE`, `StorageRootReadOnly` → `READ_ONLY`; resolved → `AVAILABLE`. There is no `DEFAULTED` role here: an unset root is a refusal |
| separation codes | `storage_roots.separation_codes` / `validate_role_separation` |
| object states `PRESERVED`, `PENDING`, `REFUSED` | ledger `RAW_PRESERVED`; `PRESERVATION_PENDING`; a `ContentRefusal` |
| protection from cleanup | §7; nothing in the preservation step deletes; a spool copy is released only by a verified drain |
| backup states | `NOT_CONFIGURED` today |

### 20.2 The preservation step of the acquisition path

`core_pipeline.preserve_pack(workspace, pack_id, preservation_root=<callable>, spool_root=<callable>, spool_policy=…, now=…)`
seals the pack, marks its fetches `PRESERVATION_PENDING`, and only then asks for the root.

| Situation | Result | Where the bytes are |
|---|---|---|
| target available | `RAW_PRESERVED` after both masters were re-read — route `direct` | primary (and still the workspace) |
| target not configured, unreachable, read-only, or an I/O failure during promotion; spool usable | `PRESERVATION_PENDING` — route `spooled` | verified copies of pack and index in the spool (and the workspace) |
| the same; no spool, spool unreachable, or spool full | `PRESERVATION_PENDING` — route `workspace` | the sealed pack in the workspace |
| hash mismatch, identity conflict | raised; never spooled, never pending elsewhere | where they were |

`core_pipeline.drain_spooled_packs(workspace, spool_root=…, preservation_root=<callable>, now=…)` replays the spool:
promotion, re-read and verification on the target, **then** release of the spool copy; the ledger says `RAW_PRESERVED`
for a pack only when its pack and its index both verify on the target. Both functions are repeatable at every point
and delete nothing in the workspace. A pending record is `state/pending/<area>--<object_id>.json`.

Operating notes: a `spooled` or `workspace` result is not an error to clear — it is the state to keep until
the target is back; then run the drain (or the step again). Never remove a pending pack from the workspace or
the spool by hand: while it is pending it may be the only copy. `python scripts/storage_contract.py status`
shows the pending count and the oldest pending record.

### 20.3 Topology record (this workstation, 2026-10-08)

| Holding · role | Root | Existence · configuration | Role today · authority | Copies | Target role | Transition requires |
|---|---|---|---|---|---|---|
| PRODUCTION · `REPOSITORY` | `C:\dev\panhispanic_media_corpora\coprepan` | PRESENT · AVAILABLE | checkout · none | not applicable | UNCHANGED | — |
| PRODUCTION · `RUNTIME` | `C:\dev\panhispanic_media_corpora\coprepan_workspace` | PRESENT · AVAILABLE | RUNTIME · NONE | not applicable; pending objects in it are protected | UNCHANGED | — |
| PRODUCTION · `SPOOL` | `C:\dev\panhispanic_media_corpora\coprepan_storage` | PRESENT · AVAILABLE | SPOOL · NONE | 0 pending records | UNCHANGED | — |
| PRODUCTION · `PRESERVATION` | `D:\projects\panhispanic_media_corpora\coprepan\preservation_interim` | PRESENT · AVAILABLE | PRESERVATION · **`INTERIM_PRIMARY`** | **`SOLE_COPY`**; holds its target marker only, no corpus object | retained former primary after the move; never renamed into a backup | the institutional file system exists and is qualified; contract §11 |
| PRODUCTION · new primary | `<institutional file system>\projects\panhispanic_media_corpora\coprepan` | **PLANNED** · not configured, not created | NONE | — | PRESERVATION · PRIMARY | the root is provided; contract §11.2 steps 1–8 |
| PRODUCTION · `BACKUP` | `D:\projects\panhispanic_media_corpora\coprepan\backup` | **PLANNED** · NOT_CONFIGURED, not created | NONE | no copy | BACKUP (secondary of the new primary) | the new primary is in service; a copy produced from it and verified against it |
| PRODUCTION · `DISTRIBUTION`, `EXCHANGE` | — | NOT_CONFIGURED | NONE | — | — | separate decisions |
| HISTORIC · any role | — (the contract's namespace: `…\projects\panhispanic_media_corpora\historic\coprepan`) | **NOT PRESENT**, not configured, not planned by CPD-0015 | NONE | — | — | an operator decision that a historic holding exists |
| LEGACY · any role (added 2026-10-19, contract revision 2, CPD-0031) | — (the contract's namespace: `…\projects\panhispanic_media_corpora\legacy\coprepan`) | **NOT_PLANNED**: available under the contract, not configured, nothing created; the local `legacy\coprepan` tree keeps its D: secondary (2026-10-15) | NONE | — | — | an operator decision that CO.PRE.PAN archives its legacy trees (then PLANNED; contract §2.3 A1-A9, the BACKUP produced from that primary) — **superseded 2026-10-20 by CPD-0032: PRESENT, see §20.7** |

No root of CO.PRE.PAN lies in, contains or equals a root of CO.RA.PAN (joint check, 2026-10-08), and none is
below CO.RA.PAN's share.

### 20.4 Migration parameters

The procedure is contract §11 (and §19 above). For this repository: the inventory and the verification are
`python scripts/storage_contract.py migration-inventory --root <root> --out <file>` and
`migration-verify --inventory <file> --root <new root>` (read-only); the writer to stop or to reconcile after is
whatever holds the workspace writer lock (CPD-0009) — with the lock held by the migration, no acquisition can
promote; readiness is `preservation_target.check_readiness` on the new root; qualification is
`scripts/qualify_storage_roots.py` and `pytest --basetemp=<a directory on that file system>`; the cutover is
`COPREPAN_PRESERVATION_ROOT`; the replay is `drain_spooled_packs` and a read-back of every preserved pack. The
copy, the cutover and the later backup are operator-ordered acts in no tool here. **A result from `D:` (local
NTFS) is not a qualification of a network file system.**

### 20.5 NEW_FS: the new root, the identity check and the verified pre-copy (CPD-0030, 2026-10-14)

Dated addendum; the tables above are not rewritten. **No cutover:** the interim primary on `D:` stays the primary.

| Holding · role | Root | State |
|---|---|---|
| PRODUCTION · `PRESERVATION` (in force) | `D:\projects\panhispanic_media_corpora\coprepan\preservation_interim` | `INTERIM_PRIMARY`, unchanged, still `SOLE_COPY` |
| PRODUCTION · future primary | `\\dfs.hrz.uni-marburg.de\PROJEKTE\FB10\TACKE_FORSCHUNGSDATEN\projects\panhispanic_media_corpora\coprepan` | PRESENT · **not configured**; marker `coprepan-preservation-newfs`; **`PRE_COPY_NOT_PRIMARY`** |
| PRODUCTION · `BACKUP` | `D:\projects\panhispanic_media_corpora\coprepan\backup` | PLANNED (Phase D: produced from the new primary, verified against it) |

- **T2** (contract §6): `storage_roots.resolve_root("PRESERVATION")` compares the root's marker with `COPREPAN_PRESERVATION_TARGET_ID`
  (`.env`; an identity, not a path) and refuses `TARGET_IDENTITY_MISMATCH` for reading and writing; a CO.RA.PAN marker or a
  `BACKUP_ROOT.json` at the root is a mismatch in every case.
- **The copy step has a tool now** (amends §20.4): `python scripts/preservation_migration.py {init-target, plan, copy, verify, receipt,
  sweep-temp}`; journal, plan copies, run documents and the receipt under `<new root>/_migration/<id>/`.
- **Pre-copy of 2026-10-14:** baseline 8,816 objects / 395,018,230 B, tree SHA-256 `f4bb0c9c…a1a2c`; copied (first run interrupted at
  17:03 by a reset SMB session, resumed: 5,762 + 3,054); verified by an unbuffered re-read of every object (0 problems, 0 extra, 0
  temporary files); journal 8,816 rows, 0 torn, 0 duplicate; a second baseline of the interim primary after the copy has the same tree
  SHA-256 (the closing delta is empty -- no writer, acquisition disabled); `check_readiness` on the new root `READY` (fixity of 100
  objects against their manifests). Evidence: [`migration/2026-10-14_newfs-phase-b/`](migration/2026-10-14_newfs-phase-b/).
- **The share** (measured from this workstation over the VPN): writes ≈ 3.7–5.1 MiB/s, ≈ 260 ms per small file; a file rename never
  replaces an existing name; **a directory renamed right after its files were written fails intermittently (`PermissionError`, ~1 s)**.
  The PRESERVATION paths of this repository rename files only. **RUNTIME on the share is not qualified:** the layer store and the identity
  rebuild rename directories without a retry, and the crash and concurrency suites with every root on the share time out (child timeouts
  tuned for a local disk). The preservation-path suites (`test_storage_contract`, `test_preservation`, `test_preservation_migration`,
  `test_storage_roots`, `test_readiness`) with `--basetemp` on the share: 241 passed, 1 failed -- that one is the layer store's directory
  rename again (the test's workspace was on the share as well). RUNTIME stays on `C:`; the Phase-1 core gate and the process-kill tests "on the long-term target" are therefore
  still owed for a configuration with only PRESERVATION on the share.

**Cutover gates (Phase C):** the writer lock held; a closing baseline of the interim primary equal to the pre-copy's (tree SHA-256);
`.env`: `COPREPAN_PRESERVATION_ROOT`, `COPREPAN_PRESERVATION_TARGET_ID=coprepan-preservation-newfs`; `check_readiness` `READY`; the drain
and a read-back of every pack. Then Phase D: the BACKUP on `D:`.

### 20.6 Phase C: the institutional share is the primary (CPD-0030, 2026-10-18)

Dated addendum; §20.5 is not rewritten.

| Holding · role | Root | State |
|---|---|---|
| PRODUCTION · `PRESERVATION` (in force since 2026-10-18) | `\\dfs.hrz.uni-marburg.de\PROJEKTE\FB10\TACKE_FORSCHUNGSDATEN\projects\panhispanic_media_corpora\coprepan` | **PRIMARY**, identity `coprepan-preservation-newfs` (T2 enforced: `COPREPAN_PRESERVATION_TARGET_ID`), readiness `READY` |
| former primary | `D:\projects\panhispanic_media_corpora\coprepan\preservation_interim` | retained unchanged as a protected fallback; not configured, **not a backup** |
| PRODUCTION · `BACKUP` | `D:\projects\panhispanic_media_corpora\coprepan\backup` | PLANNED (Phase D) |

Gates, each with its evidence ([`migration/2026-10-18_newfs-phase-c/`](migration/2026-10-18_newfs-phase-c/)): **closing baseline** = a fresh
plan of the interim primary with every object re-hashed: 8,816 objects / 395,018,230 B, tree SHA-256 `f4bb0c9c…a1a2c` = the pre-copy's;
**copy pass** with the same migration id: 8,816 `SKIPPED_JOURNALLED`, 0 bytes; **unbuffered re-read of every object** on the new root
against the fresh plan: 0 problems, 0 extra, 0 temporary files (`verification_final.json`); **spool** empty (nothing to drain);
**writer lock** taken (free: no other writer), the interim tree re-planned under it: unchanged (`writer_lock_check.json`); **`.env`**:
`COPREPAN_PRESERVATION_ROOT` and `COPREPAN_PRESERVATION_TARGET_ID` set; **`check_readiness`** on the new root `READY` (fixity of 100
objects, no probe artefact left); `storage_contract.py status`: PRESERVATION `AVAILABLE`, separation `SEPARATED`. Test suite on the
integrated code: 1,597 passed, 14 skipped.

Not yet shown: a production write on the new root (`external_acquisition` stays `disabled`; the first armed canary or intake is the
production proof); the Phase-1 core gate and the process-kill tests with only PRESERVATION on the share (§20.5); the BACKUP (Phase D).
Rollback (no write has happened on the new root): restore the two `.env` lines (`COPREPAN_PRESERVATION_ROOT=D:\…\preservation_interim`,
`COPREPAN_PRESERVATION_TARGET_ID` unset); after a first write on the new root, its new objects are carried back first (CO.RA.PAN's
`newfs_cutover_v1.py rollback-*` procedure, D111).

### 20.7 The LEGACY holding is PRESENT (CPD-0032, 2026-10-20)

| Holding · role | Root | Existence · configuration | Role today · authority | Copies | Evidence |
|---|---|---|---|---|---|
| LEGACY · `PRESERVATION` | `\\dfs.hrz.uni-marburg.de\PROJEKTE\FB10\TACKE_FORSCHUNGSDATEN\projects\panhispanic_media_corpora\legacy\coprepan` | PRESENT · per process (`COPREPAN_LEGACY_ARCHIVE_ROOT`, `COPREPAN_LEGACY_ARCHIVE_TARGET_ID`; not in `.env`, no stage reads it) | PRESERVATION · PRIMARY of LEGACY; identity `coprepan-archive-newfs-legacy` (`IDENTITY_OK`) | one tree `coprepan`: 3,583 files, 17,635,313,888 B, `tree_sha256 b97105bd…`, manifest SHA-256 `c536fdd5…`; **PRESERVED** (unbuffered re-read, `archive_tree` no code) | legacy repository `docs/agent-runs/2026-10-20_legacy-freeze-and-archive.md` |
| LEGACY · `BACKUP` | `D:\projects\panhispanic_media_corpora\legacy\coprepan\preservation_backup` | PRESENT · per process (`COPREPAN_LEGACY_BACKUP_ROOT`) | BACKUP · SECONDARY; marker holding `LEGACY` | receipt 2026-10-20T16:04:51Z: produced from and verified against `coprepan-archive-newfs-legacy`, 3,584/3,584 objects re-read unbuffered, restore 40/40; read-back 45/45 incl. every country and the SQLite files with WAL/SHM | as above; `scripts/preservation_backup.py --holding LEGACY run` |

`shares_root_with: NONE`. Never a pipeline input (A6); not a DISTRIBUTION or EXCHANGE root (A8; the share's ACL: two explicit
principals). The 2026-10-15 secondary `coprepan\archive\protected_secondary\legacy_coprepan` is not this backup and stays
`KEEP_REQUIRED`; the local legacy tree on C: stays complete (no A7 release).

### 20.8 Phase D: the BACKUP of the PRESERVATION primary (CPD-0030, 2026-10-19)

Dated addendum, written by the consistency audit of 2026-10-22 from the evidence of 2026-10-19; §20.6 is not rewritten (its BACKUP
row "PLANNED (Phase D)" is the state of 2026-10-18).

| Holding · role | Root | State |
|---|---|---|
| PRODUCTION · `PRESERVATION` | the institutional share (§20.6) | PRIMARY; copies `VERIFIED_SECONDARY_EXISTS` (the BACKUP below) |
| PRODUCTION · `BACKUP` | `D:\projects\panhispanic_media_corpora\coprepan\backup` | PRESENT · AVAILABLE; `BACKUP_VERIFIED` — produced from `coprepan-preservation-newfs` and verified against it; "different volume; further independence not determined" (contract B3) |
| former primary | `D:\projects\panhispanic_media_corpora\coprepan\preservation_interim` | unchanged; protected fallback; not configured; **not a backup** |

Evidence ([`migration/2026-10-19_newfs-phase-d/`](migration/2026-10-19_newfs-phase-d/), `backup_status_after_first_run.json`): receipt
2026-10-19T01:14:57Z, 8,816 objects / 395,018,230 B, tree SHA-256 `f4bb0c9c…a284da0e` (= Phase C); unbuffered verification 0 problems;
restore test 25/25 (`docs/STATUS.md`, update of 2026-10-19). The daily task `COPREPAN_PreservationBackup` (05:45) runs the same tool; its
later receipts are runtime evidence and are not versioned. **The status today:** PRESERVATION on the share (since 2026-10-18), BACKUP on
`D:` (since 2026-10-19), LEGACY PRESENT (§20.7), HISTORIC not present; the statements of the header, §5, §11, §15 and §20.1 that say
otherwise are dated by their place and are superseded by §20.5–§20.8.

### 20.9 The backup task's time (note of 2026-11-14)

`COPREPAN_PreservationBackup` is registered with the start boundary `2026-10-19T04:45:00+01:00`: 05:45 local during summer time (the
time §20.8 names), **04:45 local since 2026-10-25**. It was installed by CO.RA.PAN's `scripts/install_holding_backup_tasks.ps1` (read in
CO.RA.PAN on 2026-11-14). Its command line is `scripts/preservation_backup.py run --evidence-dir <RUNTIME>\work\preservation_backup_runs`;
since CPD-0033 the same command runs the incremental backup (§21.5).

**Since 2026-11-14 (CPD-0035)** the task's only trigger is weekly, Monday–Friday, start boundary `2026-11-16T08:00:00` **without a
zone offset**: the scheduler keeps it at 08:00 on the local wall clock in summer and winter (the old boundary carried `+01:00`, which
pins one UTC instant — hence 05:45 in summer). Changed by the commissioned agent with `Set-ScheduledTask` (trigger only; the action,
account, `IgnoreNew`, `PT6H` and `StartWhenAvailable` unchanged; CO.RA.PAN's installer script untouched); `preservation_backup.py
schedule` reports a drift from the calendar. The task runs only while the account is logged on (logon type `Interactive`); a weekday
slot missed while logged off is started on logon (`StartWhenAvailable`) and, if that is a weekend, ends `SCHEDULED_PAUSE`.

## 21. Shared resources: CO.RA.PAN has priority (CPD-0033, 2026-11-14)

**What is shared** (read 2026-11-14): the institutional share (one DFS server and namespace; in practice one Windows account, so a
refused logon or a back-off affects both projects); the external USB SSD `D:` (both projects' BACKUP copies and much of CO.RA.PAN's
working storage); the `C:` umbrella (workspaces and spools; CO.RA.PAN stops its own production below 20 GiB free on `C:` and on its `D:`
volume, warns below 50 GiB). Different drive letters are no evidence of physical separation: `C:` and `D:` are different devices; every
NEW_FS root of both corpora is one server.

### 21.1 The resource policy

`config/resource_policy.json` (`coprepan-resource-policy/v1`, version `2026-11-14.1`, pinned by the acquisition baseline): backup and
fixity limits, free-space floors (60 GiB per role volume), the bounds of pending preservation in an intake, the share back-off, the quiet
windows. Every value is a scenario assumption whose basis the file names; it is changed by a new version, never by a run.

### 21.2 Who touches the share, and when

| Path | Share contact | Bounded by |
|---|---|---|
| promotion of a new pack (`preserve_pack`) | one resolution (probe, marker, write probe), the landing and the unbuffered re-read of pack and index (P2), **one listing per area** and the manifests not yet in the local index | the share gate (no contact while it backs off); the intake's own budgets |
| derivation right after a promotion | none (the workspace copy that hashes to the masters just verified; manifests from the local index) | — |
| every other derived read, replay, drain, the intake's own read-back | the masters re-hashed on the root, as always | the reader's scope (one pack, one intake) |
| an intake's finalizer | the masters of its own packs, of packs that new ledger rows name, of packs preserved since the last closing check, and any that failed or could not be read before (CPD-0077) | those packs |
| the scheduled backup (`INCREMENTAL`) | one listing of the primary; the new objects (two reads each); a fixity slice of ≤ 300 objects / 256 MiB, unbuffered | 1 worker, 2 MiB/s, 90 min, the quiet windows, the gate, `PAUSE_IO`, the sibling advisory, the BACKUP floor, one run per root (lock) |
| `run --full`, `scripts/preservation_audit.py` | every object (the operator's explicit order) | the same windows, gate and pause, unless `--ignore-windows` |
| `scripts/storage_contract.py status` | one resolution of each role, none of PRESERVATION while the gate is closed | — |

**No regular cycle lists, hashes or reads the whole primary.**

### 21.3 When stored hash evidence is reused, and when a full re-read is required

| Situation | Evidence reused? | What is read |
|---|---|---|
| promotion: is this object's identity already bound? | no | the object's own manifest on the root, always |
| promotion: are these bytes already held under another identity? | the local copies of the manifests (digest per object id; a bound manifest never changes its digest) after one listing | the manifests not yet copied |
| `RAW_PRESERVED` | **never** | the landed bytes on the primary, past the cache (P2) |
| derivation in the step that preserved the pack | the verification of that step, seconds old | the workspace copy, hashed against the manifests' digests; a copy that does not hash is never used |
| any later read of a preserved pack | no | both masters re-hashed on the root |
| backup, object unchanged (same target identity, same size and `mtime_ns`, journal row of an unbuffered verification, backup file of that size) | yes | nothing — except the fixity slice |
| backup, timestamp changed | no | re-hashed: equal → `RESTAMPED`; different → `SOURCE_CHANGED_SINCE_BACKUP`, never overwritten |
| backup, new object / copy missing on the backup | no | hashed on the primary, copied, re-read unbuffered |
| backup, another primary identity, no verified receipt, a torn journal row | no | a `FULL` run (automatic when there is no verified receipt of this primary) |
| fixity | **never**: a stored digest never stands in for the re-read | a slice per run on both roots, oldest first; status warns when the oldest verification is older than 90 days |
| after an incident, before a release | no | `run --full`, `scripts/preservation_audit.py` |

### 21.4 Yielding and pausing

- **Share gate** (`<RUNTIME>/state/share_gate.json`): after a failed contact, no contact for 5, 10, 20, 40, 60, 60 … minutes, across
  restarts. A closed gate is an unreachable root (I2), and the pipeline keeps the pack pending (P5).
- **Sibling advisory** (`COPREPAN_SIBLING_PRESERVATION_STATE` in `.env`, CO.RA.PAN's `preservation_mode_state.json`): **caution only**.
  Fresh and degraded → the gate is closed until CO.RA.PAN's own next probe; fresh and slow, or `RECOVERING` (CO.RA.PAN catching up
  after an outage) → maintenance waits. No, stale, unreadable or
  normal information permits nothing.
- **`<RUNTIME>/state/PAUSE_IO`**: an intake asks nothing more and a backup or audit does not start, or stops at its next object; its text is
  shown in the status; removing it resumes. Use it for a CO.RA.PAN release night or a migration.
- **Floors**: under 60 GiB free on the RUNTIME volume an intake asks nothing; on the BACKUP volume no backup runs.
- **Bounded pending** (intake `/2`): through an outage an intake goes on while ≤ 5,000 packs / 5 GiB are pending and the oldest is ≤ 72 h
  old; beyond, it pauses (`held_because`). The pending packs are complete and verified in the workspace (and the spool when it has room).
- **Test runs** on this workstation put their temporary directories on `C:` (`python -m pytest --basetemp <a directory on C:> tests`),
  not on `D:`: on 2026-11-14 a full run with its temporary directories on `D:` stalled for ten minutes while CO.RA.PAN's production worked
  on that device — and added load to the device that carries both projects' backups.
- **The calendar** (CPD-0035): automatic maintenance (backup, fixity, restore, audit, `seed-cache`) only Monday–Friday, Europe/Berlin
  wall clock, scheduled start 08:00 — after CO.RA.PAN's night window (its reconcile runs, continued or overdue, in any night 01:30–07:30;
  the quiet window is now every night 01:15–07:45). Saturday and Sunday: `SCHEDULED_PAUSE`, whatever started the process.
  `--ignore-windows` overrides the calendar and the windows only. The calendar counts slots from its `effective_from` (2026-11-14,
  policy `2026-11-14.3`): no slot before it existed is a missed slot.
- **Four kinds of I/O** (CPD-0035): local fetching and spooling — the pending bounds and the RUNTIME floor; a **new transfer** to the
  share — also held (no contact) while CO.RA.PAN is degraded, slow or recovering, and while `PAUSE_IO` exists; maintenance — all of
  that and the calendar and windows. The backlog is preserved oldest first, at most 200 packs an hour (in the intake's state file), also
  after the deadline (`intake.drain`) before the finalizer; a promotion reads at most 200 new manifests and otherwise defers; the cache
  is warmed at most 1,200 reads an hour or seeded from the verified backup (`preservation_backup.py seed-cache`, local reads only).

### 21.5 The backup (amends §20.8)

`scripts/preservation_backup.py run` is `INCREMENTAL` (CPD-0033 decision 6; mechanics in `src/coprepan/primary_backup.py`): one
enumeration of each root; evidence reused only as §21.3 says; new objects copied with the qualified `migrate_one`; a fixity slice;
a rotating restore of 10 objects; the receipt names its mode, basis, slice and the last full run, and its `tree_sha256` is the full
inventory's (an unchanged primary must give the previous digest). Outcomes (CPD-0035; before: `DEFERRED` and `NOT_VERIFIED`):
`BACKUP_VERIFIED` · `SCHEDULED_PAUSE` (not a calendar day) · `DEFERRED_RESOURCE_PRIORITY` (window, CO.RA.PAN slow or recovering, pause,
floor, another run) · `DEFERRED_SHARE_UNAVAILABLE` (refused, degraded, gate) · `STOPPED` (time budget; resumable) — exit 0 — and
`NEEDS_FULL_AUTHORIZATION` (no verified receipt, a journal that covers less than the receipt, more changed timestamps than one fixity
slice: nothing of the primary read beyond its listing) · `FAILED` (a problem) — exit 1. The last attempt and the last 20 outcomes are
in `_backup/last_run.json`; the health counts missed weekday slots (`WARNING` from 2, `FAILURE` from 5 or above 336 h). `run --full`
is the Phase-D run of §20.8, only on an explicit order; a scheduled run never becomes one. The task `COPREPAN_PreservationBackup`
runs Monday–Friday 08:00 since 2026-11-14 (before: daily 04:45); `preservation_backup.py schedule` compares it with the calendar.

Measured on 2026-11-14 (isolated benchmark, local NTFS, a synthetic tree of 8,816 objects of 1 KiB): a repeated `FULL` run read 8,817
files of the primary, an `INCREMENTAL` run of the unchanged tree 300 (its fixity slice) and, with 10 new objects, 320. The times on local
disk (14.2 s and 1.2 s) say nothing about the share. **Projection, not a measurement:** at the measured 78 min for 8,816 objects over the
share (0.53 s per object), the regular run's reads cost about 3 minutes instead of 78, independent of the corpus's size.

## 22. Storage decoupling: the spool on D:, a slow-but-usable share (CPD-0051, 2026-12-04)

**Why.** From 2026-11-16 to 2026-12-04 every weekday backup was `DEFERRED_RESOURCE_PRIORITY` and no pending pack was promoted,
because CO.RA.PAN's advisory said `SHARE_SLOW` all along.

- **CO.RA.PAN's rule is relative** (`corapan_playground/storage/preservation_mode.py:320`, read only): a probe counts as slow above
  max(3 × its best probe, best + 0.5 s), twice in a row. With a best of 0.375 s the threshold is 1.125 s; its probes of the day were
  0.4–1.5 s.
- **In CO.RA.PAN's own reading** the flag only routes its verdict reads to its replica (mode `NORMAL`, decision `CONTINUE`). Since
  2026-11-30 it goes on writing to the share under the flag.
- **CO.PRE.PAN read it as "hold all maintenance"** (§21.4) and so never caught up: 190 packs were left in one copy on `C:`.

**What changes (CO.PRE.PAN only; the joint storage contract is unchanged).**

- **Resource policy `2026-12-04.1`, section `slow_share`.**
  - A `SHARE_SLOW` observation is *slow but usable* when all of these hold: CO.RA.PAN is in `NORMAL` with decision `CONTINUE`; the
    share is reachable; the probe is at most 5 s.
  - Under a slow-but-usable share, maintenance and new preservation transfers run **throttled**: 20 packs a step, backup runs of at
    most 30 minutes, and the hold re-checked between objects.
  - These hold exactly as before: degraded, recovering, stale, a slower or unmeasured probe, `PAUSE_IO`, the calendar and the quiet
    windows.
  - Three deferred backup attempts in a row are an escalation (`scripts/storage_spool.py status`).
- **`SPOOL` on `D:`** (`D:\projects\panhispanic_media_corpora\coprepan\spool`, set in machine configuration `COPREPAN_SPOOL_ROOT`).
  - It is a bounded write-ahead buffer on another physical device than the workspace (C: NVMe, D: USB).
  - A pending pack gets a verified copy there **without contacting the primary** (`core_pipeline.spool_pending_pack`).
  - `drain_spooled_packs(limit=…)` promotes it in throttled steps, verifies it on the primary, and only then releases the spool copy
    (contract P5–P8).
  - The spool is neither a backup nor preservation (P3).
  - Its directory is a sibling of `backup`, never inside it (S1, S2); both count against D:'s free-space floor.
- **Lifecycle, kept apart:**
  - workspace copy (`RUNTIME`): kept;
  - spool copy (`SPOOL`): released only after verification on the primary;
  - master (`PRESERVATION`): the authority;
  - backup copy (`BACKUP`): produced from the primary and verified.

  A file on `D:` alone is never a second copy of the primary. The spool copy is the second copy of a *pending* object; the backup copy
  is the second copy of a *preserved* one.

### 22.1 Topology record (2026-12-04; supersedes the `SPOOL` row of §20.3)

| Holding · role | Root | Existence · configuration | Role today · authority | Copies | Target role | Transition requires |
|---|---|---|---|---|---|---|
| PRODUCTION · `SPOOL` | `D:\projects\panhispanic_media_corpora\coprepan\spool` | PRESENT · AVAILABLE | SPOOL · NONE | the workspace's pending packs, verified | UNCHANGED | — |
| PRODUCTION · former `SPOOL` | `C:\dev\panhispanic_media_corpora\coprepan_storage` | PRESENT, empty at the move (0 records) | NONE | — | — | retired by the move; nothing was in it |

## 23. Local-first operation against share outages (CPD-0068, 2026-12-20)

The share stays the only preservation target; what changes is what CO.PRE.PAN does while it is away. Decision, rules and limits:
[CPD-0068](../decisions/CPD-0068_local-first-operation-against-share-outages.md); policy: `config/resource_policy.json` → `local_first`
(`2026-12-20.1`); code: `src/coprepan/local_first.py` (copy states), `intake.pending_refusal`/`pending_risk`/`release_preserved_spool`,
`preservation_worker.spool_held`/`spool_release`, `intake_adaptive.publish_local_units`, `scientific_processing.current_raw_basis`.

- **Two local copies on two devices.** RUNTIME (`C:`, internal NVMe, disk 0) holds the sealed pack; SPOOL (`D:`, external USB SSD,
  disk 1) holds the verified copy written while the share is held (measured 2026-12-20 with `Get-Disk`/`Get-PhysicalDisk`). The code
  checks that the two roots are different volumes (fail-closed); it cannot see devices. BACKUP is on the spool's device.
- **Bounds.** Single-copy pending packs: `pending` unchanged (5,000 / 5 GiB / 72 h). Dual-copy packs: 15,000 / 16 GiB / 336 h (a risk
  signal from 72 h), the SPOOL floor of 60 GiB, spool ceiling 32 GiB for every writer. Sizing basis (measured 2026-12-20): largest
  day 1,391 packs / 0.90 GB; in8 about 53 KB of packs per request; at 20,000 requests per 24 h about 1.1 GB a day (estimate).
- **Catch-up.** The worker releases a spool copy only after its pack's receipt and a verified master on the share; the controller's
  drain does the same for packs preserved without a receipt. Both run through `outage_spool.drain`, idempotent across crashes.
- **What never moves without the share:** `RAW_PRESERVED`, regular units, the finalizer's verification, release, export, the
  cross-corpus dataset, deletion approvals, the backup.

## 24. The state that exists only on the workstation (CPD-0078, 2026-12-27)

The preservation roots hold sealed packs, manifests and releases; the CSD store has its own copies. Everything else in the RUNTIME workspace (scientific layers, record tables, evidence, working folders) is taken by `scripts/state_backup.py run` (daily task `COPREPAN_StateBackup`): compressed content-addressed segments and one manifest per run in `<parent of BACKUP root>\state_backup` on the second disk, and the same files in `<PRESERVATION root>\state_backup` on the share when a CSD copy may go there. It is a copy for recovery, not a preservation holding: it does not count as a master, and the preservation backup leaves it out. Format, classes and limits: [CPD-0078](../decisions/CPD-0078_backup-of-the-workstation-only-state.md).

**Losses (night audit 2026-12-30).** A run compares what the source holds with what it held at the run before. A vanished file outside the areas that normal operation empties, or a shorter `.jsonl` table, is recorded as an **open loss** (`losses.json` of the target): the run and every later run exit 1 and `status` counts it until the file is back at least at its former size, or a person accepts it with `scripts/state_backup.py acknowledge --target <target> [--path <file>] --reason "..."`. The earlier manifests restore the file (`restore --manifest <run before the loss>`). Not noticed: a file rewritten in place at the same or a greater length; `verify` reads the stored chunks, not the source. The daily CSD backup has its own check, expected against present (`STATES_MISSING`). **Second copy (30.12.):** segments, indexes and manifests are written once; a file the second copy holds in another size is a conflict (exit 1, named) and is never overwritten, because the first copy may be the damaged one.

## 25. The CSD copies: one lasting copy per medium (CPD-0089, 2026-12-30)

**The rule and its reasons:** [CPD-0089](../decisions/CPD-0089_one-lasting-copy-per-medium-and-one-state-a-day.md). A task follows it from its switch; whether it has happened says [`docs/STATUS.md`](../STATUS.md).

| Place | What it is |
|---|---|
| `<csd_backup>/lasting/store` (D:), `<PRESERVATION>/csd/lasting/store` (share) | a complete store holding every state; each file once |
| `LASTING_COPY.json` | says that it is the lasting copy, and of which medium |
| `FILE_FIXITY.jsonl` | what the bytes of each file were found to be here, and when they were last read |
| `BACKUP_VERIFIED.json` / `PRESERVE_VERIFIED.json` | the verification record of that medium |
| `set_aside/` | damaged files a repair replaced; for a person |

`csd_press.py backup --lasting` and `preserve --lasting` add what is not held. Good outcomes: `SUPPLEMENTED`, `UNCHANGED`; on the share `PRESERVED`, `ALREADY_PRESERVED`. An unchanged
run writes no payload. Exit 1: damage, a loss at the source or a refused object, always with the paths; exit 3: held or out of time, the next
run carries on.

**Restore.** `csd_press.py copy-store` from `lasting/store` into an empty place, then `verify` for each state to be read. Every state can be read directly.

**Measure.** Bytes written by a run against the bytes of new files: both are in `backup_log.jsonl`. They must agree; there is no fixed size limit.

**One working state a day.** `cycle --state-after 21:00`; the status file says what waits (`waiting`). Before a release run the cycle without it.

## 25a. The dated copies until the switch, and the working states (CPD-0079, 2026-12-27; retention CPD-0087, 2026-12-30)

**Status:** no further dated copy is made once the lasting copy is verified (CPD-0089); no dated copy is removed (CPD-0083). The incremental
verification runs in production since 2026-12-27 and works on the lasting copy too. The retention
below is implemented and tested on synthetic stores, **suspended on 2026-12-30 and never active** (the backup is to become
incremental). Records:
[CPD-0079](../decisions/CPD-0079_csd-backup-incremental-verification-and-state-plan-dependencies.md),
[CPD-0087](../decisions/CPD-0087_csd-backup-retention-daily-and-weekly.md).

Without `--lasting`, `csd_press.py backup` makes a full copy of the CSD store into `csd_backup/<date>/store` (`csd/backup.py`). Retention
(`csd/backup_retention.py`, never active): 14 daily and 8 weekly verified copies, plus every copy that still holds or supports something the
others do not; dry run `csd_press.py backup-retention`. A run that finds a state or a file of an earlier copy missing
(`STATES_MISSING`, `FILES_MISSING`) removes nothing. Its `BACKUP_VERIFIED.json` says, per copy:

| Key | Meaning |
|---|---|
| `verified` | states verified on this copy; each has its seal here |
| `carried` | unchanged states resting on a full verification of an earlier copy, at most 30 days old; no seal here; a reader refuses them until `verify` |
| `not_verified` | neither, with the reason |
| `verification_complete` | true only when `not_verified` is empty |
| `oldest_verification_utc` | the oldest full verification any claim rests on |

Order of a run: release, base and head states; new; changed; left out by the run before; past the age; a slice of the oldest current
states. An incomplete copy is continued by a second run on the same day (`RESUMED`); the next day's copy takes up what was left.
A failure withdraws the record (`BACKUP_VERIFY_FAILED.json`) and logs `state_failed`.

Restoring from a dated copy: copy the store, then `csd_press.py verify` for each state that is to be read; carried states have no seal.

**Working states.** `csd_press.py lifecycle` (weekly, read-only) keeps releases and every state they name, chain starts, restatements
with the state they restate, pins (`STATE_PINS.jsonl`), the work index's head and begun intake, and the newest 8. It refuses
(exit 3, no list) when a release record cannot be established. Retiring a state stays a recorded operator decision
(`retention-plan` / `retention-execute` / `retention-restore`, a move into an archive); nothing is deleted.
