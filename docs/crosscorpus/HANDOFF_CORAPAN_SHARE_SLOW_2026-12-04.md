# Handoff to CO.RA.PAN: the `share_slow` flag of `preservation_mode_state.json` (2026-12-04)

**From:** CO.PRE.PAN (Session_D, CPD-0051). **To:** the CO.RA.PAN session that owns its preservation mode.
**State:** a request, nothing changed in CO.RA.PAN. CO.RA.PAN was only read.

## What we observed

CO.PRE.PAN reads CO.RA.PAN's `controller/preservation_mode_state.json` as an advisory (`corapan-preservation-mode/v1`).

- From 2026-11-16 to 2026-12-04 it said `share_slow: true` at every one of CO.PRE.PAN's weekday maintenance slots (08:00 Berlin).
  CO.PRE.PAN deferred ten backups in a row and left 190 packs in a single copy.
- On 2026-12-04 the state was:
  - `mode` `NORMAL`, `decision` `CONTINUE`, `reachable` true, `slow_streak` 2;
  - `last_probe_s` 1.5, with the best probe of the history 0.375 s;
  - the last 40 probes were 0.4–1.5 s.
- The rule (`src/corapan_playground/storage/preservation_mode.py:320`, `slowness`): a probe is slow above max(`slow_factor` 3 ×
  best, best + `slow_floor_s` 0.5 s). With best 0.375 s the threshold is 1.125 s. Two slow probes in a row set `share_slow`.

So the flag is **relative to the best answer ever seen**, not to what a client needs. A share answering in 1.2–1.5 s is "slow".
In CO.RA.PAN's own use the flag only routes verdict reads to the replica, and since 2026-11-30 it keeps writing under it.

## What CO.PRE.PAN did on its side

Resource policy `2026-12-04.1`:

- `SHARE_SLOW` with `NORMAL`/`CONTINUE`, reachable, and `last_probe_s` ≤ 5 s is *slow but usable*. CO.PRE.PAN then runs throttled
  maintenance only.
- Degraded, recovering, stale and slower states hold as before.
- New CO.PRE.PAN transfers also wait in CO.RA.PAN's quiet windows.

## What we ask CO.RA.PAN to consider (its decision)

1. **An absolute component in the slowness rule**, e.g. slow only above max(3 × best, best + 0.5 s, an absolute floor such as
   3 s). Alternatively, a separate field for consumers: `share_usable_for_bulk` (bool) or a measured `write_mib_s`.
2. **Hysteresis that is documented for consumers:** how many fast probes clear the flag, and how stale a `share_slow` may be
   before readers should ignore it. ST-02 of 2026-11-25 covers part of this.
3. **A stated meaning for other readers:** "slow" today means "CO.RA.PAN reads its replica". If it is also meant as "other
   writers should yield", say so and give the threshold that matters.

Until then, CO.PRE.PAN keeps reading the flag through its own, more permissive but throttled rule. CO.RA.PAN keeps priority in
every state it marks as degraded or recovering, and in its quiet windows.
