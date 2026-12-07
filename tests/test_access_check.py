"""The bounded real access check (CPD-0054): allow rules, budgets, judging rules and the pinned authorisation. No network."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "scripts"))
import access_check as A  # noqa: E402

RECORD = REPOSITORY / "config" / "access_checks" / "2026-12-07_authorization.json"


def test_the_authorisation_pins_its_plan_and_stays_inside_the_brief():
    record = json.loads(RECORD.read_text(encoding="utf-8"))
    plan_bytes = (REPOSITORY / record["plan"]).read_bytes()
    assert hashlib.sha256(plan_bytes).hexdigest() == record["plan_sha256"]
    plan = json.loads(plan_bytes)
    assert tuple(plan["outlets"]) == A.OUTLETS and len(plan["pages"]) <= record["limits"]["article_navigations_total"] <= 30
    assert max(sum(p["outlet_id"] == o for p in plan["pages"]) for o in A.OUTLETS) <= 6
    assert A.BUDGET["transport_requests"] <= record["limits"]["transport_requests_total"] <= 300
    assert A.BUDGET["issue_stop_total"] < A.BUDGET["transport_requests"] and A.BUDGET["block_seconds"] <= 1800
    assert A.BUDGET["seconds_between_loads_of_one_outlet"] >= 20
    assert "url" not in json.dumps([{k for k in p if k != "url_sha256"} for p in plan["pages"]], default=list)


@pytest.mark.parametrize("host,kind,expected", [
    ("www.elmundo.es", "document", True), ("e01-elmundo.uecdn.es", "script", True), ("experience.piano.io", "script", True),
    ("www.googletagmanager.com", "script", True), ("securepubads.g.doubleclick.net", "script", False), ("www.elmundo.es", "image", False),
    ("elmundo.es.example.org", "script", False), ("", "document", False)])
def test_only_publisher_wall_consent_and_tag_manager_hosts_are_sent_to(host, kind, expected):
    assert A.host_allowed("es_el_mundo", host, kind) is expected


def test_the_budget_stops_before_the_limit_and_counts_by_outlet():
    counter = A.Counter300()
    for n in range(A.BUDGET["issue_stop_per_outlet"]):
        assert counter.may_issue("ar_perfil")
        counter.sent("ar_perfil", f"https://www.perfil.com/{n}", "script", "sent")
    assert not counter.may_issue("ar_perfil") and counter.may_issue("co_semana")
    counter.refused("co_semana", "https://ads.example/x", "script", "rule")
    assert counter.total == A.BUDGET["issue_stop_per_outlet"]


@pytest.mark.parametrize("kwargs,expected", [
    (dict(loaded=True, visible=1.0, delivered=1.0, wall_phrase=False, covering_dialog=False), "free_complete"),
    (dict(loaded=True, visible=0.95, delivered=1.0, wall_phrase=True, covering_dialog=False), "free_complete"),
    (dict(loaded=True, visible=0.1, delivered=1.0, wall_phrase=False, covering_dialog=False), "walled"),
    (dict(loaded=True, visible=0.2, delivered=0.2, wall_phrase=True, covering_dialog=False), "walled"),
    (dict(loaded=True, visible=1.0, delivered=1.0, wall_phrase=False, covering_dialog=True), "walled"),
    (dict(loaded=True, visible=0.2, delivered=0.2, wall_phrase=False, covering_dialog=False), "unresolved"),
    (dict(loaded=True, visible=0.7, delivered=1.0, wall_phrase=False, covering_dialog=False), "unresolved"),
    (dict(loaded=False, visible=None, delivered=None, wall_phrase=False, covering_dialog=False), "not_loaded")])
def test_the_page_rule(kwargs, expected):
    assert A.classify_page(**kwargs) == expected


def test_the_outlet_rule_needs_two_loaded_not_free_pages():
    page = lambda c, d="not_free": {"class": c, "declared": d}  # noqa: E731
    assert A.outlet_verdict([page("free_complete"), page("free_complete"), page("walled", "free")]) == "declaration_not_a_restriction"
    assert A.outlet_verdict([page("walled"), page("walled")]) == "effective_paywall"
    assert A.outlet_verdict([page("free_complete"), page("free_complete"), page("walled")]) == "metered_or_mixed"
    assert A.outlet_verdict([page("free_complete"), page("not_loaded")]) == "unresolved"


def test_a_covering_consent_dialog_is_not_a_wall():
    wall, consent = A.covering_dialogs([{"text": "Usamos cookies. Hazte suscriptor sin publicidad", "close": False}])
    assert (wall, consent) == (False, True)
    assert A.covering_dialogs([{"text": "Suscríbete para continuar", "close": False}]) == (True, False)
    assert A.covering_dialogs([{"text": "Suscríbete", "close": True}]) == (False, False)
