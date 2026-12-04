"""``text-normalization/1``: the minimal technical normalisation of an extracted press text before NLP (CPD-0049).

A press text is published, edited writing. Its linguistic surface is kept as it was published; this stage only makes the
characters technically uniform, and every change is recorded with its place, so that every offset of the normalised text maps
back to the extracted text (``extraction/3`` block text, or the span of a typed unit).

What extraction already does (``extraction.py``): character references decoded once (``HTMLParser(convert_charrefs=True)``) and
ASCII white space folded to one space. What is left, and what this stage does — nothing else:

==========================  ===============================================================================================
operation                   what
==========================  ===============================================================================================
``entity_residue``          a character reference left in the text by a page that escaped twice (``&amp;quot;`` → ``&quot;``
                            after extraction): decoded once, only when it is a well-formed reference to a defined character
                            (``&#…;``, ``&#x…;``, or a named HTML5 reference written with its semicolon)
``invisible_removed``       soft hyphen U+00AD, zero-width space U+200B, word joiner U+2060, byte-order mark U+FEFF: removed
``control_removed``         control characters (Unicode category ``Cc``) other than white space: removed
``space_mapped``            every other white-space character (no-break space U+00A0, U+2000–U+200A, U+202F, U+205F, U+3000,
                            tab, line breaks) → one ASCII space
``whitespace_collapsed``    a run of spaces → one space; leading and trailing spaces removed
``nfc``                     canonical composition (Unicode NFC) of a base character with its combining marks
==========================  ===============================================================================================

Deliberately **not** done: compatibility normalisation (NFKC would turn ``º`` into ``o`` and ``½`` into ``1⁄2``), case,
spelling, accents, regional forms, quotation marks, dashes, ellipses, apostrophes and every other punctuation, numbers,
abbreviations, missing or broken text. A U+FFFD replacement character (a decoding failure upstream) is **kept** and counted:
its source text is lost and is not reconstructed. Zero-width joiner and non-joiner are kept (they join emoji sequences).
"""

from __future__ import annotations

import bisect
import html
import html.entities
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from .canonical import sha256_bytes

VERSION = "text-normalization/1"
OPERATIONS = ("entity_residue", "invisible_removed", "control_removed", "space_mapped", "whitespace_collapsed", "nfc")
INVISIBLE = frozenset("­​⁠﻿")
REPLACEMENT_CHARACTER = "�"
_ENTITY = re.compile(r"&(?:#[0-9]{1,7}|#[xX][0-9a-fA-F]{1,6}|[A-Za-z][A-Za-z0-9]{1,31});")


def _defined_reference(reference: str) -> str | None:
    """The character(s) a well-formed reference names, or ``None`` (an unknown name, a surrogate, a control character)."""
    if reference[1] == "#":
        number = int(reference[3:-1], 16) if reference[2] in "xX" else int(reference[2:-1])
        if not 0 < number <= 0x10FFFF or 0xD800 <= number <= 0xDFFF:
            return None
        value = chr(number)
    else:
        if reference[1:] not in html.entities.html5:
            return None
        value = html.unescape(reference)
    if any(unicodedata.category(char) == "Cc" and not char.isspace() for char in value):
        return None
    return value


@dataclass(frozen=True)
class Normalized:
    """The normalised text, the changes made, and the map back. ``edits`` lists every changed piece as
    ``[norm_start, norm_end, orig_start, orig_end]``; between two edits the texts agree character for character."""

    text: str
    source_length: int
    edits: tuple[tuple[int, int, int, int], ...]
    counts: dict[str, int]
    replacement_characters: int
    source_sha256: str
    text_sha256: str
    version: str = VERSION
    _starts: tuple[int, ...] = field(default=(), repr=False, compare=False)

    def to_source(self, offset: int) -> int:
        """The source offset of a normalised offset (a position *between* characters, 0…len). A position inside a changed
        piece maps to that piece's source start; its end maps to the piece's source end."""
        if not 0 <= offset <= len(self.text):
            raise ValueError(f"offset {offset} outside 0..{len(self.text)}")
        index = bisect.bisect_right(self._starts, offset) - 1
        if index < 0:
            return offset
        n0, n1, o0, o1 = self.edits[index]
        if offset < n1:
            return o0
        if offset == n1:
            return o1
        return o1 + (offset - n1)

    def source_span(self, start: int, end: int) -> tuple[int, int]:
        """The source span of a normalised span: its start's source start, its end's source end."""
        return self.to_source(start), self.to_source(end)

    def record(self) -> dict[str, Any]:
        """What an artifact stores of the normalisation (the text itself is stored by the caller)."""
        return {"version": self.version, "source_sha256": self.source_sha256, "text_sha256": self.text_sha256,
                "source_length": self.source_length, "length": len(self.text), "edits": [list(edit) for edit in self.edits],
                "counts": dict(self.counts), "replacement_characters": self.replacement_characters}


