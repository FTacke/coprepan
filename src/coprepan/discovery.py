"""Discovery: from a channel document to candidates (decision CPD-0006 §2).

Discovery answers one question — *which URLs did this channel list, when, where in which
document?* — and records the answer as evidence. It fetches nothing, preserves nothing and
creates no document: a channel document reaches it as bytes with an identity (it is itself a
preserved fetch of kind ``channel_document``), and what leaves it are

* **inputs** — one row per channel document read (or not readable), with its parse outcome;
* **discovery events** — one row per listed URL: channel, input document, position, the URL as
  written and as resolved, optional hints (title, dates, guid);
* **candidates** — one row per canonical URL key of the outlet that has been listed at least once.

A candidate is a URL worth planning a fetch for. It is not an article and not a document.

Formats: RSS (0.9x, 1.0, 2.0), Atom, XML sitemap ``urlset``, XML sitemap index, HTML listing.
Expansion (sitemap index → sitemaps, ``rel=next`` pagination) is bounded by an explicit budget on
depth, documents, candidates and bytes; there is no unbounded recursion and a cycle is recorded,
not followed.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from array import array
from collections import deque
from collections.abc import ItemsView, Iterator, Mapping as _AbstractMapping, ValuesView
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence
from urllib.parse import parse_qsl, urldefrag, urlencode, urljoin, urlsplit, urlunsplit

from . import naming
from .canonical import canonical_json, require_sha256, sha256_bytes
from .extraction import ContentDecodingError, decode_content
from .identity import IdentityError, OffOriginError, OutletUrlRules, canonical_url_key, format_instant, is_channel_id
from .jsonl import JsonlError, append_chained_at, append_row_at, iter_chained, keyed, last_line, read_chained, read_rows

# /2 (CPD-0019): the DTD guard reads markup only (F5); the children of a sitemap index are read in
# a stated order of priority instead of document order, and a document that was asked for and not
# supplied counts against the document budget (F4).
# /3 (CPD-0020): the candidate budget of a pass is given to the newest dated entries first
# (`candidate-budget-order/1`); an HTML listing yields its next page from `rel=next` on an anchor and
# from numbered pagination, and the date of a teaser from the `<time>` of its `<article>`; a child of
# an index that was read before and is stated unchanged is not asked for again (`expansion-order/2`).
# /4 (second canary, 2026-10-09, finding F8): an entry stated as http://host/... whose host is registered under
# https only is read as the https URL (https_for_registered_host); it was an off-origin entry before, and
# a whole Arc sitemap that states its own pages that way yielded no candidate.
# /5 (wave B, 2026-10-09, finding F10): white space before the XML declaration is not part of the document that is
# parsed (a WordPress feed and its sitemap index arrived with three empty lines in front and were unparseable).
# /6 (qualification run, 2026-10-09, finding F13): ``utm_`` parameters are not part of the URL that is requested
# (`without_tracking`): a site that redirects them away cost a second request per article. The observed URL is kept.
PARSER_VERSION = "channel-parser/6"
INPUT_SCHEMA = naming.schema_id("discovery-input", 2)  # v2: chained rows (CPD-0010)
EVENT_SCHEMA = naming.schema_id("discovery-event", 2)  # v2: chained rows (CPD-0010)
CANDIDATE_SCHEMA = naming.schema_id("discovery-candidate", 1)
EVENT_ID_PREFIX = "de1"

FORMATS = ("rss", "atom", "sitemap_urlset", "sitemap_index", "html_listing")
OUTCOME_PARSED = "PARSED"
OUTCOME_UNPARSEABLE = "UNPARSEABLE"
OUTCOME_UNAVAILABLE = "UNAVAILABLE"
RELATION_ITEM = "item"
RELATION_CHILD_DOCUMENT = "child_document"   # a sitemap named by a sitemap index
RELATION_NEXT_PAGE = "next_page"             # pagination declared by the document

# Reserved discovery source: sitemaps named by an origin's robots file (CPD-0007 §6). Events from
# them are recorded under ``{outlet_id}:ch:robots_sitemaps``; the registry refuses to assign this
# slug to a channel.
ROBOTS_SITEMAP_SLUG = "robots_sitemaps"

_XML_DECLARATION = re.compile(rb"\s*<\?xml[^>]*\?>", re.IGNORECASE)
_HTML_START = re.compile(rb"\s*(?:<!--.*?-->\s*)*<(?:!doctype\s+html|html[\s>])", re.IGNORECASE | re.DOTALL)
_FORBIDDEN_XML = re.compile(rb"<!(?:DOCTYPE|ENTITY)", re.IGNORECASE)
# Character data and comments are text, not markup: a `<!DOCTYPE html>` that a feed carries inside a
# CDATA section (an embedded page) declares nothing. Matched left to right, so whichever of the two
# opens first owns everything up to its own terminator; one that never closes is not removed.
_XML_TEXT_ONLY = re.compile(rb"<!--.*?-->|<!\[CDATA\[.*?\]\]>", re.DOTALL)
_SCHEMES = ("http", "https")


class DiscoveryError(RuntimeError):
    """Discovery was asked something it cannot do (not: a channel document was bad)."""


@dataclass(frozen=True)
class ChannelEntry:
    """One thing a channel document lists, in document order."""

    position: int
    relation: str
    url_raw: str | None
    url: str | None
    hints: Mapping[str, str]
    problem: str | None = None


@dataclass(frozen=True)
class ParsedChannelDocument:
    outcome: str
    format: str | None
    entries: tuple[ChannelEntry, ...]
    problems: tuple[str, ...]
    base_url: str


# --- parsing --------------------------------------------------------------------------------------


def _local(tag: Any) -> str:
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def _namespace(tag: Any) -> str:
    return tag[1:].split("}", 1)[0] if isinstance(tag, str) and tag.startswith("{") else ""


def _text(element: ET.Element | None) -> str:
    return re.sub(r"\s+", " ", "".join(element.itertext())).strip() if element is not None else ""


def _child(element: ET.Element, *names: str) -> ET.Element | None:
    """The first direct child with one of these local names, in the parent's own namespace or none."""
    for child in element:
        if _local(child.tag) in names and _namespace(child.tag) in ("", _namespace(element.tag)):
            return child
    return None


