"""The shared Linguistic Annotation of both corpora, as this corpus uses it (CPD-0094). **PREPARED, NOT ACTIVE**: only
``linguistic_layers`` uses it, and nothing does while ``config/scientific/linguistic_layers.json`` switches nothing on.

The rules are not here. They are in the bundle ``crosscorpus-linguistic-annotation/v1``, whose canonical home is CO.RA.PAN; this repository holds a
byte-identical copy and its digest. :func:`load` compares the two before it runs a line of the copy. What is here is only what belongs to the press:
the names of its columns and where a document states its parser.
"""

from __future__ import annotations

import functools
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Iterable, Mapping, Sequence

from . import release_contract

CONTRACT = "crosscorpus-linguistic-annotation/v1"
PROFILE = "press/v1"
_CHECKOUT = Path(__file__).resolve().parents[2]


class SharedAnnotationRefused(RuntimeError):
    """The copy of the shared implementation is not the pinned one."""


@functools.lru_cache(maxsize=1)
def load(checkout: Path = _CHECKOUT) -> ModuleType:
    """The bundle's module (``identity, layers, morphology, parsing, verbal_complex, word_count``), or a refusal."""
    pin = json.loads((checkout / release_contract.PINS_PATH).read_text(encoding="utf-8"))["contracts"][CONTRACT]
    directory = checkout / pin["path"]
    found = release_contract.tree_digest(directory)
    if found != pin["bundle_sha256"]:
        raise SharedAnnotationRefused(f"{pin['path']} is {found}, pinned is {pin['bundle_sha256']}: the shared rules are changed in their canonical "
                                      f"home ({pin['canonical_home']}) and copied from there, never edited here (a __pycache__ folder counts as well)")
    spec = importlib.util.spec_from_file_location("crosscorpus_linguistic_annotation", directory / "bundle.py")
    module = importlib.util.module_from_spec(spec)
    before, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # a cache folder would change the digest, and the next start would be refused
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = before
    return module


def morph_post(nlp_instrument: str, tokens: Iterable[Mapping[str, Any]], *, input_sha256: str,
               existing_layers: Sequence[str] = ()) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The layer ``morph_post`` of one document from its rows of the table ``tokens`` and its ``documents.nlp_instrument``."""
    bundle = load()
    rows, document = bundle.layers.morph_post(rules(),((t["token_id"], t["form"], t["upos"], t["lemma"], t["morph"]) for t in tokens), input_sha256=input_sha256,
                                       recorded=bundle.identity.from_press(nlp_instrument), instrument=bundle.read_instrument(), existing_layers=existing_layers)
    return [{"token_id": row.pop("anchor"), **row} for row in rows], document


@functools.lru_cache(maxsize=1)
def rules() -> Any:
    """The correction rules of the bundle, loaded once."""
    bundle = load()
    return bundle.morphology.load_rules(bundle.HERE / bundle.RULES)


__all__ = ["CONTRACT", "PROFILE", "SharedAnnotationRefused", "load", "rules", "morph_post"]
