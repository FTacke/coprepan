"""``content-quality/11`` -- ``/10`` with the two paid labels of ``/9`` that ``/10`` had switched off back on. Pure.

``/10`` was in force for a few minutes on 2026-12-26 and wrote 379 ledger rows. Its frozen criterion switched La Vanguardia's
"Ofrecido por" and El Nuevo Dia's "PRESENTADO POR" off, which readmitted 55 mostly paid pages (design, amendment 1). A rule set
name stands for one behaviour, so the correction is a version of its own: ``/10`` stays as those rows name it.
"""

from __future__ import annotations

from typing import Any, Mapping

from coprepan import content_quality_9 as Q9
from coprepan import content_quality_10 as Q10

RULESET_11 = "content-quality/11"


def access_features(html: str, record: Mapping[str, Any] | None = None, url: str | None = None) -> dict[str, Any]:
    """``access-features/4`` with every paid label of ``/9`` and Semana's support line."""
    ten = Q10.access_features(html, record, url)
    nine = Q9.access_features(html, record, url)
    return {**ten, "paid_labels": sorted(set(ten["paid_labels"]) | set(nine["paid_labels"]))}


def assess(f: Mapping[str, Any], *, extracted: bool = True, url: str | None = None,
           access: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """One page, as ``/10``; ``access`` comes from this module's :func:`access_features`."""
    return dict(Q10.assess(f, extracted=extracted, url=url, access=access), ruleset=RULESET_11)


def assess_corpus(pages: list[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """A set of pages, as ``/10``."""
    return {fetch: dict(decision, ruleset=RULESET_11) for fetch, decision in Q10.assess_corpus(pages).items()}


__all__ = ["RULESET_11", "access_features", "assess", "assess_corpus"]
