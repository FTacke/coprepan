"""CO.PRE.PAN's corpus extension (contract section 11) and its producer adapter on the native layer objects.

The adapter reads what the scientific path has written -- the processing ledger, the identity register, the write-once layer objects
(NLP annotation, editorial metadata) and the sealed packs (RAW_PRESERVED), from which the extraction is replayed deterministically and
checked against the digest the ledger row names -- and turns each document into CSD rows:

* the rows of the existing analysis export are made by the SAME functions (``scientific_processing.export_candidates`` selects,
  ``analysis_export.export_bundle`` makes the rows), one document at a time: equivalence by construction, checked against the
  export of 2026-12-10;
* what the export drops is kept in stand-off layers: the extracted blocks with their raw text, the normalised unit texts, the
  NER sub-layer, the extraction and NLP records, CORE, the publication-date decision, editorial metadata (ACCEPTED_WITH_LIMITATION
  since CPD-0063; PROVISIONAL before), the processing provenance;
* corpus-state tables (proposed kind ``corpus_scoped``): every ledger row (``decisions``), why an annotated fetch is not a member
  (``exclusions``), the outlet registry rows (``outlets``);
* ``relations``: ``text-reuse/2`` among the members of a state, incremental (see :class:`ReuseState`), one part per subject
  document.

Nothing is computed by a model; nothing in the workspace is written.

Document = ``document_version_id`` (contract section 2). The press ``document_id`` (the work) is ``editorial_id``.
Cluster = ``country_id`` + ``publication_month`` (``undated`` its own value). Layer statuses are the admission statuses of this
spec, taken from the repository's records and, for metadata and reuse, from the operator decision CPD-0063: see ``LAYER_NOTES``.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from .identity import canonical, sha256_bytes

SPEC_NAME = "coprepan-press-csd/1-dev"

_STATE = "str"
# the version of the extraction and block layers is that of each document: the extractor its ledger row names (the provenance column
# ``extractor``, which also lies in a layer no release can leave out). A state frozen with the former constant continues by the
# declared restatement of ``restate.restate_versions``: the same value per document, so every part keeps its id.
EXTRACTOR_VERSION = {"meta": "extractor"}
DOC_BASE = ["cohort", "cohort_state", "corpus_id", "country_id", "date", "date_basis", "date_basis_state", "date_state", "editorial_id",
            "editorial_id_state", "language", "language_basis", "language_basis_state", "language_state", "modality", "outlet_id",
            "production_mode", "production_mode_state", "programme", "programme_state", "provenance_class", "region", "region_state",
            "section_mapped", "section_mapped_state", "section_published", "section_published_state", "text_type_tokens",
            "text_type_tokens_state", "tokens_counted", "tokens_total"]
UNIT_BASE = ["unit_id", "order_index", "parent_unit_id", "parent_unit_id_state", "producer_id", "producer_id_state", "producer_role",
             "producer_role_state", "production_mode", "production_mode_share", "production_mode_share_state", "production_mode_state",
             "scope_reason", "scope_reason_state", "scope_status", "segmentation_nature", "surface", "text_type", "text_type_state",
             "tokens_counted", "tokens_words", "unit_kind"]
SENT_BASE = ["sentence_id", "char_end", "char_end_state", "char_start", "char_start_state", "end_ms", "end_ms_state", "next_sentence_id",
             "next_sentence_id_state", "order_index", "previous_sentence_id", "previous_sentence_id_state", "start_ms", "start_ms_state",
             "surface", "unit_id"]
TOKEN_BASE = ["token_id", "char_end", "char_end_state", "char_start", "char_start_state", "counted", "deprel", "end_ms", "end_ms_state",
              "form", "head_token_id", "head_token_id_state", "lemma", "morph", "order_index", "production_event_types", "sentence_id",
              "start_ms", "start_ms_state", "token_kind", "unit_id", "upos", "xpos", "xpos_state"]
PROVENANCE = ["fetch_id", "run_id", "scope_version", "mode", "processed_at", "fetch_started_at", "extractor", "extraction_payload_sha256",
              "nlp_fingerprint", "nlp_reused", "metadata_fingerprint", "body_canonical_sha256", "ledger_row_sha256", "pack_id",
              "request_url", "final_url", "body_sha256"]
CORE = ["core_ruleset", "core_decision", "core_reasons", "core_unsure"]
PUBDATE = ["pd_rule", "pd_verdict", "pd_reason", "pd_date", "pd_basis", "pd_precision", "pd_time_zone", "pd_quarter_in_force",
           "pd_deciding", "pd_url_path_date", "pd_statements", "publication_month"]
METADATA_LAYERS = {"agency-credit/3": "m_agency_credit", "ai-disclosure/1": "m_ai_disclosure", "editorial-scope/1": "m_editorial_scope",
                   "genre-declared/1": "m_genre_declared", "genre-placement/1": "m_genre_placement", "section-iptc/1": "m_section_iptc"}
METADATA = ["m_version", "m_section_map_sha256", "m_layers", "m_publisher"] + [c for v in METADATA_LAYERS.values() for c in (v, v + "_state")]
EXTRACTION = ["x_extractor", "x_schema", "x_outcome", "x_reason", "x_extracted_text_sha256", "x_body_text_sha256", "x_decoding", "x_input",
              "x_metadata"]
NLP = ["nlp_version", "nlp_schema", "nlp_instrument_sha256", "nlp_instrument", "nlp_tokens", "nlp_sentences",
       "nlp_parser_words_by_text_type", "nlp_excluded_captions", "nlp_credits", "nlp_extraction"]
BLOCK = ["unit_id", "block_role", "block_text", "block_extra"]
UNIT_TEXT = ["unit_id", "nt_text", "nt_source_sha256", "nt_text_sha256", "nt_normalization", "nt_span", "nt_order", "nt_parser_words",
             "nt_kind"]
NER = ["token_id", "ent_type", "ent_iob"]
REUSE = ["relation", "rule", "target_document_id", "target_in_state", "text_match", "basis", "containment", "shingles", "shared_shingles",
         "words", "differing_words", "outlets", "outlet_of"]
DECISION = ["ledger_line", "fetch_id", "outlet_id", "state", "scope_version", "mode", "processed_at", "fetch_started_at", "work_document_id",
            "extraction_payload_sha256", "body_canonical_sha256", "core", "publication_date", "metadata", "nlp", "hold", "error", "attempt",
            "failures", "delivery", "extra"]
EXCLUSION = ["fetch_id", "reason", "document_version_id", "detail"]
OUTLET = ["city", "city_state", "corpus_id", "country_id", "display_name", "outlet_group", "outlet_group_state", "outlet_kind",
          "outlet_kind_state", "region", "region_state", "scope", "scope_state"]

LAYER_NOTES = {
    "PRODUCTION": "nothing: CO.PRE.PAN has no production stack (docs/STATUS.md section 4)",
    "ACCEPTED_WITH_LIMITATION": "instruments of the ACTIVE scope scientific-processing/3 (CPD-0060) and its adopted rules (content-quality/5, "
                                "operator 2026-12-09; quarter-scope/1); the NLP layer with the open reproducibility deficit S8; "
                                "since CPD-0063 (operator, 2026-12-17) also editorial-metadata/3 and text-reuse/2, with their "
                                "limitations (metadata: section labels and agency credit not usable, CPD-0060; reuse: CANDIDATE "
                                "instrument, CPD-0040, precision qualified for near_identical/contained only)",
    "PROVISIONAL": "nothing since CPD-0063 (before: editorial-metadata/3 and text-reuse/2)",
}
# The status of a layer here is its CSD admission status (contract section 3.3/3.5: ``binds.status``, what a release may bind),
# decided for the dataset. It is decoupled from the label the processing ledger writes into a row's ``metadata`` entry
# (``scientific_processing``: ``"status": "PROVISIONAL"``, the enrichment's state at processing time): the ledger is
# write-once evidence and keeps its label; the admission status is changed only by a decision and a declared restatement
# (``restate.restate_status``), never by reading the ledger.


def _layer(version, status, **kw):
    return {"version": version, "status": status, **kw}


def spec_json() -> dict[str, Any]:
    awl = "ACCEPTED_WITH_LIMITATION"
    projection = {"constant": "crosscorpus-analysis/v1+typed-projection/2"}
    nlp_pins = ["nlp_fingerprint", "extraction_payload_sha256"]
    return {
        "corpus": "coprepan", "name": SPEC_NAME,
        "tables": [
            {"name": "documents", "kind": "release_wide", "base": "document", "doc_column": "document_id",
             "layers": {"document": DOC_BASE, "provenance": PROVENANCE, "core": CORE, "publication_date": PUBDATE, "metadata": METADATA,
                        "extraction": EXTRACTION, "nlp": NLP}},
            {"name": "units", "kind": "per_document", "base": "unit", "doc_column": "document_id", "anchor": ["unit_id"],
             "layers": {"unit": UNIT_BASE, "block": BLOCK[1:], "unit_text": UNIT_TEXT[1:]}},
            {"name": "sentences", "kind": "per_document", "base": "sentence", "doc_column": "document_id", "anchor": ["sentence_id"],
             "layers": {"sentence": SENT_BASE}},
            {"name": "tokens", "kind": "per_document", "base": "token", "doc_column": "document_id", "anchor": ["token_id"],
             "layers": {"token": TOKEN_BASE, "ner": NER[1:]}},
            {"name": "relations", "kind": "release_wide", "base": "reuse", "doc_column": "document_id", "layers": {"reuse": REUSE}},
            {"name": "decisions", "kind": "corpus_scoped", "base": "decision", "doc_column": "run_id", "group_column": "run_id",
             "layers": {"decision": DECISION}},
            {"name": "exclusions", "kind": "corpus_scoped", "base": "exclusion", "doc_column": "run_id", "group_column": "run_id",
             "layers": {"exclusion": EXCLUSION}},
            {"name": "outlets", "kind": "corpus_scoped", "base": "outlet", "doc_column": "outlet_id", "group_column": "outlet_id",
             "layers": {"outlet": OUTLET}},
        ],
        "layers": {
            "document": _layer(projection, awl),
            "provenance": _layer({"meta": "scope_version"}, awl),
            "core": _layer({"meta": "core_ruleset"}, awl),
            "publication_date": _layer({"meta": "pd_rule"}, awl),
            "metadata": _layer({"meta": "m_version"}, awl, pins=["metadata_fingerprint"]),             # CPD-0063
            "extraction": _layer(dict(EXTRACTOR_VERSION), awl, pins=["extraction_payload_sha256"]),
            "nlp": _layer({"meta": "nlp_version"}, awl, pins=["nlp_fingerprint"]),
            "unit": _layer(projection, awl, pins=nlp_pins),
            "block": _layer(dict(EXTRACTOR_VERSION), awl, pins=["extraction_payload_sha256"]),
            "unit_text": _layer({"constant": "text-types/2+text-normalization/1"}, awl, pins=nlp_pins),
            "sentence": _layer(projection, awl, pins=nlp_pins),
            "token": _layer(projection, awl, pins=nlp_pins),
            "ner": _layer({"constant": "coprepan-nlp/1:ner"}, awl, pins=nlp_pins),
            "reuse": _layer({"constant": "text-reuse/2"}, awl, scope="release", inputs=["block"]),      # CPD-0063
            "decision": _layer({"constant": "scientific-processing-ledger/1"}, awl),
            "exclusion": _layer({"constant": "coprepan-csd-exclusions/1"}, awl, scope="release"),
            "outlet": _layer({"constant": "outlet-registry-row/1"}, awl, scope="release"),
        },
        "documents_table": "documents", "cluster": ["country_id", "publication_month"], "cluster_null": "undated",
        "size": "tokens_total", "rows_per_segment": 4_000_000,
        "compact_tables": ["relations", "decisions", "exclusions", "outlets"],
        "meta": ["scope_version", "core_ruleset", "pd_rule", "m_version", "nlp_version", EXTRACTOR_VERSION["meta"]],
        "references": [dict(r) for r in REFERENCES],      # text 4.0, section 15.4(a): declared before any withdrawal, in this order
    }


def types_json(layers: Iterable[str] = ()) -> dict[str, dict[str, str]]:
    s, i, b, j, f, ls = "str", "int", "bool", "json", "float", "list_str"
    doc = {c: s for c in DOC_BASE}
    doc.update({"text_type_tokens": j, "tokens_counted": i, "tokens_total": i})
    doc.update({c: s for c in PROVENANCE})
    doc["nlp_reused"] = b
    doc.update({"core_ruleset": s, "core_decision": s, "core_reasons": j, "core_unsure": j})
    doc.update({c: s for c in PUBDATE})
    doc.update({"pd_url_path_date": j, "pd_statements": j})
    doc.update({c: (s if c.endswith("_state") or c in ("m_version", "m_section_map_sha256") else j) for c in METADATA})
    doc.update({c: (s if c in ("x_extractor", "x_schema", "x_outcome", "x_extracted_text_sha256", "x_body_text_sha256") else j) for c in EXTRACTION})
    doc.update({"nlp_version": s, "nlp_schema": s, "nlp_instrument_sha256": s, "nlp_instrument": j, "nlp_tokens": i, "nlp_sentences": i,
                "nlp_parser_words_by_text_type": j, "nlp_excluded_captions": j, "nlp_credits": j, "nlp_extraction": j})
    units = {c: s for c in UNIT_BASE}
    units.update({"order_index": i, "production_mode_share": f, "tokens_counted": i, "tokens_words": i})
    units.update({"block_role": s, "block_text": s, "block_extra": j})
    units.update({"nt_text": s, "nt_source_sha256": s, "nt_text_sha256": s, "nt_normalization": j, "nt_span": j, "nt_order": i,
                  "nt_parser_words": i, "nt_kind": s})
    sents = {c: s for c in SENT_BASE}
    sents.update({"char_end": i, "char_start": i, "end_ms": i, "order_index": i, "start_ms": i})
    toks = {c: s for c in TOKEN_BASE}
    toks.update({"char_end": i, "char_start": i, "end_ms": i, "start_ms": i, "order_index": i, "counted": b, "morph": j,
                 "production_event_types": ls, "ent_type": s, "ent_iob": s})
    rel = {"relation": s, "rule": s, "target_document_id": s, "target_in_state": b, "text_match": s, "basis": s, "containment": j,
           "shingles": j, "shared_shingles": i, "words": j, "differing_words": j, "outlets": ls, "outlet_of": ls}
    dec = {c: j for c in DECISION}
    dec.update({"ledger_line": i, "fetch_id": s, "outlet_id": s, "state": s, "scope_version": s, "mode": s, "processed_at": s,
                "fetch_started_at": s, "work_document_id": s, "extraction_payload_sha256": s, "body_canonical_sha256": s, "error": s,
                "attempt": i})
    exc = {"fetch_id": s, "reason": s, "document_version_id": s, "detail": j}
    out = {c: s for c in OUTLET}
    registry = {"documents": doc, "units": units, "sentences": sents, "tokens": toks, "relations": rel, "decisions": dec,
                "exclusions": exc, "outlets": out}
    if layers:
        from .. import linguistic_layers as LL

        for layer in LL.ordered(layers):
            for table, columns in layer.types().items():                      # a stand-off layer adds columns to a press table
                registry.setdefault(table, {}).update(columns)
    return registry


def load_spec(layers: Iterable[str] = ()):
    """The press specification; ``layers``: the stand-off linguistic layers a state carries (``linguistic_layers``, none by default).
    Without one it is :func:`spec_json`, unchanged."""
    from . import spec as S

    raw = spec_json()
    if layers:
        from .. import linguistic_layers as LL

        for layer in LL.ordered(layers):
            tables, standoff, specs = layer.spec()
            for table in raw["tables"]:
                table["layers"].update(standoff.get(table["name"], {}))
            raw["tables"] += tables
            raw["layers"].update(specs)
    return S.load(raw)


# --- one document ------------------------------------------------------------------------------------------------------------------

@dataclass
class PressDocument:
    document_id: str                 # the document version
    work_id: str
    fetch_id: str
    fetched_at: str
    published: str
    outlet_id: str
    cluster: str
    tables: dict[str, dict[str, list[dict[str, Any]]]]
    body_text: str
    body_canonical_sha256: str


def _drop(row: Mapping[str, Any], *names: str) -> dict[str, Any]:
    return {k: v for k, v in row.items() if k not in names}


def nlp_left_out(annotation: Mapping[str, Any], left_out: Mapping[int, Any]) -> dict[str, int]:
    """The annotation of the typed units the CSD projection leaves out (``analysis_export.typed_projection``: a module caption of
    another block kind, ``left_out`` by block index). They are annotated by the NLP layer and kept in ``unit_text`` (normalised text,
    ``nt_parser_words``), but exported as ``auxiliary`` units: no sentence, no token row, no ``tokens_words``.

    The documents columns ``nlp_tokens``, ``nlp_sentences`` and ``nlp_parser_words_by_text_type`` are totals of the ANNOTATION
    artifact (every annotated unit), not row counts of ``tokens`` / ``sentences`` / ``units``. For every document::

        nlp_tokens    = rows of tokens    + tokens    of the left-out units
        nlp_sentences = rows of sentences + sentences of the left-out units
        nlp_parser_words_by_text_type[t] = words of the typed units of type t  +  words of the left-out units of type t

    ``tokens_total``, ``tokens_counted`` and ``text_type_tokens`` count the projected rows only and are not affected."""
    units = [u for u in annotation.get("units", ()) if u["block_index"] in left_out]
    return {"units": len(units), "sentences": sum(len(u["sentences"]) for u in units),
            "tokens": sum(len(s) for u in units for s in u["sentences"]), "words": sum(int(u["parser_words"]) for u in units)}


def nlp_accounting_problems(annotation: Mapping[str, Any], left_out: Mapping[int, Any], token_rows: int, sentence_rows: int) -> list[str]:
    """Where the accounting identity of :func:`nlp_left_out` fails for one document (empty: it holds). An annotation without the
    totals (an older artifact) is not judged."""
    if annotation.get("tokens") is None or annotation.get("sentences") is None:
        return []
    left = nlp_left_out(annotation, left_out)
    out = []
    if annotation["tokens"] != token_rows + left["tokens"]:
        out.append(f"nlp_tokens {annotation['tokens']} != token rows {token_rows} + left-out {left['tokens']}")
    if annotation["sentences"] != sentence_rows + left["sentences"]:
        out.append(f"nlp_sentences {annotation['sentences']} != sentence rows {sentence_rows} + left-out {left['sentences']}")
    return out


# The same identity on a state that is already sealed (documents x units x tokens, nothing recomputed; the left-out units are the
# annotated units of ``unit_text`` whose unit is ``auxiliary``). The tokens and sentences of those units are not stored, so the
# check is exact on words and a lower bound on tokens and sentences; the build-time check above is exact on all three.
NLP_ACCOUNTING_SQL = """
with w as (select document_id, count(*) filter (where token_kind = 'word') words, count(*) tokens from tokens group by 1),
     s as (select document_id, count(*) sentences from sentences group by 1),
     l as (select document_id, count(*) units, sum(nt_parser_words) words
           from units where surface = 'auxiliary' and nt_parser_words is not null group by 1)
