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
    metadata: Mapping[str, Any] = field(default_factory=dict)   # section 3.5 (text 3.3): never part of a part's identity


# section 3.5 (text 3.3): layer metadata a specification MAY give; ``instrument.version`` would enter binds (section 3.3) and is
# not implemented here, so a declared instrument version is refused rather than left out of the identity
LAYER_KEYS = ("version", "status", "pins", "on_document_layers", "inputs", "scope")
METADATA_KEYS = ("area", "scientific_id", "role", "instrument", "validation")
# text 4.0 section 15.4 (R4.5): what a withdrawal does to a column that holds a document id of the corpus, declared in advance
REFERENCE_RULES = ("recompute", "null", "remove_row")
REFERENCE_KEYS = ("table", "layer", "column", "path", "rule")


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

    @property
    def references(self) -> tuple[dict[str, Any], ...]:
        """The declared references (section 15.4(a)): ``{table, layer, column, path, rule}`` each, in declaration order. Empty when
        the specification declares none (a state then reports "references undeclared", never a pass on references)."""
        return tuple({"table": r["table"], "layer": r["layer"], "column": r["column"], "path": list(r.get("path") or []),
                      "rule": r["rule"]} for r in (self.raw.get("references") or ()))

    def sha256(self) -> str:
        return sha256_bytes(canonical(self.raw).encode("utf-8"))

    def to_json(self) -> dict[str, Any]:
        return json.loads(canonical(self.raw))

    def without_layers(self, names: Sequence[str]) -> "CorpusSpec":
        """Section 3.5 (text 3.3): the specification of a release that leaves out stand-off layers of its working state. Refused
        when a left-out layer is a base layer, or when anything kept depends on it by a route of the specification:
        ``inputs``; ``on_document_layers``; a ``pins`` column or a ``version`` meta column lying in it; a cluster, size or meta
        column lying in it. Only CO.PRE.PAN's explicit form (base columns listed) is handled."""
        drop = sorted(set(names))
        if not drop:
            raise SpecError("no layer to leave out")
        owner = {l: t for t in self.tables for l in t.layers}
        problems = []
        for name in drop:
            if name not in self.layers or name not in owner:
                problems.append(f"{name}: no layer of this specification")
            elif owner[name].base == name:
                problems.append(f"{name}: a base layer is never left out")
        if problems:
            raise SpecError("; ".join(problems))
        lying = {c: l for l in drop for c in owner[l].layers[l] if owner[l].name == self.documents_table}
        kept = [l for l in self.layers if l not in drop and l in owner]
        for l in kept:
            spec = self.layers[l]
            problems += [f"{l} takes input from {x}" for x in spec.inputs if x in drop]
            problems += [f"{l} binds on documents layer {x}" for x in spec.on_document_layers if x in drop]
            problems += [f"{l} pins column {c}, which lies in {lying[c]}" for c in spec.pins if c in lying]
            meta = spec.version.get("meta")
            if meta in lying:
                problems.append(f"{l} takes its version from column {meta}, which lies in {lying[meta]}")
        for what, cols in (("cluster", self.cluster), ("size", (self.size,) if self.size else ()), ("meta", self.meta)):
            problems += [f"{what} column {c} lies in {lying[c]}" for c in cols if c in lying]
        if problems:
            raise SpecError("a kept part depends on a left-out layer: " + "; ".join(problems))
        raw = json.loads(canonical(self.raw))
        for t in raw["tables"]:
            if t["base"] not in (t.get("layers") or {}):
                raise SpecError(f"{t['name']}: leaving out layers needs the explicit form (base columns listed)")
            t["layers"] = {k: v for k, v in t["layers"].items() if k not in drop}
        if raw.get("references"):                      # a reference into a left-out layer has nothing to check in this release
            kept_refs = [r for r in raw["references"] if r["layer"] not in drop]
            if kept_refs:
                raw["references"] = kept_refs
            else:
                del raw["references"]
        raw["layers"] = {k: v for k, v in raw["layers"].items() if k not in drop}
        raw["name"] = f"{raw['name']}+without={','.join(drop)}"
        return load(raw)

    def without_tables(self, names: Sequence[str]) -> "CorpusSpec":
        """The specification of a release that leaves out whole tables of its working state (a linguistic layer that is not complete or
        not switched on for releases). Refused for the documents table and when a kept layer takes input from, or binds on, a left-out one."""
        drop = sorted(set(names))
        unknown = [n for n in drop if n not in {t.name for t in self.tables}]
        if not drop or unknown:
            raise SpecError(f"no table(s) to leave out: {unknown or 'none named'}")
        if self.documents_table in drop:
            raise SpecError("the documents table is never left out")
        raw = json.loads(canonical(self.raw))
        gone = {l for t in self.tables if t.name in drop for l in t.layers} - {l for t in self.tables if t.name not in drop for l in t.layers}
        raw["tables"] = [t for t in raw["tables"] if t["name"] not in drop]
        raw["layers"] = {k: v for k, v in raw["layers"].items() if k not in gone}
        problems = [f"{k} depends on {x}" for k, v in raw["layers"].items()
                    for x in (*v.get("inputs", ()), *v.get("on_document_layers", ())) if x in gone]
        if problems:
            raise SpecError("a kept part depends on a left-out table: " + "; ".join(problems))
        if raw.get("references"):
            raw["references"] = [r for r in raw["references"] if r["table"] not in drop]
            if not raw["references"]:
                del raw["references"]
        raw["name"] = f"{raw['name']}+without-tables={','.join(drop)}"
        return load(raw)