def resolve_url(raw: str | None, base_url: str) -> tuple[str | None, str | None]:
    """``(absolute URL without fragment, problem)``. Only ``http(s)`` URLs are candidates."""
    if raw is None or not raw.strip():
        return None, "no_link"
    text = raw.strip()
    if re.search(r"[\x00-\x20\x7f]", text):
        return None, "invalid_url"
    try:
        absolute = urldefrag(urljoin(base_url, text)).url
        parts = urlsplit(absolute)
    except ValueError:
        return None, "invalid_url"
    if parts.scheme not in _SCHEMES:
        return None, "not_http"
    if not parts.hostname:
        return None, "invalid_url"
    return absolute, None


def parse_channel_document(body: bytes, *, document_url: str, declared_content_type: str = "unknown") -> ParsedChannelDocument:
    """Parse one channel document. Never raises on bad content: an unparseable document is an
    outcome with its reason, and a listed thing without a usable URL is an entry with a problem.
    """
    if not isinstance(body, bytes):
        raise DiscoveryError("a channel document is bytes")
    if not body.strip():
        return ParsedChannelDocument(OUTCOME_UNPARSEABLE, None, (), ("empty_document",), document_url)
    # The bytes decide, not the header: feeds are often served as text/html and listings as
    # text/xml. The declared type only breaks the tie for something that is not XML at all.
    declared_html = declared_content_type in ("text/html", "application/xhtml+xml")
    # White space in front of the document is dropped for reading (F10). The preserved bytes are the received ones.
    body = body.lstrip(b" \t\r\n")
    if _HTML_START.match(_XML_DECLARATION.sub(b"", body[:4096], count=1)):
        return _parse_html(body, document_url)
    if _FORBIDDEN_XML.search(_XML_TEXT_ONLY.sub(b"", body)):
        # No DTD, no entity declarations: nothing a feed or sitemap needs, and the classic way to
        # make an XML parser expand or fetch something. Looked for in the markup only — not in
        # CDATA sections and comments, where the same characters are content (canary finding F5).
        return ParsedChannelDocument(OUTCOME_UNPARSEABLE, None, (), ("dtd_or_entity_declaration_refused",), document_url)
    try:
        root = ET.fromstring(body)
    except ET.ParseError as error:
        if declared_html:
            return _parse_html(body, document_url)
        return ParsedChannelDocument(OUTCOME_UNPARSEABLE, None, (), (f"invalid_xml: {error}",), document_url)
    name = _local(root.tag)
    if name in ("rss", "rdf"):
        return _parse_rss(root, document_url)
    if name == "feed":
        return _parse_atom(root, document_url)
    if name == "urlset":
        return _parse_sitemap(root, document_url, "url", "sitemap_urlset", RELATION_ITEM)
    if name == "sitemapindex":
        return _parse_sitemap(root, document_url, "sitemap", "sitemap_index", RELATION_CHILD_DOCUMENT)
    if name == "html":
        return _parse_html(body, document_url)
    return ParsedChannelDocument(OUTCOME_UNPARSEABLE, None, (), (f"unknown_root_element: {name}",), document_url)


def _entries(raw: list[tuple[str, str | None, dict[str, str]]], base_url: str) -> tuple[ChannelEntry, ...]:
    out = []
    for position, (relation, url_raw, hints) in enumerate(raw):
        url, problem = resolve_url(url_raw, base_url)
        out.append(ChannelEntry(position, relation, url_raw, url, {k: v for k, v in hints.items() if v}, problem))
    return tuple(out)


def _next_links(element: ET.Element) -> list[tuple[str, str | None, dict[str, str]]]:
    """Atom-style ``<link rel="next" href>`` children: pagination the document itself declares."""
    return [
        (RELATION_NEXT_PAGE, child.get("href"), {})
        for child in element
        if _local(child.tag) == "link" and (child.get("rel") or "").lower() == "next" and child.get("href")
    ]


def _parse_rss(root: ET.Element, base_url: str) -> ParsedChannelDocument:
    channel = next((child for child in root if _local(child.tag) == "channel"), root)
    items = [e for parent in {id(root): root, id(channel): channel}.values() for e in parent if _local(e.tag) == "item"]
    raw = []
    for item in items:
        link, guid = _child(item, "link"), _child(item, "guid")
        url_raw = _text(link) or (link.get("href") if link is not None else None)
        if not url_raw and guid is not None and (guid.get("isPermaLink") or "true").lower() != "false":
            url_raw = _text(guid)  # RSS 2.0: a guid is a permalink unless it says otherwise
        raw.append((RELATION_ITEM, url_raw or None,
                    {"title": _text(_child(item, "title")),
                     "published": _text(_child(item, "pubdate")) or _text(next((c for c in item if _local(c.tag) == "date"), None)),
                     "guid": _text(guid)}))
    return ParsedChannelDocument(OUTCOME_PARSED, "rss", _entries(raw + _next_links(channel), base_url), (), base_url)


