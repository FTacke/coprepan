"""CO.PRE.PAN's side of the cross-corpus analysis contract — adapter prototype (CPD-0008).

Turns what this repository's own stages produce — registry rows, document identity, extraction
records — plus an **annotation supplied from outside** into a ``crosscorpus-analysis/v1`` bundle.

What it is not: an export of corpus material (none exists), and not an annotator. COPREPAN has no
NLP stage yet; the sentences and tokens come in as an argument. In the tests they are written by
hand for a synthetic page. The adapter's job is the *mapping*: which internal thing becomes which
contract row, under which id, with which value state — and to refuse what does not fit.

Mapping, in one place:

=====================  ===========================================================================
contract               from
=====================  ===========================================================================
document               one document version (the sampled unit); ``editorial_id`` is the document
unit                   one extraction block; ``surface`` from its role (body → primary)
sentence, token        the supplied annotation; ids hang on the document version (CPD-0003)
production_mode        ``written_edited`` — declared by corpus design, never inferred
char anchors           offsets into the unit's text, checked against the token's form
time anchors           ``not_applicable``
date                   only from a parsed date handed in with its basis; a page value nobody has
                       parsed yet is ``not_available``, a page without one ``unknown``
=====================  ===========================================================================
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from . import analysis_contract as A
from . import extraction, identity, naming, registry, text_normalization, text_types
from . import release_contract as R

# An untyped bundle (crosscorpus-analysis/v1 as before amendment A1): the surface from the block role.
SURFACE_OF_ROLE = {extraction.ROLE_BODY: "primary", extraction.ROLE_TITLE: "title", extraction.ROLE_NON_BODY: "auxiliary"}
# A typed bundle (amendments A1–A6, release §8.1): the surface from CO.PRE.PAN's text type of the
# block (`text_types.units`): title/subtitle -> title, subheading/caption -> secondary, body ->
# primary; a block that is no typed unit is auxiliary. The table is the release contract's.
TYPED_TEXT_TYPES = list(R.TEXT_TYPES)
# The typed projection (CPD-0060). /2: a caption candidate that the BODY selection excluded as ``module_caption`` from a block
# whose kind is not ``caption`` has no unit kind of the caption type in the contract (§8.1.2). It is left out of the typed bundle
# as what it is -- a non-body block, ``auxiliary`` -- with its annotation unused, instead of refusing the whole document. text-types'
# own rule for captions is the same: an optional caption whose attachment is unclear is left out rather than rescued. Every other
# mismatch of kind and type (a BODY block of kind ``caption``) is still refused.
TYPED_PROJECTION = "typed-projection/2"
# CPD-0096. The instrument's rule lemmatiser (spaCy 3.8.15, Spanish) counts the empty string as a candidate where a suffix rule
# deletes the whole word (a lone ``s`` read as a plural ending, ``é`` as a verb ending). For a word no rule reduces, the same
# lemmatiser returns the word itself, lower-cased (``lemmatize_noun``: ``return [word]``); that is what is exported for such a
# token. Nothing else is changed, and the stored annotation keeps the instrument's output.
EMPTY_LEMMA_RULE = "lemma-of-unreduced-form/1"
SCOPE_REASON_NON_BODY = "non_body_block"
VOCABULARIES = {
    "outlet_kind": [value for value in registry.OUTLET_TYPES if value != registry.UNKNOWN],
    "provenance_class": list(naming.PROVENANCE_CLASSES),
    "date_basis": list(extraction.BASES[:-1]),
    "language_basis": ["declared_by_page", "identified"],
    "section_mapped": [],            # no section mapping exists
    "producer_role": [],             # no author-role vocabulary exists
    "scope_reason": [SCOPE_REASON_NON_BODY, "technically_unusable"],
}


class ExportRefused(ValueError):
    """Internal material that cannot be stated in the contract without guessing."""


def _stateful(name: str, value: Any, state: str | None = None) -> dict[str, Any]:
    """A stateful field. COPREPAN's internal ``unknown`` becomes the state, never a value."""
    if state is None:
        state = A.UNKNOWN if value in (None, "", extraction.UNKNOWN) else A.KNOWN
    return {name: value if state == A.KNOWN else None, f"{name}_state": state}


