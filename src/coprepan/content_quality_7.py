"""``content-quality/7`` -- a **development candidate**, neither qualified nor adopted (source requalification of 2026-12-19). Pure.

``/5`` unchanged except where the page itself states its access class. On ``www.nacion.com`` (``cr_la_nacion``, an Arc/Piano
site) every page carries one explicit class of its own, in three places that agree on every stored page of the outlet
(1,091 pages of the scientific ledger's frame): the data layer's ``"Visibility"``, ``content_restrictions.content_code`` and the
tag ``article_<class>``. The classes seen are ``free``, ``metered``, ``premium`` and ``register``. The page's "not free" JSON-LD
declaration is the same on the last three, so ``/5`` cannot tell them apart and holds them all ``UNSURE``. ``/7`` reads the class:

* ``free`` -- ``/5``'s decision stands (no declaration: complete text, no wall -> a candidate for ``ACCEPT``);
* ``premium`` -- the publisher's subscribers-only class: rejected, ``platform_premium`` (codebook §4.6: text behind a real paywall
  is not CORE even when the stored page holds the whole text);
* ``register`` -- the publisher's registration class: rejected, ``registration_required`` (§4.6: registration required is no positive
  CORE);
* ``metered`` -- the free-quota class. ``/5``'s ``UNSURE`` (``access_unclear``) stands, unless ``metered_counts_as_free`` is set: a
  **policy** (CPD-0057 §2, the free reading quota) that a stored page cannot settle (the one live observation, 2026-12-07,
  found one metered page complete and a second hidden by script after the meter). It is off here.

One address rule is added to that, ``BRANDED_PATHS``: a ``/brandvoice/`` page of ``www.nacion.com`` is paid brand content (reason
``sponsored``, ``/5``'s own word), free class or not. It was derived from the requalification's fresh set (five accepted pages that
both annotators called sponsored), so that set is **not** evidence for it.

Hosts and classes are a table, not an inference. A page whose three markers are missing or disagree has no class and is ``/5``'s.
``content_quality.py`` is not edited: the frozen ``/5`` stays byte-identical. ``/7`` needs its own independent test on documents it
was not developed on (``docs/intake/validation/source_requalification_2026-12-19/``) before it may replace anything.
"""

from __future__ import annotations

import re
from typing import Any, Mapping
from urllib.parse import urlsplit

from coprepan import content_quality as Q

RULESET_7 = "content-quality/7"
PLATFORM_CLASSES = ("free", "metered", "premium", "register")
#: host -> the outlet whose pages state their class (the three markers below)
PLATFORM_HOSTS = {"www.nacion.com": {"outlet_id": "cr_la_nacion", "platform": "Arc/Piano"}}
_VISIBILITY = re.compile(r'"Visibility"\s*:\s*"([a-z_]+)"')
_CODE = re.compile(r'"content_restrictions"\s*:\s*\{\s*"content_code"\s*:\s*"([a-z_]+)"')
_TAG = re.compile(r'_articleTags\.push\(\s*"article_([a-z_]+)"\s*\)')
REASON_PREMIUM = "platform_premium"
REASON_REGISTER = "registration_required"


def platform_access_class(html: str, url: str | None) -> str | None:
    """The page's own access class on a host of :data:`PLATFORM_HOSTS`, or ``None`` (another host, a marker missing, markers that
    disagree, a class not in :data:`PLATFORM_CLASSES`)."""
    if url is None or (urlsplit(url).hostname or "") not in PLATFORM_HOSTS:
        return None
    found = {m.group(1) for m in _VISIBILITY.finditer(html)} | {m.group(1) for m in _CODE.finditer(html)} \
        | {m.group(1) for m in _TAG.finditer(html)}
    markers = [bool(_VISIBILITY.search(html)), bool(_CODE.search(html)), bool(_TAG.search(html))]
    if len(found) != 1 or not all(markers):
        return None
    value = next(iter(found))
    return value if value in PLATFORM_CLASSES else None


#: host -> first path segments that the publisher itself uses for paid brand content (an address rule, not an inference). Added
#: **after** the requalification's fresh set showed five accepted ``/brandvoice/`` pages that both independent annotators called
#: sponsored: this rule was derived from that finding, so the fresh set cannot be evidence for it (REQUALIFICATION_RESULT).
BRANDED_PATHS = {"www.nacion.com": ("brandvoice",)}


def branded_content(url: str | None) -> bool:
    if url is None:
        return False
    parts = urlsplit(url)
    first = next((s for s in parts.path.split("/") if s), "")
    return first in BRANDED_PATHS.get(parts.hostname or "", ())


def _apply(decision: dict[str, Any], platform: str | None, metered_counts_as_free: bool, url: str | None = None) -> dict[str, Any]:
    decision = dict(decision, ruleset=RULESET_7, platform_access=platform)
    reasons, unsure = list(decision["reasons"]), list(decision.get("unsure", []))
    if branded_content(url) and "sponsored" not in reasons:
        reasons.append("sponsored")
    if platform == "premium":
        reasons.append(REASON_PREMIUM)
    elif platform == "register":
        reasons.append(REASON_REGISTER)
    elif platform == "metered" and metered_counts_as_free and "access_unclear" in unsure:
        unsure = [reason for reason in unsure if reason != "access_unclear"]
        decision["metered_counted_as_free"] = True
    decision["reasons"], decision["unsure"] = reasons, unsure
    decision["decision"] = Q.REJECT if reasons else (Q.UNSURE if unsure else Q.ACCEPT)
    return decision


def assess(f: Mapping[str, Any], *, extracted: bool = True, url: str | None = None, access: Mapping[str, Any] | None = None,
           platform: str | None = None, metered_counts_as_free: bool = False) -> dict[str, Any]:
    """One page, as :func:`coprepan.content_quality.assess` with the page's platform class (:func:`platform_access_class`)."""
    return _apply(Q.assess(f, extracted=extracted, url=url, ruleset=Q.RULESET_5, access=access), platform, metered_counts_as_free, url)


def assess_corpus(pages: list[Mapping[str, Any]], *, metered_counts_as_free: bool = False) -> dict[str, dict[str, Any]]:
    """A set of pages (each with an optional ``platform`` class), as :func:`coprepan.content_quality.assess_corpus`."""
    five = Q.assess_corpus(pages, ruleset=Q.RULESET_5)
    return {page["fetch_id"]: _apply(five[page["fetch_id"]], page.get("platform"), metered_counts_as_free, page.get("url")) for page in pages}


__all__ = ["RULESET_7", "PLATFORM_CLASSES", "PLATFORM_HOSTS", "REASON_PREMIUM", "REASON_REGISTER", "platform_access_class",
           "assess", "assess_corpus", "BRANDED_PATHS", "branded_content"]
