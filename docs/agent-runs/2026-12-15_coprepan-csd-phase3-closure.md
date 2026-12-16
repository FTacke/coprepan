# 2026-12-15 — CO.PRE.PAN CSD phase III closure: scalability and operational readiness (session `COPREPAN_Dataset_Korrespondenz`)

```text
Status:              PARTIAL — the technical scope is PASS (§3–§8, §11–§13); 3.3 and 4.0 adopted jointly (§10, addenda
                     §7.1 and 3); R4.3 deferred, R4.5 point 1 open;
                     BLOCKED (external) only for the approved storage location of full-1 (§9); nothing activated; no
                     technical work remains
run_started_at:      2026-12-15T11:48:28+01:00 (arrival of the closure brief)
run_ended_at:        2026-12-15T12:45:02+01:00 (last clock reading before the report was finished; commit and publication
                     came after it)
wall_clock_seconds:  3394 (between the two instants above)
timezone:            Europe/Berlin
Kind:                implementation + qualification on replay states of real stock (no production activation)
EXTERNAL_API_USAGE = NONE
Branch / worktree:   arch/crosscorpus-dataset (from 508c5ff), worktrees/coprepan/crosscorpus-dataset
```

**Scope of the claims:** nothing was activated: no scheduled task, no 15-minute rhythm, no production store. There was no
release, no migration and no backfill, and no joint adoption was decided. All PASS and EQUAL results refer to scratch stores
on this machine. They are not gate validations under `docs/STATUS.md`.

**Relation to the phase III report:** this report continues
`2026-12-15_coprepan-csd-phase3-scalable-operation.md`, which stays the record of phase III. The R4.8 review changes of
`d0544cb` were added to that report in `508c5ff`, as §15 of this brief asked.

**How to read the figures:** figures are **measured** unless marked *synthetic* (an invented ledger row on a scratch copy) or
*PROPOSAL* (a threshold still to be decided). They come from one workstation, and no other chain of mine ran during them.

## 1. Verdicts per scope

| Brief | Asked | Verdict | Where |
|---|---|---|---|
| §2 | preflight; protect parallel sessions | **PASS**: Session D's data and locks untouched; CO.RA.PAN read only through its messages | §8 |
| §3 | incremental freeze validation from a proven predecessor; keep the manifest format; no manifest chain | **PASS** | §2.1 |
| §4 | the same bindings and readings as the reference path; listed cases; measured on real stock | **PASS**: 14 of 14 steps EQUAL; unchecked carries refused | §2.2–2.4 |
| §5 | safe recovery of orphaned CSD writer locks | **PASS**: implemented, qualified with real hard terminations; age is never a reason | §3 |
| §6 | regular compaction; lifecycle N = 8 | **PASS** technically; thresholds and N stay PROPOSAL (operator D4, D5) | §4 |
| §7 | R4.8 taken over; controlled copy and restore; 7-day rule | **PASS**: the same-path restore gap is not worsened | §5 |
| §8 | P5: no second hash in the archive; preservation copies verified independently | **PASS** | §5.3 |
| §9 | `full-1` durable for Studies | **digest confirmed, protected, verified copy: PASS; approved location: BLOCKED (Session D)** | §6 |
| §10 | 3.3 adoption with CO.RA.PAN; CPD-0061 in four parts; R4.x to adoption readiness; reader compatibility | **PASS: adopted jointly, not activated** (CPD-0061 + CO.RA.PAN D209; addendum in §7.1); rev 4 adoption-ready, not adopted | §7 |
| §11 | 15-minute operation prepared, not activated | **PASS (prepared)**: activation guide with D1–D7 | §4.3 |
| §12 | press verbal-complex interface note | **PASS**: note written; no implementation | §7.4 |
| §13 | native layers: S8 visible; protected artefacts kept | **PASS**: nothing removed | §8 |
| §14 | smallest sufficient subagent model | one inventory subagent on haiku | §8 |
| §15 | report, commit and push the branch, publish on `main`, no merge | this report | §10 |
| §16 | not authorised | nothing of the list was done | §8 |

## 2. Incremental freeze validation (brief §3, §4)

