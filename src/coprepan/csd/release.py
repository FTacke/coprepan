"""Freezing a binding (contract sections 7 and 8) -- CO.PRE.PAN's implementation.

``freeze`` validates a complete binding fail-closed and writes ``releases/<state_id>/``: ``CSD_RELEASE.json``, ``SEGMENTS.parquet``,
``PARTS.parquet``, ``DOCUMENTS.parquet`` and (proposed extension, ``corpus_scoped`` tables) ``GROUPS.parquet``.

Two kinds (section 2): ``release`` (publishable; a ``PROVISIONAL`` layer is refused) and ``working_state`` (development and
qualification states). **CO.PRE.PAN has no frozen scientific release and no decision to make one: this module is called with
``working_state`` only in this run.** A ``release`` freeze additionally needs a decision reference, so that it cannot be made by
accident.

A CO.PRE.PAN ``release`` holds no country above the ceiling of a quarter (CPD-0092, CPD-0095): ``freeze_release`` cuts the
members named to it and ``freeze`` refuses a release that exceeds it (``quarter_ceiling``). Working states are not judged.

``binding_of`` reads a frozen state's binding back (for a delta: every document not changed keeps exactly its parts).
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Iterable, Mapping, Sequence

from . import CONTRACT_REVISION, CONTRACT_REVISION_REFERENCES, HOLDING, READABLE_REVISIONS
from .identity import canonical, membership_sha256, sha256_bytes, sha256_file, types_sha256
from .spec import CorpusSpec
from .store import FORMAT, IMPLEMENTATION, Store, StoreError, utc_now, write_json_once

KINDS = ("release", "working_state")
# the version of the freeze's section 8 validation; a carried validation record names it, and a carry under another version
# is refused (the caller then validates in full)
FREEZE_VALIDATOR = "coprepan-csd-freeze-validation/1"


class FreezeRefused(ValueError):
    pass


def _write_parquet(path, columns: Mapping[str, list[Any]], schema) -> dict[str, Any]:
    """Write one binding file; its section 7 ``binding`` entry ``{file, rows, sha256}``."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    tmp = path.with_suffix(".parquet.tmp")
    table = pa.table(columns, schema=schema)
    pq.write_table(table, tmp, compression="zstd", compression_level=9)
    os.replace(tmp, path)
    os.chmod(path, 0o444)
    return {"file": path.name, "rows": table.num_rows, "sha256": sha256_file(path)}


# section 7 (text 3.3, named 2026-12-15): the binding files a v1 release names under ``binding``
BINDING_NAMES = ("SEGMENTS", "PARTS", "DOCUMENTS")
# entries this reader knows: the three of section 7 and GROUPS (corpus_scoped tables, section 14 point 6, revision 4); a reader
# refuses a release with any other entry (section 7, text 3.3 at 6e1beef88)
KNOWN_BINDING_NAMES = (*BINDING_NAMES, "GROUPS")
OWN_CORPUS = "coprepan"


def binding_entries(man: Mapping[str, Any]) -> tuple[dict[str, dict[str, Any]], str | None]:
    """``{file: {sha256, rows}}`` of a release's binding files, and a label: ``None`` for the named section 7 form
    (``binding {NAME: {file, rows, sha256}}``), ``"pre-naming"`` for this corpus's own earlier ``binding_files {file: sha256}``
    (rows then unknown; allowed only for a corpus's own stores frozen before the names were fixed). Anything else is refused:
    a v1 release without ``binding`` cannot be read."""
    named = man.get("binding")
    if isinstance(named, dict):
        missing = [n for n in BINDING_NAMES if not isinstance(named.get(n), dict)]
        if missing:
            raise StoreError(f"the manifest's binding lacks {', '.join(missing)} (section 7)")
        unknown = sorted(n for n in named if n not in KNOWN_BINDING_NAMES)
        if unknown:
            raise StoreError(f"the manifest's binding names an entry this reader does not know: {', '.join(unknown)} (section 7)")
        out: dict[str, dict[str, Any]] = {}
        for name, e in named.items():
            f = e.get("file") if isinstance(e, dict) else None
            if (not isinstance(f, str) or not f or "/" in f or "\\" in f or not isinstance(e.get("sha256"), str)
                    or not isinstance(e.get("rows"), int) or isinstance(e.get("rows"), bool)):
                raise StoreError(f"the manifest's binding entry {name} is not {{file, rows, sha256}} (section 7)")
            out[f] = {"sha256": e["sha256"], "rows": e["rows"]}
        return out, None
    legacy = man.get("binding_files")
    if (isinstance(legacy, dict) and legacy and man.get("corpus") == OWN_CORPUS
            and str(man.get("implementation") or "").startswith("coprepan-csd/")):
        return {f: {"sha256": s, "rows": None} for f, s in legacy.items()}, "pre-naming"
    raise StoreError("the manifest has no binding (section 7: a v1 release without binding is refused)")


def check_binding_file(d, file: str, entry: Mapping[str, Any]) -> str | None:
    """Section 7: a binding file's SHA-256 and row count, checked before it is read. A problem, or ``None``."""
    import pyarrow.parquet as pq

    path = d / file
    if not path.is_file():
        return f"{file} is missing"
    if sha256_file(path) != entry["sha256"]:
        return f"{file} does not match its manifest (sha256)"
    if entry.get("rows") is not None and pq.read_metadata(path).num_rows != entry["rows"]:
        return f"{file} does not match its manifest (rows)"
    return None


