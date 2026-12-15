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


# When compaction is due: measured per (table, layer), outside any intake (an intake only appends staging segments). The
# thresholds are a PROPOSAL (Phase III report §5; no operator decision): a regular, on-demand run compacts a (table, layer) when
# one criterion is met. Compaction keeps part ids and every frozen state readable; retiring the inputs is a separate decision and
# never removes a last copy (Store.retire refuses).
POLICY_PROPOSAL = {"min_staging_segments": 64, "min_staging_bytes": 512 << 20, "max_staging_age_hours": 7 * 24,
                   "max_partial_rows": 50_000}


def due(store: Store, *, state_id: str | None = None, policy: dict[str, Any] | None = None, now: str | None = None) -> dict[str, Any]:
    """Per (table, layer): staging segments, their bytes, the oldest one's age, and -- for ``state_id`` -- how many parts its
    binding lists one by one (PARTIAL segments: the cost compaction removes); and which criterion, if any, makes it due."""
    import datetime as dt

    policy = {**POLICY_PROPOSAL, **(policy or {})}
    now_dt = dt.datetime.fromisoformat((now or dt.datetime.now(dt.timezone.utc).isoformat()).replace("Z", "+00:00"))
    partial: dict[tuple[str, str], int] = {}
    if state_id:
        import pyarrow.parquet as pq

        for r in pq.read_table(store.release_dir(state_id) / "PARTS.parquet", columns=["table", "layer"]).to_pylist():
            partial[(r["table"], r["layer"])] = partial.get((r["table"], r["layer"]), 0) + 1
    groups: dict[tuple[str, str], dict[str, Any]] = {}
    done = compacted_inputs(store)
    for sha, h in store.segments().items():
        if h["cluster"] != MIXED or not store.available(sha) or sha in done:
            continue
        g = groups.setdefault((h["table"], h["layer"]), {"staging_segments": 0, "staging_bytes": 0, "oldest_utc": None})
        g["staging_segments"] += 1
        g["staging_bytes"] += int(h["bytes"])
        if g["oldest_utc"] is None or h["written_utc"] < g["oldest_utc"]:
            g["oldest_utc"] = h["written_utc"]
    out = []
    for key in sorted(set(groups) | set(partial)):
        g = groups.get(key, {"staging_segments": 0, "staging_bytes": 0, "oldest_utc": None})
        age_h = ((now_dt - dt.datetime.fromisoformat(g["oldest_utc"].replace("Z", "+00:00"))).total_seconds() / 3600
                 if g["oldest_utc"] else 0.0)
        why = [name for name, hit in (
            ("staging_segments", g["staging_segments"] >= policy["min_staging_segments"]),
            ("staging_bytes", g["staging_bytes"] >= policy["min_staging_bytes"]),
            ("staging_age", g["staging_segments"] >= 2 and age_h >= policy["max_staging_age_hours"]),
            ("partial_rows", partial.get(key, 0) >= policy["max_partial_rows"])) if hit]
        out.append({"table": key[0], "layer": key[1], **g, "oldest_age_hours": round(age_h, 2), "partial_rows": partial.get(key, 0),
                    "due": bool(why) and g["staging_segments"] >= 1, "because": why})
    return {"policy": policy, "policy_status": "PROPOSAL", "state": state_id, "pairs": out,
            "due_pairs": sum(1 for r in out if r["due"])}


def compacted_inputs(store: Store) -> set[str]:
    """Staging segments an available compacted segment names in ``compacted_from``: every part of such an input has a newer,
    cluster-pure location (an input is rewritten whole or not at all), so it is compacted already -- retiring it is a decision
    of its own, compacting it again would only write the same parts once more."""
    return {s for sha, h in store.segments().items() if h.get("compacted_from") and store.available(sha) for s in h["compacted_from"]}


def candidates(store: Store, table: str, layer: str) -> list[str]:
    """The available staging segments of one (table, layer) that are not compacted already."""
    done = compacted_inputs(store)
    return [s for s, h in sorted(store.segments().items(), key=lambda kv: kv[1]["seq"])
            if h["table"] == table and h["layer"] == layer and h["cluster"] == MIXED and store.available(s) and s not in done]


def run_due(store: Store, *, state_id: str | None = None, policy: dict[str, Any] | None = None, dry_run: bool = False,
            now: str | None = None) -> dict[str, Any]:
    """The regular compaction run: every (table, layer) that ``due`` finds due is compacted (its open staging segments), nothing
    else. Run OUTSIDE an intake, by a caller that holds the store's writer lock (``Store.writer``): readers are not disturbed
    (part ids keep resolving; a frozen state is never touched) and no intake writes meanwhile. Retirement of the inputs is not
    part of it (a recorded decision, ``Store.retire``)."""
    started = time.perf_counter()
    plan = due(store, state_id=state_id, policy=policy, now=now)
    runs = []
    for pair in plan["pairs"]:
        if not pair["due"]:
            continue
        if dry_run:
            runs.append({"table": pair["table"], "layer": pair["layer"], "because": pair["because"], "dry_run": True})
            continue
        out = compact(store, pair["table"], pair["layer"])
        store.refresh()
        runs.append({"because": pair["because"], **{k: out[k] for k in ("table", "layer", "inputs", "segments_written", "bytes_written",
                                                                         "bytes_read", "seconds")},
                     "retirement_candidates": len(out["retirement_candidates"])})
    return {"policy": plan["policy"], "policy_status": plan["policy_status"], "due_pairs": plan["due_pairs"], "runs": runs,
            "seconds": round(time.perf_counter() - started, 3)}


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


__all__ = ["compact", "candidates", "compacted_inputs", "due", "run_due"]
