"""``adaptive-allocation/1`` (CPD-0059): where ``intake-controller/5`` looks next. Pure: no files, no network, no clock.

**The aim** is a number of qualified BODY words per country and calendar quarter. It is a steering value, not a limit.

**Coverage** of a country is what scientific processing has qualified (the stock) plus what is expected from documents
fetched and not yet processed -- those processing counts as pending, and those of runs it has not seen yet. Expected words
are never reported as qualified words.

**The order.** Among the outlets that can be asked now, the one of the country furthest behind its target; within a
country, the outlet with the fewest words; within an outlet's backlog, the publication month that is furthest behind its
share of the quarter, newest first. Every pick adds its expected words, so the next pick may go elsewhere. An outlet that
cannot be asked (pacing, a limit, nothing left) costs the others nothing.

**Near and above the target** a country is asked for less, not for nothing: new articles in small numbers; backlog only
for months that are still behind, and above the surplus mark none.

**When the stock cannot be used** (missing, old, not valid) collection goes on at a reduced pace of the backlog; new
articles are still taken, and the controller records an escalation.
"""

from __future__ import annotations

import calendar
import math
from bisect import bisect_left
from collections import Counter, deque
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any, Iterable, Mapping, Sequence

from . import exchange

ALLOCATION_VERSION = "adaptive-allocation/1"

#: BODY words per fetched document, used only where the stock states no yield for an outlet or for any outlet.
#: Measured: 106,583 counted tokens from 280 processed documents of the wave in4-20261208-24h (processing proof of
#: 2026-12-09, docs/agent-runs), that is 380 per document processed.
DEFAULT_YIELD = 380.0

BELOW, REACHED, SURPLUS = "BELOW_TARGET", "TARGET_REACHED", "SURPLUS"
SURPLUS_FACTOR = 1.15                                   # moderate overshoot: up to 15 % above the target
NEW_PER_OUTLET_CYCLE = {BELOW: None, REACHED: 5, SURPLUS: 2}       # None: every new article
BACKLOG_PER_OUTLET_CYCLE = {BELOW: None, REACHED: 5, SURPLUS: 0}
POLL_STRETCH = {BELOW: 1, REACHED: 1, SURPLUS: 2}       # discovery goes on; above the surplus mark half as often

#: The share of the daily request budget's even hourly rate up to which the backlog is asked. The rest of the rate is
#: left for polls and new articles, which this pace never holds back.
BACKLOG_PACE = {exchange.FRESH: 0.95, exchange.STALE: 0.50, exchange.MISSING: 0.25, exchange.INVALID: 0.25}
BACKLOG_SPACING = 0.5                                   # two backlog requests are this share of the even interval apart
CLARIFY_SHARE = 0.10                                    # of the backlog picks, at most this for date clarification
NEW_RESERVE_ITEMS = 60                                  # of an outlet's item limit in 24 h, at least this stays for new articles
NEW_RESERVE_FACTOR = 1.5                                # ... and 1.5 times what it published new in the last 24 h


def hourly_pace(requests_per_window: int, window_seconds: int, status: str) -> int:
    """Requests (of every kind) in the last hour up to which a further backlog item may be asked."""
    return int(requests_per_window * 3600 / window_seconds * BACKLOG_PACE[status])


def new_reserve(new_in_window: int) -> int:
    return max(NEW_RESERVE_ITEMS, math.ceil(NEW_RESERVE_FACTOR * new_in_window))


# --- rolling windows ----------------------------------------------------------------------------------


class RollingCounter:
    """How many events each key had in the last ``seconds``. Events are added in any order."""

    def __init__(self, seconds: float) -> None:
        self.span = timedelta(seconds=seconds)
        self._events: dict[str, deque[datetime]] = {}

    def add(self, key: str, at: datetime, count: int = 1) -> None:
        events = self._events.setdefault(key, deque())
        if not events or at >= events[-1]:
            events.extend([at] * count)
        else:
            ordered = list(events)
            position = bisect_left(ordered, at)
            self._events[key] = deque(ordered[:position] + [at] * count + ordered[position:])

    def count(self, key: str, now: datetime) -> int:
        events = self._events.get(key)
        if not events:
            return 0
        since = now - self.span
        while events and events[0] <= since:
            events.popleft()
        return len(events)

    def keys(self) -> list[str]:
        return sorted(self._events)


def rolling_maximum(times: Iterable[datetime], seconds: float) -> int:
    """The most events any window of ``seconds`` (open at its start) holds."""
    ordered, best, first = sorted(times), 0, 0
    span = timedelta(seconds=seconds)
    for index, at in enumerate(ordered):
        while at - ordered[first] >= span:
            first += 1
        best = max(best, index - first + 1)
    return best


# --- coverage -----------------------------------------------------------------------------------------


