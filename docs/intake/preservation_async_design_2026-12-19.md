# Asynchronous preservation and the finalizer's I/O: architecture, qualification, activation prerequisites (2026-12-19)

Status: **implemented offline, qualified offline, not activated.** No plan names `intake-controller/6` with the worker, no scheduled
task is registered, no worker process was started on the workspace store, nothing was requested from any publisher, and nothing was
read from or written to the PRESERVATION share by this work. Decision record: [CPD-0065](../decisions/CPD-0065_asynchronous-preservation-worker-and-finalizer-reads.md).
Supersedes in part [the design of 2026-12-18](preservation_async_design_2026-12-18.md) (its stage 1 stays the fallback route; its stage 2
"proposal" is what this document implements, with receipts instead of a second ledger writer).

## 1. What was measured and what it asks for

`in7-20261218-24h` (`docs/intake/wave_in7-…_accounting_*`; run report `docs/agent-runs/2026-12-17_coprepan-source-qualification-adaptive-repair-targeted-intake.md`):

| measured in in7 | value |
|---|---|
| preservation per pack on the slow share | 28 to 35 s (2 to 3 s before the share slowed), about 260 ms per small file, 3.7 to 5.1 MiB/s |
| the preservation phase of a cycle | 157 to 269 s in cycles 1 to 7, 1,620 to 3,356 s in cycles 8 to 13 |
| the wait before the first request | cycles 9, 10, 11: 5,083 / 5,874 / 4,751 s, no item request (15,708 s = 4.4 h of the 24 h wave) |
| the backlog | 512 packs by 08:09, produced in CO.RA.PAN's quiet window 01:15 to 07:45 (no transfer allowed) |
| pack production | 912 packs a day, median 86 KB, peak 117 an hour |
| the finalizer | about 3 h, no per-stage timing (the cause of the 3 h is **not determined**; about 40 min were estimated for the share part) |

Stage 1 of the 2026-12-18 design (`/6` with the catch-up in the idle tail) removes the wait before the first request but keeps the
controller as the process that does the share I/O: when the idle tail is short, or the pending bounds are reached, acquisition and
preservation still compete, and `_finish_open_packs()` and the in-cycle step 3 could still preserve synchronously.

## 2. Architecture

```
 acquisition (controller)                      worker (own process)                     controller again
 ------------------------                      --------------------                     ----------------
 fetch -> seal pack -> ledger:                 inbox/<pack>.json  --promote 2x-->      receipts/<pack>.json
 RAW_VERIFIED, PRESERVATION_PENDING            (PRESERVATION root) --re-read both       (worker wrote it; the pack is
 -> inbox/<pack>.json (hand-over, local)        masters past the client cache-->        now only a receipt)
                                                                                         apply_receipts: verify locally,
                                                                                         ledger: RAW_PRESERVED
                                                                                         -> derive (identity tables)
                                                                                         -> unit published when all 2xx
                                                                                            items of the run are preserved
```

* The **controller stays the ledger's only writer** (CPD-0009 §2, CPD-0037: one writer per workspace, `@writes_workspace`). The worker
  never opens the ledger, never takes the workspace's writer lock, and never writes a table of the acquisition (a test fails if
  worker-side code names `.ledger`, `Ledger(` or `pending_pack_ids`). This is option B of the sister session's design
  (`COPREPAN_Dataset_Korrespondenz`, D-W1), adopted instead of a ledger with several writers.
* The share I/O (promote pack and index, re-read both masters past the cache, `verify_master`) is **the same code** as before
  (`preservation.promote`, `verify_master`), run by the worker; fixity, provenance and backup rules are unchanged. A receipt says what
  was done and read back (`target_id`, per master `relative_path`, `sha256`, `size_bytes`, `manifest_sha256`, seconds, `verified_by`).
* The controller **applies** a receipt only after a local check (`_receipt_problem`): the sealed pack in the workspace still verifies
  and is the pack the receipt names, the master digests equal the sealed object, and the manifest copy the worker bound in the local
  cache says the same. A receipt that does not match goes to `rejected/` (never deleted) and the pack is back in the worker's queue.
  An optional share cross-check (`root=`) exists and is **off** (D-W3: more contact for no new fact; the worker has already re-read).
* Processing and the CSD take-over see no difference: `RAW_PRESERVED` is the ledger state they read, and the existing derivation
  (`canary_driver._derive`, identity extraction and labels with `trust_local_copy`) runs on the pack after the apply. The scientific
  release rules (units only for runs whose 2xx items are all `RAW_PRESERVED`, never rewritten) are unchanged. **No scientific
  preprocessing of an unsecured original happens in the regular path.**

