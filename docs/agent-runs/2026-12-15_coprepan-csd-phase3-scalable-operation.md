# 2026-12-15 — CO.PRE.PAN CSD phase III: scalable continuous operation and storage integration (session `COPREPAN_Dataset_Korrespondenz`)

```text
Status:              PARTIAL — incremental intake, persistent reuse index, reader gate and copy binding implemented and
                     qualified on the pinned real data state; nothing activated; production gates and institutional
                     decisions open (sections 9, 10)
run_started_at:      2026-12-15T08:37:32+01:00 (first recorded instant: the first phase III scratch file; the brief arrived
                     earlier, its time was not read from a clock)
run_ended_at:        2026-12-15T11:34:41+01:00 (last clock reading before the report was finished; commit and publication
                     came after it)
wall_clock_seconds:  10629 (between the two instants above)
timezone:            Europe/Berlin
Kind:                implementation + qualification on a pinned real data state (no production activation)
EXTERNAL_API_USAGE = NONE
Branch / worktree:   arch/crosscorpus-dataset (from 6d747a0), worktrees/coprepan/crosscorpus-dataset
```

**What PARTIAL does not claim:** no activation (no 15-minute rhythm, no scheduled task), no production store, no release, no
migration, no adoption of a joint contract, no decision. All PASS and EQUAL results refer to scratch stores on this machine and
are not gate validations under `docs/STATUS.md`.

**Supersedes** the phase II report `2026-12-14_coprepan-csd-phase2-implementation-and-qualification.md` for the CSD work. That
report stays as the record of phase II; its measurements are the baseline here.

Figures are **measured** unless marked *scenario* (an extrapolation) or *synthetic* (an invented ledger row on a scratch
copy). Measurements ran on one workstation (63.3 GB RAM). Parts of the first replay cut ran concurrently with a second chain;
those timings are marked as contended.

## 1. Brief and outcome per section

| Brief | Asked | Outcome |
|---|---|---|
| §2 | preflight; adoption of 3.3 and stack if unchanged | preflight: contract unchanged since `6e1beef88`, CO.RA.PAN pins pyarrow 26.0.1 / duckdb 2.0.1 identically → local take-over **CPD-0061** (`ACTIVE_WITH_VALIDATION_DEBT`, nothing activated); Session D untouched |
| §3 | no corpus-wide full scans | **done**: ledger cursor with verifiable prefix, journal, targeted restatement; full reconciliation only as a control (§3) |
| §4 | persistent, incremental text-reuse index | **done**: SQLite tables replace the pickle; exact `text-reuse/2` semantics; EQUAL on all states (§4) |
| §5 | no parts for superseded versions; smaller bindings; compaction on demand; lifecycle | **done / proposed**: in-intake supersession deferred; compaction `due` report; lifecycle rule PROPOSAL; bindings unchanged in form (§5) |
| §6 | P1–P5; reader gap; verification interface; per-copy validity | **done**: P5 one read; seal and reader gate (13 of 13 damages refused); `COPY_ID` bound to the physical copy (§6) |
| §7 | revision 4 to adoption readiness | **proposal reviewed by CO.RA.PAN**: accepted in principle; R4.3 deferred by both; R4.7 added; nothing adopted (§7) |
| §8 | native layer retention; prerequisites | **documented**: S8 open; productive-use vs decommissioning prerequisites separated (§9) |
| §9 | prepare autonomous operation | **prepared, not activated** (§8) |
| §10 | scaling qualification | **done** on the pinned stock and the 8 replay states plus 1–10-document intakes (§2) |
| §11 | studies | consumer requirements recorded (§11) |
| §12 | not authorised | nothing of the list was done (§12) |
| §14 | report, commit, push, no merge | this report; branch pushed; no merge |

## 2. Scaling qualification (brief §10)

### 2.1 Equivalence