def check_continuation(store: Store, previous: str, spec: CorpusSpec, spec_change: Mapping[str, Any] | None = None) -> None:
    """A state continued from ``previous`` (an intake, a layer revision, a release frozen from a working state) carries the
    previous state's parts, which were bound under that state's specification; it continues under the same specification. A
    changed specification is a step of its own, never a side effect of an intake: it is declared (``spec_change`` naming the
    previous specification's ``from_spec_sha256`` and its ``reason``) and recorded in the new manifest (CO.RA.PAN's chain
    defect of 2026-12-14, checked here)."""
    had = manifest(store, previous)["corpus_spec"]["sha256"]
    if spec_change is not None:
        if spec_change.get("from_spec_sha256") != had or not str(spec_change.get("reason") or "").strip():
            raise FreezeRefused(f"a declared specification change must name {previous}'s specification {had[:12]} and a reason")
        if had == spec.sha256():
            raise FreezeRefused("a specification change was declared, but the specification is unchanged")
        return
    if had != spec.sha256():
        raise FreezeRefused(f"{previous} was frozen under specification {had[:12]}, not {spec.sha256()[:12]}; a chain continues "
                            "under its previous state's own specification unless a change is declared")


# contract section 10: the only manifest fields of a PACKAGED or MINIMISED package that are the package's own
# (``binding_files`` is the earlier form of ``binding`` that section 7 still lets a reader accept)
PACKAGE_OWN_FIELDS = ("binding", "binding_files", "registry_head", "package_derivation")
# what the package computes from its own store and must arrive at the release's value: a difference means it does not hold
# the release's content, and it is refused rather than overwritten
_PACKAGE_COMPUTED_FIELDS = ("format", "contract_revision", "corpus", "release_id", "freeze_kind", "corpus_spec",
                            "corpus_spec_file_sha256", "types_sha256", "types_file_sha256", "types", "membership_sha256",
                            "documents", "groups")


def release_fields_differing(package: Mapping[str, Any], release: Mapping[str, Any]) -> list[str]:
    """The manifest fields a PACKAGED or MINIMISED package must take unchanged from its release and does not (section 10)."""
    absent = object()
    return sorted(k for k in set(package) | set(release)
                  if k not in PACKAGE_OWN_FIELDS and package.get(k, absent) != release.get(k, absent))


def _packaged_manifest(own: Mapping[str, Any], release: Mapping[str, Any]) -> dict[str, Any]:
    """The manifest of a PACKAGED or MINIMISED package: the release's fields, with the package's binding, registry head and
    derivation. ``frozen_utc``, ``seconds``, ``statistics`` and ``implementation`` therefore describe the release, not the
    packaging run."""
    if (own.get("package_derivation") or {}).get("kind") not in ("PACKAGED", "MINIMISED"):
        raise FreezeRefused("only a PACKAGED or MINIMISED package carries its release's manifest")
    differing = [k for k in _PACKAGE_COMPUTED_FIELDS if k in release and own.get(k) != release[k]]
    if {l: v["versions"] for l, v in own["layers"].items()} != {l: v["versions"] for l, v in release["layers"].items()}:
        differing.append("layers")
    if set(own["tables"]) != set(release["tables"]):
        differing.append("tables")
    if differing:
        raise FreezeRefused(f"package: it does not hold the release's {', '.join(differing)}")
    return {**{k: v for k, v in release.items() if k not in PACKAGE_OWN_FIELDS},
            **{k: own[k] for k in PACKAGE_OWN_FIELDS if k in own}}


def _release_decision(readings: Mapping[str, Any] | None) -> Mapping[str, Any]:
    """Section 6.5 (text revision 3.3): the decision is ``readings.release_decision = {id, by, at}``."""
    rd = (readings or {}).get("release_decision") or {}
    if not isinstance(rd, Mapping) or not all(str(rd.get(k) or "").strip() for k in ("id", "by", "at")):
        raise FreezeRefused("a release is frozen only under a recorded release decision (readings.release_decision: id, by, at)")
    return rd


