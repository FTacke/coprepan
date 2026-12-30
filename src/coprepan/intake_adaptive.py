"""One cycle of ``intake-controller/5``, and the units it publishes (CPD-0059).

The controller of :mod:`coprepan.intake` with three differences:

1. **Where it looks** is decided item by item by :mod:`coprepan.adaptive`, from the scientific stock
   (:mod:`coprepan.exchange`) and what this intake has fetched since: new articles first, then the backlog of the quarter
   and a small share of date clarifications, the country furthest behind its target first.
2. **How much** is bounded by rolling windows of 24 hours (the fetcher's), not by quotas per hour and newspaper; the
   backlog is paced so that the daily budget lasts the day.
3. **What it delivers:** after a cycle's answers are preserved, the cycle's run is published as a closed, write-once unit
   that scientific processing may read while the intake goes on.

A plan with a ``quota`` block (CPD-0092, :mod:`coprepan.quota`) changes the second point: every listed candidate is sampled at
a recorded rate per outlet and day, the steps by coverage level (caps per cycle, half as many polls) are off, and no article
of a country is started near its ceiling. Polls are never held back.
"""

from __future__ import annotations

import json
from collections import Counter, deque
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from . import (acquisition, adaptive, canary_driver, candidate_filter, exchange, extraction, http_acquisition, intake as I,
               pack, preservation, preservation_worker, quarter, quarter_intake, quota, schedule)
from .canonical import sha256_file
from .identity import format_instant

ESCALATIONS_FILE = "escalations.jsonl"
STATE_WRITE_SECONDS = 60              # the state file is a view: written about once a minute while items are asked
REFUSED_OUTLET_SECONDS = 300          # an outlet a limit would refuse is left alone this long; its candidates stay due
LAST_START_MARGIN_SECONDS = 120       # no poll or item is begun this close to the intake's last decision
ORIGIN_INTERVAL_SECONDS = 10.0        # the minimum between two requests of one origin (the fetcher enforces it; this only
                                      # decides whom to ask meanwhile)


def _instant(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def adaptive_state(state: dict[str, Any]) -> dict[str, Any]:
    return state.setdefault("adaptive", {"allocation": adaptive.ALLOCATION_VERSION, "stock": None, "coverage": None, "captured": {},
                                         "unpublished": {}, "units_published": 0, "units_local_published": 0, "cycles": [], "quiet_polls": {},
                                         "preservation_seconds": None, "left": {}})


# --- the stock ----------------------------------------------------------------------------------------


def read_stock(env: "I.Environment", state: dict[str, Any], state_dir: Path) -> tuple[exchange.Stock | None, str]:
    """The newest stock of the quarter and how far it can be relied on. A change of that is logged, and everything but
    ``FRESH`` is an escalation on record."""
    now = env.clock()
    label = quarter.current_quarter(now, None).label
    stock, status, detail = exchange.read_latest_stock(env.workspace.root, label, now=now)
    held = adaptive_state(state)
    previous = (held["stock"] or {}).get("status")
    held["stock"] = {"status": status, "quarter": label, "name": stock.name if stock else None, "sha256": stock.sha256 if stock else None,
                     "generated_at": format_instant(stock.generated_at) if stock else None, "read_at": format_instant(now), "detail": detail[:400]}
    if status != previous:
        effect = f"backlog paced at {adaptive.BACKLOG_PACE[status]:.0%} of the even daily rate; new articles are not held back"
        if status != exchange.FRESH or previous is not None:
            with open(Path(state_dir) / ESCALATIONS_FILE, "a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps({"at": format_instant(now), "cycle": state["cycle"], "kind": "scientific_stock", "status": status,
                                         "detail": detail[:400], "effect": effect}, ensure_ascii=False) + "\n")
        I._log(state_dir, ("ESCALATION: " if status != exchange.FRESH else "") + f"scientific stock {status}: {detail[:200]}; {effect}")
    return stock, status


def captured_rows(state: Mapping[str, Any]):
    for key, count in (state.get("adaptive") or {}).get("captured", {}).items():
        run_id, outlet_id, month = key.split("|")
        yield run_id, outlet_id, month or None, count


def coverage_now(env: "I.Environment", plan: Mapping[str, Any], budget: "I.IntakeBudget", state: Mapping[str, Any],
                 stock: exchange.Stock | None) -> adaptive.Coverage:
    countries = {o["outlet_id"]: o["country_id"] for o in plan["outlets"]}
    return adaptive.Coverage(countries, budget.target_body_words_per_country, stock, captured_rows(state))


# --- the queues of a cycle ----------------------------------------------------------------------------


class OutletQueue:
    """What one outlet could be asked for in this cycle. Nothing leaves it except by being asked (or by turning out not to
    be askable), so what is left at the end of the cycle is exactly what was not asked."""

    def __init__(self, new: Sequence[Any] = (), backlog: Sequence[Any] = (), clarify: Sequence[Any] = ()) -> None:
        self.new = deque(new)
        self.clarify = deque(clarify)
        self.backlog: dict[str, deque] = {}
        for chosen in backlog:                                           # already newest first
            self.backlog.setdefault(chosen.classification.day.strftime("%Y-%m"), deque()).append(chosen)

    def months(self) -> list[str]:
        return sorted(month for month, items in self.backlog.items() if items)

    def counts(self) -> dict[str, int]:
        return {"new": len(self.new), "backlog": sum(len(items) for items in self.backlog.values()), "clarify": len(self.clarify)}