def lemma_of(token: Mapping[str, Any]) -> str:
    """The instrument's lemma; where it is the empty string, the lower-cased form (:data:`EMPTY_LEMMA_RULE`)."""
    return token["lemma"] or token["form"].lower()


def outlet_row(outlet: Mapping[str, Any]) -> dict[str, Any]:
    if outlet["registration_status"] != "registered":
        raise ExportRefused(f"{outlet['outlet_id']} is not registered: a proposed outlet has no id to export under")
    return {"outlet_id": outlet["outlet_id"], "corpus_id": naming.CORPUS_ID, "country_id": outlet["country_id"],
            "display_name": outlet["display_names"][-1]["name"], **_stateful("outlet_kind", outlet["outlet_type"]),
            **_stateful("city", outlet["city"]), **_stateful("region", outlet["region"]), **_stateful("scope", outlet["scope"]),
            **_stateful("outlet_group", outlet["outlet_group"])}


def export_bundle(
    *,
    release: Mapping[str, Any],
    outlets: Sequence[Mapping[str, Any]],
    documents: Sequence[Mapping[str, Any]],
    relations: Sequence[Mapping[str, Any]] = (),
    layers: Mapping[str, Mapping[str, Any]] | None = None,
    typed: bool = False,
) -> dict[str, Any]:
    """Build and seal a bundle; raise unless it conforms.

    ``typed`` (amendments A1–A6, 2026-11-28; release §8.1): the units are the typed units of
    ``text_types.units`` and lie on the surface of their text type; every typed unit is annotated
    within its own unit (a caption without its credit: the unit's text is its ``span``); a block that
    is no typed unit is ``auxiliary`` and is never annotated; the documents carry ``text_type_tokens``
    and the bundle names ``crosscorpus-token-denominator/v2``. Untyped (the default) keeps the
    surfaces from the block role and v1. In both, ``tokens_words`` is the unit's number of **parser**
    word tokens (``token_kind = word``, the rule of the denominator) — never ``text_types.words``,
    which counts letter words and stays an internal measure of this repository.

    Each of ``documents``: ``outlet_id``, ``document_id``, ``document_version_id``, ``record`` (an
    extraction record), ``annotation`` (``{block index: [sentence, …]}``, a sentence being a list
    of tokens with ``form, lemma, upos, xpos, morph, head, deprel, char_start, char_end`` — ``head``
    the index of the head inside the sentence, ``None`` for the root), optional ``publication_date``
    (``{"date": "YYYY-MM-DD", "basis": …, "cohort": "YYYY-Qn"}``) and ``provenance_class``.

    Each of ``relations``: ``relation``, ``document_id``, ``target_document_id`` (internal document
    ids), ``basis``. ``layers``: ``{layer id: {"declaration": …, "rows": […]}}``.
    """
    tables: dict[str, list[dict[str, Any]]] = {name: [] for name in A.TABLES}
    tables["outlets"] = [outlet_row(outlet) for outlet in sorted(outlets, key=lambda o: o["outlet_id"])]
    countries = {row["outlet_id"]: row["country_id"] for row in tables["outlets"]}
    regions = {row["outlet_id"]: (row["region"], row["region_state"]) for row in tables["outlets"]}
    version_of: dict[str, str] = {}

    for document in documents:
        record, version = document["record"], document["document_version_id"]
        if record["outcome"] != extraction.OUTCOME_EXTRACTED:
            raise ExportRefused(f"{version}: a fetch that was not extracted has no text to export")
        if identity.document_version_id(document["document_id"], record["extracted_text_sha256"]) != version:
            raise ExportRefused(f"{version}: the version id does not belong to this extraction")
        if version_of.setdefault(document["document_id"], version) != version:
            raise ExportRefused(f"{document['document_id']}: two versions of one document in one bundle need an explicit relation; not built")
        metadata, annotation = record["metadata"], document.get("annotation", {})
        dated = document.get("publication_date")
        page_date = metadata["publication_date"]["value"] != extraction.UNKNOWN
        date_state = A.KNOWN if dated else (A.NOT_AVAILABLE if page_date else A.UNKNOWN)
        declared = metadata["language"]["value"]
        units, sentences, tokens = [], [], []
        chain: dict[Any, list[dict[str, Any]]] = {}       # neighbours (release §8.1.6)
        on_surface: dict[str, int] = {}                     # sentence order_index: dense per document and surface
        token_index = 0
        typed_units, left_out = typed_projection(version, record) if typed else ({}, {})
        for block in record["blocks"]:
            unit_text, text_type = block["text"], None
            if typed:
                typed_unit = typed_units.get(block["index"])
                text_type = typed_unit["text_type"] if typed_unit else None
                surface = R.TEXT_TYPE_SURFACE[text_type] if text_type else "auxiliary"
                if typed_unit:
                    unit_text = text_types.unit_text(record, typed_unit)
                    if document.get("normalized"):
                        # CPD-0049: the annotation's offsets are into the unit's text after text-normalization/1; the
                        # normalised text is recomputed here from the extraction, never taken on trust
                        unit_text = text_normalization.normalize(unit_text).text
                        supplied = document.get("unit_texts", {}).get(block["index"])
                        if supplied is not None and supplied != unit_text:
                            raise ExportRefused(f"{identity.unit_id(version, block['index'])}: the supplied unit text is not "
                                                f"{text_normalization.VERSION} of the extracted text")
            else:
                surface = SURFACE_OF_ROLE[block["role"]]
            unit_id = identity.unit_id(version, block["index"])
            counted = words = 0
            for sentence in (() if block["index"] in left_out else annotation.get(block["index"], ())):
                if surface == "auxiliary":
                    raise ExportRefused(f"{unit_id}: an auxiliary block is not annotated in this contract version")
                sentence_id = identity.sentence_id(version, len(sentences))
                ids = [identity.token_id(version, token_index + offset) for offset in range(len(sentence))]
                for position, token in enumerate(sentence):
                    if unit_text[token["char_start"]:token["char_end"]] != token["form"]:
                        raise ExportRefused(f"{ids[position]}: the offsets do not point at {token['form']!r} in the unit's text")
                    kind = "punctuation" if token["upos"] == "PUNCT" else "word"
                    words += kind == "word"   # A1: parser word tokens, the denominator's word rule
                    row = {"token_id": ids[position], "sentence_id": sentence_id, "unit_id": unit_id, "document_id": version,
                           "order_index": position, "form": token["form"], "lemma": lemma_of(token), "upos": token["upos"],
                           "morph": dict(sorted(token["morph"].items())), "deprel": token["deprel"], "token_kind": kind,
                           "production_event_types": [], "counted": kind == "word" and surface == "primary",
                           **_stateful("xpos", token.get("xpos")),
                           **_stateful("head_token_id", None if token["head"] is None else ids[token["head"]],
                                       A.NOT_APPLICABLE if token["head"] is None else A.KNOWN),
                           **_stateful("char_start", token["char_start"], A.KNOWN), **_stateful("char_end", token["char_end"], A.KNOWN),
                           **_stateful("start_ms", None, A.NOT_APPLICABLE), **_stateful("end_ms", None, A.NOT_APPLICABLE)}
                    counted += row["counted"]
                    tokens.append(row)
                token_index += len(sentence)
                row = {"sentence_id": sentence_id, "unit_id": unit_id, "document_id": version, "surface": surface,
                       "order_index": on_surface.get(surface, 0),
                       **_stateful("char_start", min(t["char_start"] for t in sentence), A.KNOWN),
                       **_stateful("char_end", max(t["char_end"] for t in sentence), A.KNOWN),
                       **_stateful("start_ms", None, A.NOT_APPLICABLE), **_stateful("end_ms", None, A.NOT_APPLICABLE)}
                on_surface[surface] = row["order_index"] + 1
                # §8.1.6: on primary one chain across units; on title and secondary of a typed bundle
                # the chain never leaves its unit; an untyped bundle keeps one chain per surface
                chain.setdefault((surface, unit_id) if typed and surface in ("title", "secondary") else surface, []).append(row)
                sentences.append(row)
            in_scope = surface != "auxiliary"
            units.append({"unit_id": unit_id, "document_id": version, "unit_kind": block["kind"], "segmentation_nature": "editorial",
                          "surface": surface, "order_index": block["index"], "scope_status": "in_scope" if in_scope else "out_of_scope",
                          "tokens_counted": counted, "tokens_words": words,
                          **_stateful("text_type", text_type, A.KNOWN if text_type else A.NOT_APPLICABLE),
                          **_stateful("parent_unit_id", None, A.NOT_APPLICABLE),
                          **_stateful("production_mode", "written_edited", A.KNOWN),
                          **_stateful("production_mode_share", None, A.NOT_APPLICABLE),
                          **_stateful("producer_id", None, A.NOT_AVAILABLE), **_stateful("producer_role", None, A.NOT_AVAILABLE),
                          **_stateful("scope_reason", None if in_scope else SCOPE_REASON_NON_BODY,
                                      A.NOT_APPLICABLE if in_scope else A.KNOWN)})
        for rows in chain.values():
            for position, row in enumerate(rows):
                row.update(_stateful("previous_sentence_id", rows[position - 1]["sentence_id"] if position else None,
                                     A.KNOWN if position else A.NOT_APPLICABLE))
                last = position + 1 == len(rows)
                row.update(_stateful("next_sentence_id", None if last else rows[position + 1]["sentence_id"],
                                     A.NOT_APPLICABLE if last else A.KNOWN))
        region, region_state = regions[document["outlet_id"]]
        by_type = {}
        if typed:   # A3, release §8.1.5: the words of the in-scope units of each type; `body` is tokens_counted
            by_type = _stateful("text_type_tokens", {name: sum(unit["tokens_words"] for unit in units if unit["text_type"] == name
                                                              and unit["scope_status"] == "in_scope") for name in TYPED_TEXT_TYPES}, A.KNOWN)
        tables["documents"].append({
            **by_type,
            "document_id": version, "corpus_id": naming.CORPUS_ID, "release_id": release["release_id"],
            "outlet_id": document["outlet_id"], "country_id": countries[document["outlet_id"]], "modality": "written",
            "provenance_class": document.get("provenance_class", "native_v3"),
            "tokens_total": len(tokens), "tokens_counted": sum(t["counted"] for t in tokens),
            **_stateful("editorial_id", document["document_id"], A.KNOWN), **_stateful("region", region, region_state),
            **_stateful("production_mode", "written_edited", A.KNOWN),
            **_stateful("date", dated["date"] if dated else None, date_state),
            **_stateful("date_basis", dated["basis"] if dated else None, date_state),
            **_stateful("cohort", dated["cohort"] if dated else None, date_state),
            **_stateful("section_published", metadata["section"]["value"]),
            **_stateful("section_mapped", None, A.NOT_AVAILABLE), **_stateful("programme", None, A.NOT_APPLICABLE),
            **_stateful("language", declared), **_stateful("language_basis", "declared_by_page" if declared != extraction.UNKNOWN else None),
        })
        tables["units"] += units
        tables["sentences"] += sentences
        tables["tokens"] += tokens

    for relation in relations:
        if relation["document_id"] not in version_of:
            raise ExportRefused(f"relation from {relation['document_id']}: not a document of this bundle")
        target = version_of.get(relation["target_document_id"])
        tables["relations"].append({"relation": relation["relation"], "document_id": version_of[relation["document_id"]],
                                    "target_document_id": target or relation["target_document_id"],
                                    "target_in_release": target is not None, "basis": relation["basis"]})

    layers = layers or {}
    anchors: dict[str, Any] = {"char_reference": "code-point offsets, half-open, into the text of the token's unit",
                               "time_reference": "not_applicable"}
    if typed:
        anchors["text_types"] = list(TYPED_TEXT_TYPES)
        anchors["text_type_rule"] = text_types.VERSION
    normalized = {bool(document.get("normalized")) for document in documents}
    if len(normalized) > 1:
        raise ExportRefused(f"a bundle mixes documents with and without {text_normalization.VERSION}: one offset reference per bundle")
    if normalized == {True}:
        if not typed:
            raise ExportRefused(f"{text_normalization.VERSION} is applied to typed units only")
        anchors["char_reference"] = f"code-point offsets, half-open, into the text of the token's unit after {text_normalization.VERSION}"
        anchors["normalization"] = text_normalization.VERSION
    record = {"contract": A.CONTRACT, "corpus_id": naming.CORPUS_ID, "modality": "written",
              "token_denominator": A.TOKEN_DENOMINATOR_V2 if typed else A.TOKEN_DENOMINATOR,
              # a date basis only a parsed publication date has (publication-date/1) is declared by the bundle that uses it
              "vocabularies": {**VOCABULARIES, "date_basis": VOCABULARIES["date_basis"] + sorted(
                  {d["publication_date"]["basis"] for d in documents if d.get("publication_date")} - set(VOCABULARIES["date_basis"]))},
              "anchors": anchors,
              "id_stability": "unit, sentence and token ids hang on the document version and the annotator contract; "
                              "they are stable within a release and not promised across releases",
              "layers": {layer_id: dict(layer["declaration"]) for layer_id, layer in layers.items()},
              **release}
    bundle = A.seal({"release": record, "tables": tables, "layers": {layer_id: list(layer["rows"]) for layer_id, layer in layers.items()},
                     "compatibility": []})
    A.require_valid(bundle)
    return bundle