def freeze(store: Store, spec: CorpusSpec, *, state_id: str, kind: str, documents: Sequence[str], cluster_of: Mapping[str, str],
           binding: Mapping[tuple[str, str, str], str], groups: Mapping[str, Sequence[str]] | None = None,
           previous: str | None = None, provenance: Mapping[str, Any] | None = None, readings: Mapping[str, Any] | None = None,
           decision: str | None = None, package_derivation: Mapping[str, Any] | None = None,
           spec_change: Mapping[str, Any] | None = None, catalogue=None, locate=None,
           carried: Mapping[tuple[str, str, str], tuple[str, str, str, str, int]] | None = None,
           carried_pins: Mapping[str, str] | None = None, catalogue_entries=None, parts_count=None,
           release_manifest: Mapping[str, Any] | None = None, ceiling_words: int | None = None) -> dict[str, Any]:
    """``ceiling_words``: only tightens the binding ceiling of a press release (``quarter_ceiling``).

    ``release_manifest``: the source release's manifest, passed by the packager for a PACKAGED or MINIMISED package; the
    manifest written is then the release's with this store's binding, registry head and ``package_derivation``.

    ``catalogue`` (segment -> its parts, binds restored) and ``locate`` (part id -> (segment, row_start, rows) of the newest
    available location) default to the store's own readers, which read the catalogue of every segment the binding touches. A
    caller that keeps them (the incremental work index, ``press_incremental``) passes its own; the checks are the same.

    ``carried`` (incremental validation): binding entries validated by this freeze's checks in a predecessor state, as
    ``(table, layer, key) -> (part id, segment, layer_version, status, rows)``. An entry is taken from it, without its catalogue
    entry, only if the same key binds the same part at the same location now, and only for a document or group ALL of whose
    entries are carried that way -- anything else about the key (a new, changed or relocated part) re-validates the whole key
    against the catalogue, and so does a key that lost an entry. The caller passes ``carried`` only from a predecessor whose
    validation record it has proven (that state's manifest, the stored binding's digest) and ``carried_pins``, the record's
    ``validator``, ``spec_sha256`` and ``types_sha256``: unless all three are this freeze's own, nothing is carried (a full
    validation, ``freeze_validation.fallback`` says why). Without ``carried`` the freeze validates every entry (the reference
    path). Rules that do not need a catalogue entry (membership,
    withdrawal, groups, rule 6 on the carried status) run on every entry either way. ``catalogue_entries(segment, part ids)``
    and ``parts_count(segment)`` read only what is needed; they default to ``catalogue``."""
    store._require_own_store()                          # before the first file of the state is written
    import pyarrow as pa

    started = time.perf_counter()
    catalogue = catalogue or store.catalogue_parts
    locate = locate or store.current_location
    if catalogue_entries is None:
        def catalogue_entries(seg, pids):
            return [p for p in catalogue(seg) if p["part_id"] in pids]
    if parts_count is None:
        def parts_count(seg):
            return len(catalogue(seg))
    if kind not in KINDS:
        raise FreezeRefused(f"kind {kind!r}")
    if kind == "release":
        rd = _release_decision(readings)
        if decision is not None and decision != rd["id"]:
            raise FreezeRefused("decision and readings.release_decision.id differ")
        decision = rd["id"]
    target = store.release_dir(state_id)
    if target.exists() and state_id not in recorded_manifests(store):
        # an earlier freeze of this id stopped before its RELEASE event (killed, crashed, disk error): the id was never registered,
        # so freezing it again does not freeze an id twice (section 7). Its directory is set aside, never deleted.
        set_aside_unfinished(store, state_id)
    if target.exists() or state_id in store.states():
        raise FreezeRefused(f"{state_id} is already frozen in this store (section 7)")
    if state_id in recorded_manifests(store):
        # a state whose directory was retired (``retention``) is still registered: an id is never frozen twice in one store (section 7)
        raise FreezeRefused(f"{state_id} is registered in this store (its directory was retired): an id is never frozen twice (section 7)")
    if previous is not None and previous not in store.states() and package_derivation is None:
        # a package's manifest keeps the release's own previous_release, which lives in the source store (section 10)
        raise FreezeRefused(f"previous state {previous} is not frozen in this store")
    if spec_change is not None and previous is None:
        raise FreezeRefused("a specification change is declared against a previous state")
    if previous is not None and package_derivation is None:
        check_continuation(store, previous, spec, spec_change)
    if spec_change is not None:
        provenance = {**(provenance or {}), "spec_change": {**dict(spec_change), "to_spec_sha256": spec.sha256()}}
    if len(set(documents)) != len(documents):
        raise FreezeRefused("a document is listed twice")
    groups = {t: list(v) for t, v in (groups or {}).items()}
    for t, keys in groups.items():                                                 # revision 4 candidate, R4.2: unique
        if len(set(keys)) != len(keys):
            raise FreezeRefused(f"{t}: a group key is listed twice")
    members = set(documents)
    withdrawn = sorted(members & set(store.withdrawn()))
    if withdrawn:                                                                   # section 6.3
        raise FreezeRefused(f"{len(withdrawn)} withdrawn document(s) cannot be bound, e.g. {withdrawn[0]}")
    tables = {t.name: t for t in spec.tables}
    problems: list[str] = []

    # bound parts, their current locations and catalogue entries
    by_segment: dict[str, list[tuple[str, str, str, str]]] = {}
    for (table, layer, key), pid in binding.items():
        if table not in tables or layer not in tables[table].layers:
            problems.append(f"binding names {table}/{layer}, which the spec does not have")
            continue
        if tables[table].kind == "corpus_scoped":
            if key not in groups.get(table, ()):
                problems.append(f"{table}/{layer}: group {key} is bound but not listed")
        elif key not in members:
            problems.append(f"{table}/{layer}: {key} is bound but not a member")
        try:
            seg, _start, _rows = locate(pid)
        except StoreError as error:
            problems.append(str(error))
            continue
        by_segment.setdefault(seg, []).append((table, layer, key, pid))
    if problems:
        raise FreezeRefused("; ".join(problems[:10]))
    entry: dict[str, dict[str, Any]] = {}
    seg_parts_count: dict[str, int] = {}
    # incremental validation: a key (document, or group of a corpus_scoped table) is carried only if every one of its entries
    # binds the predecessor's part at the predecessor's location
    def kkey(table, key):
        return ("group", table, key) if tables[table].kind == "corpus_scoped" else ("document", key)

    carry_ok: set[tuple] = set()
    fallback = None
    if carried is not None:
        # the predecessor's validation must have been made under this validator, specification and (bound) types
        types_now = store.types()
        tset = sorted({t for t, _l, _k in binding if t in tables})
        pins_now = {"validator": FREEZE_VALIDATOR, "spec_sha256": spec.sha256(),
                    "types_sha256": types_sha256({t: {c: types_now.get(t, {}).get(c) for c in tables[t].columns()} for t in tset})}
        differs = sorted(k for k, v in pins_now.items() if (carried_pins or {}).get(k) != v)
        if differs:
            fallback = "predecessor validated under another " + ", ".join(differs)
            carried = None
    if carried is not None:
        located = {pid: seg for seg, bound in by_segment.items() for _t, _l, _k, pid in bound}
        broken: set[tuple] = set()
        for (table, layer, key), pid in binding.items():
            c = carried.get((table, layer, key))
            if c is None or c[0] != pid or c[1] != located[pid]:
                broken.add(kkey(table, key))
        for (table, layer, key) in carried:                # an entry the key lost (its dependants are checked again)
            if (table, layer, key) not in binding and table in tables:
                broken.add(kkey(table, key))
        carry_ok = {kkey(t, k) for (t, _l, k) in binding} - broken
    validated: list[tuple[tuple[str, str, str], str]] = []
    for (table, layer, key), pid in binding.items():
        if kkey(table, key) in carry_ok:
            _p, _s, version, status, rows = carried[(table, layer, key)]
            entry[pid] = {"part_id": pid, "document_id": key, "rows": rows, "binds": {"layer_version": version, "status": status}}
        else:
            validated.append(((table, layer, key), pid))
    if carried is None:
        for seg in by_segment:                                     # the reference path: every catalogue read whole
            parts = catalogue(seg)
            seg_parts_count[seg] = len(parts)
            wanted = {pid for _t, _l, _k, pid in by_segment[seg]}
            for p in parts:
                if p["part_id"] in wanted:
                    entry[p["part_id"]] = p
    else:
        need: dict[str, set[str]] = {}
        for (_t, _l, _k), pid in validated:
            need.setdefault(located[pid], set()).add(pid)
        for seg in by_segment:
            seg_parts_count[seg] = parts_count(seg)
            if seg in need:
                for p in catalogue_entries(seg, need[seg]):
                    entry[p["part_id"]] = p
        lacking = [pid for _k, pid in validated if pid not in entry]
        if lacking:
            raise FreezeRefused(f"{len(lacking)} bound part(s) not in their segment's catalogue, e.g. {lacking[0]}")
    validation = {"validator": FREEZE_VALIDATOR, "mode": "full" if carried is None else "incremental",
                  "entries_carried": len(binding) - len(validated), "entries_validated": len(validated),
                  **({"fallback": fallback} if fallback else {})}
    # section 8 validation
    dtable = spec.documents_table
    for doc in documents:
        if (dtable, spec.table(dtable).base, doc) not in binding:
            problems.append(f"{doc}: member without its documents base part")
    if kind == "release":                                                           # rule 6, on every entry
        for (table, layer, key), pid in binding.items():
            if entry[pid]["binds"].get("status") == "PROVISIONAL":
                problems.append(f"{table}/{layer}/{key}: PROVISIONAL layer in a release")
    for (table, layer, key), pid in validated:
        t, lspec, e = tables[table], spec.layers[layer], entry[pid]
        if e["document_id"] != key:
            problems.append(f"{pid}: catalogued for {e['document_id']}, bound for {key}")
        if layer != t.base:                                                         # rule 2
            base = binding.get((table, t.base, key))
            if e.get("anchor") != base:
                problems.append(f"{table}/{layer}/{key}: anchors on {e.get('anchor')}, the bound base part is {base}")
        for other in lspec.on_document_layers:                                     # rule 3
            if e["binds"].get(f"on:{other}") != binding.get((dtable, other, key)):
                problems.append(f"{table}/{layer}/{key}: computed on another {other} reading than the one bound")
    pins_seen: dict[tuple[str, str], set[str]] = {}
    for (table, layer, key), pid in validated:                                      # rule 4 (a key is validated whole)
        if tables[table].kind == "corpus_scoped":
            continue
        for pin in spec.layers[layer].pins:
            pins_seen.setdefault((key, pin), set()).add(canonical(entry[pid]["binds"].get(pin)))
    for (key, pin), values in pins_seen.items():
        if len(values) > 1:
            problems.append(f"{key}: pin {pin} has {len(values)} values across its parts")
    if kind == "release" and spec.corpus == OWN_CORPUS and not problems:          # CPD-0095: whoever calls, packages included
        from . import quarter_ceiling

        problems += quarter_ceiling.release_problems(store, spec, binding, documents, ceiling_words=ceiling_words)
    # rule 1 (a (table, layer, document) bound twice) and rule 5 (two versions of a layer for one document) cannot occur in a
    # mapping keyed by (table, layer, document); a binding assembled from lists is checked by ``assemble``.
    if kind == "release" and package_derivation is None and spec.corpus == OWN_CORPUS and not problems:
        from .. import linguistic_layers as LL

        if {(t, l) for t, l, _k in binding} & {key for layer in LL.LAYERS.values() for key in layer.keys}:
            from .linguistic import bound_problems                  # a linguistic layer goes in complete or not at all

            problems += bound_problems(store, spec, binding, documents)
    if problems:
        raise FreezeRefused(f"{len(problems)} problem(s): " + "; ".join(problems[:10]))

    # binding files
    target.mkdir(parents=True)
    seg_rows, part_rows = [], {"table": [], "layer": [], "segment": [], "document_id": [], "part_id": []}
    layer_versions: dict[str, set[str]] = {}
    for seg, bound in sorted(by_segment.items()):
        mode = "ALL" if len(bound) == seg_parts_count[seg] else "PARTIAL"
        groups_v: dict[tuple[str, str], list[int]] = {}
        # a PARTIAL segment's parts are listed in a canonical order (table, layer, key): the same binding gives the same
        # PARTS bytes whatever order the caller assembled it in (a set's order changes between processes)
        for table, layer, key, pid in (sorted(bound) if mode == "PARTIAL" else bound):
            e = entry[pid]
            k = (str(e["binds"]["layer_version"]), e["binds"]["status"])
            g = groups_v.setdefault(k, [0, 0])
            g[0] += 1
            g[1] += int(e["rows"])
            layer_versions.setdefault(layer, set()).add(k[0])
            if mode == "PARTIAL":
                for name, value in zip(part_rows, (table, layer, seg, key, pid)):
                    part_rows[name].append(value)
        for (version, status), (n, rows) in sorted(groups_v.items()):
            seg_rows.append({"table": bound[0][0], "layer": bound[0][1], "segment": seg, "mode": mode, "parts": n, "rows": rows,
                             "layer_version": version, "status": status})
    s = pa.string()
    files = {}      # NAME -> {file, rows, sha256}: the manifest's section 7 binding
    files["SEGMENTS"] = _write_parquet(target / "SEGMENTS.parquet", {k: [r[k] for r in seg_rows] for k in (
        "table", "layer", "segment", "mode", "parts", "rows", "layer_version", "status")}, pa.schema([
            ("table", s), ("layer", s), ("segment", s), ("mode", s), ("parts", pa.int64()), ("rows", pa.int64()),
            ("layer_version", s), ("status", s)]))
    files["PARTS"] = _write_parquet(target / "PARTS.parquet", part_rows, pa.schema(
        [("table", s), ("layer", s), ("segment", s), ("document_id", s), ("part_id", s)]))
    files["DOCUMENTS"] = _write_parquet(target / "DOCUMENTS.parquet", {
        "document_id": list(documents), "doc_order": list(range(len(documents))), "cluster": [cluster_of[d] for d in documents]},
        pa.schema([("document_id", s), ("doc_order", pa.int64()), ("cluster", s)]))
    if groups:
        flat = [(t, g) for t, keys in sorted(groups.items()) for g in sorted(keys)]       # R4.2(b): (table, group_key) order
        # proposed extension (corpus_scoped tables): a fourth binding entry, checked like the others
        files["GROUPS"] = _write_parquet(target / "GROUPS.parquet", {"table": [t for t, _g in flat], "group_key": [g for _t, g in flat]},
                                                 pa.schema([("table", s), ("group_key", s)]))
    types = store.types()
    bound_tables = sorted({t for t, _l, _k in binding})
    bound_types = {t: {c: types.get(t, {}).get(c) for c in tables[t].columns()} for t in bound_tables}
    # section 7 (revision 3): the normalised spec and the bound types travel with the release
    spec_file_sha = write_json_once(target / "CORPUS_SPEC.json", spec.to_json())
    types_file_sha = write_json_once(target / "TYPES.json", bound_types)
    for name in ("CORPUS_SPEC.json", "TYPES.json"):
        os.chmod(target / name, 0o444)
    head = store.registry_head()
    manifest = {
        # section 7 / 15.8: 4 for a state whose specification declares references (the rule of revision 4 that changes a verdict)
        "format": FORMAT, "contract_revision": CONTRACT_REVISION_REFERENCES if spec.references else CONTRACT_REVISION,
        "implementation": IMPLEMENTATION, "corpus": spec.corpus,
        "release_id": state_id, "freeze_kind": kind, "decision": decision, "previous_release": previous,
        # section 7 (text 4.2): stated for a release of the press corpus, whose members are all of one holding
        **({"holding": HOLDING} if kind == "release" and spec.corpus == "coprepan" else {}),
        "corpus_spec": {"name": spec.name, "sha256": spec.sha256()}, "corpus_spec_file_sha256": spec_file_sha,
        "types_sha256": types_sha256(bound_types), "types_file_sha256": types_file_sha, "types": bound_types,
        "registry_head": head, "membership_sha256": membership_sha256(documents),
        "documents": len(documents), "groups": {t: len(v) for t, v in groups.items()},
        "tables": {t: {"kind": tables[t].kind, "base": tables[t].base, "doc_column": tables[t].doc_column,
                       "anchor": list(tables[t].anchor) if tables[t].anchor else ["document_id", "row_ix"],
                       "group_column": tables[t].group_column, "columns": tables[t].columns(),
                       "layers": {l: tables[t].layer_columns(l) for l in tables[t].layers}} for t in bound_tables},
        # section 3.5 (text 3.3): admission_status (= binds.status, not a validation verdict) and the layer metadata
        "layers": {l: {"versions": sorted(v), "status": spec.layers[l].status, "admission_status": spec.layers[l].status,
                       **{k: spec.layers[l].metadata[k] for k in sorted(spec.layers[l].metadata)},
                       "table": next(t.name for t in spec.tables if l in t.layers), "pins": list(spec.layers[l].pins),
                       "on_document_layers": list(spec.layers[l].on_document_layers), "inputs": list(spec.layers[l].inputs),
                       "scope": spec.layers[l].scope} for l, v in sorted(layer_versions.items())},
        "binding": files, "provenance": dict(provenance or {}), "readings": dict(readings or {}),
        **({"package_derivation": dict(package_derivation)} if package_derivation else {}),
        "statistics": {"parts": len(binding), "segments": len(by_segment), "rows": sum(int(entry[p]["rows"]) for p in binding.values()),
                       "segments_partial": sum(1 for r in seg_rows if r["mode"] == "PARTIAL")},
        "frozen_utc": utc_now(), "seconds": round(time.perf_counter() - started, 3)}
    if release_manifest is not None:
        manifest = _packaged_manifest(manifest, release_manifest)
    sha = write_json_once(target / "CSD_RELEASE.json", manifest)
    os.chmod(target / "CSD_RELEASE.json", 0o444)
    store.append_registry({"event": "RELEASE", "release_id": state_id, "freeze_kind": kind, "csd_manifest_sha256": sha,
                           "registry_head": head, "membership_sha256": manifest["membership_sha256"]})
    # the validation record (not in the manifest: an incremental and a full freeze of the same binding write the same bytes)
    return {**manifest, "manifest_sha256": sha, "freeze_validation": validation}


