"""Reader of a frozen state (contract section 9): DuckDB SQL over the state's segments, as its binding files state them.

Per table ``T`` of the state:

* ``layer_T__<layer>`` -- each layer on its own (stand-off form), ``part_id`` dropped;
* ``T``                -- the consumer table: the base layer joined (LEFT) with every stand-off layer on ``document_id`` + its
                          anchor (``row_ix``, or the table's natural key), the source's document column re-added, plus
                          ``_csd_document_id``, ``_csd_row_ix`` and ``_csd_doc_order`` (order rows by the last two to get the
                          contract's order; the view itself does not sort, so an aggregate never pays for a sort);
* ``T_for_documents(doc_ids VARCHAR[])`` -- section 9 (revision 3): exactly the rows of ``T`` for the listed documents, with the
                          same columns, in the release's reading order; the document filter is applied inside every layer's
                          subselect, before the anchor join (document-first reading);
* ``csd_segments``, ``csd_parts``, ``csd_documents`` (and ``csd_groups``) -- the binding;
* ``csd_layers`` -- section 3.5 (text 3.3): per bound layer its table, admission status, versions and metadata.

Before anything is read, :func:`release.check_release` must pass (fail closed). Nothing is materialised. An ``ALL`` segment is
read whole; a ``PARTIAL`` segment only for its listed parts. A segment that has been retired is read from its parts' current
locations (same part ids, same rows); a part without one fails closed. A part of a withdrawn document (section 6.3) fails closed
too, unless the caller declares a reduced reading: then the part is left out and listed in ``csd_withdrawn`` (table, layer,
document, part). JSON columns are JSON text (``csd_type=json`` in the field metadata); :func:`decode_rows` turns them back into
values.

The SQL is plain text: :func:`view_sql` with ``root_placeholder`` gives the statements for R's ``duckdb`` package unchanged.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from .store import Store, StoreError


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _lit(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


class WithdrawnParts(StoreError):
    """A frozen release binds parts of withdrawn documents and no reduced reading was declared (section 6.3)."""


def layers_sql(man: Mapping[str, Any]) -> str:
    """Section 3.5 (text 3.3): ``csd_layers``, one row per bound layer, readable without knowing the corpus: table, admission
    status, versions, and the layer metadata (area, scientific id, role, instrument, validation). A manifest written before
    3.3 has no metadata; its rows carry NULL there."""
    owner = {l: t for t, info in man["tables"].items() for l in info["layers"]}
    rows = []
    for layer, info in sorted(man["layers"].items()):
        instrument = info.get("instrument") or {}
        validation = info.get("validation") or {}
        values = [layer, info.get("table") or owner.get(layer), info.get("admission_status") or info.get("status"),
                  json.dumps(info.get("versions") or [], ensure_ascii=False), info.get("area"), info.get("scientific_id"),
                  info.get("role"), instrument.get("id"), validation.get("status"), validation.get("basis")]
        rows.append("(" + ", ".join("NULL::VARCHAR" if v is None else _lit(str(v)) for v in values) + ")")
    cols = 'layer, "table", admission_status, versions_json, area, scientific_id, role, instrument_id, validation_status, validation_basis'
    if not rows:
        return (f"CREATE OR REPLACE TABLE csd_layers AS SELECT * FROM (SELECT " +
                ", ".join(f"NULL::VARCHAR AS {c.strip()}" for c in cols.split(",")) + ") WHERE false")
    return f"CREATE OR REPLACE TABLE csd_layers AS SELECT * FROM (VALUES {', '.join(rows)}) v({cols})"


def view_sql(store: Store, state_id: str, *, root_placeholder: str | None = None, reduced_reading: bool = False,
             spec_sha256: str | None = None, whole_release: bool = False, allow_working_state: bool = False) -> list[str]:
    """``allow_working_state``: section 6.5 (text revision 3.3) -- a reader refuses a binding whose ``freeze_kind`` is not
    ``release`` unless the caller opts in; an unknown ``freeze_kind`` is refused even then."""
    import pyarrow.parquet as pq

    from .release import KINDS, check_release

    problems = check_release(store, state_id, spec_sha256=spec_sha256, whole_release=whole_release)
    if problems:
        raise StoreError("; ".join(problems[:5]))
    from . import release as _release

    d = store.release_dir(state_id)
    man = _release.manifest(store, state_id)
    kind = man.get("freeze_kind")
    if kind not in KINDS:
        raise StoreError(f"{state_id}: unknown freeze_kind {kind!r} (section 6.5)")
    if kind != "release" and not allow_working_state:
        raise StoreError(f"{state_id}: a {kind}, not a release; a reader opts in explicitly (allow_working_state, section 6.5)")
    # section 7 (text 3.3): a table's document column is the doc_column of the release's frozen CORPUS_SPEC.json; the manifest
    # MAY repeat it, and then both are equal. A release without CORPUS_SPEC.json (before revision 3) gives it in its manifest.
    spec_path = d / "CORPUS_SPEC.json"
    spec_doc = ({t["name"]: t.get("doc_column") for t in json.loads(spec_path.read_text(encoding="utf-8")).get("tables", [])}
                if spec_path.exists() else {})
    doc_column: dict[str, str] = {}
    for table, info in man["tables"].items():
        col = spec_doc.get(table) or info.get("doc_column")
        if not col:
            raise StoreError(f"{state_id}: no document column for table {table} (CORPUS_SPEC.json, section 7)")
        if info.get("doc_column") is not None and spec_doc.get(table) and info["doc_column"] != spec_doc[table]:
            raise StoreError(f"{state_id}: table {table}: manifest doc_column {info['doc_column']!r} differs from the frozen "
                             f"specification's {spec_doc[table]!r} (section 7)")
        doc_column[table] = col
    withdrawn_docs = store.withdrawn()
    # text 4.0 section 15.4 (R4.5): a declared reference to a withdrawn document refuses the reading unless the caller names a
    # reduced reading; the result records which (csd_references). Undeclared: no claim about references, and it says so.
    from . import relations as _relations

    references = _relations.reader_references(store, state_id, reduced_reading=reduced_reading, withdrawn=withdrawn_docs)
    missing: list[tuple[str, str, str, str]] = []

    def path(p: Path) -> str:
        text = p.as_posix()
        if root_placeholder:
            text = text.replace(store.root.as_posix(), root_placeholder)
        return _lit(text)

    sql = [f"CREATE OR REPLACE TABLE csd_{n.lower()} AS SELECT * FROM read_parquet({path(d / f'{n}.parquet')})"
           for n in ("SEGMENTS", "PARTS", "DOCUMENTS")]
    if (d / "GROUPS.parquet").exists():
        sql.append(f"CREATE OR REPLACE TABLE csd_groups AS SELECT * FROM read_parquet({path(d / 'GROUPS.parquet')})")
    sql.append(layers_sql(man))
    sql.append(f"CREATE OR REPLACE VIEW csd_references AS SELECT {_lit(references['status'])} AS status, "
               f"{int(references['declared'])} AS declared, {len(references['findings'])} AS findings, "
               f"{'true' if reduced_reading else 'false'} AS reduced_reading")
    if references["findings"]:
        values = ", ".join(f"({_lit(f['table'])}, {_lit(f['layer'])}, {_lit(f['column'])}, {_lit(f['rule'])}, {_lit(f['key'])}, "
                           f"{_lit(f['part_id'])}, {_lit(f['value'])})" for f in references["findings"])
        sql.append("CREATE OR REPLACE TABLE csd_reference_findings AS SELECT * FROM (VALUES " + values +
                   ") v(\"table\", layer, \"column\", rule, document_id, part_id, value)")
    files: dict[tuple[str, str], dict[str, list[str]]] = {}
    relocated: list[tuple[str, str, str]] = []
    partial: dict[str, set[str]] | None = None
    for s in pq.read_table(d / "SEGMENTS.parquet").to_pylist():
        entry = files.setdefault((s["table"], s["layer"]), {"ALL": [], "PARTIAL": [], "RELOCATED": []})
        if store.available(s["segment"]):
            if s["segment"] not in entry[s["mode"]]:
                entry[s["mode"]].append(s["segment"])
            continue
        if partial is None:
            partial = {}
            for r in pq.read_table(d / "PARTS.parquet").to_pylist():
                partial.setdefault(r["segment"], set()).add(r["part_id"])
        for p in store.catalogue_parts(s["segment"]):
            if s["mode"] == "ALL" or p["part_id"] in partial.get(s["segment"], ()):
                if p["document_id"] in withdrawn_docs:
                    missing.append((s["table"], s["layer"], p["document_id"], p["part_id"]))
                    continue
                current, _start, _rows = store.current_location(p["part_id"])          # fail closed
                relocated.append((s["table"], s["layer"], p["part_id"]))
                if current not in entry["RELOCATED"]:
                    entry["RELOCATED"].append(current)
    missing = sorted(set(missing))          # a segment with several (version, status) groups has several SEGMENTS rows
    for entry in files.values():            # section 7 (text 3.3): a segment read whole is not read again for PARTIAL rows
        entry["PARTIAL"] = [x for x in entry["PARTIAL"] if x not in entry["ALL"]]
    if missing and not reduced_reading:
        decision = withdrawn_docs[missing[0][2]]
        raise WithdrawnParts(f"{state_id}: {len(missing)} bound part(s) of {len({m[2] for m in missing})} withdrawn document(s) "
                             f"(decision {decision['decision']}, basis {decision['basis']}); declare a reduced reading to read the rest")
    if relocated:
        values = ", ".join(f"({_lit(t)}, {_lit(l)}, {_lit(p)})" for t, l, p in sorted(set(relocated)))
        sql.append(f"CREATE OR REPLACE TABLE csd_relocated AS SELECT * FROM (VALUES {values}) v(\"table\", layer, part_id)")
    if reduced_reading:
        values = ", ".join(f"({_lit(t)}, {_lit(l)}, {_lit(doc)}, {_lit(p)})" for t, l, doc, p in sorted(set(missing)))
        sql.append("CREATE OR REPLACE TABLE csd_withdrawn AS " + (
            f"SELECT * FROM (VALUES {values}) v(\"table\", layer, document_id, part_id)" if missing else
            "SELECT NULL::VARCHAR AS \"table\", NULL::VARCHAR AS layer, NULL::VARCHAR AS document_id, NULL::VARCHAR AS part_id "
            "WHERE false"))

    def layer_select(table: str, layer: str, flt: str) -> str:
        f = files[(table, layer)]
        out = []
        for mode, cond in (("ALL", ""), ("PARTIAL", "csd_parts"), ("RELOCATED", "csd_relocated")):
            if not f[mode]:
                continue
            src = f"read_parquet([{', '.join(path(store.object_path(x)) for x in f[mode])}], union_by_name=true)"
            where = []
            if cond:
                where.append(f"part_id IN (SELECT part_id FROM {cond} WHERE \"table\"={_lit(table)} AND layer={_lit(layer)})")
            if flt:
                where.append(flt)
            out.append(f"SELECT * EXCLUDE (part_id) FROM {src}" + (f" WHERE {' AND '.join(where)}" if where else ""))
        return " UNION ALL BY NAME ".join(out)

    for table, info in man["tables"].items():
        layers = [l for l in info["layers"] if any(files.get((table, l), {}).values())]
        if info["base"] not in layers:
            continue
        natural = info["anchor"] != ["document_id", "row_ix"]
        anchor = info["anchor"] if natural else ["row_ix"]
        scoped = info["kind"] == "corpus_scoped"
        for layer in layers:
            sql.append(f"CREATE OR REPLACE VIEW {_q(f'layer_{table}__{layer}')} AS {layer_select(table, layer, '')}")

        def consumer(flt: str) -> str:
            base_cols = info["layers"][info["base"]]
            cols = []
            if doc_column[table] not in base_cols:
                cols.append(f"b.document_id AS {_q(doc_column[table])}")
            cols += [f"b.{_q(c)}" for c in base_cols]
            joins = [f"({layer_select(table, info['base'], flt)}) AS b"]
            for i, layer in enumerate(l for l in layers if l != info["base"]):
                alias = f"l{i}"
                on = " AND ".join(f"{alias}.{_q(c)} = b.{_q(c)}" for c in ["document_id"] + anchor)
                joins.append(f"LEFT JOIN ({layer_select(table, layer, flt)}) AS {alias} ON {on}")
                cols += [f"{alias}.{_q(c)}" for c in info["layers"][layer] if c not in anchor]
            order = "-1" if scoped else "d.doc_order"
            if not scoped:
                joins.insert(1, "JOIN csd_documents AS d ON d.document_id = b.document_id")
            return (f"SELECT {', '.join(cols)}, b.document_id AS _csd_document_id, b.row_ix AS _csd_row_ix, "
                    f"{order} AS _csd_doc_order FROM {' '.join(joins)}")

        sql.append(f"CREATE OR REPLACE VIEW {_q(table)} AS {consumer('')}")
        if scoped:                                 # keyed by group, not by member document: no document-first macro
            continue
        sql.append(f"CREATE OR REPLACE MACRO {_q(table + '_for_documents')}(doc_ids) AS TABLE SELECT * FROM "
                   f"({consumer('list_contains(doc_ids::VARCHAR[], document_id)')}) ORDER BY _csd_doc_order, _csd_row_ix")
    return sql


def connect(store_root: Path | str, state_id: str, *, con=None, threads: int | None = None, memory_limit: str | None = None,
            reduced_reading: bool = False, spec_sha256: str | None = None, whole_release: bool = False,
            allow_working_state: bool = False, verification: str = "require", max_seal_age_days: float | None = None):
    """Open a state for scientific reading. ``verification="require"`` (the default): the state must carry this copy's
    verification seal (``verify.check_seal``: the last passing verification, young enough, nothing changed since) -- missing,
    stale or negative evidence refuses, and no object is re-hashed here. ``verification="unverified"`` is the explicit opt-in to
    a reading without that evidence (development, a qualification); the connection then says so in the view ``csd_access``."""
    import duckdb

    from . import verify as _verify

    if verification not in ("require", "unverified"):
        raise ValueError(f"verification={verification!r}: 'require' or 'unverified'")
    store = Store(store_root)
    status = "UNVERIFIED_BY_OPT_IN"
    if verification == "require":
        problems = _verify.check_seal(store, state_id, accept_withdrawn_parts=reduced_reading,
                                      **({"max_age_days": max_seal_age_days} if max_seal_age_days is not None else {}))
        if problems:
            raise StoreError("not verified on this copy -- " + "; ".join(problems[:5]) +
                             " (run verify, or open with verification='unverified' explicitly)")
        status = "VERIFIED"
    con = con or duckdb.connect()
    if threads:
        con.execute(f"SET threads={int(threads)}")
    if memory_limit:
        con.execute(f"SET memory_limit={_lit(memory_limit)}")
    for stmt in view_sql(store, state_id, reduced_reading=reduced_reading, spec_sha256=spec_sha256,
                         whole_release=whole_release, allow_working_state=allow_working_state):
        con.execute(stmt)
    con.execute(f"CREATE OR REPLACE VIEW csd_access AS SELECT {_lit(state_id)} AS state, {_lit(status)} AS verification, "
                f"{_lit(store.copy_id or '')} AS copy, {_lit(store.copy_binding_status())} AS copy_binding")
    return con


def decode_rows(rows: Sequence[Mapping[str, Any]], types: Mapping[str, str | None]) -> list[dict[str, Any]]:
    """JSON-typed columns back to values (everything else is already its value)."""
    js = [c for c, t in types.items() if t in ("json", None)]
    out = []
    for r in rows:
        r = dict(r)
        for c in js:
            if c in r and r[c] is not None:
                r[c] = json.loads(r[c])
        out.append(r)
    return out


__all__ = ["view_sql", "connect", "decode_rows", "WithdrawnParts"]