def _parse_atom(root: ET.Element, base_url: str) -> ParsedChannelDocument:
    raw = []
    for entry in (child for child in root if _local(child.tag) == "entry"):
        links = [c for c in entry if _local(c.tag) == "link" and c.get("href")]
        chosen = next((c for c in links if (c.get("rel") or "alternate").lower() == "alternate"), None)
        raw.append((RELATION_ITEM, chosen.get("href") if chosen is not None else None,
                    {"title": _text(_child(entry, "title")), "published": _text(_child(entry, "published")),
                     "updated": _text(_child(entry, "updated")), "guid": _text(_child(entry, "id"))}))
    return ParsedChannelDocument(OUTCOME_PARSED, "atom", _entries(raw + _next_links(root), base_url), (), base_url)


def _parse_sitemap(root: ET.Element, base_url: str, element: str, name: str, relation: str) -> ParsedChannelDocument:
    """Only ``<loc>`` directly under ``<url>`` / ``<sitemap>`` in the sitemap's own namespace:
    image, video and other extension locations are not candidates.
    """
    raw = []
    for node in (child for child in root if _local(child.tag) == element and _namespace(child.tag) == _namespace(root.tag)):
        news = next((c for c in node if _local(c.tag) == "news"), None)
        hints = {"lastmod": _text(_child(node, "lastmod"))}
        if news is not None:
            hints["title"] = _text(next((c for c in news if _local(c.tag) == "title"), None))
            hints["published"] = _text(next((c for c in news if _local(c.tag) == "publication_date"), None))
        raw.append((relation, _text(_child(node, "loc")) or None, hints))
    return ParsedChannelDocument(OUTCOME_PARSED, name, _entries(raw, base_url), (), base_url)


