"""The registration proposal of the first source qualification (2026-12-17): a proposal, applied in memory only.

Held here: it is written for the registry as it stands (digest), it validates against the registry, the policy and the
candidate rules, it names no outlet under a hold, every channel it adds is an evidenced address on the outlet's own
origin host, and regional orientation arrives as the free-text registry attributes ``scope`` and ``region`` (never as a
profile). Nothing is written: ``apply`` is pure, and once the proposal has been applied the tests skip.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from urllib.parse import urlsplit

import pytest

REPO = Path(__file__).resolve().parents[1]
PROPOSAL = REPO / "config" / "registry_review" / "qa_proposal_2026-12-17.json"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def applier():
    spec = importlib.util.spec_from_file_location("apply_registration_proposal_qa", REPO / "scripts" / "apply_registration_proposal.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def host(address: str) -> str:
    name = (urlsplit(address).hostname or "").lower()
    return name[4:] if name.startswith("www.") else name


def untouched() -> bool:
    registry = {o["outlet_id"]: o for o in load(REPO / "config" / "outlet_registry.json")["outlets"]}
    proposal = load(PROPOSAL)
    return (all(e["outlet_id"] not in registry for e in proposal["new_outlets"])
            and all(registry.get(e["outlet_id"], {}).get("registration_status") == "proposed" for e in proposal["proposed"]))


def test_the_proposal_is_well_formed_and_names_no_held_outlet():
    proposal = load(PROPOSAL)
    assert proposal["schema"] == "coprepan-registry-registration-proposal/v1" and proposal["gate"] == "O-11"
    entries = [*proposal["proposed"], *proposal["new_outlets"]]
    assert len(entries) == 14 and len({e["outlet_id"] for e in entries}) == 14
    ready = load(REPO / "config" / "intake" / "intake_readiness_2026-10-10.1.json")
    held = {host(u) for u in [*ready["held_origins"], *ready["held_urls"]]}
    scientific = {h["outlet_id"] for h in load(REPO / "config" / "monitoring" / "source_holds.json")["holds"]}
    assert proposal["candidate_rules"] == {}                                    # no rule is guessed: it is written from preserved bytes
    for e in entries:
        assert e["outlet_id"] not in scientific
        assert not ({host(o) for o in e["web_origins"]} & held)
        assert e["evidence"] and all(i["source"] and i["how"] for i in e["evidence"])
        assert e["attributes_set"]["timezone"] != "unknown" and e["judgements_for_the_reviewer"]
        assert len(e["new_channels"]) <= 4 and e["channels_disabled_for_the_canary"] == []
        origins = {host(o) for o in e["web_origins"]}
        for c in e["new_channels"]:
            assert host(c["url"]) in origins, (e["outlet_id"], c["url"])         # only the outlet's own host
        assert set(c["channel_id"] for c in e["new_channels"]) <= set(e["channel_order"])
    # regional orientation: free-text registry attributes, never a profile or an outlet type
    for e in entries:
        assert set(e["attributes_set"]) <= {"same_outlet_basis", "timezone", "scope", "region"}
        assert not ({"scope", "region"} & set(e["attributes_left_unknown"]) & set(e["attributes_set"]))
    by_id = {e["outlet_id"]: e for e in entries}
    assert by_id["uy_el_telegrafo"]["attributes_set"]["scope"] == "regional" and by_id["uy_el_telegrafo"]["attributes_set"]["region"] == "Paysandú"
    assert by_id["mx_noroeste"]["attributes_set"]["region"].startswith("Sinaloa")


def test_applied_in_memory_the_proposal_validates_against_the_registry_the_policy_and_the_rules():
    if not untouched():
        pytest.skip("the proposal has been applied")
    proposal = load(PROPOSAL)
    documents = [load(REPO / "config" / name) for name in ("outlet_registry.json", "candidate_rules.json", "acquisition_policy.json")]
    result = applier().apply(proposal, *documents, approved_by="a test", approved_on="2026-12-17")
    registered = {e["outlet_id"] for e in result["record"]["registered"]}
    assert registered == {e["outlet_id"] for e in [*proposal["proposed"], *proposal["new_outlets"]]}
    rows = {o["outlet_id"]: o for o in result["registry"]["outlets"]}
    assert all(rows[i]["registration_status"] == "registered" for i in registered)
    assert rows["uy_diario_cambio"]["scope"] == "regional" and rows["uy_diario_cambio"]["region"] == "Salto"
    assert rows["bo_la_razon"]["web_origins"][0] == "https://www.la-razon.com"            # an origin is added, never dropped
    assert result["policy"]["disabled_channels"] == documents[2]["disabled_channels"]    # no channel is disabled by it
    assert result["candidate_rules"] == documents[1]                                    # and no allow rule is added
    assert len(result["registry"]["outlets"]) == len(documents[0]["outlets"]) + len(proposal["new_outlets"])