def load(raw: Mapping[str, Any], *, columns: Mapping[str, Sequence[str]] | None = None) -> CorpusSpec:
    """Validate and load a spec; anything unknown or inconsistent is refused.

    Two forms are read. CO.PRE.PAN's explicit form lists the base layer's columns under ``layers``. The section 11 form (as in
    the conformance reader vector) lists only stand-off layers and their patterns; the base layer holds every other column, so
    its columns are taken from ``columns`` (``{table: [column, ...]}``, the document column excluded), and a layer without a
    ``status`` is ``PRODUCTION`` (both defaults: section 11, revision 3.1).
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
            unknown = set(spec) - set(LAYER_KEYS) - set(METADATA_KEYS)
            if unknown:
                raise SpecError(f"{name}: unknown layer field(s) {sorted(unknown)}")
            metadata = {k: spec[k] for k in METADATA_KEYS if k in spec}
            instrument = metadata.get("instrument")
            if instrument is not None:
                if not isinstance(instrument, Mapping) or not str(instrument.get("id") or "").strip() or set(instrument) - {"id", "version"}:
                    raise SpecError(f"{name}: instrument is {{id, version?}}")
                if "version" in instrument:
                    raise SpecError(f"{name}: a declared instrument version (binds.instrument, section 3.3) is not implemented here")
            validation = metadata.get("validation")
            if validation is not None and (not isinstance(validation, Mapping) or set(validation) - {"status", "basis"}
                                           or not str(validation.get("status") or "").strip()):
                raise SpecError(f"{name}: validation is {{status, basis}}")
            for k in ("area", "scientific_id", "role"):
                if k in metadata and not (isinstance(metadata[k], str) and metadata[k].strip()):
                    raise SpecError(f"{name}: {k} is a non-empty string")
            layers[name] = LayerSpec(name, dict(version), spec["status"], tuple(spec.get("pins", ())),
                                     tuple(spec.get("on_document_layers", ())), tuple(spec.get("inputs", ())), scope, metadata)
        tables = []
        seen_layers: dict[str, str] = {}
        spread: set[str] = set()          # layers first met as the base layer of a document table: such a one may lie in further ones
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
                # one layer may be the parts of one annotation spread over tables (the radio's ``vc``), only as the base layer of each
                own_base = layer == t["base"] and t["kind"] != "corpus_scoped" and t["name"] != raw.get("documents_table", "documents")
                if layer in seen_layers and not (own_base and layer in spread):
                    raise SpecError(f"layer {layer!r} is used by {seen_layers[layer]} and {t['name']}: one layer, one table "
                                    "(but for the base layer of several document tables)")
                if own_base and layer not in seen_layers:
                    spread.add(layer)
                seen_layers.setdefault(layer, t["name"])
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
    _check_references(spec, raw.get("references"))
    for layer in spec.layers.values():
        for other in layer.on_document_layers:
            if spec.layers.get(other) is None or seen_layers.get(other) != spec.documents_table:
                raise SpecError(f"{layer.name}: on_document_layers names {other!r}, which is no layer of the documents table")
    return spec


def _check_references(spec: CorpusSpec, references: Any) -> None:
    """Section 15.4(a): ``references`` is optional; each entry names a column of a layer of the specification and a rule of
    ``REFERENCE_RULES``. Any other rule, an unknown key, a table, layer or column the specification does not have, a non-string
    path step, or the same (table, layer, column, path) declared twice refuses the specification."""
    if references is None:
        return
    if not isinstance(references, list):
        raise SpecError("references is a list")
    seen: set[tuple[Any, ...]] = set()
    for r in references:
        if not isinstance(r, Mapping) or set(r) - set(REFERENCE_KEYS):
            raise SpecError(f"reference {r!r}: an object with {REFERENCE_KEYS}")
        if r.get("rule") not in REFERENCE_RULES:
            raise SpecError(f"reference {dict(r)}: rule is one of {REFERENCE_RULES}")
        for key in ("table", "layer", "column"):
            if not isinstance(r.get(key), str) or not r[key]:
                raise SpecError(f"reference {dict(r)}: {key} is a non-empty string")
        path = r.get("path") or []
        if not isinstance(path, list) or not all(isinstance(s, str) and s for s in path):
            raise SpecError(f"reference {dict(r)}: path is a list of non-empty strings")
        try:
            table = spec.table(r["table"])
        except SpecError:
            raise SpecError(f"reference {dict(r)}: the specification has no table {r['table']!r}") from None
        if r["layer"] not in table.layers or r["column"] not in table.layers[r["layer"]]:
            raise SpecError(f"reference {dict(r)}: {r['table']}/{r['layer']} has no column {r['column']!r}")
        key = (r["table"], r["layer"], r["column"], tuple(path))
        if key in seen:
            raise SpecError(f"reference {dict(r)} is declared twice")
        seen.add(key)


def load_file(path) -> CorpusSpec:
    with open(path, encoding="utf-8") as handle:
        return load(json.load(handle))


__all__ = ["CorpusSpec", "TableSpec", "LayerSpec", "SpecError", "load", "load_file", "KINDS", "STATUSES"]
