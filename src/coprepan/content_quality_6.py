"""``content-quality/6`` -- a **development candidate**, neither qualified nor adopted (CPD-0054). Pure.

``/5`` unchanged except for one case: on a host where a live access check showed that the publisher's "not free" declaration
restricted nothing, that declaration alone no longer holds a page back. A wall prompt in the page, or a BODY short of what the
page states, still rejects it as ``/5`` does; a wall prompt without a declaration still makes it ``UNSURE``.

``content_quality.py`` is not edited: the frozen ``/5`` stays byte-identical. Evidence is the access check of 2026-12-07
(``docs/intake/quality/access_check_2026-12-07.md``), an observation of one visit per page on that day. A meter that closes
after more articles, or a later change of the publisher's policy, is not excluded by it. ``/6`` needs its own independent
test on documents it was not developed on before it may replace anything.
"""

from __future__ import annotations

from typing import Any, Mapping
from urllib.parse import urlsplit

from coprepan import content_quality as Q

RULESET_6 = "content-quality/6"
#: host -> the observation that entered it. Only hosts whose loaded pages that declared themselves not free (at least two)
#: all showed the complete article (outlet verdict ``declaration_not_a_restriction``).
VERIFIED_DECLARATIONS = {
    "www.semana.com": {"outlet_id": "co_semana", "observed_on": "2026-12-07", "declared_not_free_pages_shown_complete": 5},
    "www.perfil.com": {"outlet_id": "ar_perfil", "observed_on": "2026-12-07", "declared_not_free_pages_shown_complete": 3},
}


def _declaration_only(url: str | None, access: Mapping[str, Any] | None) -> bool:
    """Whether ``/5``'s ``access_unclear`` rests on the declaration of a verified host and on nothing the page shows."""
    if url is None or access is None or (urlsplit(url).hostname or "") not in VERIFIED_DECLARATIONS:
        return False
    declared = bool(access["declared_not_free"]) or access["paywalled_parts"] > 0
    return declared and access["paywall_prompt_hits"] == 0


def _apply(decision: dict[str, Any], url: str | None, access: Mapping[str, Any] | None) -> dict[str, Any]:
    decision = dict(decision, ruleset=RULESET_6)
    if "access_unclear" in decision.get("unsure", []) and _declaration_only(url, access):
        decision["unsure"] = [reason for reason in decision["unsure"] if reason != "access_unclear"]
        decision["declaration_not_a_restriction"] = VERIFIED_DECLARATIONS[urlsplit(url).hostname]
    decision["decision"] = Q.REJECT if decision["reasons"] else (Q.UNSURE if decision.get("unsure") else Q.ACCEPT)
    return decision


def assess(f: Mapping[str, Any], *, extracted: bool = True, url: str | None = None,
           access: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """One page, as :func:`coprepan.content_quality.assess`."""
    return _apply(Q.assess(f, extracted=extracted, url=url, ruleset=Q.RULESET_5, access=access), url, access)


def assess_corpus(pages: list[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """A set of pages, as :func:`coprepan.content_quality.assess_corpus` (templates and duplicates are ``/5``'s)."""
    five = Q.assess_corpus(pages, ruleset=Q.RULESET_5)
    return {page["fetch_id"]: _apply(five[page["fetch_id"]], page.get("url"), page.get("access")) for page in pages}


__all__ = ["RULESET_6", "VERIFIED_DECLARATIONS", "assess", "assess_corpus"]
