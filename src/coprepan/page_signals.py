"""Page signals found while studying the access and CORE misclassifications of 2026-12-19 (CPD-0067). Pure; **in no ruleset**.

These are the exact conditions the offline studies of this run found on stored pages, written as small functions so that a later
requalification can use them without re-deriving them. **Nothing here is wired into ``content-quality/5``, ``/6`` or ``/7``, an
adoption or a processing path, and none of it is qualified:** every condition was derived from the pages it is measured on, and for
most of them no unexposed positive case exists. The evidence and its limits are in
``docs/intake/quality/access_consolidation_2026-12-19/``.

* ``reaches_stated_end`` / ``short_is_truncation`` -- ``es_el_mundo``: ``/5`` calls a page a paid teaser when its BODY is under 0.9 of the
  stated article text; related-link blurbs inside the stated text make a complete BODY look short. A BODY that still reaches the end of
  the stated text is not a teaser. 17 of 507 stored pages change, all REJECT -> UNSURE, none to ACCEPT.
* ``unlabelled_betting`` -- ``co_el_nuevo_siglo``: a text made of betting-operator vocabulary without a label.
* ``truncated_tail`` -- a last paragraph that breaks off inside a clause. Routes to UNSURE at most; many complete sentences lack a full stop.
* ``brand_disclosure`` -- ``cr_la_nacion``: the platform's own disclosure sentence on paid brand content.
* ``ladiaria_libre`` -- ``uy_ladiaria``: the platform states "Articulo libre" in three agreeing places (7 of 1,428 stored pages).
* ``elmundo_premium_class`` -- ``es_el_mundo``: the three agreeing statements of the page's premium class; on all 507 stored pages they
  say the same ("0", "abierto", "abierto"), so they decide nothing today.

A function returning a flag says what a page *states or looks like*, never that an article is freely readable: complete text in a stored
page is not evidence of free access.
"""

from __future__ import annotations

import re
from typing import Any, Mapping, Sequence

__all__ = ["reaches_stated_end", "short_is_truncation", "gambling_density", "unlabelled_betting", "truncated_tail",
           "brand_disclosure", "ladiaria_libre", "elmundo_premium_markers", "elmundo_premium_class"]

_WORD = re.compile(r"\w+", re.U)


def _words(text: str) -> list[str]:
    return _WORD.findall(text.lower())


def reaches_stated_end(body_text: str, stated_text: str, *, k: int = 12, tail: float = 0.10) -> bool:
    """Whether the last ``k`` words of the BODY occur, in order, in the last ``tail`` share of the stated text's words.

    One glued blurb inside those ``k`` words is tolerated (at least 0.8 of them in order, and the last three equal).
    A BODY that stopped early, as a paid teaser does, fails this whatever sits in the stated text.
    """
    body, stated = _words(body_text), _words(stated_text)
    if len(body) < k or len(stated) < k:
        return False
    end = body[-k:]
    segment = stated[max(0, int(len(stated) * (1 - tail)) - k):]
    for i in range(len(segment) - k + 1):
        if segment[i:i + k] == end:
            return True
    # the longest in-order overlap, by dynamic programming over the two short sequences
    previous = [0] * (len(end) + 1)
    best = 0
    for token in segment:
        current = [0] * (len(end) + 1)
        for j, other in enumerate(end, start=1):
            current[j] = previous[j - 1] + 1 if token == other else max(previous[j], current[j - 1])
        previous = current
        best = max(best, previous[-1])
    return best >= 0.8 * k and segment[-3:] == end[-3:]


def short_is_truncation(stated_chars: int, body_chars: int, body_text: str, stated_text: str, *, min_stated: int = 1000) -> bool:
    """``/5``'s ``short`` (stated at least ``min_stated`` characters and BODY under 0.9 of it) **and** the BODY does not reach the stated end."""
    if not (stated_chars >= min_stated and body_chars < 0.9 * stated_chars):
        return False
    return not reaches_stated_end(body_text, stated_text)


_GAMBLING = re.compile(
    r"apuesta|casas? de apuestas|\bcuotas?\b|casino|tragamonedas|tragaperras|ruleta|p[oó]quer|"
    r"\bbonos? (?:de bienvenida|sin dep[oó]sito)|\bbookmaker|sportsbook|\bslots?\b|torneo online|apostador", re.I)


def gambling_density(text: str) -> dict[str, Any]:
    """Betting vocabulary in a text: hits, words and hits per 100 words."""
    words = max(1, len(text.split()))
    hits = len(_GAMBLING.findall(text))
    return {"hits": hits, "words": words, "density_per_100_words": round(100.0 * hits / words, 2)}


def unlabelled_betting(text: str, *, density_min: float = 1.5, min_hits: int = 8) -> bool:
    """A body dominated by betting vocabulary (at least ``min_hits`` hits and ``density_min`` per 100 words). Betting only; other native advertising is not covered."""
    measured = gambling_density(text)
    return measured["hits"] >= min_hits and measured["density_per_100_words"] >= density_min


