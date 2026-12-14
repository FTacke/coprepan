"""The corpus specification (``CORPUS_SPEC.json``, contract section 11): tables, layers, anchors, versions, pins, cluster key.

The spec is data. Its identity is the SHA-256 of its canonical JSON (``spec_sha256``), which every frozen state records.

One proposed extension, marked as such until the joint contract has it (CO.PRE.PAN handover 5, point P-A): a table of kind
``corpus_scoped``. Its parts are keyed by a ``group_column`` (e.g. an acquisition run), not by a member document: the rows say
something about the corpus state (the processing decisions of every fetch, members or not). Such a table never enters the
membership checks of section 8 and is left out of any external package unless cleared (section 10).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from .identity import canonical, sha256_bytes

KINDS = ("release_wide", "per_document", "corpus_scoped")
STATUSES = ("PRODUCTION", "ACCEPTED_WITH_LIMITATION", "PROVISIONAL")
SCOPES = ("document", "release")
_NAME = re.compile(r"[a-z][a-z0-9_]*")


class SpecError(ValueError):
    pass


@dataclass(frozen=True)
class TableSpec:
    name: str
    kind: str
    base: str
    doc_column: str
    layers: Mapping[str, tuple[str, ...]]
    anchor: tuple[str, ...] | None = None          # None: (document_id, row_ix); else the natural key columns
    group_column: str | None = None                  # corpus_scoped only
    layer_patterns: Mapping[str, str] = field(default_factory=dict)

    def layer_of(self, column: str) -> str:
        """Section 11: a column belongs to the stand-off layer that lists it or whose pattern matches it, else to the base."""
        for layer, cols in self.layers.items():
            if layer != self.base and column in cols:
                return layer
        for layer, pattern in self.layer_patterns.items():
            if re.fullmatch(pattern, column):
                return layer
        return self.base

    def split(self, rows: list[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        """Whole rows (the source's form, without the document column) -> rows per layer; a stand-off layer on a natural key
        carries the key."""
        out: dict[str, list[dict[str, Any]]] = {}
        for layer in self.layers:
            cols = self.layer_columns(layer)
            out[layer] = [{c: r.get(c) for c in cols} for r in rows]
        return out

    def columns(self) -> list[str]:
        out: list[str] = []
        for cols in self.layers.values():
            out += [c for c in cols if c not in out]
        return out

    def layer_columns(self, layer: str) -> list[str]:
        """The columns a part of ``layer`` holds: its own and, for a stand-off layer on a natural key, the key."""
        cols = list(self.layers[layer])
        if layer != self.base and self.anchor:
            cols = list(self.anchor) + [c for c in cols if c not in self.anchor]
        return cols


@dataclass(frozen=True)
class LayerSpec:
    name: str
    version: Mapping[str, str]                        # {"constant": v} or {"meta": documents column}
    status: str
    pins: tuple[str, ...] = ()
    on_document_layers: tuple[str, ...] = ()
    inputs: tuple[str, ...] = ()
    scope: str = "document"


@dataclass(frozen=True)
class CorpusSpec:
    corpus: str
    name: str
    tables: tuple[TableSpec, ...]
    layers: Mapping[str, LayerSpec]
    documents_table: str = "documents"
    cluster: tuple[str, ...] = ()
    cluster_null: str = "unknown"
    size: str | None = None
    size_per_segment: int = 0
    rows_per_segment: int = 0
    compact_tables: tuple[str, ...] = ()
    meta: tuple[str, ...] = ()
    raw: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def table(self, name: str) -> TableSpec:
        for t in self.tables:
            if t.name == name:
                return t
        raise SpecError(f"no table {name!r} in {self.name}")

    def sha256(self) -> str:
        return sha256_bytes(canonical(self.raw).encode("utf-8"))

    def to_json(self) -> dict[str, Any]:
        return json.loads(canonical(self.raw))


def load(raw: Mapping[str, Any], *, columns: Mapping[str, Sequence[str]] | None = None) -> CorpusSpec:
    """Validate and load a spec; anything unknown or inconsistent is refused.

    Two forms are read. CO.PRE.PAN's explicit form lists the base layer's columns under ``layers``. The section 11 form (as in
    the conformance reader vector) lists only stand-off layers and their patterns; the base layer holds every other column, so
    its columns are taken from ``columns`` (``{table: [column, ...]}``, the document column excluded), and a layer without a
    ``status`` is ``PRODUCTION`` (the default of the CO.RA.PAN prototype; the contract text does not state one -- asked).
    The identity (``sha256``) is that of the specification as given, either way."""
    raw = json.loads(canonical(raw))       # a canonical copy: what is hashed is what is used
    try:
        layers = {}
        for name, spec in raw["layers"].items():
            if not _NAME.fullmatch(name):
                raise SpecError(f"layer name {name!r}")
            version = spec["version"]
            if set(version) not in ({"constant"}, {"meta"}):
                raise SpecError(f"{name}: version is {{constant}} or {{meta}}")
            spec = {**spec, "status": spec.get("status", "PRODUCTION")}
            if spec["status"] not in STATUSES:
                raise SpecError(f"{name}: status {spec['status']!r}")
            scope = spec.get("scope", "document")
            if scope not in SCOPES:
                raise SpecError(f"{name}: scope {scope!r}")
            layers[name] = LayerSpec(name, dict(version), spec["status"], tuple(spec.get("pins", ())),
                                     tuple(spec.get("on_document_layers", ())), tuple(spec.get("inputs", ())), scope)
        tables = []
        seen_layers: dict[str, str] = {}
        for t in raw["tables"]:
            if t["kind"] not in KINDS:
                raise SpecError(f"{t['name']}: kind {t['kind']!r}")
            t = {**t, "layers": dict(t.get("layers") or {})}
            patterns = dict(t.get("layer_patterns") or {})
            if t["base"] not in t["layers"]:
                if columns is None or t["name"] not in columns:
                    raise SpecError(f"{t['name']}: the base layer {t['base']!r} lists no columns; pass the table's columns")
                standoff = {c for cols in t["layers"].values() for c in cols}
                t["layers"] = {t["base"]: [c for c in columns[t["name"]] if c not in standoff and c != t["doc_column"]
                                           and not any(re.fullmatch(p, c) for p in patterns.values())], **t["layers"]}
                for layer, pattern in patterns.items():
                    t["layers"].setdefault(layer, [c for c in columns[t["name"]] if re.fullmatch(pattern, c)])
            elif patterns:
                raise SpecError(f"{t['name']}: layer_patterns need the section 11 form (base columns implicit)")
            for layer in t["layers"]:
                if layer not in layers:
                    raise SpecError(f"{t['name']}: layer {layer!r} is not declared")
                if layer in seen_layers:
                    raise SpecError(f"layer {layer!r} is used by {seen_layers[layer]} and {t['name']}: one layer, one table")
                seen_layers[layer] = t["name"]
            anchor = tuple(t["anchor"]) if t.get("anchor") else None
            if anchor and not set(anchor) <= set(t["layers"][t["base"]]):
                raise SpecError(f"{t['name']}: the anchor {anchor} is not in the base layer")
            if t["kind"] == "corpus_scoped" and not t.get("group_column"):
                raise SpecError(f"{t['name']}: a corpus_scoped table names its group_column")
            tables.append(TableSpec(t["name"], t["kind"], t["base"], t["doc_column"],
                                    {k: tuple(v) for k, v in t["layers"].items()}, anchor, t.get("group_column"), patterns))
        spec = CorpusSpec(raw["corpus"], raw["name"], tuple(tables), layers, raw.get("documents_table", "documents"),
                          tuple(raw.get("cluster", ())), raw.get("cluster_null", "unknown"), raw.get("size"),
                          int(raw.get("size_per_segment", 0)), int(raw.get("rows_per_segment", 0)),
                          tuple(raw.get("compact_tables", ())), tuple(raw.get("meta", ())), raw)
    except KeyError as missing:
        raise SpecError(f"spec field missing: {missing}") from None
    docs = spec.table(spec.documents_table)
    if docs.kind != "release_wide":
        raise SpecError("the documents table is release_wide")
    for layer in spec.layers.values():
        for other in layer.on_document_layers:
            if spec.layers.get(other) is None or seen_layers.get(other) != spec.documents_table:
                raise SpecError(f"{layer.name}: on_document_layers names {other!r}, which is no layer of the documents table")
    return spec


def load_file(path) -> CorpusSpec:
    with open(path, encoding="utf-8") as handle:
        return load(json.load(handle))


__all__ = ["CorpusSpec", "TableSpec", "LayerSpec", "SpecError", "load", "load_file", "KINDS", "STATUSES"]
