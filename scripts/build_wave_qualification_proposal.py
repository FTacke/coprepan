"""Registration proposal and authorisation records of one qualification wave, from the wave plan and the research delivery.

Offline: it reads files of the checkout, makes no request, registers nothing and arms nothing.

    python scripts/build_wave_qualification_proposal.py proposal --prepared-on <date> --out <file>
    python scripts/build_wave_qualification_proposal.py check-holds --proposal <file> --holds <file>
    python scripts/build_wave_qualification_proposal.py authorization --step read --proposal <file> --authorization-id <id>
        --label <wave label> --issued-on <date> --valid-until <date> --holds <file> [--exclude <outlet_id> …] --out <file>
    python scripts/build_wave_qualification_proposal.py authorization --step items --outlet <id> … (the same other arguments)

The mechanism is the one of the first source qualification (2026-12-17): a ``…registration-proposal/v1`` applied by
``scripts/apply_registration_proposal.py``, one authorisation record per canary step run by ``scripts/canary_operator.py``.
Step ``read`` reads the channel documents of outlets that have no allow rule yet (nothing they list is requested); step
``items`` is written after the allow rules have been written from the preserved listing pages.

What is taken from where (nothing is typed per outlet):

- which outlets and which routes: the wave of the qualification programme;
- identity, region, evidence sources: the research delivery (third-party research, joined by ``research_id``);
- ``web_origins``: the https origins on the outlet's own host (``www.`` aside) that the programme or the delivery names,
  the origin of the first usable route first. No variant that is not named there is added;
- channels: routes on an origin of the outlet with an evidenced confidence and a kind that lists articles;
- ``timezone``: the table ``ZONES`` below (IANA ``zone1970.tab``), by the region the delivery states; a region that is
  not in the table stops the build;
- every other registry attribute stays ``unknown``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Mapping, Sequence
from urllib.parse import urlsplit

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import delegation  # noqa: E402
from coprepan.canonical import record_json, sha256_bytes  # noqa: E402

PROGRAMME = "config/source_discovery/portfolio/qualification_program_2026-12-27.2.json"
RESEARCH = "config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json"
PROPOSAL_SCHEMA = "coprepan-registry-registration-proposal/v1"
RECORD_STEM = "q1_mx_ni"
WAVE_NUMBER = 1
HOW = (f"passive third-party research of 2026-12-27 (research file {RESEARCH}, RESEARCH_ONLY / NOT_LIVE_VALIDATED; "
       "no request by this project's crawler)")

# Why an outlet of the wave is not in the proposal at all, or in the proposal but in no authorisation.
LEFT_OUT_OF_THE_PROPOSAL = {
    "MX-R08": "Animal Politico is registered already; the plan asks for a channel replacement and for the identity of the other host "
              "(grupoanimal.mx) first. That identity is established only by third-party research here, so no channel is added; its one "
              "registered channel is the failing http feed, which is not asked again."}
LEFT_OUT_OF_THE_AUTHORIZATION = {
    "mx_el_informador": "the plan sets a terms-of-use review before any request; the repository holds no text of those terms and no "
                        "review of them"}

# research route kind -> registry channel kind. A feed directory is not a channel: it lists feeds, not articles.
CHANNEL_KIND = {"rss": "rss", "section_page": "section_page", "section_listing": "section_page", "homepage_listing": "section_page",
                "paginated_listing": "section_page", "paginated_section": "section_page", "tag_listing": "section_page", "archive": "archive"}
EVIDENCED = ("publisher_indexed", "third_party_evidenced", "search_evidence", "publisher_documented", "publisher_page_observed")

_TAB = "the IANA zone1970.tab comment of the zone names the region: "
_CENTRAL = ("no other Mexican zone of zone1970.tab names this state; America/Mexico_City is the zone of 'Central Mexico'")
# (country, region as the delivery states it for a regional outlet, else None) -> (zone, basis)
ZONES: dict[tuple[str, str | None], tuple[str, str]] = {
    ("ni", None): ("America/Managua", "the one zone of Nicaragua, the country the outlet reports on (where its newsroom sits is not established)"),
    ("ni", "Matagalpa"): ("America/Managua", "the one zone of Nicaragua"),
    ("ni", "Pazifik / Costa Caribe"): ("America/Managua", "the one zone of Nicaragua"),
    ("ni", "León (historisch), national"): ("America/Managua", "the one zone of Nicaragua"),
    ("mx", None): ("America/Mexico_City", "project rule for a national outlet of a country with several zones: the capital's zone "
                                          "(precedent: scripts/build_qualification_proposal.py); the delivery does not establish where the newsroom sits"),
    ("mx", "Yucatán (Mérida)"): ("America/Merida", _TAB + "'Campeche, Yucatán'"),
    ("mx", "Sinaloa"): ("America/Mazatlan", _TAB + "'Baja California Sur, Nayarit (most areas), Sinaloa'"),
    ("mx", "Chihuahua (Ciudad Juárez)"): ("America/Ciudad_Juarez", _TAB + "'Chihuahua (US border - west)', the zone of Ciudad Juárez"),
    ("mx", "Sonora (Hermosillo)"): ("America/Hermosillo", _TAB + "'Sonora'"),
    ("mx", "Coahuila (Saltillo)"): ("America/Monterrey", _TAB + "'Durango; Coahuila, Nuevo León, Tamaulipas (most areas)'"),
    ("mx", "Baja California (Tijuana)"): ("America/Tijuana", _TAB + "'Baja California'"),
    ("mx", "Jalisco (Guadalajara)"): ("America/Mexico_City", _CENTRAL),
    ("mx", "Veracruz"): ("America/Mexico_City", _CENTRAL),
    ("mx", "San Luis Potosí"): ("America/Mexico_City", _CENTRAL),
    ("mx", "Oaxaca"): ("America/Mexico_City", _CENTRAL),
    ("mx", "Guanajuato (León)"): ("America/Mexico_City", _CENTRAL),
    ("mx", "Guerrero"): ("America/Mexico_City", _CENTRAL),
}

ORDER_CLAUSE = ("Anschließend El Observador nachverarbeiten und die bereits autorisierte Quellenqualifikation für Mexiko und "
                "Nicaragua durchführen.")


# The delivery calls the outlet regional and states no one region: the registry keeps scope and region unknown.
NOT_ONE_REGION = ("Pazifik / Costa Caribe", "León (historisch), national")


class Refused(ValueError):
    """The inputs do not support what was asked."""


def read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def host(address: str) -> str:
    name = (urlsplit(address).hostname or "").lower()
    return name[4:] if name.startswith("www.") else name


def origin_of(address: str) -> str:
    parts = urlsplit(address)
    return f"{parts.scheme}://{parts.netloc.lower()}"


def research_records(document: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {record["research_id"]: record for country in document["countries"] for record in country["research_candidates"]}


def time_zone(country: str, record: Mapping[str, Any]) -> tuple[str, str, str | None]:
    """(zone, basis, region or None). The region counts only where the delivery calls the outlet regional."""
    delivery = record.get("delivery") or {}
    region = delivery.get("region") if delivery.get("geographic_scope") == "regional" else None
    if (country, region) not in ZONES:
        raise Refused(f"{record['research_id']}: no stated basis for a time zone of region {region!r} in {country!r}")
    zone, basis = ZONES[(country, region)]
    return zone, basis, None if region in NOT_ONE_REGION else region


def entry_for(planned: Mapping[str, Any], record: Mapping[str, Any]) -> dict[str, Any]:
    identifier = planned.get("existing_outlet_id") or (record.get("delivery") or {}).get("delivery_outlet_id")
    if not identifier:
        raise Refused(f"{planned['research_id']}: neither the programme nor the delivery names an outlet id")
    country, name, own = planned["country_id"], planned["name"], host(planned["origin"])
    usable, skipped = [], []
    for route in planned["routes"]:
        kind = CHANNEL_KIND.get(route["kind"])
        reason = ("its kind lists no articles" if kind is None else "its address is not evidenced" if route["confidence"] not in EVIDENCED
                  else "it lies on another host" if host(route["url"]) != own else "it is not https" if urlsplit(route["url"]).scheme != "https" else None)
        (skipped if reason else usable).append({**route, "channel_kind": kind, "reason": reason})
    if not usable:
        raise Refused(f"{identifier}: no evidenced route on its own host")
    named = [route["url"] for route in usable] + [planned["origin"]] + [source["url"] for source in record.get("sources", [])]
    origins: list[str] = []
    for address in named:
        if urlsplit(address).scheme == "https" and host(address) == own and origin_of(address) not in origins:
            origins.append(origin_of(address))
    zone, basis, region = time_zone(country, record)
    attributes = {"same_outlet_basis": "not_applicable", "timezone": zone}
    if region is not None:
        attributes.update({"scope": "regional", "region": region})
    unknown = [field for field in ("access_model", "city", "medium", "outlet_group", "outlet_type", "region", "scope") if field not in attributes]

    delivered = {route["url"]: route for route in record.get("route_candidates", [])}
    evidence = [{"claim": f"the outlet {name} ({planned['origin']}), country {country}: {record.get('profile') or 'no profile stated'}",
                 "how": HOW, "source": planned["origin"]}]
    evidence += [{"claim": f"named as a source for this outlet: {source.get('what_it_supports') or 'not stated'}", "how": HOW, "source": source["url"]}
                 for source in record.get("sources", [])]
    channels, counters = [], {}
    for route in usable:
        kind = route["channel_kind"]
        counters[kind] = counters.get(kind, 0) + 1
        channel_id = f"{identifier}:ch:{kind}_r{counters[kind]:03d}"
        channels.append({"channel_id": channel_id, "kind": kind, "url": route["url"], "valid_from": "unknown"})
        detail = delivered.get(route["url"], {})
        evidence.append({"claim": f"channel {channel_id} ({route['kind']}) at {route['url']}: {route['confidence']}; "
                                  f"{detail.get('evidence_note') or 'no further note'}; a hypothesis until a canary has read it",
                         "how": HOW, "source": detail.get("evidence_url") or route["url"]})
    evidence.append({"claim": f"time zone {zone}", "how": basis, "source": "IANA Time Zone Database, zone1970.tab"})
    if region is not None:
        evidence.append({"claim": f"regional outlet: {region}", "how": HOW, "source": f"{RESEARCH}, {record['research_id']}"})

    judgements = [
        "identity, imprint and publisher group are not documented against the publisher's own pages by this project (gate G_IDENT is not "
        f"shown); claims of the delivery: {record.get('ownership_note') or 'none'}",
        "every channel is an HTML listing: the first step reads and preserves it and requests nothing it lists (no allow rule exists); "
        "a rule is written afterwards from the preserved pages"]
    for label, text in (("risk recorded in the programme", planned.get("risks")), ("access note of the delivery", record.get("access_note"))):
        if text:
            judgements.append(f"{label}: {text}")
    judgements += [f"route not registered ({route['reason']}): {route['url']}" for route in skipped]
    if identifier in LEFT_OUT_OF_THE_AUTHORIZATION:
        judgements.append(f"in no authorisation record: {LEFT_OUT_OF_THE_AUTHORIZATION[identifier]}")
    if urlsplit(planned["origin"]).path.strip("/"):
        judgements.append(f"shared platform: the outlet is the path {urlsplit(planned['origin']).path} of its origin; the allow rule has to be "
                          "bound to that path, and no other title of the platform is registered on this origin")
    return {"outlet_id": identifier, "country_id": country, "display_name": name, "attributes_set": attributes,
            "attributes_left_unknown": unknown, "web_origins": origins,
            "url_rules": {"version": f"{identifier}-url-rules/v1", "basis": "the generic rules; not derived from this outlet's URLs"},
            "new_channels": channels, "channel_order": [channel["channel_id"] for channel in channels],
            "channels_disabled_for_the_canary": [], "judgements_for_the_reviewer": judgements,
            "portfolio_ref": {"research_id": planned["research_id"], "wave": WAVE_NUMBER, "order": planned["order"], "tier": planned["tier"]},
            "why_in_the_set": planned["tier_reason"], "evidence": evidence}


def build_proposal(repository: Path, prepared_on: str) -> dict[str, Any]:
    config = repository / "config"
    programme, research = read(repository / PROGRAMME), read(repository / RESEARCH)
    registry_document, policy_document = read(config / "outlet_registry.json"), read(config / "acquisition_policy.json")
    wave = next(item for item in programme["qualification_plan"]["waves"] if item["wave"] == WAVE_NUMBER)
    records = research_records(research)
    registered = {outlet["outlet_id"] for outlet in registry_document["outlets"]}
    arriving, left_out = [], []
    for planned in wave["outlets"]:
        if planned["research_id"] in LEFT_OUT_OF_THE_PROPOSAL:
            left_out.append({"research_id": planned["research_id"], "name": planned["name"], "reason": LEFT_OUT_OF_THE_PROPOSAL[planned["research_id"]]})
            continue
        entry = entry_for(planned, records[planned["research_id"]])
        if entry["outlet_id"] in registered:
            raise Refused(f"{entry['outlet_id']}: the registry holds this id already")
        arriving.append(entry)
    return {
        "schema": PROPOSAL_SCHEMA, "gate": "O-11", "record_stem": RECORD_STEM, "prepared_on": prepared_on,
        "status": "PROPOSAL - nothing in it is registered; it becomes a registration only when it is approved and "
                  "scripts/apply_registration_proposal.py is run with --write",
        "purpose": "the not yet registered outlets of source qualification wave 1 (Mexico and Nicaragua, CPD-0080); the registration "
                   "enables a capped, separately authorised qualification and nothing else",
        "selection_rule": "wave 1 of the qualification programme 2026-12-27.2, less the outlet that is registered already; channels only from "
                          "evidenced routes on the outlet's own host that list articles",
        "not_a_claim": "a technical qualification set; not a sample of the press of any country; no address in it has been requested by "
                       "this project; every address, property and owner statement is a claim of third-party research; registration is no "
                       "statement that an outlet is eligible, independent or productive",
        "timezone_basis": "per outlet, in its evidence: the IANA zone of the region the delivery states for a regional outlet, else the "
                          "country's one zone (Nicaragua) or the capital's (Mexico)",
        "inputs": {"registry_sha256_before": sha256_bytes(record_json(registry_document)),
                   "programme": {"file": PROGRAMME, "sha256": sha256_bytes((repository / PROGRAMME).read_bytes())},
                   "research": {"file": RESEARCH, "sha256": sha256_bytes((repository / RESEARCH).read_bytes())}},
        "policy_version_after": policy_document["policy_version"], "candidate_rules": {},
        "candidate_rules_basis": {"all": "none: no article address pattern is evidenced for any listing of this set"},
        "open_for_the_operator": [
            "whether registration may precede the identity check against the publishers' own pages (the first qualification did so and "
            "left the approval to be confirmed)",
            "exile status, institutional control and the other CPD-0080 properties are not assigned by this proposal",
            "El Informador: the terms review that the plan sets before any request"],
        "left_out": left_out, "proposed": [], "new_outlets": arriving}


def held_by(entry: Mapping[str, Any], holds: Mapping[str, Any], scientific: Sequence[str]) -> list[str]:
    """Why an entry may not be asked: a held origin on its host, a held address among its channels, a scientific hold."""
    hosts = {host(origin) for origin in entry["web_origins"]}
    found = [f"held origin {origin}" for origin in holds["held_origins"] if host(origin) in hosts]
    found += [f"held address {channel['url']}" for channel in entry["new_channels"] if channel["url"] in holds["held_urls"]]
    return found + (["scientific source hold"] if entry["outlet_id"] in scientific else [])


def holds_of(repository: Path, proposal: Mapping[str, Any], holds_file: Path) -> dict[str, list[str]]:
    holds = read(holds_file)
    scientific = [hold["outlet_id"] for hold in read(repository / "config" / "monitoring" / "source_holds.json")["holds"]]
    return {entry["outlet_id"]: found for entry in proposal["new_outlets"] if (found := held_by(entry, holds, scientific))}


def build_authorization(repository: Path, proposal_file: Path, *, step: str, authorization_id: str, label: str, issued_on: str,
                        valid_until: str, issued_to: str, holds_file: Path, outlets: Sequence[str] = (),
                        exclude: Sequence[str] = ()) -> dict[str, Any]:
    proposal = read(proposal_file)
    relative = proposal_file.resolve().relative_to(repository.resolve()).as_posix()
    holds_relative = holds_file.resolve().relative_to(repository.resolve()).as_posix()
    every = [entry["outlet_id"] for entry in proposal["new_outlets"]]
    held = holds_of(repository, proposal, holds_file)
    struck = set(exclude) | set(LEFT_OUT_OF_THE_AUTHORIZATION)
    if step == "read":
        if outlets:
            raise Refused("step 'read' takes the outlets of the proposal; name only what is struck (--exclude)")
        chosen = [identifier for identifier in every if identifier not in struck]
    else:
        chosen = list(outlets)
        if not chosen or set(chosen) - set(every) or set(chosen) & struck:
            raise Refused("step 'items' names outlets of the proposal that no rule strikes")
        rules = read(repository / "config" / "candidate_rules.json")["outlets"]
        missing = [identifier for identifier in chosen if not rules.get(identifier, {}).get("allow_path_patterns")]
        if missing:
            raise Refused(f"step 'items' needs a reviewed allow rule for every outlet; none for {missing}")
    stopped = {identifier: held[identifier] for identifier in chosen if identifier in held}
    if stopped:
        raise Refused(f"under a hold, strike with --exclude: {stopped}")
    count = len(chosen)
    if not 1 <= count <= 24:
        raise Refused("a wave is one to 24 outlets")

    # Caps of the plan per outlet: 18 transport requests, 8 article requests, over both steps together.
    reading_other = 6
    items = 0 if step == "read" else min(6, 96 // count)          # the driver's hard ceiling: 100 item requests a canary
    other = reading_other if step == "read" else 12 - items
    ceiling = count * (items + other)
    policy_version = read(repository / "config" / "acquisition_policy.json")["policy_version"]
    registration = {"proposal": relative, "proposal_sha256": sha256_bytes(proposal_file.read_bytes()), "only": sorted(chosen)} if step == "read" else None

    if step == "read":
        actions = [f"apply the registration proposal {relative} for exactly the {count} outlets of the wave (--only) by "
                   "scripts/apply_registration_proposal.py, test, commit and push (before the canary; the record names its digest)",
                   "make the requests the canary driver makes for the wave's outlets within its limits: robots files and at most two "
                   "registered channel documents per outlet, at most 6 transport requests per outlet; no item page"]
        note = f"first step: {count} listing-only outlets of Mexico and Nicaragua are read; no allow rule exists, so nothing they list is requested"
    else:
        actions = ["make the requests the canary driver makes for the wave's outlets within its limits: robots files, at most two "
                   f"registered channel documents per outlet, at most {items} item pages per outlet, at most {items + other} transport "
                   "requests per outlet in this step"]
        note = f"second step: {count} outlets whose allow rule was written from the listing pages preserved by the first step"
    actions = ["turn external_acquisition on for exactly one canary of the wave and off again",
               "run the tests on the arming commit, build the canary baseline of that commit and freeze it by its digest under this record",
               *actions,
               "keep every received answer sealed and PRESERVATION_PENDING in the runtime workspace (CPD-0036); verify, measure, commit "
               "and push the evidence",
               "later, on a weekday and within every gate of shared storage, promote exactly the packs this wave left pending "
               "(canary_driver preserve-deferred)"]
    out_of_wave = ", ".join(f"{identifier} ({reason})" for identifier, reason in sorted(LEFT_OUT_OF_THE_AUTHORIZATION.items()))
    record = {
        "schema": delegation.AUTHORIZATION_SCHEMA, "authorization_id": authorization_id, "kind": delegation.MODE_DELEGATED,
        "issued_on": issued_on, "issued_by": "Felix Tacke (operator of CO.PRE.PAN)", "issued_to": issued_to,
        "source": {
            "form": "Written order of the operator of 2026-12-28; the clause below is quoted, not paraphrased. This record is written by the "
                    "commissioned agent: it is the agent's transcription of the commission, not a document signed by the operator, and it "
                    "grants nothing the order does not. The order calls the qualification of Mexico and Nicaragua already authorised; its "
                    "scope and caps are those of wave 1 of the qualification plan 2026-12-27.2 section 8 (at most 24 outlets; per outlet 18 "
                    "transport and 8 article requests; 432 and 192 in all), CPD-0080. The split into a reading and an item step follows the "
                    "first source qualification (2026-12-17) and keeps both steps together within those caps.",
            "authorising_clauses": [ORDER_CLAUSE]},
        "valid_until": valid_until, "policy_versions": [policy_version], "actions_authorized": actions,
        "not_authorized": [
            f"any outlet outside the wave; any outlet under a hold; {out_of_wave}; Animal Politico",
            "any request to an origin or a URL under a hold, and any way around a bot challenge, a captcha, a paywall, a login, a robots "
            "decision, a crawl delay or a rate limit",
            "any request beyond the wave's limits; a second canary of the wave; an automatic extension of budget or time",
            f"any publisher request after {valid_until} 23:59 Europe/Berlin; any contact with a publisher (CPD-0075)",
            "an intake, a scheduler, a repeated or backfill acquisition, production activation, a change of the acquisition policy other "
            "than the switch",
            "any change to a frozen baseline, a receipt, an earlier authorisation record or a decision record of the past; any claim of a "
            "human confirmation"],
        "holds_in_force": [
            "every hold the driver derives from a preserved or pending answer of any run (access-hold-scope/1) at the time of the run; "
            f"checked before issue against {holds_relative}",
            "the source-hold register config/monitoring/source_holds.json",
            "the research-TDM override of CPD-0017 applies as it is in the policy in force; this record does not widen it"],
        "technical_gates": [
            "the wave in10-20261227-72h is finalised and disarmed; clean working tree and HEAD equal to origin/main before arming",
            "this record tracked, touched by exactly one commit, unmodified and pushed",
            "every outlet of the wave registered (with channels, URL rules and time zone); a named registration proposal has the digest named",
            "the full test suite passes on the arming commit",
            "the baseline is READY_TO_FREEZE with nothing blocking, pins this record's id and digest and the wave, and is frozen once",
            "the canary's budget is capped by the wave's limits (CPD-0024); a wave is at most 24 outlets (CPD-0025)",
            "the policy's pace, one attempt per request, one request at a time",
            "verification after the run: local read-back and fixity, pending equals received, receipt re-derived, budget respected",
            "disarming read back in the file, in HEAD and on origin/main"],
        "stop_conditions": [
            "any technical gate not met",
            "the canary is not exactly the wave's outlets, or a limit of its budget exceeds the wave's",
            "the policy version is not one this record names, or the record is out of date",
            "the wave already has a frozen baseline",
            "a measurable impairment of CO.RA.PAN's production: no further wave is started",
            "a refusal by the agent environment's own permission layer: recorded, not worked around"],
        "disarming": "After the wave's canary, whatever its outcome, external_acquisition is set to disabled, committed and pushed, and the "
                     "state is read back from the file, HEAD and origin/main. A run that cannot show this ends as not disarmed, never as done.",
        "decisions": [
            f"one wave of {count} outlets: {count} x {items + other} = {ceiling} transport requests at most in this step, of the 432 of the plan",
            "preservation is deferred and local (PRESERVATION_PENDING in the runtime workspace); promotion is a separate, gated step"],
        "waves": [{"label": label, "outlets": sorted(chosen), "registration": registration, "canaries": 1,
                   "preservation": delegation.PRESERVATION_DEFERRED_LOCAL,
                   "limits": {"item_requests_total": count * items, "item_requests_per_outlet": items, "other_requests_per_outlet": other,
                              "total_requests_ceiling": ceiling, delegation.CHANNELS_KEY: 2},
                   "note": note}]}
    delegation.validate(record)
    return record


def write_once(path: Path, data: bytes) -> None:
    if path.exists():
        raise SystemExit(f"{path.name} exists: written once")
    path.write_bytes(data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    first = commands.add_parser("proposal")
    first.add_argument("--prepared-on", required=True)
    first.add_argument("--out", type=Path, required=True)
    second = commands.add_parser("check-holds")
    second.add_argument("--proposal", type=Path, required=True)
    second.add_argument("--holds", type=Path, required=True)
    third = commands.add_parser("authorization")
    third.add_argument("--step", choices=("read", "items"), required=True)
    third.add_argument("--proposal", type=Path, required=True)
    third.add_argument("--authorization-id", required=True)
    third.add_argument("--label", required=True)
    third.add_argument("--issued-on", required=True)
    third.add_argument("--valid-until", required=True)
    third.add_argument("--issued-to", default="Claude Code agent commissioned with the operator's order of 2026-12-28, in this repository")
    third.add_argument("--holds", type=Path, required=True)
    third.add_argument("--outlet", action="append", default=[])
    third.add_argument("--exclude", action="append", default=[])
    third.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "proposal":
            proposal = build_proposal(REPOSITORY, arguments.prepared_on)
            write_once(arguments.out, record_json(proposal))
            print(json.dumps({"new_outlets": len(proposal["new_outlets"]), "new_channels": sum(len(e["new_channels"]) for e in proposal["new_outlets"]),
                              "left_out": [item["research_id"] for item in proposal["left_out"]]}, indent=2))
        elif arguments.command == "check-holds":
            held = holds_of(REPOSITORY, read(arguments.proposal), arguments.holds)
            print(json.dumps({"held": held}, indent=2))
            return 1 if held else 0
        else:
            record = build_authorization(REPOSITORY, arguments.proposal, step=arguments.step, authorization_id=arguments.authorization_id,
                                         label=arguments.label, issued_on=arguments.issued_on, valid_until=arguments.valid_until,
                                         issued_to=arguments.issued_to, holds_file=arguments.holds, outlets=arguments.outlet,
                                         exclude=arguments.exclude)
            write_once(arguments.out, (json.dumps(record, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
            wave = record["waves"][0]
            print(json.dumps({"outlets": len(wave["outlets"]), "limits": wave["limits"]}, indent=2))
            if wave["registration"]:
                print("apply arguments: " + " ".join(f"--only {identifier}" for identifier in wave["registration"]["only"]))
    except Refused as refusal:
        print(f"REFUSED: {refusal}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
