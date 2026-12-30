"""A bounded, timed intake over the qualified source stock (decision CPD-0029).

A canary asks each outlet once. An intake asks again and again for a fixed time — it polls the channels of
a frozen **plan**, requests what is new, preserves every answer, and stops at a deadline that was fixed
when it started. It is orchestration only: the requests are `fetcher.HttpFetcher`'s through the policy
gate, discovery and candidate qualification are `http_acquisition.run_http_acquisition`'s, preservation,
identity and labels are the pipeline's. Nothing here parses, fetches or stores by itself.

What this module adds:

- the **plan** (`build_plan`): which outlets and channels, how often each channel is polled, the budgets;
- the **budgeted fetcher** (`IntakeFetcher`): every transport call counted against the intake's budgets —
  per outlet, per outlet and hour, per origin, in all — and refused after the deadline;
- the **selection** of what is requested (`selector`): what was first seen during the intake and is dated
  inside its window first, then what is new and undated, and only a small rest for older listings. Pages
  that were fetched before are not fetched again;
- the **controller** (`run`): cycles over the outlets, one acquisition call per outlet and cycle, a state
  file after every outlet, a deadline that survives a restart, budgets re-derived from the evidence;
- the **finalizer** (`finalize`): seal and preserve what is open, verify, write the receipt and the report.

The state file is a view for the operator and a checkpoint for the schedule; what was requested and
received is in the workspace's own evidence, and the budgets are counted from it at every start.
"""

from __future__ import annotations

import json
import os
import time
from collections import Counter
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence
from urllib.parse import urlsplit

from . import (access_control, acquisition, adaptive, canary_driver, core_pipeline, discovery, exchange, extraction, fetcher as F,
               http_acquisition, incremental_check, integrity, local_first, naming, outage_spool, pack, policy as policy_module, preservation,
               preservation_worker, quarter, quarter_intake, quota, recovery, schedule)
from .canonical import record_json, sha256_bytes, write_bytes_atomic
from .exclusive import WorkspaceBusy, exclusive
from .identity import format_instant
from .registry import collection_exclusion
from .storage_roots import StorageRefusal

#: /2 (CPD-0033): pending within the resource policy's bounds no longer stops the requests; PAUSE_IO and the RUNTIME floor
#: pause them; the finalizer re-hashes only its own packs' masters on the root. A plan of /1 is history and is not run by /2.
#: /3 (CPD-0037, 2026-11-15): a cycle polls the outlets one after another and then requests their items **interleaved** --
#: one item per outlet and turn, round the outlets, so that the next request goes to another origin while one waits out its
#: pacing (one request at a time, every origin's interval and Crawl-delay as before); an allowance per outlet in the plan
#: (by measured volume); the items still due at the cycle's end stay due; a drain period at the end polls nothing; the check
#: after a cycle is incremental (incremental_check); the request log, the qualification table and the ledger are held across
#: the calls of the process (the only writer). A plan of /2 is run by /2's code path unchanged (the prepared canary
#: in2-20261114-canary is a /2 plan).
CONTROLLER_VERSION = "intake-controller/3"
CONTROLLER_2 = "intake-controller/2"
#: /4 (CPD-0056, 2026-12-07): the calendar quarter of collection (quarter-scope/1); polls channel by channel round the outlets;
#: items in three tiers (new, backlog, date clarification) with a budget that reserves the polls and new articles still to come,
#: instead of static allowances; hard transport ceilings per outlet and origin; a candidate a limit would refuse is not handed
#: out and stays due. /2 and /3 plans run their own code unchanged.
CONTROLLER_4 = "intake-controller/4"
#: /5 (CPD-0059, 2026-12-10): /4's quarter scope, steered by the scientific stock towards a number of qualified BODY words
#: per country and quarter (:mod:`coprepan.adaptive`); every limit of an outlet, an origin and the day holds over any 24
#: hours (rolling, counted from the evidence, so neither midnight nor a restart refills it) while the total holds over the
#: intake; no quota per hour and newspaper beyond what the pacing of an origin gives; each cycle's run is published as a
#: closed unit that processing may read while the intake goes on (:mod:`coprepan.exchange`).
CONTROLLER_5 = "intake-controller/5"
#: /6 (2026-12-18, PREPARED, NOT ACTIVATED): /5 with the preservation catch-up moved out of the cycle's hour. In /5 the bounded
#: catch-up of the backlog ran at the start of a cycle and the cycle's hour was counted from before it: in in7-20261218-24h three
#: cycles (9 to 11) waited 79 to 98 minutes for their first request and made no item request, because the catch-up had used the
#: hour up. In /6 the cycle starts at once; the backlog is preserved in the idle tail of the cycle, after its requests and until
#: the next cycle is due, and a pack is begun only while that time lasts. A plan of /5 runs /5's code path unchanged.
#: /6 (2026-12-19, qualified offline, NOT ACTIVATED -- no plan names it, no worker is scheduled): the share I/O of preservation is
#: not the controller's at all. The controller seals a pack and hands it over (:mod:`coprepan.preservation_worker`: a local inbox
#: entry), the worker -- its own process, one at a time -- promotes and re-reads it on the share and writes a receipt, and the
#: controller, the ledger's only writer, applies receipts (``RAW_PRESERVED``, no contact with the share) in short, time-bounded
#: passes at the start of a cycle, after the outlets' packs and in the idle tail. Only when **no worker is alive** the idle tail, a
#: hold by the pending bounds and the drain preserve inline, bounded as the first /6 did, so that a missing worker costs time and
#: never a request and never a stall. See ``docs/intake/preservation_async_design_2026-12-19.md``.
CONTROLLER_6 = "intake-controller/6"
#: /6: the most a cycle spends before its first request on local preservation work (sealing, applying receipts and deriving them)
PRE_CYCLE_SECONDS = 45.0
#: /6: how many receipts are applied (and derived) in one chunk, and how often the idle tail looks for receipts when it has nothing else to do
APPLY_CHUNK = 10
TAIL_POLL_SECONDS = 30.0
#: /6: how often the idle tail does the whole pass (reads the ledger for pending packs) when no receipt is waiting
FULL_PASS_SECONDS = 300.0
#: /6: while the pending bounds hold the requests, what one wait (at most five minutes) may spend preserving inline when no worker is alive
HELD_STEP_SECONDS = 240.0
#: /6 (receipt throughput): the controller waits for the origins' pacing most of a cycle (in8: about 800 requests in 65 minutes). A wait of at
#: least IDLE_WORK_MIN_SECONDS is used to apply and derive the receipts that stand, and is never overrun by more than one pack: work is begun only
#: while more than IDLE_WORK_MARGIN_SECONDS of the wait are left, so the request that follows is not later than it would have been.
IDLE_WORK_MIN_SECONDS = 2.0
IDLE_WORK_MARGIN_SECONDS = 1.0
CONTROLLERS = (CONTROLLER_2, CONTROLLER_VERSION, CONTROLLER_4, CONTROLLER_5, CONTROLLER_6)
QUARTER_CONTROLLERS = (CONTROLLER_4, CONTROLLER_5, CONTROLLER_6)
ADAPTIVE_CONTROLLERS = (CONTROLLER_5, CONTROLLER_6)         # steered by the stock, units published while the intake goes on
LIMIT_WINDOW_SECONDS = 24 * 3600     # /5: the window of the limits
WINDOW_MARGIN_SECONDS = 300          # the live count forgets a request this much later than the check does
ALLOWANCE_KEYS = ("items_per_cycle", "item_requests_per_hour", "item_requests")
PLAN_SCHEMA = naming.schema_id("intake-plan", 1)
STATE_SCHEMA = naming.schema_id("intake-state", 1)
RECEIPT_SCHEMA = naming.schema_id("intake-receipt", 1)
RUNNING, STOPPED, COMPLETED, FAILED, BLOCKED, FINALIZING = "RUNNING", "STOPPED", "COMPLETED", "FAILED", "BLOCKED", "FINALIZING"
STATE_FILE, STOP_FILE, LOG_FILE = "state.json", "STOP", "controller.log"
USABLE = ("WORKS", "LISTING_WITH_RULE")
# How often a channel is polled, by what it is and how much it listed when it was last read. Starting values for a
# first measurement (CPD-0029), not measured rates.
POLL_SECONDS = {"feed": 3600, "sitemap": 3600, "large_sitemap": 6 * 3600, "sitemap_index": 6 * 3600, "listing": 2 * 3600, "bulk": 12 * 3600}
LARGE_SITEMAP_ENTRIES = 500          # a sitemap that lists more than this is not a news sitemap: polled like an index
BULK_ENTRIES = 5000                  # a channel that lists more than this is an archive, not a news channel: not polled when the outlet has another
PACE_MARGIN_SECONDS = 90             # no request is decided in the last 90 s: the longest pacing (a crawl delay of 60 s) ends before the deadline
RETRIES_OF_A_FAILED_CANDIDATE = 1    # a candidate whose request failed is asked once more during an intake, and no further


class IntakeStopped(RuntimeError):
    """The intake cannot go on: a precondition or an integrity check does not hold."""


@dataclass(frozen=True)
class IntakeBudget:
    """Every limit of an intake. All of them are in the plan, and the plan is pinned by the baseline."""

    duration_seconds: int
    cycle_seconds: int
    item_requests_per_outlet: int
    item_requests_per_outlet_hour: int
    item_requests_per_origin: int
    total_requests: int
    items_per_outlet_cycle: int
    backlog_items_per_outlet_cycle: int
    discovery_max_depth: int = 2
    discovery_max_documents: int = 4
    discovery_max_candidates: int = 200
    discovery_max_bytes: int = 4 * 1024 * 1024
    drain_seconds: int = 0                 # /3: the last seconds of an intake poll nothing; items listed before are requested
    transport_requests_per_outlet: int = 0   # /4: hard ceiling of every transport call of one outlet (0: none, /2 and /3)
    transport_requests_per_origin: int = 0   # /4: the same per origin
    expected_new_items_per_cycle: int = 0    # /4: the prior of the new-article reserve until the intake has measured it
    clarification_items_per_outlet_cycle: int = 0   # /4: date clarifications of one outlet in a cycle
    limit_window_seconds: int = 0            # /5: the limits per outlet and origin hold over any window of this length
    requests_per_window: int = 0             # /5: every transport call of the intake in one window
    target_body_words_per_country: int = 0   # /5: what the allocation steers towards; not a limit
    ceiling_body_words_per_country: int = 0  # with a quota block (CPD-0092): no article is started near it

    def __post_init__(self) -> None:
        for name in self.__dataclass_fields__:
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer: {value!r}")
        if self.items_per_outlet_cycle > self.item_requests_per_outlet_hour or self.backlog_items_per_outlet_cycle > self.items_per_outlet_cycle:
            raise ValueError("a cycle asks an outlet for no more than its hourly limit, and for no more backlog than items")
        if self.cycle_seconds < 60 or self.duration_seconds < self.cycle_seconds:
            raise ValueError("a cycle is at least a minute and an intake at least a cycle")
        if self.drain_seconds and self.drain_seconds >= self.duration_seconds - self.cycle_seconds:
            raise ValueError("the drain period leaves at least one cycle of polls")

    def as_record(self) -> dict[str, int]:
        # drain_seconds is written only when it is used: a /2 plan's budget stays the record it was
        optional = ("drain_seconds", "transport_requests_per_outlet", "transport_requests_per_origin", "expected_new_items_per_cycle",
                    "clarification_items_per_outlet_cycle", "limit_window_seconds", "requests_per_window", "target_body_words_per_country",
                    "ceiling_body_words_per_country")
        return {name: getattr(self, name) for name in self.__dataclass_fields__ if name not in optional or getattr(self, name)}

    @property
    def discovery(self) -> discovery.DiscoveryBudget:
        return discovery.DiscoveryBudget(max_depth=self.discovery_max_depth, max_documents=self.discovery_max_documents,
                                         max_candidates=self.discovery_max_candidates, max_bytes=self.discovery_max_bytes)


def _origin(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc.lower()}"


def channel_class(channel: Mapping[str, Any]) -> str:
    """How a channel of the readiness file is polled: by its kind, what it was read as, and how much it listed."""
    formats, kind, entries = set(channel.get("formats") or ()), channel["kind"], channel.get("entries_last") or 0
    if entries > BULK_ENTRIES:
        return "bulk"                                    # an outlet's only channel, and an archive: twice a day at most
    if "html_listing" in formats or kind in ("section_page", "archive"):
        return "listing"
    if "sitemap_index" in formats or kind == "sitemap_index":
        return "sitemap_index"
    if kind == "sitemap" or "sitemap_urlset" in formats:
        return "large_sitemap" if entries > LARGE_SITEMAP_ENTRIES else "sitemap"
    return "feed"


def default_allowance(budget: IntakeBudget) -> dict[str, int]:
    return {"items_per_cycle": budget.items_per_outlet_cycle, "item_requests_per_hour": budget.item_requests_per_outlet_hour,
            "item_requests": budget.item_requests_per_outlet}


def build_plan(readiness: Mapping[str, Any], *, intake_id: str, budget: IntakeBudget, policy: Mapping[str, Any], registry_sha256: str,
               readiness_sha256: str, outlets: Sequence[str] | None = None, allowances: Mapping[str, Mapping[str, int]] | None = None,
               controller: str = CONTROLLER_VERSION) -> dict[str, Any]:
    """The plan of an intake from an intake-readiness file: its outlets (all, or the named ones), their usable
    channels with a poll interval each, and the budgets. Deterministic; decides nothing the readiness file did not.

    A channel is left out when it is disabled, when its URL or its host is held, or when it is an archive (more than
    `BULK_ENTRIES` entries) and the outlet has another usable channel — an old stock must not dominate an intake.
    """
    held_origins, held_urls = set(readiness.get("held_origins") or {}), set(readiness.get("held_urls") or {})
    chosen, left_out = [], {}
    for entry in readiness["outlets"]:
        if outlets is not None and entry["outlet_id"] not in outlets:
            continue
        if set(entry["web_origins"]) & held_origins:
            left_out[entry["outlet_id"]] = "an origin of the outlet is held"
            continue
        channels = []
        for channel in entry["channels"]:
            if channel["channel_id"] in policy["disabled_channels"] or channel["url"] in held_urls or _origin(channel["url"]) in held_origins:
                continue
            channels.append({"channel_id": channel["channel_id"], "kind": channel["kind"], "url": channel["url"], "poll_class": channel_class(channel),
                             "entries_last": channel.get("entries_last")})
        small = [c for c in channels if (c["entries_last"] or 0) <= BULK_ENTRIES]
        dropped = [c["channel_id"] for c in channels if c not in small] if small else []
        channels = small or channels
        for channel in channels:
            channel["poll_seconds"] = POLL_SECONDS[channel["poll_class"]]
        if not channels:
            left_out[entry["outlet_id"]] = "no usable channel"
            continue
        chosen.append({"outlet_id": entry["outlet_id"], "country_id": entry["country_id"], "tier": entry["tier"], "web_origins": entry["web_origins"],
                       "channels": channels, "bulk_channels_not_polled": dropped, "candidate_rule": entry.get("candidate_rule"),
                       "robots_crawl_delay_seconds_observed": entry["limits"].get("robots_crawl_delay_seconds_observed")})
        if controller != CONTROLLER_2:
            chosen[-1]["allowance"] = {**default_allowance(budget), **dict((allowances or {}).get(entry["outlet_id"]) or {})}
    if outlets is not None and {o["outlet_id"] for o in chosen} | set(left_out) != set(outlets):
        raise IntakeStopped("an outlet named for the plan is not in the readiness file")
    if controller not in CONTROLLERS:
        raise IntakeStopped(f"not a controller this package runs: {controller}")
    chosen.sort(key=lambda outlet: outlet["outlet_id"])
    return {"schema": PLAN_SCHEMA, "intake_id": intake_id, "controller": controller, "budget": budget.as_record(),
            "poll_seconds_by_class": dict(POLL_SECONDS), "policy_version": policy["policy_version"],
            "derived_from": {"readiness_version": readiness["readiness_version"], "readiness_sha256": readiness_sha256, "registry_sha256": registry_sha256},
            "totals": {"outlets": len(chosen), "channels": sum(len(o["channels"]) for o in chosen), "countries": sorted({o["country_id"] for o in chosen}),
                       "tier_a": sum(o["tier"] == "A" for o in chosen), "tier_b": sum(o["tier"] == "B" for o in chosen)},
            "left_out": dict(sorted(left_out.items())), "outlets": chosen}


def _validate_quota(plan: Mapping[str, Any], budget: IntakeBudget) -> None:
    """CPD-0092: a ceiling and a quota block come together, so that no stated ceiling is one the controller does not enforce."""
    if "quota" not in plan:
        if budget.ceiling_body_words_per_country:
            raise IntakeStopped("a ceiling is enforced only with a quota block, and the plan has none")
        return
    if plan["controller"] not in ADAPTIVE_CONTROLLERS:
        raise IntakeStopped(f"{plan['controller']} has no quota")
    try:
        quota.validate_block(plan["quota"])
        binding = quota.ceiling_for(plan["quota"]["quarter"])
    except quota.QuotaError as error:
        raise IntakeStopped(f"quota: {error}") from error
    if not budget.target_body_words_per_country <= budget.ceiling_body_words_per_country:
        raise IntakeStopped("a quota plan states ceiling_body_words_per_country, at least its target")
    if binding is not None and budget.ceiling_body_words_per_country > binding:
        raise IntakeStopped(f"the ceiling of {plan['quota']['quarter']} is {binding} words per country")


def validate_plan(plan: Mapping[str, Any], registry_: Any, policy: Mapping[str, Any], holds: Mapping[str, str]) -> IntakeBudget:
    """A plan can be run only against the registry, the policy and the holds as they are now. Raises with the reason."""
    if plan.get("schema") != PLAN_SCHEMA or plan.get("controller") not in CONTROLLERS:
        raise IntakeStopped(f"not a {PLAN_SCHEMA} of {' or '.join(CONTROLLERS)}")
    if plan["policy_version"] != policy["policy_version"]:
        raise IntakeStopped(f"the plan was made under policy {plan['policy_version']}; the policy is {policy['policy_version']}")
    budget = IntakeBudget(**plan["budget"])
    if plan["controller"] == CONTROLLER_2 and budget.drain_seconds:
        raise IntakeStopped(f"{CONTROLLER_2} has no drain period")
    maxima = default_allowance(budget)
    if plan["controller"] in QUARTER_CONTROLLERS and not (budget.transport_requests_per_outlet and budget.transport_requests_per_origin):
        raise IntakeStopped(f"{plan['controller']} needs its transport ceilings per outlet and per origin")
    window_fields = (budget.limit_window_seconds, budget.requests_per_window, budget.target_body_words_per_country)
    if plan["controller"] in ADAPTIVE_CONTROLLERS:
        if budget.limit_window_seconds != LIMIT_WINDOW_SECONDS or not budget.requests_per_window or not budget.target_body_words_per_country:
            raise IntakeStopped(f"{plan['controller']} needs limit_window_seconds {LIMIT_WINDOW_SECONDS}, requests_per_window and "
                                "target_body_words_per_country")
    elif any(window_fields):
        raise IntakeStopped(f"{plan['controller']} has no rolling window and no target")
    _validate_quota(plan, budget)
    for outlet in plan["outlets"]:
        allowance = outlet.get("allowance")
        if plan["controller"] == CONTROLLER_2:
            if allowance is not None:
                raise IntakeStopped(f"{CONTROLLER_2} has no allowance per outlet")
        else:
            if not isinstance(allowance, Mapping) or set(allowance) != set(ALLOWANCE_KEYS):
                raise IntakeStopped(f"{outlet['outlet_id']}: an allowance of exactly {list(ALLOWANCE_KEYS)}")
            for key in ALLOWANCE_KEYS:
                value = allowance[key]
                if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= maxima[key]:
                    raise IntakeStopped(f"{outlet['outlet_id']}: {key} {value!r} is not a whole number up to the budget's {maxima[key]}")
            if allowance["items_per_cycle"] > allowance["item_requests_per_hour"]:
                raise IntakeStopped(f"{outlet['outlet_id']}: a cycle asks for no more than the outlet's hour allows")
        registered = registry_.resolve(outlet["outlet_id"])                 # registered, or a refusal
        if collection_exclusion(registered):
            raise IntakeStopped(f"{outlet['outlet_id']}: {collection_exclusion(registered)}")
        known = {c["channel_id"]: c["url_history"][-1]["url"] for c in registered["channels"]}
        for channel in outlet["channels"]:
            if known.get(channel["channel_id"]) != channel["url"]:
                raise IntakeStopped(f"{channel['channel_id']}: not a channel of the registry at that address")
            if channel["channel_id"] in policy["disabled_channels"]:
                raise IntakeStopped(f"{channel['channel_id']}: disabled by the policy")
            if channel["url"] in holds or _origin(channel["url"]) in holds:
                raise IntakeStopped(f"{channel['channel_id']}: held ({holds.get(channel['url']) or holds.get(_origin(channel['url']))})")
        held = [origin for origin in registered["web_origins"] if origin in holds]
        if held:
            raise IntakeStopped(f"{outlet['outlet_id']}: its origin {held[0]} is held")
    if len({o["outlet_id"] for o in plan["outlets"]}) != len(plan["outlets"]) or not plan["outlets"]:
        raise IntakeStopped("a plan names each outlet once, and at least one")
    return budget