def build_queues(env: "I.Environment", outlets: Sequence[Mapping[str, Any]], loaded: dict[str, Any], state: Mapping[str, Any],
                 started_at: datetime, cycle_started: datetime,
                 selected: Callable[[str, Mapping[str, Any], Any], bool] | None = None) -> tuple[dict[str, OutletQueue], Counter]:
    index = loaded.setdefault("dates", quarter_intake.DateIndex())
    index.update(loaded["tables"])
    histories = schedule.histories(loaded["log"].rows())
    own: dict[str, dict[str, Any]] = {o["outlet_id"]: {} for o in outlets}
    for identifier, row in loaded["tables"].candidates.items():
        if row["outlet_id"] in own:
            own[row["outlet_id"]][identifier] = row
    queues: dict[str, OutletQueue] = {}
    classes: Counter[str] = Counter()
    decisions = loaded["qualifications"].rows
    for outlet in outlets:
        identifier = outlet["outlet_id"]
        record = env.registry.resolve(identifier)
        tiers, met = quarter_intake.outlet_queue(
            own[identifier], histories, index, timezone_name=record.get("timezone"), now=env.clock(), started_at=started_at,
            first_poll_done=state["first_poll_done"], channel_kinds={c["channel_id"]: c["kind"] for c in record["channels"]},
            new_window=timedelta(0), scope_at=cycle_started)
        classes.update(met)
        ruleset = candidate_filter.ruleset_id((env.candidate_rules or {}).get(identifier))

        def askable(chosen: Any, ruleset: str = ruleset) -> bool:
            row = decisions.get((chosen.candidate_id, ruleset))
            return row is None or row["decision"] == candidate_filter.QUALIFIED

        new, backlog, clarify = (list(filter(askable, tiers[tier])) for tier in
                                 (quarter_intake.NEW, quarter_intake.BACKLOG, quarter_intake.CLARIFY))
        if selected is not None:                        # a quota (CPD-0092): only what the sample holds
            new, backlog, clarify = ([c for c in tier if selected(identifier, own[identifier][c.candidate_id], c)]
                                     for tier in (new, backlog, clarify))
            # a candidate known only from being newly listed is askable only while this intake runs: it goes first
            clarify.sort(key=lambda c: c.classification.basis != "new_listing")
        queues[identifier] = OutletQueue(new, backlog, clarify)
    return queues, classes


# --- the quota of a plan (CPD-0092) -------------------------------------------------------------------


class QuotaGate:
    """The sample of one cycle: the rates on record, and what the selection record says about a candidate that is asked."""

    def __init__(self, block: Mapping[str, Any], book: "quota.RateBook") -> None:
        self.block, self.book = block, book
        self.decisions: dict[str, dict[str, Any]] = {}
        self.left_out: Counter[str] = Counter()           # why a queued candidate is not asked

    def __call__(self, outlet_id: str, row: Mapping[str, Any], chosen: Any) -> bool:
        if chosen.classification.quarter != self.block["quarter"]:
            self.left_out["another_quarter"] += 1
            return False
        found = self.book.rate_of(outlet_id, quota.listed_day(row["first_listed_at"]))
        if found is None:
            self.left_out["no_rate_yet"] += 1             # decided by the file of a later day
            return False
        number = quota.u(self.block["seed"], chosen.candidate_id)
        if number >= found[1]:
            self.left_out["not_sampled"] += 1
            return False
        self.decisions[chosen.candidate_id] = {"epoch": found[0].isoformat(), "rate": found[1], "u": round(number, 8)}
        return True


def listing_counts(env: "I.Environment", outlets: Sequence[Mapping[str, Any]], loaded: dict[str, Any], day: date,
                   block_quarter: str) -> dict[str, tuple[int, int]]:
    """``outlet -> (articles of the quarter first listed in the last complete days before ``day``, of those days how many were
    observed)``. A day is observed when anything was first listed for any outlet of the plan, and for an outlet not before its
    first listing. An undated candidate counts when it was not in the first reading of its channel (it was then new)."""
    since, records = day - timedelta(days=quota.SUPPLY_DAYS), {}
    for outlet in outlets:
        records[outlet["outlet_id"]] = env.registry.resolve(outlet["outlet_id"])
    first_of_outlet: dict[str, str] = {}
    first_of_channel: dict[str, str] = {}
    recent: list[tuple[str, str, Mapping[str, Any]]] = []
    for identifier, row in loaded["tables"].candidates.items():
        outlet_id = row["outlet_id"]
        if outlet_id not in records:
            continue
        listed = row["first_listed_at"]
        channel = row.get("first_channel_id") or ""
        first_of_outlet[outlet_id] = min(first_of_outlet.get(outlet_id, listed), listed)
        first_of_channel[channel] = min(first_of_channel.get(channel, listed), listed)
        if since.isoformat() <= listed[:10] < day.isoformat():
            recent.append((outlet_id, identifier, row))
    index = loaded.setdefault("dates", quarter_intake.DateIndex())
    index.update(loaded["tables"])
    now = env.clock()
    counts: Counter[str] = Counter()
    days: set[str] = set()
    for outlet_id, identifier, row in recent:
        days.add(row["first_listed_at"][:10])
        record = records[outlet_id]
        ruleset = candidate_filter.ruleset_id((env.candidate_rules or {}).get(outlet_id))
        decision = loaded["qualifications"].rows.get((identifier, ruleset))
        if decision is not None and decision["decision"] != candidate_filter.QUALIFIED:
            continue
        found = quarter.classify(published=index.published.get(identifier, []), modified=index.modified.get(identifier, []),
                                 url=row.get("fetch_url"), timezone_name=record.get("timezone"), now=now)
        channel = row.get("first_channel_id") or ""
        newly = (found.label == quarter.UNKNOWN
                 and {c["channel_id"]: c["kind"] for c in record["channels"]}.get(channel) in ("rss", "atom", "section_page")
                 and _instant(row["first_listed_at"]) > _instant(first_of_channel[channel]))
        if found.quarter == block_quarter and (found.label in (quarter.CURRENT, quarter.UNKNOWN_PLAUSIBLE) or newly):
            counts[outlet_id] += 1
    return {o: (counts[o], sum(1 for d in days if o in first_of_outlet and d >= first_of_outlet[o][:10])) for o in records}


def answered_shares(rows: Sequence[Mapping[str, Any]]) -> dict[str, float]:
    """The 2xx (or 304) share of each outlet's last item requests that a server answered; an outlet with too few is left out."""
    last: dict[str, deque] = {}
    for row in rows:
        status = (row.get("result") or {}).get("status")
        if row.get("event") != "FINISHED" or row.get("fetch_kind") != "item" or not isinstance(status, int) or not row.get("candidate_id"):
            continue
        outlet_id = row["candidate_id"].split(":cand:")[0]
        last.setdefault(outlet_id, deque(maxlen=quota.ANSWERS_LOOKED_AT)).append(200 <= status < 300 or status == 304)
    return {o: sum(found) / len(found) for o, found in last.items() if len(found) >= quota.ANSWERS_NEEDED}


