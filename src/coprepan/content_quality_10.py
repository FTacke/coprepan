"""``content-quality/10`` -- ``/9`` plus the operator's population decisions of 2026-12-25/26 (codebook/4). Pure.

Every added rule is bound to one publisher and to what that publisher itself says about the page: its own section (address), its
own label, or a marketing mark in its own address. No rule reads a single metadata field.

* ``reader_contribution`` -- letters and other texts written by readers: classified on their own, not editorial press language;
* ``company_release`` -- release and company-news sections;
* ``commercial_content`` -- shopping, offers and branded sections;
* ``sponsored`` -- Semana's own line "Contenido elaborado con el apoyo de ..." (``paid_labels`` of ``/9``'s shape);
* **archive material** is *marked*, never rejected: :func:`archive_mark`.

A rule the qualification fails is named in :data:`DROPPED_FAMILIES` (``family:host`` or ``family:host:rule``). ``/5`` to ``/9``
are not edited.
"""

from __future__ import annotations

import re
from typing import Any, Mapping
from urllib.parse import urlsplit

from coprepan import content_quality as Q
from coprepan import content_quality_9 as Q9

RULESET_10 = "content-quality/10"
ACCESS_FEATURES_VERSION_4 = "access-features/4"

READER, RELEASE, COMMERCE = "reader_contribution", "company_release", "commercial_content"
#: the reasons ``/10`` adds to the closed vocabulary of ``/5``
REASONS_10 = {
    READER: "a letter or another text written by a reader: classified on its own, not editorial press language (codebook/4 §5)",
    RELEASE: "a company's or institution's release taken over, in the publisher's release or company-news section",
    COMMERCE: "advertising or commercial service text (shopping, offers, branded section)",
}
ARCHIVE_MARK = "archive_material"

#: (name of the rule, reason, host, expression on the address path)
SECTION_RULES: tuple[tuple[str, str, str, re.Pattern[str]], ...] = tuple(
    (name, reason, host, re.compile(pattern, re.IGNORECASE)) for name, reason, host, pattern in (
        ("letters_clarin", READER, "www.clarin.com", r"^/cartas-al-pais/"),
        ("letters_latercera", READER, "www.latercera.com", r"^/cartas-al-director/"),
        ("letters_rionegro", READER, "www.rionegro.com.ar", r"^/cartas/"),
        ("letters_elcomercio_ec", READER, "www.elcomercio.com", r"^/cartas/"),
        ("letters_eluniverso", READER, "eluniverso.com", r"^/opinion/(cartas-al-director|foro-de-lectores)/"),
        ("letters_elheraldo_hn", READER, "www.elheraldo.hn", r"^/opinion/cartasaleditor/"),
        ("readers_lavanguardia", READER, "www.lavanguardia.com", r"^/participacion/"),
        ("replies_prensa_pa", READER, "www.prensa.com", r"^/replicas/"),
        ("releases_prensa_pa", RELEASE, "www.prensa.com", r"^/(notas-de-prensa|comunicados)/"),
        ("company_elheraldo_hn", RELEASE, "www.elheraldo.hn", r"^/acontecerempresarial/"),
        ("company_abc_py", RELEASE, "www.abc.com.py", r"^/empresariales/"),
        ("company_elcomercio_ec", RELEASE, "www.elcomercio.com", r"^/empresariales/"),
        ("company_publinews_gt", RELEASE, "www.publinews.gt", r"^/business/"),
        ("company_eldeber", RELEASE, "eldeber.com.bo", r"^/te-puede-interesar/"),
        ("shop_lavanguardia", COMMERCE, "www.lavanguardia.com", r"^/comprar/|-mkt-[a-z0-9]{3,5}\.html$"),
        ("branded_lavanguardia", COMMERCE, "www.lavanguardia.com", r"^/empresas-de-vanguardia/"),
        ("shop_eluniversal_mx", COMMERCE, "www.eluniversal.com.mx", r"^/descubre-y-compra/"),
        ("shop_abc_es", COMMERCE, "www.abc.es", r"^/favorito/"),
        ("branded_elespectador", COMMERCE, "www.elespectador.com", r"^/punto-de-encuentro/"),
    ))