### 2.1 What was built

The design is in `docs/crosscorpus/CSD_PRESS_CONTINUOUS_OPERATION_2026-12-15.md` §9.1. In short, the brief's three kinds of
work end up as follows:

1. **Necessary full release binding — kept.** Every state still writes its complete `SEGMENTS`, `PARTS`, `DOCUMENTS` and
   `GROUPS` and its manifest. States stay self-contained, the manifest format is unchanged, and no manifest chain exists. R4.3
   stays deferred on both sides.
2. **Avoidable full re-validation — removed.** The checks that need a catalogue entry run only for keys that are not carried.
   A key is carried only all-or-nothing, and only from the predecessor that the work index's `head_validation` record proves.
   That record holds:
   - the state;
   - the manifest digest;
   - the validator `coprepan-csd-freeze-validation/1`;
   - the specification digest and the bound types' digest;
   - the digest of the stored head binding, including each part's `layer_version` and status.

   Rules that need no catalogue entry still run on every entry: membership, withdrawal, groups, the base part, and rule 6.
3. **Avoidable per-entry materialisation — removed where found.** The intake checked a segment's availability once per bound
   part, 386,873 `stat` calls per intake. A Python `setdefault` evaluated its argument eagerly. It now checks once per
   segment. The binding digest is built from joined strings, not JSON.

Two supporting changes:
- the work index is migrated from schema /1 to /2: `bind` gains `ver` and `status`, and the old validation record is dropped;
- `PARTS` rows of PARTIAL segments are now written in canonical order (§2.4).

### 2.2 Qualification chain (measured; synthetic ledger rows)

Two copies of the phase III fine chain at replay head 42996 took the same 14 steps:
- **X** with the incremental freeze;
- **Y** with `--reference-freeze`.

Scale: 29,632–29,633 documents and 386,873–386,886 binding entries. The ledgers were the pin plus one or two *synthetic* rows
for one fetch. Evidence: `docs/crosscorpus/csd_qualification/phase3_closure/`.

| Step | Case | X mode | X carried / validated | X total s | Y total s | X / Y read GB | EQUAL |
|---|---|---|---|---|---|---|---|
| q0 | first intake after the schema migration | full ("no validation record for the head") | 0 / 386,884 | 17.9 | 16.9 | 4.08 / 4.08 | yes |
| q1 | nothing new | incremental | 386,884 / 0 | 6.2 | 13.4 | 0.40 / 3.61 | yes |
| q2 | *synthetic* late hold of a member's fetch | incremental | 386,871 / 2 | 6.4 | 13.3 | 0.42 / 3.63 | yes |
| q3 | the hold lifted (the document returns) | incremental | 386,872 / 14 | 6.9 | 13.6 | 0.41 / 3.62 | yes |
| q4 | a withdrawal (13 segments rewritten, parts relocated) | incremental | 1,349 / 385,524 | 38.3 | 36.2 | 15.6 / 15.9 | yes |
| q5 | a compaction (tokens/token: 14 inputs) | incremental | 225 / 386,648 | 14.5 | 16.9 | 3.02 / 4.51 | yes |
| q6 | one bind row of the index tampered with | full ("the stored head binding is not the one the validation record names") | 0 / 386,873 | 13.9 | 13.1 | 3.53 / 3.53 | yes |
| q7 | nothing new | incremental | 386,873 / 0 | 6.1 | 13.1 | 0.41 / 3.53 | yes |
| q8 | crash after the freeze, then rerun | adopted | — | 9.5 | 8.5 | 2.09 / 2.09 | yes |
| q9 | first intake after an adoption | full ("no validation record for the head") | 0 / 386,873 | 13.1 | 13.2 | 3.53 / 3.53 | yes |
| q10 | nothing new | incremental | 386,873 / 0 | 6.2 | 13.1 | 0.41 / 3.53 | yes |
| q11 | a real hard exit (process exit 75) before the freeze; a second writer refused; lock recovered; rerun | incremental | 386,873 / 0 | 6.2 | 13.3 | 0.41 / 3.53 | yes |
| q12 | a real hard exit after the freeze; lock recovered; rerun | adopted | — | 9.6 | 8.7 | 2.09 / 2.09 | yes |
| q13 | first intake after an adoption | full | 0 / 386,873 | 13.2 | 13.3 | 3.53 / 3.53 | yes |

