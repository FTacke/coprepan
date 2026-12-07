#!/usr/bin/env python3
"""A second reading of the objective publisher statements (types, genre, section candidates), written apart from
``publisher-metadata/1`` -- an HTML parser instead of pattern matching (METADATA2_AND_REUSE_DESIGN section 2).

``read(html)`` returns the statements, ``differences(html, url)`` compares them with the layer's harvest. Library only: it opens
no file, no network and no repository evidence.
"""

from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from coprepan import publisher_metadata  # noqa: E402

_ARTICLE_CLASS = re.compile(r"(?:Article|Posting|Report)$")
_SECTION_META = ("article:section", "parsely-section")


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ld: list[str] = []
        self.meta: list[tuple[str, str]] = []
        self._open: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        held = {k.lower(): v or "" for k, v in attrs}
        if tag == "script" and held.get("type", "").strip().lower() == "application/ld+json":
            self._open = []
        elif tag == "meta":
            key = (held.get("property") or held.get("name") or "").strip().lower()
            if key and held.get("content", "").strip():
                self.meta.append((key, held["content"]))

    def handle_data(self, data):
        if self._open is not None:
            self._open.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._open is not None:
            self.ld.append("".join(self._open))
            self._open = None


def _walk(value: Any):
    if isinstance(value, dict):
        yield value
        for held in value.values():
            yield from _walk(held)
    elif isinstance(value, list):
        for held in value:
            yield from _walk(held)


def _clean(value: str) -> str:
    return " ".join(value.split())


def _strings(value: Any) -> list[str]:
    values = value if isinstance(value, list) else [value]
    return [_clean(v) for v in values if isinstance(v, str) and v.strip()]


def read(html: str) -> dict[str, list[str]]:
    page = _Page()
    page.feed(html)
    types, genre, sections, breadcrumb = set(), set(), set(), []
    for block in page.ld:
        try:
            document = json.loads(block.strip(), strict=False)
        except ValueError:
            continue
        for node in _walk(document):
            kinds = _strings(node.get("@type"))
            if any(_ARTICLE_CLASS.search(k) for k in kinds):
                types.update(k for k in kinds if _ARTICLE_CLASS.search(k))
                genre.update(_strings(node.get("genre")))
                sections.update(_strings(node.get("articleSection")))
            if "BreadcrumbList" in kinds and not breadcrumb:
                for item in _walk(node.get("itemListElement")):
                    name = item.get("name")
                    if isinstance(name, str) and name.strip():
                        breadcrumb.append(_clean(name))
    sections.update(_clean(content) for key, content in page.meta if key in _SECTION_META)
    return {"types": sorted(types), "genre": sorted(genre), "sections": sorted(sections), "breadcrumb": sorted(set(breadcrumb))}


def differences(html: str, url: str) -> dict[str, dict[str, list[str]]]:
    """Per field the values only one of the two readings has; ``{}`` when they agree."""
    mine, layer = read(html), publisher_metadata.harvest(html, url=url)
    theirs = {"types": {t for t in layer["article_types"] if _ARTICLE_CLASS.search(t)}, "genre": set(layer["genre"]),
              "sections": {s["value"] for s in layer["sections"]}, "breadcrumb": set(layer["breadcrumb"])}
    out = {}
    for field, held in mine.items():
        only_second, only_layer = sorted(set(held) - theirs[field]), sorted(theirs[field] - set(held))
        if only_second or only_layer:
            out[field] = {"only_second_reading": only_second, "only_layer": only_layer}
    return out


__all__ = ["read", "differences"]
