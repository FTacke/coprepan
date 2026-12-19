# 2026-12-19 — CO.PRE.PAN: receipt takeover and technical derivation of the intake controller /6, 10 to 20 times cheaper per pack (Session D)

```text
Status:              PARTIAL. The optimisation is implemented, tested, measured offline and **merged into `main`** (after `in8` was closed early by the operator's order, finalised and disarmed:
                     c376ace). It has no production proof yet: the next wave (`in9-20261220-48h`) is to be it, by the operator's order; the proof is the comparison with `in8` made in that wave's report.
                     It does not claim: that the backlog of a production wave stays near zero under it (expected from the measurements below, not measured in production); that the whole
                     controller process stays at its size (only the ledger view was measured: 16 to 50 MiB, section 7.4); that the share's marker reads (two fewer per pack) save the time counted for them.
run_started_at:      2026-12-19 (Europe/Berlin), while `in8-20261219-72h` was running; first clock reading kept
run_ended_at:        2026-12-19, see the commit
timezone:            Europe/Berlin
Kind:                profiling + implementation + offline qualification + documentation
EXTERNAL_API_USAGE = NONE. Publisher requests: NONE. PRESERVATION share: not read, not written. RUNTIME workspace of the running wave: read only (ledger, identity tables, labels, 24 to 72 pending
                     packs copied to a temporary directory; every write went to `C:\Users\Felix Tacke\AppData\Local\Temp`). No process of the wave was touched; the primary checkout was not changed.
Branch / worktree:   perf/receipt-throughput-2026-12-19, worktrees/coprepan/receipt-throughput (from main 9ba4869, the frozen baseline commit of in8)
```

## 1. Brief

`CO.PRE.PAN – Performanceoptimierung der Receipt-Übernahme und technischen Ableitung` (given in German, while `in8` was armed): find the real bottlenecks of applying receipts and deriving in the
controller from the runtime evidence and targeted profiling; check which incremental index, cache and evidence strategies of CO.RA.PAN and the shared CSD/storage architecture can be reused;
optimise so that receipt takeover is permanently faster than the making of new packs, with a throughput reserve and without repeated full scans; qualify on isolated copies with growing ledger and pack
stocks (throughput, backlog, latency, time to the first publisher request, unit availability, recovery, idempotency). Limits: backup, fixity and scientific requirements unchanged; no competing ledger
writer; no write to the running production stock; no publisher request; no merge to `main`, no activation, no change to the frozen wave.

## 2. Result

