"""A plan of intake-controller/5 derived from an earlier plan and from the evaluations of qualification canaries. No request.

    python scripts/derive_intake_plan.py --base config/intake/plans/<base>.json --intake-id <id> --out config/intake/plans/<id>.json \
        --evaluation <evaluate_canary_run output> [--evaluation ...] --add <outlet_id> [--add ...] [--drop <outlet_id> ...] \
        --total-requests N --requests-per-window N [...]

With ``--collection-set`` (CPD-0093) the base plan, the outlets, the rhythm and the budget come from one committed file, and
held outlets and channels are left out instead of failing the plan; the scheduler derives every window this way.

What it keeps: every outlet of the base plan with its channels, allowance and rule version, unless it is dropped. What it adds: the named
outlets, each with the channels of the registry that a qualification evaluation shows parsed (a channel that answered 404, 403 or was never
read is not polled), the poll class of ``intake.channel_class`` from what the evaluation measured, the version of the outlet's candidate rule
and the default allowance. What it changes: the budget (explicit arguments over the base plan's) and the identity. It validates the result
against the registry and the policy in force; the holds are validated again at the start. Nothing here is a measurement of yield.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import candidate_filter, intake, naming, policy as policy_module, quota, registry  # noqa: E402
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


# Measured words per fetched article and per outlet: the priors of the first days of a quota (CPD-0092).
MEASURES = "docs/intake/wave/q1_2027/outlet_measures.csv"


def apply_quota(repository: Path, plan: dict, quarter: str, block: dict | None = None) -> dict:
    """The plan of a quarter with a ceiling carries its quota block, target and ceiling; every derivation path ends here, so a
    plan of such a quarter is never written unthrottled. An explicit ``block`` of a collection set replaces the derived one."""
    if quota.ceiling_for(quarter) is None:
        return {**plan, "quota": block} if block is not None else plan
    measures = repository / MEASURES
    priors = quota.priors_from_measures(csv.DictReader(measures.open(encoding="utf-8", newline=""))) if measures.is_file() else {}
    out = quota.with_quota(plan, quarter, priors)
    if block is not None:
        out["quota"] = block
    return out


COLLECTION_SCHEMA = naming.schema_id("collection-set", 1)
_COLLECTION_KEYS = {"schema", "quarter", "base_plan", "drop", "add", "budget", "poll_seconds", "item_allowances"}
_COLLECTION_OPTIONAL = {"controller", "quota", "note"}


def load_collection(repository: Path, relative: str) -> tuple[dict, str]:
    """A committed collection set and the digest of its bytes."""
    data = (repository / relative).read_bytes()
    collection = json.loads(data.decode("utf-8"))
    if (not isinstance(collection, dict) or collection.get("schema") != COLLECTION_SCHEMA
            or not _COLLECTION_KEYS <= set(collection) <= _COLLECTION_KEYS | _COLLECTION_OPTIONAL):
        raise intake.IntakeStopped(f"a {COLLECTION_SCHEMA} has the fields {sorted(_COLLECTION_KEYS)} and may have {sorted(_COLLECTION_OPTIONAL)}")
    for entry, keys in [(e, {"outlet_id", "reason"}) for e in collection["drop"]] + [(e, {"outlet_id", "evaluations", "admitted_on", "basis"}) for e in collection["add"]]:
        if set(entry) != keys:
            raise intake.IntakeStopped(f"an entry of a collection set is {sorted(keys)}: {entry.get('outlet_id')}")
    if len({e["outlet_id"] for e in collection["add"]}) != len(collection["add"]):
        raise intake.IntakeStopped("a collection set adds an outlet once")
    return collection, sha256_bytes(data)


def derive_from_collection(repository: Path, relative: str, *, intake_id: str, registry_document, policy: dict, rules: dict, holds: dict,
                           as_of: date, overrides: dict | None = None, allowed: list[str] | None = None) -> dict:
    """The plan of one window from a committed collection set (CPD-0093). What is held, disabled or (``allowed``) not released
    is **left out** and named, instead of failing the plan; nothing is ever added for that reason. ``overrides`` wins over the
    set's budget. For a quarter with a ceiling the plan gets the quota block (:func:`apply_quota`)."""
    collection, digest = load_collection(repository, relative)
    base_path = collection["base_plan"]
    base_bytes = (repository / base_path).read_bytes()
    base = json.loads(base_bytes.decode("utf-8"))
    evaluations = [json.loads((repository / name).read_text(encoding="utf-8"))
                   for name in sorted({name for entry in collection["add"] for name in entry["evaluations"]})]
    evaluations.sort(key=lambda evaluation: evaluation["run_id"])                   # the latest reading of a channel wins
    plan = derive(base, base_path=base_path, intake_id=intake_id, evaluations=evaluations, add=[e["outlet_id"] for e in collection["add"]],
                  drop=[e["outlet_id"] for e in collection["drop"]], overrides={**collection["budget"], **(overrides or {})},
                  registry_document=registry_document, policy=policy, rules=rules,
                  registry_sha256=sha256_bytes((repository / "config" / "outlet_registry.json").read_bytes()),
                  base_sha256=sha256_bytes(base_bytes), controller=collection.get("controller"), as_of=as_of)

    held_outlets: dict[str, str] = {}
    held_channels: dict[str, str] = {}
    unreleased, kept = [], []
    for outlet in plan["outlets"]:
        outlet_id = outlet["outlet_id"]
        if allowed is not None and outlet_id not in allowed:
            unreleased.append(outlet_id)
            continue
        origin_held = [o for o in registry_document.resolve(outlet_id)["web_origins"] if o in holds]
        if origin_held:
            held_outlets[outlet_id] = f"its origin {origin_held[0]} is held ({holds[origin_held[0]]})"
            continue
        channels = []
        for channel in outlet["channels"]:
            key = next((k for k in (channel["url"], intake._origin(channel["url"])) if k in holds), None)
            if channel["channel_id"] in policy["disabled_channels"]:
                held_channels[channel["channel_id"]] = "disabled by the policy"
            elif key is not None:
                held_channels[channel["channel_id"]] = f"held ({holds[key]})"
            else:
                channels.append(channel)
        if not channels:
            held_outlets[outlet_id] = "every channel is held or disabled"
            continue
        outlet["channels"] = channels
        kept.append(outlet)

    present_channels = {c["channel_id"] for o in kept for c in o["channels"]}
    present = {o["outlet_id"] for o in kept}
    poll_seconds = {k: v for k, v in collection["poll_seconds"].items() if k in present_channels}
    allowances = {k: v for k, v in collection["item_allowances"].items() if k in present}
    apply_rhythm(kept, poll_seconds, allowances)

    derived = plan["derived_from"]
    derived["outlets_added"] = {o["outlet_id"]: [c["channel_id"] for c in o["channels"]] for o in kept if o["outlet_id"] in derived["outlets_added"]}
    derived["collection_set"] = {"path": relative, "sha256": digest}
    for name, value in (("held_outlets", held_outlets), ("held_channels", held_channels), ("not_in_release", sorted(unreleased)),
                        ("poll_seconds_set", dict(sorted(poll_seconds.items()))), ("item_allowances_set", dict(sorted(allowances.items())))):
        if value:
            derived[name] = value
    plan["outlets"] = kept
    plan["left_out"] = dict(sorted({**plan["left_out"], **held_outlets, **{o: "not in the release" for o in unreleased}}.items()))
    plan["totals"] = {"outlets": len(kept), "channels": sum(len(o["channels"]) for o in kept), "countries": sorted({o["country_id"] for o in kept}),
                      "tier_a": sum(o["tier"] == "A" for o in kept), "tier_b": sum(o["tier"] == "B" for o in kept)}
    return apply_quota(repository, plan, collection["quarter"], collection.get("quota"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--base", type=Path, default=None)
    parser.add_argument("--collection-set", type=Path, default=None,
                        help="a committed collection set (CPD-0093) instead of --base/--add/--drop/--evaluation; held outlets and channels are left out")
    parser.add_argument("--holds", type=Path, default=None, help="with --collection-set: a snapshot of derive_access_holds.py")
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
    registry_bytes = (config / "outlet_registry.json").read_bytes()
    registry_document = registry.load_registry(config / "outlet_registry.json")
    loaded_policy = policy_module.load_policy()
    as_of = arguments.as_of or datetime.now(timezone.utc).date()
    overrides = {name: getattr(arguments, name) for name in BUDGET_ARGUMENTS}
    holds: dict[str, str] = {}
    if arguments.collection_set is not None:
        if arguments.base or arguments.add or arguments.drop or arguments.evaluation or arguments.poll_seconds or arguments.item_allowance or arguments.controller:
            parser.error("--collection-set states the base plan, the outlets, the rhythm and the controller itself")
        if arguments.holds is not None:
            snapshot = json.loads(arguments.holds.read_text(encoding="utf-8"))
            holds = {**snapshot["held_origins"], **snapshot["held_urls"]}
        else:
            print("no --holds: no access hold is applied here; a start checks the holds and refuses a held plan", file=sys.stderr)
        relative = arguments.collection_set.resolve().relative_to(arguments.repository.resolve()).as_posix()
        plan = derive_from_collection(arguments.repository, relative, intake_id=arguments.intake_id, registry_document=registry_document, policy=loaded_policy,
                                      rules=candidate_filter.load_rules(), holds=holds, as_of=as_of,
                                      overrides={name: value for name, value in overrides.items() if value is not None})
    else:
        if arguments.base is None or arguments.holds is not None:
            parser.error("give --base (without --holds), or --collection-set")
        base_bytes = arguments.base.read_bytes()
        base = json.loads(base_bytes.decode("utf-8"))
        evaluations = [json.loads(path.read_text(encoding="utf-8")) for path in arguments.evaluation]
        plan = derive(base, base_path=arguments.base.as_posix(), intake_id=arguments.intake_id, evaluations=evaluations, add=arguments.add, drop=arguments.drop,
                      overrides=overrides, registry_document=registry_document, policy=loaded_policy,
                      rules=candidate_filter.load_rules(), registry_sha256=sha256_bytes(registry_bytes), base_sha256=sha256_bytes(base_bytes), controller=arguments.controller,
                      as_of=as_of,
                      poll_seconds=json.loads(arguments.poll_seconds.read_text(encoding="utf-8")) if arguments.poll_seconds else None,
                      item_allowances={name: int(items) for name, items in (entry.split("=", 1) for entry in arguments.item_allowance)})
    if arguments.collection_set is None:
        plan = apply_quota(arguments.repository, plan, quarter_of(as_of).label)
    intake.validate_plan(plan, registry_document, loaded_policy, holds)
    if arguments.out.exists():
        raise SystemExit(f"{arguments.out.name} exists: a plan is written once")
    arguments.out.write_bytes(record_json(plan))
    print(json.dumps({"plan": arguments.out.as_posix(), "plan_sha256": sha256_bytes(record_json(plan)), "totals": plan["totals"],
                      "outlets_added": plan["derived_from"]["outlets_added"], "left_out": plan["left_out"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