- **EQUAL** means four things:
  - the binding files are byte-identical;
  - the manifests are equal except `frozen_utc`, `seconds` and `registry_head`;
  - members, binding and groups are equal;
  - a final `reconcile` of both copies after q13 found `binding_equal` and `groups_equal` true.
- **Small carried intakes** (q1, q2, q3, q7, q10, q11):
  - **total time:** 6.1–6.9 s against 13.1–13.6 s for the reference;
  - **freeze:** 3.3–3.6 s against 5.8–6.2 s;
  - **reads:** 0.40–0.42 GB against 3.5–3.6 GB;
  - **peak private memory:** 1.74–1.75 GB against 1.98–1.99 GB.

  Before the per-segment availability fix, the first chain run measured 9.8–10.5 s against 16.3–17.0 s.
- **Profile of a carried intake** (p2/p3, after the fix): 5.9–6.0 s in total, of which the freeze takes 3.2 s and the catalogue
  values with the validation record 1.3 s.

### 2.3 The cases the brief names

| Case | Covered by |
|---|---|
| new documents | unit test (a fourth document: its 5 entries validated, the rest carried, EQUAL with the reference); q3 on real stock |
| small intakes | q1–q3, q7, q10, q11 |
| ledger decisions without documents | q2 (hold) and q3 (lift) are ledger rows only; q1 and q7 have nothing new |
| holds and their lifting | q2, q3 |
| superseded versions, reuse changes | a new version or a changed reuse layer binds another part, so its key is not carried (unit test `test_a_changed_relocated_or_shrunk_key_is_validated_whole`); no separate step on real stock |
| groups | corpus-scoped group keys: carried all-or-nothing; byte-equal in every step |
| withdrawal | q4; unit test: a withdrawn document in the carried set is refused like the reference |
| compaction / relocation | q5; unit test: relocated keys are validated |
| restart | q8, q11, q12 (adopted or redone) |
| damaged predecessor | q6 (tampered bind row); unit tests for other pins (validator, specification, types, missing), for a stored binding that differs from the record, and for a carried key that lost a dependency |

**Missing or invalid evidence never leads to an unchecked carry.** In every refused case the freeze validated in full and
says why (`carry_refused` or `fallback`).

### 2.4 One fix found by the chain

In the first chain run, `PARTS` of PARTIAL segments came out in a different order in the two copies. The order of
corpus-scoped group keys came from a Python set and changed between processes. Rows are now sorted canonically:
- `PARTS` by `(segment, table, layer, document_id)`;
- `SEGMENTS` by `(segment, layer_version, status)`.

The chain was stopped and rerun in full. A test pins the fix, and the rule is proposed as **R4.9** with the vector
`binding-order-independent` in `CSD_REVISION_4_PROPOSAL_2026-12-15.md`. CO.RA.PAN reports that its writer is deterministic per
path but not across paths, so both need the contract rule.

### 2.5 Remaining corpus-proportional costs (named, not hidden)

- **The necessary full binding write** of every state (§2.1 point 1).
- **O(entries) passes in memory:**
  - reading the head binding (about 0.7 s);
  - the binding digest;
  - the freeze's membership and group loops.

  These are about 3 s of a 6 s carried intake. Removing them would need a manifest chain (R4.3), which both sides defer.
- **The segment header listing** per intake.
- **The first intake after an adoption validates in full** (q9, q13). An adopted state was frozen by a process that did not
  survive to record its validation, so no proof exists. This is deliberate and rare.
- **A withdrawal or a compaction relocates parts, and the relocated keys are validated again** (q4, q5). Carrying them would
  need a relocation proof from the rewriting step. Both are rare operator runs; q4 costs the same on both paths.

None of these costs grows with the size of an intake. With 386,873 entries they keep a carried intake at about 6 s, so the
brief's condition for reopening R4.3 (large corpus-proportional costs remaining) is not met.

