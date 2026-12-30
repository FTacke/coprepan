"""The quota of a plan in ``intake-controller/5`` (CPD-0092). Offline: two loopback outlets of two countries (uy, es), a clock
that does not wait; the quarter of the bench is 2026-Q4."""

from __future__ import annotations

import json
from datetime import timedelta

import pytest

from coprepan import http_acquisition, intake as I, intake_adaptive as IA, quota
from support_http import Response
from test_adaptive_intake import BEFORE, NEW, budget, put_stock
from test_canary_findings import OTHER_OUTLET, OTHER_WWW, OUTLET, WWW, two_outlets
from test_intake_interleaved import HTML, PAGE, T0, Bench, paced_policy, plan_of, sites  # noqa: F401  (sites: the fixture)
from test_quarter_intake import Killed, paths, selection, serve

ITEMS = 40
SEED = "coprepan/2026-Q4/quota-sampling/1"


def quota_bench(tmp_path, first, second, *, items_per_day=100, target=1_660_000, ceiling=3_000_000, name=None, **changes):
    """With nothing observed yet, an outlet's supply is its prior: ``items_per_day`` x 400 words; a day's budget is
    ``target`` / 83 (the days left on 2026-10-10)."""
    plan = plan_of(controller=I.CONTROLLER_5, budget=budget(target_body_words_per_country=target, ceiling_body_words_per_country=ceiling, **changes))
    plan["quota"] = quota.make_block("2026-Q4", {o: {"items_per_day": items_per_day, "words_per_item": 400} for o in (OUTLET, OTHER_OUTLET)})
    b = Bench(tmp_path, first, second, plan)
    if name:                                                    # a further window on the same workspace
        b.plan = {**plan, "intake_id": name}
        b.state_dir = b.workspace.root / "intake" / name
    return b


def after(b, previous, hours=0.0):
    """``b`` goes on where ``previous``'s clock stands."""
    b.clock = type(previous.clock)(previous.clock() + timedelta(hours=hours))
    b.environment.clock, b.environment.sleep = b.clock, b.clock.sleep
    return b


def candidates(b, outlet):
    rows = http_acquisition.discovery_tables(b.workspace).candidates
    return {row["fetch_url"].rsplit("/", 1)[-1]: identifier for identifier, row in rows.items() if row["outlet_id"] == outlet}


def sample(b, outlet, rate):
    return sorted(path for path, identifier in candidates(b, outlet).items() if quota.u(SEED, identifier) < rate)


def rates_file(b, day="2026-10-10"):
    return quota.rates_directory(b.workspace.root, "2026-Q4") / f"{day}.json"


def many(prefix, at=NEW):
    return [(f"/{prefix}{k}", at) for k in range(ITEMS)]


def test_a_listed_article_that_was_not_asked_is_due_in_a_later_window_only_with_date_evidence(tmp_path, sites):
    """What the sampling rests on -- and where it does not hold (CPD-0092): a candidate known only from being newly listed
    is not askable any more once the intake that listed it has ended."""
    first, second = sites
    listed = [("/a1", BEFORE), ("/2026/10/a2", None)]
    serve(first, WWW, "a", listed, listed + [("/a3", None)])
    first.routes["/2026/10/a2"] = Response(200, HTML, PAGE.format(n=2).encode())
    serve(second, OTHER_WWW, "b", [])
    plan = plan_of(controller=I.CONTROLLER_5, budget=budget(duration_seconds=2 * 3600 + 120),
                   allowances={o: {"items_per_cycle": 0, "item_requests_per_hour": 0, "item_requests": 0} for o in (OUTLET, OTHER_OUTLET)})
    one = Bench(tmp_path, first, second, plan)
    put_stock(one, {})
    state = one.run()
    assert paths(one, OUTLET) == [] and state["adaptive"]["left"][OUTLET] == {"new": 0, "backlog": 1, "clarify": 2}
    two = after(Bench(tmp_path, first, second, {**plan_of(controller=I.CONTROLLER_5, budget=budget()), "intake_id": "second-window"}), one, hours=1)
    two.state_dir = two.workspace.root / "intake" / "second-window"
    put_stock(two, {}, at=two.clock())
    state = two.run()
    assert sorted(paths(two, OUTLET)) == ["a1", "a2"]           # dated, and a month in the path: still due
    assert state["adaptive"]["cycles"][0]["classes"]["UNKNOWN"] == 1 and "a3" not in paths(two, OUTLET)      # undated: gone