def quota_gate(env: "I.Environment", plan: Mapping[str, Any], outlets: Sequence[Mapping[str, Any]],
               loaded: dict[str, Any], stock: exchange.Stock | None, stock_status: str, coverage: adaptive.Coverage,
               access_holds: Mapping[str, str]) -> QuotaGate:
    """The gate of a cycle; computes and writes today's rates if no file names every outlet of the plan yet."""
    block = plan["quota"]
    book = quota.RateBook(quota.rates_directory(env.workspace.root, block["quarter"]))
    now = env.clock()
    day = now.astimezone(timezone.utc).date()
    span = quota.quarter_from(block["quarter"])
    # no rates outside the quarter: the stock is then another quarter's, and its rates would bound the first days of this one
    if not span.start <= day <= span.end or not book.missing(day, [o["outlet_id"] for o in outlets]):
        return QuotaGate(block, book)
    listed = listing_counts(env, outlets, loaded, day, block["quarter"])
    shares = answered_shares(loaded["log"].rows())
    inputs = []
    for outlet in outlets:
        identifier = outlet["outlet_id"]
        allowed = (outlet.get("allowance") or {}).get("item_requests")
        count, observed = listed[identifier]
        inputs.append({
            "outlet_id": identifier, "country_id": outlet["country_id"], "listed": count, "observed_days": observed,
            "processed_documents": stock.outlets[identifier].processed_documents if stock and identifier in stock.outlets else 0,
            "words_in_quarter": coverage.qualified[identifier], "answered_share": shares.get(identifier, 1.0),
            "items_per_day_cap": allowed, "blocked": allowed == 0 or bool(set(outlet["web_origins"]) & set(access_holds))})
    countries: dict[str, dict[str, int]] = {}
    for identifier, country in coverage.countries.items():          # also an outlet the stock counts and the plan no longer asks
        row = countries.setdefault(country, {"accepted": 0, "exact_copy_words": 0, "expected": 0})
        row["accepted"] += coverage.qualified[identifier]
        row["expected"] += coverage.expected[identifier]
    for country, words in (stock.exact_copy_words if stock else {}).items():
        if country in countries:
            countries[country]["exact_copy_words"] = words
    computed = quota.compute_rates(block, day=day, target=plan["budget"]["target_body_words_per_country"], outlets=inputs,
                                   countries=countries, previous=None if stock_status == exchange.FRESH else book.latest(day))
    book.write({"epoch": day.isoformat(), "quarter": block["quarter"], "version": block["version"], "seed": block["seed"],
                "made_by": plan["intake_id"], "made_at": format_instant(now),
                "stock": {"status": stock_status, "name": stock.name if stock else None, "sha256": stock.sha256 if stock else None},
                **computed})
    return QuotaGate(block, book)


def _new_picks(loaded: dict[str, Any], state_dir: Path, window_seconds: int) -> adaptive.RollingCounter:
    """The new articles asked per outlet in the last window (read back from the selection record after a restart)."""
    if "new_picks" not in loaded:
        counter = adaptive.RollingCounter(window_seconds)
        path = Path(state_dir) / I.SELECTION_FILE
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                if row.get("tier") == quarter_intake.NEW:
                    counter.add(row["outlet_id"], _instant(row["at"]))
        loaded["new_picks"] = counter
    return loaded["new_picks"]


# --- one cycle ----------------------------------------------------------------------------------------