def set_aside_unfinished(store: Store, state_id: str) -> dict[str, Any]:
    """Move the directory of an UNREGISTERED freeze of ``state_id`` (no RELEASE event in the registry: the freeze stopped between its
    first write and its last) to ``releases/.abandoned-<id>-<utc>`` beside a small record of why, so that the id can be frozen again
    (addendum 2026-12-17 item 4B: an interrupted freeze continues without manual repair). Runs only under the store's writer lock (every
    caller of :func:`freeze` holds it); nothing is deleted. A registered id is refused: a frozen release is never moved."""
    if state_id in recorded_manifests(store):
        raise FreezeRefused(f"{state_id} is registered: a frozen release is never set aside")
    target = store.release_dir(state_id)
    stamp = utc_now().replace(":", "").replace("-", "").replace(".", "")[:15]
    aside = target.parent / f".abandoned-{state_id}-{stamp}"
    files = sorted(p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file())
    record = {"format": "coprepan-csd-abandoned-freeze/v1", "state_id": state_id, "set_aside_utc": utc_now(), "moved_to": aside.name,
              "had_manifest": (target / "CSD_RELEASE.json").exists(), "files": files,
              "reason": "a freeze of this id stopped before its RELEASE event; the id was never registered and is frozen again"}
    os.replace(target, aside)
    (target.parent / f"{aside.name}.json").write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return record


