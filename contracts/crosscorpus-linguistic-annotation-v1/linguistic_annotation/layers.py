"""The layers ``morph_post`` and ``verbal_complexes`` of one document from its stored tokens: rows and the document's own row. No parser, no writing.

The corpus brings the tokens and stores the answer. Asking again for the same tokens gives the same bytes, so an interrupted run goes on where
it stopped: :func:`is_current` tells which documents are done.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any, Iterable, Mapping, Sequence

from . import approval, identity, lemmas, morphology, verbal_complex_v3
from .tokens import AnnotatedToken

COLUMNS = morphology.Judgement._fields[:-1]
#: row of ``morph_post_documents`` without the corpus' own document key
DOCUMENT_COLUMNS = ("correction_id", "correction_version", "correction_sha256", "bundle_sha256", "input_sha256", "n_rows", "annotation_identity")


CORRECTION = ("morphology", "ambiguity")
COMPLEXES = (*CORRECTION, "verbal_complexes")
#: row of ``verbal_complex_documents`` without the corpus' own document key
COMPLEX_DOCUMENT_COLUMNS = ("rules_version", "rules_sha256", "correction_sha256", "input_sha256", "n_complexes", "annotation_identity")
LEMMAS = (*CORRECTION, "lemmas")
#: row of ``lemma_l1_documents`` without the corpus' own document key
LEMMA_DOCUMENT_COLUMNS = ("lemma_id", "lemma_sha256", "correction_sha256", "input_sha256", "n_rows", "annotation_identity")


def morph_post(rules: morphology.Rules, tokens: Iterable[tuple[Any, str, str, str, str]], *, input_sha256: str, recorded: Mapping[str, Any],
               instrument: Mapping[str, Any], existing_layers: Sequence[str] = ()) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """``tokens``: anchor, form, part of speech, lemma and morphology as the parser gave them. ``recorded``: the identity of that parse. A token has a
    row only where the layer says something; an absent value is ``None``."""
    morphology.refuse_double(existing_layers)
    if (recorded["components"].get("morphology") or {}).get("id"):
        raise morphology.DoubleCorrection("the recorded identity already names a morphological correction")
    if len(input_sha256) != 64:
        raise ValueError("input_sha256: the digest of the parser output that was read")
    rows, seen = [], set()
    for anchor, form, upos, lemma, morph in tokens:
        if anchor in seen:
            raise ValueError(f"two tokens with the anchor {anchor!r}")
        seen.add(anchor)
        found = morphology.judge(rules, form, upos, lemma, *morphology.features(morph))
        if found.stated:
            rows.append({"anchor": anchor, **{name: getattr(found, name) or None for name in COLUMNS}})
    stated = identity.with_layers(recorded, instrument, ("morphology", "ambiguity"))
    return rows, {"correction_id": rules.correction_id, "correction_version": rules.version, "correction_sha256": rules.correction_sha256,
                  "bundle_sha256": rules.bundle_sha256, "input_sha256": input_sha256, "n_rows": len(rows),
                  "annotation_identity": identity.canonical(stated).decode("utf-8")}


def verbal_complexes(text_id: str, tokens: Sequence[AnnotatedToken], post_rows: Mapping[int, Mapping[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Rows of ``verbal_complexes`` and ``verbal_complex_members`` of one text (a turn, a unit). ``tokens``: all its tokens as the parser gave them, punctuation
    included or not; ``post_rows``: token index -> row of ``morph_post``. The corpus puts its own token ids in the place of the indices."""
    found = verbal_complex_v3.derive(verbal_complex_v3.prepared(text_id, tokens, post_rows))
    times = Counter(m.token_index for c in found for m in c.members)
    complexes, members = [], []
    for c in found:
        stated = c.to_dict()
        complexes.append({"complex_id": c.complex_id, "text_id": text_id, "rules_version": c.rules_version, "predicate_index": c.predicate_index, "predicate_lemma": c.predicate_lemma,
                          **stated["features"], "patterns": stated["patterns"], "paradigm": c.paradigm, "perfect_scope": c.perfect_scope,
                          "auxiliado_paradigm": c.auxiliado_paradigm, "default_reference": c.default_reference, "finite_carrier_index": c.finite_carrier_index,
                          "notes": stated["notes"], "member_count": len(c.members), "member_indices": list(c.member_indices), "member_roles": [m.role for m in c.members],
                          "shared_member_indices": [m.token_index for m in c.members if times[m.token_index] > 1]})
        members += [{"complex_id": c.complex_id, "member_position": n, **m.to_dict(), "is_predicate": m.token_index == c.predicate_index,
                     "shared_member": times[m.token_index] > 1, "member_of_complexes": times[m.token_index]} for n, m in enumerate(c.members)]
    return complexes, members


