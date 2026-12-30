"""``quota-sampling/1`` and ``quarter-selection/1`` (CPD-0092): the rules alone. No network, no workspace."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from coprepan import exchange, quarter, quarter_selection, quota

SEED = "coprepan/2027-Q1/quota-sampling/1"
DAY = date(2027, 1, 4)


def block(**changes):
    priors = {o: {"items_per_day": 100, "words_per_item": 400} for o in ("py_big", "py_mid", "py_small")}
    return {**quota.make_block("2027-Q1", priors), **changes}


def outlet(identifier, listed_per_day, *, observed=7, **changes):
    row = {"outlet_id": identifier, "country_id": identifier.split("_")[0], "listed": listed_per_day * observed, "observed_days": observed,
           "processed_documents": 0, "words_in_quarter": 0, "answered_share": 1.0, "items_per_day_cap": None, "blocked": False}
    return {**row, **changes}


def rates(outlets, *, countries=None, day=DAY, previous=None, priors=None):
    held = block(prior_days=0.000001, prior=priors or {o["outlet_id"]: {"items_per_day": 1, "words_per_item": 400} for o in outlets})
    return quota.compute_rates(held, day=day, target=2_500_000, outlets=outlets, countries=countries or {}, previous=previous)


def words(result, identifier):
    row = result["outlets"][identifier]
    return row["rate"] * row["supply_words_per_day"]


def test_the_targets_and_the_ceiling_by_quarter():
    assert [quota.target_for(q) for q in ("2026-Q4", "2027-Q1", "2027-Q3")] == [2_000_000, 2_500_000, 2_500_000]
    assert [quota.ceiling_for(q) for q in ("2026-Q4", "2027-Q1")] == [None, 3_000_000]


def test_a_budget_is_divided_by_the_root_of_supply_and_no_outlet_gets_more_than_it_has():
    given = [outlet("py_big", 400), outlet("py_mid", 100), outlet("py_small", 4)]       # 160,000, 40,000 and 1,600 words a day
    result = rates(given)
    country = result["countries"]["py"]
    assert country["state"] == quota.SAMPLED and country["days_left"] == 87
    assert country["budget"] == round(2_500_000 / 87)
    assert sum(words(result, o["outlet_id"]) for o in given) == pytest.approx(country["budget"], rel=0.001)
    assert result["outlets"]["py_small"]["rate"] == 1.0                                 # a small outlet is taken whole
    assert words(result, "py_big") / words(result, "py_mid") == pytest.approx(2.0, rel=0.001)     # sqrt(4 x the supply)


def test_a_country_below_its_budget_is_collected_whole():
    result = rates([outlet("ni_one", 20), outlet("ni_two", 3)])
    assert result["countries"]["ni"]["state"] == quota.COMPLETE and {r["rate"] for r in result["outlets"].values()} == {1.0}


def test_a_held_outlet_gives_its_share_to_the_others_of_the_country():
    given = [outlet("py_big", 400), outlet("py_mid", 100), outlet("py_small", 100)]
    before = rates(given)
    after = rates([{**given[0], "blocked": True}, *given[1:]])
    assert after["outlets"]["py_big"]["rate"] == 0.0 and after["outlets"]["py_mid"]["rate"] > before["outlets"]["py_mid"]["rate"]
    assert sum(words(after, o) for o in ("py_mid", "py_small")) == pytest.approx(after["countries"]["py"]["budget"], rel=0.001)


def test_a_day_is_capped_and_a_reached_target_stops_the_sample():
    late = rates([outlet("py_big", 4000)], day=date(2027, 3, 31))
    assert late["countries"]["py"] == {**late["countries"]["py"], "days_left": 1, "budget": round(1.5 * 2_500_000 / 90)}
    done = rates([outlet("py_big", 4000)], countries={"py": {"accepted": 2_600_000, "exact_copy_words": 0, "expected": 0}})
    assert done["countries"]["py"]["state"] == quota.REACHED and done["outlets"]["py_big"]["rate"] == 0.0
    # exact copies do not count towards the target; expected words do
    copies = rates([outlet("py_big", 4000)], countries={"py": {"accepted": 2_600_000, "exact_copy_words": 300_000, "expected": 100_000}})
    assert copies["countries"]["py"]["budget"] == round(100_000 / 87)


def test_yield_and_listings_learn_from_what_is_measured():
    held = block()
    row = quota.compute_rates(held, day=DAY, target=2_500_000, countries={}, outlets=[
        outlet("py_big", 0, observed=0, processed_documents=150, words_in_quarter=30_000)])["outlets"]["py_big"]
    assert row["words_per_item"] == (50 * 400 + 30_000) / 200 and row["items_per_day"] == 100          # nothing observed: the prior
    row = quota.compute_rates(held, day=DAY, target=2_500_000, countries={},
                              outlets=[outlet("py_big", 30, answered_share=0.5, items_per_day_cap=20)])["outlets"]["py_big"]
    assert row["items_per_day"] == (3 * 100 + 210) / 10
    assert row["supply_words_per_day"] == 20 * 400 * 0.5                                              # the cap of the outlet, then answers


def test_without_a_current_stock_no_rate_exceeds_the_last_one():
    given = [outlet("py_big", 400), outlet("py_mid", 100)]
    free = rates(given)["outlets"]
    bound = rates(given, previous={"py_big": 0.01})["outlets"]
    assert bound["py_big"]["rate"] == 0.01 and bound["py_mid"]["rate"] == free["py_mid"]["rate"]


def test_the_sample_is_fixed_and_its_share_is_the_rate():
    identifiers = [f"py_big:cand:{n:06d}" for n in range(40_000)]
    numbers = [quota.u(SEED, i) for i in identifiers]
    assert numbers == [quota.u(SEED, i) for i in identifiers] and all(0 <= x < 1 for x in numbers)
    for part in (numbers, numbers[::24], numbers[5:4000]):                    # the whole, every 24th listing, one stretch
        assert sum(x < 0.11 for x in part) / len(part) == pytest.approx(0.11, abs=0.03)
    assert quota.u(SEED, identifiers[0]) != quota.u("another", identifiers[0])


def record(day, outlets, **rows):
    return {"epoch": day.isoformat(), "countries": {"py": {"budget": 1}},
            "outlets": {o: {"rate": r, "blocked": o in rows.get("blocked", ())} for o, r in outlets.items()}}


def test_a_day_is_written_once_and_a_later_day_does_not_decide_again(tmp_path):
    book = quota.RateBook(tmp_path)
    assert book.rate_of("py_big", DAY) is None
    assert book.write(record(DAY, {"py_big": 0.1})).name == "2027-01-04.json"
    first = (tmp_path / "2027-01-04.json").read_bytes()
    assert book.write(record(DAY, {"py_big": 0.9})) is None                    # a restart, a second window of the day
    assert book.write(record(DAY, {"py_big": 0.9, "py_new": 0.5})).name == "2027-01-04.1.json"
    later = DAY + timedelta(days=2)
    book.write(record(later, {"py_big": 0.7, "py_new": 0.2}, blocked=("py_new",)))
    assert (tmp_path / "2027-01-04.json").read_bytes() == first
    again = quota.RateBook(tmp_path)
    assert again.rate_of("py_big", DAY) == (DAY, 0.1) and again.rate_of("py_new", DAY) == (DAY, 0.5)
    assert again.rate_of("py_big", DAY - timedelta(days=30)) == (DAY, 0.1)     # listed before the first file
    assert again.rate_of("py_big", DAY + timedelta(days=1)) == (later, 0.7)    # no file of its own day: the next one
    assert again.latest(later + timedelta(days=1)) == {"py_big": 0.7, "py_new": 0.5}     # a blocked day is no last rate
    (tmp_path / "2027-01-09.json").write_text("{", encoding="utf-8")
    with pytest.raises(quota.QuotaError):
        quota.RateBook(tmp_path)


def test_the_brake_leaves_a_reserve_below_the_ceiling():
    assert not quota.braked(2_969_999, 3_000_000, 10_000) and quota.braked(2_970_000, 3_000_000, 10_000)
    assert quota.braked(2_958_000, 3_000_000, 42_000)                          # a day's budget, where that is more


def test_the_block_is_derived_from_the_measures_and_states_its_own_outlets_only():
    measures = [{"outlet_id": "py_abc_color", "words_13w_central": "11055767", "yield_fetched": "384.3"},
                {"outlet_id": "py_unmeasured", "words_13w_central": "", "yield_fetched": ""},
                {"outlet_id": "ar_elsewhere", "words_13w_central": "91000", "yield_fetched": "100"}]
    priors = quota.priors_from_measures(measures)
    assert priors["py_abc_color"] == {"items_per_day": 316.1, "words_per_item": 384.3} and "py_unmeasured" not in priors
    plan = {"budget": {"target_body_words_per_country": 2_000_000}, "outlets": [{"outlet_id": "py_abc_color"}]}
    out = quota.with_quota(plan, "2027-Q1", priors)
    assert out["budget"] == {"target_body_words_per_country": 2_500_000, "ceiling_body_words_per_country": 3_000_000}
    assert list(out["quota"]["prior"]) == ["py_abc_color"] and out["quota"]["seed"] == SEED and "quota" not in plan
    with pytest.raises(quota.QuotaError):
        quota.with_quota(plan, "2026-Q4", priors)


@pytest.mark.parametrize("changes", [{"version": "quota-sampling/2"}, {"quarter": "2027"}, {"seed": " "}, {"outlet_exponent": 1.5},
                                     {"day_cap_factor": 0.5}, {"prior_documents": 0}, {"prior_days": True},
                                     {"prior": {"py_big": {"items_per_day": 1}}}, {"prior_default": {"items_per_day": 0, "words_per_item": 1}},
                                     {"extra": 1}])
def test_a_wrong_block_is_refused(changes):
    quota.validate_block(block())
    with pytest.raises(quota.QuotaError):
        quota.validate_block(block(**changes))


def test_the_cut_never_passes_the_ceiling_and_is_the_same_in_any_order():
    documents = [(f"doc{n:05d}", "py", 400 + n % 700) for n in range(6000)] + [(f"ni{n}", "ni", 500) for n in range(10)]
    selected, excluded = quarter_selection.cut(documents, "2027-Q1", ceiling=1_000_000)
    size = {d: w for d, _, w in documents}
    total = sum(size[d] for d in selected if d.startswith("doc"))
    assert 1_000_000 - 1100 < total <= 1_000_000
    assert {d for d, c, _ in documents if c == "ni"} <= selected and selected | excluded == set(size) and not selected & excluded
    assert quarter_selection.cut(reversed(documents), "2027-Q1", ceiling=1_000_000) == (selected, excluded)
    with pytest.raises(ValueError):
        quarter_selection.cut([("a", "py", 1), ("a", "py", 1)], "2027-Q1")


def test_an_older_stock_without_the_new_fields_is_read_and_the_new_fields_are():
    doc = {"schema": exchange.STOCK_SCHEMA, "quarter": "2027-Q1", "counting_rule": "r", "generated_at": "2027-01-04T00:00:00Z",
           "data_as_of": "2027-01-04T00:00:00Z", "rows": [], "runs_accounted": [],
           "outlets": [{"outlet_id": "py_big", "pending_documents": 0, "expected_additional_body_words": 0,
                        "yield_body_words_per_fetched_document": None}]}
    old = exchange.validate_stock(doc)
    assert old.exact_copy_words == {} and old.outlets["py_big"].processed_documents == 0
    doc["countries"] = [{"country_id": "py", "exact_copy_words": 7}]
    doc["outlets"][0]["processed_documents_in_quarter"] = 12
    new = exchange.validate_stock(doc)
    assert new.exact_copy_words == {"py": 7} and new.outlets["py_big"].processed_documents == 12
