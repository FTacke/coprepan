"""``quota-sampling/1`` (CPD-0092): which listed articles are asked, so that a country gathers its quarter's words over the whole
quarter and stays under its ceiling. Pure rules, and the write-once rates files that record what was applied.

**Sampling.** A candidate is asked if ``u(candidate_id) < rate(outlet, day it was first listed)``. ``u`` is a fixed hash, so the
answer does not depend on when or how often it is asked. The rate is the one in the first rates file whose day (UTC) is that
day or later and names the outlet: it is decided once and is the recorded inclusion probability.

**Rates** are computed once per UTC day from what is still missing to the target: per country a day's budget of words, divided
between the outlets as ``min(supply, k * supply^exponent)``; a country whose supply is below the budget is collected whole.

**The ceiling** is held twice: no article of a country is started once accepted and expected words reach the ceiling minus a
reserve (:func:`braked`), and the quarter's corpus is cut exactly (:mod:`coprepan.quarter_selection`).

**What this does not assume** (CPD-0092): that a candidate which was not asked comes back. One with no date evidence at all
stops being askable when the intake that first listed it ends (``quarter-scope/1``). Nothing here counts on it: rates follow
from accepted and fetched words only, never from what is still queued.

A plan without a ``quota`` block is not touched by this module.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from bisect import bisect_left
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import naming
from .canonical import record_json, write_bytes_exclusive
from .quarter import Quarter

VERSION = "quota-sampling/1"
RATES_SCHEMA = naming.schema_id("sampling-rates", 1)

TARGET_BODY_WORDS_UNTIL_2026 = 2_000_000       # per country and quarter, up to and including 2026-Q4 (brief of 2026-12-10)
TARGET_BODY_WORDS = 2_500_000                  # from 2027-Q1 (operator order of 2026-12-30)
CEILING_BODY_WORDS = 3_000_000                 # from 2027-Q1: binding
FIRST_QUOTA_QUARTER = "2027-Q1"

BRAKE_RESERVE_WORDS = 30_000                   # at least this far below the ceiling no further article is started
SUPPLY_DAYS = 7                                # the listings of this many complete days before the rates' day
ANSWERS_LOOKED_AT = 50                         # the answered share: the last item requests of an outlet ...
ANSWERS_NEEDED = 20                            # ... and 1.0 while there are fewer than this

COMPLETE, SAMPLED, REACHED, HELD_BY_CEILING = "COMPLETE", "SAMPLED", "REACHED", "HELD_BY_CEILING"
DEFAULTS = {"outlet_exponent": 0.5, "day_cap_factor": 1.5, "prior_documents": 50, "prior_days": 3}
PRIOR_DEFAULT = {"items_per_day": 10, "words_per_item": 380}
BLOCK_KEYS = ("version", "quarter", "seed", "outlet_exponent", "day_cap_factor", "prior_documents", "prior_days", "prior", "prior_default")
_PRIOR_KEYS = ("items_per_day", "words_per_item")
_QUARTER = re.compile(r"^(\d{4})-Q([1-4])$")
_RATES_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:\.(\d+))?\.json$")


class QuotaError(ValueError):
    """A quota block or a rates file that is not what ``quota-sampling/1`` says."""


def quarter_from(label: str) -> Quarter:
    found = _QUARTER.match(label) if isinstance(label, str) else None
    if not found:
        raise QuotaError(f"not a quarter: {label!r}")
    return Quarter(int(found.group(1)), int(found.group(2)))


def target_for(label: str) -> int:
    return TARGET_BODY_WORDS if quarter_from(label) >= quarter_from(FIRST_QUOTA_QUARTER) else TARGET_BODY_WORDS_UNTIL_2026


def ceiling_for(label: str) -> int | None:
    """The binding ceiling of a quarter; ``None`` before the first quarter that has one."""
    return CEILING_BODY_WORDS if quarter_from(label) >= quarter_from(FIRST_QUOTA_QUARTER) else None


# --- the plan block ---------------------------------------------------------------------------------------


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value < float("inf")


def validate_block(block: Any) -> None:
    """Raises :class:`QuotaError` with the first thing that is wrong."""
    if not isinstance(block, Mapping) or set(block) != set(BLOCK_KEYS):
        raise QuotaError(f"a quota block has exactly the fields {list(BLOCK_KEYS)}")
    if block["version"] != VERSION:
        raise QuotaError(f"not {VERSION}: {block['version']!r}")
    quarter_from(block["quarter"])
    if not isinstance(block["seed"], str) or not block["seed"].strip():
        raise QuotaError("the seed is stated")
    for name in ("outlet_exponent", "day_cap_factor", "prior_documents", "prior_days"):
        if not _number(block[name]):
            raise QuotaError(f"{name} is a positive number: {block[name]!r}")
    if block["outlet_exponent"] > 1 or block["day_cap_factor"] < 1:
        raise QuotaError("outlet_exponent is at most 1 and day_cap_factor at least 1")
    if not isinstance(block["prior"], Mapping):
        raise QuotaError("prior maps an outlet to its items_per_day and words_per_item")
    for name, prior in [("prior_default", block["prior_default"]), *block["prior"].items()]:
        if not isinstance(prior, Mapping) or set(prior) != set(_PRIOR_KEYS) or not all(_number(prior[k]) for k in _PRIOR_KEYS):
            raise QuotaError(f"{name}: exactly {list(_PRIOR_KEYS)}, positive numbers")


def priors_from_measures(rows: Iterable[Mapping[str, str]]) -> dict[str, dict[str, float]]:
    """Priors from the rows of ``outlet_measures.csv``: words per fetched article (``yield_fetched``) and listed articles per day
    (the 13-week central words over 91 days and that yield). An outlet without both is left out and takes the default."""
    out: dict[str, dict[str, float]] = {}
    for row in rows:
        try:
            words, per_item = float(row["words_13w_central"]), float(row["yield_fetched"])
        except (KeyError, TypeError, ValueError):
            continue
        if words > 0 and per_item > 0:
            out[row["outlet_id"]] = {"items_per_day": round(words / 91 / per_item, 1), "words_per_item": round(per_item, 1)}
    return out


def make_block(quarter: str, priors: Mapping[str, Mapping[str, float]], *, seed: str | None = None) -> dict[str, Any]:
    block = {"version": VERSION, "quarter": quarter, "seed": seed or f"coprepan/{quarter}/{VERSION}", **DEFAULTS,
             "prior": {o: dict(priors[o]) for o in sorted(priors)}, "prior_default": dict(PRIOR_DEFAULT)}
    validate_block(block)
    return block


def with_quota(plan: Mapping[str, Any], quarter: str, priors: Mapping[str, Mapping[str, float]], *, seed: str | None = None) -> dict[str, Any]:
    """For the plan derivation: a copy of ``plan`` with the quota block (priors of its own outlets only) and, in the budget, the
    quarter's target and ceiling. Call it last, then ``intake.validate_plan``; the plan's digest covers both."""
    ceiling = ceiling_for(quarter)
    if ceiling is None:
        raise QuotaError(f"{quarter} has no ceiling: a quota is for {FIRST_QUOTA_QUARTER} and later")
    out = copy.deepcopy(dict(plan))
    named = {outlet["outlet_id"] for outlet in out["outlets"]}
    out["budget"] = {**out["budget"], "target_body_words_per_country": target_for(quarter), "ceiling_body_words_per_country": ceiling}
    out["quota"] = make_block(quarter, {o: p for o, p in priors.items() if o in named}, seed=seed)
    return out


# --- sampling ---------------------------------------------------------------------------------------------


def u(seed: str, identifier: str) -> float:
    """The fixed number in [0, 1) of an identifier: the first 52 bits of ``sha256(seed|identifier)``."""
    return int(hashlib.sha256(f"{seed}|{identifier}".encode("utf-8")).hexdigest()[:13], 16) / 16 ** 13


def listed_day(first_listed_at: str) -> date:
    return datetime.fromisoformat(first_listed_at.replace("Z", "+00:00")).astimezone(timezone.utc).date()


def allocate(supply: Mapping[str, float], budget: float, exponent: float) -> dict[str, float]:
    """Words per outlet: ``min(supply, k * supply^exponent)`` with ``k`` such that they add up to ``budget``; everything when the
    supply does not reach it."""
    keys = sorted(supply)
    if sum(supply[o] for o in keys) <= budget:
        return dict(supply)
    positive = [o for o in keys if supply[o] > 0]
    low, high = 0.0, max(supply[o] ** (1 - exponent) for o in positive)          # at ``high`` every outlet gives all it has
    for _ in range(100):
        k = (low + high) / 2
        if sum(min(supply[o], k * supply[o] ** exponent) for o in positive) > budget:
            high = k
        else:
            low = k
    return {o: min(supply[o], low * supply[o] ** exponent) if supply[o] > 0 else 0.0 for o in keys}


def compute_rates(block: Mapping[str, Any], *, day: date, target: int, outlets: Iterable[Mapping[str, Any]],
                  countries: Mapping[str, Mapping[str, int]], previous: Mapping[str, float] | None = None) -> dict[str, Any]:
    """The rates of one day.

    ``outlets``: ``{outlet_id, country_id, listed, observed_days, processed_documents, words_in_quarter, answered_share,
    items_per_day_cap (or None), blocked}``. ``countries``: ``{accepted, exact_copy_words, expected}``. ``previous``: given when
    the stock is not current -- no rate then exceeds the outlet's last one. Returns ``{"countries": ..., "outlets": ...}``.
    """
    quarter = quarter_from(block["quarter"])
    days_in_quarter = (quarter.end - quarter.start).days + 1
    days_left = max(1, (quarter.end - max(day, quarter.start)).days + 1)
    rows: dict[str, dict[str, Any]] = {}
    supply: dict[str, dict[str, float]] = {}
    for outlet in sorted(outlets, key=lambda o: o["outlet_id"]):
        identifier, prior = outlet["outlet_id"], block["prior"].get(outlet["outlet_id"], block["prior_default"])
        documents = outlet["processed_documents"]        # words without their count of documents say nothing about one
        words = ((block["prior_documents"] * prior["words_per_item"] + (outlet["words_in_quarter"] if documents else 0))
                 / (block["prior_documents"] + documents))
        items = (block["prior_days"] * prior["items_per_day"] + outlet["listed"]) / (block["prior_days"] + outlet["observed_days"])
        cap = outlet.get("items_per_day_cap")
        given = 0.0 if outlet["blocked"] else (items if cap is None else min(items, cap)) * words * outlet["answered_share"]
        supply.setdefault(outlet["country_id"], {})[identifier] = given
        rows[identifier] = {"country_id": outlet["country_id"], "items_per_day": round(items, 2), "words_per_item": round(words, 1),
                            "answered_share": round(outlet["answered_share"], 4), "supply_words_per_day": round(given),
                            "blocked": bool(outlet["blocked"])}
    out: dict[str, dict[str, Any]] = {}
    for country, given in sorted(supply.items()):
        held = countries.get(country) or {}
        accepted, copies, expected = (int(held.get(name, 0)) for name in ("accepted", "exact_copy_words", "expected"))
        missing = max(0, target - (accepted - copies) - expected)
        budget = min(missing / days_left, block["day_cap_factor"] * target / days_in_quarter)
        total = sum(given.values())
        state = REACHED if budget <= 0 else COMPLETE if total <= budget else SAMPLED
        words = allocate(given, budget, block["outlet_exponent"]) if state == SAMPLED else {}
        for identifier, value in given.items():
            rate = 1.0 if state == COMPLETE else 0.0 if state == REACHED or value <= 0 else min(1.0, words[identifier] / value)
            if previous is not None and identifier in previous:
                rate = min(rate, previous[identifier])
            rows[identifier]["rate"] = round(rate, 6)
        out[country] = {"accepted": accepted, "exact_copy_words": copies, "expected": expected, "days_left": days_left,
                        "budget": round(budget), "supply": round(total), "state": state}
    return {"countries": out, "outlets": rows}


def braked(words: float, ceiling: int, day_budget: float) -> bool:
    """Whether no further article of a country may be started: accepted and expected ``words`` have reached the ceiling minus
    the reserve (the larger of :data:`BRAKE_RESERVE_WORDS` and a day's budget)."""
    return words >= ceiling - max(BRAKE_RESERVE_WORDS, day_budget)


# --- the rates files --------------------------------------------------------------------------------------


def rates_directory(runtime: Path, quarter: str) -> Path:
    return Path(runtime) / "sampling" / quarter / "rates"


class RateBook:
    """The rates files of a quarter: ``<day>.json``, written once by whoever needs the day first, and ``<day>.<n>.json`` for
    outlets a later plan of the same day adds. Of one day, the first file that names an outlet decides it."""

    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)
        self.load()

    def load(self) -> None:
        self.days: dict[date, dict[str, float]] = {}
        self.countries: dict[date, dict[str, dict[str, Any]]] = {}
        blocked: set[tuple[date, str]] = set()           # outlets that could give nothing that day: their 0 is no last rate
        names =[(m.group(1), int(m.group(2) or 0), p) for p in (self.directory.glob("*.json") if self.directory.is_dir() else ())
                 if (m := _RATES_NAME.match(p.name))]
        for text, _, path in sorted(names, key=lambda row: row[:2]):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                if record["schema"] != RATES_SCHEMA or record["epoch"] != text:
                    raise QuotaError("not the rates of that day")
                day = date.fromisoformat(text)
                rates = {o: float(row["rate"]) for o, row in record["outlets"].items()}
                countries = dict(record["countries"])
            except (OSError, ValueError, KeyError, TypeError) as error:
                raise QuotaError(f"rates file {path.name}: {error}") from error
            held = self.days.setdefault(day, {})
            for outlet, rate in rates.items():
                if outlet not in held:
                    held[outlet] = rate
                    if record["outlets"][outlet].get("blocked"):
                        blocked.add((day, outlet))
            known = self.countries.setdefault(day, {})
            for country, row in countries.items():
                known.setdefault(country, row)
        self._blocked = blocked
        self._ordered = sorted(self.days)                # asked once per queued candidate and cycle

    def rate_of(self, outlet_id: str, listed: date) -> tuple[date, float] | None:
        """``(day of the file, rate)`` for a candidate first listed on ``listed``; ``None`` while no file decides it."""
        for day in self._ordered[bisect_left(self._ordered, listed):]:
            if outlet_id in self.days[day]:
                return day, self.days[day][outlet_id]
        return None

    def missing(self, day: date, outlet_ids: Iterable[str]) -> list[str]:
        return sorted(set(outlet_ids) - set(self.days.get(day, {})))

    def latest(self, before: date) -> dict[str, float]:
        """The last rate of every outlet from days before ``before`` on which it could give something."""
        out: dict[str, float] = {}
        for day in sorted(self.days):
            if day < before:
                out.update({o: rate for o, rate in self.days[day].items() if (day, o) not in self._blocked})
        return out

    def write(self, record: Mapping[str, Any]) -> Path | None:
        """Write the rates of ``record["epoch"]``: the day's file, or a further one holding only the outlets the day does not
        name yet. ``None`` when nothing is left to add. Never rewrites a file."""
        day = date.fromisoformat(record["epoch"])
        number = 0
        while True:
            self.load()
            wanted = self.missing(day, record["outlets"])
            if not wanted:
                return None
            name = f"{record['epoch']}.json" if number == 0 else f"{record['epoch']}.{number}.json"
            outlets = {o: record["outlets"][o] for o in wanted}
            try:
                write_bytes_exclusive(self.directory / name, record_json({**record, "schema": RATES_SCHEMA, "outlets": outlets}))
            except FileExistsError:
                number += 1
                continue
            self.load()
            return self.directory / name


__all__ = ["VERSION", "RATES_SCHEMA", "QuotaError", "TARGET_BODY_WORDS", "TARGET_BODY_WORDS_UNTIL_2026", "CEILING_BODY_WORDS", "FIRST_QUOTA_QUARTER",
           "BRAKE_RESERVE_WORDS", "SUPPLY_DAYS", "ANSWERS_LOOKED_AT", "ANSWERS_NEEDED", "COMPLETE", "SAMPLED", "REACHED", "HELD_BY_CEILING",
           "target_for", "ceiling_for", "validate_block", "make_block", "with_quota", "priors_from_measures", "u", "listed_day", "allocate",
           "compute_rates", "braked", "rates_directory", "RateBook"]
