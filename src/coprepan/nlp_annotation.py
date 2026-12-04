"""Linguistic annotation of the typed text stock with CO.RA.PAN 3.0's instrument (CPD-0049).

**One instrument for both corpora** (``docs/nlp/INDEX.md`` §1–§3). The instrument is CO.RA.PAN's canonical layer 3 as it is in
production there (read 2026-12-04 at CO.RA.PAN ``origin/main`` ``245a40c39``: ``nlp/annotate.py``, ``nlp/canonical_stage.py``,
``docs/architecture/CURRENT_PRODUCTION_STACK.md`` §6 ``linguistic_chain``):

* parser **``es_dep_news_trf`` 3.8.0** on **spaCy 3.8.15** with its whole pipeline (tokenizer, transformer, morphologizer,
  parser, attribute ruler, lemmatizer) — lemma, UPOS, tag, morphology, dependencies and sentence boundaries;
* **``es_core_news_lg`` 3.8.0 as the NER sub-layer only**: ``ent_type`` / ``ent_iob`` from its ``tok2vec`` + ``ner`` on the same
  text, merged by character offset, the IOB re-derived from the span — never a syntactic field;
* runtime pins ``spacy-curated-transformers==0.3.1``, ``curated-transformers==0.1.1``, ``curated-tokenizers==0.0.9``,
  ``torch==2.13.0``; CPU.

:func:`verify_instrument` compares every pin and both model versions with the installed ones and refuses a drifted
environment; the instrument identity is part of every artifact's fingerprint.

**What differs, by the input, and is declared** (``docs/nlp/INDEX.md`` §4): the text is the unit's text after
``text-normalization/1``, not an ASR projection; there is no orality projection, no production-event mask, no numeric join and
no forced terminals. Sentence policy **``press-unit-free-segmentation/v1``**: the parser segments each unit on its own
(spaCy's free segmentation, CO.RA.PAN's ``spacy-free-segmentation/v1`` applied per unit), so no sentence crosses a unit and so
none crosses a text type. Neighbours across units are the contract's (release §8.1.6), not the parser's.

Annotated are the typed units of ``text-types/2`` — title, subtitle, subheading, body, caption (a caption without its credit) —
and nothing else: auxiliary material is never parsed.
"""

from __future__ import annotations

import importlib.metadata
import json
import time
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from . import layer_store, text_normalization, text_types
from .canonical import record_json, require_sha256, sha256_bytes

STAGE = "nlp_annotation"
VERSION = "coprepan-nlp/1"
SCHEMA = "coprepan-nlp-annotation/v1"
ANNOTATOR_VERSION = "coprepan-spacy-annotator/v1"
SENTENCE_BOUNDARY_POLICY = "press-unit-free-segmentation/v1"
PARSER_MODEL, PARSER_MODEL_VERSION = "es_dep_news_trf", "3.8.0"
NER_MODEL, NER_MODEL_VERSION = "es_core_news_lg", "3.8.0"
SPACY_VERSION = "3.8.15"
RUNTIME_PINS = {"spacy": SPACY_VERSION, "spacy-curated-transformers": "0.3.1", "curated-transformers": "0.1.1",
                "curated-tokenizers": "0.0.9", "torch": "2.13.0", PARSER_MODEL: PARSER_MODEL_VERSION, NER_MODEL: NER_MODEL_VERSION}
#: Where the values come from, for the record: CO.RA.PAN 3.0 ``pyproject.toml`` ``[tool.corapan.spacy]`` and ``CURRENT_PRODUCTION_STACK.md``
#: §6 (``linguistic_chain``: ``layer3_model``, ``ner_model``, ``annotator_version corapan-spacy-annotator/v2``).
CORAPAN_REFERENCE = {"annotator_version": "corapan-spacy-annotator/v2", "layer3_model": PARSER_MODEL, "layer3_model_version": PARSER_MODEL_VERSION,
                     "ner_model": NER_MODEL, "ner_role": "NER_SUBLAYER_ONLY", "spacy_version": SPACY_VERSION,
                     "read_at_commit": "245a40c3949a87d66df881acc6ff64ca7677e611"}
NER_COMPONENTS = ("tok2vec", "transformer", "ner")


class InstrumentDrift(RuntimeError):
    """The installed environment is not the pinned instrument: an annotation under it would not be CO.RA.PAN's."""


class AnnotationError(RuntimeError):
    """A unit could not be annotated as the contract needs it (a whitespace token, a head outside its sentence)."""


