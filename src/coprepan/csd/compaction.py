"""Compaction (contract section 6.1): parts of staging segments of one (table, layer) rewritten as cluster-pure segments.

Content-addressed: the parts keep their ids; each part's rows in the output are compared with its rows in the input before the
output is registered (``COMPACTED_SEGMENT``, ``compacted_from``); no frozen state is touched; a cluster whose parts already form
exactly one input segment is not rewritten (``unchanged_inputs``; no retirement candidate). Inputs stay where they are: taking
them out of service is retirement, a separate act under a recorded decision (``Store.retire``).
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Iterable

from .store import Store, StoreError

MIXED = "mixed"


def _write(store: Store, table, schema, row_groups_rows: int):
    import pyarrow.parquet as pq

    path = store.tmp_dir() / f"{uuid.uuid4().hex}.parquet"
    ints = [f.name for f in schema if str(f.type) in ("int64", "int32")]
    with pq.ParquetWriter(path, schema, compression="zstd", compression_level=9, write_statistics=True,
                          use_dictionary=[f.name for f in schema if f.name not in ints],
                          column_encoding={c: "DELTA_BINARY_PACKED" for c in ints}) as writer:
        writer.write_table(table, row_group_size=max(row_groups_rows, 1))
    return path, max(1, -(-len(table) // max(row_groups_rows, 1)))


def candidates(store: Store, table: str, layer: str) -> list[str]:
    """The available staging segments of one (table, layer)."""
    return [s for s, h in sorted(store.segments().items(), key=lambda kv: kv[1]["seq"])
            if h["table"] == table and h["layer"] == layer and h["cluster"] == MIXED and store.available(s)]


def compact(store: Store, table: str, layer: str, *, inputs: Iterable[str] | None = None, intake_id: str | None = None,
            row_group_rows: int = 1_000_000) -> dict[str, Any]:
    import pyarrow as pa
    import pyarrow.parquet as pq

    started = time.perf_counter()
    inputs = list(inputs) if inputs is not None else candidates(store, table, layer)
    intake_id = intake_id or f"compaction-{uuid.uuid4().hex[:12]}"
    headers = {s: store.segments()[s] for s in inputs}
    for s, h in headers.items():
        if (h["table"], h["layer"]) != (table, layer):
            raise StoreError(f"{s} holds {h['table']}/{h['layer']}, not {table}/{layer}")
        if not store.available(s):
            raise StoreError(f"{s} is not available")
    # group the parts by (columns, cluster); a part held by several inputs is taken once
    groups: dict[tuple[tuple[str, ...], str], list[tuple[str, dict[str, Any]]]] = {}
    seen: set[str] = set()
    counts: dict[str, int] = {}       # parts per input, counted from the catalogue (parts_count is informative, section 6.2)
    for s in inputs:
        catalogue = store.catalogue_parts(s)
        counts[s] = len(catalogue)
        for p in catalogue:
            if p["part_id"] in seen:
                continue
            seen.add(p["part_id"])
            groups.setdefault((tuple(headers[s]["columns"]), p["cluster"]), []).append((s, p))
    tables: dict[str, Any] = {}
    written, unchanged, bytes_read = [], [], 0
    for (columns, cluster), members in sorted(groups.items(), key=lambda kv: kv[0][1]):
        sources = {s for s, _p in members}
        if len(sources) == 1:
            only = next(iter(sources))
            if counts[only] == len(members):
                unchanged.append(only)
                continue
        slices = []
        for s, p in members:
            if s not in tables:
                tables[s] = pq.read_table(store.object_path(s))
                bytes_read += store.segments()[s]["bytes"]
            slices.append(tables[s].slice(p["row_start"], p["rows"]))
        schema = slices[0].schema
        out = pa.concat_tables([t.cast(schema) for t in slices]) if slices else None
        path, groups_written = _write(store, out, schema, row_group_rows)
        check = pq.read_table(path)
        offset = 0
        for (s, p), original in zip(members, slices):
            if not check.slice(offset, p["rows"]).equals(original):
                raise StoreError(f"compaction: part {p['part_id']} differs after rewriting; nothing registered")
            offset += p["rows"]
        parts = [{"part_id": p["part_id"], "document_id": p["document_id"], "content_digest": p["content_digest"],
                  "rows": p["rows"], "anchor": p.get("anchor"), "binds": p["binds"], "cluster": p["cluster"]} for _s, p in members]
        header = store.add_segment(path, table=table, layer=layer, columns=list(columns), parts=parts, intake=intake_id,
                                   cluster=cluster, compacted_from=sorted(sources), row_groups=groups_written)
        written.append(header)
    retirable = [s for s in inputs if s not in unchanged]
    return {"table": table, "layer": layer, "inputs": len(inputs), "written": [h["segment"] for h in written],
            "segments_written": len(written), "bytes_written": sum(h["bytes"] for h in written), "bytes_read": bytes_read,
            "unchanged_inputs": unchanged, "retirement_candidates": retirable, "seconds": round(time.perf_counter() - started, 3)}


__all__ = ["compact", "candidates"]