def verbal_complex_document(morph_document: Mapping[str, Any], instrument: Mapping[str, Any], *, input_sha256: str, n_complexes: int) -> dict[str, Any]:
    """The document's row of ``verbal_complex_documents``. ``morph_document``: its row of ``morph_post_documents``; the complexes read the corrected values, so
    a document without this instrument's correction of the same parser output is refused."""
    if not is_current(morph_document, input_sha256=input_sha256, instrument=instrument):
        raise ValueError("the complexes need the layer morph_post of this instrument for the same parser output")
    part = instrument["components"]["verbal_complexes"]
    if part["id"] != verbal_complex_v3.RULES_VERSION:
        raise ValueError(f"the instrument names {part['id']}, this module is {verbal_complex_v3.RULES_VERSION}")
    stated = identity.with_layers(json.loads(morph_document["annotation_identity"]), instrument, ("verbal_complexes",))
    return {"rules_version": part["id"], "rules_sha256": part["sha256"], "correction_sha256": morph_document["correction_sha256"], "input_sha256": input_sha256,
            "n_complexes": n_complexes, "annotation_identity": identity.canonical(stated).decode("utf-8")}


def lemma_l1(rules: lemmas.Rules, tokens: Iterable[tuple[Any, str, str, str, Any]], post_rows: Mapping[Any, Mapping[str, Any]], *, input_sha256: str,
             morph_document: Mapping[str, Any], instrument: Mapping[str, Any], existing_layers: Sequence[str] = ()) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Rows of the layer ``lemma_l1`` of one document and its row of ``lemma_l1_documents``. ``tokens``: ALL tokens of the document in stored order, as anchor,
    form, part of speech, the PARSER's lemma and a key of the sentence (the same for the tokens of one sentence); ``post_rows``: anchor -> row of ``morph_post``;
    ``morph_document``: the document's row of ``morph_post_documents``. The lemma read is ``post_lemma`` where a rule set one. Nothing is written over: the
    answer stands in columns of its own, and the effective lemma is ``l1_lemma``, else ``post_lemma``, else the parser's."""
    if lemmas.LAYER in ([existing_layers] if isinstance(existing_layers, str) else existing_layers):
        raise morphology.DoubleCorrection(f"the layer {lemmas.LAYER} is already there: it is not applied on top of itself")
    if not is_current(morph_document, input_sha256=input_sha256, instrument=instrument):
        raise ValueError("the lemmas need the layer morph_post of this instrument for the same parser output")
    recorded = json.loads(morph_document["annotation_identity"])
    if (recorded["components"].get("lemmas") or {}).get("id"):
        raise morphology.DoubleCorrection("the recorded identity already names a lemma layer")
    part = instrument["components"]["lemmas"]
    if (part["id"], part["sha256"]) != (rules.id, rules.sha256):
        raise ValueError(f"the rules loaded are not the instrument's {part['id']} {part['sha256'][:16]}")
    rows, seen, sentences = [], set(), set()
    tokens = list(tokens)
    for i, (anchor, form, upos, lemma, sentence) in enumerate(tokens):
        before = tokens[i - 1] if i and tokens[i - 1][4] == sentence else None
        after = tokens[i + 1] if i + 1 < len(tokens) and tokens[i + 1][4] == sentence else None
        around = (before and before[1], before and before[2], after and after[1])
        if anchor in seen:
            raise ValueError(f"two tokens with the anchor {anchor!r}")
        seen.add(anchor)
        start = False                                   # the first word of its sentence: a capital there says nothing about a name
        if sentence not in sentences and any(c.isalnum() for c in form or ""):
            sentences.add(sentence)
            start = True
        corrected = post_rows.get(anchor)
        if corrected and corrected.get("rule_id"):
            lemma = corrected.get("post_lemma") or lemma
        found = lemmas.judge(rules, form, upos, lemma, start, around)
        if found is not lemmas.NOTHING:
            rows.append({"anchor": anchor, **found._asdict()})
    if unread := set(post_rows) - seen:
        raise ValueError(f"{len(unread)} rows of morph_post without a token")
    stated = identity.with_layers(recorded, instrument, ("lemmas",))
    return rows, {"lemma_id": part["id"], "lemma_sha256": part["sha256"], "correction_sha256": morph_document["correction_sha256"], "input_sha256": input_sha256,
                  "n_rows": len(rows), "annotation_identity": identity.canonical(stated).decode("utf-8")}


