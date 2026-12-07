"""``publication-date/1`` (CPD-0057): which date decides, quarter boundaries in the outlet's time, conflicts, what never counts."""

from __future__ import annotations

import json

import pytest

from coprepan import publication_date as P

BOGOTA = "America/Bogota"              # UTC-5, no daylight saving
URL = "https://example.org/seccion/una-nota"


def page(*, published=None, modified=None, og=None, metas=(), times=(), node="NewsArticle", extra=""):
    ld = {"@type": node}
    if published:
        ld["datePublished"] = published
    if modified:
        ld["dateModified"] = modified
    head = f'<script type="application/ld+json">{json.dumps(ld)}</script>'
    if og:
        head += f'<meta property="article:published_time" content="{og}">'
    head += "".join(f'<meta name="{k}" content="{v}">' for k, v in metas)
    body = "".join(f"<time {t}>x</time>" for t in times)
    return f"<html><head>{head}{extra}</head><body>{body}</body></html>"


def decide(html, *, url=URL, zone=BOGOTA, retrieved="2027-01-04T12:00:00Z", scope_at=None, feed=()):
    return P.decide(html=html, url=url, timezone_name=zone, retrieved_at=retrieved, scope_at=scope_at, feed_published=feed)


def test_a_publication_in_the_quarter_in_force_at_the_acquisition_counts_also_after_the_quarter_has_turned():
    record = decide(page(published="2026-12-30T23:00:00-05:00"), retrieved="2026-12-31T15:00:00Z")
    assert (record["verdict"], record["date"], record["quarter_in_force"], record["basis"]) == (P.IN_QUARTER, "2026-12-30", "2026-Q4", "json_ld")
    # fetched in the new quarter under a scope of the old one: judged by the scope, not by the processing or retrieval date
    again = decide(page(published="2026-12-30T10:00:00-05:00"), retrieved="2027-01-01T06:00:00Z", scope_at="2026-12-31T20:00:00Z")
    assert again["verdict"] == P.IN_QUARTER and again["quarter_in_force"] == "2026-Q4"


def test_the_quarter_boundary_is_the_outlets_midnight():
    before = decide(page(published="2027-01-01T04:30:00Z"))            # 23:30 of 31 December in Bogota
    after = decide(page(published="2027-01-01T05:30:00Z"))
    assert (before["verdict"], before["date"]) == (P.OUTSIDE_QUARTER, "2026-12-31")
    assert (after["verdict"], after["date"]) == (P.IN_QUARTER, "2027-01-01")
    madrid = decide(page(published="2026-12-31T23:30:00Z"), zone="Europe/Madrid")
    assert (madrid["verdict"], madrid["date"]) == (P.IN_QUARTER, "2027-01-01")


def test_an_updated_older_article_stays_older():
    record = decide(page(published="2026-09-20T10:00:00-05:00", modified="2027-01-03T10:00:00-05:00"), feed=["2027-01-03T10:00:00-05:00"])
    assert (record["verdict"], record["date"]) == (P.OUTSIDE_QUARTER, "2026-09-20")
    assert record["statements"]["modification"][0]["date"] == "2027-01-03"


@pytest.mark.parametrize("html,url,feed,reason", [
    (page(published="2027-01-02", og="2026-11-02"), URL, (), "statements_disagree_on_the_quarter"),
    (page(published="2027-01-02"), "https://example.org/2026/05/03/nota", (), "earlier_quarter_claimed_by_url_path"),
    (page(published="2027-01-02"), URL, ("2026-12-01",), "earlier_quarter_claimed_by_feed"),
    (page(published="2027-02-15"), URL, (), "stated_after_retrieval"),
])
def test_contradictions_admit_nothing(html, url, feed, reason):
    record = decide(html, url=url, feed=feed)
    assert (record["verdict"], record["reason"]) == (P.CONTRADICTORY, reason)


def test_modification_retrieval_and_address_alone_are_no_publication_date():
    assert decide(page(modified="2027-01-03"))["verdict"] == P.UNKNOWN
    assert decide(page(), url="https://example.org/2027/01/03/nota")["verdict"] == P.UNKNOWN
    assert decide("<html></html>")["verdict"] == P.UNKNOWN
    assert decide(None)["verdict"] == P.UNKNOWN
    assert decide(page(published="1970-01-01"))["verdict"] == P.UNKNOWN          # a placeholder


def test_declared_evidence_decides_only_without_a_publication_statement():
    assert decide(page(), feed=["Sat, 02 Jan 2027 10:00:00 GMT"])["basis"] == "feed"
    assert decide(page(), feed=["Sat, 02 Jan 2027 10:00:00 GMT"])["verdict"] == P.IN_QUARTER
    assert decide(page(metas=[("date", "2027-01-02")]))["deciding"] == "declared"
    assert decide(page(times=['datetime="Sábado, 2 de enero de 2027"']))["basis"] == "html_time"
    two = page(times=['datetime="2027-01-02"', 'datetime="2026-03-01"'])           # teasers of other articles: no evidence
    assert decide(two)["verdict"] == P.UNKNOWN
    assert decide(page(metas=[("date", "2026-12-01")], published="2027-01-02"))["verdict"] == P.CONTRADICTORY


def test_only_the_articles_own_node_speaks_for_it():
    other = '<script type="application/ld+json">{"@type": "ImageObject", "datePublished": "2019-05-05"}</script>'
    live = '<script type="application/ld+json">{"@type": "LiveBlogPosting", "liveBlogUpdate": [{"@type": "BlogPosting", "datePublished": "2019-01-01"}]}</script>'
    assert decide(page(published="2027-01-02", extra=other + live))["verdict"] == P.IN_QUARTER
    webpage = '<script type="application/ld+json">{"@type": "WebPage", "datePublished": "2020-01-01"}</script>'
    assert decide(page(published="2027-01-02", extra=webpage))["verdict"] == P.IN_QUARTER        # the article node wins
    assert decide("<html>" + webpage + "</html>")["verdict"] == P.OUTSIDE_QUARTER


def test_a_publishers_wrong_offset_is_not_a_future_date_except_at_a_boundary():
    ahead = decide(page(published="2027-01-04T10:00:00-05:00"), retrieved="2027-01-04T12:00:00Z")     # three hours "ahead"
    assert ahead["verdict"] == P.IN_QUARTER and ahead["statements"]["publication"][0]["note"] == "zone_error_after_retrieval"
    edge = decide(page(published="2027-01-01T03:00:00-05:00"), retrieved="2027-01-01T06:00:00Z")
    assert (edge["verdict"], edge["reason"]) == (P.CONTRADICTORY, "zone_error_at_a_quarter_boundary")


def test_spanish_forms_are_read_only_when_they_cannot_be_misread():
    assert P.parse("9 de octubre de 2026").isoformat() == "2026-10-09"
    assert P.parse("Jue, 08/10/2026 - 16:43").isoformat() == "2026-10-08"          # 8 October 2026 is a Thursday
    assert P.parse("Mar, 08/10/2026") is None                                      # the weekday does not fit
    assert P.parse("08/10/2026") is None                                           # day or month first: not decided


def test_the_record_keeps_what_was_written_and_how_precise_it_was():
    record = decide(page(published="2027-01-02T09:15:00", og="2027-01-02"))
    rows = record["statements"]["publication"]
    assert [r["raw"] for r in rows] == ["2027-01-02T09:15:00", "2027-01-02"]
    assert [r["precision"] for r in rows] == ["datetime_outlet_wall_clock", "date"]
    assert record["time_zone"] == BOGOTA and record["rule"] == "publication-date/1"
