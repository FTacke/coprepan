"""``article_html/0.4.6`` -- a **candidate**, not adopted (five defects of the first pages of new outlets; ``extraction/3``).

``article_html/0.4.5`` (``coprepan.extraction_widgets``, not edited) with five structural rules (``body-select/3``). Every rule
has its own condition; a page that meets none has 0.4.5's blocks. A page with the two parts of a reading gate keeps 0.4.5's
blocks whatever else it holds.

*The article's text*, for rules 1 and 2, is an element that stands in an ``<article>`` that holds an ``h1``, that does not hold
an ``h1`` itself, and that carries at least :data:`MIN_RUNNING_WORDS` words of unlinked running text. An element with the
headline in it is the article's wrapper: its standfirst and labels would enter BODY with it.

1. **A footer is not the article.** When the density rule's container stands in a ``<footer>`` that holds no ``h1``, the
   container is chosen again without the text of any ``<footer>`` -- the about-us text of a page footer outscores a short
   article. The second choice counts only when it is the article's text; otherwise the first stays (a menu, a caption or a
   sign-up box would be no better than the footer).
2. **The declared article body.** When exactly one element declares itself the article's text (RDFa ``schema:text`` or
   ``schema:articleBody``, or ``itemprop="articleBody"``), it is the article's text, and every container chosen is **outside**
   its ``<article>``, the declared element is the container -- a list of teasers outscores a short article. A container inside
   or around that ``<article>`` is left as it is.
3. **The text widgets of a page builder.** When the container is, or stands in, an Elementor text widget, the other text
   widgets of the same Elementor document belong to the article: an article written as one widget per section had only its
   densest section. A widget in navigation, a header, a footer, an aside, a form, a figure or another ``<article>`` does not.
4. **A reader exercise is not the article.** An element that declares the correct answer of a question
   (:data:`ANSWER_ATTRIBUTES`) is an exercise, with answer options that are wrong on purpose. The part of the article container
   that holds it is excluded (``module_quiz``) when it is less than :data:`coprepan.extraction_widgets.WIDGET_MAX_SHARE` of the
   container's text; otherwise only the declaring element is.
5. **A lead set as a heading is running text.** A heading at the start of the BODY with at least
   :data:`coprepan.extraction_body.MIN_LEAD_WORDS` words and a link in them, on an element not marked as a subtitle, stays
   BODY. 0.3.0 moves a leading heading to the title surface when the page states its text as the description; a CMS that
   derives the description from the first paragraph does so for the lead itself.

No block is split, shortened or rewritten. No rule names an outlet or reads the wording of a text.
"""

from __future__ import annotations

from typing import Any

from . import extraction as E
from . import extraction_article as A
from . import extraction_body as B
from . import extraction_gate as G
from . import extraction_widgets as W
from .canonical import require_sha256, sha256_bytes

VERSION_4_6 = "0.4.6"
PARTS_RULE = "body-select/3"
QUIZ_REASON = "module_quiz"
DECLARED_PROPERTIES = frozenset({"schema:text", "schema:articlebody"})
DECLARED_ITEMPROP = "articlebody"
MIN_RUNNING_WORDS = 25
BUILDER_PART, BUILDER_DOCUMENT = "elementor-widget-text-editor", "elementor"
ANSWER_ATTRIBUTES = frozenset({"data-correct", "data-correct-answer", "data-correct-option", "data-correct-type",
                               "data-is-correct", "data-answer-correct"})


