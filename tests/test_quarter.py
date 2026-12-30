"""CPD-0056: quarter-scope/1 -- the calendar quarter of collection."""

from datetime import date, datetime, timezone

import pytest

from coprepan import quarter as Q

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
UY, ES = "America/Montevideo", "Europe/Madrid"


def c(published=(), modified=(), url="https://x.test/nota", tz=UY, now=NOW):
    return Q.classify(published=list(published), modified=list(modified), url=url, timezone_name=tz, now=now)


def test_quarter_bounds_and_labels():
    q4 = Q.quarter_of(date(2026, 10, 1))
    assert (q4.label, q4.start, q4.end) == ("2026-Q4", date(2026, 10, 1), date(2026, 12, 31))
    assert Q.quarter_of(date(2026, 9, 30)).label == "2026-Q3"
    assert Q.quarter_of(date(2027, 3, 31)).end == date(2027, 3, 31)
    assert Q.Quarter(2026, 1) < Q.Quarter(2026, 4) < Q.Quarter(2027, 1)


def test_the_date_is_the_outlets_local_day():
    midnight = datetime(2026, 10, 1, 1, 0, tzinfo=timezone.utc)           # still 30 September in Montevideo (UTC-3)
    assert Q.local_date(midnight, UY) == date(2026, 9, 30)
    assert Q.local_date(midnight, ES) == date(2026, 10, 1)
    assert Q.local_date(datetime(2026, 10, 1, 0, 30), UY) == date(2026, 10, 1)          # no offset: the outlet's wall clock
    assert Q.local_date(midnight, None) is None                                          # the world disagrees on the quarter
    assert Q.local_date(datetime(2026, 11, 15, 12, tzinfo=timezone.utc), "unknown") == date(2026, 11, 15)
    assert c(published=["2026-10-01T01:00:00+00:00"]).label == Q.EARLIER
    assert c(published=["2026-10-01T01:00:00+00:00"], tz=ES).label == Q.CURRENT


@pytest.mark.parametrize("published, label", [
    (["2026-10-01"], Q.CURRENT), (["Tue, 08 Dec 2026 08:00:00 -0300"], Q.CURRENT), (["2026-09-30T23:00:00"], Q.EARLIER),
    (["2025-12-01"], Q.EARLIER), (["2026-12-09"], Q.FUTURE), (["2026-12-08T12:30:00+00:00"], Q.CURRENT),   # within the tolerance
    (["2026-12-08T14:00:00+00:00"], Q.FUTURE), (["2026-11-01", "2026-09-01"], Q.UNKNOWN_PLAUSIBLE), (["garbage"], Q.UNKNOWN),
])
def test_publication_statements(published, label):
    assert c(published=published).label == label


def test_a_modification_is_never_a_publication_date():
    assert c(modified=["2026-11-20"]).label == Q.UNKNOWN_PLAUSIBLE                       # modified in the quarter: unclear
    assert c(modified=["2026-08-20"]).label == Q.EARLIER                                 # modified before it: published before it
    assert c(published=["2025-03-01"], modified=["2026-12-01"]).label == Q.EARLIER       # an updated old article stays old
    assert c().label == Q.UNKNOWN                                                        # undated: never requested


def test_the_url_date_is_a_documented_fallback():
    got = c(url="https://x.test/2026/11/05/nota.html")
    assert (got.label, got.basis, got.day) == (Q.CURRENT, "url_path_date", date(2026, 11, 5))
    assert c(url="https://x.test/noticias/20260315-algo").label == Q.EARLIER
    assert c(published=["2026-11-05"], url="https://x.test/2026/06/05/nota").basis == "published_contradicts_url"
    assert c(url="https://x.test/nota?d=20261105").label == Q.UNKNOWN                    # never read from the query
    assert c(url="https://x.test/id/1202611051234").label == Q.UNKNOWN                   # not a part of a longer number
    assert Q.url_path_date("https://x.test/2026/02/30/x") is None


