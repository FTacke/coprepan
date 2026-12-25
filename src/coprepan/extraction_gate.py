"""``article_html/0.4.4`` -- a **candidate**, not adopted (access-loss study of 2026-12-25; ``extraction/3``).

The adopted ``article_html/0.4.2`` (``coprepan.extraction_body``, not edited) with one addition for an article that a page splits
into the two parts of a reading gate, the part every reader is shown (``ee-gated-content__visible``) and the metered part
(``ee-gated-content__metered``). It is built on 0.4.2, not on the 0.4.3 candidate. The rule reads the page's own class names; a
page without exactly one shown pair of the two parts is 0.4.2's, block for block.

Two defects of 0.4.2 on such pages (``docs/intake/quality/access_losses_2026-12-25.md``):

* the short shown part is dropped beside the long metered one (the sibling rule takes a sibling only from a share of the
  container's score): the article's opening paragraphs are missing;
* a long comment list or the page footer scores higher than either part and becomes the container.

0.4.4 takes the two parts together. **It never adds hidden or paywalled text**: a block is added only when it stands in one of the
two parts, no element around it is hidden by the ``hidden`` attribute or inline ``display:none`` / ``visibility:hidden``, and --
for the metered part -- the page declares its article free. So on a page that declares itself not free, or declares nothing,
only the shown part can be added; and where 0.4.2 took comments or footer there, the record stays 0.4.2's. A gate with no
metered part (a locked article) is not touched.

The only blocks of 0.4.2's BODY that 0.4.4 takes out are blocks of the comment list or footer it had chosen as the article, and a
block that repeats one now taken (``duplicate_block``).
"""

from __future__ import annotations

from typing import Any

from . import content_quality as Q
from . import extraction as E
from . import extraction_article as A
from . import extraction_body as B
from .canonical import require_sha256, sha256_bytes
from .content_quality_8 import hidden_by_markup

VERSION_4_4 = "0.4.4"
BASE_REVISION = B.REVISIONS[B.VERSION_4_2]
GATE_VISIBLE, GATE_METERED = "ee-gated-content__visible", "ee-gated-content__metered"
FURNITURE_MARKS = frozenset({"comments", "comentarios", "footer"})


class _GateParser(B._Parser4):
    """0.4.2's parser; the two parts of a reading gate are containers together."""

    def __init__(self, templates: frozenset[str] = frozenset(), *, declared_free: bool = False) -> None:
        super().__init__(templates=templates, revision=BASE_REVISION)
        self.declared_free = declared_free
        self.hidden: set[int] = set()             # elements their own attributes hide

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        before = self._next
        super().handle_starttag(tag, attrs)
        if self._next > before and tag not in ("html", "body") and hidden_by_markup(attrs):
            self.hidden.add(self._next)

    def handle_data(self, data: str) -> None:
        super().handle_data(data)
        if self.current is not None and data.strip() and self.hidden.intersection(self.ids):
            self.current["_hidden_text"] = True   # the block holds text the markup hides

    def _close_block(self) -> None:
        current, count = self.current, len(self.raw)
        super()._close_block()
        if current is not None and len(self.raw) > count:
            self.raw[-1]["hidden_text"] = current.get("_hidden_text", False)

    def _chain(self, element: int) -> set[int]:
        return {element, *self._ancestors(element)}

    def gate(self) -> tuple[int, int] | None:
        """(shown part, metered part) when the page holds exactly one of each and neither is hidden."""
        found = []
        for token in (GATE_VISIBLE, GATE_METERED):
            parts = [e for e, raw in self.raw_marks_of.items() if token in raw.split()]
            if len(parts) != 1 or self.hidden & self._chain(parts[0]):
                return None
            found.append(parts[0])
        return found[0], found[1]

    def is_furniture(self, element: int) -> bool:
        """The element is, or stands in, a comment list or a footer."""
        return any(self.tag_of.get(e) == "footer" or self.marks_of.get(e, set()) & FURNITURE_MARKS for e in self._chain(element))

    def containers_chosen(self) -> list[int]:
        base = super().containers_chosen()
        gate = self.gate()
        if gate is None or not base:
            return base
        visible, metered = gate

        def took(part: int) -> bool:
            return any(part in self._chain(c) or c in self._chain(part) for c in base)

        if took(metered):
            return base if took(visible) else [*base, visible]
        if not self.declared_free:
            return base                           # the metered text of a page not declared free is never added
        if took(visible):
            return [*base, metered]
        if all(self.is_furniture(c) for c in base):
            return [metered, visible]
        return base

    def may_add(self, item: dict[str, Any]) -> bool:
        """Whether a block 0.4.2 leaves out of the BODY may come into it: in a gate part, not hidden and holding no hidden text,
        and not metered text of a page that is not declared free."""
        gate = self.gate()
        ids = set(item.get("ids") or ()) | ({item["own"]} if item.get("own") else set())
        if gate is None or item.get("hidden_text") or self.hidden & ids:
            return False
        visible, metered = gate
        return visible in ids or (metered in ids and self.declared_free)


