"""The outlet feature table ``coprepan-outlet-profile/v2`` (CPD-0080). No request."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from coprepan import outlet_feature_table as T
from coprepan import outlet_profile as OP
from coprepan.canonical import record_json, sha256_bytes

REPO = Path(__file__).resolve().parents[1]
REGISTRY = REPO / "config" / "outlet_registry.json"
TRACKED = REPO / "config" / "outlet_profiles"


def registry_ids(path: Path = REGISTRY) -> list[str]:
    outlets = json.loads(path.read_text(encoding="utf-8"))["outlets"]
    return sorted(o["outlet_id"] for o in (outlets.values() if isinstance(outlets, dict) else outlets))


def check(table: dict) -> None:
    for row in table["rows"]:
        assert set(row["features"]) == set(T.FIELDS)
        for field, cell in row["features"].items():
            where = (row["outlet_id"], field)
            assert cell["valid_from"] == cell["valid_to"] == "unknown", where
            if cell["status"] in T.UNKNOWN_STATUSES:
                assert cell["value"] in ("unknown", "unverified", "none_recorded") and not cell["evidence"], where
                continue
            assert cell["status"] == T.STATUS_BY_BASIS[cell["basis"]] and cell["assigned_on"] != OP.NOT_ASSIGNED, where
            assert cell["evidence"], where
            for item in cell["evidence"]:
                assert (REPO / item["record"]).is_file() and item["source"] and (item.get("claim") or item.get("quote")), where


def covers(path: Path, registry_path: Path) -> None:
    """A tracked table covers its own registry state exactly once; outlets added later are simply not in it."""
    table = json.loads(path.read_text(encoding="utf-8"))
    assert path.name == f"coprepan-outlet-profile-v2_{table['registry_sha256']}_{table['table_version']}.json"
    ids = [row["outlet_id"] for row in table["rows"]]
    assert len(ids) == len(set(ids))
    check(table)
    if table["registry_sha256"] == sha256_bytes(registry_path.read_bytes()):
        assert ids == registry_ids(registry_path) and path.read_bytes() == record_json(T.build(registry_path))
    else:
        assert set(ids) <= set(registry_ids(registry_path))        # an outlet_id is permanent


def test_every_registry_outlet_exactly_once_and_every_value_names_its_evidence():
    table = T.build(REGISTRY)
    assert [row["outlet_id"] for row in table["rows"]] == registry_ids()
    check(table)


def test_the_tracked_table_covers_the_registry_state_it_names():
    files = list(TRACKED.glob("coprepan-outlet-profile-v2_*.json"))
    assert files
    for path in files:
        covers(path, REGISTRY)


def test_an_outlet_registered_later_is_not_covered_and_reads_unknown(tmp_path):
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    later = json.loads(json.dumps(next(o for o in registry["outlets"] if o["outlet_id"] == "ar_clarin")))
    later.update(outlet_id="mx_later_outlet", country_id="mx", channels=[], legacy_aliases=[])
    later["url_rules"]["version"] = "mx_later_outlet-url-rules/v1"
    registry["outlets"].append(later)
    changed = tmp_path / "outlet_registry.json"
    changed.write_text(json.dumps(registry), encoding="utf-8")
    path = next(TRACKED.glob("coprepan-outlet-profile-v2_*.json"))
    covers(path, changed)
    table = json.loads(path.read_text(encoding="utf-8"))
    for field in T.FIELDS:
        cell = T.cell(table, "mx_later_outlet", field)
        assert (cell["value"], cell["status"], cell["evidence"]) == ("unknown", T.NOT_COVERED, [])
    assert T.cell(table, "pr_claridad", "weekly_press")["value"] == "yes"


def test_the_supplement_changes_neither_the_registry_nor_the_v1_table():
    table = T.build(REGISTRY)
    v1 = {row["outlet_id"]: row for row in OP.build(REGISTRY)["rows"]}
    added = 0
    for row in table["rows"]:
        for field, cell in row["features"].items():
            if cell["status"] not in T.UNKNOWN_STATUSES and not cell["in_registry"]:
                added += 1
                assert v1[row["outlet_id"]][field] in ("unverified", "unknown")
            elif row["outlet_id"] in v1:
                assert v1[row["outlet_id"]][field] == cell["value"]
    assert added


@pytest.mark.parametrize("change, message", [
    (lambda entry: entry["evidence"][0].update(quote="not what the research says"), "quote is not in"),
    (lambda entry: entry["values"].update(media_type="magazine"), "not an evidenced value"),
    (lambda entry: entry.update(evidence=[]), "not an evidenced value"),
])
def test_a_supplement_value_without_its_evidence_refuses_the_table(tmp_path, change, message):
    shutil.copytree(REPO / "config", tmp_path / "config")
    path = tmp_path / "config" / "registry_review" / T.SUPPLEMENT
    record = json.loads(path.read_text(encoding="utf-8"))
    change(record["assignments"][0])
    path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(OP.OutletProfileError, match=message):
        T.build(tmp_path / "config" / "outlet_registry.json")
