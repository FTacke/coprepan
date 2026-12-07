"""``publication-date/1``: an article's original publication date from its own evidence, and whether it belongs to the quarter
in force when it was acquired (CPD-0057). Pure: decoded page, feed statements and address in, one record out.

Quarters, local dates and date parsing are ``quarter-scope/1`` (:mod:`coprepan.quarter`); this module adds what an item page
states and the scientific verdict.

**Evidence**, never mixed:

* ``publication`` -- the publisher's machine-readable statements about **this article**: ``datePublished`` of the article's own
  schema.org node (top level, ``@graph``, ``mainEntity``; not an image, a comment or a live-blog update; a ``WebPage`` node only
  when no article node states a date), ``article:published_time``, ``itemprop="datePublished"``, ``<time pubdate>`` and the
  publication fields of :data:`PUBLICATION_METAS`;
* ``declared`` -- decides only when there is no ``publication`` statement: the publication date a feed or news sitemap states
  for the address, generic ``date`` / ``dc.date`` fields, and a ``<time datetime>`` when all of a page's agree on one day;
* the address path -- corroboration or contradiction only, never enough on its own;
* modification statements are recorded and decide nothing. Retrieval, discovery and processing times are not dates of the article.

**Verdict.** ``IN_QUARTER``: every deciding statement lies in the quarter in force and nothing else claims an earlier one.
``OUTSIDE_QUARTER``: every deciding statement lies before it. ``CONTRADICTORY``: the statements disagree about that, an address
or feed claims an earlier quarter than the page, or a date lies after the retrieval. ``UNKNOWN``: no usable statement.
Only ``IN_QUARTER`` admits a document; nothing is deleted for any verdict.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from typing import Any, Mapping, Sequence

from . import quarter as QS

RULE = "publication-date/1"
IN_QUARTER, OUTSIDE_QUARTER, UNKNOWN, CONTRADICTORY = "IN_QUARTER", "OUTSIDE_QUARTER", "UNKNOWN", "CONTRADICTORY"
VERDICTS = (IN_QUARTER, OUTSIDE_QUARTER, UNKNOWN, CONTRADICTORY)
#: the bases a date can rest on, in the order a value is taken from them (the first three are ``extraction.DATE_BASES``)
BASES = ("json_ld", "open_graph", "html_meta", "html_time", "feed")
PUBLICATION_METAS = ("datepublished", "articlepublicationdate", "fecha_publicacion", "parsely-pub-date", "dc.date.issued",
                     "cxenseparse:publishtime", "cxenseparse:recs:publishtime", "bi3dpubdate")
OPEN_GRAPH_KEYS = ("article:published_time", "og:article:published_time")
GENERIC_METAS = ("date", "dc.date", "dcterms.date")
MODIFICATION_METAS = ("article:modified_time", "og:updated_time", "datemodified", "last-modified", "fecha_modificacion")
_ARTICLE_TYPES = frozenset({"Article", "NewsArticle", "ReportageNewsArticle", "OpinionNewsArticle", "AnalysisNewsArticle",
                            "BackgroundNewsArticle", "ReviewNewsArticle", "AskPublicNewsArticle", "SatiricalArticle",
                            "BlogPosting", "LiveBlogPosting", "Report", "ScholarlyArticle", "TechArticle", "SocialMediaPosting"})
_MONTHS = {name: number for number, name in enumerate(
    ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"), 1)}
_MONTHS["setiembre"] = 9
_WEEKDAYS = {"lun": 0, "mar": 1, "mié": 2, "mie": 2, "jue": 3, "vie": 4, "sáb": 5, "sab": 5, "dom": 6}
_LONG = re.compile(r"^(?:[a-záéíóú]+,?\s+)?(\d{1,2})\s+de\s+([a-z]+)\s+(?:de|del)?\s*(\d{4})\b", re.IGNORECASE)
_WEEKDAY_NUMERIC = re.compile(r"^(lun|mar|mié|mie|jue|vie|sáb|sab|dom)[a-zé]*\.?,?\s+(\d{1,2})/(\d{1,2})/(\d{4})\b", re.IGNORECASE)
_SPACE_OFFSET = re.compile(r"^(\d{4}-\d{2}-\d{2}[T ][\d:.]+)\s+([+-]\d{2}:?\d{2})$")
EARLIEST = date(1995, 1, 1)                    # before: a placeholder (1970-01-01, 0001-01-01), not a web publication date
ZONE_ERROR_BOUND = timedelta(hours=26)         # the whole span of time zones: more than this ahead of the retrieval is no zone error


def parse(text: str | None) -> datetime | date | None:
    """``quarter-scope/1``'s parsing, plus the Spanish forms pages write: "9 de octubre de 2026" and "Jue, 08/10/2026 - 16:43"
    (day first, accepted only when the weekday fits the date)."""
    if not text or not text.strip():
        return None
    text = " ".join(text.split())
    spaced = _SPACE_OFFSET.match(text)
    value = QS.parse_date_statement(spaced.group(1) + spaced.group(2) if spaced else text)
    if value is not None:
        return value
    try:
        match = _LONG.match(text)
        if match and match.group(2).lower() in _MONTHS:
            return date(int(match.group(3)), _MONTHS[match.group(2).lower()], int(match.group(1)))
        match = _WEEKDAY_NUMERIC.match(text)
        if match:
            day = date(int(match.group(4)), int(match.group(3)), int(match.group(2)))
            return day if day.weekday() == _WEEKDAYS[match.group(1).lower()] else None
    except ValueError:
        return None
    return None


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.metas: list[tuple[str, str]] = []
        self.times: list[dict[str, str | None]] = []
        self.marked: list[str] = []
        self.json_ld: list[str] = []
        self._buffer: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "meta":
            content = (a.get("content") or "").strip()
            for key in (a.get("property"), a.get("name"), a.get("itemprop")):
                if key and content:
                    self.metas.append((key.lower(), content))
                    break
            return
        if tag == "script" and (a.get("type") or "").strip().lower() == "application/ld+json":
            self._buffer = []
        stated = (a.get("content") or a.get("datetime") or "").strip()
        if (a.get("itemprop") or "") == "datePublished" and stated:
            self.marked.append(stated)
        elif tag == "time" and "pubdate" in a and stated:
            self.marked.append(stated)
        elif tag == "time" and (a.get("datetime") or "").strip():
            self.times.append(a)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._buffer is not None:
            self.json_ld.append("".join(self._buffer))
            self._buffer = None

    def handle_data(self, data: str) -> None:
        if self._buffer is not None:
            self._buffer.append(data)


def _json_ld_dates(documents: Sequence[str]) -> tuple[list[str], list[str], list[str]]:
    """``(article datePublished, WebPage datePublished, article dateModified)``."""
    article: list[str] = []
    webpage: list[str] = []
    modified: list[str] = []

    def nodes(value: Any):
        if isinstance(value, list):
            for item in value:
                yield from nodes(item)
        elif isinstance(value, dict):
            yield value
            yield from nodes(value.get("@graph") or [])
            if isinstance(value.get("mainEntity"), dict):
                yield from nodes(value["mainEntity"])

    for document in documents:
        try:
            data = json.loads(document, strict=False)
        except ValueError:
            continue
        for node in nodes(data):
            kinds = node.get("@type")
            kinds = {kinds} if isinstance(kinds, str) else {k for k in kinds or [] if isinstance(k, str)}
            published = node.get("datePublished")
            if kinds & _ARTICLE_TYPES:
                if isinstance(published, str):
                    article.append(published)
                if isinstance(node.get("dateModified"), str):
                    modified.append(node["dateModified"])
            elif kinds & {"WebPage", "ItemPage"} and isinstance(published, str):
                webpage.append(published)
    return article, webpage, modified


def statements(html: str) -> dict[str, list[tuple[str, str]]]:
    """``{"publication": [(basis, raw)], "declared": [...], "modification": [...]}`` of a page."""
    page = _Page()
    page.feed(html or "")
    article, webpage, modified = _json_ld_dates(page.json_ld)
    publication = [("json_ld", v) for v in (article or webpage)]
    publication += [("open_graph", v) for k, v in page.metas if k in OPEN_GRAPH_KEYS]
    publication += [("html_meta", v) for k, v in page.metas if k in PUBLICATION_METAS]
    publication += [("html_time", v) for v in page.marked]
    declared = [("html_meta", v) for k, v in page.metas if k in GENERIC_METAS]
    values = [t["datetime"] for t in page.times]
    days = {(parse(v).date() if isinstance(parse(v), datetime) else parse(v)) for v in values if v}
    if values and len(days) == 1 and None not in days:
        declared.append(("html_time", values[0]))
    modification = [("json_ld", v) for v in modified] + [("html_meta", v) for k, v in page.metas if k in MODIFICATION_METAS]
    return {"publication": publication, "declared": declared, "modification": modification}


def _read(basis: str, raw: str, timezone_name: str | None, retrieved: datetime) -> dict[str, Any]:
    value = parse(raw)
    row: dict[str, Any] = {"basis": basis, "raw": raw[:80], "date": None, "instant": None, "precision": None, "problem": None,
                           "note": None}
    if value is None:
        return {**row, "problem": "unreadable"}
    if isinstance(value, datetime):
        day = QS.local_date(value, timezone_name)
        row["precision"] = "datetime_with_offset" if value.tzinfo else "datetime_outlet_wall_clock"
        row["instant"] = value.isoformat()
        aware = value if value.tzinfo else value.replace(tzinfo=QS.zone(timezone_name) or timezone.utc)
        ahead = aware - retrieved
        late = ahead > QS.FUTURE_TOLERANCE
    else:
        day, row["precision"] = value, "date"
        ahead = timedelta(days=(value - retrieved.astimezone(QS.zone(timezone_name) or timezone.utc).date()).days)
        late = ahead > timedelta(0)
    if day is None:
        return {**row, "problem": "no_time_zone_and_quarter_depends_on_it"}
    row["date"] = day.isoformat()
    if day < EARLIEST:
        row["problem"] = "placeholder"
    elif late and ahead > ZONE_ERROR_BOUND:
        row["problem"] = "after_retrieval"
    elif late:
        # a statement a few hours ahead of the retrieval cannot be a publication in the future: the publisher's offset is wrong
        # (or missing). The day still stands, unless the error could move it across a quarter boundary
        near = {QS.quarter_of(day - timedelta(days=1)), QS.quarter_of(day + timedelta(days=1))}
        if len(near) > 1:
            row["problem"] = "zone_error_at_a_quarter_boundary"
        else:
            row["note"] = "zone_error_after_retrieval"
    return row


def decide(*, html: str | None, url: str, timezone_name: str | None, retrieved_at: str, scope_at: str | None = None,
           feed_published: Sequence[str] = ()) -> dict[str, Any]:
    """The record of one fetched item. ``scope_at`` is the instant whose quarter was in force for the acquisition (the run's
    ``quarter_scope.at``); without it the retrieval instant. ``retrieved_at`` bounds what can have been published."""
    retrieved = datetime.fromisoformat(retrieved_at.replace("Z", "+00:00"))
    at = datetime.fromisoformat(scope_at.replace("Z", "+00:00")) if scope_at else retrieved
    scope = QS.current_quarter(at, timezone_name)
    found = statements(html) if html is not None else {"publication": [], "declared": [], "modification": []}
    found["declared"] = [("feed", v) for v in feed_published] + found["declared"]
    read = {kind: [_read(b, v, timezone_name, retrieved) for b, v in rows] for kind, rows in found.items()}
    usable = {kind: [r for r in rows if r["date"] and not r["problem"]] for kind, rows in read.items()}
    in_path = QS.url_path_date(url)
    record: dict[str, Any] = {
        "rule": RULE, "quarter_in_force": scope.label, "time_zone": timezone_name or "unknown", "date": None, "basis": None,
        "precision": None, "verdict": UNKNOWN, "reason": "no_statement", "url_path_date": in_path.isoformat() if in_path else None,
        "statements": {kind: rows[:12] for kind, rows in read.items()},
    }
    deciding = usable["publication"] or usable["declared"]
    doubtful = [r["problem"] for r in read["publication"] + (read["declared"] if not usable["publication"] else [])
                if r["problem"] in ("after_retrieval", "zone_error_at_a_quarter_boundary")]
    if doubtful:
        record.update(verdict=CONTRADICTORY, reason=doubtful[0] if doubtful[0] != "after_retrieval" else "stated_after_retrieval")
        return record
    if not deciding:
        return record

    def quarter_of(row: Mapping[str, Any]) -> QS.Quarter:
        return QS.quarter_of(date.fromisoformat(row["date"]))

    quarters = {quarter_of(r) for r in deciding}
    chosen = min(deciding, key=lambda r: (r["date"], BASES.index(r["basis"])))         # the original publication
    record.update(date=chosen["date"], basis=chosen["basis"], precision=chosen["precision"],
                  deciding="publication" if usable["publication"] else "declared")
    if all(q < scope for q in quarters):
        record.update(verdict=OUTSIDE_QUARTER, reason="published_before_the_quarter")
        return record
    if quarters != {scope}:
        record.update(verdict=CONTRADICTORY, reason="statements_disagree_on_the_quarter")
        return record
    earlier = [r["basis"] for r in usable["declared"] if usable["publication"] and quarter_of(r) < scope]
    if in_path is not None and QS.quarter_of(in_path) < scope:
        earlier.append("url_path")
    if earlier:
        record.update(verdict=CONTRADICTORY, reason="earlier_quarter_claimed_by_" + "_".join(sorted(set(earlier))))
        return record
    record.update(verdict=IN_QUARTER, reason="published_in_the_quarter")
    return record


__all__ = ["RULE", "VERDICTS", "IN_QUARTER", "OUTSIDE_QUARTER", "UNKNOWN", "CONTRADICTORY", "BASES", "parse", "statements", "decide"]
