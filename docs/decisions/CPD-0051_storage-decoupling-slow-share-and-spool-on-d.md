# CPD-0051 — Storage decoupling: a slow-but-usable share permits throttled maintenance; the persistent spool on D:

| Field | Value |
|---|---|
| Date | 2026-12-04 |
| Status | `ACTIVE_WITH_VALIDATION_DEBT` |
| What is active | resource policy `2026-12-04.1` with `slow_share` (`resource_policy.slow_share_usable`, `maintenance_throttle`; the share gate and `maintenance_hold` read it); `core_pipeline.spool_pending_pack`; `outage_spool.drain(limit=…)` and `drain_spooled_packs(limit=…)`; `scripts/storage_spool.py` (status with escalation, spool-pending, verify-spool, gated throttled drain); the `SPOOL` root on `D:` (machine configuration); the backup and the deferred promotion throttled under a slow-but-usable share |
| Decided by | the operator's brief of 2026-12-04 ("Session_D – CO.PRE.PAN_v3: Storage-Entkopplung, Preservation und autonomer Intake"); the design and the numbers are the commissioned agent's, from the evidence below |
| Kind | operations · storage · resources |
| Execution | `src/coprepan/resource_policy.py`, `core_pipeline.py`, `outage_spool.py`, `canary_driver.py` (`preserve_deferred` budget); `scripts/preservation_backup.py` (throttled run), `scripts/storage_spool.py`; `config/resource_policy.json`; `tests/test_storage_decoupling.py`; `docs/storage/INDEX.md` §22 |
| Builds on / amends / supersedes | amends CPD-0035 (how a `SHARE_SLOW` observation is read) and CPD-0015 (the spool's root and its use for a policy hold); builds on CPD-0033, CPD-0036 |
| Does not change | the joint storage contract `crosscorpus-storage/v1`; CO.RA.PAN's advisory, its rule or its processes; PAUSE_IO, the calendar, the quiet windows, the degraded and recovering holds; the authority of the primary; any deletion rule |
| Run report | [`2026-12-04 storage decoupling and intake`](../agent-runs/2026-12-04_coprepan-storage-decoupling-and-intake.md) |

## Context

From 2026-11-16 to 2026-12-04 every scheduled CO.PRE.PAN backup was deferred and no pending pack was promoted, because CO.RA.PAN's
advisory reported `SHARE_SLOW`. The evidence of 2026-12-04:

- CO.RA.PAN's flag is relative: a probe above max(3 × best, best + 0.5 s), twice in a row. With a best of 0.375 s, a 1.2 s answer is
  "slow". Its probes of the day were 0.4–1.5 s, and its own decision was `NORMAL`/`CONTINUE`.
- In CO.RA.PAN's own use the flag only routes its verdict reads to its replica, and it keeps writing to the share.
- CO.PRE.PAN read the flag as "hold all maintenance". 190 packs stayed in one copy on `C:`. The last verified backup was 2026-11-13.

## Alternatives considered

- **Ignore the flag:** rejected. CO.RA.PAN has priority, and the brief does not authorise a blanket override.
- **Wait for CO.RA.PAN to change its threshold:** rejected as the only path. It is not this repository's code, and the backlog grows
  meanwhile. A precise handoff to CO.RA.PAN is made instead (run report).
- **Promote only in fixed windows:** kept as the frame (weekdays, outside the quiet windows). Opportunistic throttled steps run inside
  it while the share is usable.
- **Write the acquisition directly to `D:`:** rejected for now. The workspace on `C:` is the tested runtime, and C: has room. A
  verified second copy on `D:` gives the independence wanted, at no change to the acquisition code.

## Decision

1. A `SHARE_SLOW` observation is **slow but usable** when all of these hold:
   - CO.RA.PAN is in `NORMAL` with decision `CONTINUE`;
   - the share is reachable;
   - the probe behind the flag is at most 5 s.

   Then maintenance and new preservation transfers are permitted **throttled**: 20 packs a step, backup runs of at most 30 minutes,
   and the hold re-checked between objects. Everything else holds as before.
2. Three deferred backup attempts in a row are an escalation to the operator.
3. The `SPOOL` root moves to `D:`, another physical device. It was empty, so the move transfers nothing. A pending pack is copied
   there, verified, without contacting the primary. The throttled drain promotes it later, verifies it on the primary, and only then
   releases the spool copy.
4. The spool copy is never called a backup or preservation. A file on `D:` alone is not a second copy of the primary.

## Not decided here

A change of CO.RA.PAN's advisory: a handoff only. Whether the spool should become the acquisition's direct write target. A larger
intake or permanent acquisition.
