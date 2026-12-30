"""A plan of intake-controller/5 derived from an earlier plan and from the evaluations of qualification canaries. No request.

    python scripts/derive_intake_plan.py --base config/intake/plans/<base>.json --intake-id <id> --out config/intake/plans/<id>.json \
        --evaluation <evaluate_canary_run output> [--evaluation ...] --add <outlet_id> [--add ...] [--drop <outlet_id> ...] \
        --total-requests N --requests-per-window N [...]

What it keeps: every outlet of the base plan with its channels, allowance and rule version, unless it is dropped. What it adds: the named
outlets, each with the channels of the registry that a qualification evaluation shows parsed (a channel that answered 404, 403 or was never
read is not polled), the poll class of ``intake.channel_class`` from what the evaluation measured, the version of the outlet's candidate rule
and the default allowance. What it changes: the budget (explicit arguments over the base plan's) and the identity. It validates the result
against the registry and the policy in force; the holds are validated again at the start. Nothing here is a measurement of yield.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import candidate_filter, intake, policy as policy_module, registry  # noqa: E402
from coprepan.quarter import quarter_of  # noqa: E402
from coprepan.canonical import record_json, sha256_bytes  # noqa: E402

BUDGET_ARGUMENTS = ("duration_seconds", "total_requests", "requests_per_window", "item_requests_per_outlet", "item_requests_per_outlet_hour",
                    "item_requests_per_origin", "transport_requests_per_outlet", "transport_requests_per_origin", "items_per_outlet_cycle",
                    "backlog_items_per_outlet_cycle", "target_body_words_per_country")


# A year, month or day in the path of a channel address: ``/2026/``, ``/archivo/2026/10/03/``, ``/2026/11/page/26/``.
PERIOD = re.compile(r"/(20\d\d)(?:/(0[1-9]|1[0-2])(?:/(0[1-9]|[12]\d|3[01]))?)?(?=/|$)")


def of_a_past_period(url: str, as_of: date) -> bool:
    """Whether a channel address names a period that ended before the quarter of ``as_of`` began: it lists nothing that can
    count in that quarter. An archive of an earlier month of the same quarter stays."""
    found = PERIOD.search(urlsplit(url).path)
    if found is None:
        return False
    year, month, day = (int(part) if part else None for part in found.groups())
    try:
        if day:
            end = date(year, month, day)
        elif month:
            end = date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)
        else:
            end = date(year, 12, 31)
    except ValueError:                                   # /2026/02/31/ names no period: the channel stays
        return False
    return end < quarter_of(as_of).start


def channel_evidence(evaluations: list[dict]) -> dict[str, dict]:
    """channel_id -> what the latest evaluation that read it measured: entries, formats, outcome."""
    seen: dict[str, dict] = {}
    for evaluation in evaluations:
        for outlet in evaluation["outlets"].values():
            for channel_id, channel in outlet["channels"].items():
                inputs = channel.get("inputs") or []
                parsed = [i for i in inputs if i.get("outcome") == "PARSED"]
                seen[channel_id] = {"parsed": bool(parsed), "entries": max((i["entries"] for i in parsed), default=0),
                                    "formats": sorted({i["format"] for i in parsed if i.get("format")}), "run_id": evaluation["run_id"]}
    return seen


def crawl_delays(evaluations: list[dict]) -> dict[str, int | None]:
    delays: dict[str, int | None] = {}
    for evaluation in evaluations:
        for outlet_id, outlet in evaluation["outlets"].items():
            delays[outlet_id] = outlet.get("robots_crawl_delay_seconds")
    return delays


def outlet_entry(registered: dict, evidence: dict[str, dict], policy: dict, budget: intake.IntakeBudget, rules: dict, delays: dict,
                 as_of: date | None = None) -> dict | None:
    outlet_id = registered["outlet_id"]
    channels = []
    for channel in registered["channels"]:
        shown = evidence.get(channel["channel_id"])
        if not shown or not shown["parsed"] or channel["channel_id"] in policy["disabled_channels"]:
            continue
        if as_of is not None and of_a_past_period(channel["url_history"][-1]["url"], as_of):
            continue
        description = {"channel_id": channel["channel_id"], "kind": channel["kind"], "formats": shown["formats"], "entries_last": shown["entries"]}
        poll_class = intake.channel_class(description)
        channels.append({"channel_id": channel["channel_id"], "entries_last": shown["entries"], "kind": channel["kind"], "poll_class": poll_class,
                         "poll_seconds": intake.POLL_SECONDS[poll_class], "url": channel["url_history"][-1]["url"]})
    if not channels:
        return None
    small = [c for c in channels if c["entries_last"] <= intake.BULK_ENTRIES]
    dropped = [c["channel_id"] for c in channels if c not in small] if small else []
    channels = small or channels
    rule = rules.get(outlet_id)
    return {"allowance": intake.default_allowance(budget), "bulk_channels_not_polled": dropped, "candidate_rule": rule["version"] if rule else None,
            "channels": sorted(channels, key=lambda c: c["channel_id"]), "country_id": outlet_id.split("_", 1)[0], "outlet_id": outlet_id,
            "robots_crawl_delay_seconds_observed": delays.get(outlet_id), "tier": "A", "web_origins": list(registered["web_origins"])}


def apply_rhythm(outlets: list[dict], poll_seconds: dict[str, int], item_allowances: dict[str, int]) -> None:
    """A poll interval per named channel and an item allowance per named outlet. Each name has to be in the plan."""
    channels = {c["channel_id"]: c for o in outlets for c in o["channels"]}
    by_outlet = {o["outlet_id"]: o for o in outlets}
    unknown = sorted(set(poll_seconds) - set(channels)) + sorted(set(item_allowances) - set(by_outlet))
    if unknown:
        raise SystemExit(f"not in the plan: {', '.join(unknown)}")
    for channel_id, seconds in poll_seconds.items():
        if isinstance(seconds, bool) or not isinstance(seconds, int) or seconds < 3600:
            raise SystemExit(f"{channel_id}: a poll interval is a whole number of seconds, at least 3600")
        channels[channel_id]["poll_seconds"] = seconds
    for outlet_id, items in item_allowances.items():
        by_outlet[outlet_id]["allowance"] = {**by_outlet[outlet_id]["allowance"], "item_requests": items}


def derive(base: dict, *, base_path: str, intake_id: str, evaluations: list[dict], add: list[str], drop: list[str], overrides: dict[str, int],
           registry_document, policy: dict, rules: dict, registry_sha256: str, base_sha256: str, controller: str | None = None,
           as_of: date | None = None, poll_seconds: dict[str, int] | None = None, item_allowances: dict[str, int] | None = None) -> dict:
    """``controller``: the plan's controller if it is not the base plan's (CPD-0065: ``intake-controller/6``, the worker architecture). A plan
    written with it needs its own authorisation record, which names the plan by digest."""
    budget_record = {**base["budget"], **{k: v for k, v in overrides.items() if v is not None}}
    budget = intake.IntakeBudget(**budget_record)
    evidence, delays = channel_evidence(evaluations), crawl_delays(evaluations)
    kept = [o for o in base["outlets"] if o["outlet_id"] not in set(drop)]
    for outlet in kept:                                                          # the allowances stay within the (possibly smaller) budget
        outlet["allowance"] = {key: min(value, intake.default_allowance(budget)[key]) for key, value in outlet["allowance"].items()}
    present = {o["outlet_id"] for o in kept}
    added, left_out = [], {}
    excluded = {o["outlet_id"]: registry.collection_exclusion(registry_document.resolve(o["outlet_id"])) for o in kept}
    left_out.update({outlet_id: reason for outlet_id, reason in excluded.items() if reason})
    kept = [o for o in kept if o["outlet_id"] not in left_out]
    past: dict[str, list[str]] = {}                                              # channels of a period before this quarter
    for outlet in kept if as_of is not None else ():
        gone = [c["channel_id"] for c in outlet["channels"] if of_a_past_period(c["url"], as_of)]
        if gone:
            past[outlet["outlet_id"]] = gone
            outlet["channels"] = [c for c in outlet["channels"] if c["channel_id"] not in gone]
            if not outlet["channels"]:
                left_out[outlet["outlet_id"]] = "every channel names a period before this quarter"
    kept = [o for o in kept if o["outlet_id"] not in left_out]
    for outlet_id in add:
        if outlet_id in present:
            raise SystemExit(f"{outlet_id} is in the base plan already")
        reason = registry.collection_exclusion(registry_document.resolve(outlet_id))
        if reason:
            left_out[outlet_id] = reason
            continue
        entry = outlet_entry(registry_document.resolve(outlet_id), evidence, policy, budget, rules, delays, as_of)
        if entry is None:
            left_out[outlet_id] = "no channel that a qualification evaluation shows parsed"
            continue
        added.append(entry)
    outlets = sorted(kept + added, key=lambda o: o["outlet_id"])
    apply_rhythm(outlets, poll_seconds or {}, item_allowances or {})
    return {"schema": intake.PLAN_SCHEMA, "intake_id": intake_id, "controller": controller or base["controller"], "budget": budget.as_record(),
            "poll_seconds_by_class": dict(intake.POLL_SECONDS), "policy_version": policy["policy_version"],
            "derived_from": {"plan": base_path, "plan_file_sha256": base_sha256, "registry_sha256": registry_sha256,
                             "outlets_added": {o["outlet_id"]: [c["channel_id"] for c in o["channels"]] for o in added},
                             "outlets_dropped": sorted(drop), "qualification_runs": sorted({e["run_id"] for e in evaluations}),
                             **({"channels_of_a_past_period": past} if past else {}),
                             **({"poll_seconds_set": dict(sorted(poll_seconds.items()))} if poll_seconds else {}),
                             **({"item_allowances_set": dict(sorted(item_allowances.items()))} if item_allowances else {})},
            "left_out": dict(sorted({**base.get("left_out", {}), **left_out}.items())),
            "totals": {"outlets": len(outlets), "channels": sum(len(o["channels"]) for o in outlets),
                       "countries": sorted({o["country_id"] for o in outlets}),
                       "tier_a": sum(o["tier"] == "A" for o in outlets), "tier_b": sum(o["tier"] == "B" for o in outlets)},
            "outlets": outlets}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--intake-id", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--evaluation", type=Path, action="append", default=[])
    parser.add_argument("--add", action="append", default=[])
    parser.add_argument("--drop", action="append", default=[])
    parser.add_argument("--repository", type=Path, default=REPOSITORY)
    parser.add_argument("--controller", choices=intake.ADAPTIVE_CONTROLLERS, default=None, help="the plan's controller if not the base plan's")
    parser.add_argument("--as-of", type=date.fromisoformat, default=None,
                        help="the day the plan is meant for (default: today, UTC): channels of a period before its quarter are left out")
    for name in BUDGET_ARGUMENTS:
        parser.add_argument("--" + name.replace("_", "-"), type=int, dest=name)
    parser.add_argument("--poll-seconds", type=Path, default=None, help="a JSON file {channel_id: seconds} for channels of the plan")
    parser.add_argument("--item-allowance", action="append", default=[], metavar="OUTLET=N",
                        help="item requests of one outlet per limit window, up to the budget's ceiling")
    arguments = parser.parse_args(argv)
    config = arguments.repository / "config"
    base_bytes = arguments.base.read_bytes()
    base = json.loads(base_bytes.decode("utf-8"))
    registry_bytes = (config / "outlet_registry.json").read_bytes()
    registry_document = registry.load_registry(config / "outlet_registry.json")
    loaded_policy = policy_module.load_policy()
    evaluations = [json.loads(path.read_text(encoding="utf-8")) for path in arguments.evaluation]
    plan = derive(base, base_path=arguments.base.as_posix(), intake_id=arguments.intake_id, evaluations=evaluations, add=arguments.add, drop=arguments.drop,
                  overrides={name: getattr(arguments, name) for name in BUDGET_ARGUMENTS}, registry_document=registry_document, policy=loaded_policy,
                  rules=candidate_filter.load_rules(), registry_sha256=sha256_bytes(registry_bytes), base_sha256=sha256_bytes(base_bytes), controller=arguments.controller,
                  as_of=arguments.as_of or datetime.now(timezone.utc).date(),
                  poll_seconds=json.loads(arguments.poll_seconds.read_text(encoding="utf-8")) if arguments.poll_seconds else None,
                  item_allowances={name: int(items) for name, items in (entry.split("=", 1) for entry in arguments.item_allowance)})
    intake.validate_plan(plan, registry_document, loaded_policy, {})
    if arguments.out.exists():
        raise SystemExit(f"{arguments.out.name} exists: a plan is written once")
    arguments.out.write_bytes(record_json(plan))
    print(json.dumps({"plan": arguments.out.as_posix(), "plan_sha256": sha256_bytes(record_json(plan)), "totals": plan["totals"],
                      "outlets_added": plan["derived_from"]["outlets_added"], "left_out": plan["left_out"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
