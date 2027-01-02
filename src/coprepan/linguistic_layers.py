"""The stand-off layers of the shared Linguistic Annotation that this corpus stores beside its tokens, and the switch that turns them on
(docs/nlp/MORPH_POST_LAYER.md; CPD-0094). **PREPARED, INACTIVE**: ``config/scientific/linguistic_layers.json`` switches nothing on.

No linguistic rule is here. The rules and the checks of a layer come from the pinned bundle through :mod:`.shared_annotation`; what is here is
the press side: which CSD tables a layer has, which stored rows of a document it reads, and who may switch it on. A layer is one
:class:`Layer` in :data:`LAYERS`: its tables, its inputs, ``compute`` (which may read what an earlier layer computed,
``DocumentInput.computed``), ``is_current`` and ``release_problems``. Writer, backfill, release gate and switch are generic. The verbal
complexes come after ``morph_post`` and are switched on their own. Which version of the rules that is, and their digests, is read
from the pinned INSTRUMENT.json: no code here names one.

``words_by_form`` (the second, named word count ``phs-word-count/v1``) is the one layer that is a column of ``documents``, states a value
for EVERY document (0 where it has no word) and has no document table of its own (:attr:`Layer.every_document`).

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
    after: tuple[str, ...] = ()                  # layers it reads: computed before it; switched, stored and released only beside them
    count: str = "n_rows"                        # the document row's column that states the rows of the first row table
    reads: tuple[str, ...] = ("token_id", "form", "upos", "lemma", "morph")     # the token columns compute() reads
    status: str = STATUS                         # the CSD admission status of its parts
    standoff: tuple[tuple[str, str], ...] = ()   # those of row_tables that are stand-off layers of a table the press has already
    refused: Callable[[], str | None] = lambda: None   # why the pinned rules may not be used at all, as the bundle says
    unit_reads: tuple[str, ...] = ()              # the unit columns compute() reads (a layer whose inputs name the units)
    #: a value for EVERY document, also one without tokens, as a column of ``documents`` (``document_table`` is then a stand-off layer of
    #: it, without row tables). Its part states no input digest: it is current by construction (the intake drops it when a part it read,
    #: or the documents base part it anchors on, changes), and the release check computes it again from the bound parts
    every_document: bool = False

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
    one = {"version": {"constant": f"{bundle.morphology.LAYER.replace('_', '-')}/v1"}, "status": LAYERS["morph_post"].status,
           "pins": list(_PINS)}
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

# --- lemma_l1 ------------------------------------------------------------------------------------------------------------------------

# a sparse stand-off layer of ``tokens`` and one row per processed document, like morph_post: the parser's lemma and ``post_lemma`` stay
_LEMMA_ROWS, _LEMMA_DOCUMENT = ("tokens", "lemma_l1"), ("lemma_l1_documents", "lemma_l1_documents")


def _lemma_part() -> Mapping[str, Any]:
    return shared_annotation.load().read_instrument()["components"]["lemmas"]


def _lemma_spec() -> tuple[list[dict[str, Any]], dict[str, dict[str, list[str]]], dict[str, dict[str, Any]]]:
    bundle = shared_annotation.load()
    tables = [{"name": _LEMMA_DOCUMENT[0], "kind": "release_wide", "base": _LEMMA_DOCUMENT[1], "doc_column": "document_id",
               "layers": {_LEMMA_DOCUMENT[1]: list(bundle.layers.LEMMA_DOCUMENT_COLUMNS)}}]
    standoff = {_LEMMA_ROWS[0]: {_LEMMA_ROWS[1]: list(bundle.lemmas.COLUMNS)}}
    one = {"version": {"constant": bundle.lemmas.CONTRACT}, "status": LAYERS["lemma_l1"].status, "pins": list(_PINS)}
    return tables, standoff, {_LEMMA_ROWS[1]: dict(one), _LEMMA_DOCUMENT[1]: dict(one)}


def _lemma_types() -> dict[str, dict[str, str]]:
    bundle = shared_annotation.load()
    document = {column: ("int" if column == "n_rows" else "str") for column in bundle.layers.LEMMA_DOCUMENT_COLUMNS}
    return {_LEMMA_ROWS[0]: {column: "str" for column in bundle.lemmas.COLUMNS}, _LEMMA_DOCUMENT[0]: document}


def _lemma_compute(doc: DocumentInput) -> Computed:
    morph = doc.computed["morph_post"]
    carried = ["lemma_l1"] if any(name.startswith("l1_") for name in doc.columns[_TOKENS]) else []
    rows, document = shared_annotation.lemma_l1(doc.rows[_TOKENS], morph.rows.get(_MORPH_ROWS, []), morph.document_row,
                                                input_sha256=doc.digests[_TOKENS], existing_layers=carried)
    return Computed({_LEMMA_ROWS: rows} if rows else {}, document)


def _lemma_current(row: Mapping[str, Any], input_sha256: str) -> bool:
    bundle = shared_annotation.load()
    return (bundle.layers.is_current(row, input_sha256=input_sha256, instrument=bundle.read_instrument(), layers=bundle.layers.LEMMAS)
            and (row["lemma_sha256"], row["correction_sha256"]) == (_lemma_part()["sha256"], shared_annotation.rules().correction_sha256))


def _lemma_refused() -> str | None:
    bundle = shared_annotation.load()
    return bundle.approval.refusal(bundle.read_instrument(), "lemmas")


def _lemma_release_problems(document_rows: Iterable[Mapping[str, Any]], row_counts: Mapping[tuple[str, str], Mapping[str, int]],
                            documents: Iterable[str]) -> list[str]:
    bundle = shared_annotation.load()
    return bundle.layers.lemma_release_problems(document_rows, row_counts.get(_LEMMA_ROWS, {}), documents, key="document_id",
                                                instrument=bundle.read_instrument(), rules=shared_annotation.rules())


#: whether the rules may be used is the bundle's ``approval.refusal``, as for the complexes
LEMMA_L1 = Layer("lemma_l1", ("morphology", "ambiguity", "lemmas"), (_LEMMA_ROWS,), _LEMMA_DOCUMENT, (_TOKENS,), _lemma_spec, _lemma_types,
                 _lemma_compute, _lemma_current, _lemma_release_problems, after=("morph_post",), refused=_lemma_refused,
                 reads=("token_id", "form", "upos", "lemma", "morph", "sentence_id"), standoff=(_LEMMA_ROWS,))

# --- verbal_complexes ----------------------------------------------------------------------------------------------------------------

# the names are the radio's and what the Studies reader looks for (PHS-D042): one layer ``vc`` spread over the two tables of rows, and a
# table of its own with one row per processed document
_CX_ROWS, _CX_MEMBERS = ("verbal_complexes", "vc"), ("verbal_complex_members", "vc")
_CX_DOCUMENT = ("verbal_complex_documents", "verbal_complex_documents")
#: CO.RA.PAN's columns (release_analysis/verbal_complexes.py derive_rows) with the press's ids; every column with its type
_CX_TYPES = {
    **{c: "str" for c in ("complex_id", "unit_id", "rules_version", "predicate_token_id", "predicate_lemma", "finiteness", "tense", "mood",
                         "voice", "modal", "aspectual", "nonverbal_predicate_token_id", "paradigm", "perfect_scope", "auxiliado_paradigm",
                         "default_reference", "finite_carrier_token_id")},
    **{c: "bool" for c in ("perfect", "progressive", "resultative", "future_periphrasis", "copular", "existential")},
    **{c: "list_str" for c in ("patterns", "notes", "member_token_ids", "member_roles", "shared_member_token_ids")},
    "member_count": "int"}
_CX_MEMBER_TYPES = {
    **{c: "str" for c in ("complex_id", "token_id", "text", "lemma", "role", "evidence", "verb_form", "tense", "mood")},
    **{c: "bool" for c in ("is_predicate", "shared_member")},
    "member_position": "int", "member_of_complexes": "int"}


def _complex_part() -> Mapping[str, Any]:
    return shared_annotation.load().read_instrument()["components"]["verbal_complexes"]


def _complex_spec() -> tuple[list[dict[str, Any]], dict[str, dict[str, list[str]]], dict[str, dict[str, Any]]]:
    bundle = shared_annotation.load()
    tables = [{"name": _CX_ROWS[0], "kind": "per_document", "base": _CX_ROWS[1], "doc_column": "document_id", "anchor": ["complex_id"],
               "layers": {_CX_ROWS[1]: list(_CX_TYPES)}},
              {"name": _CX_MEMBERS[0], "kind": "per_document", "base": _CX_MEMBERS[1], "doc_column": "document_id",
               "anchor": ["complex_id", "member_position"], "layers": {_CX_MEMBERS[1]: list(_CX_MEMBER_TYPES)}},
              {"name": _CX_DOCUMENT[0], "kind": "release_wide", "base": _CX_DOCUMENT[1], "doc_column": "document_id",
               "layers": {_CX_DOCUMENT[1]: list(bundle.layers.COMPLEX_DOCUMENT_COLUMNS)}}]
    one = {"version": {"constant": _complex_part()["id"]}, "status": LAYERS["verbal_complexes"].status, "pins": list(_PINS)}
    return tables, {}, {layer: dict(one) for _table, layer in (_CX_ROWS, _CX_MEMBERS, _CX_DOCUMENT)}


def _complex_types() -> dict[str, dict[str, str]]:
    bundle = shared_annotation.load()
    document = {column: ("int" if column == "n_complexes" else "str") for column in bundle.layers.COMPLEX_DOCUMENT_COLUMNS}
    return {_CX_ROWS[0]: dict(_CX_TYPES), _CX_MEMBERS[0]: dict(_CX_MEMBER_TYPES), _CX_DOCUMENT[0]: document}


def _complex_compute(doc: DocumentInput) -> Computed:
    morph = doc.computed["morph_post"]
    complexes, members = shared_annotation.verbal_complexes(doc.rows[_TOKENS], morph.rows.get(_MORPH_ROWS, []))
    document = shared_annotation.verbal_complex_document(morph.document_row, input_sha256=doc.digests[_TOKENS], n_complexes=len(complexes))
    return Computed({key: rows for key, rows in ((_CX_ROWS, complexes), (_CX_MEMBERS, members)) if rows}, document)


def _complex_current(row: Mapping[str, Any], input_sha256: str) -> bool:
    bundle = shared_annotation.load()
    part = _complex_part()
    return (bundle.layers.is_current(row, input_sha256=input_sha256, instrument=bundle.read_instrument(), layers=bundle.layers.COMPLEXES)
            and (row["rules_version"], row["rules_sha256"], row["correction_sha256"])
            == (part["id"], part["sha256"], shared_annotation.rules().correction_sha256))


def _complex_refused() -> str | None:
    bundle = shared_annotation.load()
    return bundle.approval.refusal(bundle.read_instrument(), "verbal_complexes")


def _complex_release_problems(document_rows: Iterable[Mapping[str, Any]], row_counts: Mapping[tuple[str, str], Mapping[str, int]],
                              documents: Iterable[str]) -> list[str]:
    bundle = shared_annotation.load()
    rows, part = list(document_rows), _complex_part()
    problems = bundle.layers.complex_release_problems(rows, row_counts.get(_CX_ROWS, {}), documents, key="document_id",
                                                      instrument=bundle.read_instrument(), rules=shared_annotation.rules())
    members, stated = row_counts.get(_CX_MEMBERS, {}), {row["document_id"]: row["n_complexes"] for row in rows}
    for what, n in (("documents whose members do not go with their complexes",
                     sum((count > 0) != (members.get(d, 0) > 0) for d, count in stated.items())),
                    ("member rows of documents that are not stated", len(set(members) - set(stated))),
                    ("documents made by other complex rules", sum(row["rules_sha256"] != part["sha256"] for row in rows))):
        if n:
            problems.append(f"{what}: {n}")
    return problems


#: admitted (:data:`STATUS`): accepted with the limits the instrument states (INSTRUMENT.json ``approval``: per group of rules an expert's
#: qualification or the operator's approval). Whether the pinned rules may be used is one question of the bundle, ``approval.refusal``: its
#: release check asks it, and no switch of a use counts where it refuses (CONTRACT.md section 9)
VERBAL_COMPLEXES = Layer("verbal_complexes", ("morphology", "ambiguity", "verbal_complexes"), (_CX_ROWS, _CX_MEMBERS), _CX_DOCUMENT, (_TOKENS,),
                         _complex_spec, _complex_types, _complex_compute, _complex_current, _complex_release_problems, after=("morph_post",),
                         count="n_complexes", refused=_complex_refused,
                         reads=("token_id", "form", "upos", "xpos", "lemma", "morph", "deprel", "head_token_id", "sentence_id", "unit_id",
                                "char_start", "char_end"))


# --- words_by_form -------------------------------------------------------------------------------------------------------------------

# a column of ``documents`` (what the Studies reader compares with its own count, panhispanic_studies R/word_count.R): the second, named
# word count ``phs-word-count/v1``. ``counted``, ``tokens_counted``, the collection targets and quarters stay on the count they have
_WORDS = ("documents", "words_by_form")
_UNITS = ("units", "unit")
_WORDS_COLUMN = "words_by_form"


def _words_spec() -> tuple[list[dict[str, Any]], dict[str, dict[str, list[str]]], dict[str, dict[str, Any]]]:
    rule, vectors = shared_annotation.word_count_definition()
    one = {"version": {"constant": rule}, "status": LAYERS["words_by_form"].status, "pins": list(_PINS),
           "inputs": [_TOKENS[1], _UNITS[1]], "scientific_id": rule, "instrument": {"id": rule},
           "validation": {"status": "TECHNICAL_CHECK",
                          "basis": f"a definition by the written form, no expert qualification (PHS-D048); vectors "
                                   f"conformance/word_count.csv sha256:{vectors}"}}
    return [], {_WORDS[0]: {_WORDS[1]: [_WORDS_COLUMN]}}, {_WORDS[1]: one}


def _words_types() -> dict[str, dict[str, str]]:
    return {_WORDS[0]: {_WORDS_COLUMN: "int"}}


def _words_compute(doc: DocumentInput) -> Computed:
    return Computed({}, {_WORDS_COLUMN: shared_annotation.words_by_form(doc.rows[_TOKENS], doc.rows[_UNITS])})


def _words_current(row: Mapping[str, Any], input_sha256: str) -> bool:
    return True                                   # see Layer.every_document: nothing in the row says what it was computed on


def _words_refused() -> str | None:
    bundle = shared_annotation.load()
    return bundle.approval.refusal(bundle.read_instrument(), "word_count")


def _words_release_problems(document_rows: Iterable[Mapping[str, Any]], row_counts: Mapping[tuple[str, str], Mapping[str, int]],
                            documents: Iterable[str]) -> list[str]:
    stated = {row["document_id"]: row[_WORDS_COLUMN] for row in document_rows}
    lacking = sum(1 for d in documents if stated.get(d) is None)
    return [f"{lacking} document(s) have no {_WORDS_COLUMN}"] if lacking else []


WORDS_BY_FORM = Layer("words_by_form", ("word_count",), (), _WORDS, (_TOKENS, _UNITS), _words_spec, _words_types, _words_compute,
                      _words_current, _words_release_problems, reads=("token_id", "form", "unit_id"), standoff=(_WORDS,),
                      refused=_words_refused, unit_reads=("unit_id", "text_type"), every_document=True)


#: in the order they are computed
LAYERS: dict[str, Layer] = {layer.name: layer for layer in (MORPH_POST, LEMMA_L1, VERBAL_COMPLEXES, WORDS_BY_FORM)}


def ordered(names: Iterable[str]) -> list[Layer]:
    wanted = set(names)
    unknown = wanted - set(LAYERS)
    if unknown:
        raise SwitchRefused(f"unknown layer(s): {', '.join(sorted(unknown))}")
    return [layer for name, layer in LAYERS.items() if name in wanted]


def with_after(names: Iterable[str]) -> list[str]:
    """The named layers and those they read."""
    wanted = set(names)
    return [layer.name for layer in ordered(wanted | {a for name in wanted for a in LAYERS[name].after})]


def compute(names: Iterable[str], doc: DocumentInput) -> dict[str, Computed]:
    """The named layers of one document, earlier ones first; a layer a named one comes after is computed too, and not returned."""
    wanted = ordered(names)
    for layer in ordered(with_after(layer.name for layer in wanted)):
        if layer.name not in doc.computed:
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
        return tuple(name for name in LAYERS if self.refusal(name, use) is None)

    def refusal(self, name: str, use: str) -> str | None:
        """Why the layer is off for this use. A layer that reads another one is off where that one is."""
        if (name, use) not in self.on:
            return self.off.get((name, use), f"{name}: {use} is not switched on ({SWITCHES_PATH})")
        for other in LAYERS[name].after:
            if self.refusal(other, use):
                return f"{name}: {use} counts only where {other} is switched on for {use}"
        return None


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
            refused = LAYERS[name].refused()
            if refused:
                off[(name, use)] = f"{name}: {use}: the pinned rules may not be used: {refused}"
                continue
            parts = shared_annotation.load().read_instrument()["components"]
            decided, pinned = entry["components"], {c: parts[c]["sha256"] for c in LAYERS[name].components}
            if decided == pinned:
                on[(name, use)] = entry["decision"]
            else:
                off[(name, use)] = (f"{name}: {use} was decided ({entry['decision']}) for other rule bytes than the pinned ones; "
                                    "it stays off until decided again")
    return Switches(on, off)


__all__ = ["SWITCHES_PATH", "SWITCHES_SCHEMA", "USES", "STATUS", "SwitchRefused", "DocumentInput", "Computed", "Layer", "LAYERS",
           "MORPH_POST", "LEMMA_L1", "VERBAL_COMPLEXES", "WORDS_BY_FORM", "ordered", "with_after", "compute", "Switches", "load_switches"]
