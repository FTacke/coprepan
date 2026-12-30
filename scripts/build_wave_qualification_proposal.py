"""Registration proposal and authorisation records of one qualification wave, from the wave plan and the research delivery.

Offline: it reads files of the checkout, makes no request, registers nothing and arms nothing.

    python scripts/build_wave_qualification_proposal.py proposal --prepared-on <date> --out <file>          (wave 1)
    python scripts/build_wave_qualification_proposal.py proposal --wave <n> --composition <proposal file> --prepared-on <date> --out <file>
    python scripts/build_wave_qualification_proposal.py proposal --wave <n> --candidates <file> … [--research-id <id> …]
        --prepared-on <date> --out <file>
    python scripts/build_wave_qualification_proposal.py amendment --wave <n> --record-stem <stem> --candidates <file> …
        --research-id <id> … --prepared-on <date> --out <file>
    python scripts/build_wave_qualification_proposal.py check-holds --proposal <file> --holds <file>
    python scripts/build_wave_qualification_proposal.py authorization --step read --proposal <file> --authorization-id <id>
        --label <wave label> --issued-on <date> --valid-until <date> --holds <file> [--exclude <outlet_id> …] --out <file>
    python scripts/build_wave_qualification_proposal.py authorization --step items --outlet <id> … (the same other arguments)

The mechanism is the one of the first source qualification (2026-12-17): a ``…registration-proposal/v1`` applied by
``scripts/apply_registration_proposal.py``, one authorisation record per canary step run by ``scripts/canary_operator.py``.
Step ``read`` reads the channel documents of outlets that have no allow rule yet (nothing they list is requested); step
``items`` is written after the allow rules have been written from the preserved listing pages.

A wave's outlets come from one or both of: the qualification programme (the listed wave, or a composition file that names
research ids of any programme wave) and candidate files of a later research (``candidates_<region>.json``; only objects with
``recommendation: qualify`` and status ``new`` or ``known_candidate``, or named by ``--research-id``). A named candidate whose
registry row is still ``proposed`` goes into the proposal's ``proposed`` list; one that is registered already gets its new
channels and https origins by a registry amendment (``amendment`` command; ``scripts/amend_registration.py``), which the record
of the reading step names. Apply the registration first: a proposal with ``proposed`` rows is bound to the registry's digest. Wave 1 (record stem
``q1_mx_ni``) keeps the order, the texts and the bytes it had; every other wave quotes the operator's order of 2026-12-30
(``terms_of``). A proposal and a canary hold at most 24 outlets (CPD-0025).

What is taken from where (nothing is typed per outlet):

- which outlets and which routes: the wave of the qualification programme;
- identity, region, evidence sources: the research delivery (third-party research, joined by ``research_id``);
- ``web_origins``: the https origins on the outlet's own host (``www.`` aside) that the programme or the delivery names,
  the origin of the first usable route first. No variant that is not named there is added;
- channels: routes on an origin of the outlet with an evidenced confidence and a kind that lists articles;
- ``timezone``: the table ``ZONES`` below (IANA ``zone1970.tab``), by the region the delivery states, else the one zone of a
  country that has one (``SINGLE_ZONE``); a region of a country with several zones that is not in the table stops the build.
  A candidate file states its zone: it must be a zone of the country (any IANA zone for an exile outlet);
- every other registry attribute stays ``unknown``.
"""

from __future__ import annotations

import argparse
import json
import sys
import zoneinfo
from pathlib import Path
from typing import Any, Mapping, Sequence
from urllib.parse import urlsplit

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import delegation, naming  # noqa: E402
from coprepan.canonical import record_json, sha256_bytes  # noqa: E402

PROGRAMME = "config/source_discovery/portfolio/qualification_program_2026-12-27.2.json"
RESEARCH = "config/source_discovery/research/CO.PRE.PAN_Deep_Discovery_2026-12-27.json"
PROPOSAL_SCHEMA = "coprepan-registry-registration-proposal/v1"
RECORD_STEM = "q1_mx_ni"
WAVE_NUMBER = 1
MAX_OUTLETS = 24                                   # CPD-0025: what the ceiling of 100 item requests leaves at four per outlet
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
    ("mx", "Jalisco"): ("America/Mexico_City", _CENTRAL),
    ("mx", "Yucatán / Quintana Roo / Campeche"): ("America/Merida", "delivery region 'Yucatan / Quintana Roo / Campeche': zone of Yucatan "
                                                  "and Campeche; Quintana Roo differs (America/Cancun); where the newsroom sits is not established"),
    ("cl", None): ("America/Santiago", "project rule for a national outlet of a country with several zones: the capital's zone"),
    ("cl", "Biobío (Concepción)"): ("America/Santiago", "no other Chilean zone of zone1970.tab names this region"),
    ("cl", "Atacama (Copiapó)"): ("America/Santiago", "no other Chilean zone of zone1970.tab names this region"),
    ("cl", "O’Higgins (Rancagua)"): ("America/Santiago", "no other Chilean zone of zone1970.tab names this region"),
    ("cl", "Magallanes"): ("America/Punta_Arenas", "the IANA zone1970.tab comment of the zone names the region Magallanes"),
    ("cl", "Magallanes (Punta Arenas)"): ("America/Punta_Arenas", "the IANA zone1970.tab comment of the zone names the region Magallanes"),
}
# Countries with one zone in zone1970.tab: a region does not change it.
ONE_ZONE_BASIS = "the one zone of the country in the IANA zone1970.tab"
SINGLE_ZONE = {"bo": "America/La_Paz", "co": "America/Bogota", "cr": "America/Costa_Rica", "cu": "America/Havana",
               "do": "America/Santo_Domingo", "gt": "America/Guatemala", "hn": "America/Tegucigalpa", "ni": "America/Managua",
               "pa": "America/Panama", "pe": "America/Lima", "pr": "America/Puerto_Rico", "py": "America/Asuncion",
               "sv": "America/El_Salvador", "uy": "America/Montevideo", "ve": "America/Caracas"}