def installed_versions() -> dict[str, str | None]:
    out = {}
    for name in RUNTIME_PINS:
        try:
            out[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            out[name] = None
    return out


def verify_instrument() -> dict[str, str]:
    """Every pin installed at its exact version, or :class:`InstrumentDrift` naming the differences."""
    found = installed_versions()
    drift = {name: (want, found[name]) for name, want in RUNTIME_PINS.items() if found[name] != want}
    if drift:
        raise InstrumentDrift(f"{ANNOTATOR_VERSION}: the installed environment is not the pinned instrument: "
                              + ", ".join(f"{name} pinned {want}, found {have}" for name, (want, have) in sorted(drift.items())))
    return dict(found)   # type: ignore[arg-type]


def instrument_identity() -> dict[str, Any]:
    """What an annotation was made with. Part of the fingerprint: another identity is another answer."""
    return {"annotator_version": ANNOTATOR_VERSION, "sentence_boundary_policy": SENTENCE_BOUNDARY_POLICY,
            "parser": {"model": PARSER_MODEL, "model_version": PARSER_MODEL_VERSION, "role": "LAYER3_PARSER"},
            "ner": {"model": NER_MODEL, "model_version": NER_MODEL_VERSION, "role": "NER_SUBLAYER_ONLY", "fields": ["ent_type", "ent_iob"]},
            "runtime_pins": dict(sorted(RUNTIME_PINS.items())), "device": "cpu",
            "text_types": text_types.VERSION, "normalization": text_normalization.VERSION, "corapan_reference": dict(CORAPAN_REFERENCE)}


def instrument_sha256() -> str:
    return sha256_bytes(record_json(instrument_identity()))


@dataclass
class Annotator:
    """The loaded instrument. ``threads`` bounds the CPU threads torch uses (CO.RA.PAN has priority on this machine); it is
    execution provenance, not identity -- the determinism check (``tests``, run report) compares runs with different values."""

    threads: int = 6
    batch_size: int = 32

    def __post_init__(self) -> None:
        verify_instrument()
        import spacy   # noqa: PLC0415
        import torch   # noqa: PLC0415

        torch.set_num_threads(self.threads)
        self.parser = spacy.load(PARSER_MODEL)
        self.ner = spacy.load(NER_MODEL)
        for nlp, want in ((self.parser, PARSER_MODEL_VERSION), (self.ner, NER_MODEL_VERSION)):
            if nlp.meta.get("version") != want:
                raise InstrumentDrift(f"model {nlp.meta.get('name')} reports version {nlp.meta.get('version')}, pinned {want}")
        if "ner" not in self.ner.pipe_names:
            raise InstrumentDrift(f"{NER_MODEL} has no ner component")
        self.ner_enabled = [name for name in NER_COMPONENTS if name in self.ner.pipe_names]
        self.parser_pipeline = list(self.parser.pipe_names)

    def annotate(self, texts: Sequence[str]) -> list[list[list[dict[str, Any]]]]:
        """For each text (one unit, already normalised): its sentences, each a list of tokens with ``form, lemma, upos, xpos,
        morph, head`` (index in the sentence, ``None`` for the root), ``deprel, char_start, char_end, ent_type, ent_iob``."""
        out: list[list[list[dict[str, Any]]]] = [[] for _ in texts]
        todo = [(i, text) for i, text in enumerate(texts) if text.strip()]
        if not todo:
            return out
        docs = list(self.parser.pipe([text for _, text in todo], batch_size=self.batch_size))
        with self.ner.select_pipes(enable=self.ner_enabled):
            ents = [[(ent.start_char, ent.end_char, ent.label_) for ent in doc.ents]
                    for doc in self.ner.pipe([text for _, text in todo], batch_size=self.batch_size)]
        for (index, text), doc, entities in zip(todo, docs, ents):
            out[index] = _sentences(doc, entities, text)
        return out


def _sentences(doc: Any, entities: Sequence[tuple[int, int, str]], text: str) -> list[list[dict[str, Any]]]:
    sentences = []
    for sentence in doc.sents:
        tokens = [token for token in sentence]
        if any(token.is_space for token in tokens):
            raise AnnotationError("a whitespace token in a normalised unit: text-normalization/1 leaves single spaces only")
        position = {token.i: n for n, token in enumerate(tokens)}
        rows = []
        for token in tokens:
            if token.head.i not in position:
                raise AnnotationError(f"token {token.i} has its head outside its sentence")
            ent_type, ent_iob = "", "O"
            for start, end, label in entities:
                if start <= token.idx < end:
                    ent_type, ent_iob = label, "B" if token.idx == start else "I"
                    break
            rows.append({"form": token.text, "lemma": token.lemma_, "upos": token.pos_, "xpos": token.tag_ or None,
                         "morph": dict(sorted(token.morph.to_dict().items())), "deprel": token.dep_,
                         "head": None if token.head.i == token.i else position[token.head.i],
                         "char_start": token.idx, "char_end": token.idx + len(token.text), "ent_type": ent_type, "ent_iob": ent_iob})
            if text[rows[-1]["char_start"]:rows[-1]["char_end"]] != token.text:
                raise AnnotationError(f"token {token.i}: offsets do not point at {token.text!r}")
        sentences.append(rows)
    return sentences


def words(sentences: Iterable[Sequence[Mapping[str, Any]]]) -> int:
    """Parser word tokens: every token that is not punctuation (``upos != PUNCT``) -- the rule of the contract's denominator
    (crosscorpus-release/v1 §8.1.4). Not ``text_types.words`` (letter words, an internal measure)."""
    return sum(1 for sentence in sentences for token in sentence if token["upos"] != "PUNCT")


# --- one document ---------------------------------------------------------------------------------------------------


def prepare(record: Mapping[str, Any]) -> dict[str, Any]:
    """The typed units of one extraction record with their normalised texts, before any model runs."""
    typed = text_types.units(record)
    units = []
    for unit in typed["units"]:
        source = text_types.unit_text(record, unit)
        normalized = text_normalization.normalize(source)
        units.append({"block_index": unit["block_index"], "text_type": unit["text_type"], "kind": unit["kind"], "order": unit["order"],
                      "span": unit.get("span"), "source_sha256": normalized.source_sha256, "text": normalized.text,
                      "normalization": normalized.record()})
    typed_blocks = {unit["block_index"] for unit in units}
    auxiliary = [{"block_index": block["index"], "kind": block["kind"], "role": block["role"]}
                 for block in record["blocks"] if block["index"] not in typed_blocks]
    return {"units": units, "auxiliary": auxiliary, "excluded_captions": typed["excluded_captions"], "credits": typed["credits"]}


def annotate_record(record: Mapping[str, Any], annotator: Annotator) -> dict[str, Any]:
    """The annotation artifact of one extraction record (one document version)."""
    prepared = prepare(record)
    started = time.perf_counter()
    annotated = annotator.annotate([unit["text"] for unit in prepared["units"]])
    seconds = time.perf_counter() - started
    by_type = dict.fromkeys(text_types.TEXT_TYPES, 0)
    for unit, sentences in zip(prepared["units"], annotated):
        unit["sentences"] = sentences
        unit["parser_words"] = words(sentences)
        by_type[unit["text_type"]] += unit["parser_words"]
    payload = {"schema": SCHEMA, "version": VERSION, "instrument": instrument_identity(),
               "extraction": {"extractor": record["extractor"], "schema": record["schema"],
                              "extracted_text_sha256": record["extracted_text_sha256"], "body_text_sha256": record["body_text_sha256"]},
               **prepared, "parser_words_by_text_type": by_type,
               "tokens": sum(len(s) for unit in prepared["units"] for s in unit["sentences"]),
               "sentences": sum(len(unit["sentences"]) for unit in prepared["units"])}
    return {"payload": payload, "seconds": seconds}


def fingerprint(extraction_payload_sha256: str) -> str:
    return layer_store.fingerprint(STAGE, VERSION, {"extraction": require_sha256(extraction_payload_sha256, "extraction")},
                                   {"instrument": instrument_identity()})


def annotate_stored(store: layer_store.LayerStore, *, extraction_payload: bytes, annotator: Annotator,
                    provenance: Mapping[str, Any] | None = None) -> tuple[dict[str, Any], str, bool, float]:
    """``(payload, fingerprint, reused, seconds)``: the stored annotation when its fingerprint is held, otherwise annotated and
    stored once (write-once; a resumed run skips what is stored)."""
    value = fingerprint(sha256_bytes(extraction_payload))
    if store.get(STAGE, value) is not None:
        return json.loads(store.read(STAGE, value).decode("utf-8")), value, True, 0.0
    record = json.loads(extraction_payload.decode("utf-8"))
    result = annotate_record(record, annotator)
    store.put(STAGE, value, record_json(result["payload"]), provenance={**dict(provenance or {}), "threads": annotator.threads,
                                                                         "batch_size": annotator.batch_size,
                                                                         "annotation_seconds": round(result["seconds"], 3)})
    return result["payload"], value, False, result["seconds"]


def export_annotation(payload: Mapping[str, Any]) -> tuple[dict[int, list[list[dict[str, Any]]]], dict[int, str]]:
    """What ``analysis_export.export_bundle`` takes: ``{block index: sentences}`` and ``{block index: normalised unit text}``."""
    return ({unit["block_index"]: unit["sentences"] for unit in payload["units"]},
            {unit["block_index"]: unit["text"] for unit in payload["units"]})


__all__ = ["STAGE", "VERSION", "SCHEMA", "ANNOTATOR_VERSION", "SENTENCE_BOUNDARY_POLICY", "RUNTIME_PINS", "CORAPAN_REFERENCE",
           "InstrumentDrift", "AnnotationError", "Annotator", "verify_instrument", "instrument_identity", "instrument_sha256",
           "prepare", "annotate_record", "annotate_stored", "fingerprint", "words", "export_annotation"]