| | before (`main` 9ba4869) | after (this branch) |
|---|---|---|
| one full controller pass, 24 receipts, 412,268 ledger records | 92.5 s (3.85 s a pack) | **5.6 s** (0.23 s a pack) |
| the same at 824,537 / 1,649,075 records (synthetic growth) | 138.7 s / 229.5 s (5.78 / 9.56 s a pack) | **7.0 s / 10.1 s** (0.29 / 0.42 s a pack) |
| 72 receipts, 361 articles | 277.4 s (3.85 s a pack) | **32.6 s** (0.45 s a pack) |
| a pass with nothing waiting (the idle tail's cost every 30 s to 5 min) | 4.7 s, 9.3 s, 18.4 s | **0.0 s** |
| replays of the 190 MB ledger per pass | one per pack (26 for 24 packs) plus two for the pending list | **one per process**, then incremental |
| applied per cycle in `in8` | 2, 10, 10 of about 60 made (pass 40 to 96 s; backlog 57, 120, 181) | by the measurements: all, in the waits of the cycle |

The cost grew with the workspace in the old path (3.85 s to 9.56 s a pack from 412,000 to 1.65 million records) and does not any more (0.23 to 0.42 s, the one replay included).

## 3. Where the time went (measured, profile of the baseline, 24 packs, 118 s under cProfile)

`Ledger.__init__` 26 calls, 76 s (65 %); `IdentityTables.__init__` 48 calls, 41 s; the 58 MB chained label table read for every pack (about 0.7 s each); `apply_receipts` itself 6.9 s;
derivation proper about 1 s. The receipt check, the manifest checks and the derivation are not the cost: **the same append-only files were read again for every pack** (five ledger replays,
two identity reads, one label read, two reads of the target's identity marker on the share per pack). The sealing of the cycle's 60 packs replayed the ledger per pack as well, in the controller's own
cycle time. The measure `PRE_CYCLE_SECONDS`/`APPLY_CHUNK` could only have moved the wait before the first request, not the backlog. Details: `docs/intake/receipt_throughput_2026-12-19.md`.

## 4. What was done

Reused, not rebuilt: `Ledger.refresh()` (the writer's incremental, chain-checked view; already used by the acquisition path), the `RequestLog` and `DateIndex` pattern, `ManifestCache`. The CSD work index
(SQLite cursor with block digests and rotating prefix verification) was read and its principle taken over where it applies (the periodic full re-verification); its persistent store was not needed for one
long process. Added, all as optional parameters whose default is the old behaviour:

1. `Ledger(track_state=)`/`tracked()` and a pending-pack lookup instead of a second pass over all records.
2. `core_pipeline.LedgerCache`: one ledger view per controller process; each append checked as at opening; a shorter or non-continuing file refused or resynced only to what a fresh replay accepts; a torn
   tail raises; **a full replay from scratch every 600 s, compared with the view**, finds a changed earlier record (`LedgerViewChanged`); the finalizer still opens a fresh ledger.
3. `canary_driver.DerivationSession`: ledger, identity tables, label table and manifest cache read once per pass; reset after a failed pack.
4. `apply_receipts`, `seal_for_worker`, `publish_units` on the same view; `_apply_and_derive` returns at once when nothing waits and honours the pass's time budget (packs not reached go to `derive_backlog`).
5. **The pacing waits do the work** (`intake.pause`, `Environment.idle_work`): a wait of at least 2 s applies and derives what stands, until 1 s before its end. This is the reserve: see section 5.
6. `scripts/measure_receipt_throughput.py`: the repeatable measurement on an isolated copy (`prepare`, `time`, `compare`; read only on the source).

Not changed: the receipt format, fixity, backup, the storage contract, stage E, exchange units, `PRE_CYCLE_SECONDS`, `APPLY_CHUNK`, any protection or request limit, plans, policy, holds.

## 5. The throughput reserve

At 0.45 s a pack the 45 s start pass takes about 90 packs; a cycle makes 60 to 65. That is 1.4 times and **not** the reserve. The reserve is the controller's own waiting: in the request log of `in8` (read only) the
gaps of at least 2 s between requests sum to 1,985 s, 1,660 s and 1,660 s of the 3,100 s request phase of cycles 2 to 4 (53 to 62 %, an upper bound: it includes the controller's own work between requests); a cycle
needs 29 to 39 s to derive its packs: more than 40 times. The work in a wait never delays a request by more than the pack it began inside the 1 s margin (about 0.5 s), and the origin intervals are minimums.

## 6. Qualification (offline)

* `tests/test_receipt_throughput.py`: 30 tests, each under about 3 s. The new path writes **byte-identical** ledger, identity tables, label table, layer store and applied receipts to the old per-pack path (eight packs
  with a channel document, a repeated URL with the same body and one with a new body); `tracked()` equals the old scan; the cache sees what another ledger object appends, a cut file (resync), a torn tail (raises), a changed
  earlier record (raises at the periodic replay); one pass reads each table once and the ledger at most once; nothing waiting reads nothing; a time budget, a crash in one derivation and a second run lose or change nothing
  (state equals the failure-free run); the waits of `pause` and `idle_work` (plain sleep when unset; work until 1 s before the end; short waits do none; the result of the work equals the start pass); the measuring tool's
  grown ledger replays validly.
* One existing test (M1) was adapted for the stub that now needs `ledger_cache`; its assertions are unchanged.
* Regression: see section 8 (full suite).
* Recovery and idempotency: a derivation that fails or is out of time goes to `derive_backlog` and is done first at the next pass; a torn ledger tail is still `recovery`'s; a controller that dies between a ledger
  append and the hand-over loses nothing (unchanged, existing tests).

## 7. Remaining limits

1. **No production proof.** The numbers are from an isolated copy on a machine shared with the running wave; the first run under this code must show: backlog at each cycle start below one cycle's packs,
   `pre_cycle_seconds` below 20 s, `idle_work` counters rising, units published within a cycle of their packs' receipts.
2. The stand-in preservation root is local: the two marker reads per pack removed from the share path are counted, not measured.
3. Only the ledger was grown synthetically; the identity and label tables are read once per pass and grow linearly (0.6 s and 0.7 s now).
4. **Memory of the ledger view** (measured 2026-12-19 after the order to take over, `scripts/measure_receipt_throughput.py memory`, one process per size, working set via psapi, copies of the production ledger and its
   synthetic growth, read only): the view the cache keeps costs **16.3 MiB at 412,907 records (181 MiB file), 27.5 MiB at 824,537, 50.1 MiB at 1,649,075** (subjects 69,498 / 138,103 / 275,526): about 40 bytes a record, linear.
   The transient peak of the replay that builds a view is 426 / 773 / 1,468 MiB (about 2.3 times the file) and is **the same as the old path's**: one plain `Ledger` replay with the baseline `src` peaks at 424.9 MiB and with this
   branch at 425.2 MiB on the 181 MiB file. What changes: the old path made that peak once per pack (26 times in 24 packs, every one freed again), the new one once per process and once every 600 s for the full check,
   during which the view and the checking replay exist together (the view's 16 to 50 MiB on top of the peak). The controller process holds about 8 GB; at the real ledger the standing cost is under 1 %, the peak under 6 %.
5. The first pass of a new controller process replays the ledger once (3.3 s now, about 10 s at 1.65 million records).
6. The `_holds_body` path of a 304 still reads the ledger records once per revalidated fetch.
7. The measure works on `intake-controller/6`; the older controllers read as before.
8. A derivation of 0.1 s an article is the scientific stage E and the durable appends; a further gain there would mean batching appends, which changes the files' write granularity and was not touched.

## 8. Verification

Full suite on the branch (`python -m pytest -q --basetemp C:\Users\Felix Tacke\AppData\Local\Temp\...`): **2,866 passed, 20 skipped** (12 min 49 s; the 20 skips are the existing ones, none new); after that only the test of the measuring tool was added, run with the contract tests: 180 passed. The first full run had stopped on the rule that every test module belongs to a suite; the module was added to `tests/suites/foundation_contract.txt`. The wave's own test gate (full suite on its arming commit) is not touched by this branch.

**Takeover run (2026-12-20, after the disarm of `in8`):** `origin/main` (disarm commit c376ace, one line of `config/acquisition_policy.json`) was merged into the branch and the full suite run again on that state: **2,868 passed, 19 skipped** (13 min 02 s; the new
module's 30 tests included; one skip fewer than before, from a test that skips only while the wave's switch is set). After the later docs-only publication of the `in8` report on `main` (f87c70f) the contract tests and the new module were run again: 180 passed.
Memory: section 7.4.

## 9. Activation prerequisites

1. `in8-20261219-72h` finalised, disarmed and stopped (the wave's task runs the primary checkout; `main` must not move code before): **done** (verification PASS 2026-12-19 23:35Z, disarm c376ace, worker stopped drained).
2. The operator's decision to merge (a normal merge, no force) and the report's publication on `main`: **done** by the operator's order of 2026-12-19 ("Führe die bereits autorisierte Übernahme ... durch").
3. A new plan and authorisation for the next wave (the controller id stays `intake-controller/6`; a pass's result is equal, its cost is not): `in9-20261220-48h` with `DIA-2026-12-19-2`.
4. First production run: the measure `scripts/measure_async_gain.py` plus the `idle_work` counters of the state file decide the production proof.

## 10. Collaboration

One Sonnet subagent wrote `tests/test_receipt_throughput.py` (22 tests) from a written specification and found the one existing test the change broke; the lead added the tests of the waits and of the measuring tool, the
implementation and the measurement. Session E was told, before this run, why `in8` units are late (the controller's apply throughput, not the worker); nothing was asked of it here.

## 11. Closing facts

* **Report published on `main`:** with `scripts/publish_run_report.py` after the merge (the publish commit carries this file).
* **Committed on:** branch `perf/receipt-throughput-2026-12-19` (from `main` 9ba4869, then `origin/main` merged in twice), explicit pathspecs, no `git add -A`.
* **Merged into `main`:** yes, a normal merge commit (no force), after the full suite on the merged state.
* **Pushed:** `main` pushed together with the plan and authorisation of the next wave; the branch is not pushed.
* **Worktree removed:** after the publication, with `scripts/worktree_closure.py remove`.
* **Tree classification:** every changed or untracked entry of the worktree is committed; scratch files (`D:\ClaudeTmp\...`, `C:\Users\Felix Tacke\AppData\Local\Temp\rt_*`) stay outside git and are temporary.
