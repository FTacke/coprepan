"""The outlet feature table ``coprepan-outlet-profile/v2`` (CPD-0080; ``docs/corpus_supply/OUTLET_PROFILE_INTERFACE.md`` §7).

One row per outlet of the registry, registered or proposed, each feature with its value, the status of that value, the
evidence it rests on and a validity statement. It is a side table: the registry, the v1 table, the analysis contract and
collection are not changed. Besides the assignment records that v1 reads, it reads one supplement record whose values exist
in this table only, and it lists claims that were not adopted.

A table covers one registry state, named by ``registry_sha256`` as in v1. An outlet registered later has no row; read the
table with :func:`cell`, which reports it as unknown.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping

from . import naming, outlet_profile, registry
from .canonical import sha256_bytes

SCHEMA = naming.schema_id("outlet-profile", 2)
TABLE_VERSION = "2026-12-30"
FIELDS = outlet_profile.VALUE_FIELDS
SUPPLEMENT = f"outlet_feature_supplement_{TABLE_VERSION}.json"

STATUS_BY_BASIS = {
    "preserved_page": "publisher_self_description",
    "third_party_research": "research_claim",
    "search_result": "search_claim",
    "operator_statement": "operator_decision",
}
NOT_COVERED = "not_covered_by_this_version"
UNKNOWN_STATUSES = ("unknown", "no_condition_recorded", NOT_COVERED)
UNDATED = "unknown"
_DATE = re.compile(r"(?<!\d)(\d{4})-?(\d{2})-?(\d{2})(?!\d)")


def table_name(registry_sha256: str) -> str:
    return f"{SCHEMA.replace('/', '-')}_{registry_sha256}_{TABLE_VERSION}.json"


def _unstated(value: str, status: str) -> dict[str, Any]:
    return {"value": value, "status": status, "basis": "not_documented", "assigned_on": outlet_profile.NOT_ASSIGNED,
            "evidence_dated": UNDATED, "valid_from": UNDATED, "valid_to": UNDATED, "validity": "not documented",
            "in_registry": False, "evidence": []}


def cell(table: Mapping[str, Any], outlet_id: str, field: str) -> dict[str, Any]:
    """The cell of an outlet. An outlet without a row is unknown in every field, never a value or a default."""
    if field not in table["fields"]:
        raise KeyError(field)
    for row in table["rows"]:
        if row["outlet_id"] == outlet_id:
            return row["features"][field]
    return _unstated("unknown", NOT_COVERED)


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _dated(item: Mapping[str, Any]) -> str:
    """The date the evidence itself carries: of the preserved pack, the cited file, or the stated retrieval; else unknown."""
    for text in (item.get("pack_id", ""), item.get("source", ""), item.get("how", "")):
        found = _DATE.search(text)
        if found:
            return "-".join(found.groups())
    return UNDATED


def _evidence(record: str, item: Mapping[str, Any]) -> dict[str, str]:
    kept = {key: item[key] for key in ("source", "claim", "how", "quote", "fetch_id", "pack_id") if key in item}
    return {"record": f"config/registry_review/{record}", **kept, "dated": _dated(item)}


def _supplement(path: Path, root: Path) -> dict[tuple[str, str], tuple[str, str, str, list[dict[str, str]]]]:
    """(outlet_id, field) -> (value, basis, assigned_on, evidence). Every quote is checked against the cited research entry."""
    if not path.exists():
        return {}
    record = _load(path)
    deliveries: dict[str, tuple[str, dict[str, list[str]]]] = {}
    found: dict[tuple[str, str], tuple[str, str, str, list[dict[str, str]]]] = {}
    for entry in record["assignments"]:
        identifier = entry["outlet_id"]
        items = []
        for item in entry["evidence"]:
            name = item["file"]
            if name not in deliveries:
                delivery = _load(root / name)
                texts: dict[str, list[str]] = {}
                for country in delivery["countries"]:
                    for candidate in country["research_candidates"]:
                        if candidate.get("existing_outlet_id"):
                            texts.setdefault(candidate["existing_outlet_id"], []).append(candidate["profile"])
                deliveries[name] = (delivery["date"], texts)
            date, texts = deliveries[name]
            if item["entry"] != identifier or not any(item["quote"] in text for text in texts.get(identifier, [])):
                raise outlet_profile.OutletProfileError(f"{path.name}: {identifier}: the quote is not in {name} entry {item['entry']}")
            items.append({"record": f"config/registry_review/{path.name}", "source": name, "entry": item["entry"],
                          "quote": item["quote"], "dated": date})
        for field, value in entry["values"].items():
            allowed = registry.PROFILE_FLAGS if field in registry.PROFILE_FLAG_FIELDS else registry.PROFILE_DIMENSIONS.get(field, ())
            if value not in allowed or value == "unverified" or not items:
                raise outlet_profile.OutletProfileError(f"{path.name}: {identifier}: {field}={value!r} is not an evidenced value")
            found[(identifier, field)] = (value, "third_party_research", record["reviewed_on"], items)
    return found


def _open_claims(records: Path, discovery: Path) -> dict[str, list[dict[str, str]]]:
    """Statements about an outlet that the records hold and no value rests on."""
    claims: dict[str, list[dict[str, str]]] = {}

    def add(identifier: str, source: str, kind: str, claim: str) -> None:
        claims.setdefault(identifier, []).append({"source": source, "kind": kind, "claim": claim})

    for path in sorted(records.glob("*_profile_assignment_*.json")):
        for item in _load(path).get("claims_to_check", []):
            add(item["outlet_id"], f"config/registry_review/{path.name}", "claim_to_check", item["claim"])
    for path in sorted(discovery.glob("prediscovery_*.json")):
        source = f"config/source_discovery/{path.name}"
        for entry in _load(path)["outlets"]:
            identifier = entry["outlet_id"]
            for key in ("outlet_type", "owner_group"):
                value = entry.get(key)
                if isinstance(value, str) and not value.startswith("unknown"):
                    add(identifier, source, f"prediscovery_{key}", value)
            status = (entry.get("operating_status") or {}).get("evidence") or ""
            if re.search(r"(?i)print (edition|daily|issue|had)|ownership chang|closure", status):
                add(identifier, source, "prediscovery_operating_status", status)
    return claims


def _cell(field: str, value: str, record: tuple[str, str, str, list[dict[str, str]]] | None, in_registry: bool) -> dict[str, Any]:
    if record is None:
        return _unstated(value, "no_condition_recorded" if field == "admission_condition" else "unknown")
    _, basis, assigned_on, evidence = record
    dated = max((item["dated"] for item in evidence if item["dated"] != UNDATED), default=UNDATED)
    verb = "decided" if basis == "operator_statement" else "observed"
    on = f"in evidence dated {dated}" if dated != UNDATED else f"in evidence without a date, recorded {assigned_on}"
    return {"value": value, "status": STATUS_BY_BASIS[basis], "basis": basis, "assigned_on": assigned_on,
            "evidence_dated": dated, "valid_from": UNDATED, "valid_to": UNDATED,
            "validity": f"as {verb} {on}; start and end of validity unknown", "in_registry": in_registry, "evidence": evidence}


def build(registry_path: Path) -> dict[str, Any]:
    """The table for the registry at ``registry_path`` and the records in ``config/`` beside it.

    A supplement value only fills a gap: a value a registry assignment record states supersedes it.
    """
    path = Path(registry_path)
    content = path.read_bytes()
    config = path.parent
    records = config / "registry_review"
    outlets = registry.load_registry(path).outlets
    assigned = outlet_profile._assigned(records)
    supplement = _supplement(records / SUPPLEMENT, config.parent)
    strangers = sorted({identifier for identifier, _ in supplement} - set(outlets))
    if strangers:
        raise outlet_profile.OutletProfileError(f"the supplement names unknown outlet id(s): {', '.join(strangers)}")
    claims = _open_claims(records, config / "source_discovery")
    rows = []
    for identifier, outlet in sorted(outlets.items()):
        values = {"outlet_type": outlet["outlet_type"], **registry.profile_of(outlet)}
        features: dict[str, Any] = {}
        for field in FIELDS:
            value = values[field]
            unset = value == (registry.UNKNOWN if field == "outlet_type" else registry.DEFAULT_PROFILE[field])
            record = None
            if not unset:
                stated = assigned.get((identifier, field))
                if stated is None or stated[0] != value:
                    raise outlet_profile.OutletProfileError(f"{identifier}: {field}={value!r} is in the registry and no record assigns it")
                record = (value, stated[1], stated[2], [_evidence(stated[3], item) for item in stated[4]])
            elif (identifier, field) in supplement:
                record = supplement[(identifier, field)]
                value = record[0]
            features[field] = _cell(field, value, record, in_registry=not unset)
        rows.append({"outlet_id": identifier, "country_id": outlet["country_id"],
                     "registration_status": outlet["registration_status"], "features": features,
                     "open_claims": claims.get(identifier, [])})
    return {"schema": SCHEMA, "table_version": TABLE_VERSION, "join_key": outlet_profile.JOIN_KEY, "fields": list(FIELDS),
            "registry_sha256": sha256_bytes(content), "supersedes_schema": outlet_profile.SCHEMA,
            "coverage": f"the {len(rows)} outlets of the registry state named by registry_sha256; an outlet without a row is "
                        "not covered by this version and is unknown in every field",
            "time_basis": "no validity start or end is known for any value; each states the date of its evidence",
            "open_claims_note": "not adopted: no value of this table derives from an open claim", "rows": rows}
