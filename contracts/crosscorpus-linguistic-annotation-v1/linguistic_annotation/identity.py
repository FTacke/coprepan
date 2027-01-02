"""Which instrument annotated a document, whether two documents can be compared, and what a change makes stale. Standard library only.

An identity record names every component by id and, where it is known, by the digest of its content. A name alone proves less than a digest, and
the comparison says which of the two it rests on. The same cases (``conformance/identity.json``) are answered by the R implementation in Studies.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable, Mapping

SCHEMA = "crosscorpus-annotation-identity/v1"
#: components a corpus prepares in its own way; a registered difference is by design
MEDIUM_PARTS = ("text_preparation", "sentence_policy")
#: components a document has or has not: present on one side only, two corpora do not measure the same
LAYERS = ("morphology", "ambiguity", "verbal_complexes", "word_count", "lemmas")
SAME, NAME_ONLY, BY_DESIGN, NOT_RECORDED, ONE_SIDED, DIFFERENT = "SAME", "NAME_ONLY", "BY_DESIGN", "NOT_RECORDED", "ONE_SIDED", "DIFFERENT"
#: verdicts under which nothing may be compared
BLOCKING = (ONE_SIDED, DIFFERENT)
STEPS = ("parse", "entities", "morph_post", "lemmas", "verbal_complexes", "word_count")


class Incomparable(RuntimeError):
    """The components this comparison rests on are not the same instrument."""


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def record(instrument: Mapping[str, Any], profile: str, layers: Iterable[str] = (), libraries: Mapping[str, str | None] | None = None) -> dict[str, Any]:
    """The identity of a document annotated with this instrument: the parser's part always, of :data:`LAYERS` those it carries."""
    parts, medium = instrument["components"], instrument["profiles"][profile]
    names = ["parser", "entities", *(name for name in LAYERS if name in set(layers))]
    components = {name: {"id": parts[name]["id"], "sha256": parts[name]["sha256"]} for name in names}
    components.update({name: {"id": medium[name][0], "sha256": None} for name in MEDIUM_PARTS})
    return {"schema": SCHEMA, "instrument": instrument["id"], "profile": profile, "components": components, "libraries": dict(libraries or {})}


def with_layers(identity: Mapping[str, Any], instrument: Mapping[str, Any], layers: Iterable[str]) -> dict[str, Any]:
    """A stored annotation that received layers later: what its parser was stays as recorded, the layers are this instrument's."""
    added = {name: {"id": instrument["components"][name]["id"], "sha256": instrument["components"][name]["sha256"]} for name in layers}
    return {**identity, "instrument": instrument["id"], "components": {**identity["components"], **added}}


def _named(ident: str | None) -> dict[str, Any]:
    return {"id": ident, "sha256": None}


def from_radio(row: Mapping[str, Any]) -> dict[str, Any]:
    """From a row of ``nlp_artifacts`` (radio releases before this contract): names and versions, no digest; torch was not recorded."""
    chain = row["chain_versions"] if isinstance(row["chain_versions"], Mapping) else json.loads(row["chain_versions"] or "{}")
    keys = ("canonical_word_text", "lexical_numeric_join", "lexical_continuation_join", "orality_projection", "punctuation_policy")
    prepared = "; ".join(f"{key}={chain[key]}" for key in keys if chain.get(key))
    return {"schema": SCHEMA, "instrument": None, "profile": "radio/v1",
            "components": {"parser": _named(f"{row['parser_model']}@{row['parser_model_version']}"), "entities": _named(f"{row['ner_model']}@{row['ner_model_version']}"),
                           "text_preparation": _named(prepared or None), "sentence_policy": _named(row["sentence_boundary_policy"])},
            "libraries": {"spacy": row["spacy_version"]}}


def from_press(instrument: Mapping[str, Any] | str) -> dict[str, Any]:
    """From ``documents.nlp_instrument`` (press releases before this contract)."""
    it = json.loads(instrument) if isinstance(instrument, str) else instrument
    pins, parser, ner = it.get("runtime_pins", {}), it["parser"], it["ner"]
    prepared = "; ".join(f"{key}={it[key]}" for key in ("normalization", "text_types") if it.get(key))
    return {"schema": SCHEMA, "instrument": None, "profile": "press/v1",
            "components": {"parser": _named(f"{parser['model']}@{parser['model_version']}"), "entities": _named(f"{ner['model']}@{ner['model_version']}"),
                           "text_preparation": _named(prepared or None), "sentence_policy": _named(it.get("sentence_boundary_policy"))},
            "libraries": {name: version for name, version in sorted(pins.items()) if name not in (parser["model"], ner["model"])}}


