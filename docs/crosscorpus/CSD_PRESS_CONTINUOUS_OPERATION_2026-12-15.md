# CSD press: continuous operation, lifecycle, verification and native-layer retention (Phase III)

**Status: IMPLEMENTED ON A BRANCH and PROPOSAL.** The code named here is on branch `arch/crosscorpus-dataset`, not on `main`.
Nothing is active: no scheduled task, no productive store, no release. Every rule marked PROPOSAL is a proposal to the
operator, not a decision. Measurements are in the run report
`docs/agent-runs/2026-12-15_coprepan-csd-phase3-scalable-operation.md`.

This document extends `CSD_PRESS_IMPLEMENTATION_AND_INTERFACES.md` (Phase II) and
`CSD_STORAGE_P1_P5_AND_NATIVE_LAYER_RETENTION_2026-12-14.md`. Where they differ, this document states the Phase III status.

## 1. Incremental intake (`press_incremental.py`, `work_index.py`)

### 1.1 What replaced the full scans

| Phase II step (corpus-proportional) | Phase III replacement | Remaining full read |
|---|---|---|
| parse the whole processing ledger every run | a persistent **ledger cursor** (byte offset, line count) in the work index; only complete lines after the cursor are read | none on the normal path |
| recompute `last_state` per fetch over all rows | table `fstate`, updated from the new rows only | none |
| scan every sealed pack index for candidates | table `loc` (fetch → pack, record), filled once from the legacy cache and the bound unit indices; new packs are read once | none |
| rebuild the text-reuse pickle | persistent reuse tables `rdoc`, `rpost`, `rpair` in the work index; only subjects are restated | none |
| re-derive the whole binding | the head binding is carried; only touched documents, relations and groups are restated | the freeze writes the full binding of the new state (O(members), see 1.5) |
| read every catalogue of the store | table `cat` and `seg` (catalogue cache); new segments are added after each intake | the store's segment headers are listed once per run (O(segments)) |

A **full reconciliation** stays available as a control: `csd_press.py reconcile` checks every ledger block against the cursor
and compares the stored head binding with the store. It is not part of the intake.

### 1.2 The cursor and the verifiable prefix

- The work index stores the SHA-256 of every complete 1 MiB block of the ledger prefix it has read, the tail digest
  (the bytes after the last full block) and the prefix length.
- Before each intake, `verify_prefix` checks: the prefix ends with a newline; the tail digest; the last full block; one
  further block chosen by rotation (`checks mod n_blocks`). After `n_blocks` intakes, every block has been checked once.
- `--full-check` checks every block. Any mismatch raises `LedgerChanged`: the processed range changed, and the run stops.
  A changed processed range is never repaired silently. It needs a rebuild of the work index from the ledger (the store
  is not touched; its states stay as they are).
- An incomplete last line (a writer is still appending) is left for the next run.

### 1.3 Atomic coupling of intake success and cursor progress

Order of one run:

1. take the store's writer lock;
2. recover: a `BEGUN` journal entry whose state exists in the store is **adopted** only if the state recomputed now has the
   same manifest digest; a `BEGUN` entry without a state is marked `ABANDONED` (its staging segments stay; they are content
   addressed and are reused or later retired);
3. check that the stored head equals the store's latest state (manifest digest) and that the scope versions are unchanged;
4. read the new ledger rows; write `BEGUN` in the journal;
5. in one SQLite transaction: update rows, candidates, membership, reuse, groups; write parts through the intake;
6. freeze the new state (the freeze is the commit point of the store);
7. in the same SQLite transaction: advance the cursor, write the head binding difference, `COMMITTED`; commit.

A crash before 6 leaves the cursor where it was: the rows are read again and the parts already written are found by part id
(duplicate-safe). A crash between 6 and 7 is the adoption case of step 2. Both cases occurred in this run (report,
section 5): a real termination of the process during an intake (journal `ABANDONED`, then redone) and an injected failure
after the freeze (journal `ADOPTED`, binding equal to the uninterrupted run). A hard termination leaves the store's writer
lock behind; the injected failure, an exception, releases it.

### 1.4 Late corrections and new decisions