def test_the_window_moves_by_itself_at_the_turn_of_the_quarter():
    new_year = datetime(2027, 1, 1, 3, 30, tzinfo=timezone.utc)         # 00:30 in Montevideo
    assert Q.current_quarter(new_year, UY).label == "2027-Q1"
    assert Q.current_quarter(datetime(2027, 1, 1, 2, 30, tzinfo=timezone.utc), UY).label == "2026-Q4"
    assert c(published=["2026-12-31T20:00:00-03:00"], now=new_year).label == Q.EARLIER   # the ended quarter is not caught up
    assert c(published=["2027-01-01T00:10:00-03:00"], now=new_year).label == Q.CURRENT
    assert c(published=["2027-01-01T00:10:00-03:00"], now=new_year).quarter == "2027-Q1"


def test_a_month_only_url_is_a_partial_date_that_can_make_plausible_but_never_admit():
    got = c(url="https://x.test/2026/11/la-nota")
    assert (got.label, got.basis, got.month, got.day) == (Q.UNKNOWN_PLAUSIBLE, "url_path_month", "2026-11", None)
    assert got.as_record()["month"] == "2026-11"
    assert c(url="https://x.test/2026-10/la-nota").label == Q.UNKNOWN_PLAUSIBLE
    assert c(url="https://x.test/2026/12/la-nota").label == Q.UNKNOWN_PLAUSIBLE          # the current month (08 Dec)
    assert Q.url_path_month("https://x.test/2026/11/la-nota") == (2026, 11)


def test_a_month_outside_the_quarter_stays_excluded():
    assert c(url="https://x.test/2026/09/la-nota").label == Q.EARLIER
    assert c(url="https://x.test/2025/12/la-nota").label == Q.EARLIER
    assert c(url="https://x.test/2027/01/la-nota").label == Q.FUTURE
    assert c(url="https://x.test/2026/09/la-nota").basis == "url_path_month"


def test_a_month_never_overrides_stronger_or_contradicting_evidence():
    assert c(url="https://x.test/2026/11/la-nota", published=["2026-06-01"]).label == Q.EARLIER       # the statement decides
    assert c(url="https://x.test/2026/11/la-nota", published=["2026-11-20"]).label == Q.CURRENT
    assert c(url="https://x.test/2026/11/la-nota", modified=["2026-08-20"]).label == Q.EARLIER        # modified before the quarter
    assert c(url="https://x.test/2026/11/05/la-nota").basis == "url_path_date"                          # a full day wins


@pytest.mark.parametrize("url", ["https://x.test/2026/13/nota", "https://x.test/2026/1/nota", "https://x.test/nota?p=/2026/11/x",
                                 "https://x.test/12026/11/nota", "https://x.test/2026/11", "https://x.test/seccion/nota"])
def test_malformed_or_absent_months_stay_unknown(url):
    assert Q.url_path_month(url) is None
    assert c(url=url).label == Q.UNKNOWN


@pytest.mark.parametrize("text", [
    "2027-01-01T06:30:00Z", "2027-01-01T06:30:00+00:00", "2027-01-01 06:30:00 UTC", "2027-01-01T06:30:00GMT",
    "2027-01-01T06:30 utc", "Fri, 01 Jan 2027 06:30:00 GMT", "Fri, 01 Jan 2027 06:30:00 -0000"])
def test_a_stamp_marked_utc_is_an_instant_in_the_outlets_zone(text):
    # CPD-0088: one instant, two zones of one country, two quarters (Tijuana 22:30 on 31.12., Merida 00:30 on 1.1.)
    value = Q.parse_date_statement(text)
    assert value == datetime(2027, 1, 1, 6, 30, tzinfo=timezone.utc)
    assert Q.local_date(value, "America/Tijuana") == date(2026, 12, 31)
    assert Q.local_date(value, "America/Merida") == date(2027, 1, 1)


def test_a_stamp_without_a_mark_stays_the_outlets_wall_clock_and_another_zone_is_not_utc():
    for text in ("2027-01-01T00:30:00", "Fri, 01 Jan 2027 00:30:00"):
        value = Q.parse_date_statement(text)
        assert value.tzinfo is None and Q.local_date(value, "America/Tijuana") == date(2027, 1, 1)
    assert Q.parse_date_statement("2027-01-01 00:30:00 GMT-03:00") is None          # an unknown form stays unknown


def test_midnight_at_a_quarter_turn_in_summer_time():
    value = Q.parse_date_statement("2027-06-30 22:30:00 UTC")                        # Madrid is UTC+2 in June
    assert Q.local_date(value, ES) == date(2027, 7, 1)
    assert Q.local_date(value, UY) == date(2027, 6, 30)
