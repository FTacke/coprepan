# Preservation catch-up outside the cycle's hour: design (2026-12-18, prepared, not activated)

**Update 2026-12-19:** the stage-2 proposal of §3 is implemented offline (with receipts instead of a second ledger writer) and described in
[`preservation_async_design_2026-12-19.md`](preservation_async_design_2026-12-19.md) (CPD-0065); stage 1 below stays as that design's fallback route.

Status: stage 1 is implemented offline as `intake-controller/6` (`src/coprepan/intake.py`, `tests/test_intake_tail_catch_up.py`) and is **not
activated**: no plan names `/6`, the intake `in7-20261218-24h` ran its frozen `/5` configuration to its end. Stage 2 is a proposal only.

## 1. What was measured (`in7-20261218-24h`, `scripts/intake_wave_accounting.py`)

In `/5` the bounded catch-up of the preservation backlog (CPD-0035: at most `catch_up_packs_per_hour` = 200 packs, oldest first) runs at the
**start** of a cycle, and the cycle's hour is counted from before it (`cycle_started` is read first, `intake.py` `run_controller`).

| cycle | catch-up packs | time before the first request | item requests |
|---|---|---|---|
| 9 | 144 attempted, 143 preserved (one `io_error`) | 5,083 s | 0 |
| 10 | 200 | 5,874 s | 0 |
| 11 | 169 | 4,751 s | 0 |
| others | none or a handful | 5 to 17 s (cycle 1: 692 s, robots and first reads) | 183 to 1,144 |

About 28 to 35 s per pack (transfer to the share, verification, derivation of identity tables). The three cycles lost 15,708 s (4.4 h) of
the 24 h wave; they made no item request because `cycle_end = cycle_started + 3600` had passed when their polls ended. Cycle 12 made 1,144
item requests, the pacing took back part of the loss; the wave's ceilings were never reached by the loss, its yield was reduced (see the run
report for the final numbers). The backlog arose in the CO.RA.PAN night window (01:15 to 07:45): 512 packs by 08:09, then worked off
at 200 packs an hour, in front of the requests.

## 2. Stage 1: `intake-controller/6` (implemented, offline)

* a cycle **starts at once**: at its start `_catch_up(..., attempt=False)` seals open packs and counts the backlog (the bounds of
  `pending_refusal` for count, bytes and age are evaluated as before); nothing is transferred;
* the cycle makes its requests and its in-cycle preservation as in `/5`;
* in the **idle tail** (after the cycle's work, until the next cycle is due) `_catch_up(..., until=next_cycle)` preserves the backlog, oldest
  first, within the hourly budget; a pack is begun only while `clock < until`, so the overrun is at most one pack (about 30 s);
* the state file keeps the record of the last tail (`catch_up`), the start of the next cycle does not overwrite it;
* the finalizer's `drain` is unchanged (no `until`, hourly budget); a backlog is small by then.

Effect, computed from the measurements and not yet observed: the idle tail of a cycle is about 35 to 55 minutes (cycles take 5 to 25 minutes
of a 60-minute period), so about 70 to 100 packs per cycle at 30 s a pack: the night's 512 packs are worked off in about six cycles instead of
three, and **no cycle loses a request**. The first request of a cycle waits for nothing. `/5` plans, authorisations, baselines and state files
are unchanged; a running intake keeps its pinned code.

## 3. Stage 2 (proposal): a preservation lane beside the cycle

Stage 1 is still synchronous inside one process: the controller is the workspace's only writer. A true asynchronous lane needs:

1. a second worker that only preserves **sealed** packs (never an open one) and writes only the ledger transition and the identity derivation
   of that pack; the cycle keeps open packs, the request log and the discovery tables;
2. one lock order (workspace writer lock, then ledger) and the ledger's chain as the arbiter: a transition is appended with the chain head the
   worker read, and refused if the head moved; the worker retries with the new head. This must be shown by tests with real concurrent writers
   (the existing adversarial child tests are the model, `tests/adversarial_child.py`);
3. the hourly budget (`catch_up_hour`) kept in one place and read by both;
4. the same refusals as today (gate of the share, CO.RA.PAN's windows, back-off, pause, free-space floors) evaluated by the worker;
5. the incremental check between cycles must tolerate a worker that appends meanwhile (today it assumes one writer; `NOT_THE_ACQUISITIONS`
   shows the pattern for files of other writers, but the ledger is part of the acquisition's record).

Not recommended before stage 1 has run one wave: it adds a second writer to evidence tables for a gain stage 1 already gives (no cycle loses
requests). Recommended trigger: a wave in which stage 1's idle tail is too short to keep the backlog from growing.

## 4. Acceptance criteria for activating stage 1

* a plan of `/6` (`derive_intake_plan.py` copies the base plan's controller; a `--controller` option is a small step) under a **new** intake
  authorisation (a record is written once; digest of the plan);
* offline: `tests/test_intake_tail_catch_up.py`, `test_intake.py`, `test_adaptive_intake.py`, `test_resource_isolation.py` green;
* in the wave: no cycle with a wait before its first request above 120 s (cycle 1 excepted); `catch_up.attempted` greater than 0 in the tails after
  a night window; the backlog at the end below one hourly budget; `intake_wave_accounting.py` shows `cycles_with_no_item_request` empty
  except for a held origin or an exhausted budget;
* disarm, preservation and backup as for every intake.

## 5. What was not changed

The frozen plan, its authorisation, the policy, the resource policy (`catch_up_packs_per_hour` 200 stays), the storage contract, the running
controller and its state files.