## 3. Orphaned writer locks (brief §5)

The design is in `CSD_PRESS_CONTINUOUS_OPERATION_2026-12-15.md` §9.2; the code is `lock_recovery.py` and
`csd_press.py recover-lock`.

A lock now records holder, since, pid, host and the process start time. It is taken over only when all of these hold:
- the lock names its owner completely, on this host;
- the owner provably no longer exists: there is no process with the pid, the pid's process started at another time (PID
  reuse), or it has exited; a process that cannot be inspected counts as alive;
- no other recovery runs;
- the journal shows at most one begun intake.

Age is never a reason. The takeover is one atomic rename to `.writer.lock.stale-*`, which is kept as evidence, plus a line in
`.writer.lock.recovery.jsonl`. A lock without a start time, written before this change, is never taken over. In such a case
the result is BLOCKED, an operator blocker with the reason.

Qualification:
- **Real hard exits** (q11, q12):
  - a second writer was refused while the lock was held;
  - `recover-lock` gave RECOVERED;
  - the rerun redid the begun intake (q11) or adopted the frozen state (q12);
  - a final `recover-lock` gave FREE.
- **Unit tests:**
  - a killed child writer;
  - a hard exit inside the writer;
  - PID reuse;
  - an incomplete lock, a foreign host, an unreadable process, a competing recovery, a journal with two begun intakes;
  - idempotence.

**Verdict: PASS.** P1 (no partial state visible) stays binding: a recovery never commits; the rerun decides.

## 4. Compaction, lifecycle and the cycle runner (brief §6, §11)

### 4.1 Compaction as a regular run

`compaction.run_due` and `csd_press.py compact-due` compact what `due` finds, under the writer lock and outside the intake.
They retire nothing.

One fix: a staging segment that an available compacted segment already names in `compacted_from` is no longer a candidate.
Before, a second run without a retirement would have compacted the same inputs again. A unit test now shows that a second
run finds nothing due.

The measured basis for the PROPOSAL thresholds (64 staging segments, 512 MiB, 168 h, 50,000 PARTIAL rows per table and
layer):
- after 12 intakes on the fine chain, each (table, layer) pair had 10–14 staging segments;
- tokens/token was 222.6 MB in 14 segments;
- PARTIAL rows occurred only in decisions and exclusions (about 75);
- no pair was due.