SEVERAL_ZONES = {
    "ar": tuple(f"America/Argentina/{name}" for name in ("Buenos_Aires", "Cordoba", "Salta", "Jujuy", "Tucuman", "Catamarca", "La_Rioja",
                                                         "San_Juan", "Mendoza", "San_Luis", "Rio_Gallegos", "Ushuaia")),
    "cl": ("America/Santiago", "America/Coyhaique", "America/Punta_Arenas", "Pacific/Easter"),
    "ec": ("America/Guayaquil", "Pacific/Galapagos"),
    "es": ("Europe/Madrid", "Africa/Ceuta", "Atlantic/Canary"),
    "mx": tuple(f"America/{name}" for name in ("Mexico_City", "Cancun", "Merida", "Monterrey", "Matamoros", "Chihuahua", "Ciudad_Juarez",
                                               "Ojinaga", "Mazatlan", "Bahia_Banderas", "Hermosillo", "Tijuana")),
}
COUNTRY_NAMES = {"ar": "Argentina", "bo": "Bolivia", "cl": "Chile", "co": "Colombia", "cr": "Costa Rica", "cu": "Cuba",
                 "do": "the Dominican Republic", "ec": "Ecuador", "es": "Spain", "gt": "Guatemala", "hn": "Honduras", "mx": "Mexico",
                 "ni": "Nicaragua", "pa": "Panama", "pe": "Peru", "pr": "Puerto Rico", "py": "Paraguay", "sv": "El Salvador",
                 "uy": "Uruguay", "ve": "Venezuela"}

ORDER_CLAUSE = ("Anschließend El Observador nachverarbeiten und die bereits autorisierte Quellenqualifikation für Mexiko und "
                "Nicaragua durchführen.")


# The delivery calls the outlet regional and states no one region: the registry keeps scope and region unknown.
NOT_ONE_REGION = ("Pazifik / Costa Caribe", "León (historisch), national", "Yucatán / Quintana Roo / Campeche", "Zona Norte / national")

# --- the operator's orders -----------------------------------------------------------------------------------------
ORDER_2026_12_30 = (
    "Ich autorisiere mit diesem Auftrag die hierfür erforderlichen wissenschaftlichen und technischen Discovery- und "
    "Qualifikationsprüfungen einschließlich der notwendigen verhältnismäßigen Probeabrufe, der Registrierung geeigneter "
    "Kandidaten sowie der Entwicklung und Prüfung entsprechender Extraktionsregeln.",
    "Keine Umgehung verbindlicher Zugangsbeschränkungen.",
    "Dieser Auftrag ist keine Autorisierung einer außerplanmäßigen Massenerhebung.")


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
    if (country, region) in ZONES:
        zone, basis = ZONES[(country, region)]
    elif country in SINGLE_ZONE:
        zone, basis = SINGLE_ZONE[country], ONE_ZONE_BASIS
    else:
        raise Refused(f"{record['research_id']}: no stated basis for a time zone of region {region!r} in {country!r}")
    return zone, basis, None if region in NOT_ONE_REGION else region


def candidate_time_zone(candidate: Mapping[str, Any], prepared_on: str) -> tuple[str, str, str | None]:
    """The zone a candidate file states, held against the zones of the country."""
    country, stated = candidate["country_id"], candidate.get("timezone")
    region = candidate.get("region") if candidate.get("geographic_scope") == "regional" else None
    if region in ("", "unknown") or region in NOT_ONE_REGION:
        region = None
    name = f"{candidate['research_id']}: time zone {stated!r}"
    if SINGLE_ZONE.get(country) == stated:
        return stated, ONE_ZONE_BASIS, region
    if stated in SEVERAL_ZONES.get(country, ()):
        return stated, f"stated by the candidate file of {prepared_on} (agent research); a zone of the country in zone1970.tab", region
    if candidate.get("exile") == "yes" and stated in zoneinfo.available_timezones():
        return stated, f"stated by the candidate file of {prepared_on} (agent research) for an exile outlet produced outside the country", region
    raise Refused(f"{name} is not a zone of {country!r}")


