"""Qualification of the press CSD against the existing analysis export (``crosscorpus-analysis/v1`` bundle).

Byte equivalence (contract section 9): for every document of the bundle, the base-layer rows of each table, serialised with the
bundle's profile (``json.dumps(sort_keys=True, ensure_ascii=False)`` and ``\\n``; the documents table re-gains the bundle's
``release_id``, which the CSD does not store), in the bundle's document order and the source row order, must reproduce the
bundle file byte for byte -- and therefore its recorded table SHA-256. Every line is compared, so the first differences are
located, not only counted. Reads the store and the bundle; writes nothing but the optional evidence (``verify.record_equivalence``).
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

from .store import Store

TABLES = {"documents": "document", "units": "unit", "sentences": "sentence", "tokens": "token"}


def _dump(row: dict[str, Any]) -> bytes:
    return (json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def query_digests(store_root: Path | str, state_id: str, queries: Path | str, *, reduced_reading: bool = False) -> dict[str, Any]:
    """Run named queries (``-- name: <name>`` blocks) on a state; per query the row count and the SHA-256 of its rows as JSON
    lines, computed inside DuckDB (the R runner computes the same digest). A failing query is reported, never hidden."""
    import sys

    import duckdb

    from . import views

    t0 = time.perf_counter()
    con = views.connect(Path(store_root), state_id, reduced_reading=reduced_reading, allow_working_state=True,
                        verification="unverified")             # a qualification reads development states explicitly
    opened = round(time.perf_counter() - t0, 3)
    results: dict[str, Any] = {}
    for block in Path(queries).read_text(encoding="utf-8").split("-- name: ")[1:]:
        name, _, body = block.partition("\n")
        sql = body.strip().rstrip(";")
        t1 = time.perf_counter()
        try:
            n, digest = con.execute(
                "SELECT count(*) AS n, sha256(coalesce(string_agg(j, chr(10) ORDER BY rn), '')) AS digest FROM "
                f"(SELECT row_number() OVER () AS rn, to_json(q)::VARCHAR AS j FROM ({sql}) AS q)").fetchone()
        except duckdb.Error as error:
            results[name.strip()] = {"error": str(error).splitlines()[0]}
            continue
        results[name.strip()] = {"rows": n, "digest": digest, "seconds": round(time.perf_counter() - t1, 3)}
    con.close()
    return {"reader": f"Python {sys.version.split()[0]} duckdb {duckdb.__version__}", "open_seconds": opened, "queries": results}


def bundle_equivalence(store_root: Path | str, state_id: str, bundle: Path | str, *, record: bool = False,
                       batch: int = 200_000, max_examples: int = 5) -> dict[str, Any]:
    from . import verify, views

    started = time.perf_counter()
    bundle = Path(bundle)
    rel = json.loads((bundle / "release.json").read_text(encoding="utf-8"))
    store = Store(store_root)
    con = views.connect(store.root, state_id, allow_working_state=True, verification="unverified")
    man = json.loads((store.release_dir(state_id) / "CSD_RELEASE.json").read_text(encoding="utf-8"))
    types = man["types"]
    order = [json.loads(line)["document_id"] for line in open(bundle / "documents.jsonl", encoding="utf-8")]
    con.execute("CREATE TEMP TABLE bundle_order(document_id VARCHAR, ord BIGINT)")
    con.executemany("INSERT INTO bundle_order VALUES (?, ?)", [(d, i) for i, d in enumerate(order)])
    members = {r[0] for r in con.execute("SELECT document_id FROM csd_documents").fetchall()}
    missing = [d for d in order if d not in members]
    out: dict[str, Any] = {"state": state_id, "bundle_release_id": rel["release_id"], "bundle_manifest_sha256": rel.get("manifest_sha256"),
                           "bundle_documents": len(order), "missing_in_state": len(missing), "missing_examples": missing[:max_examples],
                           "tables": {}}
    digests: set[str] = set()
    for table, base in TABLES.items():
        t0 = time.perf_counter()
        cols = man["tables"][table]["layers"][base]
        js = {c for c in cols if types[table].get(c) in ("json", None)}
        select = ", ".join(['l."document_id"'] + [f'l."{c}"' for c in cols])
        q = (f'SELECT {select} FROM "layer_{table}__{base}" AS l JOIN bundle_order AS o ON o.document_id = l.document_id '
             f'ORDER BY o.ord, l.row_ix')
        result = con.execute(q)        # duckdb 2.x: to_arrow_reader (fetch_record_batch is gone); 1.x: fetch_record_batch
        reader = result.to_arrow_reader(batch) if hasattr(result, "to_arrow_reader") else result.fetch_record_batch(batch)
        h = hashlib.sha256()
        rows = equal = 0
        examples: list[dict[str, Any]] = []
        with open(bundle / f"{table}.jsonl", "rb") as src:
            for rb in reader:
                for r in rb.to_pylist():
                    for c in js:
                        if r[c] is not None:
                            r[c] = json.loads(r[c])
                    if table == "documents":
                        r["release_id"] = rel["release_id"]
                    mine = _dump(r)
                    h.update(mine)
                    theirs = src.readline()
                    rows += 1
                    if mine == theirs:
                        equal += 1
                    elif len(examples) < max_examples:
                        a, b = json.loads(theirs) if theirs else {}, json.loads(mine)
                        examples.append({"row": rows, "document_id": r["document_id"],
                                         "differing_columns": sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))[:10]})
            extra = sum(1 for _ in src)
        out["tables"][table] = {"bundle_rows": rel["tables"][table]["rows"], "state_rows": rows, "equal_lines": equal,
                                "bundle_lines_left_over": extra, "sha256_state": h.hexdigest(),
                                "sha256_bundle": rel["tables"][table]["sha256"],
                                "byte_equal": h.hexdigest() == rel["tables"][table]["sha256"] and extra == 0,
                                "examples": examples, "seconds": round(time.perf_counter() - t0, 1)}
    # outlets: the bundle's rows against the state's corpus-scoped outlet rows (the state holds the whole registry)
    t0 = time.perf_counter()
    have = {}
    try:
        cur = con.execute('SELECT * EXCLUDE (_csd_document_id, _csd_row_ix, _csd_doc_order) FROM outlets')
        names = [c[0] for c in cur.description]
        for r in cur.fetchall():
            row = dict(zip(names, r))
            have[row["outlet_id"]] = row
    except Exception as error:  # noqa: BLE001 -- reported, not hidden
        out["tables"]["outlets"] = {"error": f"{type(error).__name__}: {error}"}
    else:
        lines = (bundle / "outlets.jsonl").read_bytes().splitlines(keepends=True)
        eq = sum(1 for line in lines if json.loads(line)["outlet_id"] in have and _dump(have[json.loads(line)["outlet_id"]]) == line)
        out["tables"]["outlets"] = {"bundle_rows": len(lines), "equal_lines": eq, "state_outlets": len(have),
                                    "seconds": round(time.perf_counter() - t0, 1)}
    out["byte_equal_all"] = all(t.get("byte_equal") for name, t in out["tables"].items() if name in TABLES) and \
        out["tables"].get("outlets", {}).get("equal_lines") == out["tables"].get("outlets", {}).get("bundle_rows")
    if record and out["byte_equal_all"]:
        ids = set(order)
        # content digests of the base parts of the bundle's documents, from the catalogue
        from . import release as R

        _docs, _cl, binding, _g = R.binding_of(store, state_id)
        wanted = {pid for (t, l, k), pid in binding.items() if k in ids and TABLES.get(t) == l}
        for seg in {store.current_location(p)[0] for p in wanted}:
            for p in store.catalogue_parts(seg):
                if p["part_id"] in wanted:
                    digests.add(p["content_digest"])
        out["equivalence_evidence_recorded"] = verify.record_equivalence(
            store, digests, source=f"{rel['contract']} {rel['release_id']} manifest {rel.get('manifest_sha256')}",
            method="press_qualify.bundle_equivalence/byte")
    out["seconds"] = round(time.perf_counter() - started, 1)
    con.close()
    return out


def revise_layer(store_root: Path | str, state_id: str, new_state: str, *, table: str, layer: str, new_version: str,
                 documents: list[str] | None = None, staging: bool = True) -> dict[str, Any]:
    """Scenario: a new version of ONE stand-off layer (a revised instrument whose output is, here, unchanged), for some or all
    members. The rows are read back from the frozen state; only the revised layer gets new parts (new binds, same content
    digest); every other part of every document is carried. Measures what a layer revision costs. Writes a working state."""
    import pyarrow.parquet as pq

    from . import press, release as R, spec as S
    from .intake import Intake

    started = time.perf_counter()
    store = Store(store_root)
    man = R.manifest(store, state_id)
    spec_file = store.release_dir(state_id) / "CORPUS_SPEC.json"          # the state's own specification (revision 3)
    raw = json.loads(spec_file.read_text(encoding="utf-8")) if spec_file.exists() else json.loads(json.dumps(press.spec_json()))
    if S.load(raw).sha256() != man["corpus_spec"]["sha256"]:
        raise ValueError(f"{state_id}: the specification at hand is not the one the state was frozen under")
    raw["layers"][layer] = {**raw["layers"][layer], "version": {"constant": new_version}}
    raw["name"] = f"{raw['name']}+{layer}={new_version}"
    spec = S.load(raw)
    tspec = spec.table(table)
    docs, cluster_of, binding, groups = R.binding_of(store, state_id)
    targets = [d for d in docs if documents is None or d in set(documents)]
    lspec = spec.layers[layer]
    meta_cols = sorted(set(lspec.pins))
    con = None
    merged: dict[str, dict[str, Any]] = {d: {} for d in targets}
    if meta_cols:
        from . import views

        con = views.connect(store.root, state_id, allow_working_state=True, verification="unverified")
        cols = ", ".join(f'"{c}"' for c in meta_cols)
        for row in con.execute(f"SELECT document_id, {cols} FROM documents").fetchall():
            if row[0] in merged:
                merged[row[0]] = dict(zip(meta_cols, row[1:]))
        con.close()
    types = store.types().get(table, {})
    columns = tspec.layer_columns(layer)
    js = [c for c in columns if types.get(c) in ("json", None)]
    by_seg: dict[str, list[tuple[str, str, int, int]]] = {}
    for d in targets:
        pid = binding[(table, layer, d)]
        seg, start, rows = store.current_location(pid)
        by_seg.setdefault(seg, []).append((d, pid, start, rows))
    t_read = 0.0
    intake = Intake(store, spec, intake_id=f"revision-{new_state}", staging=staging)
    bytes_read = 0
    for seg, items in sorted(by_seg.items()):
        t0 = time.perf_counter()
        data = pq.read_table(store.object_path(seg), columns=columns)
        bytes_read += store.segments()[seg]["bytes"]
        t_read += time.perf_counter() - t0
        for d, _pid, start, n in items:
            rows = data.slice(start, n).to_pylist()
            for r in rows:
                for c in js:
                    if r[c] is not None:
                        r[c] = json.loads(r[c])
            doc_parts = {o: binding.get((spec.documents_table, o, d)) for o in lspec.on_document_layers}
            intake.add_layer_part(table, layer, d, rows, anchor_part=binding[(table, tspec.base, d)], merged=merged[d],
                                  doc_parts=doc_parts, cluster=cluster_of[d])
    receipt = intake.close(provenance={"scenario": "layer revision", "from_state": state_id, "layer": layer,
                                       "new_version": new_version})
    new_binding = dict(binding)
    new_binding.update(intake.binding)
    t0 = time.perf_counter()
    frozen = R.freeze(store, spec, state_id=new_state, kind="working_state", documents=docs, cluster_of=cluster_of,
                      binding=new_binding, groups=groups, previous=state_id,
                      provenance={"scenario": "layer revision (qualification; not an instrument run)", "from_state": state_id,
                                  "table": table, "layer": layer, "new_version": new_version, "documents_revised": len(targets)},
                      readings=man.get("readings"),
                      spec_change={"from_spec_sha256": man["corpus_spec"]["sha256"],
                                   "reason": f"layer revision: {table}/{layer} version {new_version}"})
    return {"state": new_state, "layer": f"{table}/{layer}", "documents_revised": len(targets), "receipt": receipt,
            "bytes_read": bytes_read, "seconds_read": round(t_read, 3), "seconds_freeze": round(time.perf_counter() - t0, 3),
            "seconds": round(time.perf_counter() - started, 3), "parts_changed": sum(1 for k, v in new_binding.items() if binding.get(k) != v),
            "manifest_sha256": frozen["manifest_sha256"]}


__all__ = ["bundle_equivalence", "revise_layer"]