def manifest(store: Store, state_id: str) -> dict[str, Any]:
    return json.loads((store.release_dir(state_id) / "CSD_RELEASE.json").read_text(encoding="utf-8"))


def freeze_release(store: Store, spec: CorpusSpec, *, from_state: str, release_id: str, decision: Mapping[str, Any],
                   members: Sequence[str] | None = None, readings: Mapping[str, Any] | None = None,
                   without_layers: Sequence[str] = (), linguistic_switches=None,
                   ceiling_words: int | None = None) -> dict[str, Any]:
    """Section 6.5 (text revision 3.3): a release frozen FROM a working state. It binds only parts the working state binds,
    for the members the decision names (default: all of them, in the state's order); it reads no source and adds no part --
    the store's catalogue is the same before and after, or the freeze fails. ``previous_release`` and
    ``provenance.from_state`` name the working state; ``readings.release_decision`` is ``decision`` ({id, by, at}).
    ``without_layers`` (section 3.5): stand-off layers the release leaves out (``CorpusSpec.without_layers`` refuses one a kept
    part depends on); the release's specification then differs from the state's, a declared ``spec_change``.
    A linguistic layer the state carries (``linguistic_layers``) is left out -- its stand-off layers as above, its own tables whole --
    unless its ``release`` switch is on (``linguistic_switches``, default: the tracked configuration) and it is complete for the members
    (``csd.linguistic.release_selection``); ``readings.linguistic_layers`` says which.

    CO.PRE.PAN, CPD-0095: of the members named, those of a quarter with a ceiling are cut per country, and undated ones whose fetch
    does not prove a quarter without one are left out (``quarter_ceiling.select``);
    ``readings.quarter_selection`` says what was kept and left out. Where a kept document's reuse row names one left out, the release
    is frozen from a working state of the kept members that states those rows again (``previous_release`` names it; the reading
    names the state asked for). ``ceiling_words`` only tightens the ceiling."""
    source = manifest(store, from_state)
    if source.get("freeze_kind") != "working_state":
        raise FreezeRefused(f"{from_state}: a release is frozen from a working state, not from a {source.get('freeze_kind')}")
    if spec.sha256() != source["corpus_spec"]["sha256"]:
        raise FreezeRefused(f"{from_state}: pass the specification the working state was frozen under")
    state_spec, asked_state = spec, from_state
    spec_change = None
    drop: set[str] = set()
    if without_layers:
        from .spec import SpecError

        try:
            reduced = spec.without_layers(without_layers)
        except SpecError as error:
            raise FreezeRefused(str(error)) from None
        drop = set(without_layers)
        spec_change = {"from_spec_sha256": spec.sha256(), "reason": f"the release leaves out layer(s) {', '.join(sorted(drop))}"}
        spec = reduced
    documents, cluster_of, binding, groups = binding_of(store, from_state)
    if members is None:
        members = list(documents)
    unknown = [d for d in members if d not in cluster_of]
    if unknown:
        raise FreezeRefused(f"{len(unknown)} member(s) the working state does not bind, e.g. {unknown[0]}")
    chosen = set(members)
    order = [d for d in documents if d in chosen]                       # the working state's reading order
    cut: dict[str, Any] | None = None
    if spec.corpus == OWN_CORPUS:
        from . import quarter_ceiling

        # what would refuse the freeze anyway is refused before the cut can write a state
        _release_decision({"release_decision": dict(decision)})
        gone_members = sorted(chosen & set(store.withdrawn()))
        if gone_members:
            raise FreezeRefused(f"{len(gone_members)} withdrawn document(s) cannot be bound, e.g. {gone_members[0]}")
        if release_id in recorded_manifests(store):
            raise FreezeRefused(f"{release_id} is registered in this store: an id is never frozen twice (section 7)")
        try:
            order, cut = quarter_ceiling.select(store, state_spec, binding, order, ceiling_words=ceiling_words)
            if cut and cut["excluded"]["documents"]:
                chosen = set(order)
                cut = {**cut, "from_state": asked_state,
                       "from_state_manifest_sha256": sha256_file(store.release_dir(asked_state) / "CSD_RELEASE.json")}
                from_state, restated = quarter_ceiling.restate_relations(
                    store, state_spec, from_state=asked_state, members=order, cluster_of=cluster_of, binding=binding,
                    groups=groups, record=cut)
                if from_state != asked_state:
                    binding = {k: pid for k, pid in restated.items() if k[1] not in drop}
        except quarter_ceiling.CeilingRefused as error:
            raise FreezeRefused(f"{release_id}: {error}") from None
    layered: dict[str, Any] = {}
    if spec.corpus == OWN_CORPUS:
        from .. import linguistic_layers as LL

        have = {(t.name, layer) for t in spec.tables for layer in t.layers}
        names = [n for n, layer in LL.LAYERS.items() if set(layer.keys) <= have]
        if names:
            from .linguistic import release_selection

            switches = linguistic_switches if linguistic_switches is not None else LL.load_switches()
            gone, layered = release_selection(store, spec, binding, order, names, switches)
            if gone:
                standoff = {key for n in names for key in LL.LAYERS[n].standoff}
                layers = sorted({l for t, l in gone if (t, l) in standoff})
                tables = sorted({t for t, l in gone if (t, l) not in standoff})
                if layers:
                    spec = spec.without_layers(layers)
                if tables:
                    spec = spec.without_tables(tables)
                binding = {k: pid for k, pid in binding.items() if k[:2] not in set(gone)}
                reason = (f"the release leaves out linguistic layer(s) {', '.join(layers)}"
                          + (f" and table(s) {', '.join(tables)}" if tables or not layers else ""))
                spec_change = {"from_spec_sha256": source["corpus_spec"]["sha256"],
                               "reason": f"{spec_change['reason']}; {reason}" if spec_change else reason}
    kinds = {t.name: t.kind for t in spec.tables}
    keep = {k: pid for k, pid in binding.items()
            if k[1] not in drop and (kinds.get(k[0]) == "corpus_scoped" or k[2] in chosen)}
    store.refresh()
    before = (frozenset(store.segments()), store.sizes().get("segment_files"))
    carried = {k: v for k, v in (source.get("readings") or {}).items() if k != "quarter_selection"}
    frozen = freeze(store, spec, state_id=release_id, kind="release", documents=order,
                    cluster_of={d: cluster_of[d] for d in order}, binding=keep, groups=groups, previous=from_state,
                    provenance={"kind": "csd-continuous-freeze/v1", "from_state": from_state,
                                "from_state_manifest_sha256": sha256_file(store.release_dir(from_state) / "CSD_RELEASE.json")},
                    readings={**carried, **{k: v for k, v in dict(readings or {}).items() if k != "quarter_selection"},
                              "release_decision": dict(decision), **({"linguistic_layers": layered} if layered else {}),
                              **({"quarter_selection": cut} if cut else {})},
                    spec_change=spec_change, ceiling_words=ceiling_words)
    store.refresh()
    if (frozenset(store.segments()), store.sizes().get("segment_files")) != before:
        raise FreezeRefused(f"{release_id}: the freeze changed the store's segments (section 6.5 forbids it)")
    return frozen