def entry_for(planned: Mapping[str, Any], record: Mapping[str, Any], *, how: str = HOW, research: str = RESEARCH,
              wave: int = WAVE_NUMBER, zoned: tuple[str, str, str | None] | None = None) -> dict[str, Any]:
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
    zone, basis, region = zoned or time_zone(country, record)
    attributes = {"same_outlet_basis": "not_applicable", "timezone": zone}
    if region is not None:
        attributes.update({"scope": "regional", "region": region})
    unknown = [field for field in ("access_model", "city", "medium", "outlet_group", "outlet_type", "region", "scope") if field not in attributes]

    delivered = {route["url"]: route for route in record.get("route_candidates", [])}
    evidence = [{"claim": f"the outlet {name} ({planned['origin']}), country {country}: {record.get('profile') or 'no profile stated'}",
                 "how": how, "source": planned["origin"]}]
    evidence += [{"claim": f"named as a source for this outlet: {source.get('what_it_supports') or 'not stated'}", "how": how, "source": source["url"]}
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
                         "how": how, "source": detail.get("evidence_url") or route["url"]})
    evidence.append({"claim": f"time zone {zone}", "how": basis, "source": "IANA Time Zone Database, zone1970.tab"})
    if region is not None:
        evidence.append({"claim": f"regional outlet: {region}", "how": how, "source": f"{research}, {record['research_id']}"})

    judgements = [
        "identity, imprint and publisher group are not documented against the publisher's own pages by this project (gate G_IDENT is not "
        f"shown); claims of the delivery: {record.get('ownership_note') or 'none'}",
        "every channel is an HTML listing: the first step reads and preserves it and requests nothing it lists (no allow rule exists); "
        "a rule is written afterwards from the preserved pages" if all(channel["kind"] != "rss" for channel in channels) else
        "the first step reads and preserves the channel documents and requests no article (its item budget is zero); an allow rule is "
        "written afterwards from the preserved documents"]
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
            "portfolio_ref": {"research_id": planned["research_id"], "wave": wave, "order": planned["order"], "tier": planned["tier"]},
            "why_in_the_set": planned["tier_reason"], "evidence": evidence}


def build_wave_one(repository: Path, prepared_on: str) -> dict[str, Any]:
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


def candidate_entry(candidate: Mapping[str, Any], *, order: int, wave: int, file: str, prepared_on: str) -> dict[str, Any]:
    """One registry entry from an object of a candidate file, through the same rules as a planned outlet."""
    identifier, country = candidate["outlet_id"], candidate["country_id"]
    if not naming.is_outlet_id(identifier) or identifier[:2] != country:
        raise Refused(f"{candidate['research_id']}: {identifier!r} is not an outlet id of country {country!r}")
    planned = {"research_id": candidate["research_id"], "country_id": country, "name": candidate["name"], "origin": candidate["origin"],
               "routes": candidate.get("routes") or [], "risks": candidate.get("risks") or None, "order": order,
               "tier": candidate.get("tier"), "existing_outlet_id": identifier,
               "tier_reason": " | ".join(text for text in (candidate.get("reason"), candidate.get("diversity_contribution")) if text) or "unstated"}
    record = {"research_id": candidate["research_id"], "profile": candidate.get("profile"), "sources": candidate.get("sources") or [],
              "route_candidates": candidate.get("routes") or [], "access_note": candidate.get("access_note") or None,
              "ownership_note": candidate.get("ownership_note")}
    how = (f"agent research of {prepared_on} (candidate file {file}; a few public pages per candidate read by a research agent, "
           "nothing requested by this project's crawler)")
    entry = entry_for(planned, record, how=how, research=file, wave=wave, zoned=candidate_time_zone(candidate, prepared_on))
    entry["judgements_for_the_reviewer"] += [
        f"{label} (claim of the candidate file): {candidate[key]}"
        for key, label in (("publisher", "publisher"), ("access_model", "access model"), ("exile", "exile"),
                           ("institutional_control", "institutional control"), ("own_production", "own production"),
                           ("syndication_risk", "syndication risk"), ("latest_seen_publication", "latest publication seen"))
        if candidate.get(key) not in (None, "", "unknown")]
    return entry


def candidate_reason_to_leave_out(candidate: Mapping[str, Any], named: Sequence[str],
                                  row: Mapping[str, Any] | None = None) -> str | None:
    """Why an object of a candidate file is not proposed. A ``qualify`` of status wave2-4, and a row the registry holds as
    ``proposed``, are taken only when named. ``row``: the registry's row of the id, if it holds one."""
    if candidate.get("recommendation") != "qualify":
        return f"recommendation of the candidate file: {candidate.get('recommendation')}: {candidate.get('reason') or 'no reason stated'}"
    if row is not None and row["registration_status"] != "proposed":
        return "registered already: new channels, if any, by the registry amendment of the wave"
    if row is None and candidate.get("status") == "known_registered":
        return "registered already"
    if named and candidate["research_id"] not in named:
        return "not named for this wave (--research-id)"
    if not named and (row is not None or candidate.get("status") not in ("new", "known_candidate")):
        return f"status {candidate.get('status')}: taken only when named (--research-id)"
    return None


def channel_url(channel: Mapping[str, Any]) -> str:
    return channel["url_history"][-1]["url"]