# --- the authorisation and the baseline pin -------------------------------------------------------------------

AUTHORIZATION_SCHEMA = naming.schema_id("intake-authorization", 1)
MODE_DELEGATED_INTAKE = "DELEGATED_INTAKE_AUTHORIZATION"
AUTHORIZATION_RECORDS = "config/intake/authorizations"
_AUTHORIZATION_KEYS = {"schema", "authorization_id", "kind", "issued_on", "issued_by", "issued_to", "source", "valid_until", "policy_versions", "intake", "conditions"}
_CEILINGS = ("duration_seconds", "item_requests_per_outlet", "item_requests_per_outlet_hour", "item_requests_per_origin", "total_requests")
#: /5: the authorisation also states what holds over any 24 hours.
_WINDOW_CEILINGS = ("requests_per_window", "transport_requests_per_outlet", "transport_requests_per_origin")


def validate_authorization(record: Any) -> None:
    """The form of an intake authorisation record. It says who commissioned which intake, within which ceilings."""
    if not isinstance(record, Mapping) or set(record) != _AUTHORIZATION_KEYS:
        raise IntakeStopped(f"an intake authorisation has exactly the fields {sorted(_AUTHORIZATION_KEYS)}")
    if record["schema"] != AUTHORIZATION_SCHEMA or record["kind"] != MODE_DELEGATED_INTAKE:
        raise IntakeStopped(f"not a {MODE_DELEGATED_INTAKE} of {AUTHORIZATION_SCHEMA}")
    for name in ("authorization_id", "issued_on", "issued_by", "issued_to", "valid_until"):
        if not isinstance(record[name], str) or not record[name].strip():
            raise IntakeStopped(f"{name} is stated")
    for name in ("issued_on", "valid_until"):
        try:
            datetime.strptime(record[name], "%Y-%m-%d")
        except ValueError as error:
            raise IntakeStopped(f"{name} is a date") from error
    if not isinstance(record["source"], Mapping) or not str(record["source"].get("commission") or "").strip():
        raise IntakeStopped("an authorisation names the commission it rests on")
    if not isinstance(record["policy_versions"], list) or not record["policy_versions"] or not isinstance(record["conditions"], list):
        raise IntakeStopped("an authorisation names the policy versions it holds under, and its conditions")
    scope = record["intake"]
    if not isinstance(scope, Mapping) or set(scope) != {"intake_id", "plan", "plan_sha256", "ceilings", "excluded_outlets"}:
        raise IntakeStopped("the intake of an authorisation is: intake_id, plan, plan_sha256, ceilings, excluded_outlets")
    if (set(scope["ceilings"]) not in (set(_CEILINGS), set(_CEILINGS + _WINDOW_CEILINGS))
            or any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in scope["ceilings"].values())):
        raise IntakeStopped(f"the ceilings are whole numbers for exactly {list(_CEILINGS)}, with or without {list(_WINDOW_CEILINGS)}")


def check_authorization(record: Mapping[str, Any], plan: Mapping[str, Any], *, plan_path: str, policy_version: str, today: Any) -> None:
    """Whether the record covers exactly this plan, now. Raises with the reason; adds no permission of its own."""
    validate_authorization(record)
    scope = record["intake"]
    if scope["intake_id"] != plan["intake_id"] or scope["plan"] != plan_path:
        raise IntakeStopped("the authorisation names another intake or another plan file")
    if scope["plan_sha256"] != sha256_bytes(record_json(dict(plan))):
        raise IntakeStopped("the plan is not the plan the authorisation names (digest)")
    if policy_version not in record["policy_versions"]:
        raise IntakeStopped(f"the authorisation does not hold under policy {policy_version}")
    if not record["issued_on"] <= today.isoformat() <= record["valid_until"]:
        raise IntakeStopped(f"the authorisation is valid from {record['issued_on']} to {record['valid_until']}; today is {today.isoformat()}")
    if plan.get("controller") in ADAPTIVE_CONTROLLERS and not set(_WINDOW_CEILINGS) <= set(scope["ceilings"]):
        raise IntakeStopped(f"an authorisation for {CONTROLLER_5} states the ceilings of 24 hours: {list(_WINDOW_CEILINGS)}")
    over = [name for name in scope["ceilings"] if plan["budget"].get(name, 0) > scope["ceilings"][name]]
    if over:
        raise IntakeStopped(f"the plan exceeds the authorised ceiling of: {', '.join(over)}")
    excluded = sorted(set(scope["excluded_outlets"]) & {outlet["outlet_id"] for outlet in plan["outlets"]})
    if excluded:
        raise IntakeStopped(f"the plan names outlets the authorisation excludes: {excluded}")


def authorization_block(record: Mapping[str, Any], record_path: str, record_bytes: bytes) -> dict[str, Any]:
    """What a baseline pins about the authorisation it was built under."""
    return {"mode": MODE_DELEGATED_INTAKE, "authorization_id": record["authorization_id"], "record": record_path, "record_sha256": sha256_bytes(record_bytes),
            "issued_by": record["issued_by"], "issued_to": record["issued_to"], "intake_id": record["intake"]["intake_id"]}


IDENTITY_CACHED = "CACHED_LAST_VERIFIED"


