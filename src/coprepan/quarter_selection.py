"""``quarter-selection/1`` (CPD-0092): the exact cut of a quarter's corpus at the ceiling of words per country. Pure.

Collection holds the ceiling on an estimate (:func:`coprepan.quota.braked`), so only this cut guarantees a number. A country
above the ceiling keeps its documents in the order of a fixed hash of their ids until the next would pass it: every outlet and
day is thinned evenly. What is left out is labelled, never deleted. A CO.PRE.PAN release calls it through
:mod:`coprepan.csd.quarter_ceiling` (CPD-0095).
"""

from __future__ import annotations

from typing import Iterable

from .quota import CEILING_BODY_WORDS, u

VERSION = "quarter-selection/1"
EXCLUDED_REASON = "quarter_ceiling"


def cut(documents: Iterable[tuple[str, str, int]], quarter: str, *, ceiling: int = CEILING_BODY_WORDS) -> tuple[set[str], set[str]]:
    """``(selected, excluded)`` document ids of ``(document_id, country_id, body_words)``, each id once."""
    seed = f"coprepan/{quarter}/{VERSION}"
    by_country: dict[str, list[tuple[float, str, int]]] = {}
    seen: set[str] = set()
    for document, country, words in documents:
        if document in seen:
            raise ValueError(f"a document is counted once: {document}")
        seen.add(document)
        by_country.setdefault(country, []).append((u(seed, document), document, words))
    selected: set[str] = set()
    for rows in by_country.values():
        total = 0
        for _, document, words in sorted(rows):
            total += words
            if total > ceiling:
                break
            selected.add(document)
    return selected, seen - selected


__all__ = ["VERSION", "EXCLUDED_REASON", "cut"]