def _module_caption_of_other_kind(unit: Mapping[str, Any], block: Mapping[str, Any]) -> bool:
    return (unit["text_type"] == "caption" and block["kind"] != "caption" and block["role"] == extraction.ROLE_NON_BODY
            and (block.get("selection") or {}).get("reason") == "module_caption")


def typed_projection(version: str, record: Mapping[str, Any]) -> tuple[dict[int, Mapping[str, Any]], dict[int, str]]:
    """The typed units of a record by block index (``text_types.units``), each fitting the release contract's table (§8.1.2): a
    unit's text type is the one its block kind gives -- and the blocks left out of the typed bundle with their reason
    (:data:`TYPED_PROJECTION`). A module caption of another block kind is left out (a non-body block, ``auxiliary``). Any other
    unit whose block kind gives another type -- a BODY block of kind ``caption`` -- is refused: which unit kind it has is not
    decided, and the contract does not let a kind carry a type that is not its own.
    """
    by_index = {b["index"]: b for b in record["blocks"]}
    out, left_out = {}, {}
    for unit in text_types.units(record)["units"]:
        if R.TEXT_TYPE_OF_KIND.get(unit["kind"]) != unit["text_type"]:
            if _module_caption_of_other_kind(unit, by_index[unit["block_index"]]):
                left_out[unit["block_index"]] = "module_caption_of_another_kind"
                continue
            raise ExportRefused(f"{identity.unit_id(version, unit['block_index'])}: a {unit['kind']!r} block typed "
                                f"{unit['text_type']!r} has no unit kind of that type in crosscorpus-release/v1 §8.1.2")
        out[unit["block_index"]] = unit
    for block in record["blocks"]:
        if block["index"] not in out and block["role"] != extraction.ROLE_NON_BODY:
            raise ExportRefused(f"{identity.unit_id(version, block['index'])}: a {block['role']} block that is no typed unit "
                                "would be auxiliary without a stated reason")
    return out, left_out


def _typed_units(version: str, record: Mapping[str, Any]) -> dict[int, Mapping[str, Any]]:
    return typed_projection(version, record)[0]


def typed_refusal(version: str, record: Mapping[str, Any]) -> str | None:
    """Why a typed bundle cannot take this record (:func:`typed_projection` refuses it), or ``None``. For a caller that leaves
    such a document out of a bundle, with the reason counted, instead of failing the whole bundle."""
    try:
        typed_projection(version, record)
    except ExportRefused as error:
        return str(error)
    return None


def with_compatibility(bundle: Mapping[str, Any], rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The same bundle with a compatibility view attached, resealed and revalidated."""
    out = A.seal({**bundle, "compatibility": list(rows)})
    A.require_valid(out)
    return out