- **Rule: a state's membership depends only on the ledger prefix, never on the order of intakes.** When a fetch of a work
  already read gets a new ledger row, or its hold changes, the whole work is decided again: every read version of the work
  becomes a candidate again, and the sequential version rule picks the member as a build from scratch would. A version that
  is no longer annotated or is held is not a candidate, so an older version may take its place. A refusal is re-examined on
  a new row. Parts and reuse entries are found again by identity; nothing is rewritten. Counted as `works_redecided`.
- Phase II's builder did not do this: it never re-read a fetch it had read, so a later non-annotated state of a member left
  it in the membership. On the pinned ledger the case does not occur (Phase II's chained state at 42,996 lines equals its
  from-scratch build); a SYNTHETIC late decision showed it, and the Phase III builder now equals the from-scratch build
  (report, section 5).
- The relations of a member that leaves are restated for its partners.
- A changed holds register (digest change) re-evaluates `held` for every DONE fetch (a register-proportional step, not a
  ledger read). A changed outlet registry restates the `outlets` groups.
- A new withdrawal in the store removes the member, refuses it as a candidate and recomputes the references (section 3).
- Decisions and exclusions are restated per affected run only.

### 1.5 Remaining corpus-proportional costs (named, not hidden)

1. **Freeze binding:** the manifest of a state lists every bound part. Writing it is O(parts of the state). This is the
   contract's state model (a state is a full binding), not an implementation choice.
2. **Store segment listing:** `sync_catalogue` lists the segment directory once per run, O(segments).
3. **Bootstrap:** the first run of a new work index reads the whole ledger and the legacy cache once.
4. **Holds or registry change:** O(DONE fetches) or O(outlets), only on a change.
5. **Reconcile and full verify:** corpus-proportional by design; controls, not intake steps.

### 1.6 Exact equivalence

The incremental builder must produce states whose binding equals the Phase II builder's states for the same ledger prefix
(`compare_states.py`: order, clusters, binding, groups). The results per replay state are in the report.

## 2. Text-reuse index (`text-reuse/2`)

- The pickle is replaced by three tables in the SQLite work index: `rdoc` (per document: version id, outlet, order key,
  shingle count, canonical digest, word counts, shingle values), `rpost` (shingle value → document), `rpair` (pair →
  common shingles).
- `reuse_relations(subjects, members)` builds the relation rows with the unchanged `text_reuse._relation_2`; the semantics
  are the pickle builder's by construction, and the equivalence tests compare them.
- Removal (withdrawal, superseded version, exclusion) deletes the document's postings and pairs; partners become subjects.
- The index is part of the work index: it is committed with the cursor in one transaction, it is rebuildable from the ledger
  and the store, and it is identified by `work_index` in the state's provenance (schema, cursor, prefix digest).
- No separate database server or service is needed: SQLite is in the standard library and embedded.

## 3. Intake, bindings, compaction

- **Superseded within one intake:** candidates of a work with more than one version in the intake are deferred and taken in
  version order; a version superseded inside the intake is never written (counted as `superseded_in_intake`).
- **PARTIAL bindings:** the intake writes one part per (document, table, layer); a binding row points at one part. The size
  of a binding grows with the number of parts, not with rows. Compaction reduces the number of segments, not the binding
  rows. No new binding representation was introduced.
- **Compaction on demand:** `csd_press.py compaction-due` measures per (table, layer) the staging segment count, bytes, the
  oldest staging age and the partial rows, against a policy (PROPOSAL: 64 segments, 512 MiB, 168 h, 50,000 rows). It reports
  and compacts nothing. Compaction itself is the Phase II `compaction.py`: part ids are kept, old segments go to `retired/`
  only when every part lives on elsewhere, so no last protected copy is ever removed.

## 4. Lifecycle rule (PROPOSAL)

| Object | Kept | May be moved aside | Never removed by a tool |
|---|---|---|---|
| work index (SQLite) | while the store is written | yes, it is regenerable (P1: its owner) | – |
| staging segments | until compacted and no state binds them | to `retired/` after compaction, by decision | a segment bound by a frozen or preserved state |
| working states (development) | the last N (PROPOSAL N = 8) and every state named by a freeze | older manifests stay; their segments follow the row above | a state named by a release freeze |
| release freezes | for good | no | yes |
| registers (`REGISTRY`, `INTAKES`, `EVIDENCE`, journal) | for good, append-only | no | yes |
| verification seals | the newest per (state, copy) | failed seals are renamed `.withdrawn-N`, never deleted | yes |

