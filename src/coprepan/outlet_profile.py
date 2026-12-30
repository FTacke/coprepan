"""The outlet-profile side table ``coprepan-outlet-profile/v1`` (CPD-0080; ``docs/corpus_supply/OUTLET_PROFILE_INTERFACE.md``).

One row per registered outlet with every metadata dimension stated, each with the basis of its evidence and the date it was
assigned, joined to CSD and study tables by ``outlet_id``. It is derived from the registry and the dated records beside it and
bound to the registry by digest. A file is named by that digest and never replaced. It is a side table: the pinned CSD
outlets table and the analysis contract are not touched, and no release is read or written.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import naming, registry
from .canonical import sha256_bytes

SCHEMA = naming.schema_id("outlet-profile", 1)
JOIN_KEY = "outlet_id"
TIME_BASIS = "values are those of the named registry version; assumed constant over the covered period; no validity dates"
BASES = ("preserved_page", "third_party_research", "search_result", "operator_statement", "not_documented")
NOT_ASSIGNED = "not_assigned"
VALUE_FIELDS = ("outlet_type", *registry.DEFAULT_PROFILE)
COLUMNS = ("outlet_id", "country_id",
           *(column for field in VALUE_FIELDS for column in (field, f"{field}_basis", f"{field}_assigned_on")))

# The records written before evidence items stated a ``basis``: their basis by the source they cite. Applied records are
# never edited, so it is stated here; a later record states ``basis`` in each evidence item.
_SOURCE_BASIS = (
    ("config/registry_review/canary_subset_registration_", "search_result"),
    ("config/registry_review/wave_c_registration_", "third_party_research"),
    ("config/registry_review/extended_canary_registration_", "third_party_research"),
    ("config/registry_review/qa_registration_", "third_party_research"),
    ("config/registry_review/cpd0064_profile_assignment_", "third_party_research"),
    ("config/source_discovery/portfolio/portfolio_inventory_", "third_party_research"),
)


class OutletProfileError(ValueError):
    """The table cannot be stated from the registry and its records; nothing is produced."""


def table_name(registry_sha256: str) -> str:
    return f"{SCHEMA.replace('/', '-')}_{registry_sha256}.json"


def _basis_of(source: str) -> str:
    for prefix, basis in _SOURCE_BASIS:
        if source.startswith(prefix):
            return basis
    raise OutletProfileError(f"no evidence basis is known for the source {source!r}")


def _covers(item: Mapping[str, Any], field: str) -> bool:
    if "fields" in item:
        return field in item["fields"]
    if " -> " in item["claim"]:
        return field in re.findall(r"(\w+)=", item["claim"].rsplit(" -> ", 1)[1])
    return True


def _assigned(records: Path) -> dict[tuple[str, str], tuple[str, str, str, str, list[Mapping[str, Any]]]]:
    """(outlet_id, field) -> (value, basis, date, record file, evidence items): of the latest value any record sets, from the first record that set it."""
    loaded = [(json.loads(path.read_text(encoding="utf-8")), path.name) for path in records.glob("*_profile_assignment_*.json")]
    found: dict[tuple[str, str], tuple[str, str, str, str, list[Mapping[str, Any]]]] = {}
    for record, name in sorted(loaded, key=lambda pair: (pair[0]["reviewed_on"], pair[1])):
        for entry in record["assignments"]:
            for field, value in entry["profile"].items():
                key = (entry["outlet_id"], field)
                if value == registry.DEFAULT_PROFILE.get(field) or (key in found and found[key][0] == value):
                    continue
                items = [item for item in entry["evidence"] if _covers(item, field)]
                if not items:
                    raise OutletProfileError(f"{name}: {entry['outlet_id']}: no evidence item for {field}")
                if field == "admission_condition":                       # a condition is a decision, not an observation
                    basis = "operator_statement"
                else:
                    basis = items[0].get("basis") or _basis_of(items[0]["source"])
                if basis not in BASES[:-1]:
                    raise OutletProfileError(f"{name}: {entry['outlet_id']}: basis {basis!r} is not one of {BASES[:-1]}")
                found[key] = (value, basis, record["reviewed_on"], name, items)
    typed: dict[str, tuple[str, str, str, str, list[Mapping[str, Any]]]] = {}
    registrations = [(json.loads(path.read_text(encoding="utf-8")), path.name) for path in records.glob("*registration*.json")]
    for record, name in sorted(registrations, key=lambda pair: (pair[0].get("reviewed_on", ""), pair[1])):  # they set outlet_type
        for entry in record.get("registered", []):
            value = entry.get("attributes_set", {}).get("outlet_type")
            if value and value != registry.UNKNOWN and typed.get(entry["outlet_id"], (None,))[0] != value:
                typed[entry["outlet_id"]] = (value, _basis_of(f"config/registry_review/{name}"), record["reviewed_on"],
                                               name, list(entry.get("evidence", [])))
    for identifier, stated in typed.items():
        found.setdefault((identifier, "outlet_type"), stated)
    return found


def build(registry_path: Path, *, require: Iterable[str] = ()) -> dict[str, Any]:
    """The table for the registry file at ``registry_path`` and the records in ``registry_review`` beside it.

    ``require`` names outlet ids that must have a row (the outlets table of a release, retired or renamed outlets included);
    one without a row refuses the whole table. A set value without a record is refused too.
    """
    path = Path(registry_path)
    content = path.read_bytes()
    loaded = registry.load_registry(path)
    assigned = _assigned(path.parent / "registry_review")
    rows = []
    for identifier, outlet in sorted(loaded.outlets.items()):
        if outlet["registration_status"] != "registered":
            continue
        values = {"outlet_type": outlet["outlet_type"], **registry.profile_of(outlet)}
        row: dict[str, str] = {"outlet_id": identifier, "country_id": outlet["country_id"]}
        for field in VALUE_FIELDS:
            value = values[field]
            unset = value == (registry.UNKNOWN if field == "outlet_type" else registry.DEFAULT_PROFILE[field])
            record = assigned.get((identifier, field))
            if not unset and (record is None or record[0] != value):
                raise OutletProfileError(f"{identifier}: {field}={value!r} is in the registry and no record assigns it")
            row.update({field: value, f"{field}_basis": "not_documented" if unset else record[1],
                        f"{field}_assigned_on": NOT_ASSIGNED if unset else record[2]})
        rows.append(row)
    missing = sorted(set(require) - {row["outlet_id"] for row in rows})
    if missing:
        raise OutletProfileError(f"no row for {len(missing)} required outlet id(s): {', '.join(missing)}")
    return {"schema": SCHEMA, "join_key": JOIN_KEY, "time_basis": TIME_BASIS, "columns": list(COLUMNS),
            "registry_sha256": sha256_bytes(content), "rows": rows}
