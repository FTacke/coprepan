"""``phs-word-count/v1``: a token counts as a word when it holds a letter or a digit (Unicode ``L*``, ``N*``). A second, named count; it
replaces no denominator. Definition and special cases: ``contracts/WORD_COUNT.md`` in ``panhispanic_studies``."""

from __future__ import annotations

import unicodedata

WORD_COUNT = "phs-word-count/v1"


def counts_as_word(form: str | None) -> bool:
    return any(unicodedata.category(char)[0] in "LN" for char in form or "")