Nothing protected is removed by any code on this branch. A deletion always needs a second recorded decision.

## 5. Verification and storage P1–P5 (Phase III status)

| Rule | Phase II | Phase III |
|---|---|---|
| P1 ownership before cleanup | met by construction | unchanged. Closure: an orphaned writer lock is taken over only if its owner provably no longer exists (`lock_recovery`, section 9.2). The old lock is kept as evidence; nothing is deleted |
| P2 compact packs | open | open; not a CSD subject; no further compaction of native JSON artefacts in this run |
| P3 identities | met | met; the work index stores identities, never new ones |
| P4 evidence per copy | done in the CSD | done; plus a **seal** per (state, copy); plus a **physical binding** of `COPY_ID` (5.2) |
| P5 one read | gap in `verify` | **closed in `verify`**: one read per object serves fixity and content (objects up to 1 GiB; larger ones are read twice and counted). **Closure: closed in the archive package** (section 9.5) |

### 5.1 The reader gate

Phase II showed that the reader opened 3 kinds of object or catalogue damage that only `verify` found. Phase III closes this:

- A successful `verify` with content checks writes a **seal** `<copy-state>/seals/<state>.json`: outcome, manifest digest,
  size and mtime of every bound object, header digest and stat of every catalogue, time.
- `views.connect(..., verification="require")` (the default) checks that `COPY_ID` belongs to this physical copy (5.2) and
  the seal: present, not older than 7 days (PROPOSAL),
  same manifest, every object and catalogue unchanged in size and mtime. It does not hash: a query never re-verifies.
- A failed `verify` withdraws the seal (renamed `.withdrawn-N.json`) and appends `seal_withdrawn` to the evidence.
- `verification="unverified"` is the explicit opt-in for development. The view `csd_access` records which mode opened it.
- **Consequence for consumers:** Studies and every script reading a working state must either verify first or pass
  `verification="unverified"`.

### 5.2 Validity per physical copy: backup, restore, duplicate

Phase II left one rule to people: "whoever copies a store gives the copy a new id". A byte copy (backup, restore, duplicated
directory, mtimes kept) carried `COPY_ID`, `EVIDENCE.jsonl` and the seals, and the gated reader opened the copy as `VERIFIED`
although nothing had been verified on it (measured on the real final state, before the fix).

Now `COPY_ID.binding.json` records the identity of the file that holds the id: volume serial and file index, or the resolved
path where a file system gives no index.
- A byte copy has a new file index. The reader refuses it ("carried over from another physical copy").
- `verify` on the copy first sets the inherited id aside (`COPY_ID.inherited-<id>`, nothing deleted), gives the copy its own
  id, then re-hashes every object. Fixity evidence of the original never counts. Content evidence, a statement about bytes
  named by their hash, stands where fixity has just been shown on this copy.
- A move on the same volume keeps the file index and stays the same copy.
- A store from before the binding is refused until one `verify` binds it. A copy made **before** that first binding cannot be
  told from the original; bind every store once before it is copied.
- Archive packages never carry the binding or the seals (`data/` is checked for them).

## 6. Withdrawal and references (revision 4 candidate)

Each table column that refers to another document declares a reference rule in advance: `recompute` (the row is rebuilt
without the withdrawn document), `null` (the reference is set to null) or `remove_row`. The press declares:
`relations.reuse.target_document_id` → recompute; `exclusions.exclusion.document_version_id` → null;
`exclusions.exclusion.detail.newer` → null. `withdrawal.reference_findings` checks a state and returns every remaining
reference to a withdrawn document; `verify(..., references=...)` reports `WITHDRAWN_REFERENCES`. Logical filtering is not
enough for an external package: the package must contain the recomputed rows. Proposal text:
`CSD_REVISION_4_PROPOSAL_2026-12-15.md`.

## 7. Native layer retention and the two sets of prerequisites

The native layer objects (`layers/nlp_annotation`, `layers/enrichment`, `layers/extraction`) stay **protected and kept in
full**. S8 stays open. No re-annotation and no removal was done.

| Question | Status |
|---|---|
| Coverage: which native fields the CSD carries | the producer adapter keeps the fields the analysis export drops as stand-off layers; a field-by-field map with 100 % coverage is not written |
| Reconstructability | not shown; reconstruction byte for byte or a declared semantic equivalence is open |
| Limits | the CSD carries the analysis view; fields outside the press tables are not in the CSD |
| Provenance | every state records ledger prefix digest, holds and registry digests, unit and pack pins, work index cursor |
| Historic states | states are immutable; withdrawal moves to quarantine; nothing is deleted |

