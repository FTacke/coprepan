"""The plan of the targeted intake in7-20261218-24h: derived from in5 and the qualification evaluations, validated, and the authorization names it by digest.

Offline: reads tracked files only.
"""
from __future__ import annotations

import datetime
import importlib.util
import json
from pathlib import Path

import pytest

from coprepan import candidate_filter, intake, policy as P, registry as R
from coprepan.canonical import record_json, sha256_bytes

CHECKOUT = Path(__file__).resolve().parents[1]
PLAN = CHECKOUT / "config" / "intake" / "plans" / "in7-20261218-24h.json"
RECORD = CHECKOUT / "config" / "intake" / "authorizations" / "2026-12-17_24h-targeted-wave-2.json"
BASE = CHECKOUT / "config" / "intake" / "plans" / "in5-20261214-72h.json"
EVALUATIONS = sorted((CHECKOUT / "docs" / "intake" / "qualification").glob("qa_evaluation_acq1-20261217T*.json"))
SPECIAL_STRATA = {"cu_cibercuba", "cu_diario_de_cuba", "mx_chiapas_paralelo", "pr_claridad"}
BLOCKED = {"bo_la_razon", "ni_la_prensa", "sv_la_prensa_grafica", "cu_5_de_septiembre", "cu_periodico26", "pa_panama_24_horas", "ve_analitica"}
HELD_SCIENTIFICALLY = {"cr_la_nacion", "co_el_nuevo_siglo"}