class Coverage:
    """Words per outlet, country and publication month: qualified (stock) and expected, kept apart."""

    def __init__(self, countries: Mapping[str, str], target: int, stock: exchange.Stock | None,
                 captured: Iterable[tuple[str, str, str | None, int]] = ()) -> None:
        """``countries``: outlet -> country, of the plan. ``captured``: ``(run_id, outlet_id, month or None, documents)``
        this intake fetched; runs the stock accounts for are not counted twice."""
        if target <= 0:
            raise ValueError("the target is a positive number of words")
        self.countries, self.target, self.stock = dict(countries), int(target), stock
        self.qualified: Counter[str] = Counter()
        self.expected: Counter[str] = Counter()
        self.months: Counter[tuple[str, str]] = Counter()          # (country, "YYYY-MM"): qualified and expected
        self._yields: dict[str, float] = {}
        self._default = DEFAULT_YIELD
        if stock is not None:
            known = [o.yield_per_fetched_document for o in stock.outlets.values() if o.yield_per_fetched_document is not None]
            if known:
                self._default = sum(known) / len(known)
            for (country, outlet, month), words in stock.words.items():
                self.qualified[outlet] += words
                self.countries.setdefault(outlet, country)
                self.months[(country, month)] += words
            for outlet, entry in stock.outlets.items():
                self.expected[outlet] += entry.expected_additional_body_words
                if entry.yield_per_fetched_document is not None:
                    self._yields[outlet] = entry.yield_per_fetched_document
        accounted = stock.runs_accounted if stock is not None else frozenset()
        for run_id, outlet, month, documents in captured:
            if run_id not in accounted:
                self.add(outlet, month, documents)

    def yield_of(self, outlet_id: str) -> float:
        return self._yields.get(outlet_id, self._default)

    def add(self, outlet_id: str, month: str | None, documents: int = 1) -> None:
        """Documents fetched (or just chosen) and not yet qualified."""
        words = int(round(self.yield_of(outlet_id) * documents))
        self.expected[outlet_id] += words
        if month is not None and outlet_id in self.countries:
            self.months[(self.countries[outlet_id], month)] += words

    def outlet_words(self, outlet_id: str) -> int:
        return self.qualified[outlet_id] + self.expected[outlet_id]

    def country_words(self, country: str) -> int:
        return sum(self.outlet_words(o) for o, c in self.countries.items() if c == country)

    def ratios(self) -> dict[str, float]:
        totals: Counter[str] = Counter()
        for outlet, country in self.countries.items():
            totals[country] += self.outlet_words(outlet)
        return {country: totals[country] / self.target for country in set(self.countries.values())}

    def snapshot(self) -> dict[str, Any]:
        """For the state file: per country, qualified and expected words apart, and the level."""
        out: dict[str, dict[str, Any]] = {}
        for outlet, country in sorted(self.countries.items()):
            row = out.setdefault(country, {"qualified_words": 0, "expected_words": 0})
            row["qualified_words"] += self.qualified[outlet]
            row["expected_words"] += self.expected[outlet]
        for row in out.values():
            ratio = (row["qualified_words"] + row["expected_words"]) / self.target
            row["ratio"], row["level"] = round(ratio, 4), level_of(ratio)
        return out


def level_of(ratio: float) -> str:
    if ratio < 1.0:
        return BELOW
    return REACHED if ratio < SURPLUS_FACTOR else SURPLUS


# --- time within the quarter --------------------------------------------------------------------------


def elapsed_days(month: str, today: date) -> int:
    """The days of a month that have begun by ``today`` (all of a past month; none of a future one)."""
    year, number = int(month[:4]), int(month[5:7])
    if (year, number) > (today.year, today.month):
        return 0
    return today.day if (year, number) == (today.year, today.month) else calendar.monthrange(year, number)[1]


def month_fill(coverage: Coverage, country: str, month: str, today: date) -> float:
    """Words of the country in that month per day of it that has passed: what the months are compared by."""
    return coverage.months[(country, month)] / max(1, elapsed_days(month, today))


def quarter_months(today: date) -> list[str]:
    """The months of the current quarter that have begun."""
    first = 3 * ((today.month - 1) // 3) + 1
    return [f"{today.year}-{m:02d}" for m in range(first, today.month + 1)]


def months_behind(coverage: Coverage, country: str, today: date) -> set[str]:
    """The begun months of the quarter that are below the country's average per day."""
    months = quarter_months(today)
    days = sum(elapsed_days(m, today) for m in months)
    average = sum(coverage.months[(country, m)] for m in months) / max(1, days)
    return {m for m in months if month_fill(coverage, country, m, today) < average}


def choose_month(coverage: Coverage, country: str, available: Sequence[str], today: date, *, only_behind: bool = False) -> str | None:
    """Of the months an outlet has backlog in, the one the country is furthest behind in (the newer one on a tie)."""
    wanted = list(available)
    if only_behind:
        behind = months_behind(coverage, country, today)
        wanted = [m for m in wanted if m in behind]
    if not wanted:
        return None
    return min(sorted(wanted, reverse=True), key=lambda m: month_fill(coverage, country, m, today))


# --- the order of outlets -----------------------------------------------------------------------------


@dataclass(frozen=True)
class Pick:
    outlet_id: str
    country: str
    ratio: float


def pick(coverage: Coverage, ready: Iterable[str]) -> Pick | None:
    """The outlet to ask next, of those that can be asked: its country furthest behind, then the outlet with the fewest
    words, then its id."""
    ratios = coverage.ratios()
    best = None
    for outlet in ready:
        country = coverage.countries[outlet]
        key = (ratios[country], coverage.outlet_words(outlet), outlet)
        if best is None or key < best[0]:
            best = (key, Pick(outlet, country, ratios[country]))
    return None if best is None else best[1]


__all__ = ["ALLOCATION_VERSION", "DEFAULT_YIELD", "BELOW", "REACHED", "SURPLUS", "SURPLUS_FACTOR", "NEW_PER_OUTLET_CYCLE",
           "BACKLOG_PER_OUTLET_CYCLE", "POLL_STRETCH", "BACKLOG_PACE", "CLARIFY_SHARE", "RollingCounter", "rolling_maximum", "Coverage",
           "level_of", "elapsed_days", "month_fill", "quarter_months", "months_behind", "choose_month", "Pick", "pick",
           "hourly_pace", "new_reserve"]