_TERMINAL = tuple(".?!…:;)]}»”’\"'*")
_CREDIT = re.compile(r"^(?:con informaci[oó]n de|con datos de|fuente:|foto:|redacci[oó]n|[A-ZÁÉÍÓÚÑ ]{3,40}$|@\w+|www\.|https?://)", re.I)
_SIGNOFF = re.compile(r"/\s*(?:ENS|Redacci[oó]n|EFE|AFP|Europa Press|Colprensa)\b[^.]{0,40}$", re.I)


def truncated_tail(paragraphs: Sequence[str], *, min_words: int = 6) -> dict[str, Any]:
    """The last substantive paragraph has no terminal punctuation, at least ``min_words`` words and ends on a lower-case word.

    A cut sentence looks like this; so does a complete sentence without its full stop (about 5 of 8 flagged on ``co_el_nuevo_siglo``). Use it
    to route to ``UNSURE``, never to reject.
    """
    cleaned = [re.sub(r"\s+", " ", p).strip() for p in paragraphs if p and p.strip()]
    cleaned = [p for p in cleaned if not _CREDIT.match(p)]
    if not cleaned:
        return {"flag": False, "reason": "no_paragraph"}
    last = cleaned[-1]
    if _SIGNOFF.search(last) or re.search(r"@\w+$", last):
        return {"flag": False, "reason": "signoff_or_handle"}
    ends_ok = last.endswith(_TERMINAL)
    lower_end = bool(re.search(r"[a-záéíóúñü,]$", last)) and not last[-1].isupper()
    count = len(last.split())
    return {"flag": (not ends_ok) and count >= min_words and lower_end, "ends_with_terminal": ends_ok, "last_words": count}


_DISCLOSURE = re.compile(r"producido para un anunciante y publicado por Brand ?Voice", re.I)


def brand_disclosure(text: str) -> bool:
    """``www.nacion.com``: the platform's own sentence that a text was produced for an advertiser."""
    return bool(_DISCLOSURE.search(text))


_LD_FREE = re.compile(r"\"isAccessibleForFree\"\s*:\s*\"?(true|false)\"?", re.I)
_BODY_CLASS = re.compile(r"<body\b[^>]*\bclass=\"([^\"]*)\"", re.I)
_PILL = re.compile(r"ld-public-pill[^>]*aria-label=\"Art[ií]culo libre\"|aria-label=\"Art[ií]culo libre\"[^>]*ld-public-pill", re.I)


def ladiaria_libre(html: str) -> dict[str, Any]:
    """The three statements of ``ladiaria.com.uy`` that a page is free: JSON-LD ``isAccessibleForFree`` true, body class ``is-public``, the visible pill.

    ``libre`` only when all three are present and agree; anything else is no class (the page stays as ``/5`` has it).
    """
    values = [v.lower() for v in _LD_FREE.findall(html)]
    body = _BODY_CLASS.search(html)
    marks = {"json_ld_true": bool(values) and all(v == "true" for v in values),
             "body_is_public": bool(body) and "is-public" in body.group(1).split(),
             "pill": bool(_PILL.search(html))}
    return {"libre": all(marks.values()), **marks}


_UE_PREMIUM = re.compile(r"be_content_premium\"?\s*[:=]\s*\"([^\"]*)\"")
_UE_DETAIL = re.compile(r"be_content_premium_detail\"?\s*[:=]\s*\"([^\"]*)\"")
_UE_META = re.compile(r"<meta[^>]+name=\"cXenseParse:une-premiumDetail\"[^>]+content=\"([^\"]*)\"", re.I)


def elmundo_premium_markers(html: str) -> dict[str, str | None]:
    """The three per-page premium statements of ``elmundo.es`` (dataLayer twice, one meta tag); ``None`` where absent."""
    def first(pattern: re.Pattern[str]) -> str | None:
        m = pattern.search(html)
        return m.group(1) if m else None
    return {"be_content_premium": first(_UE_PREMIUM), "be_content_premium_detail": first(_UE_DETAIL), "meta_premium_detail": first(_UE_META)}


def elmundo_premium_class(markers: Mapping[str, str | None]) -> str:
    """``"premium"`` when any statement is present and not the open value, ``"open_stated"`` when all three say open, else ``"unstated"``.

    ``open_stated`` is **not** evidence of free access: all 507 stored pages say it, 64 of them tagged ``NLPremium``.
    """
    present = {k: v for k, v in markers.items() if v is not None}
    if not present:
        return "unstated"
    if present.get("be_content_premium", "0") != "0" or present.get("be_content_premium_detail", "abierto") != "abierto" \
            or present.get("meta_premium_detail", "abierto") != "abierto":
        return "premium"
    return "open_stated" if len(present) == 3 else "unstated"