def _blocks(text: str, templates: frozenset[str]) -> tuple[list[dict[str, Any]], Any]:
    """0.4.2's blocks with the gate's permitted additions, and the parser that read the page as 0.4.2 (for the metadata)."""
    base = B._Parser4(templates=templates, revision=BASE_REVISION)
    base.feed(text)
    base.close()
    blocks = base.blocks()
    if GATE_METERED not in text:
        return blocks, base
    access = Q.access_features(text)
    free = access["declared_not_free"] is False and access["paywalled_parts"] == 0
    gated = _GateParser(templates=templates, declared_free=free)
    gated.feed(text)
    gated.close()
    wider = gated.blocks()
    if gated.gate() is None:
        return blocks, base
    result = [dict(block) for block in blocks]
    for i, (old, new, item) in enumerate(zip(blocks, wider, gated.raw)):
        if old["role"] == E.ROLE_NON_BODY and new["role"] == E.ROLE_BODY and gated.may_add(item):
            result[i] = dict(new)
    metered_taken = gated.gate()[1] in gated.containers_chosen()
    for i, (old, new, item) in enumerate(zip(blocks, wider, gated.raw)):
        if old["role"] != E.ROLE_BODY or new["role"] != E.ROLE_NON_BODY:
            continue
        ids = item.get("ids") or ()
        furniture = metered_taken and bool(ids) and gated.is_furniture(ids[-1])
        copies = sum(1 for b in result if b["role"] == E.ROLE_BODY and A._norm(b["text"]) == A._norm(old["text"]))
        if furniture or (new.get("selection", {}).get("reason") == "duplicate_block" and copies > 1):
            result[i] = dict(new)
    return result, base


def extract_v4_4(body: bytes, *, body_sha256: str, content_type: str, declared_charset: str = E.UNKNOWN,
                 content_encoding: str = E.IDENTITY, templates: frozenset[str] | None = None) -> E.Extraction:
    """``article_html/0.4.4`` (``extraction/3``, a candidate): 0.4.2 with the two parts of a reading gate read together."""
    if not isinstance(body, bytes):
        raise E.ExtractionError("a body is bytes")
    if sha256_bytes(body) != require_sha256(body_sha256, "body_sha256"):
        raise E.ExtractionError("the body offered is not the body the digest names")
    if not isinstance(content_type, str) or not content_type:
        raise E.ExtractionError("content_type is the declared media type or 'unknown'")
    record = B._record(body_sha256, body, content_type, declared_charset, content_encoding, VERSION_4_4)
    try:
        body = E.decode_content(body, content_encoding) if body else body
        reason = E._refusal(body, content_type)
    except E.ContentDecodingError as error:
        reason = error.reason
    if reason is None:
        text, record["decoding"] = E._decode(body, declared_charset)
        table = templates if templates is not None else B.body_templates(B.TEMPLATES_PATH)
        record["blocks"], parser = _blocks(text, table)
        record["metadata"] = E._metadata(parser)
    else:
        record["outcome"], record["reason"] = E.OUTCOME_NOT_EXTRACTABLE, reason
    record["extracted_text_sha256"] = sha256_bytes(E.extracted_text_bytes(record["blocks"]))
    record["body_text_sha256"] = sha256_bytes(E.body_text(record["blocks"]).encode("utf-8"))
    return E.Extraction(record)


ARTICLE_4_4 = E.Extractor(A.NAME, VERSION_4_4, extract_v4_4, E.LIFECYCLE_CANDIDATE, record_schema=E.EXTRACTION_SCHEMA_3)   # not adopted

__all__ = ["ARTICLE_4_4", "VERSION_4_4", "BASE_REVISION", "GATE_VISIBLE", "GATE_METERED", "FURNITURE_MARKS", "extract_v4_4"]
