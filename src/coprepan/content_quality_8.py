"""``content-quality/8`` -- a **development candidate**, neither qualified nor adopted (access-loss study of 2026-12-25). Pure.

``/5`` unchanged except for two defects found on stored pages (``docs/intake/quality/access_losses_2026-12-25.md``). It is built on
the adopted ``/5``, not on the ``/6`` or ``/7`` candidates.

* **A hidden element is not a shown wall** (``access-features/2``). ``/5`` searches the wall prompt in the whole page minus scripts
  and styles, so a paywall template the page carries but does not show (``<div hidden>``) counts as a wall. ``/8`` searches it in
  the page without the subtrees that the markup itself hides: the ``hidden`` attribute, inline ``display:none`` and inline
  ``visibility:hidden``. ``aria-hidden`` hides nothing from a reader and is not read. Every other access feature is ``/5``'s.
  Hiding is read conservatively, because removing too much could hide a real wall (:func:`without_hidden`).
  A stored page cannot say whether a script shows a hidden element later: a hidden prompt is *no shown wall*, not proof that
  no reader meets one. The publisher's "not free" declaration still keeps such a page ``UNSURE``.
* **Two brand-content sections are paid content** (:data:`BRANDED_PATHS`, ``/5``'s reason ``sponsored``).

``content_quality.py`` is not edited: the frozen ``/5`` stays byte-identical. ``/8`` needs its own independent test on documents it
was not developed on before it may replace anything.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any, Mapping
from urllib.parse import urlsplit

from coprepan import content_quality as Q

RULESET_8 = "content-quality/8"
ACCESS_FEATURES_VERSION_2 = "access-features/2"
#: host -> first path segments that the publisher itself uses for brand content (an address rule, not an inference)
BRANDED_PATHS = {"www.semana.com": ("hablan-las-marcas",), "www.elobservador.com.uy": ("brand-studio",)}

_VOID = frozenset("area base basefont bgsound br col embed frame hr img input keygen link meta param source track wbr".split())
# never taken as hidden: a script-driven page hides its whole document until it has loaded (anti-flicker)
_NEVER_HIDDEN = frozenset({"html", "head", "body"})
_HEADINGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
_CLOSES_P = frozenset("address article aside blockquote details dialog div dl fieldset figcaption figure footer form h1 h2 h3 h4 h5 "
                      "h6 header hr main menu nav ol p pre section table ul".split())
# a start tag that closes an open element of its kind: tag -> (the elements it closes, the elements that end the search)
_IMPLIED_END = {
    "li": (frozenset({"li"}), frozenset({"ul", "ol", "menu"})),
    "dt": (frozenset({"dt", "dd"}), frozenset({"dl"})),
    "dd": (frozenset({"dt", "dd"}), frozenset({"dl"})),
    "tr": (frozenset({"tr"}), frozenset({"table"})),
    "td": (frozenset({"td", "th"}), frozenset({"tr", "table"})),
    "th": (frozenset({"td", "th"}), frozenset({"tr", "table"})),
    "tbody": (frozenset({"thead", "tbody"}), frozenset({"table"})),
    "tfoot": (frozenset({"thead", "tbody"}), frozenset({"table"})),
    "option": (frozenset({"option"}), frozenset({"select", "optgroup", "datalist"})),
    "a": (frozenset({"a"}), frozenset({"table", "td", "th", "button"})),
    "button": (frozenset({"button"}), frozenset({"table", "td", "th"})),
}


def _inline_style(value: str) -> dict[str, str]:
    """The declarations of a ``style`` attribute, names and values lower-cased, ``!important`` dropped; the last one wins."""
    out = {}
    for declaration in re.sub(r"/\*.*?\*/", " ", value, flags=re.S).split(";"):
        name, colon, setting = declaration.partition(":")
        if colon:
            out[name.strip().lower()] = re.sub(r"!\s*important", "", setting, flags=re.I).strip().lower()
    return out


def hidden_by_markup(attrs: list[tuple[str, str | None]]) -> str | None:
    """How an element's own attributes hide it: ``display`` (the ``hidden`` attribute or inline ``display:none``), ``visibility``
    (inline ``visibility:hidden``) or ``None``. A repeated attribute: the first one holds; an inline ``display`` other than
    ``none`` overrides the ``hidden`` attribute."""
    attributes: dict[str, str] = {}
    for name, value in attrs:
        attributes.setdefault(name, value or "")
    style = _inline_style(attributes.get("style", ""))
    if style.get("display") == "none" or ("hidden" in attributes and "display" not in style):
        return "display"
    return "visibility" if style.get("visibility") == "hidden" else None


class _Hidden(HTMLParser):
    """The character spans of the hidden elements of a page: from the start tag to the element's **own** end tag."""

    def __init__(self, text: str) -> None:
        super().__init__(convert_charrefs=True)
        self.text = text
        self.lines = [0, *(match.end() for match in re.finditer("\n", text))]
        self.stack: list[list[Any]] = []          # [tag, start, how it is hidden or None, a descendant makes itself visible]
        self.spans: list[tuple[int, int]] = []

    def _position(self) -> int:
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def _discard(self, closes: frozenset[str], stop: frozenset[str]) -> None:
        """An element the parsing rules end without its own end tag: forgotten, and never dropped."""
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] in closes:
                del self.stack[i:]
                return
            if self.stack[i][0] in stop:
                return

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _CLOSES_P:
            self._discard(frozenset({"p"}), frozenset({"button", "table", "td", "th"}))
        if tag in _IMPLIED_END:
            self._discard(*_IMPLIED_END[tag])
        if tag in _HEADINGS and self.stack and self.stack[-1][0] in _HEADINGS:
            self.stack.pop()
        if tag in _VOID:
            return                                # no content and no end tag: nothing of it is text
        style = next((value or "" for name, value in attrs if name == "style"), "")
        if _inline_style(style).get("visibility") == "visible":
            for entry in self.stack:
                entry[3] = True
        how = None if tag in _NEVER_HIDDEN else hidden_by_markup(attrs)
        self.stack.append([tag, self._position(), how, False])

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)          # in HTML "<div/>" opens a div; a void element is not pushed anyway

    def handle_endtag(self, tag: str) -> None:
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] != tag:
                continue
            _, start, how, revealed = self.stack[i]
            del self.stack[i:]                    # elements still open inside end here too, without a span of their own
            if how == "display" or (how == "visibility" and not revealed):
                close = self.text.find(">", self._position())
                if close >= 0:
                    self.spans.append((start, close + 1))
            return


