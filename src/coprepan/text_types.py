"""``text-types/1``: the editorial text of an article as typed units (CPD-0045).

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

VERSION = "text-types/1"
TEXT_TYPES = ("title", "subtitle", "subheading", "body", "caption")
DEFAULT_POPULATION = ("body",)
MIN_CAPTION_WORDS = 4
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
_CREDIT = re.compile(r"^\s*[\(\[]?\s*(fotos?|foto de|imagen(es)?|cr[eé]ditos?|cortes[ií]a|ilustraci[oó]n|video|archivo|captura)\b"
                     r"[^.!?]{0,60}$", re.I)


def _words(text: str) -> int:
    return len(_WORD.findall(text))


def units(record: Mapping[str, Any]) -> dict[str, Any]:
    """The typed units of one record, in document order, and the caption candidates left out with their reason."""
    blocks = record["blocks"]
    body_idx = [b["index"] for b in blocks if b["role"] == E.ROLE_BODY]
    title_idx = [b["index"] for b in blocks if b["kind"] == "title"]
    first = min(title_idx) if title_idx else (min(body_idx) if body_idx else None)
    last = max(body_idx) if body_idx else None
    out, excluded, seen_captions = [], [], set()
    for b in blocks:
        kind, role, selection = b["kind"], b["role"], b.get("selection") or {}
        text_type = None
        if kind == "title":
            text_type = "title"
        elif kind == E.KIND_SUBTITLE:
            text_type = "subtitle"
        elif role == E.ROLE_BODY:
            text_type = "subheading" if kind == "heading" else "body"
        elif kind == "caption" or selection.get("reason") == "module_caption":
            reason = None
            key = re.sub(r"\s+", " ", b["text"]).strip().lower()
            if first is None or last is None or not first <= b["index"] <= last:
                reason = "outside_the_article"
            elif _words(b["text"]) < MIN_CAPTION_WORDS:
                reason = "too_short"
            elif _CREDIT.match(b["text"]):
                reason = "credit_line"
            elif key in seen_captions:
                reason = "repeated_caption"
            if reason is None:
                text_type = "caption"
                seen_captions.add(key)
            else:
                excluded.append({"block_index": b["index"], "reason": reason})
        if text_type:
            out.append({"text_type": text_type, "block_index": b["index"], "order": len(out), "kind": kind, "words": _words(b["text"]),
                        "text_sha256": hashlib.sha256(b["text"].encode("utf-8")).hexdigest()})
    return {"version": VERSION, "units": out, "excluded_captions": excluded}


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
    by_index = {b["index"]: b["text"] for b in record["blocks"]}
    return "\n\n".join(by_index[u["block_index"]] for u in select(typed, types))


__all__ = ["VERSION", "TEXT_TYPES", "DEFAULT_POPULATION", "units", "select", "words", "text_of"]
