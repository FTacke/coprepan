"""What ``intake-controller/4`` asks for, and how much of it (CPD-0056): the quarter scope applied to the discovery evidence,
three tiers of candidates, and a budget that keeps enough for the polls and new articles still to come.

**The queue is the evidence.** Nothing here is stored as a queue: each cycle the candidates never requested (or failed once and
due again) are read from the discovery tables and the request log, so a restart, a crash or an hourly limit loses nothing --
what was not asked stays due. Deduplication is the candidate identity (the canonical URL key) and the request history.

**Tiers** (within the current quarter of the outlet, :mod:`coprepan.quarter`):

1. ``new``      -- published (or dated by its URL path) within the 24 hours before the intake started or later; or listed for
   the first time by a later poll, modified recently, without a publication date (a likely new article, clarified by the item);
2. ``backlog``  -- every other ``CURRENT`` candidate, the most recent publication first;
3. ``clarify``  -- every other ``UNKNOWN_PLAUSIBLE`` candidate, bounded per outlet and cycle.

``EARLIER``, ``FUTURE`` and ``UNKNOWN`` are never requested.

**The budget of a cycle.** Reserved for the cycles still to come: their polls and their expected new articles (measured during
the intake). What is left after the new articles due now is spread over the cycles still to come and given to the backlog and
the clarification, one item per outlet and turn, so that a large outlet cannot crowd out the others.
"""

from __future__ import annotations

import itertools
import math
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Mapping

from . import quarter, schedule

NEW, BACKLOG, CLARIFY = "new", "backlog", "clarify"
TIERS = (NEW, BACKLOG, CLARIFY)
NEW_WINDOW = timedelta(hours=24)               # published this long before the intake started still counts as new
RECENT_CHANGE = timedelta(days=2)              # an undated new listing counts as new only when also modified this recently
CLARIFY_SHARE = 0.25                           # of the backlog budget of a cycle, at most this for date clarification
RETRIES = 1                                    # a failed candidate is asked once more, as in /3
DECLARING_FORMATS = ("rss", "atom", "sitemap_urlset")      # the channel documents whose publication dates processing reads


class DateIndex:
    """Per candidate every date statement any channel made of it, read from the discovery events and extended by what is
    appended (the tables are append-only and keep their order)."""

    def __init__(self) -> None:
        self.published: dict[str, list[str]] = {}
        self.modified: dict[str, list[str]] = {}
        self.feed: dict[str, list[str]] = {}     # publication dates stated by a feed or a news sitemap (what a unit carries)
        self._read = 0
        self._declared: set[str] = set()
        self._inputs_read = 0

    def update(self, tables: Any) -> None:
        for row in tables.inputs[self._inputs_read:]:
            self._inputs_read += 1
            if row.get("format") in DECLARING_FORMATS:
                self._declared.add(row["input_fetch_id"])
        for row in itertools.islice(tables.events.values(), self._read, None):
            self._read += 1
            candidate = row.get("candidate_id")
            if candidate is None:
                continue
            hints = row.get("hints") or {}
            stated = hints.get("published")
            if stated and row.get("input_fetch_id") in self._declared:
                held = self.feed.setdefault(candidate, [])
                if stated not in held:
                    held.append(stated)
            for key, target in (("published", self.published), ("updated", self.modified), ("lastmod", self.modified)):
                value = hints.get(key)
                if value:
                    values = target.setdefault(candidate, [])
                    if value not in values:
                        values.append(value)


@dataclass(frozen=True)
class Chosen:
    candidate_id: str
    tier: str
    classification: quarter.Classification


def _listed(row: Mapping[str, Any]) -> datetime:
    return datetime.fromisoformat(row["first_listed_at"].replace("Z", "+00:00"))


def _new_listing(row: Mapping[str, Any], started_at: datetime, first_poll_done: Mapping[str, str]) -> bool:
    listed = _listed(row)
    done = first_poll_done.get(row.get("first_channel_id") or "")
    return listed >= started_at and done is not None and listed > datetime.fromisoformat(done.replace("Z", "+00:00"))


