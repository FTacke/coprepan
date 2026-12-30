"""``quarter-scope/1``: the calendar quarter of collection (CPD-0056). The one definition of quarters in CO.PRE.PAN.

CO.PRE.PAN collects, as a rule, only articles of the calendar quarter that is current when they are requested.

**The date.** The article's **original publication date**, as a calendar date in the **outlet's local time** (the time zone of
the outlet registry; ``crosscorpus-release/v1`` §7.2, ``docs/architecture/TERMINOLOGY_AND_NAMING.md`` §3.2). A timestamp with an
offset is converted to the outlet's zone; one without an offset is the outlet's wall clock; a date without a time is that day.
A modification date (``updated``, a sitemap's ``lastmod``), the time of retrieval or of an import is **never** a publication date.
A modification date is only an upper bound: an article modified before the quarter began was published before it. An outlet
without a time zone gets a date only when the whole world agrees on its quarter (UTC-12 to UTC+14).

**The window.** The quarter of "now" in the outlet's local time. It moves by itself at the turn of a quarter; an article of a
quarter that has ended is not requested any more (a deliberate back-collection needs its own authorisation). Nothing collected
before is deleted.

**Classes** of a candidate from discovery evidence alone (before any request):

| class | meaning | requested |
|---|---|---|
| ``CURRENT`` | publication date (or, as a documented fallback, the date in the URL path) in the current quarter, not in the future | yes |
| ``EARLIER`` | published, or last modified, before the current quarter; or the URL path says so | never |
| (month-only URL path, ``/2026/11/slug``) | a partial date: before the quarter -> ``EARLIER``; inside it and not after today -> ``UNKNOWN_PLAUSIBLE`` (basis ``url_path_month``, date to be confirmed on the fetched page); after today -> ``FUTURE`` | as the class |
| ``FUTURE`` | the stated publication is later than now | not now |
| ``UNKNOWN_PLAUSIBLE`` | no unambiguous date, but evidence that makes the current quarter plausible (contradictory publication dates one of which is current; a modification in the quarter; a listing that is new during the intake) | bounded, to clarify the date |
| ``UNKNOWN`` | no date and no such evidence (an undated stock or archive) | never |

Only the item page can settle ``UNKNOWN_PLAUSIBLE``; whether an article counts in the scientific stock of the quarter is
decided from its own publication metadata (the scientific processing, not this module).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Sequence
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

RULE = "quarter-scope/1"
CURRENT, EARLIER, FUTURE, UNKNOWN_PLAUSIBLE, UNKNOWN = "CURRENT", "EARLIER", "FUTURE", "UNKNOWN_PLAUSIBLE", "UNKNOWN"
CLASSES = (CURRENT, EARLIER, FUTURE, UNKNOWN_PLAUSIBLE, UNKNOWN)
FUTURE_TOLERANCE = timedelta(hours=1)          # a publisher clock a little ahead is not a future article
_DATE_ONLY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# UTC named in words after a time ("2026-12-31T23:30:00 UTC", "...00GMT"); never "GMT-03:00", which is another zone
_UTC_WORD = re.compile(r"^(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?)\s*(?:UTC|GMT|Z)$", re.IGNORECASE)
# a date in the path: /2026/10/05/, /2026-10-05-, -20261005-, /20261005/ (never in the query, never a longer number)
_PATH_DATE = re.compile(r"(?<![0-9])(20[2-3]\d)([/_-]?)(0[1-9]|1[0-2])\2(0[1-9]|[12]\d|3[01])(?![0-9])")
# a month in the path, delimited as segments: /2026/11/<slug> (a partial date: year and month, no day)
_PATH_MONTH = re.compile(r"/(20[2-3]\d)[/_-](0[1-9]|1[0-2])(?=/)")


@dataclass(frozen=True, order=True)
class Quarter:
    year: int
    number: int

    @property
    def label(self) -> str:
        return f"{self.year}-Q{self.number}"

    @property
    def start(self) -> date:
        return date(self.year, 3 * self.number - 2, 1)

    @property
    def end(self) -> date:
        """The last day of the quarter."""
        following = date(self.year + (self.number == 4), 3 * self.number % 12 + 1, 1)
        return following - timedelta(days=1)


def quarter_of(day: date) -> Quarter:
    return Quarter(day.year, (day.month - 1) // 3 + 1)


def zone(timezone_name: str | None) -> ZoneInfo | None:
    if not timezone_name or timezone_name == "unknown":
        return None
    try:
        return ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        return None


def local_date(value: datetime, timezone_name: str | None) -> date | None:
    """The calendar date of an instant for the outlet. A value without an offset is the outlet's wall clock. Without a zone,
    a date only when every zone of the world gives the same quarter."""
    if value.tzinfo is None:
        return value.date()
    here = zone(timezone_name)
    try:
        if here is not None:
            return value.astimezone(here).date()
        low, high = (value.astimezone(timezone(timedelta(hours=h))).date() for h in (-12, 14))
        return value.astimezone(timezone.utc).date() if quarter_of(low) == quarter_of(high) else None
    except OverflowError:
        # 2026-12-22 (OPS-3): a placeholder at the edge of the calendar (``0001-01-01T00:00+02:00``) cannot be moved to another
        # zone. The date as it was stated is returned, so that ``publication_date`` reaches its own placeholder test
        # (before ``EARLIEST``) instead of the document ending ESCALATED on an OverflowError.
        return value.date()


def current_quarter(now: datetime, timezone_name: str | None) -> Quarter:
    """The quarter of collection at ``now`` for an outlet (UTC when the outlet has no zone: the run states it)."""
    if now.tzinfo is None:
        raise ValueError("now must be an aware instant")
    here = zone(timezone_name)
    return quarter_of(now.astimezone(here or timezone.utc).date())


def parse_date_statement(text: str | None) -> datetime | date | None:
    """A date statement of a channel: ISO 8601 (with or without offset), a date alone, or the RFC 822 form of feeds. A time
    marked as UTC (``Z``, ``+00:00``, the word ``UTC`` or ``GMT``, RFC 822 ``-0000``) is an instant of UTC and is converted to
    the outlet's zone like every offset (CPD-0088); a time without any mark stays the outlet's wall clock."""
    if not text or not text.strip():
        return None
    text = text.strip()
    named = _UTC_WORD.match(text)
    if named:
        text = named.group(1) + "+00:00"
    if _DATE_ONLY.match(text):
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        pass
    try:
        value = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    # RFC 5322 "-0000" is Universal Time from a system that states no local zone; the parser returns it without one
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None and text.endswith("-0000") else value


def url_path_date(url: str | None) -> date | None:
    """The date written in the path of a URL (a documented fallback of publication), or ``None``."""
    if not url:
        return None
    match = _PATH_DATE.search(urlsplit(url).path)
    if match is None:
        return None
    try:
        return date(int(match.group(1)), int(match.group(3)), int(match.group(4)))
    except ValueError:
        return None


def url_path_month(url: str | None) -> tuple[int, int] | None:
    """The ``(year, month)`` written in the path of a URL without a day (a partial date), or ``None``. Only a path that has
    no full day date; never read from the query."""
    if not url or url_path_date(url) is not None:
        return None
    match = _PATH_MONTH.search(urlsplit(url).path)
    return None if match is None else (int(match.group(1)), int(match.group(2)))


@dataclass(frozen=True)
class Classification:
    label: str                     # one of CLASSES
    basis: str                     # which evidence decided
    day: date | None               # the publication day used, when one is
    instant: datetime | None       # the publication instant used, when it states a time
    quarter: str                   # the quarter of collection in force
    month: str | None = None       # ``YYYY-MM`` of a partial (month-only) date, when that is the evidence

    def as_record(self) -> dict:
        record = {"rule": RULE, "class": self.label, "basis": self.basis, "date": self.day.isoformat() if self.day else None,
                  "instant": self.instant.isoformat() if self.instant else None, "quarter": self.quarter}
        if self.month:
            record["month"] = self.month
        return record


def _days(statements: Sequence[str], timezone_name: str | None) -> list[tuple[date, datetime | None]]:
    out = []
    for text in statements:
        value = parse_date_statement(text)
        if value is None:
            continue
        if isinstance(value, datetime):
            day = local_date(value, timezone_name)
            if day is not None:
                aware = value if value.tzinfo else (value.replace(tzinfo=zone(timezone_name) or timezone.utc))
                out.append((day, aware))
        else:
            out.append((value, None))
    return out


def classify(*, published: Sequence[str], modified: Sequence[str], url: str | None, timezone_name: str | None,
             now: datetime) -> Classification:
    """The class of a candidate from its discovery evidence: every publication statement any channel made of it
    (``published``), every modification statement (``updated``, ``lastmod``) and its URL."""
    current = current_quarter(now, timezone_name)
    today = now.astimezone(zone(timezone_name) or timezone.utc).date()

    def result(label: str, basis: str, day: date | None = None, instant: datetime | None = None) -> Classification:
        return Classification(label, basis, day, instant, current.label)

    stated = _days(published, timezone_name)
    in_path = url_path_date(url)
    if stated:
        past = [(d, i) for d, i in stated if not ((i is not None and i > now + FUTURE_TOLERANCE) or (i is None and d > today))]
        if not past:
            day, instant = min(stated, key=lambda row: row[0])
            return result(FUTURE, "published", day, instant)
        quarters = {quarter_of(d) for d, _ in past}
        day, instant = min(past, key=lambda row: (row[0], row[1].timestamp() if row[1] else 0.0))   # the original publication
        if quarters == {current}:
            if in_path is not None and quarter_of(in_path) < current:
                return result(UNKNOWN_PLAUSIBLE, "published_contradicts_url")
            return result(CURRENT, "published", day, instant)
        if all(q < current for q in quarters):
            return result(EARLIER, "published", day, instant)
        return result(UNKNOWN_PLAUSIBLE, "published_contradictory")
    changed = _days(modified, timezone_name)
    if changed and max(d for d, _ in changed) < current.start:
        return result(EARLIER, "modified_before_quarter")
    if in_path is not None and in_path <= today:
        if quarter_of(in_path) < current:
            return result(EARLIER, "url_path_date", in_path)
        return result(CURRENT, "url_path_date", in_path)
    in_month = url_path_month(url)
    if in_month is not None:
        # A month alone is a partial date: it excludes (month before the quarter, or after today) but cannot admit; a month
        # inside the quarter is only plausible, and the fetched page's own publication date decides.
        first = date(in_month[0], in_month[1], 1)
        label_month = f"{in_month[0]}-{in_month[1]:02d}"
        if quarter_of(first) < current:
            return Classification(EARLIER, "url_path_month", None, None, current.label, label_month)
        if first > today:
            return Classification(FUTURE, "url_path_month", None, None, current.label, label_month)
        if quarter_of(first) == current:
            return Classification(UNKNOWN_PLAUSIBLE, "url_path_month", None, None, current.label, label_month)
    if any(quarter_of(d) == current for d, _ in changed):
        return result(UNKNOWN_PLAUSIBLE, "modified_in_quarter")
    return result(UNKNOWN, "undated")


__all__ = ["RULE", "CLASSES", "CURRENT", "EARLIER", "FUTURE", "UNKNOWN_PLAUSIBLE", "UNKNOWN", "Quarter", "Classification",
           "quarter_of", "current_quarter", "local_date", "parse_date_statement", "url_path_date", "url_path_month", "classify"]
