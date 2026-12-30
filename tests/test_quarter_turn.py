"""The turn of a year and quarter (2026-Q4 -> 2027-Q1) while an intake runs. Offline, fixed virtual clock.

A run carries the quarter scope of its start (``quarter_scope.at``), and ``publication-date/1`` judges every item of the run against
that quarter. So a cycle that began before an outlet's local midnight must not ask for an article of the new quarter: it would be
judged against the old one, never counted, and never asked for again.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from coprepan import intake as I, publication_date as P, quarter, quarter_intake, scientific_processing as SP
from test_adaptive_intake import budget as adaptive_budget
from test_canary_findings import OTHER_WWW, WWW
from test_intake_interleaved import Bench, plan_of, sites  # noqa: F401  (sites: the fixture)
from test_quarter_intake import budget as quarter_budget, serve

# the intake starts a few seconds before midnight of 31 December (the registry of the bench states UTC for its outlets)
START = datetime(2026, 12, 31, 23, 59, 50, tzinfo=timezone.utc)
OLD_ARTICLE = START - timedelta(hours=1)                                 # 2026-12-31: of 2026-Q4
NEW_ARTICLE = datetime(2027, 1, 1, 0, 0, 1, tzinfo=timezone.utc)         # of 2027-Q1, seconds after midnight


@pytest.mark.parametrize("controller, budget", [(I.CONTROLLER_4, quarter_budget), (I.CONTROLLER_5, adaptive_budget)])
def test_an_article_of_the_new_quarter_is_not_spent_in_a_run_of_the_old_one(tmp_path, sites, controller, budget):
    first, second = sites
    serve(first, WWW, "a", [("/a1", OLD_ARTICLE), ("/a2", NEW_ARTICLE)])
    serve(second, OTHER_WWW, "b", [("/b1", NEW_ARTICLE)])
    b = Bench(tmp_path, first, second, plan_of(controller=controller, budget=budget(duration_seconds=2 * 3600 + 120)))
    b.clock.now = START
    b.run()

    context = SP.acquisition_context(b.workspace)
    published = {"a2": NEW_ARTICLE, "b1": NEW_ARTICLE}
    verdicts = {}
    for record in b.items():
        name = record["request"]["requested_url"].split("/")[-1]
        if name not in published:
            continue
        acquired = context.of(record)
        dated = P.decide(html=None, url=record["request"]["requested_url"], timezone_name="UTC", retrieved_at=record["fetch_started_at"],
                         scope_at=acquired["scope_at"], feed_published=[published[name].isoformat()])
        verdicts[name] = (dated["verdict"], dated["quarter_in_force"], acquired["scope_at"])
    assert sorted(verdicts) == ["a2", "b1"], "both articles of the new quarter are collected"
    assert all(verdict == P.IN_QUARTER and scope == "2027-Q1" for verdict, scope, _ in verdicts.values()), verdicts


@pytest.mark.parametrize("zone", ["America/Mexico_City", "America/Montevideo", "Europe/Madrid"])
def test_the_turn_is_the_outlets_own_midnight(zone):
    """A queue built after the outlet's midnight for a run scoped before it asks for nothing: everything stays due."""
    here = ZoneInfo(zone)
    midnight = datetime(2027, 1, 1, tzinfo=here)
    run_began, now = midnight - timedelta(minutes=1), midnight + timedelta(minutes=5)
    assert quarter.current_quarter(run_began, zone).label == "2026-Q4" and quarter.current_quarter(now, zone).label == "2027-Q1"
    candidates = {"c1": {"candidate_id": "c1", "fetch_url": "https://example.org/nota", "first_listed_at": "2027-01-01T06:00:00Z",
                         "first_channel_id": "ch"}}
    index = quarter_intake.DateIndex()
    index.published["c1"] = [(midnight + timedelta(minutes=2)).isoformat()]

    def queue(scope_at):
        tiers, met = quarter_intake.outlet_queue(candidates, {}, index, timezone_name=zone, now=now, started_at=run_began,
                                                 first_poll_done={}, channel_kinds={}, scope_at=scope_at)
        return sum(len(v) for v in tiers.values()), met

    assert queue(run_began)[0] == 0                    # the run is of 2026-Q4
    assert queue(run_began)[1][quarter.CURRENT] == 1   # met and counted, not asked
    assert queue(now)[0] == 1                          # the next cycle's run is of 2027-Q1 and takes it
    assert queue(None)[0] == 1                         # without a run scope nothing changes
