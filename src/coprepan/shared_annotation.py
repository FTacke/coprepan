"""The shared Linguistic Annotation of both corpora, as this corpus uses it (CPD-0094). **PREPARED, NOT ACTIVE**: only
``linguistic_layers`` uses it, and nothing does while ``config/scientific/linguistic_layers.json`` switches nothing on.

The rules are not here. They are in the bundle ``crosscorpus-linguistic-annotation/v1``, whose canonical home is CO.RA.PAN; this repository holds a
byte-identical copy and its digest. :func:`load` compares the two before it runs a line of the copy. What is here is only what belongs to the press:
the names of its columns and where a document states its parser.
"""

from __future__ import annotations

import functools
import hashlib
import importlib.util
import json
import sys
import unicodedata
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
    """The bundle's module (``approval, identity, layers, lemmas, morphology, parsing, verbal_complex, word_count``), or a refusal."""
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


def verbal_complexes(tokens: Sequence[Mapping[str, Any]], post_rows: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The rows of ``verbal_complexes`` and ``verbal_complex_members`` of one document, from its rows of ``tokens`` (in stored order) and of
    ``morph_post``. A text of the rules is a unit. Only the translation is here: the unit's running index for ``token_id``, the bundle's columns
    back into the press's (``unit_id``, ``*_token_id``). Punctuation goes in; the bundle leaves it out and attaches the heads anew."""
    bundle = load()
    token = bundle.layers.AnnotatedToken
    post = {row["token_id"]: row for row in post_rows}
    units: dict[str, list[Mapping[str, Any]]] = {}
    for t in tokens:
        units.setdefault(t["unit_id"], []).append(t)
    complexes: list[dict[str, Any]] = []
    members: list[dict[str, Any]] = []
    for unit_id, own in units.items():
        ids = [t["token_id"] for t in own]
        at = {token_id: index for index, token_id in enumerate(ids)}
        sentences: dict[str, int] = {}
        given = [token(index=index, text=t["form"], char_start=t["char_start"] or 0, char_end=t["char_end"] or 0, lemma=t["lemma"], pos=t["upos"],
                       tag=t["xpos"] or "", morph=json.loads(t["morph"]) if isinstance(t["morph"], str) else dict(t["morph"] or {}),
                       dep=t["deprel"], head_index=index if t["head_token_id"] is None else at[t["head_token_id"]],
                       sentence_index=sentences.setdefault(t["sentence_id"], len(sentences)), is_punct=_is_punct_from_form(t["form"]))
                 for index, t in enumerate(own)]
        found, of_found = bundle.layers.verbal_complexes(unit_id, given, {at[i]: post[i] for i in ids if i in post})
        for row in found:
            row["unit_id"] = row.pop("text_id")
            for theirs, ours in (("predicate_index", "predicate_token_id"), ("finite_carrier_index", "finite_carrier_token_id"),
                                 ("nonverbal_predicate_index", "nonverbal_predicate_token_id")):
                index = row.pop(theirs)
                row[ours] = None if index is None else ids[index]
            for theirs, ours in (("member_indices", "member_token_ids"), ("shared_member_indices", "shared_member_token_ids")):
                row[ours] = [ids[index] for index in row.pop(theirs)]
        for row in of_found:
            row["token_id"] = ids[row.pop("token_index")]
        complexes += found
        members += of_found
    return complexes, members


def _is_punct_from_form(form: str) -> bool:
    """The tokeniser's ``is_punct``, which the stored tokens do not carry: every character is Unicode punctuation (spaCy's own definition;
    ``tests/test_csd_linguistic_layers.py`` holds it against every token of the bundle's reference parses)."""
    return bool(form) and all(unicodedata.category(character).startswith("P") for character in form)


def verbal_complex_document(morph_document: Mapping[str, Any], *, input_sha256: str, n_complexes: int) -> dict[str, Any]:
    """The document's row of ``verbal_complex_documents``; ``morph_document`` is its row of ``morph_post_documents`` for the same tokens."""
    bundle = load()
    return bundle.layers.verbal_complex_document(morph_document, bundle.read_instrument(), input_sha256=input_sha256, n_complexes=n_complexes)


def lemma_l1(tokens: Sequence[Mapping[str, Any]], post_rows: Sequence[Mapping[str, Any]], morph_document: Mapping[str, Any], *, input_sha256: str,
             existing_layers: Sequence[str] = ()) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The layer ``lemma_l1`` of one document from its rows of ``tokens`` (in stored order), of ``morph_post`` and its row of
    ``morph_post_documents`` for the same tokens. The parser's lemma and ``post_lemma`` are read, never written."""
    bundle = load()
    rows, document = bundle.layers.lemma_l1(
        lemma_rules(), ((t["token_id"], t["form"], t["upos"], t["lemma"], t["sentence_id"]) for t in tokens),
        {row["token_id"]: row for row in post_rows}, input_sha256=input_sha256, morph_document=morph_document,
        instrument=bundle.read_instrument(), existing_layers=existing_layers)
    return [{"token_id": row.pop("anchor"), **row} for row in rows], document


def words_by_form(tokens: Iterable[Mapping[str, Any]], units: Iterable[Mapping[str, Any]]) -> int:
    """``phs-word-count/v1`` of one press document: the tokens of its BODY units whose written form the bundle's rule counts, whatever the
    parser calls them. The rule is the bundle's; here is only which tokens are the press's population."""
    counts = load().word_count.counts_as_word
    body = {}
    for unit in units:
        body[unit["unit_id"]] = unit["text_type"] == "body"
    words = 0
    for token in tokens:
        if token["unit_id"] not in body:
            raise ValueError(f"{token['unit_id']}: a token of a unit the document does not list; its words cannot be counted")
        words += body[token["unit_id"]] and counts(token["form"])
    return int(words)


def word_count_definition() -> tuple[str, str]:
    """``(rule, SHA-256 of its vector file)`` of the pinned bundle, as a layer's metadata states them."""
    bundle = load()
    return (bundle.read_instrument()["components"]["word_count"]["id"],
            hashlib.sha256((bundle.HERE / "conformance" / "word_count.csv").read_bytes()).hexdigest())


@functools.lru_cache(maxsize=1)
def lemma_rules() -> Any:
    """The tables and switches of the bundle's lemma layer, loaded once."""
    bundle = load()
    return bundle.lemmas.load_rules(bundle.HERE, bundle.read_instrument())


@functools.lru_cache(maxsize=1)
def rules() -> Any:
    """The correction rules of the bundle, loaded once."""
    bundle = load()
    return bundle.morphology.load_rules(bundle.HERE / bundle.RULES)


__all__ = ["CONTRACT", "PROFILE", "SharedAnnotationRefused", "load", "rules", "lemma_rules", "morph_post", "lemma_l1", "verbal_complexes",
           "verbal_complex_document", "words_by_form", "word_count_definition"]