def intake_pin(plan: Mapping[str, Any], plan_path: str, authorization: Mapping[str, Any], registry_: Any, preservation_root: Path | None,
               acquisition_policy: Mapping[str, Any], repository: Path = canary_driver.CHECKOUT, *,
               cached_identity: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The ``canary`` block of the baseline of an intake: the controller, the plan by digest, the budgets, the outlets as
    registered, and — as for every canary — the research-TDM layer, the classifiers, the public crawler page and the identity
    of the preservation target. No location of any disk enters it.

    ``cached_identity`` (CPD-0068, a start while the share is away, ``DEFERRED_LOCAL``): the target is **not contacted**; what the
    baseline pins is the identity the share last had when it was verified here (``preservation_target.read_identity_cache``), and
    it says so (``identity_source: CACHED_LAST_VERIFIED`` with the instant of that verification). Never a guessed identity: without
    a cache the start does not happen. A start with the share reachable pins the marker it reads, exactly as before (no new key).
    """
    from . import freeze, preservation_target, storage_contract
    from .canonical import canonical_json

    if cached_identity is not None:
        storage_target = {"target_id": cached_identity["target_id"], "marker_sha256": cached_identity["marker_sha256"],
                          "identity_source": IDENTITY_CACHED, "verified_at": cached_identity["verified_at"]}
    else:
        marker = preservation_target.read_target(preservation_root)
        if marker is None:
            raise IntakeStopped("the preservation target has no identity")
        storage_target = {"target_id": marker["target_id"], "marker_sha256": sha256_bytes(canonical_json(marker))}
    return {
        "authorization": dict(authorization),
        "intake": {"controller": plan["controller"], "intake_id": plan["intake_id"], "plan": plan_path, "plan_sha256": sha256_bytes(record_json(dict(plan))),
                   "budget": dict(plan["budget"]), "totals": dict(plan["totals"]), "poll_seconds_by_class": dict(POLL_SECONDS),
                   "pace_margin_seconds": PACE_MARGIN_SECONDS, "retries_of_a_failed_candidate": RETRIES_OF_A_FAILED_CANDIDATE,
                   "fetch_limits": {name: getattr(canary_driver.CANARY_LIMITS, name) for name in ("timeout_seconds", "total_seconds", "max_redirects", "max_body_bytes", "max_attempts")},
                   **({"allocation": {"version": adaptive.ALLOCATION_VERSION, "default_yield_words_per_document": adaptive.DEFAULT_YIELD,
                                      "surplus_factor": adaptive.SURPLUS_FACTOR, "backlog_pace": dict(adaptive.BACKLOG_PACE),
                                      "clarify_share": adaptive.CLARIFY_SHARE, "new_reserve_items": adaptive.NEW_RESERVE_ITEMS,
                                      "backlog_spacing": adaptive.BACKLOG_SPACING,
                                      "stock_max_age_seconds": int(exchange.STOCK_MAX_AGE.total_seconds())},
                       "exchange": {"unit": exchange.UNIT_SCHEMA, "stock": exchange.STOCK_SCHEMA}}
                      if plan["controller"] in ADAPTIVE_CONTROLLERS else {}),
                   "selection": ("never a page fetched before; quarter-scope/1; first what was published since the intake started, then the "
                                 "quarter's backlog (paced, by publication month) and a bounded share of date clarification; the country "
                                 "furthest behind its target of qualified BODY words first, within it the outlet with the fewest"
                                 if plan["controller"] in ADAPTIVE_CONTROLLERS else
                                 "never a page fetched before; quarter-scope/1 (only the current calendar quarter of the outlet; earlier, future "
                                 "and undated candidates never); tiers new, then date clarification (bounded), then quarter backlog newest first, "
                                 "round the outlets; the cycle's backlog budget reserves the polls and new articles still to come"
                                 if plan["controller"] == CONTROLLER_4 else
                                 "never a page fetched before; first what was first listed during the intake and is dated inside its window (newest first), "
                                 "then what a later poll listed first without a date, then at most backlog_items_per_outlet_cycle of the rest"),
                   "extractor": extraction.BASELINE.stage_version,
                   **({"interleaving": "polls outlet after outlet; then one item per outlet and turn, round the outlets, until every "
                                       "outlet's allowance is spent, nothing is due or the cycle ends; what is still due stays due",
                       "workspace_check": incremental_check.CHECK_VERSION} if plan["controller"] != CONTROLLER_2 else {})},
        "research_tdm": policy_module.research_tdm_pin(acquisition_policy),
        "access_control_classifier": access_control.CLASSIFIER_VERSION,
        "robots_parser": F.robots.PARSER_VERSION,
        "crawler_page": canary_driver.crawler_page_pin(repository),
        "outlets": {outlet["outlet_id"]: {"record_sha256": sha256_bytes(canonical_json(registry_.resolve(outlet["outlet_id"])))} for outlet in plan["outlets"]},
        "storage_contract_sha256": storage_contract.read_pin()["bundle_sha256"],
        "storage_target": storage_target,
        "schemas": freeze.schema_ids(),
    }


# --- the budgeted fetcher ----------------------------------------------------------------------------


class IntakeFetcher(F.HttpFetcher):
    """The ordinary fetcher with every transport call counted against the intake's budgets, and nothing asked after
    the deadline. A redirect hop is a request. A request that does not fit is not made, and the refusal is on record.
    """

    def __init__(self, *, budget: IntakeBudget, deadline: datetime, used: Mapping[str, Any] | None = None,
                 permitted: Callable[[], str | None] | None = None, allowances: Mapping[str, Mapping[str, int]] | None = None,
                 **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.budget, self.deadline, self.permitted = budget, deadline, permitted
        self.allowances = dict(allowances or {})            # /3: an outlet's own item limits (none above the budget's)
        # A request is decided, then paced, then sent. Nothing is decided so late that its pacing could carry it past the deadline.
        self.last_decision_at = deadline - timedelta(seconds=PACE_MARGIN_SECONDS)
        used = used or {}
        self.total = int(used.get("total", 0))
        self.items_by_outlet: Counter[str] = Counter(used.get("items_by_outlet") or {})
        self.items_by_origin: Counter[str] = Counter(used.get("items_by_origin") or {})
        self.item_times: dict[str, list[datetime]] = {outlet: list(times) for outlet, times in (used.get("item_times") or {}).items()}
        self.transport_by_outlet: Counter[str] = Counter(used.get("transport_by_outlet") or {})
        self.transport_by_origin: Counter[str] = Counter(used.get("transport_by_origin") or {})
        self._context: tuple[str | None, str | None] = (None, None)
        # /5: the limits hold over any 24 hours. The windows are filled from the evidence -- every request of the workspace in
        # the last window, whichever run made it -- so a restart, or a second authorisation, gets no second allowance.
        self.windows: dict[str, adaptive.RollingCounter] | None = None
        if budget.limit_window_seconds:
            span = budget.limit_window_seconds + WINDOW_MARGIN_SECONDS
            self.windows = {name: adaptive.RollingCounter(span) for name in ("all", "outlet", "origin", "item_outlet", "item_origin")}
            self.windows["hour"] = adaptive.RollingCounter(3600)
            for at, outlet_id, origin, is_item, calls in used.get("events") or ():
                self._count(at, outlet_id, origin, is_item, calls)

    def _count(self, at: datetime, outlet_id: str, origin: str, is_item: bool, calls: int = 1) -> None:
        self.windows["all"].add("", at, calls)
        self.windows["hour"].add("", at, calls)
        self.windows["outlet"].add(outlet_id, at, calls)
        self.windows["origin"].add(origin, at, calls)
        if is_item:
            self.windows["item_outlet"].add(outlet_id, at, calls)
            self.windows["item_origin"].add(origin, at, calls)

    def requests_in_window(self) -> int:
        return self.windows["all"].count("", self.clock()) if self.windows else self.total

    def requests_last_hour(self) -> int:
        return self.windows["hour"].count("", self.clock()) if self.windows else 0

    def window_use(self, outlet_id: str) -> tuple[int, int]:
        """``(item requests, transport calls)`` of an outlet in the window."""
        if self.windows is None:
            return self.items_by_outlet[outlet_id], self.transport_by_outlet[outlet_id]
        now = self.clock()
        return self.windows["item_outlet"].count(outlet_id, now), self.windows["outlet"].count(outlet_id, now)

    def _used(self, scope: str, key: str) -> int:
        """What counts against a limit of an outlet or origin: in the window (/5), else in the whole intake."""
        if self.windows is not None:
            return self.windows[scope].count(key, self.clock())
        held = {"outlet": self.transport_by_outlet, "origin": self.transport_by_origin,
                "item_outlet": self.items_by_outlet, "item_origin": self.items_by_origin}[scope]
        return held[key]

    def _in_the_last_hour(self, outlet_id: str) -> int:
        since = self.clock() - timedelta(hours=1)
        self.item_times[outlet_id] = [at for at in self.item_times.get(outlet_id, []) if at > since]
        return len(self.item_times[outlet_id])

    def refusal(self, outlet_id: str | None, kind: str | None, url: str) -> str | None:
        """Why the next transport call for this request must not be made, or ``None``."""
        if self.clock() >= self.last_decision_at:
            return "intake_deadline_reached"
        if self.permitted is not None and self.permitted() is not None:
            return "intake_permission_withdrawn"                # the switch was turned off under a running intake: the next request is not made
        if self.total >= self.budget.total_requests:
            return "intake_budget_exhausted: total"
        if self.windows is not None and self.requests_in_window() >= self.budget.requests_per_window:
            return "intake_budget_exhausted: window"
        if (self.budget.transport_requests_per_outlet and outlet_id is not None
                and self._used("outlet", outlet_id) >= self.budget.transport_requests_per_outlet):
            return "intake_budget_exhausted: outlet_transport"
        if self.budget.transport_requests_per_origin and self._used("origin", _origin(url)) >= self.budget.transport_requests_per_origin:
            return "intake_budget_exhausted: origin_transport"
        if kind == acquisition.FETCH_KIND_ITEM and outlet_id is not None:
            own = self.allowances.get(outlet_id) or {}
            if self._used("item_outlet", outlet_id) >= own.get("item_requests", self.budget.item_requests_per_outlet):
                return "intake_budget_exhausted: outlet"
            if self._in_the_last_hour(outlet_id) >= own.get("item_requests_per_hour", self.budget.item_requests_per_outlet_hour):
                return "intake_budget_exhausted: outlet_hour"
            if self._used("item_origin", _origin(url)) >= self.budget.item_requests_per_origin:
                return "intake_budget_exhausted: origin"
        return None

    def _denied(self, reason: str) -> policy_module.PolicyDecision:
        return policy_module.PolicyDecision(policy_module.DENY, (reason.split(":")[0],), self.gate.policy["policy_version"], {"intake": reason})

    def fetch(self, request: F.FetchRequest, *, planned_at: datetime | None = None) -> F.FetchOutcome:
        reason = self.refusal(request.outlet_id, request.fetch_kind, request.url)
        if reason is not None:
            planned_at = planned_at or self.clock()
            return F.FetchOutcome(request, F.request_id(request, planned_at), F.FINAL_DENIED, self._denied(reason))
        previous, self._context = self._context, (request.outlet_id, request.fetch_kind)
        try:
            return super().fetch(request, planned_at=planned_at)
        finally:
            self._context = previous

    def robots_evidence(self, outlet_id: str, origin: str):
        if self.robots_due((outlet_id, origin)) and self.refusal(outlet_id, acquisition.FETCH_KIND_ROBOTS, origin) is not None:
            return F.robots.RobotsEvidence(F.robots.EVIDENCE_NOT_CONSULTED, detail="intake_budget_or_deadline")
        previous, self._context = self._context, (outlet_id, acquisition.FETCH_KIND_ROBOTS)
        try:
            return super().robots_evidence(outlet_id, origin)
        finally:
            self._context = previous

    def _decide(self, request: F.FetchRequest, url: str) -> policy_module.PolicyDecision:
        outlet_id, kind = self._context
        reason = self.refusal(outlet_id, kind, url)            # asked for the first request of a fetch and for every redirect hop
        if reason is not None:
            return self._denied(reason)
        return super()._decide(request, url)

    def _request(self, url: str, extra: Sequence[tuple[str, str]] = ()):
        outlet_id, kind = self._context
        reason = self.refusal(outlet_id, kind, url)
        if reason is not None or outlet_id is None:
            raise IntakeStopped(f"a transport call that must not be made: {reason or 'outside any intake context'}")
        self.total += 1
        self.transport_by_outlet[outlet_id] += 1
        self.transport_by_origin[_origin(url)] += 1
        if kind == acquisition.FETCH_KIND_ITEM:
            self.items_by_outlet[outlet_id] += 1
            self.items_by_origin[_origin(url)] += 1
            self.item_times.setdefault(outlet_id, []).append(self.clock())
        if self.windows is not None:
            self._count(self.clock(), outlet_id, _origin(url), kind == acquisition.FETCH_KIND_ITEM)
        return super()._request(url, extra)

    def _pace(self, origin: str) -> None:
        super()._pace(origin)
        if self.clock() >= self.deadline:                      # cannot happen while the margin covers the longest pacing; if it does, nothing is sent
            raise IntakeStopped("the pacing of a request ran past the deadline: the request is not sent")

    def used(self) -> dict[str, Any]:
        return {"total": self.total, "items_by_outlet": dict(sorted(self.items_by_outlet.items())), "items_by_origin": dict(sorted(self.items_by_origin.items()))}


def used_from_evidence(workspace: core_pipeline.Workspace, run_ids: Sequence[str], now: datetime,
                       window_seconds: int = 0, *, records: Sequence[Mapping[str, Any]] | None = None) -> dict[str, Any]:
    """The budgets an intake has spent, counted from its fetch records: a restart does not get a second budget.

    With ``window_seconds`` (/5) also ``events``: every transport call of the workspace in the last window -- of this intake
    or any other -- as ``(at, outlet, origin, is_item, calls)``; the limits of a window count them all.

    ``records``: the fetch records the caller has already read (the finalizer, which counts the intake's own runs only: no window,
    so no other intake's record can matter); otherwise every pack of the workspace is read, as always.
    """
    if records is not None and window_seconds:
        raise ValueError("a window counts every intake's records: it cannot be answered from a subset")
    wanted, total = set(run_ids), 0
    by_outlet: Counter[str] = Counter()
    by_origin: Counter[str] = Counter()
    transport_outlet: Counter[str] = Counter()
    transport_origin: Counter[str] = Counter()
    times: dict[str, list[datetime]] = {}
    events: list[tuple[datetime, str, str, bool, int]] = []
    since = now - timedelta(seconds=window_seconds + WINDOW_MARGIN_SECONDS)
    for record in (records if records is not None else canary_driver.fetch_records(workspace)) if wanted or window_seconds else ():
        ours = record["run_id"] in wanted
        if not ours and not window_seconds:
            continue
        calls = canary_driver.transport_calls(record)
        final = (record.get("response") or {}).get("final_url")
        origin = _origin(final if isinstance(final, str) and "://" in final else record["request"]["requested_url"])
        at = datetime.fromisoformat(record["fetch_started_at"].replace("Z", "+00:00"))
        is_item = record["fetch_kind"] == acquisition.FETCH_KIND_ITEM
        if window_seconds and at > since and calls:
            events.append((at, record["outlet_id"], origin, is_item, calls))
        if not ours:
            continue
        total += calls
        transport_outlet[record["outlet_id"]] += calls
        transport_origin[origin] += calls
        if is_item:
            by_outlet[record["outlet_id"]] += calls
            by_origin[origin] += calls
        if is_item and at > now - timedelta(hours=1):
            times.setdefault(record["outlet_id"], []).extend([at] * calls)
    return {"total": total, "items_by_outlet": dict(by_outlet), "items_by_origin": dict(by_origin), "item_times": times,
            "transport_by_outlet": dict(transport_outlet), "transport_by_origin": dict(transport_origin),
            "events": sorted(events)}


# --- what is requested --------------------------------------------------------------------------------

NEW_IN_WINDOW, NEW_UNDATED, FIRST_POLL_UNDATED, OLDER = "new_dated_in_window", "new_undated_later_poll", "first_poll_undated", "older_than_window"
KNOWN_BEFORE = "known_before_intake"


def novelty(candidate: Mapping[str, Any], first_event: Mapping[str, Any] | None, started_at: datetime, first_poll_done: Mapping[str, str]) -> str:
    """What a candidate is to an intake, from when it was first listed and what its channel says about its date.

    A URL that is found for the first time is not thereby an article published during the intake: what a channel lists
    at its first poll is its stock. Only a date inside the window, or a first listing in a *later* poll, says new.
    """
    listed = datetime.fromisoformat(candidate["first_listed_at"].replace("Z", "+00:00"))
    if listed < started_at:
        return KNOWN_BEFORE
    published = discovery.entry_instant(first_event["hints"]) if first_event else None
    if published is not None:
        return NEW_IN_WINDOW if published >= started_at else OLDER
    done = first_poll_done.get(candidate["first_channel_id"])
    first_poll = done is None or listed <= datetime.fromisoformat(done.replace("Z", "+00:00"))
    return FIRST_POLL_UNDATED if first_poll else NEW_UNDATED


def selector(started_at: datetime, first_poll_done: Mapping[str, str], backlog_per_cycle: int) -> Callable[[Sequence[schedule.CandidateState], Any], list[schedule.CandidateState]]:
    """The order in which an intake requests: new and dated inside the window (newest first), then new and undated,
    then at most ``backlog_per_cycle`` of the rest (the most recently listed first). Never a page that was fetched before.
    """
    def select(due: Sequence[schedule.CandidateState], tables: Any) -> list[schedule.CandidateState]:
        fresh, undated, backlog = [], [], []
        for state in due:
            if state.state not in (schedule.NEVER_FETCHED, schedule.FAILING) or state.attempts > RETRIES_OF_A_FAILED_CANDIDATE:
                continue                                           # a revisit of a fetched page is not an intake's business
            candidate = tables.candidates[state.candidate_id]
            event = tables.first_event_of(state.candidate_id)
            kind = novelty(candidate, event, started_at, first_poll_done)
            published = discovery.entry_instant(event["hints"]) if event else None
            if kind == NEW_IN_WINDOW:
                fresh.append((-published.timestamp(), state.candidate_id, state))
            elif kind == NEW_UNDATED:
                undated.append((candidate["first_listed_at"], state.candidate_id, state))
            else:
                backlog.append((published.timestamp() if published else 0.0, candidate["first_listed_at"], state.candidate_id, state))
        undated.sort(key=lambda row: (row[0], row[1]), reverse=True)
        backlog.sort(key=lambda row: row[:3], reverse=True)        # the most recently dated first, then the most recently listed
        return [row[-1] for row in sorted(fresh, key=lambda row: row[:2])] + [row[-1] for row in undated] + [row[-1] for row in backlog[:backlog_per_cycle]]
    return select


# --- state ---------------------------------------------------------------------------------------------


def state_path(state_dir: Path) -> Path:
    return Path(state_dir) / STATE_FILE


def read_state(state_dir: Path) -> dict[str, Any]:
    try:
        state = json.loads(state_path(state_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise IntakeStopped(f"the intake has no readable state: {error}") from error
    if state.get("schema") != STATE_SCHEMA:
        raise IntakeStopped(f"not a {STATE_SCHEMA}")
    return state


def write_state(state_dir: Path, state: Mapping[str, Any]) -> None:
    write_bytes_atomic(state_path(state_dir), record_json(dict(state)))     # whole or absent, never half


def initial_state(plan: Mapping[str, Any], *, started_at: datetime, baseline: Mapping[str, Any]) -> dict[str, Any]:
    """The state an intake starts with. The clock starts here: the deadline is fixed now and never moved."""
    deadline = started_at + timedelta(seconds=plan["budget"]["duration_seconds"])
    return {"schema": STATE_SCHEMA, "intake_id": plan["intake_id"], "controller": plan["controller"], "status": RUNNING,
            "started_at_utc": format_instant(started_at), "deadline_at_utc": format_instant(deadline),
            "started_at_local": started_at.astimezone().isoformat(timespec="seconds"), "deadline_at_local": deadline.astimezone().isoformat(timespec="seconds"),
            "plan_sha256": sha256_bytes(record_json(dict(plan))), "baseline": dict(baseline),
            "cycle": 0, "cycle_started_at": None, "run_ids": [], "channel_last_poll": {}, "first_poll_done": {}, "outlets_done_in_cycle": [],
            "requests_total": 0, "items_by_outlet": {}, "item_pages_2xx": 0, "errors": [], "holds": {}, "restarts": 0,
            "preservation": "nothing pending", "last_checkpoint_at": format_instant(started_at), "finalized": None}


LOG_MAX_BYTES = 4 * 1024 * 1024      # CPD-0035: the controller log is kept to this size and one previous generation (``controller.log.1``)


def _log(state_dir: Path, message: str) -> None:
    path = Path(state_dir) / LOG_FILE
    try:
        if path.stat().st_size > LOG_MAX_BYTES:
            os.replace(path, path.with_name(LOG_FILE + ".1"))         # the controller's own log: the older generation is replaced
    except OSError:
        pass
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(f"{format_instant(datetime.now(timezone.utc))} {message}\n")


# --- the controller ---------------------------------------------------------------------------------------


@dataclass
class Environment:
    """What a controller runs against. Everything a test replaces is here."""

    workspace: core_pipeline.Workspace
    registry: Any
    policy: Mapping[str, Any]
    identity: Any
    schedule_policy: schedule.SchedulePolicy
    candidate_rules: Mapping[str, Mapping[str, Any]]
    preservation_root: Callable[[], Path]
    spool_root: Callable[[], Path] | None
    spool_policy: outage_spool.SpoolPolicy | None
    clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
    sleep: Callable[[float], None] = time.sleep
    fetcher_options: Mapping[str, Any] | None = None       # tests: connect_override
    # Asked before every cycle: ``None``, or why no further request may be made (the switch is off, a pinned file changed).
    still_permitted: Callable[[], str | None] | None = None
    # CPD-0033: the resource policy. With it, an intake goes on while what is pending stays inside the policy's bounds
    # (count, bytes, age, and the RUNTIME free-space floor) and pauses beyond them; the operator's PAUSE_IO file pauses it.
    # Without it (``None``) nothing more is asked while anything is pending -- the behaviour of intake-controller/1.
    resource_policy: Any = None
    # /6: the writer's one ledger, read in full once and then extended (``core_pipeline.LedgerCache``); made at the first use
    ledger_cache: Any = None
    # /6: what the controller does with a wait that is long enough (``pause``): given the instant by which it must be over, applies and derives
    # what a worker finished. Set by ``run`` for /6 with a resource policy; ``None``: a wait is a wait.
    idle_work: Callable[[datetime], None] | None = None
    # /6: the root a derivation reads (a read is not a new transfer: the gate answers a back-off or a degraded share, not CO.RA.PAN's
    # quiet window), and the probe that says whether a preservation worker holds its lock. ``None``: the preservation root, and the
    # worker's own lock probe.
    read_root: Callable[[], Path] | None = None
    worker_alive: Callable[[], bool] | None = None
    # CPD-0068: the packs found dual-copy by the last classification, with the instant of the check. A classification reads a seal record
    # and two spool records per pack, and the controller asks it after every outlet: a dual-copy pack is remembered for
    # ``DUAL_RECHECK_SECONDS`` (a spool copy does not vanish between two outlets), a single-copy one is looked at every time.
    dual_seen: dict[str, datetime] = field(default_factory=dict)
    # CPD-0068 (review #1, second review #1): the pending packs of the workspace that are **not** of this intake's outlets *and* that this intake's
    # machinery can preserve -- they are **handed over to the worker** (an inbox entry stands: the worker preserves any inbox entry whatever its outlet,
    # and with no worker alive the inline catch-up takes them), as the last pass of the controller found them. Under ``local_first`` the pending
    # bounds (count, bytes, the 72 h and 336 h ages, the floors) cover them too: an earlier intake's single-copy pack does not become safer for the
    # next intake asking on, and it **will** be preserved by this intake's worker or catch-up, so a bound on it lifts again. Empty without
    # ``local_first`` -- the bounds then stay what they were (this intake's own packs).
    foreign_pending: set[str] = field(default_factory=set)
    # CPD-0068 (second review #1): the pending packs of other outlets that are **not** handed over (a deferred qualification pack of CPD-0036, a pack of an
    # outlet the new plan dropped whose intake never handed it over). Nothing of this intake can preserve them, so a bound on them could only hold the
    # controller for good: they are never counted by a bound and never refuse a start. They are a **risk**, reported (``foreign_unmanaged_pending``).
    foreign_unmanaged: set[str] = field(default_factory=set)
    # CPD-0068 (third review #2): handed-over packs of other outlets the worker **refused for their content** (``status["refused"]``): neither the worker
    # nor the inline catch-up will preserve them, so no bound counts them and the catch-up skips them; reported (``foreign_refused_pending``).
    foreign_refused: set[str] = field(default_factory=set)
    # CPD-0068: when this controller last served the closed intakes of the workspace (:func:`serve_closed_intakes`)
    served_at: datetime | None = None


DUAL_RECHECK_SECONDS = 300.0


def _spool_of(env: "Environment") -> Path | None:
    """The spool root as the environment resolves it, or ``None`` when it has none or cannot be resolved now (every pack is then single-copy:
    a spool that cannot be found is no second copy)."""
    if env.spool_root is None:
        return None
    try:
        return Path(env.spool_root())
    except (StorageRefusal, OSError):
        return None


def classify_pending(env: "Environment", waiting: Sequence[str], now: datetime) -> tuple[list[str], list[str], Path | None]:
    """``(dual, single, spool)`` of the pending packs (CPD-0068): ``local_first.split`` against the spool this environment resolves, with the
    dual-copy answers kept for ``DUAL_RECHECK_SECONDS``. Without a ``local_first`` policy every pack is single-copy and nothing is read."""
    policy = env.resource_policy
    if policy is None or getattr(policy, "local_first", None) is None:
        return [], list(waiting), None
    spool = _spool_of(env)
    if spool is None:
        env.dual_seen.clear()          # a spool that cannot be resolved is no second copy: a remembered answer must not outlive it (review #11)
        return [], list(waiting), None
    wanted = set(waiting)
    keep = {i: at for i, at in env.dual_seen.items() if i in wanted and 0 <= (now - at).total_seconds() < DUAL_RECHECK_SECONDS}
    unknown = [i for i in waiting if i not in keep]
    fresh_dual, single = local_first.split(env.workspace, spool, unknown)
    for identifier in fresh_dual:
        keep[identifier] = now
    env.dual_seen.clear()
    env.dual_seen.update(keep)
    return [i for i in waiting if i in keep], single, spool


def handed_over_packs(workspace: core_pipeline.Workspace) -> set[str]:
    """CPD-0068 (second review #1): the packs the preservation worker has an inbox entry for -- a listing of the worker's own directory, no ledger
    read. The inbox name of a pack is its id (``preservation._object_id``). What stands here is preserved by the worker whatever the outlet.
    Names only, unsorted: a stray file whose name is no pack id is no reason for a bound to raise."""
    directory = preservation_worker.worker_directory(workspace) / preservation_worker.INBOX
    if not directory.is_dir():
        return set()
    with os.scandir(directory) as entries:
        return {e.name[:-5] for e in entries if e.name.endswith(".json") and e.is_file()}


def split_handed_over(workspace: core_pipeline.Workspace, packs: Iterable[str]) -> tuple[list[str], list[str]]:
    """``(handed over, not handed over)`` of ``packs``, order kept."""
    packs = list(packs)
    handed = handed_over_packs(workspace)
    return [p for p in packs if p in handed], [p for p in packs if p not in handed]


def unmanaged_report(workspace: core_pipeline.Workspace, packs: Iterable[str]) -> dict[str, Any] | None:
    """CPD-0068 (second review #1): ``{"packs": n, "oldest_sealed": instant}`` for pending packs nothing of the running intake preserves (not handed
    over), or ``None`` when there is none. A risk signal for the operator, never a bound."""
    packs = list(packs)
    if not packs:
        return None
    oldest: datetime | None = None
    for identifier in packs:
        try:
            sealed = datetime.fromtimestamp((workspace.packs / f"{identifier}.warc.gz").stat().st_mtime, timezone.utc)
        except OSError:
            continue
        oldest = sealed if oldest is None or sealed < oldest else oldest
    return {"packs": len(packs), "oldest_sealed": None if oldest is None else format_instant(oldest)}


def _note_foreign(env: "Environment", foreign: Iterable[str]) -> set[str]:
    """Record what the last pass found pending beyond this intake's outlets: under ``local_first`` the handed-over ones (``env.foreign_pending``: a
    bound counts them, the worker or the inline catch-up preserves them) apart from the rest (``env.foreign_unmanaged``: reported, never a bound).
    Returns the handed-over ones. Without ``local_first`` all of it is ``foreign_pending`` as before and no bound reads it."""
    foreign = set(foreign)
    if getattr(env.resource_policy, "local_first", None) is None or not foreign:
        env.foreign_pending, env.foreign_unmanaged, env.foreign_refused = foreign, set(), set()
        return set(foreign) if getattr(env.resource_policy, "local_first", None) is not None else set()
    handed, unmanaged = split_handed_over(env.workspace, sorted(foreign))
    try:
        refused = set((preservation_worker.read_status(env.workspace).get("refused") or {}).keys())
    except (OSError, ValueError, AttributeError):
        refused = set()
    refused &= set(handed)
    env.foreign_pending, env.foreign_unmanaged, env.foreign_refused = set(handed) - refused, set(unmanaged), refused
    return set(handed) - refused


def _bounds_refusal(env: "Environment", packs: Sequence[str], now: datetime, *, max_packs: int, max_bytes: int, max_age_hours: int, kind: str,
                    bound: str) -> str | None:
    """The count, byte and age bounds of one group of pending packs; ``kind`` and ``bound`` only word the refusal."""
    if len(packs) > max_packs:
        return f"{len(packs)} {kind}packs pending, more than the {bound}'s {max_packs}"
    size, oldest = 0, None
    for identifier in packs:
        try:
            stat = (env.workspace.packs / f"{identifier}.warc.gz").stat()
        except OSError:
            return f"{identifier}: pending, and its sealed pack cannot be read in the workspace"
        size += stat.st_size
        sealed = datetime.fromtimestamp(stat.st_mtime, timezone.utc)
        oldest = sealed if oldest is None or sealed < oldest else oldest
    if size > max_bytes:
        return f"{size} bytes {kind}pending, more than the {bound}'s {max_bytes}"
    if oldest is not None and now - oldest > timedelta(hours=max_age_hours):
        return f"the oldest {kind}pending pack was sealed {oldest.isoformat(timespec='seconds')}, more than {max_age_hours} h ago"
    return None


def decision_packs(env: "Environment", waiting: Sequence[str]) -> list[str]:
    """The pending packs a bound is decided on: this intake's own (``waiting``) and, under ``local_first``, every other pending pack of the
    workspace the last pass of the controller found (``env.foreign_pending``; review #1). Without ``local_first`` exactly ``waiting``."""
    if getattr(env.resource_policy, "local_first", None) is None or not env.foreign_pending:
        return list(waiting)
    return sorted(set(waiting) | env.foreign_pending)


def pending_refusal(env: "Environment", waiting: Sequence[str], now: datetime, *,
                    classified: tuple[list[str], list[str], Path | None] | None = None) -> str | None:
    """Why no further request may be made while ``waiting`` packs are pending (CPD-0033), or ``None``.

    ``classified`` (CPD-0068): the result of :func:`classify_pending` for exactly :func:`decision_packs` of this call, when the caller has it
    (:func:`_note_local_copies` returns it): one classification per decision point, not one per question asked of it.

    The received bytes of a pending pack are complete and verified in the workspace (and in the spool when it had room):
    an honest ``PENDING`` (contract P4/P5). They are safe only within what the local disk guarantees, so the intake goes
    on asking only while the pending packs are within the policy's bounds of count, bytes and age and the RUNTIME volume
    is above its floor. Without a resource policy every pending pack stops the requests, as before.

    With a ``local_first`` policy (CPD-0068) the pending packs are two groups. A **single-copy** pack (the workspace copy only) is bounded
    exactly as before (``pending``: 5,000 packs, 5 GiB, 72 h). A **dual-copy** pack (a verified second copy in the spool, on another
    volume) is bounded by ``local_first.dual_copy`` (count, bytes, age), and while there is one the SPOOL volume must be above its floor.
    The age below ``dual_max_age_hours`` is a risk signal (:func:`pending_risk`), never a stop.
    """
    policy = env.resource_policy
    if policy is None:
        return f"{len(waiting)} packs pending and no resource policy: nothing is asked until they are preserved" if waiting else None
    from . import resource_policy as R

    local = getattr(policy, "local_first", None)
    waiting = decision_packs(env, waiting)
    if not waiting:
        return None
    if local is None:
        dual, single, spool = [], list(waiting), None
    else:
        dual, single, spool = classified if classified is not None else classify_pending(env, waiting, now)
    refusal = _bounds_refusal(env, single, now, max_packs=policy.pending_max_packs, max_bytes=policy.pending_max_bytes,
                              max_age_hours=policy.pending_max_age_hours, kind="", bound="policy")
    if refusal is None and dual:
        refusal = (_bounds_refusal(env, dual, now, max_packs=local.dual_max_packs, max_bytes=local.dual_max_bytes,
                                   max_age_hours=local.dual_max_age_hours, kind="dual-copy ", bound="local-first policy")
                   or R.free_space_refusal("SPOOL", spool, policy))
    return refusal or R.free_space_refusal("RUNTIME", env.workspace.root, policy)


def pending_risk(env: "Environment", waiting: Sequence[str], now: datetime, *,
                 classified: tuple[list[str], list[str], Path | None] | None = None) -> str | None:
    """CPD-0068: a **risk signal**, never a stop -- dual-copy packs that have waited for the share longer than ``dual_warn_age_hours``.
    ``None`` without a ``local_first`` policy or without such a pack. ``classified``: as for :func:`pending_refusal`."""
    policy = env.resource_policy
    local = getattr(policy, "local_first", None)
    waiting = decision_packs(env, waiting)
    if local is None or not waiting:
        return None
    dual, _, _ = classified if classified is not None else classify_pending(env, waiting, now)
    old = []
    for identifier in dual:
        try:
            sealed = datetime.fromtimestamp((env.workspace.packs / f"{identifier}.warc.gz").stat().st_mtime, timezone.utc)
        except OSError:
            continue
        if now - sealed > timedelta(hours=local.dual_warn_age_hours):
            old.append(sealed)
    if not old:
        return None
    return (f"{len(old)} dual-copy packs have waited for the share longer than {local.dual_warn_age_hours} h (the oldest since "
            f"{min(old).isoformat(timespec='seconds')}); new requests stop at {local.dual_max_age_hours} h")


def _note_local_copies(env: "Environment", state: dict[str, Any], waiting: Sequence[str], now: datetime) -> tuple[list[str], list[str], Path | None] | None:
    """Under ``local_first``: what the state says about the pending packs' local copies (``local_copies``: this intake's own, counts and the
    instant; ``local_copies_workspace`` when other intakes' packs are pending too) and the risk signal (``preservation_risk``, over the packs
    of the whole workspace, ``None`` when there is none). Classifies **once** (review #6) and returns the classification of
    :func:`decision_packs`, to pass to :func:`pending_refusal` of the same decision point; ``None`` without ``local_first``."""
    local = getattr(env.resource_policy, "local_first", None)
    if local is None:
        return None
    every = decision_packs(env, waiting)
    classified = classify_pending(env, every, now)
    dual, single, _ = classified
    own = set(waiting)
    state["local_copies"] = {"at": format_instant(now), "dual_copy": sum(1 for p in dual if p in own), "single_copy": sum(1 for p in single if p in own)}
    if len(every) != len(own):
        state["local_copies_workspace"] = {"dual_copy": len(dual), "single_copy": len(single)}
    else:
        state.pop("local_copies_workspace", None)
    state["preservation_risk"] = pending_risk(env, waiting, now, classified=classified)
    # second review #1: pending packs nothing of this intake preserves (deferred qualification packs, packs of dropped outlets that were never handed
    # over) are no bound's business -- they are a standing risk the operator reads here
    unmanaged = unmanaged_report(env.workspace, sorted(env.foreign_unmanaged))
    if unmanaged is not None:
        state["foreign_unmanaged_pending"] = unmanaged
    else:
        state.pop("foreign_unmanaged_pending", None)
    if env.foreign_refused:
        state["foreign_refused_pending"] = {"packs": len(env.foreign_refused), "ids": sorted(env.foreign_refused)[:10]}
    else:
        state.pop("foreign_refused_pending", None)
    return classified


class LedgerWriterBusy(WorkspaceBusy):
    """Another intake's controller, drain or finalizer holds the one ledger-writer lock of this runtime workspace (CPD-0068)."""


@contextmanager
def ledger_writer(env: "Environment", purpose: str):
    """The runtime workspace's **one ledger writer** at the level of the intakes (CPD-0068): an OS lock on ``<runtime>/intake`` (its
    ``.writer.lock`` is a file, never a directory, so no glob of the intakes' state directories meets it). Until now only
    ``other_intake_running`` (one unfinished intake at a time) guaranteed that a controller, a drain and a finalizer of two
    intakes did not write the ledger together; with an earlier intake allowed to wait for its finalization while the next one runs,
    the lock does. Taken after the intake's own state-directory lock, never waited for: the process that does not get it says so
    (:class:`LedgerWriterBusy`) and tries again at its next tick."""
    stack = ExitStack()
    try:
        stack.enter_context(exclusive(Path(env.workspace.root) / "intake", f"ledger writer: {purpose}"))
    except WorkspaceBusy as busy:
        raise LedgerWriterBusy(f"another intake holds the ledger writer of this workspace; refused: {purpose}") from busy
    with stack:
        yield


def io_refusal(env: "Environment") -> str | None:
    """Why the intake must not make a request now for a reason of shared resources (CPD-0033): the operator's PAUSE_IO
    file, or the RUNTIME volume below its floor. ``None`` without a resource policy."""
    if env.resource_policy is None:
        return None
    from . import resource_policy as R

    return R.paused(env.workspace.root) or R.free_space_refusal("RUNTIME", env.workspace.root, env.resource_policy)


def _due_channels(outlet: Mapping[str, Any], state: Mapping[str, Any], now: datetime) -> list[str]:
    due = []
    for channel in outlet["channels"]:
        last = state["channel_last_poll"].get(channel["channel_id"])
        if last is None or now - datetime.fromisoformat(last.replace("Z", "+00:00")) >= timedelta(seconds=channel["poll_seconds"]):
            due.append(channel["channel_id"])
    return due


def run(plan: Mapping[str, Any], state_dir: Path, environment: Environment) -> dict[str, Any]:
    """Run the intake until its deadline, a stop request or a systemic failure. Returns the state it leaves.

    Restartable at any point: the deadline and the plan are those of the state file, the budgets are counted from the
    fetch records of the intake's runs, and holds are derived from every preserved answer. One controller at a time.
    """
    state_dir = Path(state_dir)
    env = environment
    with exclusive(state_dir, "intake controller"), ledger_writer(env, "intake controller"):
        state = read_state(state_dir)
        if state["status"] != RUNNING:
            return state
        if state["plan_sha256"] != sha256_bytes(record_json(dict(plan))):
            raise IntakeStopped("the plan is not the plan this intake was started with")
        holds = canary_driver.access_holds_from_evidence(env.workspace, reclassify=True)
        # The plan was validated against the holds when the intake was started. A hold that arose since stops the
        # requests it covers (the fetcher's own rule), not the intake: an outlet that is held is passed over.
        budget = validate_plan(plan, env.registry, env.policy, {})
        started_at = datetime.fromisoformat(state["started_at_utc"].replace("Z", "+00:00"))
        deadline = datetime.fromisoformat(state["deadline_at_utc"].replace("Z", "+00:00"))
        for run_id in acquisition.unfinished_runs(env.workspace.root):      # a cycle the last process did not finish
            if run_id in state["run_ids"]:
                acquisition.close_run(env.workspace.root, _RunRef(run_id), finished_at=env.clock(), status="FAILED", counts={}, pack_ids=[],
                                      errors=["the controller process ended before this cycle did; the intake went on in a new cycle"])
                state["restarts"] += 1
        outlet_ids = [o["outlet_id"] for o in plan["outlets"]]
        handing_over = plan["controller"] == CONTROLLER_6            # /6: the share I/O of preservation is the worker's; this process seals, hands over, applies
        if handing_over:
            _seal_open(env, outlet_ids)
            if env.resource_policy is not None:
                env.idle_work = _make_idle_work(env, state)       # the pacing waits of the cycle apply and derive the receipts that stand
        else:
            _finish_open_packs(env, outlet_ids)
        adaptively = plan["controller"] in ADAPTIVE_CONTROLLERS
        if adaptively:                      # the units directory says to processing, before the first request, how this intake delivers
            from . import intake_adaptive

            exchange.units_directory(env.workspace.root, plan["intake_id"]).mkdir(parents=True, exist_ok=True)
            if state["run_ids"]:
                intake_adaptive.reconcile_units(env, plan, state)
        fetcher = IntakeFetcher(budget=budget, deadline=deadline,
                                used=used_from_evidence(env.workspace, state["run_ids"], env.clock(), budget.limit_window_seconds),
                                permitted=env.still_permitted,
                                identity=env.identity, gate=policy_module.PolicyGate(env.policy, env.registry, env.identity),
                                limits=canary_driver.CANARY_LIMITS, clock=env.clock, sleep=lambda seconds: pause(env, seconds), access_holds=holds,
                                allowances={o["outlet_id"]: o["allowance"] for o in plan["outlets"] if "allowance" in o},
                                **dict(env.fetcher_options or {}))
        # Read, and authenticated, once: this process is the workspace's only writer for as long as it runs.
        tables = http_acquisition.discovery_tables(env.workspace)
        if handing_over:
            _live_ledger(env)                           # /6: one ledger view for the whole process (acquisition, sealing, applying, publishing)
        interleaved = plan["controller"] != CONTROLLER_2
        loaded = _held_evidence(env, tables) if interleaved else None
        if adaptively and state["run_ids"]:                  # what a process that ended left to be published
            intake_adaptive.publish_units(env, plan, state, state_dir, loaded)
        serve_closed_intakes(env, state_dir, loaded)          # CPD-0068: an earlier intake that closed out and waits is served while this one holds the lock
        check: dict[str, Any] = {}
        _log(state_dir, f"controller started: cycle {state['cycle']}, {fetcher.total} requests used, deadline {state['deadline_at_utc']}")
        while env.clock() < fetcher.last_decision_at and not (state_dir / STOP_FILE).exists():
            cycle_started = env.clock()
            refusal = env.still_permitted() if env.still_permitted is not None else None
            if refusal is not None:                                 # the switch was turned off, or what the baseline pins has changed
                return _stop(state_dir, state, BLOCKED, refusal)
            if env.resource_policy is None:                         # intake-controller/1 behaviour: every pending pack, every time
                pending = _finish_open_packs(env, [o["outlet_id"] for o in plan["outlets"]], sealed_pending=True)
                waiting = {identifier for identifier, result in pending.items() if result != preservation.STATE_PRESERVED}
            elif handing_over:
                # /6: nothing is transferred here. Seal, hand over, apply the receipts that stand -- bounded, so that the first request
                # of the cycle waits for at most PRE_CYCLE_SECONDS (measured into the state: ``pre_cycle_seconds``)
                waiting = _worker_pass(env, state, outlet_ids, max_seconds=PRE_CYCLE_SECONDS)
                state.setdefault("pre_cycle_seconds", {})[str(state["cycle"] + 1)] = round((env.clock() - cycle_started).total_seconds(), 1)
            else:
                waiting = _catch_up(env, state, outlet_ids, cycle_started)
            state["preservation"] = _pending_text(waiting)
            classified = _note_local_copies(env, state, sorted(waiting), cycle_started)       # one classification for this decision point
            hold = pending_refusal(env, sorted(waiting), cycle_started, classified=classified) or io_refusal(env)
            if hold is not None:
                if handing_over:
                    # Held by the pending bounds (or the operator's pause, the disk's floor): the worker works the backlog off, this process
                    # applies what it finished; with no worker alive the backlog is preserved inline in the time of this wait, so that
                    # a bound never stalls the intake for good (the first /6 could).
                    waiting = _worker_pass(env, state, outlet_ids, until=env.clock() + timedelta(seconds=HELD_STEP_SECONDS), inline_if_dead=True)
                    state["preservation"] = _pending_text(waiting)
                    hold = pending_refusal(env, sorted(waiting), env.clock()) or io_refusal(env)
            if hold is not None:
                # What was received is not safe enough to receive more (the target is away beyond the local bounds), or the
                # operator paused shared I/O, or the local disk is low: nothing more is asked for until that changes.
                if state.get("held_because") != hold:                # an expected, lasting hold is logged once, not every five minutes
                    _log(state_dir, f"no request: {hold}")
                state["held_because"] = hold
                write_state(state_dir, state)
                env.sleep(min(300.0, max(1.0, (fetcher.last_decision_at - env.clock()).total_seconds())))
                continue
            state["held_because"] = None
            state["cycle"] += 1
            state["cycle_started_at"], state["outlets_done_in_cycle"] = format_instant(cycle_started), []
            outlets = [o for o in plan["outlets"]]
            shift = (state["cycle"] - 1) % len(outlets)
            outlets = outlets[shift:] + outlets[:shift]             # every outlet is first in turn: none is always served last
            configuration = {"intake_id": plan["intake_id"], "cycle": state["cycle"], "controller": plan["controller"],
                             "budget": budget.as_record(), "plan_sha256": state["plan_sha256"]}
            if plan["controller"] in QUARTER_CONTROLLERS:             # the quarter scope in force with this run (CPD-0056)
                configuration["quarter_scope"] = {"rule": quarter.RULE, "at": format_instant(cycle_started)}
            run_ = http_acquisition.http_fetch_run(cycle_started, [o["outlet_id"] for o in outlets], configuration, env.identity)
            state["run_ids"].append(run_.run_id)
            write_state(state_dir, state)                           # the run is the intake's before it is opened: a restart finds it
            acquisition.open_run(env.workspace.root, run_)
            counts: Counter[str] = Counter()
            blocked: str | None = None
            if interleaved:
                one_cycle = (intake_adaptive.cycle if adaptively
                             else _quarter_cycle if plan["controller"] == CONTROLLER_4 else _interleaved_cycle)
                blocked, stopped = one_cycle(env, plan, state, state_dir, budget, fetcher, run_, outlets, loaded, started_at,
                                             cycle_started, deadline, waiting, holds, counts)
                if stopped is not None:
                    return stopped
            for outlet in ([] if interleaved else outlets):
                if env.clock() >= fetcher.last_decision_at or (state_dir / STOP_FILE).exists() or blocked is not None:
                    break
                refusal = env.still_permitted() if env.still_permitted is not None else None
                if refusal is not None:
                    return _stop(state_dir, state, BLOCKED, refusal)
                if set(outlet["web_origins"]) & set(fetcher.access_holds):
                    state["holds"][outlet["outlet_id"]] = "an origin of the outlet is held"
                    continue
                channels = [c for c in _due_channels(outlet, state, env.clock())
                            if next(x["url"] for x in outlet["channels"] if x["channel_id"] == c) not in fetcher.access_holds]
                try:
                    summary = http_acquisition.run_http_acquisition(
                        env.workspace, env.registry, run_, outlet["outlet_id"], fetcher=fetcher, channel_ids=channels, budget=budget.discovery,
                        max_item_fetches=budget.items_per_outlet_cycle, schedule_policy=env.schedule_policy, clock=env.clock,
                        candidate_rules=env.candidate_rules, tables=tables,
                        select_due=selector(started_at, state["first_poll_done"], budget.backlog_items_per_outlet_cycle))
                    preserved = canary_driver._preserve(env.workspace, summary["open_pack_ids"], env.preservation_root, env.spool_root, env.spool_policy, env.clock)
                    canary_driver._derive(env.workspace, env.registry, env.preservation_root, preserved, extraction.BASELINE, env.clock)
                    for identifier, result in preserved.items():
                        (waiting.discard if result["state"] == preservation.STATE_PRESERVED else waiting.add)(identifier)
                    state["preservation"] = _pending_text(waiting)
                    counts.update({f"requests_{key}": value for key, value in summary["requests"].items()})
                    counts["candidates_requested"] += summary["candidates_requested"]
                except (acquisition.AcquisitionError, pack.PackError, preservation.PreservationError, discovery.DiscoveryError, OSError, ValueError, KeyError) as error:
                    # One outlet's trouble is that outlet's: it is on record, and the others go on. What it left open is
                    # sealed and preserved at the next start of a cycle or by the finalizer.
                    state["errors"].append({"at": format_instant(env.clock()), "cycle": state["cycle"], "outlet_id": outlet["outlet_id"],
                                            "error": f"{type(error).__name__}: {str(error)[:300]}"})
                    _log(state_dir, f"outlet error {outlet['outlet_id']}: {type(error).__name__}: {str(error)[:200]}")
                    tables = http_acquisition.reloaded_discovery_tables(env.workspace, tables)   # as they are on disk, whatever the failed call left in memory (read again unless provably unchanged)
                    if len([e for e in state["errors"] if e["cycle"] == state["cycle"]]) > max(5, len(outlets) // 3):
                        return _stop(state_dir, state, FAILED, "more than a third of the outlets failed in one cycle: a systemic fault, not an outlet's")
                now = env.clock()
                for channel_id in channels:
                    state["channel_last_poll"][channel_id] = format_instant(cycle_started)
                    state["first_poll_done"].setdefault(channel_id, format_instant(now))
                state["outlets_done_in_cycle"].append(outlet["outlet_id"])
                state["requests_total"], state["items_by_outlet"] = fetcher.total, dict(sorted(fetcher.items_by_outlet.items()))
                state["holds"].update({key: value for key, value in fetcher.access_holds.items() if key not in holds})
                state["last_checkpoint_at"] = format_instant(now)
                blocked = pending_refusal(env, sorted(waiting), now) or io_refusal(env)
                state["held_because"] = blocked
                write_state(state_dir, state)
            acquisition.close_run(env.workspace.root, run_, finished_at=env.clock(), status="COMPLETED", counts=dict(counts),
                                  pack_ids=[], errors=[e["error"] for e in state["errors"] if e["cycle"] == state["cycle"]][:20])
            if adaptively:                                      # the run is closed and preserved: processing may have it
                published = intake_adaptive.publish_units(env, plan, state, state_dir, loaded)
                if published:
                    _log(state_dir, f"unit published: {', '.join(published)}")
                write_state(state_dir, state)
            serve_closed_intakes(env, state_dir, loaded)
            if interleaved:                                     # /3: what this cycle (and anything since the last check) added
                diagnosis, check["state"] = incremental_check.checkpoint(env.workspace.root, check.get("state"), now=env.clock())
                if diagnosis["classification"] == recovery.NEEDS_REPAIR:
                    recovery.repair(env.workspace.root)
                    diagnosis, check["state"] = incremental_check.checkpoint(env.workspace.root, None, now=env.clock())
                    if env.ledger_cache is not None:
                        env.ledger_cache.forget()                # a repair may have cut the ledger: replay it again
                    loaded = _held_evidence(env, None)          # a repair moved bytes aside: read the evidence again
                state["last_check"] = (diagnosis.get("check") or {}).get("mode")
                if (diagnosis.get("check") or {}).get("part_seconds"):
                    _log(state_dir, f"full workspace audit, seconds per part: {diagnosis['check']['part_seconds']}")
            else:
                diagnosis = recovery.diagnose(env.workspace.root)
                if diagnosis["classification"] == recovery.NEEDS_REPAIR:
                    recovery.repair(env.workspace.root)
                    diagnosis = recovery.diagnose(env.workspace.root)
            if diagnosis["classification"] in (recovery.DAMAGED, recovery.NEEDS_REPAIR):
                return _stop(state_dir, state, FAILED, f"after cycle {state['cycle']} the workspace is {diagnosis['classification']}: {diagnosis.get('damaged') or diagnosis.get('needs_repair')}")
            _log(state_dir, f"cycle {state['cycle']} done: {fetcher.total} requests in all, {sum(fetcher.items_by_outlet.values())} item requests")
            write_state(state_dir, state)
            next_cycle = min(cycle_started + timedelta(seconds=budget.cycle_seconds), fetcher.last_decision_at)
            last_full = None
            while env.clock() < next_cycle and not (state_dir / STOP_FILE).exists() and blocked is None:
                if handing_over and env.resource_policy is not None:
                    # The idle tail (/6): what the worker finished is applied and derived, and the units that waited for it are published;
                    # only without a worker the backlog is preserved here, as long as the time until the next cycle lasts. Cheap polls
                    # (a directory listing) in between; the whole pass (it reads the ledger) when a receipt waits or every FULL_PASS_SECONDS.
                    now = env.clock()
                    receipts = bool(preservation_worker._names(preservation_worker.worker_directory(env.workspace) / preservation_worker.RECEIPTS))
                    if last_full is None or receipts or (now - last_full).total_seconds() >= FULL_PASS_SECONDS:
                        waiting = _worker_pass(env, state, outlet_ids, until=next_cycle, inline_if_dead=True)
                        last_full = env.clock()
                        state["preservation"] = _pending_text(waiting)
                        if units_may_be_ready(state["worker_pass"]):
                            published = intake_adaptive.publish_units(env, plan, state, state_dir, loaded)      # a unit waits for its own packs, not for the cycle's end
                            if published:
                                _log(state_dir, f"unit published: {', '.join(published)}")
                        serve_closed_intakes(env, state_dir, loaded)          # throttled inside: at most every SERVE_CLOSED_SECONDS
                        write_state(state_dir, state)
                    env.sleep(min(TAIL_POLL_SECONDS, max(0.01, (next_cycle - env.clock()).total_seconds())))
                    continue
                env.sleep(min(5.0, max(0.01, (next_cycle - env.clock()).total_seconds())))
        if (state_dir / STOP_FILE).exists() and env.clock() < fetcher.last_decision_at:
            return _stop(state_dir, state, STOPPED, "a stop was requested")
        state["status"] = FINALIZING
        write_state(state_dir, state)
        _log(state_dir, f"no further request: the deadline is {state['deadline_at_utc']}")
        return state


_OUTLET_ERRORS = (acquisition.AcquisitionError, pack.PackError, preservation.PreservationError, discovery.DiscoveryError, OSError,
                  ValueError, KeyError)


def _held_evidence(env: "Environment", tables: Any) -> dict[str, Any]:
    """/3: the evidence the only writer holds across its calls, each read in full once and then extended by what is appended."""
    return {"tables": tables if tables is not None else http_acquisition.discovery_tables(env.workspace),
            "log": http_acquisition.RequestLog(env.workspace), "qualifications": http_acquisition.qualification_table(env.workspace),
            "ledger": _live_ledger(env) if env.ledger_cache is not None else env.workspace.ledger()}


class _Queue:
    """/3: an outlet's items of one cycle -- chosen once, by the intake's selector, up to its allowance -- handed out one at a
    time, each only while the planner still says it is due."""

    def __init__(self, select: Callable[[Sequence[schedule.CandidateState], Any], list[schedule.CandidateState]], allowance: int) -> None:
        self.select, self.allowance, self.order, self.given = select, allowance, None, 0

    @property
    def exhausted(self) -> bool:
        return self.given >= self.allowance or (self.order is not None and not self.order)

    def __call__(self, due: Sequence[schedule.CandidateState], tables: Any) -> list[schedule.CandidateState]:
        if self.order is None:
            self.order = [state.candidate_id for state in self.select(due, tables)][:self.allowance]
        allowed = {state.candidate_id: state for state in due}
        while self.order and self.given < self.allowance:
            candidate = self.order.pop(0)
            if candidate in allowed:
                self.given += 1
                return [allowed[candidate]]
        return []


def _interleaved_cycle(env: "Environment", plan: Mapping[str, Any], state: dict[str, Any], state_dir: Path, budget: IntakeBudget,
                       fetcher: IntakeFetcher, run_: Any, outlets: Sequence[Mapping[str, Any]], loaded: dict[str, Any], started_at: datetime,
                       cycle_started: datetime, deadline: datetime, waiting: set[str], holds: Mapping[str, str],
                       counts: Counter[str]) -> tuple[str | None, dict[str, Any] | None]:
    """One cycle of intake-controller/3. Returns ``(why no more is asked, or None; the state of a stopped intake, or None)``.

    1. **Polls**, outlet after outlet (the outlets in the cycle's rotated order): every due channel of an outlet in one call.
       In the drain period nothing is polled.
    2. **Items, interleaved**: round the outlets, one item per outlet and turn, so that consecutive requests go to different
       origins and each origin's pacing runs while the others are asked. An outlet leaves the round when its allowance of the
       cycle is spent or nothing more is due; the round ends with the cycle. What is still due then stays due.
    3. **Preservation**, outlet by outlet, as in /2.
    """
    cycle_end = min(cycle_started + timedelta(seconds=budget.cycle_seconds), fetcher.last_decision_at)
    draining = bool(budget.drain_seconds) and cycle_started >= deadline - timedelta(seconds=budget.drain_seconds)
    packs_of: dict[str, set[str]] = {o["outlet_id"]: set() for o in outlets}

    def stop_requested() -> bool:
        return env.clock() >= fetcher.last_decision_at or (state_dir / STOP_FILE).exists()

    def acquire(outlet: Mapping[str, Any], channels: list[str], items: int, select: Any) -> dict[str, Any] | None:
        try:
            summary = http_acquisition.run_http_acquisition(
                env.workspace, env.registry, run_, outlet["outlet_id"], fetcher=fetcher, channel_ids=channels, budget=budget.discovery,
                max_item_fetches=items, schedule_policy=env.schedule_policy, clock=env.clock, candidate_rules=env.candidate_rules,
                select_due=select, tables=loaded["tables"], request_log=loaded["log"], qualifications=loaded["qualifications"],
                ledger=loaded["ledger"])
        except _OUTLET_ERRORS as error:
            state["errors"].append({"at": format_instant(env.clock()), "cycle": state["cycle"], "outlet_id": outlet["outlet_id"],
                                    "error": f"{type(error).__name__}: {str(error)[:300]}"})
            _log(state_dir, f"outlet error {outlet['outlet_id']}: {type(error).__name__}: {str(error)[:200]}")
            loaded.update(_held_evidence(env, None))          # as it is on disk, whatever the failed call left in memory
            return None
        packs_of[outlet["outlet_id"]].update(summary["open_pack_ids"])
        counts.update({f"requests_{key}": value for key, value in summary["requests"].items()})
        counts["candidates_requested"] += summary["candidates_requested"]
        return summary

    def too_many_errors() -> bool:
        return len([e for e in state["errors"] if e["cycle"] == state["cycle"]]) > max(5, len(outlets) // 3)

    # 1. polls
    reachable = []
    for outlet in outlets:
        if stop_requested():
            break
        refusal = env.still_permitted() if env.still_permitted is not None else None
        if refusal is not None:
            return None, _stop(state_dir, state, BLOCKED, refusal)
        if set(outlet["web_origins"]) & set(fetcher.access_holds):
            state["holds"][outlet["outlet_id"]] = "an origin of the outlet is held"
            continue
        channels = [] if draining else [c for c in _due_channels(outlet, state, env.clock())
                                        if next(x["url"] for x in outlet["channels"] if x["channel_id"] == c) not in fetcher.access_holds]
        if channels:
            acquire(outlet, channels, 0, None)
            if too_many_errors():
                return None, _stop(state_dir, state, FAILED, "more than a third of the outlets failed in one cycle: a systemic fault, not an outlet's")
            now = env.clock()
            for channel_id in channels:
                state["channel_last_poll"][channel_id] = format_instant(cycle_started)
                state["first_poll_done"].setdefault(channel_id, format_instant(now))
        reachable.append(outlet)

    # 2. items, interleaved
    queues = {o["outlet_id"]: _Queue(selector(started_at, state["first_poll_done"], budget.backlog_items_per_outlet_cycle),
                                     (o.get("allowance") or default_allowance(budget))["items_per_cycle"]) for o in reachable}
    turn = [o for o in reachable if queues[o["outlet_id"]].allowance > 0]
    while turn and env.clock() < cycle_end and not stop_requested():
        refusal = env.still_permitted() if env.still_permitted is not None else None
        if refusal is not None:
            return None, _stop(state_dir, state, BLOCKED, refusal)
        for outlet in list(turn):
            if env.clock() >= cycle_end or stop_requested():
                break
            queue = queues[outlet["outlet_id"]]
            if set(outlet["web_origins"]) & set(fetcher.access_holds):
                turn = [o for o in turn if o is not outlet]        # leaves the round
                continue
            summary = acquire(outlet, [], 1, queue)
            if too_many_errors():
                return None, _stop(state_dir, state, FAILED, "more than a third of the outlets failed in one cycle: a systemic fault, not an outlet's")
            if summary is None or not summary["candidates_requested"] or queue.exhausted:
                turn = [o for o in turn if o is not outlet]        # leaves the round
    if turn:                                                   # the cycle ended before these outlets' items: they stay due
        cut = state.setdefault("items_left_at_cycle_end", {})
        for outlet in turn:
            left = len(queues[outlet["outlet_id"]].order or [])
            if left:
                cut[outlet["outlet_id"]] = cut.get(outlet["outlet_id"], 0) + left

    # 3. preservation, outlet by outlet
    blocked: str | None = None
    for outlet in reachable:
        identifier = outlet["outlet_id"]
        try:
            preserved = canary_driver._preserve(env.workspace, sorted(packs_of[identifier]), env.preservation_root, env.spool_root, env.spool_policy, env.clock)
            canary_driver._derive(env.workspace, env.registry, env.preservation_root, preserved, extraction.BASELINE, env.clock)
            for pack_id, result in preserved.items():
                (waiting.discard if result["state"] == preservation.STATE_PRESERVED else waiting.add)(pack_id)
        except _OUTLET_ERRORS as error:
            state["errors"].append({"at": format_instant(env.clock()), "cycle": state["cycle"], "outlet_id": identifier,
                                    "error": f"{type(error).__name__}: {str(error)[:300]}"})
            _log(state_dir, f"preservation error {identifier}: {type(error).__name__}: {str(error)[:200]}")
        now = env.clock()
        state["preservation"] = _pending_text(waiting)
        state["outlets_done_in_cycle"].append(identifier)
        state["requests_total"], state["items_by_outlet"] = fetcher.total, dict(sorted(fetcher.items_by_outlet.items()))
        state["holds"].update({key: value for key, value in fetcher.access_holds.items() if key not in holds})
        state["last_checkpoint_at"] = format_instant(now)
        blocked = pending_refusal(env, sorted(waiting), now) or io_refusal(env)
        state["held_because"] = blocked
        write_state(state_dir, state)
    return blocked, None


SELECTION_FILE = "selection.jsonl"


def _quarter_cycle(env: "Environment", plan: Mapping[str, Any], state: dict[str, Any], state_dir: Path, budget: IntakeBudget,
                   fetcher: IntakeFetcher, run_: Any, outlets: Sequence[Mapping[str, Any]], loaded: dict[str, Any], started_at: datetime,
                   cycle_started: datetime, deadline: datetime, waiting: set[str], holds: Mapping[str, str],
                   counts: Counter[str]) -> tuple[str | None, dict[str, Any] | None]:
    """One cycle of intake-controller/4 (CPD-0056).

    1. **Polls**, channel by channel round the outlets (consecutive requests go to different origins); a channel that listed
       nothing new in its last two polls is polled half as often until it does.
    2. **Items** in tiers (``quarter_intake``): new articles first, round the outlets; then date clarifications and the quarter
       backlog within the cycle's budget, round the outlets. A candidate a limit would refuse is not handed out and stays due.
    3. **Preservation**, outlet by outlet; the items stop early enough for it.
    """
    q = state.setdefault("quarter", {"rule": quarter.RULE, "cycles": [], "polls_estimate": None, "new_estimate": None,
                                     "preservation_seconds": None, "quiet_polls": {}, "last_cycle_started": None})
    cycle_end = min(cycle_started + timedelta(seconds=budget.cycle_seconds), fetcher.last_decision_at)
    draining = bool(budget.drain_seconds) and cycle_started >= deadline - timedelta(seconds=budget.drain_seconds)
    packs_of: dict[str, set[str]] = {o["outlet_id"]: set() for o in outlets}

    def stop_requested() -> bool:
        return env.clock() >= fetcher.last_decision_at or (state_dir / STOP_FILE).exists()

    def acquire(outlet: Mapping[str, Any], channels: list[str], items: int, select: Any) -> dict[str, Any] | None:
        try:
            summary = http_acquisition.run_http_acquisition(
                env.workspace, env.registry, run_, outlet["outlet_id"], fetcher=fetcher, channel_ids=channels, budget=budget.discovery,
                max_item_fetches=items, schedule_policy=env.schedule_policy, clock=env.clock, candidate_rules=env.candidate_rules,
                select_due=select, tables=loaded["tables"], request_log=loaded["log"], qualifications=loaded["qualifications"],
                ledger=loaded["ledger"])
        except _OUTLET_ERRORS as error:
            state["errors"].append({"at": format_instant(env.clock()), "cycle": state["cycle"], "outlet_id": outlet["outlet_id"],
                                    "error": f"{type(error).__name__}: {str(error)[:300]}"})
            _log(state_dir, f"outlet error {outlet['outlet_id']}: {type(error).__name__}: {str(error)[:200]}")
            loaded.update(_held_evidence(env, None))
            return None
        packs_of[outlet["outlet_id"]].update(summary["open_pack_ids"])
        counts.update({f"requests_{key}": value for key, value in summary["requests"].items()})
        counts["candidates_requested"] += summary["candidates_requested"]
        return summary

    def too_many_errors() -> bool:
        return len([e for e in state["errors"] if e["cycle"] == state["cycle"]]) > max(5, len(outlets) // 3)

    def systemic() -> tuple[None, dict[str, Any]]:
        return None, _stop(state_dir, state, FAILED, "more than a third of the outlets failed in one cycle: a systemic fault, not an outlet's")

    def withdrawn() -> str | None:
        return env.still_permitted() if env.still_permitted is not None else None

    # 1. polls, one channel per outlet and turn
    reachable = []
    for outlet in outlets:
        if set(outlet["web_origins"]) & set(fetcher.access_holds):
            state["holds"][outlet["outlet_id"]] = "an origin of the outlet is held"
            continue
        reachable.append(outlet)
    due: dict[str, list[Mapping[str, Any]]] = {}
    for outlet in reachable:
        channels = []
        for channel in ([] if draining else outlet["channels"]):
            if channel["url"] in fetcher.access_holds:
                continue
            last = state["channel_last_poll"].get(channel["channel_id"])
            interval = channel["poll_seconds"] * (2 if q["quiet_polls"].get(channel["channel_id"], 0) >= 2 else 1)
            if last is None or env.clock() - datetime.fromisoformat(last.replace("Z", "+00:00")) >= timedelta(seconds=interval - 60):
                channels.append(channel)
        due[outlet["outlet_id"]] = channels
    before = fetcher.total
    turn = 0
    while any(len(channels) > turn for channels in due.values()) and not stop_requested():
        for outlet in reachable:
            channels = due[outlet["outlet_id"]]
            if turn >= len(channels) or stop_requested() or set(outlet["web_origins"]) & set(fetcher.access_holds):
                continue
            if withdrawn() is not None:
                return None, _stop(state_dir, state, BLOCKED, withdrawn())
            identifier = channels[turn]["channel_id"]
            if fetcher.refusal(outlet["outlet_id"], acquisition.FETCH_KIND_CHANNEL_DOCUMENT, channels[turn]["url"]) is not None:
                continue                                   # a ceiling would refuse it: not asked
            summary = acquire(outlet, [identifier], 0, None)
            if too_many_errors():
                return systemic()
            now = env.clock()
            state["channel_last_poll"][identifier] = format_instant(cycle_started)
            state["first_poll_done"].setdefault(identifier, format_instant(now))
            if summary is not None:
                polled = [d for d in summary["discovery"] if d["channel_id"] == identifier]
                fresh = sum(d["candidates_new"] for d in polled)
                if fresh or any(http_acquisition.answered(d) for d in polled):
                    q["quiet_polls"][identifier] = 0 if fresh else q["quiet_polls"].get(identifier, 0) + 1
        turn += 1
        state["requests_total"] = fetcher.total
        state["last_checkpoint_at"] = format_instant(env.clock())
        write_state(state_dir, state)
    polls = fetcher.total - before

    # 2. the queue of the cycle, read from the evidence
    index = loaded.setdefault("dates", quarter_intake.DateIndex())
    index.update(loaded["tables"])
    histories = schedule.histories(loaded["log"].rows())
    own: dict[str, dict[str, Any]] = {o["outlet_id"]: {} for o in reachable}
    for identifier, row in loaded["tables"].candidates.items():
        if row["outlet_id"] in own:
            own[row["outlet_id"]][identifier] = row
    queues: dict[str, dict[str, list]] = {}
    classes: Counter[str] = Counter()
    for outlet in reachable:
        identifier = outlet["outlet_id"]
        record = env.registry.resolve(identifier)
        tiers, met = quarter_intake.outlet_queue(
            own[identifier], histories, index, timezone_name=record.get("timezone"), now=env.clock(), started_at=started_at,
            first_poll_done=state["first_poll_done"], channel_kinds={c["channel_id"]: c["kind"] for c in record["channels"]},
            scope_at=cycle_started)
        queues[identifier] = tiers
        classes.update(met)

    def hour_left(identifier: str) -> int:
        own_limit = (fetcher.allowances.get(identifier) or {}).get("item_requests_per_hour", budget.item_requests_per_outlet_hour)
        return max(0, own_limit - fetcher._in_the_last_hour(identifier))

    new_due = sum(min(len(queues[o["outlet_id"]]["new"]), hour_left(o["outlet_id"])) for o in reachable)
    since_last = datetime.fromisoformat(q["last_cycle_started"].replace("Z", "+00:00")) if q["last_cycle_started"] else started_at
    new_listed = sum(1 for tiers in queues.values() for chosen in tiers["new"]
                     if datetime.fromisoformat(loaded["tables"].candidates[chosen.candidate_id]["first_listed_at"].replace("Z", "+00:00")) >= since_last)
    cycles_left = max(1, -(-int((fetcher.last_decision_at - cycle_started).total_seconds()) // budget.cycle_seconds))
    channel_count = sum(len(o["channels"]) for o in plan["outlets"])
    backlog_budget = quarter_intake.cycle_budget(
        total=budget.total_requests, used=fetcher.total, cycles_left=cycles_left,
        polls_per_cycle=q["polls_estimate"] if q["polls_estimate"] is not None else channel_count * 1.3,
        new_per_cycle=q["new_estimate"] if q["new_estimate"] is not None else budget.expected_new_items_per_cycle, new_due=new_due)
    reserve_seconds = q["preservation_seconds"] if q["preservation_seconds"] is not None else 600.0
    items_end = max(cycle_started + timedelta(seconds=budget.cycle_seconds / 2), cycle_end - timedelta(seconds=reserve_seconds))
    items_end = min(items_end, cycle_end)

    selection = state_dir / SELECTION_FILE
    requested: Counter[str] = Counter()

    clarify_limit = int(backlog_budget * quarter_intake.CLARIFY_SHARE)
    clarify_per_outlet = budget.clarification_items_per_outlet_cycle or None
    rotation = {tier: [o for o in reachable if queues[o["outlet_id"]][tier]] for tier in quarter_intake.TIERS}
    taken: Counter[tuple[str, str]] = Counter()

    def budget_left(tier: str) -> bool:
        if tier == quarter_intake.NEW:
            return True
        if requested[quarter_intake.CLARIFY] + requested[quarter_intake.BACKLOG] >= backlog_budget:
            return False
        return tier != quarter_intake.CLARIFY or requested[quarter_intake.CLARIFY] < clarify_limit

    def round_of(tier: str) -> bool:
        """One item per outlet that has one of this tier and an hour's slot. ``True``: something was asked."""
        progressed = False
        for outlet in list(rotation[tier]):
            identifier = outlet["outlet_id"]
            if env.clock() >= items_end or stop_requested() or not budget_left(tier):
                break
            remaining = queues[identifier][tier]
            if (not remaining or set(outlet["web_origins"]) & set(fetcher.access_holds)
                    or (tier == quarter_intake.CLARIFY and clarify_per_outlet and taken[(tier, identifier)] >= clarify_per_outlet)):
                rotation[tier] = [o for o in rotation[tier] if o is not outlet]
                continue
            if hour_left(identifier) <= 0:
                continue              # the hour's window slides: it stays in the round and is asked when a slot frees
            picked: list = []

            def select(due_states: Sequence[schedule.CandidateState], tables: Any, remaining: list = remaining,
                       identifier: str = identifier, picked: list = picked) -> list:
                allowed = {s.candidate_id: s for s in due_states}
                while remaining:
                    chosen = remaining.pop(0)
                    if chosen.candidate_id not in allowed:
                        continue
                    url = tables.candidates[chosen.candidate_id]["fetch_url"]
                    if fetcher.refusal(identifier, acquisition.FETCH_KIND_ITEM, url) is not None:
                        continue                  # a limit would refuse it: not asked, so it stays due
                    picked.append(chosen)
                    return [allowed[chosen.candidate_id]]
                return []

            summary = acquire(outlet, [], 1, select)
            if summary is None or not picked:
                rotation[tier] = [o for o in rotation[tier] if o is not outlet]
                continue
            progressed = True
            requested[tier] += 1
            taken[(tier, identifier)] += 1
            chosen = picked[0]
            with open(selection, "a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps({"at": format_instant(env.clock()), "cycle": state["cycle"], "run_id": run_.run_id,
                                         "outlet_id": identifier, "candidate_id": chosen.candidate_id, "tier": tier,
                                         "quarter_scope": chosen.classification.as_record()}, ensure_ascii=False) + "\n")
        return progressed

    # new articles first; the other tiers fill the turns in which no new article can be asked
    while env.clock() < items_end and not stop_requested():
        if withdrawn() is not None:
            return None, _stop(state_dir, state, BLOCKED, withdrawn())
        progressed = round_of(quarter_intake.NEW)
        if not progressed:
            clarified = round_of(quarter_intake.CLARIFY)
            backlogged = round_of(quarter_intake.BACKLOG)
            progressed = clarified or backlogged
        if too_many_errors():
            return systemic()
        state["requests_total"], state["items_by_outlet"] = fetcher.total, dict(sorted(fetcher.items_by_outlet.items()))
        state["last_checkpoint_at"] = format_instant(env.clock())
        write_state(state_dir, state)
        if not progressed:
            waiting_for_hour = [o for tier in quarter_intake.TIERS if budget_left(tier) for o in rotation[tier]
                                if queues[o["outlet_id"]][tier]]
            if not waiting_for_hour:
                break
            env.sleep(min(30.0, max(1.0, (items_end - env.clock()).total_seconds())))
    if too_many_errors():
        return systemic()
    left = {tier: sum(len(t[tier]) for t in queues.values()) for tier in quarter_intake.TIERS}

    # 3. preservation, outlet by outlet
    preserve_from = env.clock()
    blocked: str | None = None
    for outlet in reachable:
        identifier = outlet["outlet_id"]
        try:
            preserved = canary_driver._preserve(env.workspace, sorted(packs_of[identifier]), env.preservation_root, env.spool_root, env.spool_policy, env.clock)
            canary_driver._derive(env.workspace, env.registry, env.preservation_root, preserved, extraction.BASELINE, env.clock)
            for pack_id, result in preserved.items():
                (waiting.discard if result["state"] == preservation.STATE_PRESERVED else waiting.add)(pack_id)
        except _OUTLET_ERRORS as error:
            state["errors"].append({"at": format_instant(env.clock()), "cycle": state["cycle"], "outlet_id": identifier,
                                    "error": f"{type(error).__name__}: {str(error)[:300]}"})
            _log(state_dir, f"preservation error {identifier}: {type(error).__name__}: {str(error)[:200]}")
        now = env.clock()
        state["preservation"] = _pending_text(waiting)
        state["outlets_done_in_cycle"].append(identifier)
        state["holds"].update({key: value for key, value in fetcher.access_holds.items() if key not in holds})
        state["last_checkpoint_at"] = format_instant(now)
        blocked = pending_refusal(env, sorted(waiting), now) or io_refusal(env)
        state["held_because"] = blocked
        write_state(state_dir, state)
    q["preservation_seconds"] = quarter_intake.blend(q["preservation_seconds"], (env.clock() - preserve_from).total_seconds())
    if state["cycle"] >= 2:                       # the first cycle reads robots files and every channel's stock: no estimate
        if not draining:
            q["polls_estimate"] = quarter_intake.blend(q["polls_estimate"], polls)
        q["new_estimate"] = quarter_intake.blend(q["new_estimate"], new_listed)
    q["last_cycle_started"] = format_instant(cycle_started)
    q["cycles"].append({"cycle": state["cycle"], "at": format_instant(cycle_started), "poll_requests": polls, "classes": dict(sorted(classes.items())),
                        "new_due": new_due, "new_listed_since_last": new_listed, "backlog_budget": backlog_budget,
                        "requested": dict(sorted(requested.items())), "left_unrequested": left, "requests_total": fetcher.total,
                        "items_end": format_instant(items_end), "preservation_seconds": round((env.clock() - preserve_from).total_seconds(), 1)})
    state["requests_total"], state["items_by_outlet"] = fetcher.total, dict(sorted(fetcher.items_by_outlet.items()))
    write_state(state_dir, state)
    return blocked, None


def _hourly(state: dict[str, Any], key: str, now: datetime, limit: int) -> int:
    """What is left of an hourly budget kept in the state file (so a restart does not refill it)."""
    hour = now.strftime("%Y-%m-%dT%H")
    bucket = state.get(key) or {}
    if bucket.get("hour") != hour:
        bucket = {"hour": hour, "used": 0}
    state[key] = bucket
    return max(0, limit - int(bucket.get("used") or 0))


def _spend(state: dict[str, Any], key: str, amount: int) -> None:
    state[key]["used"] = int(state[key].get("used") or 0) + amount


def _warm_cache(env: Environment, state: dict[str, Any], now: datetime) -> None:
    """The bounded warm-up of the manifest cache (CPD-0035): while the cache of the target lacks manifests, at most the policy's
    reads per hour, only when a transfer would be permitted. Once a check finds it complete it is not listed again for it
    (this process stores every manifest it binds). Any refusal of the root is left for the preservation step to meet."""
    known = state.get("manifest_cache") or {}
    if known.get("missing") == 0:
        return
    budget = _hourly(state, "cache_warm_hour", now, env.resource_policy.cache_warm_reads_per_hour)
    if budget == 0:
        return
    from . import preserved_index
    from .storage_roots import StorageRefusal

    try:
        root = env.preservation_root()
        cache = core_pipeline.content_index(env.workspace, root)
        if cache is None:
            return
        done = preserved_index.warm(cache, root, (core_pipeline.AREA_PACKS, core_pipeline.AREA_INDEXES), max_reads=budget)
    except (StorageRefusal, OSError) as error:
        from . import resource_policy as R

        if isinstance(error, OSError):
            R.report_failure(env.preservation_root, f"manifest cache warm-up: {type(error).__name__}")
        return
    _spend(state, "cache_warm_hour", done["read"])
    state["manifest_cache"] = {"missing": done["missing"], "checked_at": format_instant(now), "read_this_hour": state["cache_warm_hour"]["used"]}


def _catch_up(env: Environment, state: dict[str, Any], outlet_ids: Sequence[str], now: datetime, *, until: datetime | None = None,
              attempt: bool = True) -> set[str]:
    """Seal what is open, then preserve a **bounded** part of the backlog (CPD-0035), oldest first; returns the packs still pending.

    * nothing is attempted while the root's gate holds new transfers (CO.RA.PAN degraded, slow or recovering, a back-off, the
      operator's pause): one local check, no contact, no attempt per pack;
    * at most ``catch_up_packs_per_hour`` packs (counted in the state file, so a restart after a long outage does not burst);
    * the first pack that stays pending ends the batch: the share went away again, or the manifest cache is still warming;
    * ``until`` (/6): a pack is begun only while the clock is before it, so that the catch-up never runs into the next cycle; the
      last pack may end after it by the time one pack takes (about half a minute in in7-20261218-24h);
    * ``attempt=False`` (/6, at the start of a cycle): the open packs are sealed and the backlog is counted, nothing is transferred.
    """
    from . import resource_policy as R

    wanted = set(outlet_ids)
    began = env.clock()
    opened = _finish_open_packs(env, outlet_ids)                           # the open packs: sealed, and preserved or spooled
    every_pending = canary_driver.pending_pack_ids(env.workspace)
    backlog = [p for p in every_pending if pack.pack_outlet(p) in wanted]
    # CPD-0068 (second review #1): the pending packs of other outlets are counted by the bounds only when they are handed over to the worker; with no
    # worker alive this catch-up takes exactly those (after the own backlog's turn, within the same hourly budget), so a bound on them lifts and nothing
    # stalls. A pack that is not handed over (a deferred qualification pack) is neither counted nor taken.
    handed_foreign = _note_foreign(env, (p for p in every_pending if pack.pack_outlet(p) not in wanted))
    inline_foreign = sorted(handed_foreign) if handed_foreign and not _worker_is_alive(env) else []
    waiting = {p for p, result in opened.items() if result != preservation.STATE_PRESERVED} | set(backlog)
    held = R.transfer_held(env.preservation_root)
    info: dict[str, Any] = {"backlog": len(backlog), "attempted": 0, "preserved": 0, "held_because": held, "at": format_instant(now)}
    if handed_foreign:
        info["foreign_handed_over"] = len(handed_foreign)
    if (backlog or inline_foreign) and held is None and attempt:
        _warm_cache(env, state, now)
        budget = _hourly(state, "catch_up_hour", now, env.resource_policy.catch_up_packs_per_hour)
        throttle = getattr(env.preservation_root, "gate", None)
        throttle = None if throttle is None else R.maintenance_throttle(throttle.policy, now, throttle.env)
        if throttle is not None:                       # CPD-0051: slow but usable -- one small step per catch-up
            budget = min(budget, throttle["packs_per_step"])
            info["throttle"] = throttle["mode"]
        for identifier in sorted(set(backlog) | set(inline_foreign), key=lambda p: (p.rsplit("-", 2)[-2], p.rsplit("-", 2)[-1], p))[:budget]:
            if until is not None and env.clock() >= until:
                info["stopped_because"] = "the time until the next cycle is spent"
                break
            preserved = canary_driver._preserve(env.workspace, [identifier], env.preservation_root, env.spool_root, env.spool_policy, env.clock)
            canary_driver._derive(env.workspace, env.registry, env.preservation_root, preserved, extraction.BASELINE, env.clock)
            info["attempted"] += 1
            _spend(state, "catch_up_hour", 1)
            if preserved[identifier]["state"] != preservation.STATE_PRESERVED:
                info["stopped_because"] = preserved[identifier].get("reason")
                break
            waiting.discard(identifier)
            env.foreign_pending.discard(identifier)
            info["preserved"] += 1
        info["budget_left_this_hour"] = max(0, budget - info["attempted"])
    info["seconds"] = round((env.clock() - began).total_seconds(), 1)        # what this step took, warm-up included: nothing is hidden in a cycle
    if attempt:                       # the start of a /6 cycle only counts: the state keeps what the last tail did
        state["catch_up"] = info
    return waiting


# --- /6: hand over to the worker, apply its receipts ---------------------------------------------------------------------


def _worker_is_alive(env: Environment) -> bool:
    return env.worker_alive() if env.worker_alive is not None else preservation_worker.worker_alive(env.workspace)


def _seal_open(env: Environment, outlet_ids: Sequence[str]) -> dict[str, Any]:
    """/6: seal the open packs of these outlets and hand them over. Local; nothing is transferred, whatever the gate says."""
    wanted = set(outlet_ids)
    identifiers = sorted(path.name[: -len(".warc.gz.open")] for path in env.workspace.packs.glob("*.warc.gz.open") if path.stat().st_size)
    kept = []
    for identifier in identifiers:
        try:
            if pack.pack_outlet(identifier) in wanted:
                kept.append(identifier)
        except pack.PackError:          # third review #4: an open file that is no pack id is nobody's to seal; the finalizer counts it as left open (fail-closed)
            continue
    identifiers = kept
    return preservation_worker.seal_for_worker(env.workspace, identifiers, now=env.clock(), ledger=_live_ledger(env)) if identifiers else {}


def pause(env: Environment, seconds: float) -> None:
    """Wait ``seconds``. In /6 a wait of at least ``IDLE_WORK_MIN_SECONDS`` first does the controller's local preservation work (apply the
    receipts that stand, derive them) until ``IDLE_WORK_MARGIN_SECONDS`` before it ends, then waits out the rest: the next request is not
    later than without the work (one pack at most is begun inside the margin), and the receipts are applied while the controller would
    only have slept. In every other controller ``idle_work`` is ``None`` and this is ``env.sleep``."""
    if env.idle_work is not None and seconds >= IDLE_WORK_MIN_SECONDS:
        end = env.clock() + timedelta(seconds=seconds)
        env.idle_work(end - timedelta(seconds=IDLE_WORK_MARGIN_SECONDS))
        seconds = (end - env.clock()).total_seconds()
    if seconds > 0:
        env.sleep(seconds)


def _make_idle_work(env: Environment, state: dict[str, Any]) -> Callable[[datetime], None]:
    """/6: the work ``pause`` does. It never ends an acquisition for a derivation's sake: an I/O trouble of a pack is on record (``derive_errors``,
    the pack in ``derive_backlog``) and tried again; what is wrong with the ledger itself is not swallowed (it raises, as at the start of a cycle)."""
    def work(until: datetime) -> None:
        began = env.clock()
        if until <= began:
            return
        got = _apply_and_derive(env, state, until=until)
        idle = state.setdefault("idle_work", {"calls": 0, "applied": 0, "derived_late": 0, "seconds": 0.0})
        if got["applied"] or got["derived_late"] or got["rejected"] or got["already"]:
            idle["calls"] += 1
            idle["applied"] += len(got["applied"])
            idle["derived_late"] += len(got["derived_late"])
            idle["seconds"] = round(idle["seconds"] + (env.clock() - began).total_seconds(), 1)
    return work


def _live_ledger(env: Environment) -> Any:
    """/6: the writer's one ledger, read in full once per process and extended by what is appended since (``core_pipeline.LedgerCache``)."""
    if env.ledger_cache is None:
        env.ledger_cache = core_pipeline.LedgerCache(env.workspace)
    return env.ledger_cache.get()


def _derive_applied(env: Environment, state: dict[str, Any], preserved: Mapping[str, Any], *, session: canary_driver.DerivationSession | None = None,
                    stop: Callable[[], bool] | None = None) -> list[str]:
    """Derive what a receipt made ``RAW_PRESERVED`` (identity, extraction, labels: the unchanged stage E, from the verified local
    copy). A derivation the share's gate or an I/O failure refuses is not lost: the pack goes on the state's ``derive_backlog`` and is
    tried again at the next pass; the finalization waits for the backlog to be empty. Returns the packs not derived.

    ``session``: what one pass reads once for all its packs (the ledger, the identity and label tables, the target's manifest cache).
    ``stop``: the pass's time budget, asked before each pack; a pack not reached is not lost either: it is returned with the others."""
    failed: list[str] = []
    for identifier, result in preserved.items():
        if stop is not None and stop():
            failed.append(identifier)                             # not reached: the next pass derives it (the state's ``derive_backlog``)
            continue
        try:
            canary_driver._derive(env.workspace, env.registry, env.read_root or env.preservation_root, {identifier: result}, extraction.BASELINE, env.clock,
                                  session=session)
        except (preservation.PreservationError, core_pipeline.NotPreserved, pack.PackError, StorageRefusal, OSError, ValueError, KeyError) as error:
            # a storage refusal (the share's gate) is the same as an I/O failure: tried again at the next pass, never a reason to end the controller
            failed.append(identifier)
            if session is not None:
                session.reset_after_failure()                     # what the failed call left in the held tables is not trusted: read again
            state.setdefault("derive_errors", []).append({"at": format_instant(env.clock()), "pack_id": identifier, "error": f"{type(error).__name__}: {str(error)[:200]}"})
            del state["derive_errors"][:-20]
    return failed


def _apply_and_derive(env: Environment, state: dict[str, Any], *, until: datetime | None = None, max_seconds: float | None = None) -> dict[str, Any]:
    """/6: apply the worker's receipts (ledger, no contact with the share) and derive them, oldest first, in chunks, until nothing is
    waiting, ``until`` has come, or ``max_seconds`` are spent. First the derivations an earlier pass could not do."""
    began = env.clock()

    def stop() -> bool:
        return (until is not None and env.clock() >= until) or (max_seconds is not None and (env.clock() - began).total_seconds() >= max_seconds)

    out: dict[str, Any] = {"applied": [], "rejected": {}, "already": [], "derive_failed": []}
    backlog = [p for p in state.get("derive_backlog") or []]
    out["derived_late"] = []
    if stop() or not (backlog or preservation_worker._names(preservation_worker.worker_directory(env.workspace) / preservation_worker.RECEIPTS)):
        out["seconds"] = round((env.clock() - began).total_seconds(), 1)          # nothing waits: nothing is read (no replay, no table)
        return out
    # One pass reads the ledger, the identity and label tables and the target's manifest cache once, and every pack of it uses them
    # (CPD-0065 throughput: per pack they were read again each time, 5 to 9 s a pack on 412,000 ledger records).
    ledger = _live_ledger(env)
    session = canary_driver.DerivationSession(env.workspace, ledger=ledger)
    if backlog and not stop():
        failed = _derive_applied(env, state, {p: {"state": preservation.STATE_PRESERVED} for p in backlog}, session=session, stop=stop)
        state["derive_backlog"] = sorted(failed)
        out["derived_late"] = [p for p in backlog if p not in failed]      # M1: a unit may have waited for exactly these packs
    while not stop():
        got = preservation_worker.apply_receipts(env.workspace, now=env.clock(), limit=APPLY_CHUNK, stop=stop, ledger=ledger)
        out["rejected"].update(got["rejected"])
        out["already"] += got["already"]
        if got["preserved"]:
            failed = _derive_applied(env, state, got["preserved"], session=session, stop=stop)
            out["applied"] += [p for p in got["preserved"] if p not in failed]
            out["derive_failed"] += failed
            state["derive_backlog"] = sorted(set(state.get("derive_backlog") or []) | set(failed))
        if not got["preserved"] and not got["rejected"] and not got["already"]:
            break
    out["seconds"] = round((env.clock() - began).total_seconds(), 1)
    return out


def units_may_be_ready(worker_pass: Mapping[str, Any]) -> bool:
    """M1: a pass can complete a unit when it applied a receipt **or** derived a pack whose derivation had failed before (a unit waits for
    exactly such a pack); the idle tail publishes then, not only at the next cycle."""
    return bool(worker_pass.get("applied") or worker_pass.get("derived_late"))


def _worker_pass(env: Environment, state: dict[str, Any], outlet_ids: Sequence[str], *, until: datetime | None = None,
                 max_seconds: float | None = None, inline_if_dead: bool = False) -> set[str]:
    """/6: one pass of the controller's part of preservation; returns the packs still pending (of these outlets).

    Seal the open packs and hand them over; read which packs are pending and make the inbox say so; apply the receipts that stand
    (bounded by ``until``/``max_seconds``). Nothing here contacts the share. **Only when no worker is alive** and ``inline_if_dead``
    (the idle tail, a hold by the pending bounds, the drain) the backlog is preserved inline as in /5, bounded by ``until`` and the
    hourly budget: a missing worker costs time, never a request, and never a stall."""
    began = env.clock()
    wanted = set(outlet_ids)
    _seal_open(env, outlet_ids)
    every = canary_driver.pending_pack_ids(env.workspace, ledger=_live_ledger(env))
    handed = preservation_worker.reconcile(env.workspace, every, now=env.clock(), outlets=wanted)
    applied = _apply_and_derive(env, state, until=until, max_seconds=max_seconds)
    if applied["applied"] or applied["rejected"] or applied["already"]:
        pending_now = set(canary_driver.pending_pack_ids(env.workspace, ledger=_live_ledger(env)))
    else:
        pending_now = set(every) - set(applied["applied"])
    waiting = {p for p in pending_now if pack.pack_outlet(p) in wanted}
    # CPD-0068 (review #1, second review #1): other outlets' pending packs are counted by the bounds only when they are handed over (the worker has
    # an inbox entry: it preserves them whatever the outlet; none is handed over *here*, ``reconcile`` takes only this intake's outlets); the rest is
    # reported as unmanaged and counted by nothing
    handed_foreign = _note_foreign(env, pending_now - waiting)
    alive = _worker_is_alive(env)
    route, inline = "worker" if alive else "no_worker", None
    if (waiting or handed_foreign) and not alive and inline_if_dead and env.resource_policy is not None:
        # nobody is preserving: the backlog is, in the time that is left, by the first /6's rule (oldest first, hourly budget, one pack at most past ``until``)
        sub: dict[str, Any] = {}
        waiting = _catch_up(env, sub, outlet_ids, env.clock(), until=until)
        inline, route = sub.get("catch_up"), "inline"
    summary = {"at": format_instant(env.clock()), "route": route, "worker_alive": alive, "backlog": len(waiting), "handed_over": len(handed["handed_over"]),
               "settled": len(handed["settled"]), "applied": len(applied["applied"]), "already": len(applied["already"]), "rejected": applied["rejected"],
               "derived_late": len(applied["derived_late"]), "derive_backlog": len(state.get("derive_backlog") or []), "seconds": round((env.clock() - began).total_seconds(), 1), "inline": inline}
    state["worker_pass"] = summary
    state["catch_up"] = {"backlog": len(waiting), "attempted": (inline or {}).get("attempted", 0), "preserved": (inline or {}).get("preserved", 0) + len(applied["applied"]),
                         "held_because": None, "at": summary["at"], "route": route, "seconds": summary["seconds"]}
    return waiting


def _pending_text(waiting: set[str]) -> str:
    """What the state file says about preservation: ``nothing pending``, or the pending packs (named up to ten)."""
    if not waiting:
        return "nothing pending"
    names = sorted(waiting)
    return f"pending: {names}" if len(names) <= 10 else f"pending: {len(names)} packs, the first {names[:10]}"


class _RunRef:
    def __init__(self, run_id: str) -> None:
        self.run_id = run_id


def _stop(state_dir: Path, state: dict[str, Any], status: str, reason: str) -> dict[str, Any]:
    state["status"], state["stopped_because"] = status, reason
    write_state(state_dir, state)
    _log(state_dir, f"{status}: {reason}")
    return state


def _finish_open_packs(env: Environment, outlet_ids: Sequence[str], *, sealed_pending: bool = False) -> dict[str, Any]:
    """Seal, preserve and derive every pack of these outlets that is still open: nothing received stays unpreserved.
    ``sealed_pending``: also the sealed packs whose fetches are still pending (the target was away): preserving is repeatable.
    """
    done: dict[str, Any] = {}
    wanted = set(outlet_ids)
    identifiers = {path.name[: -len(".warc.gz.open")] for path in env.workspace.packs.glob("*.warc.gz.open") if path.stat().st_size}
    if sealed_pending:
        identifiers |= set(canary_driver.pending_pack_ids(env.workspace))
    for identifier in sorted(identifiers):
        if pack.pack_outlet(identifier) in wanted:
            preserved = canary_driver._preserve(env.workspace, [identifier], env.preservation_root, env.spool_root, env.spool_policy, env.clock)
            canary_driver._derive(env.workspace, env.registry, env.preservation_root, preserved, extraction.BASELINE, env.clock)
            done[identifier] = preserved[identifier]["state"]
    return done


def drain(plan: Mapping[str, Any], state_dir: Path, environment: Environment) -> int:
    """After the deadline, before the finalization (CPD-0035): one bounded catch-up step of the pending backlog -- the same
    budget per hour and the same gate as in the controller, so the end of an intake after an outage is no burst either.
    Makes no request. Returns how many packs are still pending (0: the finalizer may run)."""
    state_dir, env = Path(state_dir), environment
    with exclusive(state_dir, "intake drain"), ledger_writer(env, "intake drain"):
        state = read_state(state_dir)
        outlet_ids = [o["outlet_id"] for o in plan["outlets"]]
        if plan["controller"] == CONTROLLER_6:
            # /6: apply what the worker finished; with no worker alive the backlog is preserved inline within the hourly budget (as before).
            # A derivation that could not be done yet is as much to wait for as a pack.
            waiting = _worker_pass(env, state, outlet_ids, inline_if_dead=True)
            state["preservation"] = _pending_text(waiting)
            _note_local_copies(env, state, sorted(waiting), env.clock())
            waiting = set(waiting) | set(state.get("derive_backlog") or [])
        else:
            waiting = _catch_up(env, state, outlet_ids, env.clock())
            state["preservation"] = _pending_text(waiting)
            _note_local_copies(env, state, sorted(waiting), env.clock())
        if plan["controller"] in ADAPTIVE_CONTROLLERS and state.get("finalized") is None:
            from . import intake_adaptive

            intake_adaptive.publish_units(env, plan, state, state_dir)
        if not waiting:
            state["spool_release"] = release_preserved_spool(env)
        write_state(state_dir, state)
        return len(waiting)


SPOOL_RELEASE_OBJECTS = 400          # CPD-0068: spool records released per drain step, at most


def release_preserved_spool(env: "Environment", *, limit: int = SPOOL_RELEASE_OBJECTS) -> dict[str, Any] | None:
    """CPD-0068: release the spool copies of packs the ledger no longer holds pending -- those preserved without a worker receipt (the
    inline catch-up of a controller with no worker alive), which the worker's own release (receipt-bound) never takes. Only the ledger's
    writer knows that a pack is ``RAW_PRESERVED``, so it is done here, in the drain, through the existing ``outage_spool.drain``: the
    spool copy is promoted idempotently against the master already there, the master is verified on the share, and only then is the copy
    released. The share's gate decides as for any transfer; a refusal ends the step, the copies stay. ``None`` when local-first is off,
    no spool is configured or nothing waits."""
    if env.resource_policy is None or getattr(env.resource_policy, "local_first", None) is None or env.spool_root is None:
        return None
    try:
        spool = env.spool_root()
    except (StorageRefusal, OSError):
        return None
    # Record names only (``<area>--<object_id>.json``, a legacy ``<object_id>.json``): no record is read before it is known to be wanted
    # (a spool after a multi-day outage holds some 30,000 records; review #8).
    try:
        names = [p.name[: -len(".json")] for p in (spool / "state" / "pending").glob("*.json")] if (spool / "state" / "pending").is_dir() else []
    except OSError as error:
        return {"released": 0, "kept_pending": None, "stopped": f"the spool's pending records cannot be listed: {type(error).__name__}"}
    if not names:
        return None
    object_ids = {name.split("--", 1)[1] if "--" in name else name for name in names}
    pending = set(canary_driver.pending_pack_ids(env.workspace, ledger=_live_ledger(env) if env.ledger_cache is not None else None))
    open_packs = {p.name[: -len(".warc.gz.open")] for p in env.workspace.packs.glob("*.warc.gz.open")}
    preserved = sorted(i for i in object_ids
                       if i not in pending and i not in open_packs and (env.workspace.packs / f"{i}.warc.gz").exists())
    if not preserved:
        return {"released": 0, "kept_pending": len(names), "stopped": None}
    wanted = [(area, identifier) for identifier in preserved for area in local_first.AREAS]
    records = names
    try:
        root = env.preservation_root()
        # a foreign record, broken JSON, a record without its fields (review #5) is caught below and reported, never raised -- a drain that
        # raised on every tick would stop the finalization for good; the operator reads it in ``spool_release`` of the state
        results = outage_spool.drain(spool, preservation_root=lambda: root, now=env.clock(), limit=limit, names=wanted,
                                     content_index=core_pipeline.content_index(env.workspace, root))
    except (StorageRefusal, preservation.PreservationError, ValueError, KeyError, OSError, AttributeError, TypeError) as error:
        return {"released": 0, "kept_pending": len(records), "stopped": f"{type(error).__name__}"}
    released = sum(1 for r in results if r.action == outage_spool.DRAIN_PRESERVED)
    stopped = next((f"{r.action}: {r.detail}" for r in results if r.action != outage_spool.DRAIN_PRESERVED), None)
    report: dict[str, Any] = {"released": released, "kept_pending": len(records) - released, "stopped": stopped}
    bad = [{"object_id": r.object_id, "detail": r.detail} for r in results if r.action == outage_spool.DRAIN_REFUSED]
    if bad:                      # second review #7: a record that is foreign or broken is refused by itself and named here; the others were released
        report["refused"] = bad[:10]
    return report


# --- the local close-out, and several intakes in one workspace (CPD-0068) ------------------------------------------------------


CLOSE_OUT_APPLY_SECONDS = 600.0        # the receipts a close-out applies and derives in one call, at most (the drain continues)
SERVE_CLOSED_SECONDS = 300.0           # how often a running controller looks after the closed intakes of its workspace


def state_cleanly_disarmed(state: Mapping[str, Any]) -> bool:
    """Whether a state records a clean disarming (``disarmed`` is ``True``, which a start that never began writes, or a dict with ``clean``)."""
    disarmed = state.get("disarmed")
    return disarmed is True or (isinstance(disarmed, dict) and disarmed.get("clean") is True)


def mark_acquisition_ended(state_dir: Path, now: datetime) -> bool:
    """CPD-0068 (review #4): the end of an acquisition that its own controller could not record. A tick that finds the intake ``RUNNING`` past
    its deadline while the ledger-writer lock is held by another intake's process (a finalizer: about two hours) cannot run its controller,
    and the controller is what sets the end. The switch must not stay on for it, so the tick records the end the way ``run`` does at the
    deadline (``FINALIZING``, no ``stopped_because``) -- under the intake's own state lock, only while it is still ``RUNNING`` and the
    deadline has really passed. Needs no ledger. ``True`` when it was marked (or already was not running); ``False`` when it is not due or
    the state is busy."""
    state_dir = Path(state_dir)
    try:
        with exclusive(state_dir, "mark the end of the acquisition"):
            state = read_state(state_dir)
            if state["status"] != RUNNING:
                return True
            if now < datetime.fromisoformat(state["deadline_at_utc"].replace("Z", "+00:00")):
                return False
            state["status"] = FINALIZING
            write_state(state_dir, state)
            _log(state_dir, f"no further request: the deadline is {state['deadline_at_utc']} (recorded by the tick: the ledger writer was another intake's)")
            return True
    except WorkspaceBusy:
        return False


def close_out(plan: Mapping[str, Any], state_dir: Path, environment: Environment) -> dict[str, Any]:
    """CPD-0068 (review #2, #3): the **local close-out** of an intake whose acquisition has ended -- what its end needs and what does not need
    the share, done at the first tick after the controller ended, so that neither the share's absence nor another intake delays it. Under the
    intake's state lock and the ledger-writer lock; no contact with the share, no request.

    The first call (``state["closed_out"]`` is not yet there): ``/6`` -- the intake's open packs are sealed and handed over to the worker
    (:func:`_seal_open`) and the receipts that stand are applied (:func:`_apply_and_derive`, bounded; no inline catch-up); every controller --
    the intake's unfinished runs are closed ``FAILED`` with the finalizer's own text; then ``closed_out = {"at", "runs_closed", "packs_sealed"}`` is
    recorded. This is what a later intake needs of this one (:func:`other_intakes_block_finalization`, ``other_intake_running``): nothing of it
    open, no run unfinished, so that the recovery diagnosis of either finalizer is not made RESUMABLE by the other.

    **Only a** ``/6`` **intake is ever closed out** (second review #5): the seal of its open packs is what makes it safe for another intake's
    diagnosis, and only ``/6`` has the local seal (:func:`_seal_open`); a ``/5`` (or older) controller's open packs are sealed *and preserved* by its
    own finalizer, which needs the share. For such an intake this call records nothing (it returns at once with ``first`` false): it blocks a next
    start and another finalization as before, and its units are published by its drain and finalizer.

    A failure in the first part (seal, apply, close the runs) is **caught** (second review #4): ``state["close_out_error"] = {"at", "error"}``
    (shown by :func:`status_line` and :func:`lifecycle`) and ``closed_out`` is not recorded, so the intake keeps blocking the next start and the
    other finalizations (fail-closed) and the next tick tries the close-out again; the tick goes on to the drain and the finalization, which
    record their own failure as before. The result carries ``error``.

    **Every** later call, ``/6`` adaptive: the units are published -- the regular ones whose answers are ``RAW_PRESERVED``, and, under
    ``local_first.process_local_units``, the local ones of runs whose packs have a verified second copy (``intake_adaptive.publish_units``). An
    intake whose end fell into an outage thus delivers its last runs without the share, and later calls pick up what became possible meanwhile
    (a pack the worker has spooled since). The publication replays the ledger and rebuilds the discovery tables while the ledger-writer lock is
    held, so after the first one it runs **at most every** :data:`SERVE_CLOSED_SECONDS` (``closed_out["published_at"]``) -- or sooner when the
    worker's directory or the spool changed for this intake's packs since (``closed_out["publish_signal"]``: receipts waiting, applied entries,
    spool records of the intake's outlets; three directory listings), so a multi-day outage does not replay the ledger every five minutes. A
    failure there is recorded (``closed_out.publish_error``) and never undoes the close-out. Returns what this call did."""
    state_dir, env = Path(state_dir), environment
    with exclusive(state_dir, "intake close-out"), ledger_writer(env, "intake close-out"):
        state = read_state(state_dir)
        if state["status"] == RUNNING:
            raise IntakeStopped("the intake is running: its acquisition has not ended")
        out: dict[str, Any] = {"first": state.get("closed_out") is None, "runs_closed": 0, "packs_sealed": 0, "published": []}
        if state.get("finalized") is not None or plan["controller"] != CONTROLLER_6:
            return {**out, "first": False}
        if out["first"]:
            try:
                own_outlets = [o["outlet_id"] for o in plan["outlets"]]
                out["packs_sealed"] = len(_seal_open(env, own_outlets))
                if getattr(env.resource_policy, "local_first", None) is not None:
                    # third review #1: a sealed, PRESERVATION_PENDING pack of this intake without an inbox entry (a crash between the ledger transition
                    # and the hand-over) is handed over here -- local only; and the close-out stands only when none is left without one, or it would
                    # escape every bound as somebody else's "unmanaged" pack
                    every = canary_driver.pending_pack_ids(env.workspace, ledger=_live_ledger(env))
                    preservation_worker.reconcile(env.workspace, every, now=env.clock(), outlets=own_outlets)
                    handed = handed_over_packs(env.workspace)
                    unhanded = sorted(p for p in every if pack.pack_outlet(p) in set(own_outlets) and preservation._object_id(p) not in handed)
                    if unhanded:
                        raise IntakeStopped(f"{len(unhanded)} pending packs of this intake have no inbox entry yet: {unhanded[:5]}")
                _apply_and_derive(env, state, max_seconds=CLOSE_OUT_APPLY_SECONDS)
                for run_id in acquisition.unfinished_runs(env.workspace.root):
                    if run_id in state["run_ids"]:
                        acquisition.close_run(env.workspace.root, _RunRef(run_id), finished_at=env.clock(), status="FAILED", counts={}, pack_ids=[],
                                              errors=["closed by the finalizer: the cycle was cut short by the deadline, a stop or the end of its process"])
                        out["runs_closed"] += 1
            except Exception as error:  # noqa: BLE001 - recorded, fail-closed (no closed_out), tried again; the tick goes on to the drain and the finalizer
                text = f"{type(error).__name__}: {str(error)[:300]}"
                state["close_out_error"] = {"at": format_instant(env.clock()), "error": text}
                write_state(state_dir, state)
                _log(state_dir, f"the local close-out failed: {text}")
                return {**out, "error": text}
            state.pop("close_out_error", None)
            state["closed_out"] = {"at": format_instant(env.clock()), "runs_closed": out["runs_closed"], "packs_sealed": out["packs_sealed"], "reconciled": False}
            write_state(state_dir, state)
            _log(state_dir, f"closed out locally: {out['runs_closed']} runs closed, {out['packs_sealed']} open packs sealed and handed over")
        if plan["controller"] in ADAPTIVE_CONTROLLERS:
            from . import intake_adaptive

            held, signal, now = state["closed_out"], _publish_signal(env, plan), env.clock()
            if not out["first"] and held.get("reconciled") and not _publish_due(held, signal, now):
                out["publish_skipped"] = True
                return out
            try:
                if not held.get("reconciled"):          # third review #6: until it has succeeded once, every call tries again
                    intake_adaptive.reconcile_units(env, plan, state, only=_scoped_packs(env, plan, state))
                    state["closed_out"]["reconciled"] = True
                out["published"] = intake_adaptive.publish_units(env, plan, state, state_dir)
            except Exception as error:  # noqa: BLE001 - the close-out stands; the next tick (and the drain, and the finalizer) publish again
                state["closed_out"]["publish_error"] = f"{type(error).__name__}: {str(error)[:300]}"
            else:
                state["closed_out"].pop("publish_error", None)
            state["closed_out"]["published_at"], state["closed_out"]["publish_signal"] = format_instant(now), signal
            if out["published"]:
                _log(state_dir, f"unit published at close-out: {', '.join(out['published'])}")
            write_state(state_dir, state)
        return out


def _count_entries(directory: Path) -> int:
    if not directory.is_dir():
        return 0
    with os.scandir(directory) as entries:
        return sum(1 for e in entries if e.name.endswith(".json"))


def _publish_signal(env: Environment, plan: Mapping[str, Any]) -> dict[str, int]:
    """The cheap fact that decides whether a close-out's publication can have something new (second review #3): how many receipts wait in the
    worker's directory, how many entries it has applied, and how many spool records name a pack of this intake's outlets -- directory listings, no
    ledger, no record read. A receipt applied by the worker's pass, a pack the worker spooled, a copy released: each changes a number."""
    directory = preservation_worker.worker_directory(env.workspace)
    signal = {"receipts": _count_entries(directory / preservation_worker.RECEIPTS), "applied": _count_entries(directory / preservation_worker.APPLIED), "spooled": 0}
    spool = _spool_of(env)
    if spool is not None:
        outlets = {o["outlet_id"] for o in plan["outlets"]}
        try:
            for identifier in preservation_worker._spooled_object_ids(spool):
                try:
                    signal["spooled"] += pack.pack_outlet(identifier) in outlets
                except pack.PackError:
                    continue
        except OSError:
            signal["spooled"] = -1
    return signal


def _publish_due(held: Mapping[str, Any], signal: Mapping[str, int], now: datetime) -> bool:
    """Whether a close-out's publication runs now: never done, the facts of :func:`_publish_signal` changed, or :data:`SERVE_CLOSED_SECONDS` passed."""
    at = held.get("published_at")
    if at is None or held.get("publish_signal") != dict(signal):
        return True
    try:
        return (now - datetime.fromisoformat(at.replace("Z", "+00:00"))).total_seconds() >= SERVE_CLOSED_SECONDS
    except ValueError:
        return True


def other_intakes_block_finalization(runtime: Path, own_intake_id: str) -> str | None:
    """CPD-0068 (review #2): why this intake's finalization must wait for another intake of the workspace, or ``None``. The finalizer's recovery
    diagnosis reads the whole workspace: a running intake's open packs and planned fetches, or the unfinished runs of an intake that has not closed
    out, make it RESUMABLE and the verification FAIL for good. Every other intake that is not finalized must be neither ``RUNNING`` nor
    without its ``closed_out``."""
    for path in sorted((Path(runtime) / "intake").glob("*/state.json")):
        name = path.parent.name
        if name == own_intake_id:
            continue
        try:
            other = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return f"{name}: its state cannot be read"
        if other.get("finalized") is not None:
            continue
        if other.get("status") == RUNNING:
            return f"{name} is RUNNING: its open packs and unfinished runs would fail the recovery diagnosis of this finalization"
        if other.get("closed_out") is None:
            failed = (other.get("close_out_error") or {}).get("error")
            return (f"{name} has not closed out locally yet (its open packs and runs would fail the recovery diagnosis of this finalization)"
                    + (f"; its close-out failed: {failed}" if failed else ""))
    return None


def overtaken_finalization(runtime: Path) -> tuple[str, str] | None:
    """CPD-0068: ``(waiting intake, the later intake)`` when an ended intake still waits for its finalization although **another intake was started
    after it ended** -- it has been overtaken once -- or ``None``. A finalization waits while another intake runs, so back-to-back acquisitions
    could postpone it for ever: the operator tool therefore lets one later intake overtake it and no second one, as long as it can run at all
    (the caller asks that: the share reachable, no transfer hold). Read from the state files alone; an unreadable one is not this question's."""
    states: dict[str, Any] = {}
    for path in sorted((Path(runtime) / "intake").glob("*/state.json")):
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(state, dict):
            states[path.parent.name] = state

    def instant(text: Any) -> datetime | None:
        try:
            return datetime.fromisoformat(str(text).replace("Z", "+00:00"))
        except ValueError:
            return None

    for name, state in states.items():
        if state.get("finalized") is not None or state.get("status") == RUNNING:
            continue
        ended = instant((state.get("acquisition_closed") or state.get("closed_out") or {}).get("at"))
        if ended is None:
            continue
        for other, later in states.items():
            if other == name or (later.get("finalized") is not None and later["finalized"].get("at") is None):      # a start that never ran
                continue
            started = instant(later.get("started_at_utc"))
            if started is not None and started >= ended:
                return name, other
    return None


def serve_closed_intakes(env: Environment, own_state_dir: Path, loaded: dict[str, Any] | None = None, *, force: bool = False) -> dict[str, dict[str, Any]]:
    """CPD-0068 (review #4): while this controller holds the ledger-writer lock for days, the units of an earlier intake that closed out and
    waits for its finalization would starve (its own tick cannot take the lock). This controller **is** the ledger writer, so it publishes
    them: for every other intake directory whose state is not ``RUNNING``, is ``closed_out``, was disarmed cleanly and is not finalized,
    and that has runs to publish, the intake's state lock is taken **without waiting** (busy: skipped, its own tick has it) and
    ``intake_adaptive.publish_units`` runs for it against this controller's ledger view -- the plan it needs is only the intake id, the
    rest it reads from that intake's state. Throttled to :data:`SERVE_CLOSED_SECONDS`; only under ``local_first``; never raises (a failure is
    logged in this intake's controller log and never stops it). Returns ``{intake_id: {"regular": [run ids], "local": how many local units}}`` for the intakes it published units of."""
    if getattr(env.resource_policy, "local_first", None) is None:
        return {}
    now = env.clock()
    if not force and env.served_at is not None and 0 <= (now - env.served_at).total_seconds() < SERVE_CLOSED_SECONDS:
        return {}
    env.served_at = now
    from . import intake_adaptive

    own = Path(own_state_dir).resolve()
    served: dict[str, dict[str, Any]] = {}

    def due(other: Mapping[str, Any]) -> bool:
        return (other.get("finalized") is None and other.get("status") != RUNNING and other.get("closed_out") is not None and state_cleanly_disarmed(other)
                and bool((other.get("adaptive") or {}).get("unpublished")))

    def mark(other: Mapping[str, Any]) -> str:
        held = other.get("adaptive") or {}
        return json.dumps([held.get("unpublished"), held.get("units_published"), held.get("units_local_published"), held.get("local_unit_retry_at")], sort_keys=True)

    for path in sorted(own.parent.glob("*/state.json")):
        directory = path.parent
        if directory.resolve() == own:
            continue
        try:
            if not due(json.loads(path.read_text(encoding="utf-8"))):
                continue
            with exclusive(directory, "serve a closed intake"):
                other = read_state(directory)
                if not due(other):
                    continue
                before, local_before = mark(other), (other.get("adaptive") or {}).get("units_local_published", 0)
                published = intake_adaptive.publish_units(env, {"intake_id": other["intake_id"]}, other, directory, loaded)
                if published or mark(other) != before:
                    write_state(directory, other)
                local = (other.get("adaptive") or {}).get("units_local_published", 0) - local_before
                if published or local:
                    served[other["intake_id"]] = {"regular": published, "local": local}
                    _log(own_state_dir, f"units of the closed intake {other['intake_id']} published: {len(published)} regular, {local} local")
        except WorkspaceBusy:
            continue
        except Exception as error:  # noqa: BLE001 - another intake's units never stop this controller
            _log(own_state_dir, f"serving the closed intake {directory.name} failed: {type(error).__name__}: {str(error)[:200]}")
    return served


# --- the end ---------------------------------------------------------------------------------------------


def finalize(plan: Mapping[str, Any], state_dir: Path, environment: Environment, *, verify_bodies: bool = True) -> dict[str, Any]:
    """After the deadline (or a stop): preserve what is open, close what is open, verify, and write the receipt.
    Makes no request. Repeatable: a finalization that was interrupted is simply run again.
    """
    state_dir, env = Path(state_dir), environment
    stages = _Stages(env.clock)
    with exclusive(state_dir, "intake finalizer"), ledger_writer(env, "intake finalizer"):
        state = read_state(state_dir)
        if state["status"] == RUNNING and env.clock() < datetime.fromisoformat(state["deadline_at_utc"].replace("Z", "+00:00")):
            raise IntakeStopped("the intake is running and its deadline has not come")
        outcome = state["status"] if state["status"] in (STOPPED, FAILED, BLOCKED) else COMPLETED
        if plan["controller"] == CONTROLLER_6:
            _seal_open(env, [o["outlet_id"] for o in plan["outlets"]])
            _apply_and_derive(env, state)                             # what the worker finished; a pack it has not is a failed check below, never preserved here
        else:
            _finish_open_packs(env, [o["outlet_id"] for o in plan["outlets"]])
        for run_id in acquisition.unfinished_runs(env.workspace.root):
            if run_id in state["run_ids"]:
                acquisition.close_run(env.workspace.root, _RunRef(run_id), finished_at=env.clock(), status="FAILED", counts={}, pack_ids=[],
                                      errors=["closed by the finalizer: the cycle was cut short by the deadline, a stop or the end of its process"])
        checks: list[dict[str, Any]] = []

        def check(name: str, ok: bool, detail: str) -> None:
            checks.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

        runs = set(state["run_ids"])
        with stages("records_and_ledger"):
            ledger = env.workspace.ledger()                       # one replay of the chain for the whole finalization
            states = ledger.states()
            records, scope = _intake_records(env, plan, state, runs, ledger)
        # This intake's own outlets (CPD-0068): with an earlier intake allowed to wait for its finalization while the next one runs, an open pack
        # of an outlet this plan does not have is the other intake's, sealed by its own controller or finalizer -- not a fault of this one.
        own_outlets = {o["outlet_id"] for o in plan["outlets"]}
        def _open_counts(path: Path) -> bool:
            if not path.stat().st_size:
                return False
            if getattr(env.resource_policy, "local_first", None) is None:      # third review #4: the narrowing is local_first's; otherwise workspace-wide
                return True
            try:
                return pack.pack_outlet(path.name[: -len(".warc.gz.open")]) in own_outlets
            except pack.PackError:                                              # an open file that is no pack of anyone's counts as open (fail-closed)
                return True

        open_left = [p.name for p in env.workspace.packs.glob("*.warc.gz.open") if _open_counts(p)]
        check("nothing_left_open", not open_left, f"{len(open_left)} open packs with content")
        expected = {r["fetch_id"] for r in records if states.get(r["fetch_id"]) != "FETCH_FAILED"}
        claimed = {f for f in expected if states.get(f) == "RAW_PRESERVED"}
        check("every_answer_is_raw_preserved", claimed == expected, f"{len(claimed)} RAW_PRESERVED of {len(expected)} answers with a body")
        if plan["controller"] == CONTROLLER_6:
            check("every_applied_pack_is_derived", not state.get("derive_backlog"), f"{len(state.get('derive_backlog') or [])} packs applied from a receipt whose derivation is not done")
        problems, bodies, verified, bodyless = [], 0, set(), []
        # /5: every master of the intake is re-hashed on the root once, by the diagnosis below; the bodies are then read from
        # the workspace's copy, which must hash to the digests the root's manifests record. Earlier controllers read every
        # byte from the root twice (83 minutes for 7,400 bodies in in4-20261208-24h).
        from_copy = plan["controller"] in ADAPTIVE_CONTROLLERS
        if verify_bodies:
            root = env.preservation_root()
            own_packs = sorted(_packs_of(env.workspace, records))
            # The target's identity marker is read from the share each time the manifest cache is resolved: once per pack when
            # ``open_preserved_pack`` resolves it. A finalization is one locked run against one target (contract T1): resolve it once.
            cache = core_pipeline.content_index(env.workspace, root) if from_copy else None
            stages.begin("bodies_read_back")
            for identifier in own_packs:
                try:
                    held = (core_pipeline.open_preserved_pack(root, identifier, workspace=env.workspace, trust_local_copy=True, cache=cache)
                            if from_copy else core_pipeline.open_preserved_pack(root, identifier))
                    for fetch_id, entry in held.entries.items():
                        if entry.body_sha256 is not None:
                            bodies += 1
                            if sha256_bytes(held.body(fetch_id)) != entry.body_sha256:
                                problems.append(f"{fetch_id}: body does not hash")
                            verified.add(fetch_id)
                except (core_pipeline.NotPreserved, preservation.PreservationError, pack.PackError, OSError) as error:
                    # A pack whose answers all failed holds no body and is never promoted to the root (in7-20261218-24h: two packs of
                    # 1.2 KB, one FETCH_FAILED each, made the finalizer say FAIL although every body verified). It has nothing
                    # to read back; the check says so instead of failing for it.
                    if isinstance(error, core_pipeline.NotPreserved) and _holds_no_body(env.workspace, identifier):
                        bodyless.append(identifier)
                        continue
                    problems.append(f"{identifier}: {type(error).__name__}")
            stages.end()
            source = ("from the workspace copies that hash to the root's manifests (the masters are re-hashed on the root by the "
                      "recovery diagnosis)" if from_copy else "from the preservation root")
            check("preservation_readback_and_fixity", not problems and (bodies > 0 or not expected), f"{bodies} bodies read back {source}; {len(bodyless)} packs without a body (only failed answers) are not on the root, as they should be; {problems[:5] or 'all verify'}")
            check("raw_preserved_matches_verified_bytes", claimed <= verified, f"{len(claimed & verified)} of {len(claimed)} RAW_PRESERVED answers have verified preserved bytes")
        # CPD-0033: the masters of this intake's own packs are re-hashed on the root, and the identity tables are checked for
        # self-consistency. A whole-root read (every master, the identity rebuild from every preserved pack) is the
        # operator-ordered audit `scripts/preservation_audit.py`, never part of a regular finalizer -- with a growing corpus
        # on a shared link it is what made a finalizer expensive.
        # CPD-0077: every record table is checked in full; re-hashed are the packs, layer answers and masters that this intake
        # wrote, that are new or changed since they were last verified, or that rows appended since then name. The rest of the
        # stock is the weekly complete check's (`scripts/integrity_check.py`), whose state the receipt names; it is no gate.
        diagnosis_parts: dict[str, float] = {}
        with stages("recovery_diagnosis"):
            diagnosis, closing = integrity.closing_check(
                env.workspace.root, env.preservation_root(), intake_id=plan["intake_id"], own_packs=_packs_of(env.workspace, records),
                own_fetches={r["fetch_id"] for r in records}, now=env.clock(), part_seconds=diagnosis_parts,
                clock=lambda: env.clock().timestamp())    # the clock of stage_seconds, so that the receipt stays repeatable
        _log(state_dir, f"recovery diagnosis, seconds per part: {diagnosis_parts}")
        _log(state_dir, f"closing check: {integrity.describe(closing)}")
        check("recovery_diagnosis", diagnosis["classification"] == recovery.CLEAN,
              f"{diagnosis['classification']}; masters re-hashed on the root (this intake's and those new rows name): "
              f"{diagnosis.get('masters_checked_on_root')}; "
              "identity tables: self-consistency (the rebuild against the root is the separate audit); "
              f"{integrity.describe(closing)}")
        with stages("budget_accounting"):
            used = used_from_evidence(env.workspace, state["run_ids"], env.clock(), records=records)    # the intake's own records, read once above
        budget = IntakeBudget(**plan["budget"])
        if budget.limit_window_seconds:
            within, detail = _windows_respected(budget, records, used["total"])
        else:
            within = (used["total"] <= budget.total_requests and all(v <= budget.item_requests_per_outlet for v in used["items_by_outlet"].values())
                      and all(v <= budget.item_requests_per_origin for v in used["items_by_origin"].values()))
            detail = f"{used['total']} requests of {budget.total_requests}; the most for one outlet {max(used['items_by_outlet'].values(), default=0)} of {budget.item_requests_per_outlet}"
            for scope, limit in (("outlet", budget.transport_requests_per_outlet), ("origin", budget.transport_requests_per_origin)):
                if limit:                                           # /4: the hard transport ceilings
                    most = max(used[f"transport_by_{scope}"].values(), default=0)
                    within = within and most <= limit
                    detail += f"; the most transport calls of one {scope} {most} of {limit}"
        check("budget_respected", within, detail)
        if plan["controller"] in ADAPTIVE_CONTROLLERS:
            from . import intake_adaptive

            with stages("units"):
                intake_adaptive.reconcile_units(env, plan, state, only=_scoped_packs(env, plan, state))
                intake_adaptive.publish_units(env, plan, state, state_dir)
            missing = [r for r in state["run_ids"] if not exchange.unit_path(env.workspace.root, plan["intake_id"], r).exists()]
            check("every_run_is_delivered", not missing, f"{len(state['run_ids']) - len(missing)} of {len(state['run_ids'])} runs "
                  f"published as units; without one: {missing[:5] or 'none'}")
        deadline = datetime.fromisoformat(state["deadline_at_utc"].replace("Z", "+00:00"))
        late = [r["fetch_id"] for r in records if datetime.fromisoformat(r["fetch_started_at"].replace("Z", "+00:00")) >= deadline]
        check("no_request_after_the_deadline", not late, f"{len(late)} requests started at or after {state['deadline_at_utc']}")
        items = [r for r in records if r["fetch_kind"] == acquisition.FETCH_KIND_ITEM and r["outcome"] == acquisition.OUTCOME_FETCHED]
        receipt = {
            "schema": RECEIPT_SCHEMA, "intake_id": plan["intake_id"], "controller": plan["controller"], "outcome": outcome,
            "started_at_utc": state["started_at_utc"], "deadline_at_utc": state["deadline_at_utc"], "finalized_at_utc": format_instant(env.clock()),
            "plan_sha256": state["plan_sha256"], "baseline": state["baseline"], "cycles": state["cycle"], "restarts": state["restarts"], "runs": len(state["run_ids"]),
            "requests": {"total": used["total"], "item": sum(used["items_by_outlet"].values()), "other": used["total"] - sum(used["items_by_outlet"].values())},
            "fetch_records": len(records), "item_pages_2xx": sum(1 for r in items if 200 <= (r["response"]["status"] or 0) < 300),
            "response_classes": dict(sorted(Counter(str((r.get("response") or {}).get("status")) if r["outcome"] == acquisition.OUTCOME_FETCHED else f"failed:{r.get('failure_reason')}" for r in records).items())),
            "outlets_with_item_pages": len({r["outlet_id"] for r in items if 200 <= (r["response"]["status"] or 0) < 300}),
            "errors": len(state["errors"]), "holds_that_arose": state["holds"], "stopped_because": state.get("stopped_because"),
            "verification": {"status": "PASS" if all(c["status"] == "PASS" for c in checks) else "FAIL", "checks": checks,
                             "scope": integrity.CLOSING_VERSION},    # a receipt without it: the whole workspace was re-hashed
            "closing_check": closing,
            "stage_seconds": dict(stages.seconds), "records_scope": scope,
            "recovery_diagnosis_part_seconds": diagnosis_parts}    # beside stage_seconds: a breakdown must not be summed with its total
        if outcome == COMPLETED and receipt["verification"]["status"] != "PASS":
            outcome = receipt["outcome"] = "PARTIAL"
        state["status"], state["finalized"] = outcome if outcome != "PARTIAL" else COMPLETED, {"at": receipt["finalized_at_utc"], "outcome": outcome, "verification": receipt["verification"]["status"]}
        state["requests_total"], state["item_pages_2xx"] = used["total"], receipt["item_pages_2xx"]
        write_bytes_atomic(state_dir / "receipt.json", record_json(receipt))
        write_state(state_dir, state)
        _log(state_dir, f"finalized: {outcome}; verification {receipt['verification']['status']}; {used['total']} requests, {receipt['item_pages_2xx']} item pages")
        return receipt


def _windows_respected(budget: IntakeBudget, records: Sequence[Mapping[str, Any]], total: int) -> tuple[bool, str]:
    """/5: the total of the intake, and for every window of 24 hours the most it holds -- in all, per outlet, per origin."""
    every: list[datetime] = []
    scopes: dict[str, dict[str, list[datetime]]] = {name: {} for name in ("outlet", "origin", "item_outlet", "item_origin")}
    for record in records:
        calls = canary_driver.transport_calls(record)
        final = (record.get("response") or {}).get("final_url")
        origin = _origin(final if isinstance(final, str) and "://" in final else record["request"]["requested_url"])
        times = [datetime.fromisoformat(record["fetch_started_at"].replace("Z", "+00:00"))] * calls
        every += times
        scopes["outlet"].setdefault(record["outlet_id"], []).extend(times)
        scopes["origin"].setdefault(origin, []).extend(times)
        if record["fetch_kind"] == acquisition.FETCH_KIND_ITEM:
            scopes["item_outlet"].setdefault(record["outlet_id"], []).extend(times)
            scopes["item_origin"].setdefault(origin, []).extend(times)
    window = budget.limit_window_seconds
    most = adaptive.rolling_maximum(every, window)
    within = total <= budget.total_requests and most <= budget.requests_per_window
    detail = f"{total} requests of {budget.total_requests} in all; the most in any 24 h {most} of {budget.requests_per_window}"
    for name, label, limit in (("outlet", "transport calls of one outlet", budget.transport_requests_per_outlet),
                               ("origin", "transport calls of one origin", budget.transport_requests_per_origin),
                               ("item_outlet", "item requests of one outlet", budget.item_requests_per_outlet),
                               ("item_origin", "item requests of one origin", budget.item_requests_per_origin)):
        highest = max((adaptive.rolling_maximum(times, window) for times in scopes[name].values()), default=0)
        within = within and highest <= limit
        detail += f"; {label} {highest} of {limit}"
    return within, detail


class _Stages:
    """What each stage of a finalization took (``receipt["stage_seconds"]``): the finalizer of in7-20261218-24h took about three hours and
    nothing recorded where. A context manager per stage, or ``begin``/``end`` for a stage that a loop's ``continue`` makes awkward."""

    def __init__(self, clock: Callable[[], datetime]) -> None:
        self.clock, self.seconds, self._open = clock, {}, None

    def __call__(self, name: str) -> "_Stages":
        self._open = (name, self.clock())
        return self

    def begin(self, name: str) -> None:
        self._open = (name, self.clock())

    def end(self) -> None:
        if self._open is not None:
            name, began = self._open
            self.seconds[name] = round(self.seconds.get(name, 0.0) + (self.clock() - began).total_seconds(), 1)
            self._open = None

    def __enter__(self) -> "_Stages":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.end()


def _scoped_packs(env: Environment, plan: Mapping[str, Any], state: Mapping[str, Any]) -> list[str]:
    """The packs by name that can hold the intake's records: its outlets, the UTC days from its start to its deadline."""
    first, last = state["started_at_utc"][:10].replace("-", ""), state["deadline_at_utc"][:10].replace("-", "")
    return canary_driver.pack_ids_in_scope(env.workspace, [o["outlet_id"] for o in plan["outlets"]], first, last)


def _intake_records(env: Environment, plan: Mapping[str, Any], state: Mapping[str, Any], runs: set[str], ledger: Any) -> tuple[list[dict[str, Any]], str]:
    """The fetch records of the intake's runs, read from the packs that can hold them: the plan's outlets, on the UTC days from the start
    to the deadline (a pack is named for both). The finalizer used to open **every** pack of the workspace three times and filter by run
    afterwards; the workspace holds every earlier intake and canary too.

    The scope is checked against the ledger, which names the run of each fetch it discovered: should it name one fetch the scoped packs
    do not hold, the whole workspace is read instead (``scope`` says which happened). Returns ``(records, scope)``."""
    only = _scoped_packs(env, plan, state)
    first, last = state["started_at_utc"][:10].replace("-", ""), state["deadline_at_utc"][:10].replace("-", "")
    records = [r for r in canary_driver.fetch_records(env.workspace, only) if r["run_id"] in runs]
    found = {r["fetch_id"] for r in records}
    named = {entry.subject for entry in ledger.records() if entry.new_state == "DISCOVERED" and (entry.details or {}).get("run_id") in runs}
    if named - found:
        return [r for r in canary_driver.fetch_records(env.workspace) if r["run_id"] in runs], "whole workspace (the ledger names fetches the scoped packs lack)"
    return records, f"{len(only)} packs by outlet and day {first}..{last}"


def _holds_no_body(workspace: core_pipeline.Workspace, identifier: str) -> bool:
    """True when the sealed pack of the workspace holds answers only without a body (every one failed): nothing to promote."""
    try:
        entries = pack.read_index(workspace.packs, identifier)
    except (pack.PackError, OSError, ValueError, KeyError):
        return False
    return bool(entries) and all(entry.body_sha256 is None for entry in entries)


def _packs_of(workspace: core_pipeline.Workspace, records: Sequence[Mapping[str, Any]]) -> set[str]:
    """The packs that hold these fetch records (by outlet and UTC day of the request)."""
    wanted = {(r["outlet_id"], pack.utc_day_of(r["fetch_started_at"])) for r in records}
    found = set()
    for identifier in canary_driver.pack_ids(workspace):
        if (pack.pack_outlet(identifier), identifier.rsplit("-", 2)[-2]) in wanted:
            found.add(identifier)
    return found


ACQUISITION_OPEN, ACQUISITION_CLOSED = "ACQUISITION_OPEN", "ACQUISITION_CLOSED"
PRESERVATION_COMPLETE, PRESERVATION_PENDING_LOCAL = "PRESERVATION_COMPLETE", "PRESERVATION_PENDING_LOCAL"
FINALIZATION_WAITING, FINALIZED = "FINALIZATION_WAITING", "FINALIZED"


def lifecycle(state: Mapping[str, Any]) -> dict[str, Any]:
    """CPD-0068: the four things an intake's end used to be one word for, told apart -- from the state file alone, no I/O.

    ``acquisition``    ``ACQUISITION_OPEN`` while the controller may ask; ``ACQUISITION_CLOSED`` (with the instant the operator tool recorded it)
                       once the state is anything but ``RUNNING``. The switch is off from then on, whatever the share does.
    ``preservation``   ``PRESERVATION_COMPLETE`` when the controller's last pass left nothing pending (or the finalization verified every
                       answer ``RAW_PRESERVED``); otherwise ``PRESERVATION_PENDING_LOCAL`` with the packs of the last pass that have a second local
                       copy (``dual_copy``) and those that have not (``single_copy``). A pending pack is acquired, never preserved.
    ``finalization``   ``FINALIZED`` (outcome, verification) or ``FINALIZATION_WAITING`` with the reason it waits.
    ``release_eligible`` true only for a finalized intake whose verification is ``PASS``: nothing else is a basis of a release."""
    finalized = state.get("finalized")
    closed = state.get("acquisition_closed")
    running = state.get("status") == RUNNING
    acquisition: dict[str, Any] = {"state": ACQUISITION_OPEN if running else ACQUISITION_CLOSED}
    if not running:
        acquisition["at"] = (closed or {}).get("at")
        if state.get("closed_out"):                       # the local close-out is done: nothing of the intake is open, its units are published without the share
            acquisition["closed_out_at"] = state["closed_out"].get("at")
        elif state.get("close_out_error"):                # the local close-out failed (second review #4): the intake blocks a next start; the operator sees why
            acquisition["close_out_error"] = state["close_out_error"]
    verified = bool(finalized) and finalized.get("verification") == "PASS"
    pending = state.get("preservation", "nothing pending") != "nothing pending" or bool(state.get("derive_backlog"))
    preservation: dict[str, Any] = {"state": PRESERVATION_PENDING_LOCAL if pending and not verified else PRESERVATION_COMPLETE}
    if preservation["state"] == PRESERVATION_PENDING_LOCAL:
        copies = state.get("local_copies") or {}
        preservation.update({"dual_copy": copies.get("dual_copy"), "single_copy": copies.get("single_copy"), "counted_at": copies.get("at"),
                             "risk": state.get("preservation_risk")})
    if finalized:
        finalization: dict[str, Any] = {"state": FINALIZED, "outcome": finalized.get("outcome"), "verification": finalized.get("verification")}
    else:
        finalization = {"state": FINALIZATION_WAITING,
                        "reason": state.get("finalization_waits") or ("the acquisition is still open" if running else "not finalized yet")}
    return {"acquisition": acquisition, "preservation": preservation, "finalization": finalization, "release_eligible": verified,
            "preservation_mode": state.get("preservation_mode")}


def complete_check_line(runtime: Path, now: datetime) -> dict[str, Any]:
    """CPD-0077: the last complete integrity check of the workspace, for an operator's status output. Never a hold."""
    status = integrity.complete_status(runtime, now)
    return {**{name: status.get(name) for name in ("state", "ended_at", "result", "age_days", "unfinished_attempt_since")},
            "attention": integrity.attention(status)}


def status_line(state: Mapping[str, Any], now: datetime) -> dict[str, Any]:
    """What an operator reads off the state file at any time."""
    deadline = datetime.fromisoformat(state["deadline_at_utc"].replace("Z", "+00:00"))
    return {"intake_id": state["intake_id"], "lifecycle": lifecycle(state), "status": state["status"], "started_at_local": state["started_at_local"], "deadline_at_local": state["deadline_at_local"],
            "remaining_seconds": max(0, int((deadline - now).total_seconds())), "cycle": state["cycle"], "outlets_done_in_cycle": len(state["outlets_done_in_cycle"]),
            "requests_total": state["requests_total"], "item_requests": sum(state["items_by_outlet"].values()), "outlets_with_item_requests": len(state["items_by_outlet"]),
            "preservation": state["preservation"], "held_because": state.get("held_because"), "holds": state["holds"], "errors": len(state["errors"]), "restarts": state["restarts"],
            "last_checkpoint_at": state["last_checkpoint_at"], "finalized": state["finalized"],
            "catch_up": state.get("catch_up"), "manifest_cache": state.get("manifest_cache"), "finalization_waits": state.get("finalization_waits"),
            "worker_pass": state.get("worker_pass"), "derive_backlog": len(state.get("derive_backlog") or []),
            **({"close_out_error": state["close_out_error"]} if state.get("close_out_error") else {}),
            **({"foreign_unmanaged_pending": state["foreign_unmanaged_pending"]} if state.get("foreign_unmanaged_pending") else {}),
            **({"scientific_stock": (state["adaptive"]["stock"] or {}).get("status"), "units_published": state["adaptive"]["units_published"],
                "units_waiting": len(state["adaptive"]["unpublished"]),
                "country_ratios": {c: row["ratio"] for c, row in (state["adaptive"]["coverage"] or {}).items()}}
               if state.get("adaptive") else {})}


__all__ = ["IntakeBudget", "IntakeFetcher", "IntakeStopped", "Environment", "build_plan", "validate_plan", "run", "finalize", "initial_state", "read_state",
           "write_state", "status_line", "lifecycle", "pending_refusal", "pending_risk", "classify_pending", "decision_packs", "ledger_writer", "LedgerWriterBusy",
           "close_out", "mark_acquisition_ended", "serve_closed_intakes", "other_intakes_block_finalization", "state_cleanly_disarmed",
           "selector", "novelty", "used_from_evidence", "WorkspaceBusy"]
