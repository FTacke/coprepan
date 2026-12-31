"""The layer ``morph_post`` of one document from its stored tokens: rows and the document's own row. No parser, no writing.

The corpus brings the tokens and stores the answer. Asking again for the same tokens gives the same bytes, so an interrupted run goes on where
it stopped: :func:`is_current` tells which documents are done.
"""

from __future__ import annotations

import json
from collections import Counter
from typing import Any, Iterable, Mapping, Sequence

from . import identity, morphology

COLUMNS = morphology.Judgement._fields[:-1]
#: row of ``morph_post_documents`` without the corpus' own document key
DOCUMENT_COLUMNS = ("correction_id", "correction_version", "correction_sha256", "bundle_sha256", "input_sha256", "n_rows", "annotation_identity")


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


def is_current(document_row: Mapping[str, Any] | None, *, input_sha256: str, instrument: Mapping[str, Any]) -> bool:
    """Is the stored layer of this document the answer of this instrument to this parser output?"""
    if not document_row or document_row["input_sha256"] != input_sha256:
        return False
    return not identity.updates(json.loads(document_row["annotation_identity"]), instrument, ("morphology", "ambiguity"))


def release_problems(document_rows: Iterable[Mapping[str, Any]], layer_rows: Mapping[Any, int], documents: Iterable[Any], *, key: str,
                     instrument: Mapping[str, Any], rules: morphology.Rules) -> list[str]:
    """What forbids a release to carry the layer; an empty list allows it. ``documents``: every document of the release that has tokens; ``layer_rows``: rows
    of the layer per document; ``key``: the corpus' document key. A release carries the layer for all its documents, made with one instrument, or not at all."""
    rows, wanted = list(document_rows), set(documents)
    counted = Counter(row[key] for row in rows)
    out = [("documents without the layer", len(wanted - set(counted))), ("documents the release does not hold", len(set(counted) - wanted)),
           ("documents stated twice", sum(n > 1 for n in counted.values())), ("rows of documents that are not stated", len(set(layer_rows) - set(counted))),
           ("documents with another number of rows than stated", sum(row["n_rows"] != layer_rows.get(row[key], 0) for row in rows))]
    stated = Counter((row["correction_id"], row["correction_version"], row["correction_sha256"], row["bundle_sha256"]) for row in rows)
    here = (rules.correction_id, rules.version, rules.correction_sha256, rules.bundle_sha256)
    out.append(("documents corrected by other rules", sum(n for rule, n in stated.items() if rule != here)))
    identities = Counter(row["annotation_identity"] or "" for row in rows)
    wrong = sum(n for text, n in identities.items() if not text or identity.updates(json.loads(text), instrument, ("morphology", "ambiguity")))
    return [f"{what}: {n}" for what, n in [*out, ("documents not annotated with this instrument", wrong)] if n]