class _Parts(W._Marks):
    """0.4.5's parser with the container and the leading heading decided by ``body-select/3``."""

    def __init__(self, templates: frozenset[str] = frozenset()) -> None:
        super().__init__(templates=templates)
        self.declared: set[int] = set()           # elements that declare themselves the article's text
        self.exercises: set[int] = set()          # elements that declare a correct answer (or hold the input that does)
        self._without_footer = False
        self._chosen: list[int] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        before = self._next
        super().handle_starttag(tag, attrs)
        attributes = dict(attrs)
        opened = self._next > before
        if ANSWER_ATTRIBUTES & attributes.keys() and self.ids:
            self.exercises.add(self.ids[-1])      # a void input: the element around it
        if opened and (DECLARED_PROPERTIES & set((attributes.get("property") or "").lower().split())
                       or DECLARED_ITEMPROP in (attributes.get("itemprop") or "").lower().split()):
            self.declared.add(self._next)

    # -- what the elements are ---------------------------------------------------------------------------------------------

    def chain(self, element: int) -> list[int]:
        return [element, *self._ancestors(element)]

    def _classes(self, element: int) -> list[str]:
        return self.raw_marks_of.get(element, "").split()

    @staticmethod
    def _elements(item: dict[str, Any]) -> list[int]:
        return [*(item.get("ids") or ()), *([item["own"]] if item.get("own") else [])]

    def holds_h1(self, element: int) -> bool:
        return any(item["tag"] == "h1" and element in self._elements(item) for item in self.raw)

    def article_with_h1(self, element: int) -> int | None:
        """The nearest ``<article>`` at or around ``element``, when it holds an ``h1``: the page's article."""
        article = next((e for e in self.chain(element) if self.tag_of.get(e) == "article"), None)
        return article if article is not None and self.holds_h1(article) else None

    def is_article_text(self, element: int) -> bool:
        """Running text of the page's article, without its headline."""
        if self.article_with_h1(element) is None or self.holds_h1(element):
            return False
        return sum(len(item["text"].split()) for item in self.raw if element in self._elements(item)
                   and E._BLOCK_TAGS.get(item["tag"], "unstructured_text") in A._SCORED
                   and item.get("link", 0) <= A.MAX_LINK_SHARE * len(item["text"])) >= MIN_RUNNING_WORDS

    # -- 1. a footer is not the article ------------------------------------------------------------------------------------

    def _best(self) -> int | None:
        best = super()._best()
        if best is None or self._without_footer:
            return best
        footer = next((e for e in self.chain(best) if self.tag_of.get(e) == "footer"), None)
        if footer is None or self.holds_h1(footer):
            return best
        keep = self.raw
        self.raw = [item for item in keep if not any(self.tag_of.get(e) == "footer" for e in self._elements(item))]
        self._without_footer = True
        try:
            other = super()._best()
        finally:
            self.raw, self._without_footer = keep, False
        if other is not None and self.is_article_text(other):
            return other
        return super()._best()                    # the first choice, with its scores

    # -- 2 and 3. the declared body; the text widgets of a page builder -----------------------------------------------------

    def _declared_container(self, chosen: list[int]) -> int | None:
        if len(self.declared) != 1 or not chosen:
            return None
        element = next(iter(self.declared))
        if not self.is_article_text(element):
            return None
        article = self.article_with_h1(element)
        if any(article in self.chain(c) or c in self.chain(article) for c in chosen):
            return None
        return element

    def _builder_parts(self, chosen: list[int]) -> list[int]:
        if not chosen:
            return []
        part = next((e for e in self.chain(chosen[0]) if BUILDER_PART in self._classes(e)), None)
        if part is None:
            return []

        def document_of(element: int) -> int | None:
            return next((e for e in self._ancestors(element) if BUILDER_DOCUMENT in self._classes(e)), None)

        document = document_of(part)
        if document is None:
            return []
        around, under, out = set(self.chain(part)), self._text_under(), []
        for element in sorted(self.raw_marks_of):
            if element == part or element in chosen or BUILDER_PART not in self._classes(element) \
                    or document_of(element) != document or not under.get(element):
                continue
            up = self.chain(element)
            below = up[:up.index(document)]
            if any(self.tag_of.get(e) in A.NON_BODY_BELOW_CONTAINER or (self.tag_of.get(e) == "article" and e not in around)
                   for e in below):
                continue
            out.append(element)
        return out

    def containers_chosen(self) -> list[int]:
        if self._chosen is None:
            chosen = super().containers_chosen()
            declared = self._declared_container(chosen)
            self._chosen = [declared] if declared is not None else [*chosen, *self._builder_parts(chosen)]
        return list(self._chosen)

    # -- 5. a lead set as a heading ------------------------------------------------------------------------------------------

    def _excluded(self, blocks: list[dict[str, Any]], i: int, title: int) -> bool:
        block, item = blocks[i], self.raw[i]
        if block["role"] == E.ROLE_BODY and block["kind"] == "heading" and len(block["text"].split()) >= B.MIN_LEAD_WORDS \
                and item.get("link", 0) > 0 and not self._subtitle_marks(item, A.LEADING_BODY_MARKS):
            return True                           # running text: it stays BODY
        return super()._excluded(blocks, i, title)


def _parsed(text: str, templates: frozenset[str]) -> tuple[list[dict[str, Any]], _Parts]:
    parser = _Parts(templates=templates)
    parser.feed(text)
    parser.close()
    return parser.blocks(), parser