def cycle(env: "I.Environment", plan: Mapping[str, Any], state: dict[str, Any], state_dir: Path, budget: "I.IntakeBudget",
          fetcher: "I.IntakeFetcher", run_: Any, outlets: Sequence[Mapping[str, Any]], loaded: dict[str, Any], started_at: datetime,
          cycle_started: datetime, deadline: datetime, waiting: set[str], holds: Mapping[str, str],
          counts: Counter[str]) -> tuple[str | None, dict[str, Any] | None]:
    """Returns ``(why no more is asked, or None; the state of a stopped intake, or None)`` -- as the other controllers."""
    held = adaptive_state(state)
    block = plan.get("quota")                                 # CPD-0092: absent -> everything below as without it
    held["unpublished"].setdefault(run_.run_id, [])           # every run is delivered, also one that fetched nothing
    stock, stock_status = read_stock(env, state, state_dir)
    coverage = coverage_now(env, plan, budget, state, stock)
    cycle_end = min(cycle_started + timedelta(seconds=budget.cycle_seconds), fetcher.last_decision_at)
    draining = bool(budget.drain_seconds) and cycle_started >= deadline - timedelta(seconds=budget.drain_seconds)
    packs_of: dict[str, set[str]] = {o["outlet_id"]: set() for o in outlets}

    def stop_requested() -> bool:
        # A request is decided, paced (robots file first) and only then sent: one begun shortly before the last moment would
        # be refused between those steps and end the controller. So nothing is begun in the last two minutes.
        return (env.clock() >= fetcher.last_decision_at - timedelta(seconds=LAST_START_MARGIN_SECONDS)
                or (state_dir / I.STOP_FILE).exists())

    def withdrawn() -> str | None:
        return env.still_permitted() if env.still_permitted is not None else None

    def acquire(outlet: Mapping[str, Any], channels: list[str], items: int, only: list[str] | None) -> dict[str, Any] | None:
        try:
            summary = http_acquisition.run_http_acquisition(
                env.workspace, env.registry, run_, outlet["outlet_id"], fetcher=fetcher, channel_ids=channels, budget=budget.discovery,
                max_item_fetches=items, schedule_policy=env.schedule_policy, clock=env.clock, candidate_rules=env.candidate_rules,
                tables=loaded["tables"], request_log=loaded["log"], qualifications=loaded["qualifications"], ledger=loaded["ledger"],
                only=only, candidate_rows=loaded.get("candidate_rows") if only is not None else None)
        except I._OUTLET_ERRORS as error:
            state["errors"].append({"at": format_instant(env.clock()), "cycle": state["cycle"], "outlet_id": outlet["outlet_id"],
                                    "error": f"{type(error).__name__}: {str(error)[:300]}"})
            I._log(state_dir, f"outlet error {outlet['outlet_id']}: {type(error).__name__}: {str(error)[:200]}")
            loaded.update(I._held_evidence(env, None))          # as it is on disk, whatever the failed call left in memory
            loaded["candidate_rows"] = http_acquisition.CandidateRows(loaded["log"])
            return None
        packs_of[outlet["outlet_id"]].update(summary["open_pack_ids"])
        if summary["open_pack_ids"]:
            known = set(held["unpublished"].get(run_.run_id, []))
            held["unpublished"][run_.run_id] = sorted(known | set(summary["open_pack_ids"]))
        counts.update({f"requests_{key}": value for key, value in summary["requests"].items()})
        counts["candidates_requested"] += summary["candidates_requested"]
        return summary

    def too_many_errors() -> bool:
        return len([e for e in state["errors"] if e["cycle"] == state["cycle"]]) > max(5, len(outlets) // 3)

    def systemic() -> tuple[None, dict[str, Any]]:
        return None, I._stop(state_dir, state, I.FAILED, "more than a third of the outlets failed in one cycle: a systemic fault, not an outlet's")

    def is_held(outlet: Mapping[str, Any]) -> bool:
        return bool(set(outlet["web_origins"]) & set(fetcher.access_holds))

    # 1. polls, one channel per outlet and turn, so that consecutive requests go to different origins
    ratios = coverage.ratios()
    reachable = []
    for outlet in outlets:
        if is_held(outlet):
            state["holds"][outlet["outlet_id"]] = "an origin of the outlet is held"
            continue
        reachable.append(outlet)
    due: dict[str, list[Mapping[str, Any]]] = {}
    for outlet in reachable:
        # under a quota a channel is never polled less for the words of its country: what no poll sees is lost
        stretch = 1 if block else adaptive.POLL_STRETCH[adaptive.level_of(ratios[outlet["country_id"]])]
        channels = []
        for channel in ([] if draining else outlet["channels"]):
            if channel["url"] in fetcher.access_holds:
                continue
            last = state["channel_last_poll"].get(channel["channel_id"])
            interval = channel["poll_seconds"] * (2 if held["quiet_polls"].get(channel["channel_id"], 0) >= 2 else 1) * stretch
            if last is None or env.clock() - _instant(last) >= timedelta(seconds=interval - 60):
                channels.append(channel)
        due[outlet["outlet_id"]] = channels
    before = fetcher.total
    turn = 0
    while any(len(channels) > turn for channels in due.values()) and not stop_requested():
        for outlet in reachable:
            channels = due[outlet["outlet_id"]]
            if turn >= len(channels) or stop_requested() or is_held(outlet):
                continue
            if withdrawn() is not None:
                return None, I._stop(state_dir, state, I.BLOCKED, withdrawn())
            identifier = channels[turn]["channel_id"]
            if fetcher.refusal(outlet["outlet_id"], acquisition.FETCH_KIND_CHANNEL_DOCUMENT, channels[turn]["url"]) is not None:
                continue                                   # a ceiling would refuse it: not asked, and still due
            summary = acquire(outlet, [identifier], 0, None)
            if too_many_errors():
                return systemic()
            state["channel_last_poll"][identifier] = format_instant(cycle_started)
            state["first_poll_done"].setdefault(identifier, format_instant(env.clock()))
            if summary is not None:
                polled = [d for d in summary["discovery"] if d["channel_id"] == identifier]
                fresh = sum(d["candidates_new"] for d in polled)
                if fresh or any(http_acquisition.answered(d) for d in polled):
                    held["quiet_polls"][identifier] = 0 if fresh else held["quiet_polls"].get(identifier, 0) + 1
        turn += 1
        state["requests_total"] = fetcher.total
        state["last_checkpoint_at"] = format_instant(env.clock())
        I.write_state(state_dir, state)
    polls = fetcher.total - before

    # 2. items, one at a time, whoever is furthest behind first
    gate = (quota_gate(env, plan, outlets, loaded, stock, stock_status, coverage, fetcher.access_holds)
            if block else None)                               # after the polls: the day the rates are for has begun
    queues, classes = build_queues(env, outlets, loaded, state, started_at, cycle_started, selected=gate)
    queued = {tier: sum(q.counts()[tier] for q in queues.values()) for tier in ("new", "backlog", "clarify")}
    loaded["candidate_rows"] = loaded.get("candidate_rows") or http_acquisition.CandidateRows(loaded["log"])
    day_budgets = ({country: row["budget"] for day in sorted(gate.book.countries) for country, row in gate.book.countries[day].items()}
                   if gate else {})                           # the newest file that names a country decides
    at_ceiling: set[str] = set()
    new_picks = _new_picks(loaded, state_dir, budget.limit_window_seconds)
    pace = adaptive.hourly_pace(budget.requests_per_window, budget.limit_window_seconds, stock_status)
    # The backlog is also spread within the hour (at most twice its even rate): asked in a burst, the pace would be spent on
    # whoever is ready while the country furthest behind waits out the pacing of its origin.
    spacing = timedelta(seconds=adaptive.BACKLOG_SPACING * 3600 / max(1, pace))
    next_backlog: datetime | None = None
    by_id = {o["outlet_id"]: o for o in reachable}
    interval = {o["outlet_id"]: max(ORIGIN_INTERVAL_SECONDS, float(o.get("robots_crawl_delay_seconds_observed") or 0)) for o in reachable}
    clarify_per_outlet = budget.clarification_items_per_outlet_cycle
    last_asked: dict[str, datetime] = {}
    refused_until: dict[str, datetime] = {}
    taken: Counter[tuple[str, str]] = Counter()            # (tier, outlet) in this cycle
    requested: Counter[str] = Counter()
    by_country: Counter[str] = Counter()
    not_askable = paced_waits = 0
    reserve_seconds = held["preservation_seconds"] if held["preservation_seconds"] is not None else 600.0
    items_end = max(cycle_started + timedelta(seconds=budget.cycle_seconds / 2), cycle_end - timedelta(seconds=reserve_seconds))
    items_end = min(items_end, cycle_end)
    selection = state_dir / I.SELECTION_FILE
    written = env.clock()

    def leaves_room_for_new(identifier: str, now: datetime) -> bool:
        items, transport = fetcher.window_use(identifier)
        reserve = adaptive.new_reserve(new_picks.count(identifier, now))
        own = fetcher.allowances.get(identifier) or {}
        item_limit = own.get("item_requests", budget.item_requests_per_outlet)
        return items < item_limit - min(reserve, item_limit) and transport < budget.transport_requests_per_outlet - reserve

    while env.clock() < items_end and not stop_requested():
        if withdrawn() is not None:
            return None, I._stop(state_dir, state, I.BLOCKED, withdrawn())
        now = env.clock()
        if fetcher.total >= budget.total_requests:
            break
        if fetcher.requests_in_window() >= budget.requests_per_window:
            I.pause(env, min(60.0, max(1.0, (items_end - now).total_seconds())))
            continue
        ratios = coverage.ratios()
        # a quota steers by its rates, not by levels: every country is then asked as one that is below its target
        levels = {country: adaptive.BELOW if block else adaptive.level_of(ratio) for country, ratio in ratios.items()}
        if block:                                          # the brake: accepted and expected words near the ceiling
            at_ceiling.update(c for c, ratio in ratios.items() if quota.braked(
                ratio * budget.target_body_words_per_country, budget.ceiling_body_words_per_country, day_budgets.get(c, 0)))
        alive = [i for i, o in by_id.items()
                 if not is_held(o) and refused_until.get(i, now) <= now and o["country_id"] not in at_ceiling]

        def level(identifier: str) -> str:
            return levels[by_id[identifier]["country_id"]]

        def under(cap: int | None, tier: str, identifier: str) -> bool:
            return cap is None or taken[(tier, identifier)] < cap

        new_pool = [i for i in alive if queues[i].new and under(adaptive.NEW_PER_OUTLET_CYCLE[level(i)], "new", i)]
        backlog_pool, clarify_pool = [], []
        waiting_for_pace = False
        for identifier in alive:
            cap = adaptive.BACKLOG_PER_OUTLET_CYCLE[level(identifier)]
            months = queues[identifier].months()
            if level(identifier) == adaptive.REACHED and months:
                behind = adaptive.months_behind(coverage, by_id[identifier]["country_id"], now.date())
                months = [m for m in months if m in behind]
            has_backlog = bool(months) and under(cap, "backlog", identifier)
            has_clarify = (bool(queues[identifier].clarify) and level(identifier) == adaptive.BELOW
                           and taken[("clarify", identifier)] < clarify_per_outlet)
            if not (has_backlog or has_clarify) or not leaves_room_for_new(identifier, now):
                continue
            if has_backlog:
                backlog_pool.append(identifier)
            if has_clarify:
                clarify_pool.append(identifier)
        pace_wait = 30.0
        if (backlog_pool or clarify_pool) and fetcher.requests_last_hour() >= pace:
            backlog_pool, clarify_pool, waiting_for_pace = [], [], True
        elif (backlog_pool or clarify_pool) and next_backlog is not None and now < next_backlog:
            backlog_pool, clarify_pool, waiting_for_pace = [], [], True
            pace_wait = (next_backlog - now).total_seconds()

        def ready(pool: list[str]) -> list[str]:
            return [i for i in pool if i not in last_asked or (now - last_asked[i]).total_seconds() >= interval[i]]

        clarify_turn = requested["clarify"] < adaptive.CLARIFY_SHARE * (requested["backlog"] + requested["clarify"] + 1)
        other = [("clarify", clarify_pool), ("backlog", backlog_pool)] if clarify_turn else [("backlog", backlog_pool), ("clarify", clarify_pool)]
        if backlog_pool and not clarify_turn:
            other = [("backlog", backlog_pool)]                   # clarification keeps to its share while there is backlog
        tier, pool = next(((t, ready(p)) for t, p in [("new", new_pool), *other] if ready(p)), (None, []))
        if tier is None:
            pending = new_pool + backlog_pool + clarify_pool
            if pending:                                            # everybody who has something is waiting out the pacing
                wait = min(interval[i] - (now - last_asked[i]).total_seconds() for i in pending if i in last_asked)
                I.pause(env, min(max(0.5, wait), 5.0, max(0.5, (items_end - now).total_seconds())))
                continue
            if waiting_for_pace or any(at > now for at in refused_until.values()):
                paced_waits += 1
                I.pause(env, min(max(0.5, pace_wait), 30.0, max(0.5, (items_end - now).total_seconds())))
                continue
            break
        chosen_outlet = adaptive.pick(coverage, pool)
        identifier = chosen_outlet.outlet_id
        queue = queues[identifier]
        if tier == "backlog":
            month = adaptive.choose_month(coverage, chosen_outlet.country, queue.months(), now.date(),
                                          only_behind=level(identifier) == adaptive.REACHED)
            source = queue.backlog[month]
        else:
            source = queue.new if tier == "new" else queue.clarify
        candidate = source[0]
        url = loaded["tables"].candidates[candidate.candidate_id]["fetch_url"]
        if fetcher.refusal(identifier, acquisition.FETCH_KIND_ITEM, url) is not None:
            refused_until[identifier] = now + timedelta(seconds=REFUSED_OUTLET_SECONDS)    # not asked: the candidate stays
            continue
        summary = acquire(by_id[identifier], [], 1, [candidate.candidate_id])
        source.popleft()
        if too_many_errors():
            return systemic()
        if summary is None or not summary["candidates_requested"]:
            not_askable += 1                                   # not due by the planner, or the filter refuses it
            continue
        last_asked[identifier] = env.clock()
        taken[(tier, identifier)] += 1
        requested[tier] += 1
        by_country[chosen_outlet.country] += 1
        if tier == "new":
            new_picks.add(identifier, env.clock())
        else:
            next_backlog = now + spacing
        day = candidate.classification.day
        month_of = day.strftime("%Y-%m") if day else None
        coverage.add(identifier, month_of)
        finished = [r for r in loaded["candidate_rows"].of([candidate.candidate_id]) if r["event"] == http_acquisition.EVENT_FINISHED]
        status = (finished[-1].get("result") or {}).get("status") if finished else None
        if isinstance(status, int) and 200 <= status < 300:
            key = f"{run_.run_id}|{identifier}|{month_of or ''}"
            held["captured"][key] = held["captured"].get(key, 0) + 1
        with open(selection, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps({"at": format_instant(env.clock()), "cycle": state["cycle"], "run_id": run_.run_id,
                                     "outlet_id": identifier, "candidate_id": candidate.candidate_id, "tier": tier,
                                     "country_id": chosen_outlet.country, "country_ratio": round(chosen_outlet.ratio, 4),
                                     "quarter_scope": candidate.classification.as_record(),
                                     **({"quota": gate.decisions[candidate.candidate_id]} if gate else {})}, ensure_ascii=False) + "\n")
        if (env.clock() - written).total_seconds() >= STATE_WRITE_SECONDS:
            state["requests_total"], state["items_by_outlet"] = fetcher.total, dict(sorted(fetcher.items_by_outlet.items()))
            state["last_checkpoint_at"] = format_instant(env.clock())
            I.write_state(state_dir, state)
            written = env.clock()
    if too_many_errors():
        return systemic()
    if at_ceiling:
        I._log(state_dir, f"held by the ceiling, items stay due: {', '.join(sorted(at_ceiling))}")
    held["left"] ={identifier: q.counts() for identifier, q in sorted(queues.items()) if any(q.counts().values())}
    left = {tier: sum(q.counts()[tier] for q in queues.values()) for tier in ("new", "backlog", "clarify")}
    held["coverage"] = coverage.snapshot()
    state["requests_total"], state["items_by_outlet"] = fetcher.total, dict(sorted(fetcher.items_by_outlet.items()))
    I.write_state(state_dir, state)

    # 3. preservation, outlet by outlet
    preserve_from = env.clock()
    blocked: str | None = None
    for outlet in reachable:
        identifier = outlet["outlet_id"]
        try:
            if plan["controller"] == I.CONTROLLER_6:
                # /6: seal and hand over; the share is the worker's. What this costs is the sealing (local): seconds, not a pack's
                # two promotions and two re-reads on the share (in7-20261218-24h: 27 to 56 minutes a cycle).
                preserved = preservation_worker.seal_for_worker(env.workspace, sorted(packs_of[identifier]), now=env.clock(), ledger=I._live_ledger(env))
            else:
                preserved = canary_driver._preserve(env.workspace, sorted(packs_of[identifier]), env.preservation_root, env.spool_root,
                                                    env.spool_policy, env.clock)
                canary_driver._derive(env.workspace, env.registry, env.preservation_root, preserved, extraction.BASELINE, env.clock)
            for pack_id, result in preserved.items():
                (waiting.discard if result["state"] == preservation.STATE_PRESERVED else waiting.add)(pack_id)
        except I._OUTLET_ERRORS as error:
            state["errors"].append({"at": format_instant(env.clock()), "cycle": state["cycle"], "outlet_id": identifier,
                                    "error": f"{type(error).__name__}: {str(error)[:300]}"})
            I._log(state_dir, f"preservation error {identifier}: {type(error).__name__}: {str(error)[:200]}")
        now = env.clock()
        state["preservation"] = I._pending_text(waiting)
        state["outlets_done_in_cycle"].append(identifier)
        state["holds"].update({key: value for key, value in fetcher.access_holds.items() if key not in holds})
        state["last_checkpoint_at"] = format_instant(now)
        blocked = I.pending_refusal(env, sorted(waiting), now) or I.io_refusal(env)
        state["held_because"] = blocked
        I.write_state(state_dir, state)
    spent = (env.clock() - preserve_from).total_seconds()
    held["preservation_seconds"] = quarter_intake.blend(held["preservation_seconds"], spent)
    held["cycles"].append({
        "cycle": state["cycle"], "at": format_instant(cycle_started), "stock": stock_status, "pace_per_hour": pace, "poll_requests": polls,
        "classes": dict(sorted(classes.items())), "queued": queued, "requested": dict(sorted(requested.items())),
        "requested_by_country": dict(sorted(by_country.items())), "left_unrequested": left, "not_askable": not_askable,
        "waits_for_pace_or_limit": paced_waits, "requests_total": fetcher.total, "requests_in_window": fetcher.requests_in_window(),
        "items_end": format_instant(items_end), "preservation_seconds": round(spent, 1),
        "country_ratios": {c: row["ratio"] for c, row in (held["coverage"] or {}).items()},
        **({"quota": {"not_asked": dict(sorted(gate.left_out.items())), quota.HELD_BY_CEILING: sorted(at_ceiling)}} if gate else {})})
    I.write_state(state_dir, state)
    return blocked, None


# --- units --------------------------------------------------------------------------------------------


def _selections(state_dir: Path) -> dict[tuple[str, str], dict[str, Any]]:
    path = Path(state_dir) / I.SELECTION_FILE
    out: dict[tuple[str, str], dict[str, Any]] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            out[(row["run_id"], row["candidate_id"])] = {"tier": row["tier"], "quarter_scope": row["quarter_scope"]}
    return out


def _packs_by_run(workspace: Any, run_ids: set[str], only: Sequence[str] | None = None) -> dict[str, list[str]]:
    """The packs that hold records of these runs, read from the packs themselves (after a process ended mid-cycle). ``only``: the packs
    that can hold them by name (outlet and UTC day), when the caller knows the intake's scope; otherwise every pack of the workspace."""
    out: dict[str, set[str]] = {run_id: set() for run_id in run_ids}
    for identifier in (canary_driver.pack_ids(workspace) if only is None else sorted(only)):
        sealed = workspace.packs / f"{identifier}.warc.gz"
        path = sealed if sealed.exists() else workspace.packs / f"{identifier}.warc.gz.open"
        for entry in pack.scan(path, identifier):
            run_id = pack.read_fetch_record(path, entry)["run_id"]
            if run_id in out:
                out[run_id].add(identifier)
    return {run_id: sorted(found) for run_id, found in out.items()}


def reconcile_units(env: "I.Environment", plan: Mapping[str, Any], state: dict[str, Any], only: Sequence[str] | None = None) -> int:
    """Every run of the intake is either published or on the list of those still to be: restores what a process that ended
    mid-cycle did not write down. Returns how many runs were restored. ``only``: see :func:`_packs_by_run`."""
    held = adaptive_state(state)
    runtime = env.workspace.root
    missing = {run_id for run_id in state["run_ids"] if not exchange.unit_path(runtime, plan["intake_id"], run_id).exists()}
    if not missing:
        return 0
    found = _packs_by_run(env.workspace, missing, only)
    restored = 0
    for run_id in missing:
        known = set(held["unpublished"].get(run_id, []))
        if run_id not in held["unpublished"] or set(found[run_id]) - known:
            held["unpublished"][run_id] = sorted(known | set(found[run_id]))
            restored += 1
    return restored


def publish_units(env: "I.Environment", plan: Mapping[str, Any], state: dict[str, Any], state_dir: Path,
                  loaded: dict[str, Any] | None = None) -> list[str]:
    """Publish every closed run whose 2xx item answers are all ``RAW_PRESERVED``; the others wait -- for a run that waits, a local unit
    (:func:`publish_local_units`) when the resource policy allows and the run's packs have a verified second copy. Returns the run ids
    published now (regular units)."""
    held = adaptive_state(state)
    runtime = env.workspace.root
    exchange.units_directory(runtime, plan["intake_id"]).mkdir(parents=True, exist_ok=True)
    still_open = set(acquisition.unfinished_runs(runtime))
    candidates = [r for r in sorted(held["unpublished"]) if r not in still_open]
    if not candidates:
        return []
    loaded = loaded if loaded is not None else {}
    tables = loaded.get("tables") or http_acquisition.discovery_tables(env.workspace)
    dates = loaded.setdefault("dates", quarter_intake.DateIndex())
    dates.update(tables)
    rows = loaded["log"].rows() if "log" in loaded else http_acquisition.request_rows(env.workspace)
    wanted = set(candidates)
    candidate_cache: dict[str, str] = {}
    candidate_built = False

    def candidate_of_fetch() -> dict[str, str]:
        """Which candidate a fetch answered: one pass over the request rows, made when a unit is actually to be written (most calls of
        the idle tail publish nothing: the rows of a log of 10^6 lines are not walked for them)."""
        nonlocal candidate_built
        if not candidate_built:
            candidate_cache.update({fetch_id: row["candidate_id"] for row in rows if row.get("candidate_id") and row.get("run_id") in wanted
                                    for fetch_id in row.get("fetch_ids") or ()})
            candidate_built = True
        return candidate_cache
    # /6: the writer's own ledger view (refreshed, not replayed again); the older controllers read a fresh one, as before
    ledger = I._live_ledger(env) if env.ledger_cache is not None else env.workspace.ledger()
    selections = _selections(state_dir)
    authorization = ((state.get("baseline") or {}).get("authorization") or {}).get("authorization_id") or "none-recorded"
    published = []
    local_candidates: list[tuple[str, list[tuple[str, dict[str, Any]]], list[tuple[str, dict[str, Any]]]]] = []   # (run, items, delivered)
    scanned: dict[str, list[dict[str, Any]]] = {}        # a sealed pack is write-once: read once per call, not once per run that touches it
    for run_id in candidates:
        if exchange.unit_path(runtime, plan["intake_id"], run_id).exists():
            del held["unpublished"][run_id]
            held.get("local_unit_retry_at", {}).pop(run_id, None)
            continue
        records: list[tuple[str, dict[str, Any]]] = []
        sealed_all = True
        for identifier in held["unpublished"][run_id]:
            sealed = env.workspace.packs / f"{identifier}.warc.gz"
            if not sealed.exists():
                sealed_all = False
                break
            if identifier not in scanned:
                scanned[identifier] = [pack.read_fetch_record(sealed, entry) for entry in pack.scan(sealed, identifier)]
            records += [(identifier, record) for record in scanned[identifier] if record["run_id"] == run_id]
        if not sealed_all:
            continue
        items = [(p, r) for p, r in records if r["fetch_kind"] == acquisition.FETCH_KIND_ITEM]
        delivered = [(p, r) for p, r in items
                     if r["outcome"] == acquisition.OUTCOME_FETCHED and 200 <= r["response"]["status"] < 300]
        if any(ledger.state(r["fetch_id"]) != "RAW_PRESERVED" for _, r in delivered):
            local_candidates.append((run_id, items, delivered))
            continue                                       # pending or spooled: published after the drain (a local unit meanwhile, if allowed)
        packs = []
        for identifier in sorted({p for p, _ in delivered}):
            digest, size = sha256_file(env.workspace.packs / f"{identifier}.warc.gz")
            packs.append({"pack_id": identifier, "sha256": digest, "bytes": size})
        configuration = _configuration(runtime, run_id)
        unit_items = _unit_items(run_id, delivered, candidate_of_fetch(), dates, selections)
        pinned = _pin_to_local_unit(runtime, plan["intake_id"], run_id, unit_items)
        if pinned:
            held.setdefault("local_unit_pinned", {})[run_id] = pinned
        exchange.write_unit(runtime, {
            "schema": exchange.UNIT_SCHEMA, "intake_id": plan["intake_id"], "run_id": run_id, "authorization_id": authorization,
            "plan_sha256": state["plan_sha256"], "closed_at": format_instant(env.clock()),
            "quarter_scope": configuration.get("quarter_scope"), "holdout": False,
            "verification": {"status": "PASS", "method": exchange.VERIFICATION_METHOD, "checked_at": format_instant(env.clock())},
            "backup_state": "NOT_YET",
            "counts": {"item_fetches": len(items), "items_2xx": len(delivered), "raw_preserved": len(delivered)},
            "packs": packs, "items": unit_items})
        del held["unpublished"][run_id]
        held.get("local_unit_retry_at", {}).pop(run_id, None)
        held["units_published"] += 1
        published.append(run_id)
    if local_candidates and _local_units_allowed(env):
        publish_local_units(env, plan, state, local_candidates, ledger=ledger, authorization=authorization, configuration_of=_configuration,
                            items_of=lambda run_id, delivered: _unit_items(run_id, delivered, candidate_of_fetch(), dates, selections))
    return published


# --- local units (CPD-0068) ---------------------------------------------------------------------------


LOCAL_UNIT_RETRY_SECONDS = 600       # a run whose local unit could not be made (no second copy yet, a copy that does not hash) is looked at again this late


def _configuration(runtime: Path, run_id: str) -> dict[str, Any]:
    run_file = runtime / "runs" / run_id / "run.json"
    return json.loads(run_file.read_text(encoding="utf-8")).get("configuration", {}) if run_file.exists() else {}


def _unit_items(run_id: str, delivered: Sequence[tuple[str, dict[str, Any]]], candidate_of: Mapping[str, str], dates: Any,
                selections: Mapping[tuple[str, str], dict[str, Any]]) -> list[dict[str, Any]]:
    """The items of a unit (regular or local): what processing would otherwise read from the request log and the discovery tables."""
    out = []
    for identifier, record in delivered:
        candidate = candidate_of.get(record["fetch_id"])
        out.append({
            "fetch_id": record["fetch_id"], "pack_id": identifier, "outlet_id": record["outlet_id"],
            "requested_url": record["request"]["requested_url"], "fetch_started_at": record["fetch_started_at"],
            "status": record["response"]["status"], "candidate_id": candidate,
            "feed_published": list(dates.feed.get(candidate, [])), "selection": selections.get((run_id, candidate))})
    return out


def _pin_to_local_unit(runtime: Path, intake_id: str, run_id: str, unit_items: list[dict[str, Any]]) -> str | None:
    """The regular unit of a run that has a local unit takes each item's ``feed_published`` and ``selection`` from the local unit, in
    place: processing judged the publication-date rule on the local unit's metadata and does not repeat it, so the unit the dataset
    later reads must say the same (a later ``_unit_items`` call may see other discovery dates or another selection). Items the local
    unit does not name keep their own. Returns the sha256 of the local unit file (recorded in the adaptive state under
    ``local_unit_pinned[run_id]``: ``exchange/v1`` validates a unit's keys exactly, so the pin is not a field of the regular unit), or
    ``None`` when the run has no readable local unit."""
    path = exchange.local_unit_path(runtime, intake_id, run_id)
    if not path.is_file():
        return None
    try:
        local = exchange.read_local_unit(path)
    except exchange.ExchangeError:
        return None                                     # not a valid local unit: never pinned to, never admitted either
    by_fetch = {item["fetch_id"]: item for item in local["items"]}
    for item in unit_items:
        known = by_fetch.get(item["fetch_id"])
        if known is not None:
            item["feed_published"], item["selection"] = list(known["feed_published"]), known["selection"]
    return sha256_file(path)[0]


def _local_units_allowed(env: "I.Environment") -> bool:
    """Local units are made only under a resource policy with ``local_first.process_local_units`` (CPD-0068); otherwise never."""
    local = getattr(env.resource_policy, "local_first", None)
    return env.resource_policy is not None and local is not None and bool(local.process_local_units)


def publish_local_units(env: "I.Environment", plan: Mapping[str, Any], state: dict[str, Any],
                        candidates: Sequence[tuple[str, Sequence[tuple[str, dict[str, Any]]], Sequence[tuple[str, dict[str, Any]]]]], *,
                        ledger: Any, authorization: str, configuration_of: Any, items_of: Any) -> list[str]:
    """For each closed run that :func:`publish_units` could not publish (some 2xx item is not ``RAW_PRESERVED``), a **local unit**
    ``<runtime>/intake/<intake_id>/units_local/<run_id>.json`` -- when every delivered item is ``RAW_PRESERVED`` or lies in a sealed
    pack with a verified second copy (``local_first.copy_state(..., verify=True)`` is ``DUAL``: the workspace pack against its seal,
    both spool copies re-hashed, the spool on another volume), and at least one is not yet preserved. Write-once (a run that has
    one is not looked at again); the regular unit of the run is still published, later and unchanged, and supersedes it. Nothing here
    says *preserved*: the unit's basis is ``LOCAL_VERIFIED``.

    Cost: ``verify=True`` re-hashes, so it is made at most once per pack per call, only for a pack the cheap check (seal record, spool
    records, sizes: no byte read) already finds ``DUAL``; a run that fails either is looked at again after
    :data:`LOCAL_UNIT_RETRY_SECONDS`. Returns the run ids a local unit was written for."""
    from . import local_first  # noqa: PLC0415
    from .storage_roots import StorageRefusal  # noqa: PLC0415

    held = adaptive_state(state)
    retry = held.setdefault("local_unit_retry_at", {})
    runtime, now = env.workspace.root, env.clock()
    written: list[str] = []
    spool: Path | None = None
    spool_read = False
    verified: dict[str, bool] = {}                                  # per call: pack -> DUAL after a verifying re-hash
    for run_id, items, delivered in candidates:
        if exchange.local_unit_path(runtime, plan["intake_id"], run_id).exists():
            continue                                                # made before; never rewritten, never re-verified
        if retry.get(run_id) and now < _instant(retry[run_id]):
            continue
        if not spool_read:
            spool_read = True
            try:
                spool = env.spool_root() if env.spool_root is not None else None
            except (StorageRefusal, OSError):
                spool = None
        states = {r["fetch_id"]: ledger.state(r["fetch_id"]) for _, r in delivered}
        pending = {p for p, r in delivered if states[r["fetch_id"]] != "RAW_PRESERVED"}      # packs that need their second copy
        if spool is None or not pending or any(state not in ("RAW_PRESERVED", "PRESERVATION_PENDING") for state in states.values()):
            retry[run_id] = format_instant(now + timedelta(seconds=LOCAL_UNIT_RETRY_SECONDS))
            continue
        ok = True
        for identifier in sorted(pending):
            if identifier not in verified:
                cheap = local_first.copy_state(env.workspace, spool, identifier)["state"] == local_first.DUAL
                verified[identifier] = cheap and local_first.copy_state(env.workspace, spool, identifier, verify=True)["state"] == local_first.DUAL
            ok = ok and verified[identifier]
        if not ok:
            retry[run_id] = format_instant(now + timedelta(seconds=LOCAL_UNIT_RETRY_SECONDS))
            continue
        packs = []
        for identifier in sorted({p for p, _ in delivered}):
            digest, size = sha256_file(env.workspace.packs / f"{identifier}.warc.gz")
            packs.append({"pack_id": identifier, "sha256": digest, "bytes": size,
                          "raw_basis": exchange.LOCAL_VERIFIED if identifier in pending else exchange.RAW_PRESERVED})
        local = sum(1 for _, r in delivered if states[r["fetch_id"]] != "RAW_PRESERVED")
        try:
            exchange.write_local_unit(runtime, {
                "schema": exchange.LOCAL_UNIT_SCHEMA, "intake_id": plan["intake_id"], "run_id": run_id, "authorization_id": authorization,
                "plan_sha256": state["plan_sha256"], "closed_at": format_instant(now), "quarter_scope": configuration_of(runtime, run_id).get("quarter_scope"),
                "holdout": False, "raw_basis": exchange.LOCAL_VERIFIED,
                "verification": {"status": exchange.LOCAL_VERIFIED, "method": exchange.LOCAL_VERIFICATION_METHOD, "checked_at": format_instant(now)},
                "counts": {"item_fetches": len(items), "items_2xx": len(delivered), "raw_preserved": len(delivered) - local, "local_verified": local},
                "packs": packs, "items": items_of(run_id, delivered)})
        except FileExistsError:
            continue
        retry.pop(run_id, None)
        held["units_local_published"] = held.get("units_local_published", 0) + 1
        written.append(run_id)
    return written


__all__ = ["cycle", "publish_units", "publish_local_units", "reconcile_units", "read_stock", "coverage_now", "adaptive_state", "OutletQueue", "build_queues",
           "QuotaGate", "quota_gate", "listing_counts", "answered_shares", "ESCALATIONS_FILE"]