def _script():
    spec = importlib.util.spec_from_file_location("derive_intake_plan", CHECKOUT / "scripts" / "derive_intake_plan.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_plan_is_valid_against_the_registry_and_the_policy_and_leaves_out_what_the_record_says():
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    intake.validate_plan(plan, R.load_registry(CHECKOUT / "config" / "outlet_registry.json"), P.load_policy(), {})
    ids = {o["outlet_id"] for o in plan["outlets"]}
    assert not ids & (SPECIAL_STRATA | BLOCKED | HELD_SCIENTIFICALLY)
    assert {"cr_crhoy", "cr_delfino_cr", "cr_el_mundo", "cr_el_observador", "mx_noroeste", "sv_diario_el_mundo", "uy_el_telegrafo"} <= ids
    assert plan["controller"] == intake.CONTROLLER_5 and plan["budget"]["duration_seconds"] == 86400
    assert plan["budget"]["total_requests"] + 224 <= 8000 and plan["budget"]["requests_per_window"] == 8000     # 224: the qualification's transport requests


def test_deriving_again_gives_the_same_plan_and_the_record_names_its_digest():
    plan_bytes = PLAN.read_bytes()
    plan = json.loads(plan_bytes.decode("utf-8"))
    assert record_json(plan) == plan_bytes
    record = json.loads(RECORD.read_text(encoding="utf-8"))
    intake.check_authorization(record, plan, plan_path="config/intake/plans/in7-20261218-24h.json", policy_version=plan["policy_version"],
                               today=datetime.date(2026, 12, 17))
    module = _script()
    base_bytes = BASE.read_bytes()
    base = json.loads(base_bytes.decode("utf-8"))
    registry_bytes = (CHECKOUT / "config" / "outlet_registry.json").read_bytes()
    again = module.derive(
        base, base_path="config/intake/plans/in5-20261214-72h.json", intake_id=plan["intake_id"],
        evaluations=[json.loads(path.read_text(encoding="utf-8")) for path in EVALUATIONS],
        add=list(plan["derived_from"]["outlets_added"]) , drop=plan["derived_from"]["outlets_dropped"],
        overrides={name: plan["budget"].get(name) for name in module.BUDGET_ARGUMENTS},
        registry_document=R.load_registry(CHECKOUT / "config" / "outlet_registry.json"), policy=P.load_policy(),
        # the rules in force when in7 was derived (byte copy of config/candidate_rules.json at 1ebff1f, sha256 f982813c…): the plan is
        # frozen evidence, and a later rule (mx_noroeste, 2026-12-19) does not change how it was derived
        rules=candidate_filter.load_rules(CHECKOUT / "tests" / "fixtures" / "derive" / "candidate_rules_in7_2026-12-18.json"),
        registry_sha256=sha256_bytes(registry_bytes), base_sha256=sha256_bytes(base_bytes))
    assert again["outlets"] == plan["outlets"] and again["budget"] == plan["budget"] and again["totals"] == plan["totals"]


def test_a_plan_can_name_the_worker_controller_and_is_then_a_plan_of_its_own():
    """CPD-0065: ``--controller intake-controller/6`` changes only the controller (and so the plan's digest, which an authorisation names)."""
    module = _script()
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    base_bytes = BASE.read_bytes()
    registry_bytes = (CHECKOUT / "config" / "outlet_registry.json").read_bytes()
    registry_document = R.load_registry(CHECKOUT / "config" / "outlet_registry.json")

    def derived(controller):
        return module.derive(
            json.loads(base_bytes.decode("utf-8")), base_path="config/intake/plans/in5-20261214-72h.json", intake_id="in8-test", controller=controller,
            evaluations=[json.loads(path.read_text(encoding="utf-8")) for path in EVALUATIONS], add=list(plan["derived_from"]["outlets_added"]),
            drop=plan["derived_from"]["outlets_dropped"], overrides={name: plan["budget"].get(name) for name in module.BUDGET_ARGUMENTS},
            registry_document=registry_document, policy=P.load_policy(), rules=candidate_filter.load_rules(),
            registry_sha256=sha256_bytes(registry_bytes), base_sha256=sha256_bytes(base_bytes))

    kept, worker = derived(None), derived(intake.CONTROLLER_6)
    assert kept["controller"] == intake.CONTROLLER_5 and worker["controller"] == intake.CONTROLLER_6
    assert {k: v for k, v in worker.items() if k != "controller"} == {k: v for k, v in kept.items() if k != "controller"}
    intake.validate_plan(worker, registry_document, P.load_policy(), {})
    assert sha256_bytes(record_json(worker)) != sha256_bytes(record_json(kept))


def test_a_channel_that_was_not_shown_parsed_is_not_polled():
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    channels = {c["channel_id"] for o in plan["outlets"] for c in o["channels"]}
    assert "uy_el_telegrafo:ch:sitemap_index_q001" not in channels and "cr_crhoy:ch:rss_001" not in channels and "mx_noroeste:ch:rss_r003" not in channels


def test_a_channel_of_an_earlier_quarter_is_no_way_to_new_articles():
    past, as_of, date = _script().of_a_past_period, datetime.date(2027, 1, 4), datetime.date
    for url in ("https://x.test/archivo/2026/", "https://x.test/2026/11/", "https://x.test/2026/10/13/nacionales",
                "https://x.test/2026/11/page/26/"):
        assert past(url, as_of), url
        assert not past(url, date(2026, 12, 28)), url                  # still within the quarter it names
    for url in ("https://x.test/feed/", "https://x.test/sitemap_index.xml", "https://x.test/archivo/", "https://x.test/2027/",
                "https://x.test/n/20261013-nota"):
        assert not past(url, as_of), url


def test_an_address_with_an_impossible_date_names_no_period():
    assert _script().of_a_past_period("https://x.test/2026/02/31/", datetime.date(2027, 1, 4)) is False


def test_the_rhythm_of_a_window_is_set_by_name_and_stays_inside_the_budget():
    """A poll interval per channel and an item allowance per outlet; a name the plan does not have is refused."""
    module = _script()
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    outlets = json.loads(json.dumps(plan["outlets"]))
    first, channel = outlets[0]["outlet_id"], outlets[0]["channels"][0]["channel_id"]
    budget = intake.IntakeBudget(**plan["budget"])
    module.apply_rhythm(outlets, {channel: 43200}, {first: budget.item_requests_per_outlet})
    assert outlets[0]["channels"][0]["poll_seconds"] == 43200
    assert outlets[0]["allowance"]["item_requests"] == budget.item_requests_per_outlet
    changed = {**plan, "outlets": outlets}
    registry_document = R.load_registry(CHECKOUT / "config" / "outlet_registry.json")
    intake.validate_plan(changed, registry_document, P.load_policy(), {})
    for poll, allowance in (({"xx_none:ch:rss_001": 3600}, {}), ({}, {"xx_none": 1}), ({channel: 60}, {})):
        with pytest.raises(SystemExit):
            module.apply_rhythm(json.loads(json.dumps(plan["outlets"])), poll, allowance)
    module.apply_rhythm(outlets, {}, {first: budget.item_requests_per_outlet + 1})
    with pytest.raises(intake.IntakeStopped):
        intake.validate_plan({**plan, "outlets": outlets}, registry_document, P.load_policy(), {})


def test_every_plan_of_a_quarter_with_a_ceiling_is_derived_with_its_quota():
    """CPD-0092: the derivation adds the block, the target and the ceiling; a 2026 plan stays as it is."""
    module = _script()
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    assert module.apply_quota(CHECKOUT, plan, "2026-Q4") == plan
    quoted = module.apply_quota(CHECKOUT, plan, "2027-Q1")
    assert quoted["budget"]["target_body_words_per_country"] == 2_500_000
    assert quoted["budget"]["ceiling_body_words_per_country"] == 3_000_000
    assert quoted["quota"]["quarter"] == "2027-Q1" and quoted["quota"]["prior"]
    assert set(quoted["quota"]["prior"]) <= {o["outlet_id"] for o in quoted["outlets"]}
    intake.validate_plan(quoted, R.load_registry(CHECKOUT / "config" / "outlet_registry.json"), P.load_policy(), {})