One compaction of tokens/token (14 inputs; q5's preparation) read 220 MB, wrote 218 MB and took 42–51 s. A daily run
outside the intake is therefore cheap. The thresholds stay an operator decision (D4).

### 4.2 Working-state lifecycle

`lifecycle.py` and `csd_press.py lifecycle` only produce a plan; the code removes nothing. A plan keeps:
- every release, and every state a release was frozen from or continues;
- every state pinned in `STATE_PINS.jsonl` (append-only; a pin needs a reason and a name);
- the index head and any begun intake;
- the last N = 8 working states (PROPOSAL, D5).

Everything else is a candidate. Taking a candidate out of service is a recorded operator decision. On `prof2` the plan
listed 31 states, 23 of them candidates (measured; nothing removed).

### 4.3 The cycle runner and the activation guide (prepared, not activated)

`cycle.py` and `csd_press.py cycle` run one cycle:
1. a lock check with safe recovery;
2. the intake;
3. verification of the new state on this copy;
4. the compaction-due and lifecycle reports;
5. a status file and a log line.

The statuses are OK, FAILED, BLOCKED_FAILURES (after 3 failures in a row, until a person resets it), BLOCKED_LOCK and
VERIFY_FAILED.

Two real cycles ran on the scratch store `prof2`:

| Cycle | Status | Total | Notes |
|---|---|---|---|
| 1 | OK | 271.3 s | the copy was inherited, so the first verification was full |
| 2 | OK | 13.6 s | the intake carried (5.9 s); verify PASS (7.4 s); nothing due for compaction |

The activation guide is `docs/crosscorpus/CSD_PRESS_ACTIVATION_GUIDE_2026-12-15.md`. It covers:
- operator decisions D1–D7: activation, the store location, the joint adoption, the thresholds, N, the seal age and the backup
  rhythm;
- the jobs to schedule;
- monitoring and deactivation.

No scheduled task was created.

## 5. Copy binding, reader qualification and P5 (brief §7, §8)

### 5.1 R4.8

R4.8 came from `d0544cb` (CO.RA.PAN's review: the reader exposes the copy binding status). Its report addendum is in
`508c5ff`. The 7-day seal-age rule for a qualified read is unchanged and is D6 in the activation guide.

### 5.2 Controlled copy

`copying.copy_store` and `csd_press.py copy-store` are the backup, restore and relocation procedure:
- the copy is taken under the source's writer lock, into a new directory;
- the copy state is left out: `COPY_ID`, the binding, the evidence, seals, locks, tmp, and inherited and stale files;
- the copy is then verified in full and gets a new id, its own evidence and its own seal.

A restore to a lost original's path is a new copy, so the same-path restore gap is not worsened. Copies made by other means
are caught where the file system gives a file identity (R4.8); catching every external copy is not promised.

On real stock this was the `full-1` holding copy (§6). Unit test: copy state never travels, and the copy verifies itself.

### 5.3 P5

- **Package build:** each payload file is hashed once; segment objects reuse the `add_segment` digest.
- **Package verification:** the full fixity pass of the store verifier hashes each object once. It reports the objects it
  confirmed (`report_objects`), and any unconfirmed object is hashed against the bag manifest, so independent verification is
  never skipped.
- **A unit test with a tampered object** confirms that verification fails and names the object. Before, a corrupted object
  crashed the forbidden-id check; it is now reported as a problem.
- **Remaining multiple reads, documented in §9.5 of the operation document:**
  - the forbidden-id check reads the `document_id` column of every object (a content check);
  - `verify` reads an object above 1 GiB twice (memory bound).

No archive was transferred externally.

## 6. Durable working state `full-1` for Studies (brief §9)

- **Digest:** the manifest SHA-256 `26eca70b52be8e26c9f9775e5494fe086bf787e6f40da68b794360b734d201c8` was confirmed unchanged on
  the scratch source and on the copy.
- **Protection:**
  - `full-1` is pinned in the scratch store's `STATE_PINS.jsonl`, so the lifecycle plan never lists it;
  - the scratch stock was not removed.
- **Holding copy:** made with `copy_store` at
  `D:\projects\panhispanic_media_corpora\coprepan\csd_interim_holding\full-1\store`, with a `README.md` beside it.
  - 2,402 files and 580.3 MB were copied in 7.1 s; 4 copy-state files were left out.
  - The copy has its own copy id (BOUND).
  - A full verification of `full-1` on the copy gave PASS in 283.5 s (290.7 s in total).
  - The two other states in that store are not verified on the copy.
- **BLOCKED (external): an approved location.**
  - COPREPAN_Session D did not answer in this run.
  - Session_D-Storage answered that it cannot approve a location. It suggested CO.PRE.PAN's own namespace plus a second
    local verified copy, which is what the holding copy is.
  - The holding copy is therefore classified as an **exploratory working state at an interim location, not an approved
    one**. It is on the same volume as the source, so it is not an independent medium.
  - A later move uses the same controlled copy; the digest stays the same.
- **Messages sent:**
  - to Studies (`panhispanic-studies-c2`): path, pin, status and the reader gate (7-day seal; otherwise verify again or open
    `unverified`, which is recorded);
  - to COPREPAN_Session D: the holding copy and the open storage decision.

## 7. Joint contract (brief §10, §12)

### 7.1 Contract 3.3

CPD-0061 now separates four parts, in CO.RA.PAN's wording:
- (a) local take-over: **done**;
- (b) joint status: adopted by CO.PRE.PAN, **awaiting CO.RA.PAN's operator record**;
- (c) validation debt: open, listed;
- (d) productive activation: **not decided**.

The legal reach of withdrawal was not decided.

**Addendum (after the first publication of this report):** CO.RA.PAN's operator authorised the joint adoption in its own
closure brief. CO.RA.PAN pushed D209 (`ADOPTED_JOINTLY_NOT_ACTIVATED`, commit `987a87b75`, read here through git only),
citing CPD-0061. CO.PRE.PAN then made three changes:
- the pin status `DRAFT` → `ADOPTED`, with a `joint_adoption` entry naming both records;
- CPD-0061 part (b) set to **ADOPTED**, with an amendment section;
- STATUS and the indices updated.

The bundle bytes and digest are unchanged; the joint status file lives at the canonical home, outside the bundle. (d) stays
**not activated**, and (c) stays open on both sides. §10 item 2 below now reads as revision 4 only.

### 7.2 Revision 4

- **Adoption readiness:** `CSD_REVISION_4_PROPOSAL_2026-12-15.md` states the readiness of each R4.x.
- **R4.3:** deferred by both sides.
- **R4.9 (new):** canonical binding-file order.
- **Not adopted:** there was no unilateral adoption.

**Addendum 2: revision-4 vectors and the R4.2 reader gate (after the first publication).**

CO.RA.PAN committed its candidate vector file at its canonical home (`52ee197cb`). Our review:
- its copies of our eight R4.5 cases are verbatim (checked by script);
- the named vectors still need data, and R4.2/R4.4 must sit in every read path before adoption (agreed by CO.RA.PAN).

R4.10 (sealed epochs at `provenance/registry/epoch-<kkkk>.jsonl` in store and package; fail closed) is agreed in principle. No
CO.PRE.PAN store has rotated, so the store path changes on adoption without migration.

At CO.RA.PAN's request, CO.PRE.PAN drafted the R4.2 and R4.9 inputs as data in
`docs/crosscorpus/csd_rev4_groups_vectors.json`:
- nine GROUPS cases, two of them accept controls;
- one binding-order case.

Drafting them found the same gap in our own reader: it refused only a GROUPS digest mismatch and a duplicate key.
- **The fix:** `release.groups_problems` now applies every R4.2 rule in `check_release`, and with it in the views, verify and
  the package. `freeze` sorts group keys for every caller.
- **Order rule from revision 4 only:** Studies' `full-1` (Phase II writer) has GROUPS in delivery order. Checked read-only,
  it stays readable at revision 3.
- **Measured:** the gate passes on `full-1`, `q4` and `q13`; the new check costs 0.01 s.
- **Tests:** 248 passed.
- **Commits:** branch `245127c` and `e111dee`.

### 7.3 Reader compatibility

A state of revision 4 records `contract_revision: 4`, and a reader of 3.3 refuses an unknown revision on all three read paths
(vector `unknown-contract-revision`). CO.RA.PAN fixed `verify_release` and `qualify_for_read` accordingly in `feaa51a66`. It
reports 64 tests passed and its full gate not rerun. CO.RA.PAN accepted the vector for all three read paths. The local unit
test is `test_a_revision_3_reader_never_passes_a_later_revision`.

### 7.4 Verbal complex (§12)

`docs/crosscorpus/CSD_PRESS_VERBAL_COMPLEX_INTERFACE_2026-12-15.md` sets out what a press layer compatible with
`corapan3-verbal-complex/v2` would need.
- **Basis:** CO.RA.PAN's `docs/nlp/VERBAL_COMPLEX_V2.md`, read through a haiku subagent, and the five points from Studies.
- **Check made:** the press `TOKEN_BASE` carries the input the layer needs (upos, deprel, head_token_id, lemma, morph). This
  was checked in the code.
- **Limits:** the S8 limitation is stated. There is no implementation, no model run and no scientific rule decided.

## 8. What was touched

- **Preflight:** nothing of Session D was opened for writing, and no lock of its was taken. CO.RA.PAN was reached through
  messages only.
- **Reference repositories:** read only. **Network:** none.
- **Not done** (§16): no productive activation or migration, no acquisition, no new model processing, no HPC jobs, no
  backfills, no external archive transfer, no removal of protected data, no merge into `main`.
- **Native layers:** S8 stays visible and open, and every protected artefact was kept.
- **Locks I moved aside:** only my own scratch writer locks from the q11 and q12 hard exits, kept as
  `.writer.lock.stale-*`.
- **Processes stopped:** only my own first freeze chain (TaskStop), rerun after the order fix.
- **Subagents:** one, the read-only verbal-complex inventory, on haiku.
- **Scratch:** the stores `fq`, `prof`, `prof2` and `full` stay in session scratch and are not durable. The committed evidence
  contains no workstation paths.

## 9. Files and checks

- **New code:** `src/coprepan/csd/lock_recovery.py`, `lifecycle.py`, `copying.py`, `cycle.py`.
- **Changed code:** `release.py` (carry, canonical order), `work_index.py` (schema /2, catalogue batches, binding digest),
  `press_incremental.py` (proven carry, per-segment availability, hard-exit test hook), `store.py` (owner fields in the
  lock), `compaction.py` (`compacted_inputs`, `run_due`), `archive.py` and `verify.py` (P5), `scripts/csd_press.py` (new
  commands `recover-lock`, `compact-due`, `lifecycle`, `copy-store`, `cycle`; `increment --reference-freeze`).
- **Tests:** `tests/test_csd_store.py` and `tests/test_csd_work_index.py` (new tests listed in §2–§5; no new test file, so the
  suite manifests are unchanged).
- **Docs:**
  - new: `CSD_PRESS_ACTIVATION_GUIDE_2026-12-15.md`, `CSD_PRESS_VERBAL_COMPLEX_INTERFACE_2026-12-15.md`, and the
    evidence folder `csd_qualification/phase3_closure/`;
  - changed: CPD-0061, `CSD_REVISION_4_PROPOSAL_2026-12-15.md`, `CSD_PRESS_CONTINUOUS_OPERATION_2026-12-15.md` (§9), and
    `docs/STATUS.md`.
- **Test run (last):** `test_csd_store`, `test_csd_vectors`, `test_csd_work_index` and `test_repository_contract`: **238
  passed** (28.6 s) at the first publication; **248 passed** (34.8 s) after addendum 2 (§7.1).

## 10. What remains (no technical work)

1. **External blocker:** an approved storage location for CSD stores and `full-1`, and a backup on another medium. Session D
   owns that decision (D2, D7).
2. **Joint decision:** revision 4 (R4.1–R4.9; R4.3 deferred). The 3.3 adoption is done (§7.1 addendum). CO.RA.PAN is
   drafting the revision-4 candidate vectors as data (`CSD_REV4_CANDIDATE_VECTORS.json` at its home) for review.
3. **Operator decisions:** D1 (activation), D4 (compaction thresholds), D5 (N), D6 (seal age), and removing lifecycle
   candidates.
4. **Scientific decisions:** S8 (native layer retention); the press verbal-complex rule; the legal reach of withdrawal.
5. **Productive proofs:** the first productive cycle against the live ledger, and a verified restore from the backup medium.
   Both come after D1, D2 and D7.

## 10a. Addendum 3 — text 4.0 adopted jointly, rules integrated, clean baseline (operator brief of 2026-12-15)

**Authorisation.** The operator authorised the joint adoption of text 4.0 in the brief of this date. Earlier in the session the
agent had declined to adopt revision 4 ("up to readiness"), asked, and was authorised.

**Adoption (CPD-0062).** Bundle taken byte for byte from CO.RA.PAN `3c1c190a61b113c839be16e6c2bb7285cbbd2efd` (D211):
`CONTRACT.md` `b02dcde1`, `VECTORS.json` `39b8d351` (unchanged), `VECTORS_REV4.json` `16ebcdaa`; digest
`7150c214ebb0a3717ad2b19b9eeb51949b7c358ad48a177aca43aa986aed4f33`. The pin is `ADOPTED`, `revision` 4, `vector_set` 4,
`activated: false`; 3.3 (`38a5128e…`) is `previous_revisions[0]`. The earlier digest `cdf736a6…` is void. The diff to the
previous candidate was checked: only the two agreed sentences.

**Integrated in `src/coprepan/csd/`** (new module `relations.py`; changes in `identity`, `store`, `spec`, `release`, `verify`,
`views`, `archive`, `withdrawal`): revision semantics (3 or 4; 5 refused in `check_release`, verify, connect, `check_seal`);
R4.2/R4.9 groups; R4.4 relation targets (FAIL, no seal); R4.5 declared references (frozen in the spec, checked by verify, by
the reader itself because an old PASS seal survives a withdrawal, never packaged, "undeclared" is never a pass); R4.8 copy
binding; R4.10 sealed epochs at `provenance/registry/epoch-<kkkk>.jsonl`, ordered by parsed k, fail-closed.

**Conformance qualification (measured).**
- `VECTORS_REV4.json` through the implementation as tests: reference cases (8, bundle equals our drafted file), groups cases
  (9), binding order (1), relation target cases (3), epoch cases (4), reader cases (unknown revision 5 refused in four paths;
  revision 4 accepted; references undeclared; withdrawn references never pass, with a spec-declared reference through verify,
  connect, reduced reading and `package`), copy cases (3: covered by `test_a_byte_copy_of_a_verified_store_is_not_verified`
  and `test_the_controlled_copy_never_carries_copy_state_and_verifies_itself`; not separate new tests). Plus spec declaration
  tests (invalid rule, column, table, layer refused; revision 4 recorded; revision 3 with references refused).
- `test_csd_store`, `test_csd_vectors`, `test_csd_work_index`, `test_repository_contract`: **264 tests, all passing** after
  the CPD-0062 header fix (one failure, a missing section in the new record, was fixed).
- **Read-only on real stock** (the preserved copy of `full-1`; no verify, no writer, nothing written): the three states
  `full-1`, `full-1-core-subset`, `full-1-ner-all` — revision 3, 29,633 documents, `check_release` no problems, **R4.4: 2,552
  relation rows read, no finding**, references undeclared, registry check clean. 12.4 s for the first state, 3.5 s each for
  the others. The real states were not verified under the new rules (verify writes evidence).
- **Full `tests/` suite (result added 2026-12-16):** **2,672 passed, 15 skipped, 0 failed** (848 s). The skips are environmental
  or registry-state (candidate tools not installed, no symlink permission, already-applied proposals). Timing: the run was
  started on the worktree before `CPD-0062` and the documentation edits of this addendum were written, so its collection did
  not include `test_decision_record_header[CPD-0062]`. That test failed once on the first version of the record (missing
  `## Context`, `## Decision`, `## Alternatives considered`, `## Not decided here`); after the fix the four-file run
  (`test_csd_store`, `test_csd_vectors`, `test_csd_work_index`, `test_repository_contract`) passed, and
  `test_repository_contract` alone passed (140). The full suite was **not** re-run on commit `659c8c8` itself; the code,
  tests and bundle were unchanged by the later documentation edits.

**Clean baseline.** Dev releases incl. `full-1` are temporary; the release history starts without a predecessor; scientific
results stay preserved; storage integration and cleanup are coordinated separately. Done here: the activation guide (§0, D3,
D7), CPD-0062, the holding README (not preserved). **Not done, not authorised:** any migration, deletion, activation,
merge. `references` in the press spec are to be declared at the baseline start (no `spec_change` then).

**Open for CO.RA.PAN (interpretations, not requests to change their code):** (1) §10 package prefix versus R4.10 store epochs
at the same path (resolved here by the package payload marker `CSD_RELEASE.json`); (2) R4.4 skipped for SUBSET packages.
**Studies** reported on its side (commit `620d7ea`, not merged): its reader applies text 4.0, reads `full-1` as QUALIFIED/BOUND
from the evidence register and does not read the seal file (a proposal), so the register alone decides.

## 11. Closing states

- **Report published on `main`:** yes, as a documentation-only commit via `scripts/publish_run_report.py`. That is not a
  merge; the publication commit is named in the session's final message.
- **Changes committed:** yes, on `arch/crosscorpus-dataset`.
- **Merged into `main`:** no, as the brief forbids.
- **Pushed:** the branch, yes; `main`, yes, fast-forward and report only, as §15 authorises.
- **Worktree removed:** no. It is kept with its branch for the joint adoption and the open blockers.
