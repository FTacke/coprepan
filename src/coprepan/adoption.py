"""What is scientifically adopted, with the decision that adopted it (CPD-0048, CPD-0057). Constants only.

The one place a production path takes these versions from. The ``PREFERRED`` pointers inside the rule modules name candidates of
their time and are not this register; the modules of frozen candidates are not edited to record an adoption.
"""

from __future__ import annotations

from . import content_quality_12 as _Q12

EXTRACTOR = "article_html/0.4.2"                    # CPD-0048
# Outlets whose adopted extractor is another one than EXTRACTOR: {outlet_id: "article_html/x.y.z"}. Empty: none. Activating a version
# for new documents is a change of this mapping (or of EXTRACTOR / CORE), with its decision; documents already processed stay as
# they are until they are named to the targeted reprocessing (docs/extraction/VERSION_ACTIVATION_RUNBOOK.md). Every name must be
# registered in coprepan.pipeline_versions.
EXTRACTOR_BY_OUTLET: dict[str, str] = {"co_el_espectador": "article_html/0.4.4"}                    # CPD-0073
CORE = _Q12.RULESET_12                               # CPD-0081 (El Observador, review passed 2026-12-27); before: /11 (CPD-0076)
CORE_DECISION = "CPD-0081"
CORE_QUALIFIED_ON = "docs/intake/validation/CQ12_RESULT_2026-12-27.md"
TEXT_TYPES = "text-types/2"                          # CPD-0048
CODEBOOK = "gold-body-codebook/4"                    # CPD-0076, for references made after 2026-12-26
# CPD-0058: the correctness of the mapping table only (agent review). The section label a page publishes is not qualified,
# so every layer mapped with it stays provisional.
SECTION_MAP_QUALIFIED = "config/taxonomy/section-map_2.json"

__all__ = ["EXTRACTOR", "EXTRACTOR_BY_OUTLET", "CORE", "CORE_DECISION", "CORE_QUALIFIED_ON", "TEXT_TYPES", "CODEBOOK", "SECTION_MAP_QUALIFIED"]