**Prerequisites for productive CSD use** (the native sources stay):

1. operator decision on the pin of contract 3.3 (CPD-0061 is a local take-over with validation debt);
2. a productive store root and its preservation class, decided by the operator;
3. activation of the scheduled intake (section 8) by decision;
4. seal age and lifecycle N decided;
5. Studies informed of the reader gate.

S8 does **not** block productive use while the native sources are kept.

**Prerequisites for decommissioning native objects** (additionally): steps 1–6 of section 5.1 of the Phase II storage
document: field coverage, reconstruction, S8 settled, preserved CSD with two copies and an archive package, move aside before
delete, recorded decision. None is done.

## 8. Preparation for autonomous operation (PROPOSAL; nothing activated)

- **Rhythm:** one `csd_press.py increment` every 15 minutes, after Session D's run, as its own scheduled task. Not created.
- **Concurrency:** one writer per store (the lock). Readers need no lock (states are immutable). Session D appends to the
  ledger; the cursor reads complete lines only, so a concurrent append is safe.
- **Errors and retry:** a failed run leaves the cursor unchanged; the next run repeats it. `LedgerChanged`, a changed scope
  version or a head mismatch stop the schedule and need a person. A stale writer lock: superseded by section 9.2 (recovered
  only when the owner provably no longer exists).
- The closure's cycle runner and the activation guide replace this outline: section 9.6 and
  `CSD_PRESS_ACTIVATION_GUIDE_2026-12-15.md`.
- **Verify:** incremental (changed objects plus rotation) after each intake or on its own rhythm; seals per copy.
- **Compaction:** only when `compaction-due` says so, outside the intake, by decision.
- **Release freeze:** binds an existing, verified state by its manifest digest; it never rebuilds. CO.PRE.PAN has no
  official release; every state built here is a development state and is labelled so.

## 9. Closure (Phase III closure brief, 2026-12-15)

Measurements and verdicts: `docs/agent-runs/2026-12-15_coprepan-csd-phase3-closure.md`.

### 9.1 Incremental freeze validation

- **What a freeze must do in full, and what it need not.**
  1. *Necessary full release binding:* every state writes its complete binding (`SEGMENTS`, `PARTS`, `DOCUMENTS`, `GROUPS`) and
     its manifest. A state stays self-contained; no manifest chain is introduced (R4.3 stays deferred).
  2. *Avoidable full re-validation:* removed. The §8 checks that need a catalogue entry (document id, rules 2–4) run only for
     keys that are not carried.
  3. *Avoidable per-entry work:* removed where found. The intake checked the availability of a segment once per bound part (a
     file `stat` each, 386,873 per intake); it now checks once per segment.
- **The carry rule.** A key (a document, or a group of a `corpus_scoped` table) is carried only if every one of its entries
  binds the predecessor's part at the predecessor's location and it lost no entry. Anything else validates the whole key. The
  carry is taken only from a **proven predecessor**: the work index's `head_validation` record (written in the same SQLite
  transaction as the head) names the head state, its manifest digest, `FREEZE_VALIDATOR`, the specification digest, the bound
  types' digest, and the digest of the stored head binding including each part's catalogue values (`layer_version`, status).
  If any of these differs, nothing is carried and the freeze validates in full (`carry_refused` or `fallback` says why). Rules
  that need no catalogue entry run on every entry: membership, withdrawal, groups, the base part of each member, and rule 6 on
  the carried status. After a full validation or an adoption, every entry's catalogue values are read again from the
  catalogue cache, never taken from an unproven record.
- **The reference path** stays: `csd_press.py increment --reference-freeze` validates every entry. The two paths write
  byte-identical binding files and manifests (apart from time, duration and registry head). Making that hold needed one fix:
  `PARTS` rows of a PARTIAL segment are now written in canonical order. The order of corpus-scoped group keys came from a
  Python set and changed between processes.
- **Work index schema /2:** `bind` gains `ver` and `status`. An index of schema /1 is migrated on open, and its next freeze
  validates in full.