def recorded_manifests(store: Store) -> dict[str, str]:
    """release_id -> manifest SHA-256, as the registry's RELEASE events recorded them."""
    out: dict[str, str] = {}
    for epoch in store.registry_epochs():
        for raw in epoch:
            if b'"RELEASE"' in raw:
                event = json.loads(raw)
                if event.get("event") == "RELEASE":
                    # section 10, revision 3.1: csd_manifest_sha256; events written before it carry manifest_sha256
                    out[event["release_id"]] = event.get("csd_manifest_sha256", event.get("manifest_sha256"))
    return out


def check_release(store: Store, state_id: str, *, spec_sha256: str | None = None, whole_release: bool = False) -> list[str]:
    """Section 9.2 "release": the manifest is the one the registry recorded; its revision is readable; the binding files, spec,
    types and membership digests hold; its head is a state of the registry. A reader runs this before it parses any binding
    file, and stops on any problem (fail closed: there is no "latest"). ``whole_release``: the reader asks for the release
    itself, so a ``SUBSET`` package (a selection, section 10, revision 3.2) is refused."""
    import pyarrow.parquet as pq

    d = store.release_dir(state_id)
    path = d / "CSD_RELEASE.json"
    if not path.exists():
        return [f"{state_id}: no CSD_RELEASE.json"]
    recorded = recorded_manifests(store).get(state_id)
    if recorded is None:
        return [f"{state_id}: the registry recorded no RELEASE event for it"]
    if sha256_file(path) != recorded:
        return [f"{state_id}: CSD_RELEASE.json is not the manifest the registry recorded"]
    man = manifest(store, state_id)
    problems: list[str] = []
    if man.get("format") != FORMAT:          # sections 6/7 (3.3): any other manifest format is refused
        return [f"{state_id}: manifest format {man.get('format')!r}, expected {FORMAT}"]
    revision = man.get("contract_revision")
    if revision not in READABLE_REVISIONS:
        return [f"{state_id}: contract revision {revision!r} is unknown to this reader"]
    if spec_sha256 is not None and man["corpus_spec"]["sha256"] != spec_sha256:
        problems.append(f"{state_id}: frozen under another corpus specification")
    if whole_release and (man.get("package_derivation") or {}).get("kind") == "SUBSET":
        problems.append(f"{state_id}: a SUBSET package (a selection of the release), not the release asked for")
    try:
        entries, _label = binding_entries(man)
    except StoreError as e:
        return [f"{state_id}: {e}"]
    for file, entry in entries.items():          # section 7: hash and rows of every binding file before any read
        problem = check_binding_file(d, file, entry)
        if problem:
            problems.append(f"{state_id}: {problem}")
    if revision >= 3:
        spec_path, types_path = d / "CORPUS_SPEC.json", d / "TYPES.json"
        if not spec_path.exists() or sha256_file(spec_path) != man.get("corpus_spec_file_sha256"):
            problems.append(f"{state_id}: CORPUS_SPEC.json does not match its manifest")
        elif sha256_bytes(canonical(json.loads(spec_path.read_text(encoding="utf-8"))).encode("utf-8")) != man["corpus_spec"]["sha256"]:
            problems.append(f"{state_id}: CORPUS_SPEC.json is not the specification the release names")
        if not types_path.exists() or types_sha256(json.loads(types_path.read_text(encoding="utf-8"))) != man.get("types_sha256"):
            problems.append(f"{state_id}: TYPES.json does not match types_sha256")
        from .relations import frozen_facts                      # section 15.4(a) / 15.8: a declaration is valid and says revision 4

        try:
            facts = frozen_facts(store, state_id)
        except ValueError:
            problems.append(f"{state_id}: CORPUS_SPEC.json is not JSON")
        else:
            problems += [f"{state_id}: {p}" for p in facts["problems"]]
            if facts["references"] and revision < CONTRACT_REVISION_REFERENCES:
                problems.append(f"{state_id}: declares references but records contract_revision {revision}; "
                                f"{CONTRACT_REVISION_REFERENCES} is expected (section 15.8)")
    if not problems and revision >= 3:
        # section 7 (text 3.3): a manifest MAY repeat a table's document column, and then it equals the frozen
        # specification's; reading refuses a difference, so verification does too
        for t in json.loads((d / "CORPUS_SPEC.json").read_text(encoding="utf-8")).get("tables", []):
            said = ((man.get("tables") or {}).get(t["name"]) or {}).get("doc_column")
            if said is not None and t.get("doc_column") and said != t["doc_column"]:
                problems.append(f"{state_id}: table {t['name']}: manifest doc_column {said!r} differs from the frozen "
                                f"specification's {t['doc_column']!r} (section 7)")
    if not problems:
        docs = pq.read_table(d / "DOCUMENTS.parquet").to_pylist()
        order = [r["document_id"] for r in sorted(docs, key=lambda r: r["doc_order"])]
        if membership_sha256(order) != man.get("membership_sha256"):
            problems.append(f"{state_id}: DOCUMENTS.parquet does not give membership_sha256")
        has_groups = "GROUPS.parquet" in entries
        rows = pq.read_table(d / "GROUPS.parquet").to_pylist() if has_groups else []
        problems += [f"{state_id}: {p}" for p in groups_problems(
            revision=revision, manifest_groups=man.get("groups") or {}, has_groups_entry=has_groups,
            rows=[(r["table"], r["group_key"]) for r in rows], bound=_bound_group_keys(store, d, man))]
    problems += [f"{state_id}: {p}" for p in store.check_head(man["registry_head"])]
    return problems


