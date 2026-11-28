"""``text-types/2``: the editorial text of an article as typed units (CPD-0045; credits split off by CPD-0046).

``text-types/2`` against ``/1`` (operator decision of 2026-11-28): photographer, agency and other pure credits are metadata and
provenance, not caption text. A credit line alone is never a unit (as before); a caption block that mixes a caption with a
credit ("El alcalde en la sesión. Foto: EFE") becomes a caption unit over the caption part only (``span``), and every credit is
recorded with its place under ``credits``. Everything else is unchanged.

The scientific stock of a document is not only its BODY. Every editorial text part that can be identified reliably is kept as a
**typed unit** in document order, with the block it comes from (and so its provenance, record and digests):

| text type | from an ``extraction/3`` record | note |
|---|---|---|
| ``title`` | the block of kind ``title`` | the article's headline |
| ``subtitle`` | blocks of kind ``subtitle`` (role ``title``) | bajada, dek, standfirst -- *standfirst* is the codebook's word for the same thing |
| ``subheading`` | BODY blocks of kind ``heading`` | headings inside the running text; until now counted with the BODY |
| ``body`` | every other BODY block | the running text: paragraphs, list items, quotes, loose text |
| ``caption`` | photo and video captions **reliably attached to the article** (below) | optional |

Nothing else is a unit: navigation, advertising, links to other articles, embedded social posts, page controls and every block
the BODY selection excluded as foreign stay in the record (provenance) and out of the text stock.

**Conservative captions.** A caption is optional; when its attachment is unclear it is left out rather than rescued. A block is a
caption unit when it is a ``caption`` block (``figcaption``) or a block the selection excluded as ``module_caption``, stands
between the title and the last BODY block (inside the article), carries at least ``MIN_CAPTION_WORDS`` letter words, is not a
bare credit line ("Foto: EFE") and is not a repeat of an earlier caption (a gallery printing one caption per slide). Every
block left out has a recorded reason (``excluded``).

**Populations.** ``select(units, types)`` and ``words(units, types)`` give a population and its own denominator (letter words,
the CORE gate's word definition) for any admissible combination of types; ``DEFAULT_POPULATION`` is the running text alone
(``body``). Text type is a property of a unit; document quality, CORE eligibility, genre, origin and provenance are other
layers and are never folded into it.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Iterable, Mapping

from . import extraction as E

VERSION = "text-types/2"
TEXT_TYPES = ("title", "subtitle", "subheading", "body", "caption")
DEFAULT_POPULATION = ("body",)
MIN_CAPTION_WORDS = 4
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
_CREDIT_WORDS = (r"(?:fotos?|foto de|fotograf[ií]as?|imagen(?:es)?|cr[eé]ditos?|cortes[ií]a|ilustraci[oó]n|infograf[ií]a|video|"
                 r"archivo|captura)")
_CREDIT = re.compile(r"^\s*[\(\[]?\s*" + _CREDIT_WORDS + r"\b[^.!?]{0,60}$", re.I)
# a credit at the end of a caption: "... del concejo. Foto: EFE", "... (Foto: EFE)", "... | Crédito: AP"
_TRAILING_CREDIT = re.compile(r"[\s|/·–—-]*[\(\[]?\s*" + _CREDIT_WORDS + r"\s*[:|/–—-]\s*[^.!?()\[\]]{1,60}[\)\]]?\s*$", re.I)
# a credit before a caption: "Foto: EFE | El alcalde ...", "(Foto: AP) El alcalde ..."
_LEADING_CREDIT = re.compile(r"^\s*[\(\[]?\s*" + _CREDIT_WORDS + r"\s*[:/]\s*[^.!?|()\[\]]{1,40}?(?:[\)\]]\s*|\s+[|/–—-]\s+)", re.I)


def _words(text: str) -> int:
    return len(_WORD.findall(text))


def split_credit(text: str) -> tuple[tuple[int, int], list[tuple[int, int]]]:
    """``(caption span, credit spans)`` of a caption block's text: photographer, agency and other credits are metadata and
    provenance, not caption text (operator decision of 2026-11-28). Offsets are characters, end exclusive; a block with no
    recognisable credit is one caption span. A credit is split off only where enough caption text remains."""
    start, end, credits = 0, len(text), []
    lead = _LEADING_CREDIT.match(text)
    if lead and _words(text[lead.end():]) >= MIN_CAPTION_WORDS:
        credits.append((0, lead.end()))
        start = lead.end()
    trail = _TRAILING_CREDIT.search(text, start)
    if trail and _words(text[start:trail.start()]) >= MIN_CAPTION_WORDS:
        credits.append((trail.start(), end))
        end = trail.start()
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return (start, end), credits


def units(record: Mapping[str, Any]) -> dict[str, Any]:
    """The typed units of one record, in document order, and the caption candidates left out with their reason."""
    blocks = record["blocks"]
    body_idx = [b["index"] for b in blocks if b["role"] == E.ROLE_BODY]
    title_idx = [b["index"] for b in blocks if b["kind"] == "title"]
    first = min(title_idx) if title_idx else (min(body_idx) if body_idx else None)
    last = max(body_idx) if body_idx else None
    out, excluded, credits, seen_captions = [], [], [], set()
    for b in blocks:
        kind, role, selection = b["kind"], b["role"], b.get("selection") or {}
        text_type, span = None, None
        if kind == "title":
            text_type = "title"
        elif kind == E.KIND_SUBTITLE:
            text_type = "subtitle"
        elif role == E.ROLE_BODY:
            text_type = "subheading" if kind == "heading" else "body"
        elif kind == "caption" or selection.get("reason") == "module_caption":
            reason = None
            whole_credit = bool(_CREDIT.match(b["text"]))
            (s0, s1), found = ((0, len(b["text"])), []) if whole_credit else split_credit(b["text"])
            caption = b["text"][s0:s1]
            key = re.sub(r"\s+", " ", caption).strip().lower()
            if first is None or last is None or not first <= b["index"] <= last:
                reason = "outside_the_article"
            elif _words(caption) < MIN_CAPTION_WORDS:
                reason = "too_short"
            elif whole_credit:
                reason = "credit_line"
            elif key in seen_captions:
                reason = "repeated_caption"
            if whole_credit and reason != "outside_the_article":
                credits.append({"block_index": b["index"], "span": [0, len(b["text"])]})
            if reason is None:
                text_type, span = "caption", (s0, s1)
                seen_captions.add(key)
                credits.extend({"block_index": b["index"], "span": list(c)} for c in found)
            else:
                excluded.append({"block_index": b["index"], "reason": reason})
        if text_type:
            text = b["text"] if span is None else b["text"][span[0]:span[1]]
            unit = {"text_type": text_type, "block_index": b["index"], "order": len(out), "kind": kind, "words": _words(text),
                    "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}
            if span is not None and span != (0, len(b["text"])):
                unit["span"] = list(span)
            out.append(unit)
    # credits (photographer, agency) are metadata and provenance: recorded with their place, never a text unit
    return {"version": VERSION, "units": out, "excluded_captions": excluded, "credits": credits}


def unit_text(record: Mapping[str, Any], unit: Mapping[str, Any]) -> str:
    """The text of one unit: its block's text, or the part of it the unit's ``span`` names (a caption without its credit)."""
    text = next(b["text"] for b in record["blocks"] if b["index"] == unit["block_index"])
    span = unit.get("span")
    return text if span is None else text[span[0]:span[1]]


def select(typed: Iterable[Mapping[str, Any]], types: Iterable[str] = DEFAULT_POPULATION) -> list[Mapping[str, Any]]:
    wanted = set(types)
    unknown = wanted - set(TEXT_TYPES)
    if unknown:
        raise ValueError(f"not a text type: {sorted(unknown)}")
    return [u for u in typed if u["text_type"] in wanted]


def words(typed: Iterable[Mapping[str, Any]], types: Iterable[str] = DEFAULT_POPULATION) -> int:
    """The population's own denominator: letter words of the selected types only."""
    return sum(u["words"] for u in select(typed, types))


def text_of(record: Mapping[str, Any], typed: Iterable[Mapping[str, Any]], types: Iterable[str] = DEFAULT_POPULATION) -> str:
    """The text of a population, units in document order, separated by blank lines (never re-joined across types)."""
    return "\n\n".join(unit_text(record, u) for u in select(typed, types))


__all__ = ["VERSION", "TEXT_TYPES", "DEFAULT_POPULATION", "units", "unit_text", "split_credit", "select", "words", "text_of"]
