"""The stand-off layers of the shared Linguistic Annotation that this corpus stores beside its tokens, and the switch that turns them on
(docs/nlp/MORPH_POST_LAYER.md; CPD-0094). **PREPARED, INACTIVE**: ``config/scientific/linguistic_layers.json`` switches nothing on.

No linguistic rule is here. The rules and the checks of a layer come from the pinned bundle through :mod:`.shared_annotation`; what is here is
the press side: which CSD tables a layer has, which stored rows of a document it reads, and who may switch it on. A further layer (verbal
complexes, bundle 1.1.0) is one more :class:`Layer` in :data:`LAYERS`: its tables, its inputs, ``compute`` (which may read what an earlier layer
computed, ``DocumentInput.computed``), ``is_current`` and ``release_problems``. Writer, backfill, release gate and switch are generic.

A switch is off unless the tracked configuration names, for this very use (``new_documents``, ``backfill``, ``release``: the three operator
releases LA-P3 to LA-P5), a recorded decision **and** the digests of the instrument components the layer rests on. There is no environment
variable, no command-line flag and no default that turns one on. A switch decided for other rule bytes than the pinned ones is off.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from . import shared_annotation

SWITCHES_PATH = "config/scientific/linguistic_layers.json"
SWITCHES_SCHEMA = "coprepan-linguistic-layers/v1"
USES = ("new_documents", "backfill", "release")
STATUS = "ACCEPTED_WITH_LIMITATION"          # the project lead accepted the correction with its limitations (MORPH_POST_LAYER.md section 2)
_CHECKOUT = Path(__file__).resolve().parents[2]
_DECISION = re.compile(r"CPD-[0-9]{4}")


class SwitchRefused(RuntimeError):
    """The switch configuration cannot be read as what it claims to be. Nothing is switched on by a file that is not understood."""


@dataclass
class DocumentInput:
    """What a layer may read of one document: stored rows of the dataset, never a source, never a parser."""

    document_id: str
    nlp_instrument: Mapping[str, Any]
    rows: Mapping[tuple[str, str], Sequence[Mapping[str, Any]]]          # (table, layer) -> the stored rows, without the document column
    digests: Mapping[tuple[str, str], str]                               # (table, layer) -> the content digest of the stored part
    columns: Mapping[tuple[str, str], tuple[str, ...]]                   # (table, layer) -> every column the stored rows have
    computed: dict[str, "Computed"] = field(default_factory=dict)        # earlier layers of this run, by layer name


@dataclass(frozen=True)
class Computed:
    rows: Mapping[tuple[str, str], list[dict[str, Any]]]                 # (table, layer) -> rows; a table without a row is absent
    document_row: dict[str, Any]


@dataclass(frozen=True)
class Layer:
    name: str
    components: tuple[str, ...]                  # of INSTRUMENT.json: what a switch decision is made for
    row_tables: tuple[tuple[str, str], ...]      # (table, layer name of the CSD specification)
    document_table: tuple[str, str]
    inputs: tuple[tuple[str, str], ...]          # the stored rows compute() reads, the first is the one whose digest it names
    #: (new CSD tables, {press table: {stand-off layer: its columns}}, CSD layer specifications)
    spec: Callable[[], tuple[list[dict[str, Any]], dict[str, dict[str, list[str]]], dict[str, dict[str, Any]]]]
    types: Callable[[], dict[str, dict[str, str]]]
    compute: Callable[[DocumentInput], Computed]
    is_current: Callable[[Mapping[str, Any], str], bool]                              # (stored document row, input digest)
    release_problems: Callable[..., list[str]]                                        # (document_rows, row_counts, documents)
    after: tuple[str, ...] = ()                  # layers that are computed before it (not necessarily stored)
    standoff: tuple[tuple[str, str], ...] = ()   # those of row_tables that are stand-off layers of a table the press has already

    @property
    def keys(self) -> tuple[tuple[str, str], ...]:
        """Every (table, layer) the layer has in the dataset."""
        return (*self.row_tables, self.document_table)


# --- morph_post ----------------------------------------------------------------------------------------------------------------------

# the names and the form are what the Studies reader looks for (panhispanic_studies R/morph_layer_read.R): a stand-off layer of
# ``tokens`` on its anchor ``token_id``, and a table of its own with one row per processed document
_MORPH_ROWS, _MORPH_DOCUMENT = ("tokens", "morph_post"), ("morph_post_documents", "morph_post_documents")
_TOKENS = ("tokens", "token")
#: the parser artefact a layer part rests on, pinned like the tokens' own parts: a release freeze refuses a layer part whose pin is not the
#: tokens' (contract section 8, rule 4)
_PINS = ["nlp_fingerprint", "extraction_payload_sha256"]


def _morph_spec() -> tuple[list[dict[str, Any]], dict[str, dict[str, list[str]]], dict[str, dict[str, Any]]]:
    bundle = shared_annotation.load()
    tables = [{"name": _MORPH_DOCUMENT[0], "kind": "release_wide", "base": _MORPH_DOCUMENT[1], "doc_column": "document_id",
               "layers": {_MORPH_DOCUMENT[1]: list(bundle.layers.DOCUMENT_COLUMNS)}}]
    standoff = {_MORPH_ROWS[0]: {_MORPH_ROWS[1]: list(bundle.layers.COLUMNS)}}          # the anchor column is the table's own
    one = {"version": {"constant": f"{bundle.morphology.LAYER.replace('_', '-')}/v1"}, "status": STATUS, "pins": list(_PINS)}
    return tables, standoff, {_MORPH_ROWS[1]: dict(one), _MORPH_DOCUMENT[1]: dict(one)}


def _morph_types() -> dict[str, dict[str, str]]:
    bundle = shared_annotation.load()
    rows = {column: "str" for column in bundle.layers.COLUMNS}
    document = {column: ("int" if column in ("correction_version", "n_rows") else "str") for column in bundle.layers.DOCUMENT_COLUMNS}
    return {_MORPH_ROWS[0]: rows, _MORPH_DOCUMENT[0]: document}


def _morph_compute(doc: DocumentInput) -> Computed:
    tokens = doc.rows[_TOKENS]
    # values that are corrected already would be corrected a second time: the parser's table may not carry the layer's columns
    carried = ["morph_post"] if any(name == "rule_id" or name.startswith("post_") for name in doc.columns[_TOKENS]) else []
    rows, document = shared_annotation.morph_post(
        doc.nlp_instrument, [{**t, "morph": _morph_text(t["morph"])} for t in tokens], input_sha256=doc.digests[_TOKENS],
        existing_layers=carried)
    return Computed({_MORPH_ROWS: rows} if rows else {}, document)


def _morph_text(value: Any) -> Any:
    return json.dumps(value, ensure_ascii=False) if isinstance(value, Mapping) else value


def _rules_of(row: Mapping[str, Any]) -> tuple:
    return (row["correction_id"], row["correction_version"], row["correction_sha256"], row["bundle_sha256"])


def _morph_current(row: Mapping[str, Any], input_sha256: str) -> bool:
    """``layers.is_current`` and, on top, the very rules a release is checked against (``release_problems`` compares them exactly)."""
    bundle = shared_annotation.load()
    rules = shared_annotation.rules()
    return (bundle.layers.is_current(row, input_sha256=input_sha256, instrument=bundle.read_instrument())
            and _rules_of(row) == (rules.correction_id, rules.version, rules.correction_sha256, rules.bundle_sha256))


def _morph_release_problems(document_rows: Iterable[Mapping[str, Any]], row_counts: Mapping[tuple[str, str], Mapping[str, int]],
                            documents: Iterable[str]) -> list[str]:
    bundle = shared_annotation.load()
    return bundle.layers.release_problems(document_rows, row_counts.get(_MORPH_ROWS, {}), documents, key="document_id",
                                          instrument=bundle.read_instrument(), rules=shared_annotation.rules())


MORPH_POST = Layer("morph_post", ("morphology", "ambiguity"), (_MORPH_ROWS,), _MORPH_DOCUMENT, (_TOKENS,), _morph_spec, _morph_types,
                   _morph_compute, _morph_current, _morph_release_problems, standoff=(_MORPH_ROWS,))

#: in the order they are computed
LAYERS: dict[str, Layer] = {layer.name: layer for layer in (MORPH_POST,)}


def ordered(names: Iterable[str]) -> list[Layer]:
    wanted = set(names)
    unknown = wanted - set(LAYERS)
    if unknown:
        raise SwitchRefused(f"unknown layer(s): {', '.join(sorted(unknown))}")
    return [layer for name, layer in LAYERS.items() if name in wanted]


def compute(names: Iterable[str], doc: DocumentInput) -> dict[str, Computed]:
    """The named layers of one document, earlier ones first; a layer a named one comes after is computed too, and not returned."""
    wanted = ordered(names)
    needed = {layer.name for layer in wanted} | {name for layer in wanted for name in layer.after}
    for layer in ordered(needed):
        doc.computed[layer.name] = layer.compute(doc)
    return {layer.name: doc.computed[layer.name] for layer in wanted}


# --- the switch ----------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Switches:
    """``on[(layer, use)]`` is the decision that switched it on; ``off[(layer, use)]`` why a written switch does not count."""

    on: Mapping[tuple[str, str], str] = field(default_factory=dict)
    off: Mapping[tuple[str, str], str] = field(default_factory=dict)

    def layers(self, use: str) -> tuple[str, ...]:
        if use not in USES:
            raise SwitchRefused(f"unknown use {use!r}")
        return tuple(name for name in LAYERS if (name, use) in self.on)

    def refusal(self, name: str, use: str) -> str | None:
        if (name, use) in self.on:
            return None
        return self.off.get((name, use), f"{name}: {use} is not switched on ({SWITCHES_PATH})")


def load_switches(checkout: Path = _CHECKOUT) -> Switches:
    """The switches of this checkout. No file: nothing is on. A file that is not understood is refused."""
    path = checkout / SWITCHES_PATH
    if not path.exists():
        return Switches()
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise SwitchRefused(f"{SWITCHES_PATH}: not JSON: {error}") from None
    if not isinstance(value, dict) or value.get("schema") != SWITCHES_SCHEMA or set(value) - {"schema", "note", "layers"} \
            or not isinstance(value.get("layers"), dict):
        raise SwitchRefused(f"{SWITCHES_PATH}: not a {SWITCHES_SCHEMA} document")
    on: dict[tuple[str, str], str] = {}
    off: dict[tuple[str, str], str] = {}
    for name, uses in value["layers"].items():
        if name not in LAYERS or not isinstance(uses, dict) or set(uses) - set(USES):
            raise SwitchRefused(f"{SWITCHES_PATH}: {name}: a known layer with the uses {', '.join(USES)}")
        for use, entry in uses.items():
            if entry is None:
                continue
            if not isinstance(entry, dict) or set(entry) != {"decision", "components"} or not isinstance(entry["components"], dict) \
                    or not _DECISION.fullmatch(str(entry["decision"])):
                raise SwitchRefused(f"{SWITCHES_PATH}: {name}/{use}: null, or {{decision: CPD-nnnn, components: {{id: sha256}}}}")
            if not list((checkout / "docs" / "decisions").glob(f"{entry['decision']}_*.md")):
                raise SwitchRefused(f"{SWITCHES_PATH}: {name}/{use}: {entry['decision']} is no recorded decision (docs/decisions)")
            parts = shared_annotation.load().read_instrument()["components"]
            decided, pinned = entry["components"], {c: parts[c]["sha256"] for c in LAYERS[name].components}
            if decided == pinned:
                on[(name, use)] = entry["decision"]
            else:
                off[(name, use)] = (f"{name}: {use} was decided ({entry['decision']}) for other rule bytes than the pinned ones; "
                                    "it stays off until decided again")
    return Switches(on, off)


__all__ = ["SWITCHES_PATH", "SWITCHES_SCHEMA", "USES", "STATUS", "SwitchRefused", "DocumentInput", "Computed", "Layer", "LAYERS",
           "MORPH_POST", "ordered", "compute", "Switches", "load_switches"]