def groups_problems(*, revision: int, manifest_groups: Mapping[str, int], has_groups_entry: bool,
                    rows: Sequence[tuple[str, str]], bound: Mapping[str, set[str]]) -> list[str]:
    """Revision 4 candidate, R4.2 (and R4.1): the ``GROUPS`` entry of a state, after its digest and row count held.

    ``rows`` are its ``(table, group_key)`` rows as stored, ``manifest_groups`` the manifest's ``groups`` (rows per table),
    ``bound`` the group keys the binding binds per ``corpus_scoped`` table. Refused:
    - a manifest that names groups without a ``GROUPS`` entry, or the reverse, or other row counts per table;
    - a ``(table, group_key)`` listed twice;
    - rows that are not in ``(table, group_key)`` code-point order, in a state of revision 4 or later (R4.2(b) is a rule of
      revision 4; states of revision 3 written in delivery order stay readable);
    - a bound group that ``GROUPS`` does not list.
    The candidate vectors in ``docs/crosscorpus/csd_rev4_groups_vectors.json`` run through this function."""
    problems: list[str] = []
    named = {t: int(n) for t, n in manifest_groups.items() if int(n)}
    if named and not has_groups_entry:
        return ["GROUPS_ENTRY_MISSING: the manifest names groups but binds no GROUPS entry"]
    if has_groups_entry and not named and rows:
        return ["GROUPS_NOT_NAMED: a GROUPS entry is bound but the manifest names no groups"]
    counts: dict[str, int] = {}
    for t, _k in rows:
        counts[t] = counts.get(t, 0) + 1
    if counts != named:
        problems.append(f"GROUPS_COUNT_MISMATCH: GROUPS has {counts}, the manifest names {named}")
    if len(set(rows)) != len(rows):
        problems.append("GROUPS_DUPLICATE_KEY: GROUPS lists a (table, group_key) twice")
    if revision >= 4 and list(rows) != sorted(rows):
        problems.append("GROUPS_UNORDERED: GROUPS is not in (table, group_key) order")
    listed: dict[str, set[str]] = {}
    for t, k in rows:
        listed.setdefault(t, set()).add(k)
    for t, keys in sorted(bound.items()):
        missing = sorted(keys - listed.get(t, set()))
        if missing:
            problems.append(f"GROUP_BOUND_NOT_LISTED: {t}: {len(missing)} bound group(s) not in GROUPS, e.g. {missing[0]}")
    return problems