#: (name, host, expression on the address path) -- a mark, no rejection
ARCHIVE_RULES: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    ("archive_elnacional_ve", "www.elnacional.com", re.compile(r"^/hemeroteca/", re.IGNORECASE)),
)
SEMANA_LABEL = "semana_supported_content"
_SEMANA_LINE = re.compile(r"^\*?\s*contenido elaborado con el apoyo de\b", re.IGNORECASE)
#: rules removed by the qualification (names of :data:`SECTION_RULES`, :data:`ARCHIVE_RULES` or a label). CQ10 of
#: 2026-12-26: five section rules failed, and two paid labels of ``/9`` were switched off by the frozen criterion. That last
#: part was wrong and is corrected in ``content-quality/11``; ``/10`` stays as the ledger rows that name it were made
DROPPED_FAMILIES: frozenset[str] = frozenset({
    "branded_elespectador", "branded_lavanguardia", "company_publinews_gt", "letters_elheraldo_hn", "releases_prensa_pa",
    "vanguardia_offered_by", "endi_presented_by",
})


def _parts(url: str | None) -> tuple[str, str]:
    parts = urlsplit(url or "")
    return parts.hostname or "", parts.path


def section_rules(url: str | None) -> list[tuple[str, str]]:
    """``(rule, reason)`` of every live section rule that matches the address."""
    host, path = _parts(url)
    return [(name, reason) for name, reason, wanted, pattern in SECTION_RULES
            if name not in DROPPED_FAMILIES and host == wanted and pattern.search(path)]


def archive_mark(url: str | None) -> str | None:
    """:data:`ARCHIVE_MARK` if the publisher files the page as archive material. It changes no verdict."""
    host, path = _parts(url)
    for name, wanted, pattern in ARCHIVE_RULES:
        if name not in DROPPED_FAMILIES and host == wanted and pattern.search(path):
            return ARCHIVE_MARK
    return None


def access_features(html: str, record: Mapping[str, Any] | None = None, url: str | None = None) -> dict[str, Any]:
    """``access-features/4``: ``/3`` with Semana's support line among the paid labels."""
    three = Q9.access_features(html, record, url)
    labels = [label for label in three["paid_labels"] if label not in DROPPED_FAMILIES]
    if (SEMANA_LABEL not in DROPPED_FAMILIES and _parts(url)[0] == "www.semana.com"
            and any(_SEMANA_LINE.match(line) for line in Q9._lines(html))):
        labels = sorted({*labels, SEMANA_LABEL})
    return {**three, "version": ACCESS_FEATURES_VERSION_4, "paid_labels": labels}


def _as_three(access: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if access is None:
        return None
    if access.get("version") != ACCESS_FEATURES_VERSION_4:
        raise ValueError(f"{RULESET_10} reads {ACCESS_FEATURES_VERSION_4}, not {access.get('version')!r}")
    return {**access, "version": Q9.ACCESS_FEATURES_VERSION_3}


def _apply(decision: dict[str, Any], url: str | None) -> dict[str, Any]:
    decision = dict(decision, ruleset=RULESET_10)
    matched = section_rules(url)
    reasons = list(decision["reasons"])
    for _, reason in matched:
        if reason not in reasons:
            reasons.append(reason)
    found = {"section_rules": [name for name, _ in matched]} if matched else {}
    if archive_mark(url):
        found["mark"] = ARCHIVE_MARK
    decision["reasons"] = reasons
    decision["evidence"] = dict(decision["evidence"], **found)
    decision["decision"] = Q.REJECT if reasons else (Q.UNSURE if decision.get("unsure") else Q.ACCEPT)
    return decision


def assess(f: Mapping[str, Any], *, extracted: bool = True, url: str | None = None,
           access: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """One page, as ``/9``; ``access`` comes from this module's :func:`access_features`."""
    return _apply(Q9.assess(f, extracted=extracted, url=url, access=_as_three(access)), url)


def assess_corpus(pages: list[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """A set of pages, as ``/9`` (templates and duplicates are ``/5``'s)."""
    nine = Q9.assess_corpus([{**page, "access": _as_three(page.get("access"))} for page in pages])
    return {page["fetch_id"]: _apply(nine[page["fetch_id"]], page.get("url")) for page in pages}


__all__ = ["RULESET_10", "ACCESS_FEATURES_VERSION_4", "REASONS_10", "ARCHIVE_MARK", "SECTION_RULES", "ARCHIVE_RULES",
           "SEMANA_LABEL", "DROPPED_FAMILIES", "section_rules", "archive_mark", "access_features", "assess", "assess_corpus"]