| Comparison | Result |
|---|---|
| Phase III incremental chain vs Phase II chain, all 8 replay states (38000, 40000, 42000, 42500, 42900, 42950, 42990, 42996) | **8 × EQUAL** (membership, order, clusters, binding of 386,884 parts at 42996, groups, parts as set) |
| Phase II chained 42996 vs Phase II from-scratch `full-1` (same ledger) | EQUAL (29,633 documents) |
| Phase III fine chain: from scratch at 42900, then 11 intakes of 0–47 documents, vs Phase II at 42900, 42950, 42990, 42996 | 4 × EQUAL |
| Phase III fine chain at 42996 vs Phase II from-scratch `full-1`, and vs the Phase III incremental chain at 42996 | 2 × EQUAL |
| development store: dev-300/700/710/711, old vs new builder | 4 × EQUAL |
| restart: crash after the freeze, rerun (journal `ADOPTED`) vs uninterrupted run (dev, 711 → 720) | EQUAL |
| SYNTHETIC late decision (a member's fetch moved to `HELD_SCIENTIFIC`) incremental vs from scratch | EQUAL (523 documents) |
| SYNTHETIC reversal (the fetch annotated again) incremental vs from scratch | EQUAL (524 documents) |
| leak fix: dev-711 from scratch vs Phase II dev-711 | EQUAL |

### 2.2 Cost per intake — the 8 replay states (measured)

Process read/write = all file I/O of the process, OS cache included. Peak memory = peak working set (38000 with the memory
leak described in 2.4; 38000 and 40000 contended).

| Cut | Members | Documents read | New ledger rows | Seconds total | Documents step | Freeze | Ledger bytes read | Index growth | Bytes written to the store | Process read | Peak working set | Phase II documents step + freeze |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 38000 | 26,008 | 26,013 | 38,000 | 4,517 | 4,291 | 31.5 | 107,590,601 | 573,648,896 | 403,430,783 | 22.7 GB | 38.9 GB (leak) | 3,031 + 12.8 |
| 40000 | 27,531 | 1,523 | 2,000 | 263 | 216 | 29.3 | 8,363,454 | 33,353,728 | 26,154,524 | 3.7 GB | 4.4 GB | 229 + 7.0 |
| 42000 | 28,944 | 1,413 | 2,000 | 161 | 142 | 9.1 | 8,978,982 | 31,907,840 | 24,944,757 | 3.7 GB | 1.2 GB | 171 + 7.8 |
| 42500 | 29,284 | 340 | 500 | 42.4 | 28.0 | 9.4 | 4,117,018 | 7,593,984 | 5,926,891 | 2.6 GB | 1.4 GB | 49 + 7.6 |
| 42900 | 29,547 | 263 | 400 | 38.1 | 24.3 | 9.4 | 4,230,627 | 5,324,800 | 4,624,087 | 2.5 GB | 1.3 GB | 44 + 7.8 |
| 42950 | 29,594 | 47 | 50 | 16.2 | 4.2 | 9.4 | 2,278,309 | 888,832 | 968,242 | 2.2 GB | 1.1 GB | 20 + 8.1 |
| 42990 | 29,629 | 35 | 40 | 15.1 | 3.3 | 9.2 | 2,387,437 | 663,552 | 856,319 | 2.1 GB | 1.1 GB | 22 + 7.7 |
| 42996 | 29,633 | 4 | 6 | 11.9 | 0.66 | 9.1 | 2,400,969 | 65,536 | 381,730 | 1.9 GB | 1.1 GB | 18.7 + 6.6 |

Phase II's documents step had a floor of about 18–20 s per intake (ledger parse, candidate scan, pickle); Phase III's documents
step falls with the change (0.66 s for 4 documents). Ledger bytes read for a small intake: the new bytes plus the prefix check
(tail, last full block, one rotation block: at most about 3 MiB), not the 121.9 MB ledger.

### 2.3 Intakes of 1–10 documents (fine chain, measured, uncontended)

Cut 42900 of this chain was a from-scratch build (29,552 documents read, 3,215 s, peak private memory 6.5 GB, peak working
set 5.7 GB; EQUAL to Phase II). Cuts 42960–42980 and 42991–42995 are prefixes made for this run; Phase II has no state at
them, so they have no comparison of their own (the chain ends EQUAL at 42996).

| Cut | Documents read | New rows | Seconds total | Documents step | Freeze | Ledger bytes read | Index growth | Bytes written to the store | Process read | of which freeze | Process written | Peak private | EQUAL to Phase II |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 42950 | 47 | 50 | 15.7 | 4.11 | 8.9 | 2,278,309 | 843,776 | 968,242 | 2.23 GB | 1.62 GB | 42.1 MB | 1.89 GB | EQUAL |
| 42960 | 7 | 10 | 11.7 | 0.90 | 8.7 | 2,305,477 | 114,688 | 417,512 | 2.06 GB | 1.61 GB | 20.3 MB | 1.88 GB | – |
| 42970 | 10 | 10 | 12.3 | 1.06 | 9.0 | 2,333,323 | 151,552 | 446,253 | 2.16 GB | 1.61 GB | 22.1 MB | 1.89 GB | – |
| 42980 | 9 | 10 | 12.1 | 1.03 | 8.8 | 2,360,929 | 151,552 | 447,509 | 2.12 GB | 1.61 GB | 21.9 MB | 1.88 GB | – |
| 42990 | 9 | 10 | 12.5 | 1.06 | 9.1 | 2,387,437 | 163,840 | 460,366 | 2.09 GB | 1.61 GB | 21.8 MB | 1.88 GB | EQUAL |
| 42991 | 1 | 1 | 11.3 | 0.35 | 8.9 | 2,390,037 | −4,096 | 315,653 | 2.00 GB | 1.61 GB | 16.3 MB | 1.87 GB | – |
| 42992 | 1 | 1 | 11.6 | 0.34 | 8.8 | 2,392,638 | −16,384 | 314,940 | 2.00 GB | 1.61 GB | 16.3 MB | 1.87 GB | – |
| 42993 | 1 | 1 | 11.3 | 0.37 | 8.8 | 2,395,215 | −8,192 | 312,516 | 2.00 GB | 1.61 GB | 16.3 MB | 1.87 GB | – |
| 42994 | 1 | 1 | 11.2 | 0.36 | 8.9 | 2,397,225 | −20,480 | 306,628 | 2.00 GB | 1.61 GB | 16.3 MB | 1.87 GB | – |
| 42995 | 0 | 1 | 11.0 | 0.00 | 9.0 | 2,399,194 | −32,768 | 182,276 | 1.99 GB | 1.61 GB | 15.3 MB | 1.87 GB | – |
| 42996 | 0 | 1 | 10.7 | 0.00 | 8.8 | 2,400,969 | −28,672 | 182,496 | 1.99 GB | 1.61 GB | 15.3 MB | 1.87 GB | EQUAL |

A row that admits no document (42995, 42996: a non-annotated state) still makes a new state: its decision and exclusion groups
change. Negative index growth is SQLite reusing freed pages.

### 2.4 What grows with the change and what grows with the corpus

| Cost | Grows with | Evidence |
|---|---|---|
| ledger read | the change (+ ≤ 3 MiB prefix check) | 2.2–2.4 MB per small intake, 121.9 MB ledger |
| documents read, parts written, index growth | the change | 4 documents: 54 parts, 381,730 bytes, 65,536 index bytes |
| relations restated | the change (subjects and their partners) | 4 subjects at 42996 |
| corpus groups | the change (runs with new rows, affected runs, new outlets) | 0.07–0.09 s |
| **freeze** | **the corpus** (O(bound parts): the manifest binds the full state, and the freeze re-validates every bound part's catalogue entry) | 8.7–9.4 s at 29.6k members, 386,884 parts; reading and decoding the 386,936 catalogue entries alone took 10.8 s cold in a separate read-only run; Phase II's freeze (Parquet catalogues) 6.6–8.1 s |
| **process reads outside the ledger** | **the corpus**: 1.61 GB of about 2.0 GB per small intake are the freeze reading the catalogue cache (all bound parts' catalogue entries from SQLite); about 0.36 GB are the head binding read between the documents and relations steps | 1.99–2.23 GB per intake of 0–47 documents (from the OS cache; the disk is not the limit) |
| store segment listing (`sync_catalogue`) | the number of segments | 138 segments, sub-second |
| bootstrap (first build of an index) | the corpus, once | 4,517 s for 26,013 documents (contended) |
| holds or registry change | DONE fetches / outlets, only on a change | not triggered in the replay |
| reconcile (control) | the ledger | 2.6 s for 121.9 MB, all 116 blocks |
| full verify (control) | the store | 273.6 s (467 MB, 386,884 parts) |
| incremental verify | the rotation share | 7.6 s (5 of 134 objects re-hashed) |

**Memory.** The first full build reached a peak working set of 38.9 GB, and the concurrent second chain reached 53.7 GB
private memory before I stopped it (12.9 GB RAM free). Cause: a list in `press_incremental` kept every document read in an intake,
with all its tables, until the end of the intake (never used). Removed. After the fix, the from-scratch build at 42900
(29,552 documents) peaked at 6.5 GB private memory and 5.7 GB working set (Phase II: about 7.5 GB), growing about 0.1–0.2 GB
per 1,000 documents read (sampled every 5 minutes). Intakes of 0–47 documents peak at 1.87–1.89 GB private memory.

### 2.5 Extrapolation to millions of articles (*scenario*, not measured)

Linear in the measured per-part freeze cost (9.2 s for 386,884 parts, about 13 parts per member): at 1,000,000 members
(about 13 million parts) one freeze would take about 310 s (*scenario*), still inside a 15-minute rhythm but no longer small.
That is the cost R4.3 (table-level deltas) would remove; both sides deferred R4.3 (§7). Index size scales with documents
read: 653.9 MB at 29,633 members (about 22 KB per member) → about 22 GB at 1 million (*scenario*). No artificial full stock
was built.

## 3. Full scans removed (brief §3)

- **Ledger cursor:** byte offset and line count; SHA-256 per complete 1 MiB block, tail digest; before each intake the tail,
  the last full block and one rotating block are checked; `--full-check` and `reconcile` check all. A changed processed range
  raises `LedgerChanged` and stops: it is never repaired silently.
- **Atomic coupling:** journal `BEGUN` → freeze (the store's commit) → in one SQLite transaction cursor, head binding,
  `COMMITTED`. Both crash cases occurred: a real process termination mid-intake (`ABANDONED`, redone) and an injected failure
  after the freeze (`ADOPTED`, EQUAL to the uninterrupted run). A hard termination leaves the store's writer lock; code never
  breaks it (P1). Two such locks of my own processes were set aside by hand (§12).
- **Duplicate safety:** parts are found by part id; reuse entries by document version id; a rerun writes nothing twice.
- **Late corrections and decisions:** found in this run — Phase II's builder never re-read a fetch it had read, so a member
  whose later ledger row was not annotated stayed a member. On the pinned ledger this does not occur (Phase II chain =
  Phase II from scratch). Rule now: membership is a function of the ledger prefix; a work with a new row or a changed hold is
  decided again (`works_redecided`). Qualified with the synthetic late decision and its reversal (2.1).
- Design and rules: `docs/crosscorpus/CSD_PRESS_CONTINUOUS_OPERATION_2026-12-15.md` §1.

## 4. Text-reuse index (brief §4)

SQLite tables `rdoc`, `rpost`, `rpair` inside the work index replace the 281 MB pickle. The relation rows are built with the
unchanged `text_reuse._relation_2`. Removal (withdrawal, supersession, exclusion) restates the partners. Atomic with the
cursor, rebuildable from the ledger, identified in each state's provenance. No database server. Equivalence: all replay states
EQUAL including `relations` (2.1); unit tests compare against the pickle builder (`tests/test_csd_work_index.py`).

## 5. Intake, bindings, compaction, lifecycle (brief §5)

- **Superseded within one intake:** a work with several candidates in one intake is decided at the end; no part is written
  for a version superseded inside the intake (`superseded_in_intake`: 5 in the 38000 build).
- **PARTIAL bindings:** unchanged form. The binding grows with bound parts; compaction reduces segments, not binding rows.
- **Compaction:** `compaction-due` on the final state (138 segments, 467 MB): 0 of 16 (table, layer) pairs due under the
  PROPOSAL policy (64 segments, 512 MiB, 168 h, 50,000 partial rows). Largest: `tokens/token` 12 staging segments, 223 MB.
  Compaction itself (Phase II, content-preserving, part ids kept, retirement only when every part lives on) was not run again.
- **Lifecycle:** PROPOSAL table in the operations document §4. Nothing protected is removed by any code.

## 6. Verification and storage P1–P5 (brief §6)

| | Status |
|---|---|
| P1 ownership before cleanup | met by construction; the writer lock is never broken by code |
| P2 compact packs | open; not a CSD subject; no further compaction of native JSON artefacts |
| P3 identities | met |
| P4 evidence per copy | met, plus seal per (state, copy) and **physical binding of `COPY_ID`** |
| P5 one read | **met in verify**: full verify of the final state read 134 objects once each (466.9 MB) for fixity and content (`read_once_with_fixity` 134, `read_twice` 0). Open: archive registration hashes copies again |

- **Reader gate:** before verify the reader refuses the final state (0.17 s); after verify it opens it `VERIFIED` (0.72 s). In
  the fault matrix (14 cases on the trial store) the gated reader opened only the control and refused all 13 damages; the
  explicit opt-in reader opened 4 (control, flipped object byte, flipped catalogue byte, missing header), as in Phase II.
- **Copy binding:** found in this run — a byte copy of a verified store (robocopy, mtimes kept) opened as `VERIFIED`. Now refused;
  `verify` on the copy sets the inherited id aside and re-hashes all 134 objects (10.4 s from cache); the original stays
  verified. Test `test_a_byte_copy_of_a_verified_store_is_not_verified`.
- **Backup / restore:** restore = a copy; the copy binding above is the restore rule. No backup of a CSD store exists.
- **Storage classification and capacity:** CSD store 467 MB segments + 54 MB catalogues + 6.3 MB releases for 29,633 members;
  work index 654 MB (regenerable, not evidence). Classification: derived, regenerable from the native objects while they are
  kept; not a preservation stock (no decision).
- **Coordination:** CO.RA.PAN's `qualify_for_read` (QUALIFIED / STALE / UNVERIFIED / FAILED) and our seal are the same rule
  with different carriers; proposed as R4.7 (§7). Session D: not touched; its preservation stock is not a CSD subject.

## 7. Contract status: 3.3 and revision 4 (brief §2, §7)

- **3.3:** vendored at CO.RA.PAN `6e1beef88`, bundle `38a5128e…`; unchanged at preflight; local take-over CPD-0061, joint pin
  DRAFT, not adopted by the operators.
- **Revision 4:** `docs/crosscorpus/CSD_REVISION_4_PROPOSAL_2026-12-15.md`, vectors `csd_rev4_reference_vectors.json`. CO.RA.PAN's
  review (2026-12-15): R4.1, R4.2 (with uniqueness and row count, now implemented), R4.4, R4.5 (a)–(d) and reader compatibility
  accepted; R4.3 deferred by both; open point R4.5.1 open only for CO.PRE.PAN fetch/work ids; R4.7 read qualification added;
  R4.8 copy identity as a file identity added after CO.RA.PAN confirmed the byte-copy gap in its own implementation and fixed
  it the same way (`4079989e0`), with the vector `evidence-from-byte-copy`;
  CO.RA.PAN's review of R4.8 taken in (`d0544cb`): readers MUST expose the binding status (`BOUND` / `UNBOUND` /
  `INHERITED`; ours: `csd_access.copy_binding`, also `NO_COPY_ID`) and MAY refuse `UNBOUND` (ours does; CO.RA.PAN reports
  it); a move or a same-file directory stays the same copy; the binding lives with `COPY_ID` in the evidence root, outside a
  package's `data/`; the same-path restore limit of the path fallback is named; vector `moved-on-same-volume` (accept);
  CO.RA.PAN will run the vectors later (no date). **Nothing adopted on either side.**
- Press extensions implemented as candidates outside the 3.3 spec digest: `GROUPS` uniqueness, declared references, reference
  findings in verify.

## 8. Autonomous operation: prepared, not activated (brief §9)

Rhythm, concurrency, retry, verify, compaction and release freeze: operations document §8. Findings that bear on it:
- one writer per store (the lock); Session D's appends are safe (complete lines only);
- a hard termination leaves the lock and needs a person — for an unattended rhythm, a rule for adopting a stale lock (dead pid +
  journal state) is an operator decision, not implemented;
- per-intake cost for 0–10 documents: 10.7–12.5 s, 1.9 GB peak private memory, about 2 GB reads from the OS cache, 15–22 MB
  written — inside a 15-minute rhythm; 8.7–9.1 s of it is the freeze;
- a release freeze binds an existing, verified state by its manifest digest and never rebuilds. CO.PRE.PAN has no release;
  every state here is a development state (`freeze_kind: working_state`).

## 9. Prerequisites: productive CSD use vs decommissioning of native objects (brief §8)

**For productive use** (native sources kept; S8 does not block):
1. operator decision on 3.3 (joint pin) and on CPD-0061's validation debt;
2. a productive store root, its storage class and backup;
3. activation of the scheduled intake by decision, with a stale-lock rule;
4. seal age and lifecycle N decided;
5. Studies' readers adjusted to the reader gate (informed).

**Additionally for decommissioning native layer objects:** field coverage map (100 %), reconstruction byte for byte or a
declared equivalence, S8 settled, a preserved CSD (two copies, fixity per copy, archive package), move aside before delete, a
recorded decision. None done. The native layers stay protected and complete.

## 10. Institutional and operator decisions needed (none taken here)

- Adoption of 3.3 by both operators; whether revision 4 (with R4.7) goes into the next text.
- Production location and preservation class of a CSD store; backup.
- Activation of the 15-minute intake; stale-lock rule; seal age; lifecycle N; compaction thresholds.
- Retention of retired and quarantined segments (contract open point 2).
- Whether withdrawal reaches fetch and work ids (R4.5 open point 1; partly legal).
- **Studies:** a stable, pinned location for the exploratory state `full-1` (manifest `26eca70b…`), today in volatile session
  scratch (§11).
- **Studies:** press verbal complexes — adopt `corapan3-verbal-complex/v2` or own versioned rules (a scientific decision; new
  annotation is not authorised in this run).

## 11. Correspondence

- **CO.RA.PAN** ("Session_Dataset & Release Architecture"): rev-4 proposal sent (`fec53ac`); review received and taken into the
  text (§7); our position on the reader default sent (the contract need not fix default refusal before activation).
- **Studies** ("panhispanic-studies-c2"): told of the reader gate and the opt-in; replied that `full-1` is volatile and the seal
  format provisional (R4.7 leaves the carrier open). Their requirements: press verbal complexes compatible with
  `corapan3-verbal-complex/v2` (PPC/PPS, synthetic vs periphrastic future) with a press population link (BODY units, counted
  tokens, `core_decision = ACCEPT`, `crosscorpus-token-denominator/v2`); until then PRENSA is `NO_SOURCE_DATA` for these
  variables. A durable pinned exploratory state. Both are in §10.

## 12. Files, checks and what was touched

- **Branch commits of phase III:** `fec53ac` (implementation), then one commit with the late-decision rule, the memory fix,
  the copy binding, `GROUPS` uniqueness, the per-step I/O probe, the evidence and this report (`ac4233a`); `09ad810` (R4.8
  text); `d0544cb` (R4.8 review: the reader exposes the copy binding status; tests 215 passed).
- **New:** `src/coprepan/csd/work_index.py`, `src/coprepan/csd/press_incremental.py`, `tests/test_csd_work_index.py`,
  `docs/decisions/CPD-0061_…`, `docs/crosscorpus/CSD_PRESS_CONTINUOUS_OPERATION_2026-12-15.md`,
  `docs/crosscorpus/CSD_REVISION_4_PROPOSAL_2026-12-15.md`, `docs/crosscorpus/csd_rev4_reference_vectors.json`,
  `docs/crosscorpus/csd_qualification/phase3/`.
- **Changed:** `store.py` (copy binding), `verify.py` (P5, seal, copy binding, references), `views.py` (gate), `release.py`
  (freeze catalogue/locate, `GROUPS` uniqueness), `intake.py` (part lookup), `withdrawal.py`, `press.py`, `compaction.py`,
  `archive.py`, `press_qualify.py`, `scripts/csd_press*.py`, `tests/test_csd_store.py`, suite manifest, STATUS, indices,
  contract pins, stack requirements, Studies handoff, implementation document.
- **Tests (last run):** `test_csd_store` + `test_csd_vectors` + `test_csd_work_index` + `test_repository_contract`: 215 passed (26.2 s). The incremental builder itself has no unit test (it needs the runtime);
  it is qualified by the data runs of §2.
- **Moved aside, never deleted:** two stale writer locks of my own processes (`.writer.lock.stale-pid12256` in the inc store;
  the killed fine chain's store kept whole as `fine_killed_leak`).
- **Processes stopped:** my own fine chain (memory, §2.4). No foreign process touched.
- **Session D:** not touched. Its ledger was read only through pinned copies and prefix cuts in scratch. At
  2026-12-15T11:33 the live ledger was still 121,938,633 bytes, last written 2026-12-14T12:54 (= the pin), and the
  scheduled task `CoPrepan-ScientificProcessing` was in state `Ready`.
- **Reference repositories:** read only. **Network:** none.
- **Evidence:** scratch stores are not durable; the committed evidence under `docs/crosscorpus/csd_qualification/phase3/` is
  scrubbed of workstation paths.

## 13. Recommended next run

Operator decisions of §10 first. Technically:
1. an incremental freeze validation: re-validate only binding entries that changed since the head, carry the rest (the
   freeze is about 78 % of a small intake's time and 80 % of its reads); its manifest must equal a full freeze's;
2. a stale-lock rule for unattended runs (an operator decision first);
3. the archive's second hash (P5);
4. the press verbal-complex layer once the scientific rule is decided.

## 14. Closing states

- Report published on `main`: yes, as a documentation-only commit via `scripts/publish_run_report.py`. That is not a merge;
  the publication commit is named in the session's final message.
- Changes committed: yes, on `arch/crosscorpus-dataset`.
- Merged into `main`: no, as the brief forbids.
- Pushed: the branch yes (`origin/arch/crosscorpus-dataset`); `main` not pushed by this run (it needs the user's consent).
- Worktree removed: no. It is kept, as in phase II, with the evidence.