select d.document_id, d.nlp_tokens - coalesce(w.tokens, 0) as extra_tokens, d.nlp_sentences - coalesce(s.sentences, 0) as extra_sentences,
       coalesce(l.units, 0) as left_out_units, coalesce(l.words, 0) as left_out_words,
       (cast(json_extract(d.nlp_parser_words_by_text_type, '$.body') as bigint) + cast(json_extract(d.nlp_parser_words_by_text_type, '$.caption') as bigint)
        + cast(json_extract(d.nlp_parser_words_by_text_type, '$.subheading') as bigint) + cast(json_extract(d.nlp_parser_words_by_text_type, '$.subtitle') as bigint)
        + cast(json_extract(d.nlp_parser_words_by_text_type, '$.title') as bigint)) - coalesce(w.words, 0) as extra_words
from documents d left join w using (document_id) left join s using (document_id) left join l using (document_id)
where extra_words <> coalesce(l.words, 0) or (extra_tokens = 0) <> (coalesce(l.units, 0) = 0)
   or (extra_sentences = 0) <> (coalesce(l.units, 0) = 0) or extra_tokens < coalesce(l.words, 0)
"""


def document_input(found: Mapping[str, Any], outlet: Mapping[str, Any]) -> PressDocument:
    """One candidate of ``export_candidates`` -> its CSD rows. The analysis rows come from ``export_bundle`` itself."""
    from .. import analysis_export, extraction as E, identity, nlp_annotation as NLPM, text_reuse
    from ..analysis_contract import ContractViolation

    cand, row, record, stored = found["candidate"], found["row"], found["record"], found["stored"]
    extracted, annotation = found["extracted"], found["annotation"]
    rec = extracted.record
    dvid = cand["document_version_id"]
    morph = sorted({m for unit in annotation["units"] for sentence in unit["sentences"] for token in sentence for m in token["morph"]})
    # the release record of the row source is the export's (scientific_processing.export); it does not enter any row kept here
    contract = {"annotator_id": NLPM.ANNOTATOR_VERSION,
                "pins": {"spacy": NLPM.SPACY_VERSION, "model": NLPM.PARSER_MODEL, "model_version": NLPM.PARSER_MODEL_VERSION},
                "chain_version": f"{NLPM.VERSION}:csd-row-source", "sentence_boundary_policy": NLPM.SENTENCE_BOUNDARY_POLICY,
                "morph_features": morph, "masked_event_types": []}
    bundle = analysis_export.export_bundle(release={"release_id": "coprepan-csd-row-source", "release_kind": "fixture", "fixture": True,
                                                    "created_at": "1970-01-01T00:00:00.000000Z", "annotator_contract": contract,
                                                    "selection_policy": {"state": "not_available", "id": None, "sha256": None},
                                                    "coverage_reference": {"state": "not_available", "id": None, "sha256": None}},
                                           outlets=[outlet], documents=[{k: v for k, v in cand.items() if k != "fetched_at"}], typed=True)
    t = bundle["tables"]
    (doc_row,) = t["documents"]
    stated = row["publication_date"]
    published = stated.get("date")
    meta = row.get("metadata") or {}
    enrichment = found.get("enrichment") or {}
    sub = enrichment.get("layers") or {}
    metadata = {"m_version": meta.get("version"), "m_section_map_sha256": meta.get("section_map_sha256"), "m_layers": sub or None,
                "m_publisher": enrichment.get("publisher")}
    for layer_id, col in METADATA_LAYERS.items():
        metadata[col] = (sub.get(layer_id) or {}).get("value")
        metadata[col + "_state"] = (sub.get(layer_id) or {}).get("value_state")
    nlp = row.get("nlp") or {}
    core = row.get("core") or {}
    ann = annotation
    documents = {
        "document": [_drop(doc_row, "document_id", "release_id")],
        "provenance": [{"fetch_id": row["fetch_id"], "run_id": row.get("run_id"), "scope_version": row.get("scope_version"),
                        "mode": row.get("mode"), "processed_at": row.get("processed_at"), "fetch_started_at": record["fetch_started_at"],
                        "extractor": row.get("extractor"), "extraction_payload_sha256": row["extraction_payload_sha256"],
                        "nlp_fingerprint": nlp.get("fingerprint"), "nlp_reused": nlp.get("reused"),
                        "metadata_fingerprint": meta.get("fingerprint"), "body_canonical_sha256": row.get("body_canonical_sha256"),
                        "ledger_row_sha256": sha256_bytes(canonical(row).encode("utf-8")), "pack_id": record.get("_pack_id"),
                        "request_url": record["request"]["requested_url"], "final_url": (stored.get("response") or {}).get("final_url"),
                        "body_sha256": stored.get("body_sha256")}],
        "core": [{"core_ruleset": core.get("ruleset"), "core_decision": core.get("decision"), "core_reasons": core.get("reasons"),
                  "core_unsure": core.get("unsure")}],
        "publication_date": [{"pd_rule": stated.get("rule"), "pd_verdict": stated.get("verdict"), "pd_reason": stated.get("reason"),
                              "pd_date": stated.get("date"), "pd_basis": stated.get("basis"), "pd_precision": stated.get("precision"),
                              "pd_time_zone": stated.get("time_zone"), "pd_quarter_in_force": stated.get("quarter_in_force"),
                              "pd_deciding": stated.get("deciding"), "pd_url_path_date": stated.get("url_path_date"),
                              "pd_statements": stated.get("statements"), "publication_month": published[:7] if published else None}],
        "metadata": [metadata],
        "extraction": [{"x_extractor": f"{rec['extractor']['name']}/{rec['extractor']['version']}", "x_schema": rec["schema"],
                        "x_outcome": rec["outcome"], "x_reason": rec.get("reason"), "x_extracted_text_sha256": rec["extracted_text_sha256"],
                        "x_body_text_sha256": rec["body_text_sha256"], "x_decoding": rec.get("decoding"), "x_input": rec.get("input"),
                        "x_metadata": rec.get("metadata")}],
        "nlp": [{"nlp_version": ann.get("version"), "nlp_schema": ann.get("schema"),
                 "nlp_instrument_sha256": sha256_bytes(canonical(ann.get("instrument")).encode("utf-8")),
                 "nlp_instrument": ann.get("instrument"), "nlp_tokens": ann.get("tokens"), "nlp_sentences": ann.get("sentences"),
                 "nlp_parser_words_by_text_type": ann.get("parser_words_by_text_type"),
                 "nlp_excluded_captions": ann.get("excluded_captions"), "nlp_credits": ann.get("credits"),
                 "nlp_extraction": ann.get("extraction")}],
    }
    units = {"unit": [_drop(r, "document_id") for r in t["units"]]}
    by_index = {b["index"]: b for b in rec["blocks"]}
    units["block"] = [{"unit_id": identity.unit_id(dvid, b["index"]), "block_role": b["role"], "block_text": b["text"],
                       "block_extra": _drop(b, "index", "kind", "role", "text") or None} for b in rec["blocks"]]
    _typed, left_out = analysis_export.typed_projection(dvid, rec)
    units["unit_text"] = [{"unit_id": identity.unit_id(dvid, u["block_index"]), "nt_text": u["text"], "nt_source_sha256": u.get("source_sha256"),
                           "nt_text_sha256": (u.get("normalization") or {}).get("text_sha256"), "nt_normalization": u.get("normalization"),
                           "nt_span": u.get("span"), "nt_order": u.get("order"), "nt_parser_words": u.get("parser_words"),
                           "nt_kind": u.get("kind")} for u in ann["units"]]
    # NER: the same traversal as export_bundle -- blocks in order, a left-out unit's annotation unused, token ids numbered across
    sentences_by_block = {u["block_index"]: u["sentences"] for u in ann["units"]}
    ner, index = [], 0
    for b in rec["blocks"]:
        for sentence in (() if b["index"] in left_out else sentences_by_block.get(b["index"], ())):
            for tok in sentence:
                ner.append({"token_id": identity.token_id(dvid, index), "ent_type": tok.get("ent_type"), "ent_iob": tok.get("ent_iob"),
                            "_form": tok["form"]})
                index += 1
    tokens = [_drop(r, "document_id") for r in t["tokens"]]
    if len(ner) != len(tokens) or any(n["_form"] != r["form"] or n["token_id"] != r["token_id"] for n, r in zip(ner, tokens)):
        raise ValueError(f"{dvid}: the NER sub-layer does not align with the exported tokens")
    # the NLP totals of the documents row are those of the annotation artifact: they exceed the rows of tokens / sentences by exactly
    # the annotated units the projection leaves out (nlp_left_out); anything else is an error of the projection, not a different count
    accounting = nlp_accounting_problems(ann, left_out, len(tokens), len(t["sentences"]))
    if accounting:
        # a ContractViolation: this one document is refused with its reason (press_incremental, press_build), the cycle goes on
        raise ContractViolation([f"{dvid}: the NLP totals do not follow the projection: " + "; ".join(accounting)])
    tables = {"documents": documents, "units": units, "sentences": {"sentence": [_drop(r, "document_id") for r in t["sentences"]]},
              "tokens": {"token": tokens, "ner": [_drop(n, "_form") for n in ner]}}
    body = E.body_text(rec["blocks"])
    canon = text_reuse.canonical_sha256(body)
    if row.get("body_canonical_sha256") and row["body_canonical_sha256"] != canon:
        raise ValueError(f"{dvid}: the canonical BODY digest differs from the ledger row's")
    cluster = f"{doc_row['country_id']}|{published[:7] if published else 'undated'}"
    return PressDocument(dvid, cand["document_id"], row["fetch_id"], record["fetch_started_at"], published or "", cand["outlet_id"],
                         cluster, tables, body, canon)


# --- corpus-state tables -----------------------------------------------------------------------------------------------------------

def decision_groups(ledger_lines: Iterable[tuple[int, Mapping[str, Any]]]) -> dict[str, list[dict[str, Any]]]:
    """Every ledger row, grouped by acquisition run (order: ledger line)."""
    known = set(DECISION) | {"run_id", "document_id", "schema", "nlp", "metadata"}
    out: dict[str, list[dict[str, Any]]] = {}
    for line, r in ledger_lines:
        extra = {k: v for k, v in r.items() if k not in known}
        out.setdefault(r.get("run_id") or "unknown", []).append({
            "ledger_line": line, "fetch_id": r.get("fetch_id"), "outlet_id": r.get("outlet_id"), "state": r.get("state"),
            "scope_version": r.get("scope_version"), "mode": r.get("mode"), "processed_at": r.get("processed_at"),
            "fetch_started_at": r.get("fetch_started_at"), "work_document_id": r.get("document_id"),
            "extraction_payload_sha256": r.get("extraction_payload_sha256"), "body_canonical_sha256": r.get("body_canonical_sha256"),
            "core": r.get("core"), "publication_date": r.get("publication_date"), "metadata": r.get("metadata"), "nlp": r.get("nlp"),
            "hold": r.get("hold"), "error": r.get("error"), "attempt": r.get("attempt"), "failures": r.get("failures"),
            "delivery": r.get("delivery"), "extra": extra or None})
    return out


def exclusion_groups(left_ids: Mapping[str, list[str]], run_of: Mapping[str, str], superseded: Mapping[str, tuple[str, str]],
                     refused: Mapping[str, str] | None = None) -> dict[str, list[dict[str, Any]]]:
    """Why a fetch of the ledger is not a member of the state: its last state, a hold since processing, a unit kind the typed
    projection refuses, rows the analysis contract refuses (``refused``: fetch id -> its finding), or a newer version of the same
    work."""
    out: dict[str, list[dict[str, Any]]] = {}
    for reason, ids in sorted(left_ids.items()):
        for fetch_id in ids:
            detail = (refused or {}).get(fetch_id)
            out.setdefault(run_of.get(fetch_id, "unknown"), []).append({"fetch_id": fetch_id, "reason": reason, "document_version_id": None,
                                                                         "detail": {"finding": detail} if detail else None})
    for fetch_id, (dvid, newer) in sorted(superseded.items()):
        out.setdefault(run_of.get(fetch_id, "unknown"), []).append({"fetch_id": fetch_id, "reason": "superseded_by_newer_version",
                                                                     "document_version_id": dvid, "detail": {"newer": newer}})
    for rows in out.values():
        rows.sort(key=lambda r: (r["fetch_id"], r["reason"]))
    return out


# --- text-reuse/2, incrementally -------------------------------------------------------------------------------------------------

@dataclass
class _Indexed:
    outlet_id: str
    order: tuple[str, str, str]
    shingles: frozenset
    sketch: tuple
    canonical_sha256: str
    word_counts: Counter


@dataclass
class ReuseState:
    """``text-reuse/2`` relations, kept incrementally. A pair's existence and measured values do not depend on the order in which
    documents arrive (shared sketch values, both containments, the canonical digests are symmetric); only the direction does
    (publication date, fetch time, id). So a new document is compared with the indexed ones once, its pairs are stored, and every
    state orients its pairs among its members. :func:`coprepan.text_reuse.relations` over the same members is the reference; the
    qualification compares the two."""
    docs: dict[str, _Indexed] = field(default_factory=dict)
    postings: dict[int, list[str]] = field(default_factory=dict)
    pairs: dict[tuple[str, str], int] = field(default_factory=dict)        # (a, b) sorted -> shared shingles

    def add(self, document_id: str, *, outlet_id: str, body_text: str, published: str | None, fetched_at: str) -> int:
        from .. import text_reuse as TR

        if document_id in self.docs:
            return 0
        tokens = TR.words(body_text)
        if len(tokens) < TR.MIN_WORDS:
            return 0
        grams = TR.shingles(tokens)
        new = _Indexed(outlet_id, (published or "9999", fetched_at, document_id), frozenset(grams), tuple(sorted(grams)[:TR.SKETCH]),
                       TR.canonical_sha256(body_text), Counter(tokens))
        shared = Counter(o for v in new.sketch for o in self.postings.get(v, ()))
        found = 0
        for other_id, count in shared.items():
            if count < TR.MIN_SHARED_SKETCH:
                continue
            other = self.docs[other_id]
            common = len(new.shingles & other.shingles)
            a_in_b, b_in_a = common / len(new.shingles), common / len(other.shingles)
            if min(len(new.shingles), len(other.shingles)) and max(a_in_b, b_in_a) >= TR.MIN_CONTAINMENT \
                    and (a_in_b if len(new.shingles) <= len(other.shingles) else b_in_a) >= TR.MIN_CONTAINMENT:
                self.pairs[tuple(sorted((document_id, other_id)))] = common
                found += 1
        self.docs[document_id] = new
        for v in new.sketch:
            self.postings.setdefault(v, []).append(document_id)
        return found

    def relations(self, members: Iterable[str]) -> list[dict[str, Any]]:
        """The relations among ``members``, as ``text_reuse.ReuseIndex`` (version /2) would state them."""
        from .. import text_reuse as TR

        members = set(members)
        out = []
        for (a, b), common in self.pairs.items():
            if a not in members or b not in members:
                continue
            da, db = self.docs[a], self.docs[b]
            later, earlier = (da, db) if da.order > db.order else (db, da)
            kind = TR.SYNDICATED if da.outlet_id != db.outlet_id else TR.DUPLICATE
            out.append(TR.ReuseIndex._relation_2(kind, _as_doc(later), _as_doc(earlier), common))
        out.sort(key=lambda r: (r["document_id"], r["target_document_id"]))
        return out


def _as_doc(d: _Indexed):
    from .. import text_reuse as TR

    return TR._Document(d.order[2], d.outlet_id, d.order, set(d.shingles), d.sketch, d.canonical_sha256, d.word_counts)


def relation_rows(relations: list[Mapping[str, Any]], members: set[str]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for r in relations:
        out.setdefault(r["document_id"], []).append({
            "relation": r["relation"], "rule": r["rule"], "target_document_id": r["target_document_id"],
            "target_in_state": r["target_document_id"] in members, "text_match": r["text_match"], "basis": r["basis"],
            "containment": r["containment"], "shingles": r["shingles"], "shared_shingles": r["shared_shingles"], "words": r["words"],
            "differing_words": r["differing_words"], "outlets": r["outlets"], "outlet_of": r["outlet_of"]})
    for rows in out.values():
        rows.sort(key=lambda x: x["target_document_id"])
    return out


# The columns of the press tables that hold a CSD document id of another document, and what a withdrawal does to them
# (text 4.0, adopted jointly 2026-12-15, CPD-0062: ``spec_json`` declares them as ``references`` in CORPUS_SPEC.json from the
# first state of the clean baseline, so the specification sha never changes later; contract section 11 and 15.4(a);
# ``withdrawal.reference_findings`` checks them, ``press_incremental`` applies them). Work ids, fetch ids and addresses in
# ``decisions`` and ``documents.provenance`` are not document ids of the corpus; whether a withdrawal reaches them is open (rev 4).
REFERENCES = [
    {"table": "relations", "layer": "reuse", "column": "target_document_id", "rule": "recompute"},
    {"table": "exclusions", "layer": "exclusion", "column": "document_version_id", "rule": "null"},
    {"table": "exclusions", "layer": "exclusion", "column": "detail", "path": ["newer"], "rule": "null"},
]

__all__ = ["spec_json", "types_json", "load_spec", "document_input", "PressDocument", "decision_groups", "exclusion_groups",
           "ReuseState", "relation_rows", "SPEC_NAME", "LAYER_NOTES", "REFERENCES", "nlp_left_out", "nlp_accounting_problems",
           "NLP_ACCOUNTING_SQL"]