def outlet_queue(candidates: Mapping[str, Mapping[str, Any]], histories: Mapping[str, list], index: DateIndex, *,
                 timezone_name: str | None, now: datetime, started_at: datetime, first_poll_done: Mapping[str, str],
                 channel_kinds: Mapping[str, str], new_window: timedelta = NEW_WINDOW) -> tuple[dict[str, list[Chosen]], Counter]:
    """The tiers of one outlet's candidates (``candidates``: its own), and the count of every class met.

    ``new_window``: how long before the intake started a publication still counts as new. ``intake-controller/5`` passes
    zero: what was already published when it started is backlog and does not stand in the way of what is published after.
    """
    tiers: dict[str, list[tuple[tuple, Chosen]]] = {tier: [] for tier in TIERS}
    classes: Counter = Counter()
    since = started_at - new_window
    for identifier, row in candidates.items():
        history = histories.get(identifier)
        if history and not (len(history) <= RETRIES and history[-1].kind == schedule.TRANSIENT_FAILURE):
            classes["already_requested"] += 1
            continue
        modified = index.modified.get(identifier, [])
        found = quarter.classify(published=index.published.get(identifier, []), modified=modified, url=row.get("fetch_url"),
                                 timezone_name=timezone_name, now=now)
        recent_change = False
        for statement in modified:
            value = quarter.parse_date_statement(statement)
            day = quarter.local_date(value, timezone_name) if isinstance(value, datetime) else value
            if day is not None and day >= (started_at - RECENT_CHANGE).date():
                recent_change = True
        listed_new = _new_listing(row, started_at, first_poll_done)
        if found.label == quarter.UNKNOWN and listed_new and channel_kinds.get(row.get("first_channel_id") or "") in ("rss", "atom", "section_page"):
            found = quarter.Classification(quarter.UNKNOWN_PLAUSIBLE, "new_listing", None, None, found.quarter)
        classes[found.label] += 1
        # sort keys: (0 = dated, 1 = undated; newest first; identifier)
        if found.label == quarter.CURRENT:
            if found.instant is not None:
                is_new = found.instant >= since
            else:
                is_new = found.day >= (quarter.local_date(since, timezone_name) or since.date())
            stamp = found.instant.timestamp() if found.instant else datetime(found.day.year, found.day.month, found.day.day).timestamp()
            tier = NEW if is_new else BACKLOG
            tiers[tier].append(((0, -stamp, identifier), Chosen(identifier, tier, found)))
        elif found.label == quarter.UNKNOWN_PLAUSIBLE:
            tier = NEW if listed_new and recent_change else CLARIFY
            tiers[tier].append(((1, -_listed(row).timestamp(), identifier), Chosen(identifier, tier, found)))
    for pairs in tiers.values():
        pairs.sort(key=lambda pair: pair[0])
    return {tier: [chosen for _, chosen in pairs] for tier, pairs in tiers.items()}, classes


def cycle_budget(*, total: int, used: int, cycles_left: int, polls_per_cycle: float, new_per_cycle: float, new_due: int) -> int:
    """How many backlog and clarification items this cycle may ask: what remains after reserving the polls and the expected new
    articles of the cycles still to come and the new articles due now, spread over the cycles still to come."""
    cycles_left = max(1, cycles_left)
    reserve = (cycles_left - 1) * (polls_per_cycle + new_per_cycle)
    free = total - used - reserve - new_due - polls_per_cycle
    return max(0, math.floor(free / cycles_left))


def blend(previous: float | None, observed: float, weight: float = 0.5) -> float:
    """A running estimate: the first observation replaces the prior; later ones are averaged with it."""
    return float(observed) if previous is None else (1 - weight) * previous + weight * float(observed)


__all__ = ["NEW", "BACKLOG", "CLARIFY", "TIERS", "DateIndex", "Chosen", "outlet_queue", "cycle_budget", "blend", "CLARIFY_SHARE"]