def is_current(document_row: Mapping[str, Any] | None, *, input_sha256: str, instrument: Mapping[str, Any], layers: Sequence[str] = CORRECTION) -> bool:
    """Is the stored layer of this document the answer of this instrument to this parser output? For the complexes ``layers=COMPLEXES``."""
    if not document_row or document_row["input_sha256"] != input_sha256:
        return False
    return not identity.updates(json.loads(document_row["annotation_identity"]), instrument, layers)


def _release_problems(rows: list[Mapping[str, Any]], layer_rows: Mapping[Any, int], documents: Iterable[Any], *, key: str, count: str, other: int,
                      instrument: Mapping[str, Any], layers: Sequence[str]) -> list[str]:
    wanted, counted = set(documents), Counter(row[key] for row in rows)
    identities = Counter(row["annotation_identity"] or "" for row in rows)
    wrong = sum(n for text, n in identities.items() if not text or identity.updates(json.loads(text), instrument, layers))
    out = [("documents without the layer", len(wanted - set(counted))), ("documents the release does not hold", len(set(counted) - wanted)),
           ("documents stated twice", sum(n > 1 for n in counted.values())), ("rows of documents that are not stated", len(set(layer_rows) - set(counted))),
           ("documents with another number of rows than stated", sum(row[count] != layer_rows.get(row[key], 0) for row in rows)),
           ("documents corrected by other rules", other), ("documents not annotated with this instrument", wrong)]
    return [f"{what}: {n}" for what, n in out if n]


def release_problems(document_rows: Iterable[Mapping[str, Any]], layer_rows: Mapping[Any, int], documents: Iterable[Any], *, key: str,
                     instrument: Mapping[str, Any], rules: morphology.Rules) -> list[str]:
    """What forbids a release to carry the layer; an empty list allows it. ``documents``: every document of the release that has tokens; ``layer_rows``: rows
    of the layer per document; ``key``: the corpus' document key. A release carries the layer for all its documents, made with one instrument, or not at all."""
    rows = list(document_rows)
    here = (rules.correction_id, rules.version, rules.correction_sha256, rules.bundle_sha256)
    other = sum((row["correction_id"], row["correction_version"], row["correction_sha256"], row["bundle_sha256"]) != here for row in rows)
    return _release_problems(rows, layer_rows, documents, key=key, count="n_rows", other=other, instrument=instrument, layers=CORRECTION)


def complex_release_problems(document_rows: Iterable[Mapping[str, Any]], layer_rows: Mapping[Any, int], documents: Iterable[Any], *, key: str,
                             instrument: Mapping[str, Any], rules: morphology.Rules) -> list[str]:
    """The same for the verbal complexes; ``layer_rows``: complexes per document. The release has to pass :func:`release_problems` as well.
    Rules without an approval (:mod:`.approval`) go into no release."""
    rows = list(document_rows)
    other = sum(row["correction_sha256"] != rules.correction_sha256 for row in rows)
    refused = approval.refusal(instrument, "verbal_complexes")
    return [refused] * bool(refused) + _release_problems(rows, layer_rows, documents, key=key, count="n_complexes", other=other, instrument=instrument, layers=COMPLEXES)


def lemma_release_problems(document_rows: Iterable[Mapping[str, Any]], layer_rows: Mapping[Any, int], documents: Iterable[Any], *, key: str,
                           instrument: Mapping[str, Any], rules: morphology.Rules) -> list[str]:
    """The same for the lemma layer. The release has to pass :func:`release_problems` as well. Rules without an approval go into no release."""
    rows, part = list(document_rows), instrument["components"]["lemmas"]
    other = sum(row["correction_sha256"] != rules.correction_sha256 or row["lemma_sha256"] != part["sha256"] for row in rows)
    refused = approval.refusal(instrument, "lemmas")
    return [refused] * bool(refused) + _release_problems(rows, layer_rows, documents, key=key, count="n_rows", other=other, instrument=instrument, layers=LEMMAS)
