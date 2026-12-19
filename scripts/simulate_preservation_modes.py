"""Offline model: the controller's preservation of sealed packs in ``/5``, in the previous ``/6`` (idle tail) and in the worker architecture.

No network, no workspace, no share: arithmetic on a virtual clock, calibrated to the measurements of ``in7-20261218-24h`` (see the design
record ``docs/intake/preservation_async_design_2026-12-19.md`` §7). It answers one question: given the same acquisition, the same gates and
the same cost per pack, how long does the first request of a cycle wait, how much acquisition does a cycle lose (packs are produced by
acquisition: a cycle that loses acquisition collects fewer articles), how does the backlog develop. It is a **model**, not a measurement of
the production run; the real code is exercised in ``tests/test_intake_async_preservation.py`` (small scale) and the production proof is
still to be made.

Measured in in7: 28 to 35 s per pack (30 used) on the slow share, 2 to 3 s before it (3 used), 512 packs in the night backlog by 08:09,
cycle 3600 s counted from the cycle's start (before its preparation), ``catch_up_packs_per_hour`` 200, CO.RA.PAN's quiet window 01:15 to
07:45 Berlin (the share is not written then); the preservation phase of cycles 1 to 7 was 157 to 269 s, so 5 to 9 packs a cycle in the
daytime (7 used: 119 over the 17 h outside the night). 912 packs were produced in the whole day (heavy-day variant: 400 outside the night).
Assumed, not measured: that the 512 packs of the night are the production of the cycles of 01:00 to 08:00 (73 a cycle), 900 s of paced
acquisition per cycle (cycles of in7 took 5 to 25 min), 3 s of local apply and derivation per pack in the worker architecture (the 28 to
35 s of in7 were not split into transfer and derivation), a 300 s share failure at 10:00.
Run: ``python scripts/simulate_preservation_modes.py [--json]``.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass

DAY, HOUR, CYCLE = 86400, 3600, 3600
QUIET = (1 * HOUR + 15 * 60, 7 * HOUR + 45 * 60)                     # CO.RA.PAN quiet window: transfers held
OUTAGE = (10 * HOUR, 10 * HOUR + 300)                                 # a transient share failure (assumed)
BUDGET_PER_HOUR = 200                                                 # catch_up_packs_per_hour
PRE_CYCLE = 45.0                                                      # intake.PRE_CYCLE_SECONDS


@dataclass
class Conditions:
    seconds_per_pack: float = 30.0
    acquisition_seconds: float = 900.0
    local_seconds_per_pack: float = 3.0
    night_packs: int = 512                                            # produced by the cycles of 01:00 to 08:00
    day_packs: int = 119                                              # produced by the cycles of the other 17 h
    outage: bool = True


def gate_open(t: float, c: Conditions) -> bool:
    if QUIET[0] <= t < QUIET[1]:
        return False
    return not (c.outage and OUTAGE[0] <= t < OUTAGE[1])


def next_open(t: float, c: Conditions) -> float:
    while t < DAY and not gate_open(t, c):
        t = QUIET[1] if QUIET[0] <= t < QUIET[1] else OUTAGE[1]
    return t


def cycle_packs(start: float, share_of_acquisition: float, c: Conditions, carry: list[float]) -> int:
    """Packs one cycle's acquisition seals: its hour's rate, scaled by the part of the acquisition it kept (a lost request makes no pack)."""
    hour = int(start // HOUR) % 24
    rate = c.night_packs / 7 if 1 <= hour < 8 else c.day_packs / 17
    carry[0] += rate * share_of_acquisition
    whole = int(carry[0])
    carry[0] -= whole
    return whole


class Share:
    """The sealed packs (when each became available), the preserved count and the hourly budget; one stream, as CO.RA.PAN asks."""

    def __init__(self, c: Conditions):
        self.c, self.done, self.spent, self.sealed = c, 0, {}, []

    def seal(self, t: float, n: int) -> None:
        self.sealed.extend([t] * n)

    def available(self, t: float) -> int:
        return sum(1 for s in self.sealed if s <= t) - self.done

    def one(self, t: float) -> float | None:
        """Preserve one pack beginning at ``t`` (oldest first); the end time, or ``None`` when the gate, the budget or the queue forbids it."""
        hour = int(t // HOUR)
        if not gate_open(t, self.c) or self.available(t) <= 0 or self.spent.get(hour, 0) >= BUDGET_PER_HOUR:
            return None
        self.spent[hour] = self.spent.get(hour, 0) + 1
        self.done += 1
        return t + self.c.seconds_per_pack


def run_inline(mode: str, c: Conditions) -> dict:
    """``/5`` (``mode == "5"``): preserve the backlog first (up to the hourly budget), then acquire, then the cycle's own packs. Previous
    ``/6``: acquire, the cycle's own packs, then the backlog in the idle tail until the next cycle is due. The cycle's hour is counted from
    its start, before its preparation: a cycle whose preparation ate the hour keeps no acquisition (in7 cycles 9 to 11: no request)."""
    share, cycles, carry, start, previous_start = Share(c), [], [0.0], 0.0, None
    while start < DAY:
        now, due = start, start + CYCLE
        if mode == "5":
            for _ in range(BUDGET_PER_HOUR):                                                # one bounded catch-up: at most the hourly budget (CPD-0035)
                if (end := share.one(now)) is None:
                    break
                now = end
        pre = now - start
        acquired = min(c.acquisition_seconds, max(0.0, due - now))
        now += acquired
        before = share.available(now)
        share.seal(now, cycle_packs(start, acquired / c.acquisition_seconds, c, carry))
        for _ in range(share.available(now) - before):                                      # the cycle's own packs (step 3 of the cycle)
            end = share.one(now)
            if end is None:
                break
            now = end
        if mode == "6":
            while now < due and (end := share.one(now)) is not None:                        # the idle tail: backlog until the next cycle
                now = end
        cycles.append({"cycle": len(cycles) + 1, "start_h": round(start / HOUR, 2), "wait_before_first_request_s": round(pre),
                       "acquisition_lost_s": round(c.acquisition_seconds - acquired), "pending_after": share.available(min(now, DAY - 1))})
        start = max(due, now)
    return {"cycles": cycles, "preserved": share.done, "pending_end": share.available(DAY - 1), "sealed": len(share.sealed)}


def run_worker(c: Conditions) -> dict:
    """The worker architecture: the worker preserves from the moment a pack is sealed whenever the gate is open (one stream, hourly budget);
    the controller only seals, hands over, applies receipts and derives (``local_seconds_per_pack`` each), at most ``PRE_CYCLE`` seconds
    before the cycle's first request and the rest in the idle tail. Acquisition is never delayed by preservation."""
    share, carry = Share(c), [0.0]
    for index in range(DAY // CYCLE):
        share.seal(index * CYCLE + PRE_CYCLE + c.acquisition_seconds, cycle_packs(index * CYCLE, 1.0, c, carry))
    t, receipted_at = 0.0, []
    while t < DAY:                                                                           # the worker: its own timeline
        if not gate_open(t, c):
            t = next_open(t, c)
            continue
        end = share.one(t)
        if end is None:
            full = share.spent.get(int(t // HOUR), 0) >= BUDGET_PER_HOUR
            t = (int(t // HOUR) + 1) * HOUR if full else t + 30.0                            # idle poll
            continue
        receipted_at.append(end)
        t = end
    cycles, applied = [], 0
    for index in range(DAY // CYCLE):
        start, last = index * CYCLE, min((index + 1) * CYCLE, DAY - 1)
        waiting = sum(1 for r in receipted_at if r <= start) - applied
        pre = min(PRE_CYCLE, max(0, waiting) * c.local_seconds_per_pack)
        applied += int(pre / c.local_seconds_per_pack)
        tail_room = max(0.0, CYCLE - pre - c.acquisition_seconds)
        in_tail = sum(1 for r in receipted_at if r <= last) - applied
        applied += min(max(0, in_tail), int(tail_room / c.local_seconds_per_pack))
        cycles.append({"cycle": index + 1, "start_h": round(start / HOUR, 2), "wait_before_first_request_s": round(pre), "acquisition_lost_s": 0,
                       "pending_after": sum(1 for s in share.sealed if s <= last) - sum(1 for r in receipted_at if r <= last),
                       "receipts_not_yet_derived": max(0, sum(1 for r in receipted_at if r <= last) - applied)})
    return {"cycles": cycles, "preserved": share.done, "pending_end": share.available(DAY - 1), "sealed": len(share.sealed)}


def summarize(name: str, result: dict, c: Conditions) -> dict:
    cycles = result["cycles"]
    waits = [x["wait_before_first_request_s"] for x in cycles]
    after_night = [x for x in cycles if x["start_h"] >= 8]
    cleared = next((x["start_h"] for x in after_night if x["pending_after"] <= 50), None)
    return {"mode": name, "cycles_run": len(cycles), "max_wait_before_first_request_s": max(waits, default=0),
            "total_wait_before_first_request_s": sum(waits), "cycles_waiting_over_120s": sum(1 for w in waits if w > 120),
            "acquisition_seconds_lost": sum(x["acquisition_lost_s"] for x in cycles), "acquisition_seconds_planned": int(c.acquisition_seconds * len(cycles)),
            "packs_sealed_in_24h": result["sealed"], "peak_pending_after_a_cycle": max((x["pending_after"] for x in cycles), default=0),
            "pending_at_end_of_day": result["pending_end"], "hour_when_pending_first_below_50_after_08": cleared, "packs_preserved_in_24h": result["preserved"]}


SCENARIOS = (("slow_share_30s_per_pack_in7_calibrated", Conditions()), ("slow_share_heavy_day_912_packs_per_day", Conditions(day_packs=400)),
             ("healthy_share_3s_per_pack", Conditions(seconds_per_pack=3.0)), ("slow_share_without_outage", Conditions(outage=False)))


def compare(c: Conditions) -> list[dict]:
    return [summarize("/5 (preserve before the first request)", run_inline("5", c), c), summarize("/6 previous (idle-tail catch-up)", run_inline("6", c), c),
            summarize("/6 worker (receipts, controller local only)", run_worker(c), c)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true")
    arguments = parser.parse_args(argv)
    report = {label: {"conditions": c.__dict__, "modes": compare(c)} for label, c in SCENARIOS}
    if arguments.json:
        print(json.dumps(report, indent=2))
        return 0
    for label, body in report.items():
        print(f"\n== {label}: {body['conditions']}")
        for row in body["modes"]:
            print(f"  {row['mode']:<46} max wait {row['max_wait_before_first_request_s']:>5} s | cycles >120 s: {row['cycles_waiting_over_120s']:>2} | acquisition lost "
                  f"{row['acquisition_seconds_lost']:>6} of {row['acquisition_seconds_planned']} s | sealed {row['packs_sealed_in_24h']:>4} | peak pending "
                  f"{row['peak_pending_after_a_cycle']:>4} | end of day {row['pending_at_end_of_day']:>4} | below 50 from {row['hour_when_pending_first_below_50_after_08']} h")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
