"""intake-controller/4 (CPD-0056): the quarter scope, the tiers, the dynamic budget and the hard ceilings. Offline: two loopback
outlets (test_intake_interleaved's bench), a clock that does not wait."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

import pytest

from coprepan import acquisition, canary_driver as D, intake as I, quarter_intake as QI
from support_http import Response
from test_canary_findings import OTHER_OUTLET, OTHER_WWW, OUTLET, WWW
from test_intake_interleaved import HTML, PAGE, T0, Bench, plan_of, sites  # noqa: F401  (sites: the fixture)

OLD_QUARTER = T0.replace(month=8, day=15)        # 2026-Q3
BACKLOG_DAY = T0 - timedelta(days=5)             # 2026-Q4, not new
FRESH = T0 - timedelta(hours=2)                  # new


def feed(origin, entries):
    """entries: (path, publication instant or None)."""
    body = "".join(f"<item><link>{origin}{path}</link>" + (f"<pubDate>{format_datetime(at)}</pubDate>" if at else "") + "</item>"
                   for path, at in entries)
    return Response(200, [("Content-Type", "application/rss+xml")], f'<rss version="2.0"><channel>{body}</channel></rss>'.encode())


def serve(site, origin, prefix, *polls):
    site.routes.update({"/robots.txt": Response(200, [("Content-Type", "text/plain")], b"User-agent: *\nDisallow:\n"),
                        "/rss.xml": [feed(origin, entries) for entries in polls]})
    site.routes.update({f"/{prefix}{n}": Response(200, HTML, PAGE.format(n=n).encode()) for n in range(80)})


def budget(**changes):
    base = dict(duration_seconds=3 * 3600, cycle_seconds=3600, item_requests_per_outlet=700, item_requests_per_outlet_hour=30,
                item_requests_per_origin=800, total_requests=8000, items_per_outlet_cycle=30, backlog_items_per_outlet_cycle=30,
                transport_requests_per_outlet=900, transport_requests_per_origin=1000, expected_new_items_per_cycle=2,
                clarification_items_per_outlet_cycle=2)
    return I.IntakeBudget(**{**base, **changes})


def bench(tmp_path, first, second, **changes):
    return Bench(tmp_path, first, second, plan_of(controller=I.CONTROLLER_4, budget=budget(**changes)))


def paths(b, outlet=None):
    return [r["request"]["requested_url"].split("/")[-1] for r in b.items() if outlet is None or r["outlet_id"] == outlet]


def selection(b):
    path = b.state_dir / I.SELECTION_FILE
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def test_only_the_current_quarter_is_requested_and_new_articles_come_first(tmp_path, sites):
    first, second = sites
    entries = [("/a1", BACKLOG_DAY), ("/a2", OLD_QUARTER), ("/a3", FRESH), ("/a4", None), ("/a5", FRESH - timedelta(minutes=10))]
    serve(first, WWW, "a", entries)
    serve(second, OTHER_WWW, "b", [("/b1", OLD_QUARTER), ("/b2", BACKLOG_DAY)])
    b = bench(tmp_path, first, second, duration_seconds=3600 + 120)
    b.run()
    got = paths(b, OUTLET)
    assert got == ["a3", "a5", "a1"]                       # new, newest first; then the quarter's backlog
    assert paths(b, OTHER_OUTLET) == ["b2"]                # an earlier quarter is never asked; an undated stock entry neither
    rows = selection(b)
    assert {r["tier"] for r in rows} == {QI.NEW, QI.BACKLOG}
    assert all(r["quarter_scope"]["quarter"] == "2026-Q4" and r["quarter_scope"]["class"] == "CURRENT" for r in rows)
    runs = list((b.workspace.root / "runs").rglob("*.json"))
    assert any("quarter-scope/1" in p.read_text(encoding="utf-8") for p in runs)        # the scope in force is on the run record


def test_unused_capacity_goes_where_there_is_more_and_the_hourly_limit_keeps_what_is_left_due(tmp_path, sites):
    first, second = sites
    many = [(f"/a{k}", FRESH - timedelta(minutes=k)) for k in range(25)]
    serve(first, WWW, "a", many)
    serve(second, OTHER_WWW, "b", [("/b1", FRESH), ("/b2", FRESH)])
    b = bench(tmp_path, first, second, item_requests_per_outlet_hour=10, items_per_outlet_cycle=10, backlog_items_per_outlet_cycle=10)
    b.run()
    a, bb = paths(b, OUTLET), paths(b, OTHER_OUTLET)
    assert len(bb) == 2
    assert len(a) == len(set(a)) and len(a) == 25          # 10 an hour over three hours: nothing lost, nothing twice
    records = b.items()
    hours = {}
    for r in records:
        if r["outlet_id"] == OUTLET:
            hours.setdefault(r["fetch_started_at"][:13], 0)
            hours[r["fetch_started_at"][:13]] += 1
    assert max(hours.values()) <= 10
    assert not any(r["response"] is None for r in records)  # nothing was refused and thereby marked: what did not fit stayed due


def test_a_candidate_a_ceiling_would_refuse_is_not_handed_out(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [(f"/a{k}", FRESH) for k in range(12)])
    serve(second, OTHER_WWW, "b", [(f"/b{k}", FRESH) for k in range(3)])
    b = bench(tmp_path, first, second, duration_seconds=3600 + 120, transport_requests_per_outlet=6, transport_requests_per_origin=1000)
    b.run()
    used = I.used_from_evidence(b.workspace, I.read_state(b.state_dir)["run_ids"], b.clock())
    assert used["transport_by_outlet"][OUTLET] <= 6
    assert len(paths(b, OTHER_OUTLET)) == 3
    log = (b.workspace.root / "requests" / "requests.jsonl").read_text(encoding="utf-8")
    rows = [json.loads(line) for line in log.splitlines()]
    assert not [r for r in rows if r.get("fetch_kind") == "item" and "intake_budget_exhausted" in (r.get("policy_reasons") or [])]


def test_the_total_budget_reserves_polls_and_new_articles_before_backlog(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [(f"/a{k}", BACKLOG_DAY - timedelta(hours=k)) for k in range(30)])
    serve(second, OTHER_WWW, "b", [("/b1", FRESH)])
    b = bench(tmp_path, first, second, total_requests=40, expected_new_items_per_cycle=4)
    state = b.run()
    assert "b1" in paths(b)                                 # the new article first
    cycles = state["quarter"]["cycles"]
    assert cycles[0]["backlog_budget"] < 15                 # not the whole day's budget in the first hour
    assert I.read_state(b.state_dir)["requests_total"] <= 40
    assert len(cycles) >= 2 and cycles[1]["requested"].get(QI.BACKLOG, 0) > 0      # backlog goes on in later cycles


def test_an_article_listed_later_is_taken_in_the_next_cycle(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [("/a1", FRESH)], [("/a1", FRESH), ("/a2", T0 + timedelta(minutes=30))],
          [("/a1", FRESH), ("/a2", T0 + timedelta(minutes=30))])
    serve(second, OTHER_WWW, "b", [])
    b = bench(tmp_path, first, second)
    b.run()
    assert paths(b, OUTLET) == ["a1", "a2"]


class Killed(BaseException):
    """The process ends here."""


def test_a_restart_takes_up_what_is_still_due_and_asks_nothing_twice(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [(f"/a{k}", FRESH - timedelta(minutes=k)) for k in range(8)])
    serve(second, OTHER_WWW, "b", [("/b1", FRESH)])
    dying = bench(tmp_path, first, second)

    def kill():
        if len(dying.items()) >= 3:
            raise Killed()
    dying.environment.still_permitted = kill
    with pytest.raises(Killed):
        dying.run()
    before = paths(dying, OUTLET)
    assert 0 < len(before) < 8
    again = bench(tmp_path, first, second)                  # a new process: nothing in memory
    again.clock = type(dying.clock)(dying.clock())
    again.environment.clock, again.environment.sleep = again.clock, again.clock.sleep
    state = I.run(again.plan, again.state_dir, again.environment)
    got = paths(again, OUTLET)
    assert sorted(got) == sorted(f"a{k}" for k in range(8))           # every article once
    assert paths(again, OTHER_OUTLET) == ["b1"] and state["restarts"] == 1
    used = I.used_from_evidence(again.workspace, state["run_ids"], again.clock())
    assert state["requests_total"] == used["total"]                   # the ceilings count the dead process's requests too
    assert I.finalize(again.plan, again.state_dir, again.environment)["verification"]["status"] == "PASS"


def test_the_cycle_budget_arithmetic():
    assert QI.cycle_budget(total=8000, used=200, cycles_left=24, polls_per_cycle=120, new_per_cycle=180, new_due=150) == 26
    assert QI.cycle_budget(total=8000, used=200, cycles_left=24, polls_per_cycle=120, new_per_cycle=100, new_due=0) == 109
    assert QI.cycle_budget(total=100, used=99, cycles_left=3, polls_per_cycle=10, new_per_cycle=10, new_due=0) == 0
    assert QI.cycle_budget(total=8000, used=7000, cycles_left=1, polls_per_cycle=100, new_per_cycle=100, new_due=50) == 850
    assert QI.blend(None, 10) == 10 and QI.blend(10, 20) == 15


SEL_NOW = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
SEL_START = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)


def _select(urls, modified=None, kinds=None, listed="2026-12-18T10:00:00Z"):
    """The queue of one outlet from synthetic candidates (id -> url); ``modified``: id -> lastmod statements."""
    rows = {k: {"fetch_url": u, "first_listed_at": listed, "first_channel_id": "ch"} for k, u in urls.items()}
    index = QI.DateIndex()
    index.modified = {k: list(v) for k, v in (modified or {}).items()}
    return QI.outlet_queue(rows, {}, index, timezone_name="America/Montevideo", now=SEL_NOW, started_at=SEL_START,
                           first_poll_done={"ch": "2026-12-18T09:00:00Z"}, channel_kinds=kinds or {"ch": "archive"}, new_window=timedelta(0))


def test_archive_items_with_a_month_in_the_quarter_are_clarified_but_an_archive_is_never_upgraded_blanket():
    urls = {f"a{i:02d}": f"https://t.test/2026/{11 if i % 2 else 10}/slug-{i}" for i in range(21)}
    urls.update({"old": "https://t.test/2026/08/old", "bare": "https://t.test/nota-sin-fecha"})
    tiers, met = _select(urls)
    ids = [c.candidate_id for c in tiers[QI.CLARIFY]]
    assert len(ids) == 21 and "old" not in ids and "bare" not in ids
    assert all(c.classification.basis == "url_path_month" for c in tiers[QI.CLARIFY])
    assert [c.classification.month for c in tiers[QI.CLARIFY]][:2] == ["2026-11", "2026-11"]        # newer month first
    assert met["EARLIER"] == 1 and met["UNKNOWN"] == 1 and not tiers[QI.NEW] and not tiers[QI.BACKLOG]


def test_a_month_candidate_is_never_current_so_the_fetched_date_must_still_decide():
    tiers, _ = _select({"a": "https://t.test/2026/11/x"})
    assert not tiers[QI.BACKLOG] and not tiers[QI.NEW]
    assert tiers[QI.CLARIFY][0].classification.label == QI.quarter.UNKNOWN_PLAUSIBLE
    assert tiers[QI.CLARIFY][0].classification.day is None


def test_sitemap_lastmod_ranks_plausible_candidates_but_is_never_a_publication_date():
    urls = {"no_mod": "https://e.test/a", "mod_old": "https://e.test/b", "mod_dec": "https://e.test/c", "mod_oct": "https://e.test/d",
            "month": "https://e.test/2026/12/e"}
    modified = {"mod_old": ["2026-06-01"], "mod_dec": ["2026-12-15"], "mod_oct": ["2026-10-02T08:00:00Z"]}
    tiers, met = _select(urls, modified, kinds={"ch": "sitemap_urlset"})
    assert [c.candidate_id for c in tiers[QI.CLARIFY]] == ["month", "mod_dec", "mod_oct"]           # dated evidence first, newest first
    assert [c.classification.basis for c in tiers[QI.CLARIFY]] == ["url_path_month", "modified_in_quarter", "modified_in_quarter"]
    assert met["EARLIER"] == 1 and met["UNKNOWN"] == 1                                                 # no lastmod / old lastmod: not asked
    assert not tiers[QI.BACKLOG]                                                                       # lastmod never makes CURRENT


def test_a_new_listing_ranks_after_dated_evidence_and_sitemap_kinds_get_no_blanket_new_listing():
    urls = {"listing": "https://e.test/blog/x", "dated": "https://e.test/2026/11/y"}
    tiers, _ = _select(urls, kinds={"ch": "section_page"}, listed="2026-12-18T20:00:00Z")
    assert [c.candidate_id for c in tiers[QI.CLARIFY]] == ["dated", "listing"]
    tiers, met = _select({"listing": "https://e.test/blog/x"}, kinds={"ch": "sitemap_urlset"}, listed="2026-12-18T20:00:00Z")
    assert met["UNKNOWN"] == 1 and not tiers[QI.CLARIFY]


def test_fair_clarify_slots_give_a_minimum_and_cap_one_outlet():
    got = QI.fair_clarify_slots({"big": 4000, "mid": 20, "small": 3, "none": 0}, 10, max_fraction=0.5, min_each=1)
    assert sum(got.values()) == 10 and got["none"] == 0
    assert got["big"] <= 5 and got["mid"] >= 1 and got["small"] >= 1
    assert got == QI.fair_clarify_slots({"none": 0, "small": 3, "mid": 20, "big": 4000}, 10)           # deterministic
    assert QI.fair_clarify_slots({"only": 50}, 6) == {"only": 6}                                       # alone: the cap yields
    assert QI.fair_clarify_slots({"a": 1, "b": 1}, 10) == {"a": 1, "b": 1}                             # never more than waiting
    assert QI.fair_clarify_slots({"a": 5, "b": 5, "c": 5}, 2, min_each=1) == {"a": 1, "b": 1, "c": 0}
    assert QI.fair_clarify_slots({"a": 5}, 0) == {"a": 0} and QI.fair_clarify_slots({}, 5) == {}


def test_a_4_plan_needs_its_transport_ceilings_and_keeps_2_and_3_records_unchanged():
    from test_canary_findings import two_outlets
    from test_intake_interleaved import BUDGET, paced_policy

    bad = plan_of(controller=I.CONTROLLER_4, budget=budget(transport_requests_per_outlet=0))
    with pytest.raises(I.IntakeStopped, match="transport ceilings"):
        I.validate_plan(bad, two_outlets(), paced_policy(), {})
    assert I.validate_plan(plan_of(controller=I.CONTROLLER_4, budget=budget()), two_outlets(), paced_policy(), {})
    assert "transport_requests_per_outlet" not in BUDGET.as_record()


def test_a_4_intake_finalizes_and_verifies_its_ceilings(tmp_path, sites):
    first, second = sites
    serve(first, WWW, "a", [(f"/a{k}", FRESH) for k in range(4)])
    serve(second, OTHER_WWW, "b", [("/b1", BACKLOG_DAY)])
    b = bench(tmp_path, first, second, duration_seconds=3600 + 120)
    b.run()
    receipt = I.finalize(b.plan, b.state_dir, b.environment)
    checks = {c["check"]: c for c in receipt["verification"]["checks"]}
    assert receipt["verification"]["status"] == "PASS"
    assert "transport calls of one outlet" in checks["budget_respected"]["detail"]