def _registered(instrument: Mapping[str, Any], profile: str, name: str) -> list[str]:
    """What a comparison knows of a medium: what it produces now, and under ``earlier`` what its releases made before were prepared with. :func:`updates` reads the
    first alone, so nothing earlier counts as current and no layer is derived on it."""
    medium = instrument["profiles"].get(profile) or {}
    return [*medium.get(name, ()), *(medium.get("earlier") or {}).get(name, ())]


def _component(name: str, a: Mapping[str, Any], b: Mapping[str, Any], instrument: Mapping[str, Any]) -> str:
    one, two = a["components"].get(name) or _named(None), b["components"].get(name) or _named(None)
    if not one["id"] or not two["id"]:
        return ONE_SIDED if name in LAYERS and bool(one["id"]) != bool(two["id"]) else NOT_RECORDED
    if name in MEDIUM_PARTS:
        if one["id"] == two["id"]:
            return SAME
        known = all(part["id"] in _registered(instrument, side["profile"], name) for side, part in ((a, one), (b, two)))
        return BY_DESIGN if known and a["profile"] != b["profile"] else DIFFERENT
    if one["sha256"] and two["sha256"]:
        alike = {instrument["components"][name]["sha256"], *instrument["components"][name]["same_answers_as"]}
        return SAME if one["sha256"] == two["sha256"] or {one["sha256"], two["sha256"]} <= alike else DIFFERENT
    return NAME_ONLY if one["id"] == two["id"] else DIFFERENT


def _libraries(a: Mapping[str, Any], b: Mapping[str, Any], instrument: Mapping[str, Any]) -> str:
    open_ = False
    for name, admitted in instrument["libraries"].items():
        one, two = ((side["libraries"].get(name) or "").partition("+")[0] for side in (a, b))
        if not one or not two:
            open_ = True
        elif one != two and not {one, two} <= set(admitted):
            return DIFFERENT
    return NOT_RECORDED if open_ else SAME


def compare(a: Mapping[str, Any], b: Mapping[str, Any], uses: Iterable[str], instrument: Mapping[str, Any]) -> dict[str, str]:
    """Verdict per component that the named uses (``INSTRUMENT.json``, ``uses``) rest on; an unknown use raises ``KeyError``."""
    wanted = {part for use in uses for part in instrument["uses"][use]}
    return {name: _libraries(a, b, instrument) if name == "libraries" else _component(name, a, b, instrument) for name in sorted(wanted)}


def require_comparable(a: Mapping[str, Any], b: Mapping[str, Any], uses: Iterable[str], instrument: Mapping[str, Any]) -> dict[str, str]:
    verdicts = compare(a, b, uses, instrument)
    bad = [f"{name}: {verdict}" for name, verdict in verdicts.items() if verdict in BLOCKING]
    if bad:
        raise Incomparable("not annotated with the same instrument: " + "; ".join(bad))
    return verdicts


def updates(recorded: Mapping[str, Any], instrument: Mapping[str, Any], layers: Iterable[str] = LAYERS) -> list[str]:
    """The steps, in order, that bring a stored annotation to this instrument; ``layers``: those the corpus carries. Nothing is stale only because
    it recorded a name and no digest: that is a gap in the record, not another annotation."""
    wanted, parts = set(layers), instrument["components"]
    now = record(instrument, recorded["profile"], wanted, {name: versions[0] for name, versions in instrument["libraries"].items()})

    def other(name: str) -> bool:
        return (_libraries(recorded, now, instrument) if name == "libraries" else _component(name, recorded, now, instrument)) in BLOCKING

    medium = instrument["profiles"][recorded["profile"]]
    parse = any(other(name) for name in ("parser", "libraries")) or any((recorded["components"].get(name) or _named(None))["id"] not in medium[name] for name in MEDIUM_PARTS)
    steps = {"parse"} if parse else set()
    if parse or other("entities"):
        steps.add("entities")
    if wanted & {"morphology", "ambiguity"} and (parse or any(other(name) for name in ("morphology", "ambiguity") if name in wanted)):
        steps.add("morph_post")
    if "lemmas" in wanted and (parse or other("lemmas") or "morph_post" in steps):
        steps.add("lemmas")
    if "verbal_complexes" in wanted and (parse or other("verbal_complexes") or (parts["verbal_complexes"]["reads"] == "morph_post" and "morph_post" in steps)):
        steps.add("verbal_complexes")
    if "word_count" in wanted and (parse or other("word_count")):
        steps.add("word_count")
    return [step for step in STEPS if step in steps]
