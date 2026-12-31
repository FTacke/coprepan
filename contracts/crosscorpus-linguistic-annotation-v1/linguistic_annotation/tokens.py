"""The token and the text both corpora hand to the rules. Standard library only.

A medium's own fields (word anchors, times, production events, text types) stay with the medium: a rule that needed them would not be shared.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AnnotatedToken:
    index: int
    text: str
    char_start: int
    char_end: int
    lemma: str
    pos: str
    tag: str
    morph: dict[str, str]
    dep: str
    #: index of the head in the same text; the token's own index for a root
    head_index: int
    sentence_index: int
    #: the tokeniser's own flag, which is not the same question as ``pos == "PUNCT"`` (CONTRACT section 5)
    is_punct: bool
    ent_type: str = ""
    ent_iob: str = "O"


@dataclass(frozen=True)
class AnnotatedView:
    """One parsed text: a turn in the radio, a unit in the press. ``transcript_id`` names it and begins the ids of its verbal complexes."""

    transcript_id: str
    tokens: tuple[AnnotatedToken, ...]
    text: str = ""
    #: what became of the requested sentence starts (:meth:`.parsing.Parser.parse`)
    sentence_contract: dict = field(default_factory=dict)
