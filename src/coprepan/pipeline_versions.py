"""Which code an extractor or CORE rule-set **name** stands for.

Every processing ledger row records the extractor and the rule set it was made with. Replay (the analysis export, the CSD
increment, the identity backfill) takes the extractor **its row names**, so rows of several versions stand side by side; new
processing takes the versions ``coprepan.adoption`` names for the outlet. An unknown name is refused, never replaced by a
default. A new version is one line in :data:`EXTRACTORS` or :data:`RULESETS`; registering it adopts nothing.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial
from typing import Any, Callable, Mapping

from . import adoption, content_quality as Q, content_quality_8 as Q8, content_quality_9 as Q9, content_quality_10 as Q10, content_quality_11 as Q11, content_quality_12 as Q12, extraction as E
from .extraction_body import ARTICLE_4_2
from .extraction_gate import ARTICLE_4_4
from .extraction_parts import ARTICLE_4_6
from .extraction_widgets import ARTICLE_4_5


class UnknownVersion(ValueError):
    """A name that stands for no registered extractor or rule set."""


@dataclass(frozen=True)
class Ruleset:
    """One CORE rule set: ``access_features(html, record, url)``, ``assess(features, extracted=, url=, access=)`` and
    ``assess_corpus(pages)``. The address reaches the access features because a rule set may read host-bound page labels."""

    name: str
    access_features: Callable[..., dict[str, Any]]
    assess: Callable[..., dict[str, Any]]
    assess_corpus: Callable[..., dict[str, dict[str, Any]]]


def _without_address(access_features: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
    """An ``access_features`` that reads the page and the record only."""
    return lambda html, record=None, url=None: access_features(html, record)


def _module_ruleset(name: str, module: Any) -> Ruleset:
    """A rule set that is a module of its own with the interface of ``content_quality_8``."""
    return Ruleset(name, _without_address(module.access_features), module.assess, module.assess_corpus)


EXTRACTORS: Mapping[str, E.Extractor] = {e.stage_version: e for e in (ARTICLE_4_2, ARTICLE_4_4, ARTICLE_4_5, ARTICLE_4_6)}

RULESETS: Mapping[str, Ruleset] = {r.name: r for r in (
    Ruleset(Q.RULESET_5, _without_address(Q.access_features), partial(Q.assess, ruleset=Q.RULESET_5),
            partial(Q.assess_corpus, ruleset=Q.RULESET_5)),
    _module_ruleset(Q8.RULESET_8, Q8),
    Ruleset(Q9.RULESET_9, Q9.access_features, Q9.assess, Q9.assess_corpus),
    Ruleset(Q10.RULESET_10, Q10.access_features, Q10.assess, Q10.assess_corpus),
    Ruleset(Q11.RULESET_11, Q11.access_features, Q11.assess, Q11.assess_corpus),
    Ruleset(Q12.RULESET_12, Q12.access_features, Q12.assess, Q12.assess_corpus),
)}


def extractor(name: str | None) -> E.Extractor:
    found = EXTRACTORS.get(name or "")
    if found is None:
        raise UnknownVersion(f"no registered extractor {name!r} (registered: {', '.join(sorted(EXTRACTORS))})")
    return found


def ruleset(name: str | None) -> Ruleset:
    found = RULESETS.get(name or "")
    if found is None:
        raise UnknownVersion(f"no registered CORE rule set {name!r} (registered: {', '.join(sorted(RULESETS))})")
    return found


def adopted_extractor(outlet_id: str) -> str:
    """The extractor new processing takes for this outlet (``coprepan.adoption``)."""
    return adoption.EXTRACTOR_BY_OUTLET.get(outlet_id, adoption.EXTRACTOR)


__all__ = ["EXTRACTORS", "RULESETS", "Ruleset", "UnknownVersion", "extractor", "ruleset", "adopted_extractor"]