class _Listing(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.base: str | None = None
        self.raw: list[tuple[str, str | None, dict[str, str]]] = []
        self.open: tuple[str, list[str]] | None = None
        # One frame per open <article>: where its entries start in `raw`, and its first <time datetime>.
        self.articles: list[list[Any]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        rel = (attributes.get("rel") or "").lower().split()
        if tag == "base" and self.base is None and attributes.get("href"):
            self.base = attributes["href"].strip()  # only the first <base> counts (HTML)
        elif tag == "link" and "next" in rel and attributes.get("href"):
            self.raw.append((RELATION_NEXT_PAGE, attributes["href"], {}))
        elif tag == "a" and "next" in rel and attributes.get("href"):
            self._close()
            self.raw.append((RELATION_NEXT_PAGE, attributes["href"], {}))  # pagination the page declares, not an item
        elif tag == "a" and attributes.get("href") is not None:
            self._close()
            self.open = (attributes["href"], [])
        elif tag == "article":
            self._close()
            self.articles.append([len(self.raw), None])
        elif tag == "time" and self.articles and self.articles[-1][1] is None and (attributes.get("datetime") or "").strip():
            self.articles[-1][1] = attributes["datetime"].strip()

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self._close()
        elif tag == "article" and self.articles:
            self._close()
            start, stated = self.articles.pop()
            if stated:
                # The date a teaser states for itself, as written. A hint, like a feed's pubDate.
                for relation, _, hints in self.raw[start:]:
                    if relation == RELATION_ITEM:
                        hints.setdefault("published", stated)

    def handle_data(self, data: str) -> None:
        if self.open is not None:
            self.open[1].append(data)

    def _close(self) -> None:
        if self.open is not None:
            href, parts = self.open
            self.raw.append((RELATION_ITEM, href, {"title": re.sub(r"\s+", " ", "".join(parts)).strip()}))
            self.open = None


def _parse_html(body: bytes, document_url: str) -> ParsedChannelDocument:
    parser = _Listing()
    parser.feed(body.decode("utf-8", errors="replace"))
    parser.close()
    parser._close()
    base_url = document_url
    if parser.base:
        resolved, problem = resolve_url(parser.base, document_url)
        base_url = resolved if problem is None else document_url
    # An anchor that only names a place in the page (`#top`) lists nothing.
    raw = [entry for entry in parser.raw if not (entry[1] or "").strip().startswith("#")]
    entries = list(_entries(raw, base_url))
    if not any(entry.relation == RELATION_NEXT_PAGE and entry.url for entry in entries):
        # Numbered pagination (`numbered-pagination/1`): the page links to "itself, one page further".
        # Only a link the document carries is followed, and only that one.
        here, number = _listing_page(document_url)
        for index, entry in enumerate(entries):
            if entry.relation == RELATION_ITEM and entry.url and _listing_page(entry.url) == (here, number + 1):
                entries[index] = ChannelEntry(entry.position, RELATION_NEXT_PAGE, entry.url_raw, entry.url, entry.hints, entry.problem)
                break
    return ParsedChannelDocument(OUTCOME_PARSED, "html_listing", tuple(entries), (), base_url)


NUMBERED_PAGINATION = "numbered-pagination/1"
_PAGE_PATH = re.compile(r"^(?P<base>.*?)/(?:page|pagina)/(?P<n>\d{1,5})/?$", re.IGNORECASE)
_PAGE_PARAMETERS = ("page", "pagina", "paged", "pg")


def _listing_page(url: str) -> tuple[tuple[str, str, str, str], int]:
    """``(the listing a URL belongs to, its page number)``. A listing without a page marker is its
    page 1. Recognised markers: a trailing ``/page/N`` or ``/pagina/N`` path, or one of the query
    parameters ``page``, ``pagina``, ``paged``, ``pg`` (never ``p``: that is an article id elsewhere).
    """
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    matched = _PAGE_PATH.match(parts.path)
    if matched:
        return (parts.scheme, host, matched["base"].rstrip("/"), parts.query), int(matched["n"])
    query = parse_qsl(parts.query, keep_blank_values=True)
    for index, (name, value) in enumerate(query):
        if name.lower() in _PAGE_PARAMETERS and value.isdigit() and len(value) <= 5:
            return (parts.scheme, host, parts.path.rstrip("/"), urlencode(query[:index] + query[index + 1:])), int(value)
    return (parts.scheme, host, parts.path.rstrip("/"), parts.query), 1


# --- tables ---------------------------------------------------------------------------------------


def event_id(channel: str, input_fetch_id: str, position: int, observed_url: str | None) -> str:
    """``de1:`` + 32 hex over (channel, input document, position, URL as written)."""
    preimage = canonical_json({"schema": EVENT_SCHEMA, "channel_id": channel, "input_fetch_id": input_fetch_id,
                               "position": position, "observed_url": observed_url})
    return f"{EVENT_ID_PREFIX}:{sha256_bytes(preimage)[:32]}"


def candidate_id(outlet_id: str, url_key: str) -> str:
    """``{outlet_id}:cand:{hash16}`` over the canonical URL key — the key a fetch would be planned for."""
    return f"{outlet_id}:cand:{sha256_bytes(url_key.encode('utf-8'))[:16]}"


_PACKED_EVENT_ID = re.compile(rf"{EVENT_ID_PREFIX}:[0-9a-f]{{32}}")


def _pack_event_id(key: Any) -> Any:
    """The compact dictionary key of an event id (16 bytes instead of a 36-character string). Injective:
    only ids of exactly the form :func:`event_id` makes are packed, every other key stays as it is."""
    return bytes.fromhex(key[len(EVENT_ID_PREFIX) + 1:]) if type(key) is str and _PACKED_EVENT_ID.fullmatch(key) else key


def _unpack_event_id(key: Any) -> Any:
    return f"{EVENT_ID_PREFIX}:{key.hex()}" if type(key) is bytes else key


class _EventLog:
    """Where the rows of ``events.jsonl`` are, in file order (``array`` of offsets), and the means to read one back.

    2026-12-22 (audit LTD-2): the rows were all held as dictionaries — 3.3 KB each in memory for 1 KB in the file, ~10 GB
    resident for the 2.9 GB table. A row is now read from the file when somebody asks for it; what stays in memory is where it is.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.offsets = array("Q")

    def __len__(self) -> int:
        return len(self.offsets)

    def read(self, handle: Any, ordinal: int) -> dict[str, Any]:
        if handle.tell() != self.offsets[ordinal]:
            handle.seek(self.offsets[ordinal])
        line = handle.readline()
        if not line.endswith(b"\n"):
            raise JsonlError(f"{self.path.name}: the row at offset {self.offsets[ordinal]} is gone: the file changed under the tables")
        return json.loads(line.decode("utf-8"))

    def row(self, ordinal: int) -> dict[str, Any]:
        with open(self.path, "rb") as handle:
            return self.read(handle, ordinal)

    def rows_from(self, start: int = 0) -> Iterator[dict[str, Any]]:
        """The rows from the ``start``-th on, in file order: one sequential read, one row in memory at a time."""
        if start >= len(self.offsets):
            return
        with open(self.path, "rb", buffering=1 << 20) as handle:
            for ordinal in range(start, len(self.offsets)):
                yield self.read(handle, ordinal)


class _LoggedRows(_AbstractMapping):
    """A read-only mapping ``key -> row`` of rows that stay in the event file: ``key -> ordinal`` in memory, the row read when
    asked for (and checked to be the row of that key: a file that changed under the tables is refused, not misread).
    Order, length, membership and every row are those of the dictionary of rows it replaces.
    """

    def __init__(self, log: _EventLog, field_name: str, *, packed: bool = False) -> None:
        self._log, self._field, self._packed = log, field_name, packed
        self._ordinal: dict[Any, int] = {}

    def _key(self, key: Any) -> Any:
        return _pack_event_id(key) if self._packed else key

    def _checked(self, key: Any, row: dict[str, Any]) -> dict[str, Any]:
        if row.get(self._field) != key:
            raise JsonlError(f"{self._log.path.name}: the row of {key!r} is not where it was read: the file changed under the tables")
        return row

    def __getitem__(self, key: Any) -> dict[str, Any]:
        return self._checked(key, self._log.row(self._ordinal[self._key(key)]))

    def __contains__(self, key: Any) -> bool:
        return self._key(key) in self._ordinal

    def __iter__(self) -> Iterator[Any]:
        return (_unpack_event_id(key) for key in self._ordinal) if self._packed else iter(self._ordinal)

    def __len__(self) -> int:
        return len(self._ordinal)

    def _items(self) -> Iterator[tuple[Any, dict[str, Any]]]:
        if not self._ordinal:
            return                                  # no row, so possibly no file
        with open(self._log.path, "rb", buffering=1 << 20) as handle:
            for packed, ordinal in self._ordinal.items():
                key = _unpack_event_id(packed) if self._packed else packed
                yield key, self._checked(key, self._log.read(handle, ordinal))

    def items(self) -> ItemsView:                   # type: ignore[override]
        return _Items(self)

    def values(self) -> ValuesView:                 # type: ignore[override]
        return _Values(self)


class _Items(ItemsView):
    def __iter__(self) -> Iterator[tuple[Any, dict[str, Any]]]:
        return self._mapping._items()


class _Values(ValuesView):
    def __iter__(self) -> Iterator[dict[str, Any]]:
        return (row for _, row in self._mapping._items())

    def __contains__(self, value: object) -> bool:
        return any(row == value for row in self)


CHILD_PROJECTION = ("channel_id", "relation", "problem", "run_id", "resolved_url", "hints", "input_fetch_id")
BUDGET_EXHAUSTED = "candidate_budget_exhausted"


class DiscoveryTables:
    """Append-only discovery evidence of one workspace.

    ``events`` and the first event of a candidate are read from the file when asked for, not held (see :class:`_EventLog`):
    the answer of every query is the one the all-in-memory tables gave. What is kept in memory is where each row is, and
    the few rows :func:`read_unchanged` asks about on every pass. ``events_from(n)`` is the way to follow the table as it
    grows (one sequential read from the n-th row on).
    """

    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)
        self._inputs, self._events, self._candidates = (self.directory / f"{name}.jsonl" for name in ("inputs", "events", "candidates"))
        seen = {name: _stat(path) for name, path in self._paths().items()}
        self.inputs = read_chained(self._inputs, INPUT_SCHEMA)
        self._log = _EventLog(self._events)
        self.events = _LoggedRows(self._log, "event_id", packed=True)
        self._first_event = _LoggedRows(self._log, "candidate_id")
        self._child_rows: list[tuple[Any, ...]] = []
        self._cut_documents: set[tuple[Any, Any]] = set()
        late = self._load_events()
        if late["keyed"] is not None:
            raise late["keyed"]
        self.candidates = keyed(read_rows(self._candidates, CANDIDATE_SCHEMA), lambda row: row["candidate_id"], "candidates")
        self._seen_inputs = {(row["channel_id"], row["input_fetch_id"]) for row in self.inputs}
        if late["candidate"] is not None:
            raise late["candidate"]
        # What the files are as this object holds them: the size, the last line, the modification time. A file that was
        # written to while it was read is not that, and ``current`` says so.
        self._tails = {name: _tail(path) for name, path in self._paths().items()}
        self._exact = all((self._tails[name][0], self._tails[name][3]) == seen[name] for name in seen)

    def _paths(self) -> dict[str, Path]:
        return {"inputs": self._inputs, "events": self._events, "candidates": self._candidates}

    def _load_events(self) -> dict[str, Exception | None]:
        """One pass over the file: the chain is verified as everywhere else, the places of the rows are kept. A row that
        makes ``keyed`` or the first-event index fail is reported after the pass, so that a broken chain anywhere in the
        file is still the error that comes first, as when the file was read whole."""
        late: dict[str, Exception | None] = {"keyed": None, "candidate": None}
        log, index, first = self._log, self.events._ordinal, self._first_event._ordinal
        for offset, _, row, _ in iter_chained(self._events, EVENT_SCHEMA):
            if late["keyed"] is not None:
                continue                                    # only the chain remains to be verified
            try:
                packed = _pack_event_id(row["event_id"])
                held = index.get(packed)
            except (KeyError, TypeError) as error:
                late["keyed"] = error
                continue
            if held is not None:
                # Two rows of one event id: a chained table has no equal rows (the second would have to name the same
                # predecessor), so this is the refusal ``keyed`` made.
                if log.row(held) != row:
                    late["keyed"] = JsonlError(f"discovery events: two different rows for {row['event_id']!r}")
                continue
            log.offsets.append(offset)
            index[packed] = len(log) - 1
            try:
                if row["candidate_id"] is not None:
                    first.setdefault(row["candidate_id"], len(log) - 1)
            except (KeyError, TypeError) as error:
                late["candidate"] = late["candidate"] or error
            self._remember(row)
        return late

    def _remember(self, row: Mapping[str, Any]) -> None:
        """Keep what :func:`read_unchanged` reads of the rows that matter to it: a sitemap index's children (few), and which
        channel documents had entries turned away by a candidate budget (a set of documents, not of the many cut entries)."""
        if row.get("relation") == RELATION_CHILD_DOCUMENT:
            self._child_rows.append(tuple(row.get(name) for name in CHILD_PROJECTION))
        if row.get("problem") == BUDGET_EXHAUSTED:
            self._cut_documents.add((row.get("channel_id"), row.get("input_fetch_id")))

    def events_from(self, start: int = 0) -> Iterator[dict[str, Any]]:
        """The events from the ``start``-th (in file order) on: how to follow a table that grows, without reading it again."""
        return self._log.rows_from(start)

    def current(self) -> bool:
        """Whether the three files are exactly what this object holds: each has the size it was read or appended to, ends in the
        line it ended in then, and was last modified when this object last saw it. When true, reading the files again would give
        these tables again (there is one writer; a foreign or torn append, or a rewrite, changes size, tail or modification time)."""
        return self._exact and all(_tail(path) == self._tails[name] for name, path in self._paths().items())

    def _appended(self, name: str, offset: int, line: bytes) -> None:
        """Note an append of ``line`` at ``offset`` — and that the table is no longer exact if anything else was written meanwhile."""
        end, _, _, _ = self._tails[name]
        after = _tail(self._paths()[name])
        if offset != end or after[0] != offset + len(line):
            self._exact = False
        self._tails[name] = after

    def add_input(self, row: Mapping[str, Any]) -> bool:
        key = (row["channel_id"], row["input_fetch_id"])
        if key in self._seen_inputs:
            return False
        written, offset, line = append_chained_at(self._inputs, INPUT_SCHEMA, row)
        self.inputs.append(written)
        self._seen_inputs.add(key)
        self._appended("inputs", offset, line)
        return True

    def add_event(self, row: Mapping[str, Any]) -> bool:
        if row["event_id"] in self.events:
            return False
        written, offset, line = append_chained_at(self._events, EVENT_SCHEMA, row)
        self._log.offsets.append(offset)
        self.events._ordinal[_pack_event_id(row["event_id"])] = len(self._log) - 1
        if row["candidate_id"] is not None:
            self._first_event._ordinal.setdefault(row["candidate_id"], len(self._log) - 1)
        self._remember(written)
        self._appended("events", offset, line)
        return True

    def first_event_of(self, candidate: str) -> dict[str, Any] | None:
        """The first event (in file order) that listed this candidate."""
        return self._first_event.get(candidate)

    def add_candidate(self, row: Mapping[str, Any]) -> bool:
        if row["candidate_id"] in self.candidates:
            return False
        written, offset, line = append_row_at(self._candidates, CANDIDATE_SCHEMA, row)
        self.candidates[row["candidate_id"]] = written
        self._appended("candidates", offset, line)
        return True


def _stat(path: Path) -> tuple[int, int]:
    try:
        status = path.stat()
    except FileNotFoundError:
        return 0, 0
    return status.st_size, status.st_mtime_ns


def _tail(path: Path) -> tuple[int, int, str, int]:
    """``(size, offset of the last line, sha256 of the last line, modification time)`` of a table, read from its tail."""
    size, offset, line = last_line(path)
    return size, offset, sha256_bytes(line), _stat(path)[1]


def without_tracking(url: str, significant: Sequence[str] = ()) -> str:
    """The URL without its ``utm_`` parameters — campaign tags that name where a link was shown, never a page.
    Nothing else is touched: every other parameter, their order, the path and the fragment stay as stated, and a
    ``utm_`` parameter an outlet declares significant is kept. The URL key never held these parameters; this is
    about the request (finding F13: a site that redirects them away costs two requests per article).
    """
    parts = urlsplit(url)
    if "utm_" not in parts.query:
        return url
    kept = [pair for pair in parts.query.split("&")
            if not (pair.partition("=")[0].startswith("utm_") and pair.partition("=")[0] not in significant)]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "&".join(kept), parts.fragment))


def https_for_registered_host(url: str, web_origins: Sequence[str]) -> str | None:
    """The https form of an http URL whose host the outlet has registered under https and not under
    http — or None, which is every other case. A publisher's own sitemap or feed sometimes states its pages
    with the old scheme (canary finding F8); the page is the registered origin's. Nothing is widened: the host must
    be registered, no port may be stated, and an outlet that registers the http origin itself is left alone.
    """
    parts = urlsplit(url)
    if parts.scheme != "http" or not parts.hostname or parts.port is not None or parts.username is not None:
        return None
    host = parts.netloc.lower()
    origins = {origin.lower().rstrip("/") for origin in web_origins}
    if f"https://{host}" not in origins or f"http://{host}" in origins:
        return None
    return urlunsplit(("https", parts.netloc, parts.path, parts.query, parts.fragment))


def candidate_from_event(event: Mapping[str, Any]) -> dict[str, Any]:
    """The candidate row an event gives rise to. A candidate is *derived* state: this function is
    the whole derivation, used when a candidate is created and when a store is checked.
    """
    return {"candidate_id": event["candidate_id"], "outlet_id": event["outlet_id"], "url_key": event["url_key"],
            "fetch_url": event["resolved_url"], "first_event_id": event["event_id"],
            "first_channel_id": event["channel_id"], "first_listed_at": event["discovered_at"]}


# --- a discovery pass over one channel --------------------------------------------------------------


@dataclass(frozen=True)
class DiscoveryBudget:
    """Hard limits of one discovery pass. All four are required: there is no unbounded default."""

    max_depth: int
    max_documents: int
    max_candidates: int
    max_bytes: int

    def __post_init__(self) -> None:
        for name in ("max_depth", "max_documents", "max_candidates", "max_bytes"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise DiscoveryError(f"{name} must be a non-negative integer: {value!r}")


@dataclass(frozen=True)
class ChannelDocument:
    """A channel document as handed to discovery: bytes plus the identity of the fetch that got them."""

    requested_url: str
    final_url: str
    fetch_id: str
    body: bytes
    content_type: str = "unknown"
    content_encoding: str = "identity"


@dataclass(frozen=True)
class DocumentUnavailable:
    """The provider could not supply a channel document (denied, failed, error status)."""

    requested_url: str
    reason: str
    fetch_id: str | None = None


EXPANSION_ORDER = "expansion-order/2"   # /2: a child read before and stated unchanged is skipped (CPD-0020)
# Sitemaps that by a widespread naming convention list something other than articles (taxonomy,
# author and static pages, media). They are read last, never skipped: the name is a convention of
# sitemap generators, not a fact about an outlet.
_LATE_CHILD = re.compile(r"(?:^|[^a-z0-9])(?:category|categories|categoria|categorias|tag|tags|post_tag|etiqueta|etiquetas|"
                         r"author|authors|autor|autores|page|pages|pagina|paginas|attachment|image|images|video|videos)(?:[^a-z0-9]|$)")
_EARLY_CHILD = re.compile(r"(?:^|[^a-z0-9])(?:news|noticias)(?:[^a-z0-9]|$)")


def hint_instant(text: str | None) -> datetime | None:
    """A date hint of a channel as an instant: ISO 8601 (a date without a time is its midnight) or
    the RFC 822 form of feeds; a value without an offset is read as UTC; anything else is ``None``.
    Used to *order* entries, never to date a document.
    """
    if not text or not text.strip():
        return None
    for parse in (datetime.fromisoformat, parsedate_to_datetime):
        try:
            value = parse(text.strip())
        except (TypeError, ValueError):
            continue
        return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
    return None


BUDGET_ORDER = "candidate-budget-order/1"


def entry_instant(hints: Mapping[str, str]) -> datetime | None:
    """When a channel says an entry is from: its publication hint, else its last modification."""
    return hint_instant(hints.get("published")) or hint_instant(hints.get("updated")) or hint_instant(hints.get("lastmod"))


def read_unchanged(tables: "DiscoveryTables", channel_id: str, *, before_run: str | None = None) -> dict[str, str]:
    """``{child URL: the lastmod its index stated when it was read}`` for the children of this channel
    that an earlier pass read completely: parsed, and with no entry turned away by a candidate budget.
    A child the index still states with that same ``lastmod`` has nothing new by its own account.

    ``before_run``: leave out what that run itself read. A run that is resumed repeats its own
    requests so that what it records is the same evidence (CPD-0009); it does not skip them.
    """
    parsed = {(row["run_id"], row["document_url"]): row["input_fetch_id"] for row in tables.inputs
              if row["channel_id"] == channel_id and row["outcome"] == OUTCOME_PARSED and row.get("depth", 0) > 0
              and row["run_id"] != before_run}
    # Only the children events and the documents a budget cut (``DiscoveryTables._remember``), the children in file order: the
    # same answer as asking every event, without reading the whole event table at every pass (2026-12-22, audit LTD-2).
    rows = [dict(zip(CHILD_PROJECTION, held)) for held in tables._child_rows]
    cut = {fetch for channel, fetch in tables._cut_documents if channel == channel_id}
    out: dict[str, str] = {}
    for row in rows:
        if row["channel_id"] == channel_id and row["relation"] == RELATION_CHILD_DOCUMENT and row["resolved_url"]:
            read_as = parsed.get((row["run_id"], row["resolved_url"]))
            stated = (row["hints"].get("lastmod") or "").strip()
            if read_as is not None and read_as not in cut and stated:
                out[row["resolved_url"]] = stated
    return out


def expansion_priority(entry: ChannelEntry) -> tuple[int, int, float, int]:
    """The order in which the documents a sitemap index names are read (``expansion-order/1``).

    A budget rarely reaches every child of an index, so which ones are read is a decision and is
    made here, deterministically, from what the index itself says: first a child whose name marks
    it as a news sitemap, last one whose name marks it as a taxonomy, author, page or media
    sitemap; within each class the most recently modified first (``lastmod``), a child without a
    readable ``lastmod`` after those with one; document order breaks every tie.
    """
    name = urlsplit(entry.url or "").path.rsplit("/", 1)[-1].lower()
    rank = 0 if _EARLY_CHILD.search(name) else 2 if _LATE_CHILD.search(name) else 1
    modified = hint_instant(entry.hints.get("lastmod"))
    return (rank, 0 if modified is not None else 1, -modified.timestamp() if modified is not None else 0.0, entry.position)


@dataclass
class DiscoveryResult:
    channel_id: str
    documents_asked: int = 0
    documents_read: int = 0
    bytes_read: int = 0
    events_new: int = 0
    events_seen: int = 0
    candidates_new: list[str] = field(default_factory=list)
    candidates_listed: list[str] = field(default_factory=list)
    stopped_by: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    # Documents the channel named and this pass did not ask for, with the limit that was the reason.
    not_read: list[dict[str, str]] = field(default_factory=list)


Provider = Callable[[str, int], "ChannelDocument | DocumentUnavailable"]


def discover_channel(
    tables: DiscoveryTables,
    rules: OutletUrlRules,
    *,
    channel_id: str,
    start_url: str,
    provider: Provider,
    budget: DiscoveryBudget,
    run_id: str,
    discovered_at: datetime,
) -> DiscoveryResult:
    """Read a channel and everything it names within the budget; record inputs, events, candidates.

    ``provider(url, depth)`` supplies each channel document (in production: the fetcher behind the
    policy gate; in tests: recorded bytes). Breadth-first; events are recorded in document order,
    and the documents an index names are *read* in the order of :func:`expansion_priority` — so the
    same documents always give the same rows in the same order. Idempotent: an input, an event or a
    candidate that is already recorded is not recorded again.

    ``max_documents`` bounds the documents **asked for**: one the provider could not supply (a
    refusal, a 404) has used its place. What a pass named and did not ask for is in ``not_read``.
    """
    if not is_channel_id(channel_id) or not channel_id.startswith(f"{rules.outlet_id}:ch:"):
        raise DiscoveryError(f"{channel_id!r} is not a channel of {rules.outlet_id}")
    at = format_instant(discovered_at)
    result = DiscoveryResult(channel_id)
    queue: deque[tuple[str, int, str | None]] = deque([(start_url, 0, None)])
    visited_urls: set[str] = set()
    visited_bodies: set[str] = set()
    unchanged = read_unchanged(tables, channel_id, before_run=run_id)   # what earlier runs read, as of the start of this pass

    def stop(reason: str) -> None:
        if reason not in result.stopped_by:
            result.stopped_by.append(reason)

    while queue:
        if result.documents_asked >= budget.max_documents:
            stop("max_documents")
            break
        url, depth, parent = queue.popleft()
        if url in visited_urls:
            result.notes.append(f"cycle_or_repeat_not_followed: {url}")
            continue
        visited_urls.add(url)
        result.documents_asked += 1
        document = provider(url, depth)
        base_row = {"run_id": run_id, "channel_id": channel_id, "document_url": url, "depth": depth,
                    "parent_fetch_id": parent, "read_at": at, "parser": PARSER_VERSION}
        if isinstance(document, DocumentUnavailable):
            # No fetch record exists for a request the gate refused: the row is keyed by run and URL,
            # so that the same refusal in a later run is a later observation, not a repeat.
            unfetched = f"unavailable:{run_id}:{sha256_bytes(url.encode('utf-8'))[:16]}"
            tables.add_input({**base_row, "input_fetch_id": document.fetch_id or unfetched,
                              "outcome": OUTCOME_UNAVAILABLE, "format": None, "problems": [document.reason],
                              "body_sha256": None, "entries": 0})
            result.notes.append(f"unavailable: {url}: {document.reason}")
            continue
        body_sha256 = sha256_bytes(document.body)
        if result.bytes_read + len(document.body) > budget.max_bytes:
            stop("max_bytes")
            break
        result.documents_read += 1
        result.bytes_read += len(document.body)
        if body_sha256 in visited_bodies:
            result.notes.append(f"same_bytes_as_an_earlier_document_not_reparsed: {url}")
            continue
        visited_bodies.add(body_sha256)
        try:
            parsed = parse_channel_document(decode_content(document.body, document.content_encoding),
                                            document_url=document.final_url, declared_content_type=document.content_type)
        except ContentDecodingError as error:
            parsed = ParsedChannelDocument(OUTCOME_UNPARSEABLE, None, (), (error.reason,), document.final_url)
        tables.add_input({**base_row, "input_fetch_id": document.fetch_id, "final_url": document.final_url,
                          "outcome": parsed.outcome, "format": parsed.format, "problems": list(parsed.problems),
                          "body_sha256": require_sha256(body_sha256, "body_sha256"), "entries": len(parsed.entries)})
        if parsed.outcome != OUTCOME_PARSED:
            result.notes.append(f"unparseable: {url}: {'; '.join(parsed.problems)}")
            continue

        named: list[ChannelEntry] = []
        rows = []
        for entry in parsed.entries:
            identifier = event_id(channel_id, document.fetch_id, entry.position, entry.url_raw)
            row = {"event_id": identifier, "run_id": run_id, "channel_id": channel_id, "outlet_id": rules.outlet_id,
                   "input_fetch_id": document.fetch_id, "position": entry.position, "relation": entry.relation,
                   "observed_url": entry.url_raw, "resolved_url": entry.url, "hints": dict(entry.hints),
                   "problem": entry.problem, "url_key": None, "candidate_id": None, "discovered_at": at,
                   "parser": PARSER_VERSION}
            if entry.url is not None and entry.relation == RELATION_ITEM:
                secure = https_for_registered_host(entry.url, rules.web_origins)
                if secure is not None:                       # the observed URL stays as it was stated; the hint says what was done
                    row["resolved_url"], row["hints"] = secure, {**row["hints"], "scheme_read_as": "https"}
                plain = without_tracking(row["resolved_url"], rules.significant_query_params)
                if plain != row["resolved_url"]:
                    row["resolved_url"], row["hints"] = plain, {**row["hints"], "tracking_parameters_removed": "utm_"}
                try:
                    row["url_key"] = canonical_url_key(rules, requested_url=row["resolved_url"]).key
                    row["candidate_id"] = candidate_id(rules.outlet_id, row["url_key"])
                except OffOriginError:
                    row["problem"] = "off_origin"
                except IdentityError:
                    row["problem"] = "invalid_url"
            rows.append((entry, row))
        # Who gets what is left of the candidate budget (`candidate-budget-order/1`): when a document
        # lists more new candidates than fit, the newest dated ones first, then the undated in
        # document order. Events stay in document order; only the allotment is ordered.
        fresh: dict[str, tuple[int, float, int]] = {}
        for entry, row in rows:
            if row["candidate_id"] is not None and row["candidate_id"] not in tables.candidates and row["candidate_id"] not in fresh:
                stated = entry_instant(entry.hints)
                fresh[row["candidate_id"]] = (0 if stated is not None else 1, -stated.timestamp() if stated is not None else 0.0, entry.position)
        room = max(0, budget.max_candidates - len(result.candidates_new))
        granted = set(sorted(fresh, key=fresh.__getitem__)[:room]) if len(fresh) > room else set(fresh)
        if len(fresh) > room:
            stop("max_candidates")
        for entry, row in rows:
            is_new_candidate = row["candidate_id"] in granted and row["candidate_id"] not in tables.candidates
            if row["candidate_id"] in fresh and row["candidate_id"] not in granted:
                row["candidate_id"], row["problem"] = None, "candidate_budget_exhausted"
            if tables.add_event(row):
                result.events_new += 1
            else:
                result.events_seen += 1
            if row["candidate_id"] is not None:
                if is_new_candidate:
                    # From the first event that ever listed it — not necessarily this one: an
                    # earlier pass may have been interrupted between its event and its candidate.
                    tables.add_candidate(candidate_from_event(tables.first_event_of(row["candidate_id"])))
                    result.candidates_new.append(row["candidate_id"])
                if row["candidate_id"] not in result.candidates_listed:
                    result.candidates_listed.append(row["candidate_id"])
            if entry.url is not None and entry.relation in (RELATION_CHILD_DOCUMENT, RELATION_NEXT_PAGE):
                named.append(entry)
        # Read order of what this document names: children of an index by priority, then pagination.
        named.sort(key=lambda e: (e.relation != RELATION_CHILD_DOCUMENT, *(expansion_priority(e) if e.relation == RELATION_CHILD_DOCUMENT else (0, 0, 0.0, e.position))))
        for entry in named:
            if depth + 1 > budget.max_depth:
                stop("max_depth")
                result.not_read.append({"url": entry.url, "reason": "max_depth"})
            elif entry.url in visited_urls or any(entry.url == queued for queued, _, _ in queue):
                result.notes.append(f"cycle_or_repeat_not_followed: {entry.url}")
            elif (entry.relation == RELATION_CHILD_DOCUMENT and unchanged.get(entry.url)
                  and unchanged[entry.url] == (entry.hints.get("lastmod") or "").strip()):
                # `expansion-order/2`: read before, completely, and stated unchanged since — not a request.
                result.notes.append(f"unchanged_since_read_not_asked_again: {entry.url}")
            else:
                queue.append((entry.url, depth + 1, document.fetch_id))
    result.not_read.extend({"url": url, "reason": result.stopped_by[-1] if result.stopped_by else "not_reached"} for url, _, _ in queue
                           if url not in visited_urls)
    return result