### 2.1 Ownership of every mutable file

| path (under the workspace) | writer | reader | rule |
|---|---|---|---|
| `ledgers/preservation.jsonl` (hash chain) | controller only | everyone | `ConcurrentAppend` on a stale head, unchanged |
| `work/preservation_worker/inbox/<pack>.json` | controller (`handover`, exclusive create, idempotent) | worker | same bytes → "present"; other bytes → `HandoverConflict` |
| `work/preservation_worker/receipts/<pack>.json` | worker (exclusive create, after the re-read) | controller | never overwritten; the controller moves it, never edits it |
| `work/preservation_worker/applied/`, `rejected/` | controller | operator | a move that never replaces (numbered suffix on a collision) |
| `work/preservation_worker/status.json` | worker | controller, operator | heartbeat, hourly budgets, last step, refused packs, cache state; atomic replace |
| `work/preservation_worker/STOP` | operator (`preservation_worker.py stop`) | worker | the loop ends after the pack it is on |
| `work/preservation_worker/.writer.lock` | worker (lifetime lock of the worker's own directory) | — | one worker at a time; ends with its process |
| `cache/preservation_manifests/<target>/…` | worker and controller | both | derived state; unique staging name, atomic replace, never evidence |
| outage spool | worker (`spool_held`, no workspace lock) | `drain` | unchanged rules (floor 20 GiB, cap 10 GiB) |

`recovery.NOT_THE_ACQUISITIONS` is unchanged; `work/preservation_worker/` is under `work/`, a writer of its own that `diagnose` and
`repair` do not touch. Session E's readers do not read it (their confirmation of 2026-12-19).

### 2.2 The controller in `intake-controller/6`

* **Cycle start**: no share I/O. `_worker_pass(max_seconds=PRE_CYCLE_SECONDS=45)`: seal open packs (local), `reconcile` (enqueue the
  pending packs **of this intake's outlets**, settle inbox entries whose pack is no longer pending), apply receipts (chunks of 10) and
  derive. The pass is bounded; what does not fit is left for the idle tail. The pass is recorded in `state["worker_pass"]` and the
  time in `state["pre_cycle_seconds"]`, so the wait before the first request is visible, not silently consumed (the cache warm-up is the
  worker's own hourly budget, no longer part of the cycle).
* **In the cycle** (`intake_adaptive.cycle` step 3): `seal_for_worker` = seal + reconcile + `RAW_VERIFIED` + `PRESERVATION_PENDING` +
  hand-over; no promote, no derivation of an unsecured pack.
* **Idle tail**: poll the receipt directory every 30 s (cheap listing), apply and derive, publish units after each apply step (a unit
  is published once all 2xx items of its run are preserved, never rewritten); a full pass every 300 s.
* **Pending bound reached** (the "mutual stall" of the previous `/6`): the held branch no longer sleeps on a backlog only the same
  controller could reduce. It re-runs `_worker_pass(until=now+240 s, inline_if_dead=True)`: with a worker alive the receipts are
  applied (the worker reduces the backlog while the bound blocks new acquisition); without one the controller falls back to the
  bounded inline catch-up of stage 1, so the stall cannot be permanent either way.
* **No worker alive** (`worker_alive`: a try-lock on a new descriptor of the worker's lock file, so a second process and a same-process
  holder are both seen): `inline_if_dead` keeps the stage-1 behaviour (inline catch-up in the idle tail, bounded). The worker is a
  strict improvement, never a new single point of failure.
* **Start, drain, finalize**: start only seals; `drain` applies, derives and waits for `derive_backlog` as well; the finalizer seals,
  applies and derives, and has a new check `every_applied_pack_is_derived`.
* `_finish_open_packs()` and the in-cycle step 3 no longer call `preserve_pack` for `/6` plans (a test counts promotions made by the
  controller: **0** with a worker, at start, in cycles and at finalization). `/5` plans take the old path unchanged.

### 2.3 Failure matrix (each row has a test unless marked)

| situation | behaviour | test |
|---|---|---|
| worker killed after promote, before the receipt | nothing lost; the next step finds the masters present (idempotent `promote`) and writes the receipt | `test_a_step_killed_after_the_promotion_loses_nothing…` |
| controller killed after the ledger write, before the hand-over | the next pass's `reconcile` enqueues it (the inbox follows the ledger) | `…died_between_ledger_and_hand_over…` |
| receipt applied twice / inline route and receipt for one pack | applied once; the second is moved to `applied/` as `already` | `…duplicate…` |
| receipt for a changed or damaged sealed pack, or with other digests | moved to `rejected/`, pack back in the queue, nothing preserved | worker tests |
| receipt file being written / locked (Windows) | `_read_settled` retries; "busy" is not a verdict; no pack is refused for it | two-process test |
| share away or back-off | the step ends (`target_unavailable` / `io_error`), the pending packs are spooled by `spool_held`, the gate waits; the controller keeps acquiring | `…share_away…` |
| CO.RA.PAN quiet window, `PAUSE_IO`, slow share | `hold()` ends the step with its reason, spools without contact; resumes after | `…quiet_window_hold…` |
| content refusal of a pack | recorded in `status["refused"]`, skipped, counted; an operator clears it | worker tests |
| worker restart | budgets and the cache state are in `status.json`; none is lost or doubled | `…hourly_budget_and_warm_up_survive_restart` |
| two worker processes | the second is refused at once (`WorkspaceBusy`) | CLI test (lock refused), two-process test |
| a pack of another outlet or a deferred qualification pack | not enqueued (`reconcile(outlets=…)`) | `…pack_of_another_outlet_not_taken` |
| derivation refused by the share gate | `derive_backlog`, `drain` waits, then PASS | `…derivation_refused…` |
| acquisition blocked (pending bound) while preservation allowed | worker reduces the backlog; controller applies; or inline fallback | `…pending_bound_stall…` |
| clean disarm | `drain` waits for `derive_backlog` and receipts; finalize PASS | `…controller_with_worker_makes_no_promotion_even_at_finalize` |
| power failure of the workstation | **not qualified** (as for the rest of the workspace: processes killed, no power failure) | — |

### 2.4 Defects the two-process test found in the first version, now fixed

The worker re-preserved the same packs forever (30 receipts for 8 packs) because the inbox entry stayed after the apply; a freshly
written receipt was refused as unreadable on Windows; a move could overwrite an earlier filed record. Fixed: `apply_receipts` moves
the inbox entry to `applied/<pack>.inbox.json`; `_read_settled` retries transient open failures; `_move` never replaces.

## 3. Verification and I/O of the finalizer

The finalizer (`intake.finalize`) is unchanged in what it **proves**: every master is read back on the share and its hash compared
(that read is the fixity step and stays; no existing record can replace it, because a record made earlier is not the read now), the
local audit, the ledger and the unit reconciliation. It changed in how often it reads:

| read before | now | shown by |
|---|---|---|
| `fetch_records` scan of the **whole workspace**, three times (verification, used-from-evidence, reconcile) | one scan **scoped** to the intake's outlets and UTC days, cross-checked with the ledger's `DISCOVERED` `details.run_id`; a contradiction falls back to the whole workspace and the receipt says so (`records_scope`) | `test_finalizer_io.py` (scoped = whole; fewer packs opened) |
| ledger replayed several times | one `Ledger` and one `states()` | same |
| `content_index` resolved per `open_preserved_pack` | resolved once and handed in (`cache=`, a sentinel keeps the old default) | same |
| every unit's packs re-scanned by `reconcile_units` and `publish_units` | only the intake's packs; each sealed pack scanned once per call | same |
| no timing | `stage_seconds` per stage in the receipt (`records_and_ledger`, `bodies_read_back`, `recovery_diagnosis`, `budget_accounting`) | same |

**Not changed, on purpose.** The local audit of all W workspace packs by `diagnose` (the subagent's analysis ranked it a main cost) is
kept: CPD-0037 makes the finalizer's audit a stated rule, and replacing it by the incremental check state is **decision D-F1 for the
operator** (proposal: the finalizer takes the incremental check's verified state for packs older than the run and re-hashes only the
run's own packs and a rotating sample; the weekly full audit stays). No evidence is reused beyond its valid scope in the implemented
changes. **No measurement of the real 3 h exists**: the per-stage timing in the receipt of the next intake will show where it goes;
until then the reduction is a count of reads (offline), not seconds.

**Body-less packs** (the finalizer fix of 2026-12-18): `tests/test_finalizer_bodyless.py` shows six cases: a pack of only failed answers
that was never promoted passes and is counted; a mixed pack is promoted and counted by its body; a mixed pack that is only pending is a
FAIL (not mistaken for body-less); a promoted pack whose master or manifest was removed is a FAIL; a missing index is a problem; a
**damaged** all-failed pack makes `finalize` raise `PackTornTail` naming the pack (loud, never a silent PASS, but an exception rather
than a structured FAIL receipt; turning it into a FAIL receipt is a small follow-up, not done).

**Pack size and release granularity.** A unit is per run (`exchange/v1`, unchanged): one pending pack of a run blocks that run's unit
only. Publishing after every apply step (implemented) shortens the time a finished run waits. Splitting units per (run, outlet) would
need Session E's agreement and a schema change; Session E answered (2026-12-19) that the per-run unit is enough and asked **not** to
split. Pack sizing is the acquisition's (median 86 KB): a larger pack would reduce per-file overhead on the share (about 260 ms per
small file) but raise the cost of a failed promotion; not changed.

## 4. The 70 qualification fetches

They are `PRESERVATION_PENDING` packs of the qualification runs (outlets partly outside the intake plan, deferred class, about 131 MB
in the spool). Path, unchanged in principle: `canary_driver preserve-deferred` on a **weekday outside the quiet windows** with a
passing backup and the share gate open (CPD-0036, at most 200 packs an hour); the worker does **not** take them (`reconcile` enqueues
only the intake plan's outlets), so a regular intake cannot move them by accident. After they are `RAW_PRESERVED` and verified, one
`exchange/v1` unit per qualification run (qa-1, qa-2, qr-1; older canary runs only if fully preserved) goes to Session E. Session E
confirmed (2026-12-19): closed per-run units, **no unit is written yet**; the unit builder, its schema and the authorisation field are
theirs to propose, because `DOA-2026-12-17-1/-2` are outlet authorisations, not DIA intake authorisations (whether the regular
admission matches them is **not verified**). No re-fetch of any qualification article is needed or planned.

## 5. Offline qualification

### 5.1 Tests (real code; temporary directories; the "share" is a local directory; virtual clock where time matters)

| file | what it shows |
|---|---|
| `tests/test_preservation_worker.py` | receipts instead of ledger writes; apply without the share; killed step; held/away share; refused content; mismatching receipt set aside; worker never reads the ledger |
| `tests/test_intake_async_preservation.py` | the whole controller with the worker on a virtual clock (30 s a pack): `/5` first request waits ≥ 6 × 30 s, `/6`+worker ≤ 45 s and **0 promotions by the controller**; pending-bound stall lifted; restarts and duplicates; share away; quiet window; derivation refused; two real processes on one workspace |
| `tests/test_finalizer_io.py`, `tests/test_finalizer_bodyless.py` | §3 |
| `tests/test_preservation_worker_cli.py` | `scripts/preservation_worker.py`: status, step, run, stop, busy lock refused |
| `tests/test_simulate_preservation_modes.py` | the comparison model below is deterministic and reproduces in7's loss |
| `tests/test_deferred_preservation.py` (time-of-day) | see §5.3 |

### 5.2 Comparison of the three modes (model, `scripts/simulate_preservation_modes.py`; **not a production measurement**)

Conditions of in7: 30 s a pack on the slow share, 512 packs produced by the cycles of 01:00 to 08:00 (the share closed 01:15 to 07:45),
119 packs over the other 17 h (estimated from the 157 to 269 s preservation phase of cycles 1 to 7), 900 s paced acquisition per
cycle (assumed), 200 packs an hour, a 300 s share failure at 10:00 (assumed), 3 s local apply and derivation per pack (assumed).
Packs come from acquisition: a lost request makes no pack.

| 24 h, slow share | `/5` | previous `/6` (idle tail) | `/6` + worker |
|---|---|---|---|
| longest wait before a first request | 6,000 s | 0 s | ≤ 45 s (bounded) |
| cycles with a wait > 120 s | 4 | 0 | 0 |
| acquisition lost | 1,800 of 20,700 s (cycles 9 to 11 of the model) | 0 | 0 |
| packs sealed in 24 h | 609 | 630 | 630 |
| peak pending after a cycle | 511 | 511 | 481 |
| pending below 50 from (after 08:00) | 12.3 h | 13.0 h | 11.0 h |
| pending at the end of the day | 0 | 0 | 0 |

**Calibration check:** the model's `/5` first-request wait of 6,000 s (200 packs × 30 s) against the measured 5,083 / 5,874 / 4,751 s
for 144 / 200 / 169 packs; three to four cycles lost against three measured. **Reading:** the worker's gain is not a faster pack (30 s is
30 s) but that acquisition never waits for it, that the backlog is worked off from the moment the gate opens (not only in the idle tail:
11.0 h against 13.0 h), and that `/5` reached its clearing time only by giving up acquisition. On a healthy share (3 s a pack) `/5`
waits 600 s in three cycles and loses no acquisition; the worker still removes the wait, the clearing is 9.0 h against 10.0 h and
11.0 h. The model does **not** include concurrent scientific processing (a separate reader of the units) and does not model the share's
real variance; the real-code tests cover mechanics, not the production load.

### 5.3 The time-of-day test

`test_deferred_preservation` failed in the final full suite of the previous run when it ran in the quiet window: `preserve_deferred`
built its `ShareGate` on the wall clock while the rest of the function used the passed clock. The fix is one line
(`ShareGate(..., clock=lambda: now)`), plus a new test that pins both the quiet window and a weekday midday by an injected clock. The
suite was run at fake clocks 03:00 and 12:00 (15 passed each); the unfixed code failed at 03:00. It is not re-run "in daytime".

## 6. What the architecture does not claim

* No production proof: the worker has never run on the real share; its gate composition (`scripts/preservation_worker.py`) is tested
  against local directories and a pause file.
* The 28 to 35 s per pack are assumed unchanged by moving them to a process of their own; whether the share serves a single stream
  better or worse beside the intake's reads is **pending production proof**.
* Remaining dependencies: the controller still needs the share for the derivation read (`read_root`, a non-transfer guard: the persisted
  back-off and a degraded share hold it, `PAUSE_IO` and the quiet window do not); the finalizer still reads every master of its intake
  on the share; a unit still waits for **all** 2xx items of its run to be preserved.
* D-F1 (the finalizer's local audit) is open and needs an operator decision.

## 7. Storage contract

**No change to the storage contract.** The new layout `work/preservation_worker/` (inbox, receipts, applied, rejected, status, STOP,
lock) and the two keys `applied_from_receipt` and `verified_by` in the details of a `RAW_PRESERVED` transition are additive; the
ledger's record format and hash-chain semantics are unchanged (the keys are free-form details; Session E's reader needs no change and
asked to be told when the first transitions with the new keys are written: **that happens only at activation**; offline tests wrote
them only into temporary workspaces). Flagged for a separate decision, **not** done: replacing the finalizer's local audit (D-F1).

## 8. Runbook (prepared; nothing is scheduled)

* `python scripts/preservation_worker.py status`: local reads only (queue, receipts waiting, alive, last step, refused, cache state).
* `python scripts/preservation_worker.py step --max-packs 50 --max-seconds 600`: one bounded step now, through the same gates as the
  controller's inline path (share back-off, CO.RA.PAN's observation, quiet windows, `PAUSE_IO`, RUNTIME floor, `catch_up_packs_per_hour`
  200, trickle throttle). Ends at the first gate that holds and spools the pending packs without contact.
* `python scripts/preservation_worker.py run --interval-seconds 30 [--idle-exit-seconds N] [--max-seconds N]`: the worker process.
  `stop` writes the STOP file (`stop --clear` removes it). A second worker is refused.
* **Not registered as a scheduled task.** Starting it, and registering a task for it, are operator decisions (D-W5) and belong to the
  activation of the next intake; the sister corpus is told by the existing share signals, not by a new channel.
* If the worker is dead or absent, a `/6` controller falls back to the bounded inline catch-up; a `/5` plan never uses the worker.

### 8.1 Regular operation without VS Code (prepared 2026-12-19, nothing started, nothing registered)

* `scripts/preservation_worker_supervisor.py start|supervise|stop|status`: the worker as a process of its own (detached, no console, `pythonw`
  where there is one), one instance only (a second supervisor, or a worker whose supervisor died, is refused, exit 3), restarted after a crash
  with a bounded backoff (10 s doubling to 300 s; given up after 8 falls in a row), its log under `work/preservation_worker/supervisor/`.
  A standing STOP file is refused at start (a worker started under it would end at once) unless `--clear-stale-stop` and nothing is alive.
* `scripts/install_preservation_worker_task.ps1` (`-Plan` default, `-Install`, `-Uninstall`, `-Status`): the logon task that would keep the
  supervisor alive; **written, not run**; registering it is D-W5. It has no repeating trigger on purpose, so that a disarm is not undone.
* `python scripts/preservation_worker.py readiness [--phase pre-arm|post-disarm] [--expect-task absent|present]`: PASS / FAIL / INFO per
  prerequisite (worker and supervisor not running, no STOP file, inbox and receipts empty or accounted, roots and the RUNTIME floor, the
  gates' state, the task, no process holding the workspace lock, no unfinished intake); local reads only, the share is never resolved.
* **Arm, in this order:** `readiness --phase pre-arm` all PASS; `preservation_worker_supervisor.py start` (waits until the worker holds its
  lock); `status` shows the worker alive; only then `intake_operator.py start` (the controller's first cycle).
* **Disarm, in this order:** the controller drains (applies, derives, waits for `derive_backlog`) and finalizes PASS and is disarmed;
  `preservation_worker_supervisor.py stop --intake ID --require-drained` (STOP file, wait for the end, confirm that no process holds a lock,
  inbox and receipts empty, exit 2 otherwise; refused while the intake is not finalized); `readiness --phase post-disarm`. The worker is
  stopped last: without it a `/6` controller only falls back to the inline catch-up, so nothing is lost either way.
* Measuring the gain: `python scripts/measure_async_gain.py --intake ID` (offline, read-only) from the intake's own records: the wait before a
  first request per cycle and its maximum without cycle 1, `pre_cycle_seconds`, the controller's promotions (ledger transitions without
  `applied_from_receipt`), the worker's promotion seconds, the backlog at the end, the finalizer's `stage_seconds`, and the criteria of §9 as
  PASS / FAIL / NOT_MEASURABLE. The in7 baseline it compares with (5,874 s, 15,708 s, "about 3 h") is the figures of §1, labelled; every one is an
  argument. Session E's reader (criterion 6) stays NOT_MEASURABLE unless the operator states it.
* A worker killed in the middle of a step now keeps what it had spent of its hourly budget (the status file is written after every pack).

## 9. Preparing the next production proof (not started)

The next intake `in8` is derived from `in7` and names `intake-controller/6` (`scripts/derive_intake_plan.py --controller intake-controller/6`,
added and tested today; **no plan was written**), under a **new** DIA authorisation record written once with the plan's digest; the operator starts the
worker explicitly before the intake. Acceptance, to be read from the run's own records:

1. no cycle waits more than 120 s before its first request except cycle 1; `state["pre_cycle_seconds"]` shows it;
2. the controller made **0** promotions (`worker_pass` route recorded; `catch_up` empty unless the worker was absent);
3. the receipt carries `stage_seconds`, so the finalizer's time is known by stage (the first real answer to "where do the 3 h go");
4. the backlog at the end is below one hourly budget and `derive_backlog` is empty;
5. every `RAW_PRESERVED` of the run has `applied_from_receipt`, `verified_by`; the ledger chain verifies; `diagnose` is clean;
6. Session E's reader is run against a copy first.

Prerequisites before a new targeted wave: an operator decision on activation; D-F1; the structural flag for regional general dailies and
the Cuban exile/weekly profile separation of [CPD-0064](../decisions/CPD-0064_operator-decisions-on-the-fourteen-new-sources-and-source-profiles.md)
(not implemented); the 70 qualification fetches secured (a weekday) if their units are wanted; Session E's unit builder and
authorisation field; a weekday or a window the operator chooses.

## 10. Open decisions

| id | question | state |
|---|---|---|
| D-W1 | receipts (controller the only ledger writer) or a multi-writer ledger | **adopted** receipts (option B); no ledger contract change |
| D-W2 | worker budgets | **implemented** as the resource policy's (`catch_up_packs_per_hour` 200, `cache_warm_reads_per_hour` 1200), counted in `status.json`; no new policy version |
| D-W3 | compare manifests on the share when applying | **off** (the worker re-reads past the cache; the local check and the cached manifest copy are compared) |
| D-W4 | unit granularity | **per run, unchanged** (Session E, 2026-12-19); publish after every apply step |
| D-W5 | scheduling of the worker, telling CO.RA.PAN | **open**, an activation step |
| D-W6 | a timing-only phase 0 first | **superseded**: `stage_seconds` and `pre_cycle_seconds` are in the receipt and state of the next intake |
| D-F1 | replace the finalizer's local audit by the incremental check's state | **open**, operator (CPD-0037) |

## 11. Collaboration

Credit: the worker's module, its tests and the option-B design are adapted from the sister session (`COPREPAN_Dataset_Korrespondenz`,
branch `perf/preservation-worker-2026-12-18`, uncommitted there at the time); their worktree was read and never modified, and they were
asked not to merge it in parallel. Session E answered the three questions (units per run, no unit yet, no objection to the layout,
ledger hash semantics unchanged). The CSD session is not affected: no CSD file or contract is touched.
