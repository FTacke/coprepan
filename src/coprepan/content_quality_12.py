"""``content-quality/12`` -- ``/11`` plus the publisher-bound rules for El Observador (UY), approved on 2026-12-27 (CPD-0080). Pure.

Every added rule applies to one host, ``www.elobservador.com.uy``; for every other address the decision is ``/11``'s, unchanged.
Evidence: what that publisher itself puts on its page.

* **A hidden element is not a shown wall** (the mechanism of ``/8``): the page carries its subscription and registration templates
  in ``<div ... hidden>``; wall prompts are counted in the page without the subtrees its own markup hides.
* **Public access needs positive evidence.** The article's JSON-LD says ``isAccessibleForFree: true`` (and marks no part as not
  free) **and** its article body carries the publisher's class ``content-free-true`` and neither ``content-free-false`` nor
  ``content-protected-true``. Anything else is ``access_unclear`` (unsure): not admitted, not rejected as bad material.
* **Demonstrable advertising** (``sponsored``): the page's own content type ``window.objectType = "PubliNota"``, or the article's
  stated section ``Brand Studio``. (The ``/brand-studio/`` address is already ``/8``'s rule.) A "CONTENIDO PATROCINADO" line is
  **not** read: ordinary articles carry it in a widget of the page frame.
* **A pure service listing** (``service_page``: lottery results, outage and road-closure lists): at least
  :data:`LISTING_LIST_SHARE` of the BODY blocks are list items **and** the BODY paragraphs hold fewer than
  :data:`LISTING_PROSE_WORDS` words. A measure of the text's structure; no title, address or tag word is read. Both thresholds
  were set for this publisher on development pages (design ``docs/intake/validation/CQ12_DESIGN_2026-12-27.md``).

The admission condition of an outlet (registry ``own_editorial_material_only``) is **not** part of this rule set: it is the gate
``coprepan.own_material``, which holds under every rule set. ``/5`` to ``/11`` are not edited.
"""

from __future__ import annotations

import re
from typing import Any, Mapping
from urllib.parse import urlsplit

from coprepan import content_quality as Q
from coprepan import content_quality_8 as Q8
from coprepan import content_quality_9 as Q9
from coprepan import content_quality_10 as Q10
from coprepan import content_quality_11 as Q11
from coprepan import extraction as E

RULESET_12 = "content-quality/12"
ACCESS_FEATURES_VERSION_5 = "access-features/5"
HOST = "www.elobservador.com.uy"
ADVERTORIAL_TYPE = "PubliNota"
ADVERTORIAL_SECTION = "brand studio"
FREE_CLASS = "content-free-true"
NOT_PUBLIC_CLASSES = frozenset({"content-free-false", "content-protected-true"})
LISTING_LIST_SHARE = 0.4
LISTING_PROSE_WORDS = 300

_OBJECT_TYPE = re.compile(r"window\.objectType\s*=\s*\"([^\"]*)\"")
_CLASS = re.compile(r"<(?:article|div)\b[^>]*?\sclass\s*=\s*\"([^\"]*\barticle-body\b[^\"]*)\"", re.I)


def _host(url: str | None) -> str:
    return (urlsplit(url or "").hostname or "")


def publisher_statements(html: str, record: Mapping[str, Any] | None) -> dict[str, Any]:
    """What an El Observador page says about itself, and the shape of its extracted BODY."""
    sections: set[str] = set()
    for data in Q._json_ld(html):
        for node in Q9._nodes(data):
            if Q._types_of(node) & Q.ARTICLE_CONTENT_TYPES:
                value = node.get("articleSection")
                sections.update(v.strip() for v in (value if isinstance(value, list) else [value]) if isinstance(v, str))
    shown = Q8.without_hidden(html)
    body = None if record is None else [b for b in record["blocks"] if b["role"] == E.ROLE_BODY]
    return {
        "object_types": sorted(set(_OBJECT_TYPE.findall(html))),
        "sections": sorted(sections),
        "body_classes": sorted({token for found in _CLASS.findall(shown) for token in found.split()
                                if token.startswith(("content-free", "content-protected"))}),
        "body_list_share": None if body is None else
                           round(sum(1 for b in body if b["kind"] == "list_item") / len(body), 3) if body else 0.0,
        "body_prose_words": None if body is None else
                            sum(len(Q._WORD.findall(b["text"])) for b in body if b["kind"] == "paragraph"),
    }


