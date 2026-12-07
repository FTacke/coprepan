"""What is scientifically adopted, with the decision that adopted it (CPD-0048, CPD-0057). Constants only.

The one place a production path takes these versions from. The ``PREFERRED`` pointers inside the rule modules name candidates of
their time and are not this register; the modules of frozen candidates are not edited to record an adoption.
"""

from __future__ import annotations

from . import content_quality as _Q

EXTRACTOR = "article_html/0.4.2"                    # CPD-0048
CORE = _Q.RULESET_5                                  # CPD-0057 (operator decision of 2026-12-07); before: content-quality/4
CORE_DECISION = "CPD-0057"
CORE_QUALIFIED_ON = "docs/intake/validation/qualification_2026-12-07/core_result.json"
TEXT_TYPES = "text-types/2"                          # CPD-0048
CODEBOOK = "gold-body-codebook/3"                    # CPD-0057, for references made after 2026-12-07
# CPD-0058: the correctness of the mapping table only (agent review). The section label a page publishes is not qualified,
# so every layer mapped with it stays provisional.
SECTION_MAP_QUALIFIED = "config/taxonomy/section-map_2.json"

__all__ = ["EXTRACTOR", "CORE", "CORE_DECISION", "CORE_QUALIFIED_ON", "TEXT_TYPES", "CODEBOOK", "SECTION_MAP_QUALIFIED"]
