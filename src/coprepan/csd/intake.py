"""Intake: documents in, parts out (contract sections 3, 4, 5) -- CO.PRE.PAN's implementation.

A producer (a corpus adapter) hands over one document at a time as ``{table: {layer: rows}}``. The intake

* checks every row against its layer's columns and the registered types (section 4; an unregistered column is refused);
* computes each part's content digest and bound part id (section 3);
* writes a part only if no segment of the store holds that part id yet -- an unchanged part is reused, never written again;
* writes the new parts into segments of one (table, layer): cluster-pure (one segment per cluster) or staging (``cluster: mixed``,
  one segment per (table, layer) for a small, frequent intake; section 5), with row groups of at least ``row_group_rows`` rows
  wherever a segment has that many, and ``DELTA_BINARY_PACKED`` for integer columns;
* returns the binding it produced: ``(table, layer, document or group) -> part id``. Freezing it is a separate act (``release``).

Memory stays bounded when the producer delivers documents grouped by cluster and calls :meth:`Intake.close_cluster`.
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Callable, Mapping, Sequence

from . import types as T
from .identity import DigestBuilder, bound_part_id, canonical
from .spec import CorpusSpec, TableSpec
from .store import Store, StoreError, utc_now

MIXED = "mixed"
CORPUS = "corpus"


class IntakeRefused(ValueError):
    pass


class SegmentWriter:
    def __init__(self, store: Store, table: str, layer: str, columns: Sequence[str], tags: Mapping[str, str | None],
                 cluster: str, intake_id: str, row_group_rows: int):
        import pyarrow as pa

        self.store, self.table, self.layer, self.cluster, self.intake_id = store, table, layer, cluster, intake_id
        self.columns = sorted(columns)
        self.tags = {c: tags[c] for c in self.columns}
        fields = [pa.field("part_id", pa.string()), pa.field("document_id", pa.string()), pa.field("row_ix", pa.int32())]
        fields += [T.field(c, self.tags[c]) for c in self.columns]
        self.schema = pa.schema(fields, metadata={b"csd_table": table.encode(), b"csd_layer": layer.encode()})
        self.row_group_rows = row_group_rows
        self.path = store.tmp_dir() / f"{uuid.uuid4().hex}.parquet"
        self.writer = None
        self.batches: list[Any] = []
        self.buffered = 0
        self.buffered_bytes = 0
        self.flush_bytes = 128 << 20          # a row group is written at row_group_rows rows or at this many buffered bytes
        self.rows = 0
        self.parts: list[dict[str, Any]] = []
        self.row_groups = 0
        self.bytes_in = 0

    def add(self, meta: dict[str, Any], rows: list[Mapping[str, Any]]) -> None:
        import pyarrow as pa

        n = len(rows)
        arrays = [pa.array([meta["part_id"]] * n, pa.string()), pa.array([meta["document_id"]] * n, pa.string()),
                  pa.array(range(n), pa.int32())]
        for c in self.columns:
            arrays.append(pa.array(T.encode_column(c, self.tags[c], [r.get(c) for r in rows]), T.arrow_type(self.tags[c])))
        if n:
            batch = pa.RecordBatch.from_arrays(arrays, schema=self.schema)
            self.batches.append(batch)
            self.bytes_in += batch.nbytes
            self.buffered_bytes += batch.nbytes
        self.buffered += n
        self.rows += n
        self.parts.append({**meta, "rows": n, "cluster": meta["cluster"]})
        if self.buffered >= self.row_group_rows or self.buffered_bytes >= self.flush_bytes:
            self._flush()

    def _open(self):
        import pyarrow.parquet as pq

        if self.writer is None:
            ints = [f.name for f in self.schema if str(f.type) in ("int64", "int32")]
            self.writer = pq.ParquetWriter(self.path, self.schema, compression="zstd", compression_level=9, write_statistics=True,
                                           use_dictionary=[f.name for f in self.schema if f.name not in ints],
                                           column_encoding={c: "DELTA_BINARY_PACKED" for c in ints})

    def _flush(self) -> None:
        import pyarrow as pa

        if not self.batches:
            return
        self._open()
        table = pa.Table.from_batches(self.batches, schema=self.schema)
        self.writer.write_table(table, row_group_size=max(len(table), 1))
        self.row_groups += 1
        self.batches, self.buffered, self.buffered_bytes = [], 0, 0

    def close(self) -> dict[str, Any]:
        self._flush()
        self._open()          # a segment of empty parts only is still a file with its schema
        self.writer.close()
        return self.store.add_segment(self.path, table=self.table, layer=self.layer, columns=self.columns, parts=self.parts,
                                      intake=self.intake_id, cluster=self.cluster, row_groups=self.row_groups)


class Intake:
    def __init__(self, store: Store, spec: CorpusSpec, *, intake_id: str, staging: bool = False, row_group_rows: int = 1_000_000,
                 rows_per_segment: int | None = None, check_types: bool = True, max_buffer_bytes: int = 1536 << 20,
                 part_lookup: Callable[[str], bool] | None = None):
        self.store, self.spec, self.intake_id, self.staging = store, spec, intake_id, staging
        self.max_buffer_bytes = max_buffer_bytes      # all open segment writers together (Arrow bytes), section 4 of the docs
        self.buffered_total = 0
        self.row_group_rows = row_group_rows
        self.rows_per_segment = rows_per_segment if rows_per_segment is not None else (spec.rows_per_segment or 0)
        self.binding: dict[tuple[str, str, str], str] = {}
        self.cluster_of: dict[str, str] = {}
        self.order: list[str] = []
        self.groups: dict[str, list[str]] = {}
        self.writers: dict[tuple[str, str, str], SegmentWriter] = {}
        self.written_here: set[str] = set()
        self.segments: list[dict[str, Any]] = []
        self.stats = {"documents": 0, "groups": 0, "parts_new": 0, "parts_reused": 0, "rows_new": 0, "rows_reused": 0}
        self.started = time.perf_counter()
        self.started_utc = utc_now()
        self.types = store.types()
        self.check_types = check_types
        # the reuse test is a lookup: either the store's location index (loaded once, every catalogue read) or a lookup the
        # caller keeps (the incremental work index: only new segments are read; press_incremental)
        self.part_lookup = part_lookup
        if part_lookup is None:
            self.store.location_index()
        self.withdrawn = set(store.withdrawn())   # section 6.3: refused from a new source and from a delta (freeze checks the latter)

    def _refuse_withdrawn(self, document_id: str) -> None:
        if document_id in self.withdrawn:
            raise IntakeRefused(f"{document_id}: withdrawn (section 6.3); an intake refuses it")

    # --- one document -----------------------------------------------------------------------------------------------------------
    def add_document(self, document_id: str, tables: Mapping[str, Mapping[str, list[Mapping[str, Any]]]]) -> dict[str, str]:
        spec = self.spec
        self._refuse_withdrawn(document_id)
        if document_id in self.cluster_of:
            raise IntakeRefused(f"{document_id}: delivered twice in one intake")
        docs = tables.get(spec.documents_table) or {}
        dspec = spec.table(spec.documents_table)
        base_rows = docs.get(dspec.base)
        if not base_rows or len(base_rows) != 1:
            raise IntakeRefused(f"{document_id}: the documents table's base layer needs exactly one row")
        merged: dict[str, Any] = {}
        for layer, rows in docs.items():
            if len(rows) != 1:
                raise IntakeRefused(f"{document_id}: documents layer {layer} has {len(rows)} rows, not one")
            merged.update(rows[0])
        cluster = "|".join(spec.cluster_null if merged.get(c) in (None, "") else str(merged[c]) for c in spec.cluster) or CORPUS
        doc_parts: dict[str, str] = {}
        for table in [dspec] + [t for t in spec.tables if t.name != spec.documents_table and t.kind != "corpus_scoped"]:
            layers = tables.get(table.name)
            if not layers:
                continue
            unknown = set(layers) - set(table.layers)
            if unknown:
                raise IntakeRefused(f"{document_id}: {table.name} has no layer(s) {sorted(unknown)}")
            if table.base not in layers:
                raise IntakeRefused(f"{document_id}: {table.name} without its base layer {table.base}")
            base_id = None
            for layer in [table.base] + [l for l in table.layers if l != table.base and l in layers]:
                pid = self._part(table, layer, document_id, layers[layer], base_rows=layers[table.base], merged=merged,
                                 doc_parts=doc_parts, anchor=None if layer == table.base else base_id, cluster=cluster)
                if layer == table.base:
                    base_id = pid
                if table.name == spec.documents_table:
                    doc_parts[layer] = pid
        self.cluster_of[document_id] = cluster
        self.order.append(document_id)
        self.stats["documents"] += 1
        return doc_parts

    def add_table(self, table_name: str, document_id: str, layers: Mapping[str, list[Mapping[str, Any]]], *, cluster: str) -> None:
        """Parts of one table for a document whose other tables are bound elsewhere (a state-scoped table such as text reuse,
        recomputed per state for documents of earlier intakes). Only for layers without pins and document-level readings."""
        self._refuse_withdrawn(document_id)
        table = self.spec.table(table_name)
        if table.kind != "release_wide" or table.name == self.spec.documents_table:
            raise IntakeRefused(f"{table_name}: add_table takes a release_wide table other than the documents table")
        base_id = None
        for layer in [table.base] + [l for l in table.layers if l != table.base and l in layers]:
            lspec = self.spec.layers[layer]
            if lspec.pins or lspec.on_document_layers:
                raise IntakeRefused(f"{layer}: a layer with pins or document-level readings is delivered with its document")
            pid = self._part(table, layer, document_id, layers[layer], base_rows=layers[table.base], merged={}, doc_parts={},
                             anchor=None if layer == table.base else base_id, cluster=cluster)
            if layer == table.base:
                base_id = pid

    def add_layer_part(self, table_name: str, layer: str, document_id: str, rows: list[Mapping[str, Any]], *, anchor_part: str | None,
                       merged: Mapping[str, Any], doc_parts: Mapping[str, str], cluster: str) -> str:
        """One part of ONE layer of a document whose other parts are bound already -- a layer revision (a new layer version,
        a new instrument run). The rows must come from a verified state (their anchors were checked when they were first taken
        in); every other part of the document is carried by the caller unchanged."""
        self._refuse_withdrawn(document_id)
        table = self.spec.table(table_name)
        if layer == table.base or table.kind == "corpus_scoped":
            raise IntakeRefused(f"{table_name}/{layer}: a layer revision takes a stand-off layer of a document table")
        if table.anchor:
            base_rows = [{c: r[c] for c in table.anchor} for r in rows]       # anchors already checked in the source state
        else:
            base_rows = [{} for _ in rows]
        return self._part(table, layer, document_id, rows, base_rows=base_rows, merged=merged, doc_parts=doc_parts,
                          anchor=anchor_part, cluster=cluster)

    def add_computed(self, table_name: str, document_id: str, rows: list[Mapping[str, Any]], *, pins: Mapping[str, Any],
                     cluster: str) -> str:
        """The one part of a one-layer table computed from a part bound elsewhere (a linguistic layer over stored tokens). Its pins
        are those of the part it was computed from (``pins``: that part's binds); a freeze refuses them when they differ."""
        self._refuse_withdrawn(document_id)
        table = self.spec.table(table_name)
        if table.kind == "corpus_scoped" or len(table.layers) != 1 or table.name == self.spec.documents_table \
                or self.spec.layers[table.base].on_document_layers:
            raise IntakeRefused(f"{table_name}: add_computed takes a one-layer document table without document-level readings")
        return self._part(table, table.base, document_id, rows, base_rows=rows, merged=pins, doc_parts={}, anchor=None,
                          cluster=cluster)

    def restate_part(self,table_name: str, layer: str, key: str, rows: list[Mapping[str, Any]], *, entry: Mapping[str, Any],
                     cluster: str) -> str:
        """One stored part bound again under this intake's specification, in which only the layer's admission status differs from
        the status the part was bound under -- a declared status change (``restate``), never an instrument run. ``entry`` is the
        part's catalogue entry: its version, pins, document-level readings and anchor are kept. The rows, read back from its
        segment, must give its content digest, and the binds this specification gives must be the entry's but for the status;
        otherwise the part is refused before anything is written. Returns the new part id."""
        self._refuse_withdrawn(key)
        table = self.spec.table(table_name)
        lspec = self.spec.layers[layer]
        columns = table.layer_columns(layer)
        builder = DigestBuilder(key, layer, columns)
        for row in rows:
            if set(row) != set(columns):
                raise IntakeRefused(f"{key}: {table_name}/{layer}: the rows read back are not the layer's columns")
            builder.add(row)
        if builder.hexdigest() != entry["content_digest"]:
            raise IntakeRefused(f"{key}: {table_name}/{layer}: the rows read back do not give the part's content digest")
        old = dict(entry["binds"])
        merged = {p: old.get(p) for p in lspec.pins}
        if "meta" in lspec.version:
            merged[lspec.version["meta"]] = old.get("layer_version")
        doc_parts = {o: old.get(f"on:{o}") for o in lspec.on_document_layers}
        version = lspec.version["constant"] if "constant" in lspec.version else merged[lspec.version["meta"]]
        would = {"layer_version": version, "status": lspec.status, **{p: merged[p] for p in lspec.pins},
                 **{f"on:{o}": doc_parts[o] for o in lspec.on_document_layers}}
        if canonical(would) != canonical({**old, "status": lspec.status}):
            raise IntakeRefused(f"{key}: {table_name}/{layer}: the specification binds it otherwise than by its status")
        if layer == table.base:
            base_rows = rows
        elif table.anchor:
            base_rows = [{c: r[c] for c in table.anchor} for r in rows]
        else:
            base_rows = [{} for _ in rows]
        pid = self._part(table, layer, key, rows, base_rows=base_rows, merged=merged, doc_parts=doc_parts,
                         anchor=entry.get("anchor"), cluster=cluster)
        if pid != bound_part_id(entry["content_digest"], would, entry.get("anchor")):
            raise IntakeRefused(f"{key}: {table_name}/{layer}: the new part is not the old content under the new status")
        return pid

    def forget(self, document_id: str) -> None:
        """Take a document delivered in this intake out of its binding again (a newer version of the same work arrived later in
        the same intake). Its parts stay stored -- unbound, never deleted."""
        if document_id not in self.cluster_of:
            raise IntakeRefused(f"{document_id} was not delivered in this intake")
        for key in [k for k in self.binding if k[2] == document_id]:
            del self.binding[key]
        del self.cluster_of[document_id]
        self.order.remove(document_id)
        self.stats["documents"] -= 1

    def add_group(self, table_name: str, group_key: str, layers: Mapping[str, list[Mapping[str, Any]]]) -> None:
        table = self.spec.table(table_name)
        if table.kind != "corpus_scoped":
            raise IntakeRefused(f"{table_name} is not corpus_scoped")
        if group_key in self.groups.setdefault(table_name, []):
            raise IntakeRefused(f"{table_name}/{group_key}: delivered twice")
        base_id = None
        for layer in [table.base] + [l for l in table.layers if l != table.base and l in layers]:
            pid = self._part(table, layer, group_key, layers[layer], base_rows=layers[table.base], merged={}, doc_parts={},
                             anchor=None if layer == table.base else base_id, cluster=CORPUS)
            if layer == table.base:
                base_id = pid
        self.groups[table_name].append(group_key)
        self.stats["groups"] += 1

    def _part(self, table: TableSpec, layer: str, key: str, rows: list[Mapping[str, Any]], *, base_rows, merged, doc_parts,
              anchor: str | None, cluster: str) -> str:
        lspec = self.spec.layers[layer]
        columns = table.layer_columns(layer)
        want = set(columns)
        clean = []
        for row in rows:
            if table.doc_column in row and table.doc_column not in want:
                if row[table.doc_column] != key:
                    raise IntakeRefused(f"{key}: a {table.name} row names another document {row[table.doc_column]!r}")
                row = {k: v for k, v in row.items() if k != table.doc_column}
            if set(row) != want:
                raise IntakeRefused(f"{key}: {table.name}/{layer}: row keys {sorted(set(row) ^ want)[:6]} differ from the layer's "
                                    "columns (one key set per table, section 4.1)")
            clean.append(row)
        if layer != table.base:
            if table.anchor:
                keys = {tuple(r[c] for c in table.anchor) for r in base_rows}
                stray = [r for r in clean if tuple(r[c] for c in table.anchor) not in keys]
                if stray:
                    raise IntakeRefused(f"{key}: {table.name}/{layer}: {len(stray)} row(s) anchor on no base row")
            elif len(clean) != len(base_rows):
                raise IntakeRefused(f"{key}: {table.name}/{layer}: {len(clean)} rows for {len(base_rows)} base rows (row_ix anchor)")
        if self.check_types:
            registered = self.types.get(table.name, {})
            missing = [c for c in columns if c not in registered]
            if missing:
                raise IntakeRefused(f"{table.name}: column(s) {missing} not registered (section 4.4: register before ingesting)")
        version = lspec.version.get("constant") if "constant" in lspec.version else merged.get(lspec.version["meta"])
        if version is None:
            raise IntakeRefused(f"{key}: layer {layer} has no version")
        binds: dict[str, Any] = {"layer_version": version, "status": lspec.status}
        for pin in lspec.pins:
            binds[pin] = merged.get(pin)
        for other in lspec.on_document_layers:
            binds[f"on:{other}"] = doc_parts.get(other)
        builder = DigestBuilder(key, layer, columns)
        for row in clean:
            builder.add(row)
        digest = builder.hexdigest()
        pid = bound_part_id(digest, binds, anchor)
        self.binding[(table.name, layer, key)] = pid
        if pid in self.written_here or (self.part_lookup(pid) if self.part_lookup else self.store.has_part(pid)):
            self.stats["parts_reused"] += 1
            self.stats["rows_reused"] += len(clean)
            return pid
        seg_cluster = MIXED if self.staging and cluster != CORPUS else cluster
        wkey = (table.name, layer, seg_cluster)
        writer = self.writers.get(wkey)
        if writer is None:
            writer = self.writers[wkey] = SegmentWriter(self.store, table.name, layer, columns, self.types.get(table.name, {}),
                                                        seg_cluster, self.intake_id, self.row_group_rows)
        before = writer.buffered_bytes
        writer.add({"part_id": pid, "document_id": key, "content_digest": digest, "anchor": anchor, "binds": binds,
                    "cluster": cluster}, clean)
        self.buffered_total += writer.buffered_bytes - before
        if self.buffered_total > self.max_buffer_bytes:            # bounded memory: the largest buffers become row groups
            for w in sorted(self.writers.values(), key=lambda w: -w.buffered_bytes):
                if self.buffered_total <= self.max_buffer_bytes // 2:
                    break
                self.buffered_total -= w.buffered_bytes
                w._flush()
            self.stats["buffer_flushes"] = self.stats.get("buffer_flushes", 0) + 1
        self.written_here.add(pid)
        self.stats["parts_new"] += 1
        self.stats["rows_new"] += len(clean)
        if self.rows_per_segment and writer.rows >= self.rows_per_segment:
            self.buffered_total -= writer.buffered_bytes
            self.segments.append(self.writers.pop(wkey).close())
        return pid

    # --- closing ----------------------------------------------------------------------------------------------------------------
    def close_cluster(self, cluster: str) -> None:
        """Close the segments of one cluster (the producer has delivered every document of it)."""
        for wkey in [k for k in self.writers if k[2] == cluster]:
            self.buffered_total -= self.writers[wkey].buffered_bytes
            self.segments.append(self.writers.pop(wkey).close())

    def close(self, *, provenance: Mapping[str, Any] | None = None) -> dict[str, Any]:
        for wkey in list(self.writers):
            self.segments.append(self.writers.pop(wkey).close())
        receipt = {"intake": self.intake_id, "started_utc": self.started_utc, "finished_utc": utc_now(),
                   "seconds": round(time.perf_counter() - self.started, 3), "staging": self.staging, **self.stats,
                   "segments_written": len(self.segments), "bytes_written": sum(s["bytes"] for s in self.segments),
                   "provenance": dict(provenance or {})}
        self.store.append_intake(receipt)
        self.store.append_registry({"event": "INTAKE", "intake": self.intake_id, "segments": len(self.segments),
                                    "parts_new": self.stats["parts_new"], "parts_reused": self.stats["parts_reused"]})
        return receipt


__all__ = ["Intake", "IntakeRefused", "SegmentWriter", "MIXED", "CORPUS"]