def access_features(html: str, record: Mapping[str, Any] | None = None, url: str | None = None) -> dict[str, Any]:
    """``access-features/5``: ``/4``; for El Observador the wall prompts of the **shown** page and ``publisher``."""
    four = Q11.access_features(html, record, url)
    out = {**four, "version": ACCESS_FEATURES_VERSION_5, "publisher": None}
    if _host(url) != HOST:
        return out
    shown = Q8.without_hidden(html)
    hits = four["paywall_prompt_hits"] if shown == html else Q.access_features(shown)["paywall_prompt_hits"]
    out.update(paywall_prompt_hits=hits, hidden_paywall_prompt_hits=max(0, four["paywall_prompt_hits"] - hits),
               publisher=publisher_statements(html, record))
    return out


def _as_four(access: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if access is None:
        return None
    if access.get("version") != ACCESS_FEATURES_VERSION_5:
        raise ValueError(f"{RULESET_12} reads {ACCESS_FEATURES_VERSION_5}, not {access.get('version')!r}")
    return {**{k: v for k, v in access.items() if k != "publisher"}, "version": Q10.ACCESS_FEATURES_VERSION_4}


def public_access_evident(access: Mapping[str, Any]) -> bool:
    """The positive evidence of public access El Observador gives (module docstring). Absence of evidence is not evidence."""
    classes = set((access.get("publisher") or {}).get("body_classes", ()))
    return (access.get("declared_not_free") is False and not access.get("paywalled_parts") and FREE_CLASS in classes
            and not classes & NOT_PUBLIC_CLASSES)


def publisher_rules(access: Mapping[str, Any] | None) -> tuple[list[str], list[str], dict[str, Any]]:
    """``(rejections, unsure, evidence)`` of the El Observador rules for one page's access features."""
    if access is None or access.get("publisher") is None:
        return [], ["access_unknown"], {}
    said = access["publisher"]
    rejections: list[str] = []
    unsure: list[str] = []
    found: dict[str, Any] = {}
    advertising = [name for name, hit in (
        ("object_type", ADVERTORIAL_TYPE in said["object_types"]),
        ("section", ADVERTORIAL_SECTION in {s.lower() for s in said["sections"]})) if hit]
    if advertising:
        rejections.append("sponsored")
        found["advertising"] = advertising
    share, prose = said["body_list_share"], said["body_prose_words"]
    if share is None:
        unsure.append("access_unknown")
    elif share >= LISTING_LIST_SHARE and prose < LISTING_PROSE_WORDS:
        rejections.append("service_page")
        found["service_listing"] = {"list_share": share, "prose_words": prose}
    if not public_access_evident(access):
        unsure.append("access_unclear")
    return rejections, unsure, found


def _apply(decision: dict[str, Any], url: str | None, access: Mapping[str, Any] | None) -> dict[str, Any]:
    decision = dict(decision, ruleset=RULESET_12)
    if _host(url) != HOST:
        return decision
    rejections, unsure, found = publisher_rules(access)
    reasons = list(decision["reasons"])
    reasons += [r for r in rejections if r not in reasons]
    doubts = list(decision.get("unsure", []))
    doubts += [r for r in unsure if r not in doubts]
    decision["reasons"], decision["unsure"] = reasons, doubts
    decision["evidence"] = dict(decision["evidence"], access=dict(access) if access is not None else None, publisher=found)
    decision["decision"] = Q.REJECT if reasons else (Q.UNSURE if doubts else Q.ACCEPT)
    return decision


def assess(f: Mapping[str, Any], *, extracted: bool = True, url: str | None = None,
           access: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """One page, as ``/11``; ``access`` comes from this module's :func:`access_features`."""
    return _apply(Q11.assess(f, extracted=extracted, url=url, access=_as_four(access)), url, access)


def assess_corpus(pages: list[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """A set of pages, as ``/11``, with the publisher rules page by page."""
    eleven = Q11.assess_corpus([{**page, "access": _as_four(page.get("access"))} for page in pages])
    return {page["fetch_id"]: _apply(eleven[page["fetch_id"]], page.get("url"), page.get("access")) for page in pages}


__all__ = ["RULESET_12", "ACCESS_FEATURES_VERSION_5", "HOST", "ADVERTORIAL_TYPE", "ADVERTORIAL_SECTION", "FREE_CLASS",
           "NOT_PUBLIC_CLASSES", "LISTING_LIST_SHARE", "LISTING_PROSE_WORDS", "publisher_statements", "public_access_evident",
           "publisher_rules", "access_features", "assess", "assess_corpus"]