def test_a_plan_with_a_quota_asks_exactly_the_sample_and_records_the_rate(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", many("a"))
    serve(second, OTHER_WWW, "b", many("b", BEFORE))              # backlog is sampled the same way
    b = quota_bench(tmp_path, first, second)
    put_stock(b, {})
    state = b.run()
    record = json.loads(rates_file(b).read_text(encoding="utf-8"))
    assert {r["rate"] for r in record["outlets"].values()} == {0.5} and record["made_by"] == "in3-test"
    assert record["countries"]["uy"]["state"] == quota.SAMPLED and record["countries"]["uy"]["budget"] == 20_000
    for outlet in (OUTLET, OTHER_OUTLET):
        assert len(candidates(b, outlet)) == ITEMS and sorted(paths(b, outlet)) == sample(b, outlet, 0.5)
        assert 8 <= len(paths(b, outlet)) <= 32
    for row in selection(b):
        assert row["quota"] == {"epoch": "2026-10-10", "rate": 0.5, "u": round(quota.u(SEED, row["candidate_id"]), 8)}
    cycle = state["adaptive"]["cycles"][0]
    assert cycle["quota"]["not_asked"]["not_sampled"] == 2 * ITEMS - len(paths(b))
    receipt = I.finalize(b.plan, b.state_dir, b.environment)
    assert receipt["verification"]["status"] == "PASS", receipt["verification"]["checks"]


def test_a_restart_and_a_second_window_of_the_day_read_the_same_rates_and_ask_the_same_articles(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", many("a", BEFORE))
    serve(second, OTHER_WWW, "b", many("b", BEFORE))
    dying = quota_bench(tmp_path, first, second)
    put_stock(dying, {})

    def kill():
        if len(dying.items()) >= 3:
            raise Killed()
    dying.environment.still_permitted = kill
    with pytest.raises(Killed):
        dying.run()
    written = rates_file(dying).read_bytes()
    again = after(quota_bench(tmp_path, first, second), dying)
    I.run(again.plan, again.state_dir, again.environment)
    assert rates_file(again).read_bytes() == written
    for outlet in (OUTLET, OTHER_OUTLET):
        assert sorted(paths(again, outlet)) == sample(again, outlet, 0.5)              # each once, and no other
    asked = len(again.items())
    later = after(quota_bench(tmp_path, first, second, name="second-window", target=830_000), again, hours=1)
    put_stock(later, {}, at=later.clock())
    later.run()
    assert rates_file(later).read_bytes() == written and len(later.items()) == asked    # the day is decided; nothing twice


def test_at_the_ceiling_no_article_is_started_polls_go_on_and_the_items_stay_due(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", many("a"))
    serve(second, OTHER_WWW, "b", many("b"))
    b = quota_bench(tmp_path, first, second, items_per_day=0.5, target=100_000, ceiling=100_000, duration_seconds=2 * 3600 + 120)
    put_stock(b, {("uy", OUTLET): 69_000})                        # brake at 70,000; an article is expected to give 400
    state = b.run()
    assert len(paths(b, OUTLET)) == 3 and len(paths(b, OTHER_OUTLET)) == ITEMS
    assert [c["quota"][quota.HELD_BY_CEILING] for c in state["adaptive"]["cycles"][:2]] == [["uy"], ["uy"]]
    assert state["adaptive"]["left"][OUTLET]["new"] == ITEMS - 3 and "held by the ceiling" in (b.state_dir / I.LOG_FILE).read_text(encoding="utf-8")
    assert set(state["channel_last_poll"]) == {c["channel_id"] for o in b.plan["outlets"] for c in o["channels"]}
    assert max(state["channel_last_poll"].values()) > state["started_at_utc"][:11] + "12:59"       # still polled in the later cycle


def test_a_stock_that_is_not_current_raises_no_rate(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", many("a"))
    serve(second, OTHER_WWW, "b", [])
    b = quota_bench(tmp_path, first, second)
    put_stock(b, {}, at=T0 - timedelta(days=2))
    yesterday = (T0 - timedelta(days=1)).date().isoformat()
    quota.RateBook(quota.rates_directory(b.workspace.root, "2026-Q4")).write(
        {"epoch": yesterday, "countries": {}, "outlets": {OUTLET: {"rate": 0.1}}})
    b.run()
    record = json.loads(rates_file(b).read_text(encoding="utf-8"))
    assert record["stock"]["status"] == "STALE" and record["outlets"][OUTLET]["rate"] == 0.1
    assert record["outlets"][OTHER_OUTLET]["rate"] == 0.5                                    # none on record: as computed
    assert sorted(paths(b, OUTLET)) == sample(b, OUTLET, 0.1)


def test_a_quota_of_another_quarter_asks_nothing_and_writes_no_rates(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", many("a"))
    serve(second, OTHER_WWW, "b", [])
    b = quota_bench(tmp_path, first, second)
    b.plan["quota"] = quota.make_block("2027-Q1", {})
    put_stock(b, {})
    state = b.run()
    assert paths(b) == [] and not (b.workspace.root / "sampling").exists() and state["channel_last_poll"]
    assert state["adaptive"]["cycles"][0]["quota"]["not_asked"] == {"another_quarter": ITEMS}


def test_the_listings_of_the_last_days_and_the_answers_are_what_the_supply_is_made_of(tmp_path, sites):
    first, second = sites
    listed = [("/a1", BEFORE), ("/a2", NEW), ("/a0", None)]         # undated in the first reading: an old stock, not supply
    serve(first, WWW, "a", listed, listed + [("/a3", None)])        # undated and newly listed: supply
    serve(second, OTHER_WWW, "b", [])
    b = quota_bench(tmp_path, first, second, items_per_day=1, duration_seconds=2 * 3600 + 120)
    put_stock(b, {})
    b.run()
    loaded = I._held_evidence(b.environment, None)
    day = T0.date() + timedelta(days=1)
    counts = IA.listing_counts(b.environment, b.plan["outlets"], loaded, day, "2026-Q4")
    assert counts == {OUTLET: (3, 1), OTHER_OUTLET: (0, 0)}
    assert IA.listing_counts(b.environment, b.plan["outlets"], loaded, day + timedelta(days=30), "2026-Q4")[OUTLET] == (0, 0)


def test_the_answered_share_needs_enough_answers_and_counts_only_what_a_server_said():
    def row(status, outlet="x_one"):
        return {"event": "FINISHED", "fetch_kind": "item", "candidate_id": f"{outlet}:cand:1", "result": {"status": status} if status else {}}
    rows = [row(404)] * 30 + [row(200)] * 40 + [row(304)] * 5 + [row(503)] * 5 + [row(None)] * 9 + [row(500, "x_two")] * 19
    assert IA.answered_shares(rows) == {"x_one": 45 / 50}                       # the last 50; x_two has too few


def test_a_plan_states_a_ceiling_exactly_where_it_is_enforced():
    def check(plan):
        I.validate_plan(plan, two_outlets(), paced_policy(), {})
    plan = plan_of(controller=I.CONTROLLER_5, budget=budget(ceiling_body_words_per_country=3_000_000))
    block = quota.make_block("2027-Q1", {})
    with pytest.raises(I.IntakeStopped, match="only with a quota block"):
        check(plan)
    check({**plan, "quota": block})
    check(plan_of(controller=I.CONTROLLER_5, budget=budget()))                  # without either: as before
    assert "ceiling_body_words_per_country" not in budget().as_record()
    with pytest.raises(I.IntakeStopped, match="at least its target"):
        check({**plan_of(controller=I.CONTROLLER_5, budget=budget()), "quota": block})
    with pytest.raises(I.IntakeStopped, match="3000000 words"):
        check({**plan_of(controller=I.CONTROLLER_5, budget=budget(ceiling_body_words_per_country=3_000_001)), "quota": block})
    with pytest.raises(I.IntakeStopped, match="has no quota"):
        check({**plan_of(controller=I.CONTROLLER_4, budget=budget(limit_window_seconds=0, requests_per_window=0,
                                                                target_body_words_per_country=0)), "quota": block})
    with pytest.raises(I.IntakeStopped, match="quota:"):
        check({**plan, "quota": {**block, "seed": ""}})