def normalize(source: str) -> Normalized:
    """``text-normalization/1`` of one unit's text. Pure and deterministic."""
    counts = dict.fromkeys(OPERATIONS, 0)
    # pieces: (output text, source start, source end, changed)
    pieces: list[tuple[str, int, int, bool]] = []
    position = 0
    for match in _ENTITY.finditer(source):
        value = _defined_reference(match.group(0))
        if value is None:
            continue
        pieces += [(char, i, i + 1, False) for i, char in enumerate(source[position:match.start()], position)]
        pieces.append((value, match.start(), match.end(), True))
        counts["entity_residue"] += 1
        position = match.end()
    pieces += [(char, i, i + 1, False) for i, char in enumerate(source[position:], position)]

    cleaned: list[tuple[str, int, int, bool]] = []
    for text, start, end, changed in pieces:
        out = []
        for char in text:
            if char in INVISIBLE:
                counts["invisible_removed"] += 1
                changed = True
            elif char.isspace():
                if char != " ":
                    counts["space_mapped"] += 1
                    changed = True
                out.append(" ")
            elif unicodedata.category(char) == "Cc":
                counts["control_removed"] += 1
                changed = True
            else:
                out.append(char)
        cleaned.append(("".join(out), start, end, changed))

    # one space for a run of spaces; none at either end (a removed piece keeps its place as an empty piece)
    collapsed: list[tuple[str, int, int, bool]] = []
    seen_text, last_space = False, False
    for text, start, end, changed in cleaned:
        if text == " ":
            if not seen_text or last_space:          # a space before any text, or after a space: dropped
                counts["whitespace_collapsed"] += 1
                collapsed.append(("", start, end, True))
                continue
            last_space = True
        elif text:
            seen_text, last_space = True, text.endswith(" ")
        collapsed.append((text, start, end, changed))
    for index in range(len(collapsed) - 1, -1, -1):  # trailing spaces
        text, start, end, _ = collapsed[index]
        if text == "":
            continue
        if text == " ":
            counts["whitespace_collapsed"] += 1
            collapsed[index] = ("", start, end, True)
            continue
        break

    # canonical composition, base character + combining marks, as one piece
    composed: list[tuple[str, int, int, bool]] = []
    for text, start, end, changed in collapsed:
        if composed and text and unicodedata.combining(text[0]) and composed[-1][0]:
            previous, p_start, _p_end, p_changed = composed[-1]
            composed[-1] = (previous + text, p_start, end, p_changed or changed)
        else:
            composed.append((text, start, end, changed))
    final: list[tuple[str, int, int, bool]] = []
    for text, start, end, changed in composed:
        nfc = unicodedata.normalize("NFC", text)
        if nfc != text:
            counts["nfc"] += 1
            changed = True
        final.append((nfc, start, end, changed))

    out_text, edits, cursor = [], [], 0
    for text, start, end, changed in final:
        if changed or len(text) != end - start:
            if edits and edits[-1][1] == cursor and edits[-1][3] == start:     # adjacent changes form one edit
                n0, _, o0, _ = edits[-1]
                edits[-1] = (n0, cursor + len(text), o0, end)
            else:
                edits.append((cursor, cursor + len(text), start, end))
        out_text.append(text)
        cursor += len(text)
    result = "".join(out_text)
    if unicodedata.normalize("NFC", result) != result:
        raise ValueError(f"{VERSION}: the composed text is not NFC")   # a composition across pieces this stage does not make
    return Normalized(text=result, source_length=len(source), edits=tuple(edits), counts=counts,
                      replacement_characters=result.count(REPLACEMENT_CHARACTER), source_sha256=sha256_bytes(source.encode("utf-8")),
                      text_sha256=sha256_bytes(result.encode("utf-8")), _starts=tuple(edit[0] for edit in edits))


__all__ = ["VERSION", "OPERATIONS", "INVISIBLE", "Normalized", "normalize"]