def new_channels_for(row: Mapping[str, Any], channels: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The channels whose address the row does not hold, each with an id the row does not hold."""
    addresses = {channel_url(channel) for channel in row["channels"]}
    taken = {channel["channel_id"] for channel in row["channels"]}
    found = []
    for channel in channels:
        if channel["url"] in addresses:
            continue
        number = 1
        while (identifier := f"{row['outlet_id']}:ch:{channel['kind']}_q{number:03d}") in taken:
            number += 1
        taken.add(identifier)
        addresses.add(channel["url"])
        found.append({**channel, "channel_id": identifier})
    return found


def onto_proposed_row(entry: dict[str, Any], row: Mapping[str, Any]) -> dict[str, Any]:
    """A candidate entry as the change of a row that is still ``proposed``: nothing the row knows is overwritten or dropped."""
    channels = new_channels_for(row, entry["new_channels"])
    attributes = {key: value for key, value in entry["attributes_set"].items() if row.get(key, "unknown") in ("unknown", value)}
    return {**entry, "display_name": row["display_names"][0]["name"], "attributes_set": attributes,
            "attributes_left_unknown": [field for field in entry["attributes_left_unknown"] if row[field] == "unknown"],
            "web_origins": [*row["web_origins"], *(origin for origin in entry["web_origins"] if origin not in row["web_origins"])],
            "new_channels": channels,
            "channel_order": [*(channel["channel_id"] for channel in row["channels"]), *(channel["channel_id"] for channel in channels)],
            "review_notes_cleared": list(row["review_notes"])}


def hosts_of(registry_document: Mapping[str, Any]) -> dict[str, str]:
    return {host(origin): outlet["outlet_id"] for outlet in registry_document["outlets"] for origin in outlet["web_origins"]}


def build_proposal(repository: Path, prepared_on: str, *, wave: int = WAVE_NUMBER, record_stem: str | None = None,
                   composition: Path | None = None, candidate_files: Sequence[Path] = (),
                   research_ids: Sequence[str] = ()) -> dict[str, Any]:
    """The registration proposal of one wave. Wave 1 without further arguments is what it always was."""
    plain = composition is None and not candidate_files and not research_ids
    stem = record_stem or (RECORD_STEM if wave == WAVE_NUMBER else f"q1_w{wave}")
    if wave == WAVE_NUMBER and plain and stem == RECORD_STEM:
        return build_wave_one(repository, prepared_on)
    if wave == WAVE_NUMBER or stem == RECORD_STEM:
        raise Refused(f"wave {WAVE_NUMBER} and record stem {RECORD_STEM!r} are those of the order of 2026-12-28; name another wave")
    if not stem.startswith("q1_"):
        raise Refused("a record stem of a Q1 wave starts with 'q1_'")

    config = repository / "config"
    registry_document, policy_document = read(config / "outlet_registry.json"), read(config / "acquisition_policy.json")
    rows = {outlet["outlet_id"]: outlet for outlet in registry_document["outlets"]}
    registered = set(rows)
    inputs: dict[str, Any] = {"registry_sha256_before": sha256_bytes(record_json(registry_document))}
    entries, changed, left_out, seen_research, selection = [], [], [], [], []

    def pinned(path: Path) -> dict[str, str]:
        return pinned_input(repository, path)

    if composition is not None or not candidate_files:
        programme, research = read(repository / PROGRAMME), read(repository / RESEARCH)
        records = research_records(research)
        waves = programme["qualification_plan"]["waves"]
        planned_by_id = {planned["research_id"]: planned for item in waves for planned in item["outlets"]}
        listed_in = {planned["research_id"]: item["wave"] for item in waves for planned in item["outlets"]}
        inputs["programme"] = {"file": PROGRAMME, "sha256": sha256_bytes((repository / PROGRAMME).read_bytes())}
        inputs["research"] = {"file": RESEARCH, "sha256": sha256_bytes((repository / RESEARCH).read_bytes())}
        if composition is not None:
            composed = read(composition)
            inputs["composition"] = pinned(composition)
            names = [item["portfolio_ref"]["research_id"] for item in composed["new_outlets"]]
            left_out += composed.get("left_out", [])
            selection.append(composed["selection_rule"])
        else:
            listed = next((item for item in waves if item["wave"] == wave), None)
            if listed is None:
                raise Refused(f"the programme has no wave {wave}; name --candidates or --composition")
            names = [planned["research_id"] for planned in listed["outlets"]]
            selection.append(f"wave {wave} of the qualification programme 2026-12-27.2 as listed")
        if research_ids and not candidate_files:
            unknown = [name for name in research_ids if name not in names]
            if unknown:
                raise Refused(f"--research-id names what this wave does not hold: {unknown}")
            left_out += [{"research_id": name, "name": planned_by_id[name]["name"], "reason": "not named for this wave (--research-id)"}
                         for name in names if name not in research_ids]
            names = [name for name in names if name in research_ids]
        for name in names:
            planned = planned_by_id.get(name)
            if planned is None:
                raise Refused(f"{name}: not an outlet of the qualification programme")
            try:
                entry = entry_for(planned, records[name], wave=wave)
                if entry["outlet_id"] in registered:
                    raise Refused(f"{entry['outlet_id']}: the registry holds this id already")
            except Refused as refusal:
                if composition is not None:
                    raise
                left_out.append({"research_id": name, "name": planned["name"], "reason": str(refusal)})
                continue
            if listed_in[name] != wave:
                entry["judgements_for_the_reviewer"].append(f"moved from wave {listed_in[name]} of the programme to wave {wave} by this proposal")
            entries.append(entry)
            seen_research.append(name)

    if candidate_files:
        selection.append("candidate files of agent research: objects with recommendation 'qualify' and status 'new' or 'known_candidate', "
                         "or named; channels only from evidenced routes on the outlet's own host that list articles")
        inputs["candidates"] = [pinned(path) for path in candidate_files]
        held_hosts = hosts_of(registry_document)
        objects = [(item, path) for path in candidate_files for item in read(path)["candidates"]]
        unknown = [name for name in research_ids if name not in [item["research_id"] for item, _ in objects] + seen_research]
        if unknown:
            raise Refused(f"--research-id names no candidate: {unknown}")
        ordered = sorted(enumerate(objects), key=lambda pair: (pair[1][0].get("tier") or 9, pair[0]))
        for _, (candidate, path) in ordered:
            name = candidate["research_id"]
            if name in seen_research:
                if composition is not None:
                    continue                                        # the composition holds it already
                raise Refused(f"{name}: named twice")
            row = rows.get(candidate["outlet_id"])
            reason = candidate_reason_to_leave_out(candidate, research_ids, row)
            if reason is None and held_hosts.get(host(candidate["origin"]), candidate["outlet_id"]) != candidate["outlet_id"]:
                reason = f"its host is an origin of the registered outlet {held_hosts[host(candidate['origin'])]}"
            if reason is None:
                try:
                    entry = candidate_entry(candidate, order=len(entries) + len(changed) + 1, wave=wave, file=pinned(path)["file"],
                                            prepared_on=read(path).get("prepared_on") or prepared_on)
                    if row is not None:
                        entry = onto_proposed_row(entry, row)
                except Refused as refusal:
                    reason = str(refusal)
            if reason is not None:
                left_out.append({"research_id": name, "name": candidate["name"], "reason": reason})
                continue
            (entries if row is None else changed).append(entry)
            seen_research.append(name)

    everything = [*changed, *entries]
    if not everything:
        raise Refused("no outlet of the inputs can be proposed")
    identifiers = [entry["outlet_id"] for entry in everything]
    hosts = [name for entry in everything for name in {host(origin) for origin in entry["web_origins"]}]
    twice = sorted({value for values in (identifiers, hosts) for value in values if values.count(value) > 1})
    if twice:
        raise Refused(f"an outlet id or host is in the wave twice: {twice}")
    if len(everything) > MAX_OUTLETS:
        raise Refused(f"{len(everything)} outlets: a wave is at most {MAX_OUTLETS}; split it with --research-id")
    countries = ", ".join(sorted({entry.get("country_id") or rows[entry["outlet_id"]]["country_id"] for entry in everything}))
    return {
        "schema": PROPOSAL_SCHEMA, "gate": "O-11", "record_stem": stem, "prepared_on": prepared_on,
        "status": "PROPOSAL - nothing in it is registered; it becomes a registration only when it is approved and "
                  "scripts/apply_registration_proposal.py is run with --write",
        "purpose": f"outlets of source qualification wave {wave} ({countries}); the registration enables a capped, separately "
                   "authorised qualification and nothing else",
        "selection_rule": "; ".join(selection),
        "not_a_claim": "a technical qualification set; not a sample of the press of any country; no address in it has been requested by "
                       "this project's crawler; every address, property and owner statement is a claim of third-party or agent "
                       "research; registration is no statement that an outlet is eligible, independent or productive; language of the "
                       "articles is not verified",
        "timezone_basis": "per outlet, in its evidence: the country's one IANA zone, else the zone of the stated region or of the capital",
        "inputs": inputs, "policy_version_after": policy_document["policy_version"], "candidate_rules": {},
        "candidate_rules_basis": {"all": "none: no article address pattern is evidenced for any listing of this set"},
        "open_for_the_operator": [
            "whether registration may precede the identity check against the publishers' own pages",
            "exile status, institutional control and the other CPD-0080 properties are not assigned by this proposal"],
        "left_out": left_out, "proposed": changed, "new_outlets": entries}


def pinned_input(repository: Path, path: Path) -> dict[str, str]:
    try:
        relative = path.resolve().relative_to(repository.resolve()).as_posix()
    except ValueError as failure:
        raise Refused(f"{path.name}: an input of a proposal is a file of the checkout") from failure
    return {"file": relative, "sha256": sha256_bytes(path.read_bytes())}


def build_amendment(repository: Path, prepared_on: str, *, wave: int, record_stem: str, candidate_files: Sequence[Path],
                    research_ids: Sequence[str]) -> dict[str, Any]:
    """The registry amendment of a wave: new channels and https origins of the named candidates that are registered already."""
    if not research_ids or record_stem == RECORD_STEM or not record_stem.startswith("q1_"):
        raise Refused("an amendment of a Q1 wave names its candidates (--research-id) and a record stem 'q1_…' of its own")
    registry_document = read(repository / "config" / "outlet_registry.json")
    rows = {outlet["outlet_id"]: outlet for outlet in registry_document["outlets"]}
    amendments = []
    for path in candidate_files:
        document = read(path)
        for candidate in document["candidates"]:
            row = rows.get(candidate["outlet_id"])
            if (candidate["research_id"] not in research_ids or candidate.get("recommendation") != "qualify"
                    or row is None or row["registration_status"] != "registered"):
                continue
            file = pinned_input(repository, path)["file"]
            entry = candidate_entry(candidate, order=len(amendments) + 1, wave=wave, file=file,
                                    prepared_on=document.get("prepared_on") or prepared_on)
            channels = new_channels_for(row, entry["new_channels"])
            origins = [origin for origin in entry["web_origins"] if origin not in row["web_origins"]]
            if not channels and not origins:
                raise Refused(f"{row['outlet_id']}: the candidate names no address the registry does not hold")
            addresses = {channel["url"] for channel in channels}
            evidence = [item for item in entry["evidence"] if not item["claim"].startswith("channel ") or
                        any(f" at {address}: " in item["claim"] for address in addresses)]
            for item in evidence:
                if item["claim"].startswith("channel "):
                    address = next(address for address in addresses if f" at {address}: " in item["claim"])
                    old = item["claim"].split()[1]
                    item["claim"] = item["claim"].replace(old, next(c["channel_id"] for c in channels if c["url"] == address), 1)
            amendments.append({"outlet_id": row["outlet_id"], "reason": entry["why_in_the_set"], "add_web_origins": origins,
                               "url_rules": None, "add_channels": channels, "evidence": evidence})
    found = {entry["outlet_id"] for entry in amendments}
    if not amendments or len(found) != len(amendments):
        raise Refused("no named candidate is a registered outlet, or one is named twice")
    return {"schema": "coprepan-registry-amendment/v1", "gate": "O-11", "record_stem": record_stem, "prepared_on": prepared_on,
            "status": "PROPOSAL - it changes the registry only when scripts/amend_registration.py is run with --write",
            "purpose": f"new channels of registered outlets of source qualification wave {wave}; nothing is removed",
            "inputs": {"registry_sha256_when_built": sha256_bytes(record_json(registry_document)),
                       "candidates": [pinned_input(repository, path) for path in candidate_files]},
            "amendments": amendments}


def held_by(entry: Mapping[str, Any], holds: Mapping[str, Any], scientific: Sequence[str]) -> list[str]:
    """Why an entry may not be asked: a held origin on its host, a held address among its channels, a scientific hold."""
    hosts = {host(origin) for origin in entry["web_origins"]}
    found = [f"held origin {origin}" for origin in holds["held_origins"] if host(origin) in hosts]
    found += [f"held address {channel['url']}" for channel in entry["new_channels"] if channel["url"] in holds["held_urls"]]
    return found + (["scientific source hold"] if entry["outlet_id"] in scientific else [])


def amended_entries(repository: Path, amendment_files: Sequence[Path]) -> list[dict[str, Any]]:
    """What a wave asks of an amended outlet: its registered origins and addresses and the added ones."""
    if not amendment_files:
        return []
    rows = {outlet["outlet_id"]: outlet for outlet in read(repository / "config" / "outlet_registry.json")["outlets"]}
    found = []
    for path in amendment_files:
        for item in read(path)["amendments"]:
            row = rows[item["outlet_id"]]
            channels = [{"url": channel_url(channel)} for channel in row["channels"]] + [{"url": c["url"]} for c in item["add_channels"]]
            found.append({"outlet_id": item["outlet_id"], "country_id": row["country_id"],
                          "web_origins": [*row["web_origins"], *item["add_web_origins"]], "new_channels": channels})
    return found


def holds_of(repository: Path, proposal: Mapping[str, Any], holds_file: Path, amendment_files: Sequence[Path] = ()) -> dict[str, list[str]]:
    holds = read(holds_file)
    scientific = [hold["outlet_id"] for hold in read(repository / "config" / "monitoring" / "source_holds.json")["holds"]]
    asked = [*proposal.get("proposed", []), *proposal["new_outlets"], *amended_entries(repository, amendment_files)]
    return {entry["outlet_id"]: found for entry in asked if (found := held_by(entry, holds, scientific))}


def terms_of(proposal: Mapping[str, Any]) -> dict[str, Any]:
    """What a record says that depends on the order it rests on. Wave 1: the order of 2026-12-28, byte for byte as issued;
    every other wave: the order of 2026-12-30."""
    if proposal.get("record_stem") == RECORD_STEM:
        out_of_wave = ", ".join(f"{identifier} ({reason})" for identifier, reason in sorted(LEFT_OUT_OF_THE_AUTHORIZATION.items()))
        return {
            "issued_to": "Claude Code agent commissioned with the operator's order of 2026-12-28, in this repository",
            "form": "Written order of the operator of 2026-12-28; the clause below is quoted, not paraphrased. This record is written by the "
                    "commissioned agent: it is the agent's transcription of the commission, not a document signed by the operator, and it "
                    "grants nothing the order does not. The order calls the qualification of Mexico and Nicaragua already authorised; its "
                    "scope and caps are those of wave 1 of the qualification plan 2026-12-27.2 section 8 (at most 24 outlets; per outlet 18 "
                    "transport and 8 article requests; 432 and 192 in all), CPD-0080. The split into a reading and an item step follows the "
                    "first source qualification (2026-12-17) and keeps both steps together within those caps.",
            "clauses": [ORDER_CLAUSE], "struck": set(LEFT_OUT_OF_THE_AUTHORIZATION), "countries": "Mexico and Nicaragua",
            "outside": f"any outlet outside the wave; any outlet under a hold; {out_of_wave}; Animal Politico",
            "intake": "an intake, a scheduler, a repeated or backfill acquisition, production activation, a change of the acquisition "
                      "policy other than the switch",
            "first_gate": "the wave in10-20261227-72h is finalised and disarmed; clean working tree and HEAD equal to origin/main before arming",
            "of_the_plan": lambda count: "of the 432 of the plan"}
    countries = sorted({entry.get("country_id") or entry["outlet_id"][:2]
                        for entry in [*proposal.get("proposed", []), *proposal["new_outlets"], *proposal.get("amended", [])]})
    named = ", ".join(COUNTRY_NAMES.get(country, country) for country in countries)
    return {
        "issued_to": "Claude Code agent commissioned with the operator's order of 2026-12-30 (evening), in this repository",
        "form": "Written order of the operator of 2026-12-30 (evening); the clauses below are quoted, not paraphrased. This record is "
                "written by the commissioned agent: it is the agent's transcription of the commission, not a document signed by the "
                "operator, and it grants nothing the order does not. The order authorises the discovery and qualification checks needed, "
                "with proportionate probe requests, the registration of suitable candidates and extraction rules, and no collection "
                "outside the plan. The caps of this record are those of a source qualification wave (at most 24 outlets and 100 article "
                "requests a canary, per outlet 18 transport requests over both steps; CPD-0025, CPD-0036). The split into a reading and "
                "an item step follows the first source qualification (2026-12-17).",
        "clauses": list(ORDER_2026_12_30), "struck": set(), "countries": named,
        "outside": "any outlet outside the wave; any outlet under a hold",
        "intake": "a mass collection outside the plan; an intake, a scheduler, a repeated or backfill acquisition, production "
                  "activation, a change of the acquisition policy other than the switch",
        "first_gate": "no intake wave and no collection window is running or armed; clean working tree and HEAD equal to origin/main "
                      "before arming",
        "of_the_plan": lambda count: f"of the {count * 18} (18 per outlet) of the wave over both steps"}


def build_authorization(repository: Path, proposal_file: Path, *, step: str, authorization_id: str, label: str, issued_on: str,
                        valid_until: str, holds_file: Path, issued_to: str | None = None, outlets: Sequence[str] = (),
                        exclude: Sequence[str] = (), amendment_files: Sequence[Path] = (), channels: int = 2) -> dict[str, Any]:
    proposal = read(proposal_file)
    amended = amended_entries(repository, amendment_files)
    proposal["amended"] = amended
    relative = proposal_file.resolve().relative_to(repository.resolve()).as_posix()
    holds_relative = holds_file.resolve().relative_to(repository.resolve()).as_posix()
    proposed_here = [entry["outlet_id"] for entry in [*proposal.get("proposed", []), *proposal["new_outlets"]]]
    every = [*proposed_here, *(entry["outlet_id"] for entry in amended)]
    if len(set(every)) != len(every):
        raise Refused("an outlet is in the proposal and in an amendment")
    held = holds_of(repository, proposal, holds_file, amendment_files)
    terms = terms_of(proposal)
    issued_to = issued_to or terms["issued_to"]
    struck = set(exclude) | terms["struck"]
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
    if not 1 <= count <= MAX_OUTLETS:
        raise Refused("a wave is one to 24 outlets")

    # Caps of the plan per outlet: 18 transport requests, 8 article requests, over both steps together.
    reading_other = 6
    items = 0 if step == "read" else min(6, 96 // count)          # the driver's hard ceiling: 100 item requests a canary
    other = reading_other if step == "read" else 12 - items
    ceiling = count * (items + other)
    policy_version = read(repository / "config" / "acquisition_policy.json")["policy_version"]
    registering = sorted(set(chosen) & set(proposed_here))
    registration = {"proposal": relative, "proposal_sha256": sha256_bytes(proposal_file.read_bytes()), "only": registering} if step == "read" else None
    documents = "two" if channels == 2 else str(channels)
    if not 1 <= channels <= delegation.MAX_CHANNELS_PER_OUTLET:
        raise Refused(f"a wave reads one to {delegation.MAX_CHANNELS_PER_OUTLET} channels of an outlet")
    amendments = []
    for path in amendment_files:
        pin = pinned_input(repository, path)
        named = sorted(item["outlet_id"] for item in read(path)["amendments"])
        amendments.append(f"apply the registry amendment {pin['file']} (sha256 {pin['sha256']}: new channels of the registered outlets "
                          f"{', '.join(named)}) by scripts/amend_registration.py, after the registration, test, commit and push (before the canary)")

    if step == "read":
        actions = [f"apply the registration proposal {relative} for exactly the {len(registering)} outlets of the wave (--only) by "
                   "scripts/apply_registration_proposal.py, test, commit and push (before the canary; the record names its digest)",
                   *amendments,
                   "make the requests the canary driver makes for the wave's outlets within its limits: robots files and at most two "
                   "registered channel documents per outlet, at most 6 transport requests per outlet; no item page"]
        actions[-1] = actions[-1].replace("at most two registered", f"at most {documents} registered")
        note = (f"first step: {count} listing-only outlets of {terms['countries']} are read; no allow rule exists, so nothing they list is requested"
                if proposal["record_stem"] == RECORD_STEM else
                f"first step: the channels of {count} outlets of {terms['countries']} are read; the step requests no article")
    else:
        actions = [f"make the requests the canary driver makes for the wave's outlets within its limits: robots files, at most {documents} "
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
    record = {
        "schema": delegation.AUTHORIZATION_SCHEMA, "authorization_id": authorization_id, "kind": delegation.MODE_DELEGATED,
        "issued_on": issued_on, "issued_by": "Felix Tacke (operator of CO.PRE.PAN)", "issued_to": issued_to,
        "source": {"form": terms["form"], "authorising_clauses": terms["clauses"]},
        "valid_until": valid_until, "policy_versions": [policy_version], "actions_authorized": actions,
        "not_authorized": [
            terms["outside"],
            "any request to an origin or a URL under a hold, and any way around a bot challenge, a captcha, a paywall, a login, a robots "
            "decision, a crawl delay or a rate limit",
            "any request beyond the wave's limits; a second canary of the wave; an automatic extension of budget or time",
            f"any publisher request after {valid_until} 23:59 Europe/Berlin; any contact with a publisher (CPD-0075)",
            terms["intake"],
            "any change to a frozen baseline, a receipt, an earlier authorisation record or a decision record of the past; any claim of a "
            "human confirmation"],
        "holds_in_force": [
            "every hold the driver derives from a preserved or pending answer of any run (access-hold-scope/1) at the time of the run; "
            f"checked before issue against {holds_relative}",
            "the source-hold register config/monitoring/source_holds.json",
            "the research-TDM override of CPD-0017 applies as it is in the policy in force; this record does not widen it"],
        "technical_gates": [
            terms["first_gate"],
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
            f"one wave of {count} outlets: {count} x {items + other} = {ceiling} transport requests at most in this step, {terms['of_the_plan'](count)}",
            "preservation is deferred and local (PRESERVATION_PENDING in the runtime workspace); promotion is a separate, gated step"],
        "waves": [{"label": label, "outlets": sorted(chosen), "registration": registration, "canaries": 1,
                   "preservation": delegation.PRESERVATION_DEFERRED_LOCAL,
                   "limits": {"item_requests_total": count * items, "item_requests_per_outlet": items, "other_requests_per_outlet": other,
                              "total_requests_ceiling": ceiling, delegation.CHANNELS_KEY: channels},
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
    first.add_argument("--wave", type=int, default=WAVE_NUMBER)
    first.add_argument("--record-stem", help="default q1_w<wave>")
    first.add_argument("--composition", type=Path, help="a proposal file of the checkout whose research ids make up the wave")
    first.add_argument("--candidates", type=Path, action="append", default=[], help="a candidate file of the checkout (repeatable)")
    first.add_argument("--research-id", action="append", default=[], help="take only these (repeatable)")
    change = commands.add_parser("amendment")
    change.add_argument("--prepared-on", required=True)
    change.add_argument("--out", type=Path, required=True)
    change.add_argument("--wave", type=int, required=True)
    change.add_argument("--record-stem", required=True)
    change.add_argument("--candidates", type=Path, action="append", required=True)
    change.add_argument("--research-id", action="append", required=True)
    second = commands.add_parser("check-holds")
    second.add_argument("--proposal", type=Path, required=True)
    second.add_argument("--holds", type=Path, required=True)
    second.add_argument("--amendment", type=Path, action="append", default=[])
    third = commands.add_parser("authorization")
    third.add_argument("--step", choices=("read", "items"), required=True)
    third.add_argument("--proposal", type=Path, required=True)
    third.add_argument("--authorization-id", required=True)
    third.add_argument("--label", required=True)
    third.add_argument("--issued-on", required=True)
    third.add_argument("--valid-until", required=True)
    third.add_argument("--issued-to", help="default: the agent commissioned with the order the wave rests on")
    third.add_argument("--holds", type=Path, required=True)
    third.add_argument("--outlet", action="append", default=[])
    third.add_argument("--exclude", action="append", default=[])
    third.add_argument("--out", type=Path, required=True)
    third.add_argument("--amendment", type=Path, action="append", default=[], help="a registry amendment whose outlets are of the wave")
    third.add_argument("--channels", type=int, default=2, help="registered channels read per outlet, 1 to 4 (CPD-0036); no request limit moves")
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "proposal":
            proposal = build_proposal(REPOSITORY, arguments.prepared_on, wave=arguments.wave, record_stem=arguments.record_stem,
                                      composition=arguments.composition, candidate_files=arguments.candidates,
                                      research_ids=arguments.research_id)
            write_once(arguments.out, record_json(proposal))
            print(json.dumps({"new_outlets": len(proposal["new_outlets"]), "proposed_rows": [e["outlet_id"] for e in proposal["proposed"]],
                              "new_channels": sum(len(e["new_channels"]) for e in [*proposal["proposed"], *proposal["new_outlets"]]),
                              "left_out": [item["research_id"] for item in proposal["left_out"]]}, indent=2))
        elif arguments.command == "amendment":
            amendment = build_amendment(REPOSITORY, arguments.prepared_on, wave=arguments.wave, record_stem=arguments.record_stem,
                                        candidate_files=arguments.candidates, research_ids=arguments.research_id)
            write_once(arguments.out, record_json(amendment))
            print(json.dumps({"amended": [e["outlet_id"] for e in amendment["amendments"]],
                              "new_channels": sum(len(e["add_channels"]) for e in amendment["amendments"])}, indent=2))
        elif arguments.command == "check-holds":
            held = holds_of(REPOSITORY, read(arguments.proposal), arguments.holds, arguments.amendment)
            print(json.dumps({"held": held}, indent=2))
            return 1 if held else 0
        else:
            record = build_authorization(REPOSITORY, arguments.proposal, step=arguments.step, authorization_id=arguments.authorization_id,
                                         label=arguments.label, issued_on=arguments.issued_on, valid_until=arguments.valid_until,
                                         issued_to=arguments.issued_to, holds_file=arguments.holds, outlets=arguments.outlet,
                                         exclude=arguments.exclude, amendment_files=arguments.amendment, channels=arguments.channels)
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
