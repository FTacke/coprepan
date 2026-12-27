"""Assign the structural editorial profile of registered outlets (gate O-11; CPD-0064, CPD-0080).

The profile (``editorial_profile``: regional general daily, exile press, weekly press, admission condition) is metadata so
that a study can include or exclude a kind of outlet. It changes no rule, admits nothing and lifts no hold. An assignment
record (``coprepan-registry-profile-assignment/v1``) names the outlet, the values and the evidence of each; nothing else in
the registry is touched.

An assignment may name a part of the profile. It fills a value that is absent or ``unverified`` (for ``admission_condition``:
``none_recorded``). A value that is already set is never changed or withdrawn here: that is a new, explicit decision.

    python scripts/assign_outlet_profiles.py --assignment <file> --approved-by "<name>" [--write]

Without ``--write`` it is a dry run. With it, the registry, the record (with the digests) and the generated review package are
written; a record is written once.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any, Mapping

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import registry, registry_review  # noqa: E402
from coprepan.canonical import record_json, sha256_bytes  # noqa: E402

ASSIGNMENT_SCHEMA = "coprepan-registry-profile-assignment/v1"
_ENTRY_KEYS = {"outlet_id", "profile", "evidence"}
_BASE_PROFILE = {key: registry.DEFAULT_PROFILE[key] for key in (*registry.PROFILE_FLAG_FIELDS, "admission_condition")}


class AssignmentError(ValueError):
    """The assignment cannot be applied to this registry as it stands."""


def apply(assignment: Mapping[str, Any], registry_document: Mapping[str, Any], *, approved_by: str, approved_on: str) -> dict[str, Any]:
    """Pure: the registry after the assignment, validated, and the record. Raises instead of guessing."""
    if assignment.get("schema") != ASSIGNMENT_SCHEMA or assignment.get("gate") != "O-11" or not assignment.get("assignments"):
        raise AssignmentError(f"not a {ASSIGNMENT_SCHEMA} for gate O-11 with at least one assignment")
    if not approved_by.strip():
        raise AssignmentError("an assignment names who approved it")
    new_registry = copy.deepcopy(dict(registry_document))
    outlets = {outlet["outlet_id"]: outlet for outlet in new_registry["outlets"]}
    seen: set[str] = set()
    for entry in assignment["assignments"]:
        if set(entry) != _ENTRY_KEYS:
            raise AssignmentError(f"an assignment entry has exactly {sorted(_ENTRY_KEYS)}")
        identifier = entry["outlet_id"]
        outlet = outlets.get(identifier)
        if outlet is None or outlet["registration_status"] != "registered" or identifier in seen:
            raise AssignmentError(f"{identifier}: a profile is assigned to a registered outlet, once per record")
        seen.add(identifier)
        if not entry["evidence"] or not all(item.get("claim") and item.get("how") and item.get("source") for item in entry["evidence"]):
            raise AssignmentError(f"{identifier}: an assignment states its evidence (claim, how, source)")
        outlet["editorial_profile"] = _filled(identifier, outlet.get("editorial_profile"), entry["profile"])
    registry.validate_registry(new_registry)          # fails closed on an unknown value
    record = {**assignment, "reviewed_on": approved_on,
              "authority": f"approved by {approved_by.strip()}; assignment {assignment['prepared_on']} prepared by an agent run ({assignment.get('decision', 'CPD-0064')})",
              "registry_sha256_before": sha256_bytes(record_json(dict(registry_document))),
              "registry_sha256_after": sha256_bytes(record_json(new_registry))}
    return {"registry": new_registry, "record": record}


def _filled(identifier: str, held: Mapping[str, str] | None, given: Mapping[str, Any]) -> dict[str, Any]:
    """The profile after filling ``held`` with ``given``; refuses to change a set value or to change nothing."""
    merged = dict(held) if held is not None else dict(_BASE_PROFILE)
    for key, value in given.items():
        current = merged.get(key, registry.DEFAULT_PROFILE.get(key))
        if current != value and key in registry.DEFAULT_PROFILE and current != registry.DEFAULT_PROFILE[key]:
            raise AssignmentError(f"{identifier}: {key} is {current!r}; a set value is not changed by an assignment")
        merged[key] = value
    if held is not None and all(merged[key] == held.get(key, registry.DEFAULT_PROFILE.get(key)) for key in merged):
        raise AssignmentError(f"{identifier}: the assignment fills nothing")
    return merged


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--assignment", type=Path, required=True)
    parser.add_argument("--approved-by", required=True)
    parser.add_argument("--repository", type=Path, default=REPOSITORY)
    parser.add_argument("--write", action="store_true")
    arguments = parser.parse_args(argv)
    config = arguments.repository / "config"
    assignment = json.loads(arguments.assignment.read_text(encoding="utf-8"))
    today = date.today().isoformat()
    result = apply(assignment, json.loads((config / "outlet_registry.json").read_text(encoding="utf-8")), approved_by=arguments.approved_by, approved_on=today)
    record_path = config / "registry_review" / f"{assignment['record_stem']}_profile_assignment_{today}.json"
    if arguments.write:
        if record_path.exists():
            raise AssignmentError(f"{record_path.name} exists: an assignment record is written once")
        (config / "outlet_registry.json").write_bytes(record_json(result["registry"]))
        record_path.write_bytes(record_json(result["record"]))
        registry_review.write_package(config / "outlet_registry.json", config / "registry_review" / "outlet_review_package.json",
                                      arguments.repository / "docs" / "corpus_supply" / "REGISTRY_REVIEW_PACKAGE.md")
    print(json.dumps({"assigned": [e["outlet_id"] for e in assignment["assignments"]], "record": record_path.name, "written": bool(arguments.write)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