### 9.2 Orphaned writer locks (`lock_recovery.py`, `csd_press.py recover-lock`)

A writer lock now records holder, host, pid and the process start time. It is taken over only if:
- the lock names its owner completely;
- the owner ran on this host;
- the owner process provably no longer exists: no process has the pid, or the pid's process started at another time (pid
  reuse), or it has exited; a process that cannot be inspected counts as alive;
- no other recovery runs, and the lock is still the one judged;
- the work index's journal is readable and shows at most one begun intake.

Age is never a reason. The takeover is one atomic rename to `.writer.lock.stale-<time>-<pid>` (kept), logged in
`.writer.lock.recovery.jsonl`. A lock written before this change has no start time and is never taken over. Qualified with
real hard terminations before and after the freeze, a competing writer, PID reuse and idempotence (report).

### 9.3 Compaction as a regular run (`compaction.run_due`, `csd_press.py compact-due`)

The run compacts the pairs `due` finds due, under the writer lock, outside the intake. It retires nothing. Staging inputs that
an available compacted segment already names in `compacted_from` are no longer candidates and no longer count as staging; before this
fix, a second run without a retirement would have compacted the same inputs again. Thresholds (PROPOSAL, unchanged): 64
staging segments, 512 MiB, 168 h, 50,000 PARTIAL rows per (table, layer). Measured basis in the report.

### 9.4 Working-state lifecycle (`lifecycle.py`, `csd_press.py lifecycle`)

A plan only. It keeps every release and every state a release was frozen from or continues, every state pinned in
`STATE_PINS.jsonl` (reason, by, at), the work index head and any begun intake, and the last N working states (N = 8, PROPOSAL).
It lists the rest as candidates. Nothing is removed by code; taking a candidate out of service is a recorded operator decision
(a move, not an erasure).

### 9.5 P5 in the archive package and the controlled copy

- **Package build:** each payload file is hashed once. Segment objects and catalogues reuse the digest `add_segment`
  established when the package's own file was registered; that is the first verification of this new physical copy.
- **Package verification:** a segment object whose manifest digest is its id is hashed once, by the store verifier's full
  fixity pass. Any object that pass does not confirm is hashed against the bag manifest. Independent verification of a
  package is never skipped.
- **Remaining multiple reads, documented:** the forbidden-id check reads one column (`document_id`) of every object (a
  content check, not fixity); an object above 1 GiB is read twice by `verify` (memory bound; counted as `read_twice`).
- **`copy-store`** (`copying.py`) is the controlled backup, restore and relocation procedure. It copies the store without its
  copy state (COPY_ID, binding, evidence, seals, locks), under the source's writer lock, into a new directory. It then verifies
  the copy in full: new id, own evidence, own seal. A restore to the path of a lost original is a new copy. Copies made
  otherwise are caught by the copy binding (R4.8) where the file system gives a file identity; detecting every external copy
  is not promised.

### 9.6 The cycle runner (`cycle.py`, `csd_press.py cycle`) — prepared, not activated

One cycle does the following:
- lock check with safe recovery;
- the intake;
- verification of the new state on this copy;
- reports on compaction due and the lifecycle;
- a status file and a log line.

A failed intake is retried by the next cycle from the same cursor. Since 2026-12-22 (audit closure 9.B) the class of the failure
decides: a REVERSIBLE one (lock, share or disk unreachable, memory, timeout, disk space) is retried on a back-off of 15 min doubling up
to 4 h for as long as it lasts and ends with the first success; an UNKNOWN one is escalated at once and retried slowly (60 min up to
6 h); only an INTEGRITY failure (ledger prefix changed, hash or digest mismatch, damaged catalogue or index, a refusal by the contract)
counts, and after 3 in a row the status is `BLOCKED_FAILURES` (cause `INTEGRITY`, error named) until a person resets it. The status
carries an `episode` (time of the first failure, age, count by class, first and last error, level `NOTICE` at 3 h, `WARNING` at 24 h,
`CRITICAL` at 72 h; UNKNOWN is `WARNING` at once) and an `attention` line; the next success closes it (`last_episode`). A
`BLOCKED_FAILURES` of the earlier 24-transient-failures rule dissolves by itself. A held lock whose owner is not provably gone gives `BLOCKED_LOCK`. Operator
steps: `CSD_PRESS_ACTIVATION_GUIDE_2026-12-15.md`.