def _bound_group_keys(store: Store, d: Path, man: Mapping[str, Any]) -> dict[str, set[str]]:
    """The group keys a state binds per ``corpus_scoped`` table: from ``PARTS`` for a PARTIAL segment, from the segment's
    catalogue for an ALL segment (the same selection as :func:`binding_of`). Only the corpus-scoped segments are read."""
    import pyarrow.parquet as pq

    scoped = {t for t, v in (man.get("tables") or {}).items() if v.get("kind") == "corpus_scoped"}
    if not scoped:
        return {}
    bound: dict[str, set[str]] = {}
    partial: dict[str, set[str]] = {}
    for r in pq.read_table(d / "PARTS.parquet", columns=["table", "segment", "document_id"]).to_pylist():
        if r["table"] in scoped:
            partial.setdefault(r["segment"], set()).add(r["document_id"])
    for s in pq.read_table(d / "SEGMENTS.parquet").to_pylist():
        if s["table"] not in scoped:
            continue
        if s["mode"] == "ALL":
            keys = {p["document_id"] for p in store.catalogue_parts(s["segment"])
                    if str(p["binds"]["layer_version"]) == s["layer_version"] and p["binds"]["status"] == s["status"]}
        else:
            keys = partial.get(s["segment"], set())
        bound.setdefault(s["table"], set()).update(keys)
    return bound


def binding_of(store: Store, state_id: str) -> tuple[list[str], dict[str, str], dict[tuple[str, str, str], str], dict[str, list[str]]]:
    """(documents in order, cluster per document, binding, groups) of a frozen state, read from its binding files."""
    import pyarrow.parquet as pq

    d = store.release_dir(state_id)
    man = manifest(store, state_id)
    entries, _label = binding_entries(man)
    for file, entry in entries.items():
        problem = check_binding_file(d, file, entry)
        if problem:
            raise StoreError(f"{state_id}: {problem}")
    docs = pq.read_table(d / "DOCUMENTS.parquet").to_pylist()
    documents = [r["document_id"] for r in sorted(docs, key=lambda r: r["doc_order"])]
    cluster_of = {r["document_id"]: r["cluster"] for r in docs}
    partial: dict[str, set[str]] = {}
    for r in pq.read_table(d / "PARTS.parquet").to_pylist():
        partial.setdefault(r["segment"], set()).add(r["part_id"])
    binding: dict[tuple[str, str, str], str] = {}
    for s in pq.read_table(d / "SEGMENTS.parquet").to_pylist():
        for p in store.catalogue_parts(s["segment"]):
            if s["mode"] == "ALL" or p["part_id"] in partial.get(s["segment"], ()):
                if str(p["binds"]["layer_version"]) == s["layer_version"] and p["binds"]["status"] == s["status"]:
                    binding[(s["table"], s["layer"], p["document_id"])] = p["part_id"]
    groups: dict[str, list[str]] = {}
    if (d / "GROUPS.parquet").exists():
        for r in pq.read_table(d / "GROUPS.parquet").to_pylist():
            groups.setdefault(r["table"], []).append(r["group_key"])
    return documents, cluster_of, binding, groups


def assemble(pairs: Iterable[tuple[tuple[str, str, str], str]]) -> dict[tuple[str, str, str], str]:
    """A binding from (key, part id) pairs, refusing a key bound twice (rule 1)."""
    out: dict[tuple[str, str, str], str] = {}
    for key, pid in pairs:
        if key in out and out[key] != pid:
            raise FreezeRefused(f"{key} bound twice ({out[key]}, {pid})")
        out[key] = pid
    return out


__all__ = ["freeze", "manifest", "recorded_manifests", "check_release", "groups_problems", "binding_of", "assemble",
           "FreezeRefused", "KINDS"]