def _settle_templates(blocks: list[dict[str, Any]], parser: _Parts, text: str, table: frozenset[str],
                      earlier: frozenset[str]) -> None:
    """``extraction_widgets._settle_templates`` with the page "without the newer digests" read by this parser, so that the
    guards of 0.4.5 hold in the containers this version chooses as they do elsewhere."""
    new = table - earlier

    def may_be_the_tables(block: dict[str, Any]) -> bool:
        if B.template_digest(block["text"]) not in new:
            return False
        if "selection" in block:
            return block["selection"]["reason"] == "outlet_template"
        return block["role"] == E.ROLE_NON_BODY and "module" not in block

    touched = [i for i, block in enumerate(blocks) if may_be_the_tables(block)]
    if not touched:
        return
    before = _parsed(text, earlier)[0]
    for i in touched:
        if before[i]["role"] == E.ROLE_BODY:
            if W.template_guard(i, blocks, parser):
                blocks[i] = dict(before[i])
                continue
        elif "selection" not in blocks[i]:
            continue
        blocks[i]["selection"] = {"rule": W.TEMPLATE_RULE_4, "decision": E.SELECTION_EXCLUDED, "reason": "outlet_template"}


def _remove_exercises(blocks: list[dict[str, Any]], parser: _Parts) -> None:
    """Rule 4: the BODY blocks of a reader exercise."""
    if not parser.exercises:
        return
    chosen = parser.containers_chosen()
    for declaring in sorted(parser.exercises):
        up = parser.chain(declaring)
        container = next((c for c in up[1:] if c in chosen), None)
        if container is None:
            continue
        child, under = up[up.index(container) - 1], parser._text_under()
        element = child if under.get(child, 0) < W.WIDGET_MAX_SHARE * under.get(container, 0) else declaring
        for block, item in zip(blocks, parser.raw):
            if block["role"] == E.ROLE_BODY and element in parser._elements(item):
                block["role"] = E.ROLE_NON_BODY
                block["selection"] = {"rule": PARTS_RULE, "decision": E.SELECTION_EXCLUDED, "reason": QUIZ_REASON}


def extract_v4_6(body: bytes, *, body_sha256: str, content_type: str, declared_charset: str = E.UNKNOWN,
                 content_encoding: str = E.IDENTITY, templates: frozenset[str] | None = None) -> E.Extraction:
    """``article_html/0.4.6`` (``extraction/3``, a candidate): 0.4.5 with ``body-select/3``."""
    if not isinstance(body, bytes):
        raise E.ExtractionError("a body is bytes")
    if sha256_bytes(body) != require_sha256(body_sha256, "body_sha256"):
        raise E.ExtractionError("the body offered is not the body the digest names")
    if not isinstance(content_type, str) or not content_type:
        raise E.ExtractionError("content_type is the declared media type or 'unknown'")
    record = B._record(body_sha256, body, content_type, declared_charset, content_encoding, VERSION_4_6)
    try:
        decoded = E.decode_content(body, content_encoding) if body else body
        reason = E._refusal(decoded, content_type)
    except E.ContentDecodingError as error:
        reason = error.reason
    if reason is None:
        text, record["decoding"] = E._decode(decoded, declared_charset)
        table = templates if templates is not None else B.body_templates(W.TEMPLATES_PATH_4)
        if G.GATE_METERED in text:                # a reading gate: 0.4.5's blocks, which read its two parts (0.4.4)
            gated = W.extract_v4_5(body, body_sha256=body_sha256, content_type=content_type, declared_charset=declared_charset,
                                   content_encoding=content_encoding, templates=table).record
            record["blocks"], record["metadata"] = gated["blocks"], gated["metadata"]
        else:
            blocks, parser = _parsed(text, table)
            _settle_templates(blocks, parser, text, table, B.body_templates(B.TEMPLATES_PATH))
            W._remove_widgets(blocks, parser)
            _remove_exercises(blocks, parser)
            record["blocks"] = blocks
            record["metadata"] = E._metadata(parser)
    else:
        record["outcome"], record["reason"] = E.OUTCOME_NOT_EXTRACTABLE, reason
    record["extracted_text_sha256"] = sha256_bytes(E.extracted_text_bytes(record["blocks"]))
    record["body_text_sha256"] = sha256_bytes(E.body_text(record["blocks"]).encode("utf-8"))
    return E.Extraction(record)


ARTICLE_4_6 = E.Extractor(A.NAME, VERSION_4_6, extract_v4_6, E.LIFECYCLE_CANDIDATE, record_schema=E.EXTRACTION_SCHEMA_3)   # not adopted

__all__ = ["ARTICLE_4_6", "VERSION_4_6", "PARTS_RULE", "QUIZ_REASON", "DECLARED_PROPERTIES", "DECLARED_ITEMPROP",
           "MIN_RUNNING_WORDS", "BUILDER_PART", "BUILDER_DOCUMENT", "ANSWER_ATTRIBUTES", "extract_v4_6"]
