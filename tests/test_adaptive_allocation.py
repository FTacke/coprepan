"""adaptive-allocation/1 (CPD-0059): the pure rules that decide where intake-controller/5 looks next."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta, timezone

import pytest

from coprepan import adaptive as A, canonical, exchange

NOW = datetime(2026, 12, 14, 6, 0, tzinfo=timezone.utc)
COUNTRIES = {"ar_one": "ar", "ar_two": "ar", "ar_three": "ar", "mx_one": "mx", "uy_one": "uy"}


def stock(words=None, outlets=None, runs=()):
    return exchange.Stock("2026-Q4", NOW, words or {}, outlets or {}, frozenset(runs))


def run_picks(coverage, ready, n, month=None):
    got = Counter()
    for _ in range(n):
        outlet = A.pick(coverage, ready).outlet_id
        coverage.add(outlet, month)
        got[outlet] += 1
    return got


def test_qualified_and_expected_words_are_kept_apart_and_nothing_is_counted_twice():
    held = stock({("ar", "ar_one", "2026-11"): 1000}, {"ar_one": exchange.OutletStock(5, 500, 200.0)}, runs=["run-seen"])
    coverage = A.Coverage(COUNTRIES, 2_000_000, held,
                          [("run-seen", "ar_one", "2026-12", 10), ("run-new", "ar_one", "2026-12", 3)])
    assert coverage.qualified["ar_one"] == 1000
    assert coverage.expected["ar_one"] == 500 + 3 * 200          # the run the stock accounts for is not added again
    row = coverage.snapshot()["ar"]
    assert row["qualified_words"] == 1000 and row["expected_words"] == 1100 and row["level"] == A.BELOW


def test_without_a_yield_in_the_stock_the_measured_default_is_used():
    assert A.Coverage(COUNTRIES, 100, None).yield_of("mx_one") == A.DEFAULT_YIELD
    held = stock(outlets={"ar_one": exchange.OutletStock(0, 0, 300.0), "ar_two": exchange.OutletStock(0, 0, 500.0),
                          "mx_one": exchange.OutletStock(0, 0, None)})
    assert A.Coverage(COUNTRIES, 100, held).yield_of("mx_one") == 400.0       # the mean of the yields the stock states


def test_the_country_furthest_behind_goes_first_however_many_newspapers_it_has():
    coverage = A.Coverage(COUNTRIES, 2_000_000, stock({("ar", "ar_one", "2026-11"): 50_000}))
    got = run_picks(coverage, list(COUNTRIES), 120)
    # ar is ahead and has three newspapers; mx and uy have one each and get the turns until they have caught up
    assert got["ar_one"] + got["ar_two"] + got["ar_three"] == 0
    assert got["mx_one"] == got["uy_one"] == 60


def test_within_a_country_the_newspaper_with_the_fewest_words_goes_first_and_none_dominates():
    held = stock({("ar", "ar_one", "2026-11"): 20 * 380})
    coverage = A.Coverage(COUNTRIES, 2_000_000, held)
    got = run_picks(coverage, ["ar_one", "ar_two", "ar_three"], 40)
    assert got["ar_two"] == got["ar_three"] == 20 and got["ar_one"] == 0
    got = run_picks(coverage, ["ar_one", "ar_two", "ar_three"], 30)
    assert got["ar_one"] == got["ar_two"] == got["ar_three"] == 10


def test_what_no_deficit_country_can_use_goes_to_the_others():
    coverage = A.Coverage(COUNTRIES, 2_000_000, stock({("ar", "ar_one", "2026-11"): 900_000}))
    assert A.pick(coverage, ["ar_one", "ar_two"]).outlet_id == "ar_two"      # only ar can be asked now: it is asked
    assert A.pick(coverage, []) is None


def test_levels_near_and_above_the_target():
    assert A.level_of(0.99) == A.BELOW and A.level_of(1.0) == A.REACHED and A.level_of(1.149) == A.REACHED
    assert A.level_of(1.15) == A.SURPLUS
    assert A.NEW_PER_OUTLET_CYCLE[A.BELOW] is None and A.NEW_PER_OUTLET_CYCLE[A.SURPLUS] > 0     # never nothing
    assert A.BACKLOG_PER_OUTLET_CYCLE[A.SURPLUS] == 0 and A.POLL_STRETCH[A.SURPLUS] > 1


def test_the_month_furthest_behind_its_share_of_the_quarter_is_filled_first():
    today = date(2026, 12, 14)
    assert A.quarter_months(today) == ["2026-10", "2026-11", "2026-12"]
    words = {("uy", "uy_one", "2026-10"): 31_000, ("uy", "uy_one", "2026-11"): 3_000, ("uy", "uy_one", "2026-12"): 14_000}
    coverage = A.Coverage(COUNTRIES, 2_000_000, stock(words))
    # per day begun: October 1000, November 100, December 1000
    assert A.choose_month(coverage, "uy", ["2026-10", "2026-11", "2026-12"], today) == "2026-11"
    assert A.choose_month(coverage, "uy", ["2026-10", "2026-12"], today) == "2026-12"          # a tie: the newer month
    assert A.months_behind(coverage, "uy", today) == {"2026-11"}
    assert A.choose_month(coverage, "uy", ["2026-10"], today, only_behind=True) is None


def test_a_new_quarter_has_only_its_own_months_and_the_old_stock_does_not_carry_over(tmp_path):
    assert A.quarter_months(date(2027, 1, 2)) == ["2027-01"]
    directory = exchange.stock_directory(tmp_path)
    directory.mkdir(parents=True)
    (directory / "20261231T230000Z.json").write_bytes(canonical.record_json({
        "schema": exchange.STOCK_SCHEMA, "quarter": "2026-Q4", "counting_rule": "x", "generated_at": "2026-12-31T23:00:00Z",
        "data_as_of": "2026-12-31T23:00:00Z", "rows": [], "outlets": [], "runs_accounted": []}))
    found, status, _ = exchange.read_latest_stock(tmp_path, "2027-Q1", now=datetime(2027, 1, 1, 1, tzinfo=timezone.utc))
    assert found is None and status == exchange.INVALID


def test_the_backlog_is_paced_and_slower_when_the_stock_cannot_be_relied_on():
    fresh, stale, missing = (A.hourly_pace(20_000, 86_400, s) for s in (exchange.FRESH, exchange.STALE, exchange.MISSING))
    assert fresh == 791 and fresh > stale > missing > 0
    assert 24 * fresh < 20_000                                   # the daily budget lasts the day
    assert A.new_reserve(0) == A.NEW_RESERVE_ITEMS and A.new_reserve(200) == 300


def test_a_rolling_window_has_no_midnight():
    counter = A.RollingCounter(86_400)
    evening = datetime(2026, 12, 14, 23, 0, tzinfo=timezone.utc)
    counter.add("o", evening, 700)
    counter.add("o", evening - timedelta(hours=2), 5)            # added out of order
    assert counter.count("o", evening + timedelta(hours=2)) == 705               # after midnight: still all of it
    assert counter.count("o", evening + timedelta(hours=22, minutes=30)) == 700
    assert counter.count("o", evening + timedelta(hours=24)) == 0
    times = [evening] * 3 + [evening + timedelta(hours=23, minutes=59)] * 2 + [evening + timedelta(hours=24)]
    assert A.rolling_maximum(times, 86_400) == 5
    assert A.rolling_maximum([], 86_400) == 0


def test_a_rename_a_reader_holds_up_is_tried_again_and_a_lasting_refusal_is_raised(tmp_path, monkeypatch):
    calls, waits = [], []
    real = canonical.os.replace

    def held(times):
        def replace(source, target):
            calls.append(1)
            if len(calls) <= times:
                raise PermissionError(5, "Zugriff verweigert")
            real(source, target)
        return replace

    source, target = tmp_path / "a", tmp_path / "b"
    source.write_bytes(b"new")
    target.write_bytes(b"old")
    monkeypatch.setattr(canonical.os, "replace", held(2))
    canonical.replace_with_retry(source, target, sleep=waits.append)
    assert target.read_bytes() == b"new" and len(waits) == 2
    calls.clear(), waits.clear()
    source.write_bytes(b"newer")
    monkeypatch.setattr(canonical.os, "replace", held(10_000))
    with pytest.raises(PermissionError):
        canonical.replace_with_retry(source, target, sleep=waits.append)
    assert len(waits) == len(canonical.REPLACE_RETRY_SECONDS) and sum(waits) < 10
    assert target.read_bytes() == b"new"                         # the old file stays whole