def without_hidden(html: str) -> str:
    """``html`` without the subtrees its own markup hides (module docstring). Conservative: an element is removed only when its
    own end tag closes it. One that is never closed, or that the parsing rules end otherwise (an ancestor's end tag, a block that
    ends a paragraph, the next list item), stays; so does a ``visibility:hidden`` element with a descendant set visible, and the
    ``html`` and ``body`` elements. A page the parser cannot read stays as it is. Style sheets and scripts are not evaluated."""
    if not re.search(r"hidden|display", html, re.I):
        return html
    parser = _Hidden(html)
    try:
        parser.feed(html)
        parser.close()
    except (AssertionError, ValueError):
        return html
    out, position = [], 0
    for start, end in sorted(parser.spans):
        if start < position:
            continue                              # inside a span already removed
        out += [html[position:start], " "]
        position = end
    out.append(html[position:])
    return "".join(out)


def access_features(html: str, record: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """``access-features/2``: ``access-features/1`` with ``paywall_prompt_hits`` counted in the page without its hidden elements;
    ``hidden_paywall_prompt_hits`` is how many fewer that is (evidence, read by no rule)."""
    one = Q.access_features(html, record)
    shown = without_hidden(html)
    hits = one["paywall_prompt_hits"] if shown == html else Q.access_features(shown)["paywall_prompt_hits"]
    return {**one, "version": ACCESS_FEATURES_VERSION_2, "paywall_prompt_hits": hits,
            "hidden_paywall_prompt_hits": max(0, one["paywall_prompt_hits"] - hits)}


def branded_content(url: str | None) -> bool:
    if url is None:
        return False
    parts = urlsplit(url)
    first = next((segment for segment in parts.path.split("/") if segment), "")
    return first in BRANDED_PATHS.get(parts.hostname or "", ())


def _as_one(access: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """``access`` in the form ``/5``'s access rules read; anything but ``access-features/2`` is refused."""
    if access is None:
        return None
    if access.get("version") != ACCESS_FEATURES_VERSION_2:
        raise ValueError(f"{RULESET_8} reads {ACCESS_FEATURES_VERSION_2}, not {access.get('version')!r}")
    return {**access, "version": Q.ACCESS_FEATURES_VERSION}


def _apply(decision: dict[str, Any], url: str | None, access: Mapping[str, Any] | None) -> dict[str, Any]:
    decision = dict(decision, ruleset=RULESET_8)
    reasons = list(decision["reasons"])
    if branded_content(url) and "sponsored" not in reasons:
        reasons.append("sponsored")
    decision["reasons"] = reasons
    decision["evidence"] = dict(decision["evidence"], access=dict(access) if access is not None else None)
    decision["decision"] = Q.REJECT if reasons else (Q.UNSURE if decision.get("unsure") else Q.ACCEPT)
    return decision


def assess(f: Mapping[str, Any], *, extracted: bool = True, url: str | None = None,
           access: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """One page, as :func:`coprepan.content_quality.assess`; ``access`` comes from this module's :func:`access_features`."""
    return _apply(Q.assess(f, extracted=extracted, url=url, ruleset=Q.RULESET_5, access=_as_one(access)), url, access)


def assess_corpus(pages: list[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """A set of pages, as :func:`coprepan.content_quality.assess_corpus` (templates and duplicates are ``/5``'s)."""
    five = Q.assess_corpus([{**page, "access": _as_one(page.get("access"))} for page in pages], ruleset=Q.RULESET_5)
    return {page["fetch_id"]: _apply(five[page["fetch_id"]], page.get("url"), page.get("access")) for page in pages}


__all__ = ["RULESET_8", "ACCESS_FEATURES_VERSION_2", "BRANDED_PATHS", "hidden_by_markup", "without_hidden", "access_features", "branded_content",
           "assess", "assess_corpus"]
