"""The scientific dataset store (contract sections 5, 6, 6.1, 6.2) -- CO.PRE.PAN's implementation.

Layout below the store root (the same paths as the CO.RA.PAN prototype, so one reader serves both)::

    STORE.json                              format, creation, implementation
    TYPES.json                              {table: {column: logical type}} -- section 4
    objects/<aa>/<sha256>.parquet           segments: rows of many parts of ONE (table, layer); write-once, read-only
    segments/<sha256>.json                  catalogue header (section 6.2 form): segment-level fields, hoisted binds
    segments/<sha256>.parts.parquet         catalogue parts table: part_id, document_id, content_digest, rows, row_start, anchor,
                                            binds (the non-hoisted rest, canonical JSON), cluster
                                            (this writer's form; the reader also accepts a header with embedded ``parts``,
                                            section 5 -- contract 3.3 section 6.2: a reader accepts both forms)
    REGISTRY.jsonl                          append-only, hash-chained events of the open epoch; sealed epochs under
                                            provenance/registry/epoch-<kkkk>.jsonl (section 6.4, text 4.0 R4.10: SEAL closes epoch k, EPOCH_OPEN opens k+1)
    INTAKES.jsonl                           one receipt per intake
    COPY_ID                                 identity of this physical copy (section 6, revision 3); evidence is bound to it
    EVIDENCE.jsonl                          hash-chained verification evidence (section 9.2)
    releases/<state_id>/                    frozen states (release or working_state)
    retired/<aa>/<sha256>.parquet           segment objects out of service (moved by a recorded decision, never deleted)
    quarantine/<aa>/<sha256>.parquet        objects that held withdrawn documents (section 6.3); no reader, package or copy uses
                                            them; erasing them is a separate operator/legal decision, never this code's

Nothing in this module deletes a file. A segment object is never rewritten; a catalogue is never changed after it is written.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping

import uuid

from ..ordered_threads import ordered_map
from . import CONTRACT_REVISION
from ..canonical import replace_with_retry
from .identity import canonical, epoch_files, line_sha256, registry_head_problems, sha256_bytes, sha256_file

FORMAT = "crosscorpus-scientific-dataset/v1"
IMPLEMENTATION = "coprepan-csd/0.2"
COPY_BINDING = "COPY_ID.binding.json"      # the physical identity of the file that holds COPY_ID (copy state, never payload)
CATALOGUE_FORM = "json-header+parquet-parts/1"


class StoreError(RuntimeError):
    pass


def _file_names(directory: Path) -> set[str]:
    """The names of the files of one directory from one listing (normalised as the file system compares them)."""
    try:
        with os.scandir(directory) as entries:
            return {os.path.normcase(entry.name) for entry in entries if entry.is_file()}
    except (FileNotFoundError, NotADirectoryError):
        return set()


def utc_now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def write_json_once(path: Path, value: Any) -> str:
    """Write a JSON file that must not exist yet; return the SHA-256 of its bytes."""
    data = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "xb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    return sha256_bytes(data)


def replace_json(path: Path, value: Any) -> str:
    """A small mutable register (``TYPES.json``): written to a temporary file and moved into place."""
    data = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8")
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)
    return sha256_bytes(data)


class Store:
    def __init__(self, root: Path | str, *, create: bool = False, copy_state: Path | str | None = None):
        """``copy_state``: where this copy's ``COPY_ID`` and ``EVIDENCE.jsonl`` live, when not in the store itself. A package's
        ``data/`` store is opened with one OUTSIDE the bag (section 10, revision 3.2: copy state is never payload)."""
        self.root = Path(root)
        self.copy_state = Path(copy_state) if copy_state is not None else self.root
        meta = self.root / "STORE.json"
        if not meta.exists():
            if not create:
                raise StoreError(f"{self.root}: no scientific dataset store")
            self.root.mkdir(parents=True, exist_ok=True)
            write_json_once(meta, {"format": FORMAT, "implementation": IMPLEMENTATION, "catalogue_form": CATALOGUE_FORM,
                                   "created_utc": utc_now()})
        info = json.loads(meta.read_text(encoding="utf-8"))
        if info.get("format") != FORMAT:
            raise StoreError(f"{self.root}: format {info.get('format')!r}, expected {FORMAT}")
        self.info = info
        copy_id = self.copy_state / "COPY_ID"
        if not copy_id.exists() and create and copy_state is None:
            copy_id.write_text(f"copy-{uuid.uuid4().hex}\n", encoding="utf-8")
            self.copy_id = copy_id.read_text(encoding="utf-8").strip()
            self._write_copy_binding()
        self.copy_id = copy_id.read_text(encoding="utf-8").strip() if copy_id.exists() else None
        self._withdrawn: dict[str, dict[str, Any]] | None = None
        self._segments: dict[str, dict[str, Any]] | None = None
        self._header_sha: dict[str, str] = {}          # header file name -> SHA-256 of the bytes ``segments()`` parsed
        self._locations: dict[str, list[tuple[int, str, int, int]]] | None = None
        self._types: dict[str, dict[str, str | None]] | None = None

    def refresh(self) -> None:
        """Drop what this instance has cached (catalogue, locations, types, withdrawals), so the next read sees the store as it
        is on disk -- another writer (another instance, another process) may have added segments since."""
        self._withdrawn = self._segments = self._locations = self._types = None
        self._header_sha = {}

    def ensure_copy_id(self) -> str:
        """Give this copy its ``COPY_ID`` if it has none (a store written before revision 3, or a package opened with an outside
        ``copy_state``). Copy state is not store state: nothing is written to the registry (revision 3.2 lists no such event).
        A copy made by duplicating a directory keeps the original's id: whoever copies a store gives the copy a new one."""
        if self.copy_id is None:
            self.copy_state.mkdir(parents=True, exist_ok=True)
            path = self.copy_state / "COPY_ID"
            value = f"copy-{uuid.uuid4().hex}"
            with open(path, "x", encoding="utf-8") as handle:
                handle.write(value + "\n")
            self.copy_id = value
            self._write_copy_binding()
        return self.copy_id

    # --- the physical binding of COPY_ID (section 9.2: evidence is valid for one physical copy) ----------------------------------
    def _copy_identity(self) -> dict[str, Any]:
        path = self.copy_state / "COPY_ID"
        st = os.stat(path)
        try:
            resolved = str(path.resolve())
        except OSError:
            # a DFS share path can resolve to a backend server this workstation holds no credential for (WinError 1326): the
            # binding then names the path as given. Volume and file index stay the identity wherever the file system gives them.
            resolved = os.path.abspath(path)
        return {"dev": int(st.st_dev), "ino": int(st.st_ino), "path": resolved}

    def _write_copy_binding(self) -> None:
        tmp = self.copy_state / f"{COPY_BINDING}.tmp"
        tmp.write_text(json.dumps({"copy_id": self.copy_id, **self._copy_identity(), "bound_utc": utc_now()}, sort_keys=True),
                       encoding="utf-8")
        os.replace(tmp, self.copy_state / COPY_BINDING)

    def copy_binding_problem(self) -> str | None:
        """``None`` when ``COPY_ID`` is the id of THIS physical copy. ``COPY_ID.binding.json`` records the identity of the file
        that holds the id (volume and file index; the resolved path where a file system gives no index). A byte copy of the
        store -- a backup, a restore, a duplicated directory -- carries the id and its evidence but not the file identity, so it
        is found here; a move on the same volume keeps the identity and stays the same copy."""
        if self.copy_id is None:
            return "this copy has no COPY_ID"
        path = self.copy_state / COPY_BINDING
        if not path.exists():
            return f"COPY_ID {self.copy_id} is not bound to a physical copy (written before the binding existed): run verify"
        rec = json.loads(path.read_text(encoding="utf-8"))
        now = self._copy_identity()
        if rec.get("copy_id") != self.copy_id:
            return f"COPY_ID {self.copy_id} does not match its binding ({rec.get('copy_id')})"
        same = ((rec.get("dev"), rec.get("ino")) == (now["dev"], now["ino"]) if rec.get("ino") and now["ino"]
                else rec.get("path") == now["path"])
        if not same:
            return (f"COPY_ID {self.copy_id} was carried over from another physical copy (a backup, a restore or a duplicate):"
                    " this copy is not verified; verify gives it its own id")
        return None

    def copy_binding_status(self) -> str:
        """``BOUND``, ``UNBOUND`` (no binding yet: a copy cannot be told from its original), ``INHERITED`` (the id was carried
        over from another physical copy) or ``NO_COPY_ID`` -- what a reader exposes (revision-4 candidate R4.8)."""
        if self.copy_id is None:
            return "NO_COPY_ID"
        if not (self.copy_state / COPY_BINDING).exists():
            return "UNBOUND"
        return "BOUND" if self.copy_binding_problem() is None else "INHERITED"

    def bind_copy(self) -> dict[str, Any]:
        """The copy-state step that runs before any verification: a copy without an id gets one; an unbound id is bound to this
        physical copy; an id carried over from another copy is set aside (``COPY_ID.inherited-<id>``) and replaced by a new one,
        so that the other copy's evidence and seals never count here. Nothing is deleted."""
        if self.copy_id is None:
            self.ensure_copy_id()
            return {"action": "assigned", "copy": self.copy_id}
        problem = self.copy_binding_problem()
        if problem is None:
            return {"action": "unchanged", "copy": self.copy_id}
        if not (self.copy_state / COPY_BINDING).exists():
            self._write_copy_binding()
            return {"action": "bound", "copy": self.copy_id}
        old = self.copy_id
        os.replace(self.copy_state / "COPY_ID", self.copy_state / f"COPY_ID.inherited-{old}")
        os.replace(self.copy_state / COPY_BINDING, self.copy_state / f"{COPY_BINDING}.inherited-{old}")
        self.copy_id = None
        self.ensure_copy_id()
        return {"action": "replaced_inherited", "from": old, "copy": self.copy_id}

    @property
    def evidence_path(self) -> Path:
        return self.copy_state / "EVIDENCE.jsonl"

    def _require_own_store(self) -> None:
        """Another implementation's store is read and verified, never written (its STORE.json names who writes it)."""
        writer = str(self.info.get("implementation") or IMPLEMENTATION)
        if writer.split("/")[0] != IMPLEMENTATION.split("/")[0]:
            raise StoreError(f"{self.root}: STORE_OF_OTHER_CORPUS: a store of {writer!r} is not written by {IMPLEMENTATION}")

    # --- writer lock ----------------------------------------------------------------------------------------------------------
    @contextmanager
    def writer(self, holder: str) -> Iterator[None]:
        """One writer at a time: an exclusive lock file. It is never broken here; ``lock_recovery.recover`` takes over a lock
        whose owner provably no longer exists (host, pid and process start time recorded here), otherwise a person decides."""
        from .lock_recovery import own_lock_fields

        self._require_own_store()
        lock = self.root / ".writer.lock"
        try:
            with open(lock, "x", encoding="utf-8") as handle:
                handle.write(json.dumps({"holder": holder, "since": utc_now(), **own_lock_fields()}))
                handle.flush()
                os.fsync(handle.fileno())
        except FileExistsError:
            raise StoreError(f"{self.root}: another writer holds the store ({lock.read_text(encoding='utf-8')[:200]})") from None
        try:
            yield
        finally:
            os.replace(lock, self.root / ".writer.lock.released")

    # --- types (section 4) ----------------------------------------------------------------------------------------------------
    def types(self) -> dict[str, dict[str, str | None]]:
        if self._types is None:
            p = self.root / "TYPES.json"
            self._types = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        return self._types

    def register_types(self, declared: Mapping[str, Mapping[str, str | None]], *, source: str) -> list[str]:
        """Register column types. A new column is registered; a column registered all-null (``None``) takes its first concrete
        type; any other change is refused (explicit schema evolution: a new column or a new layer version). Returns what was new.

        Local restriction (CPD-0071, addendum of 2026-12-24): once a segment carries a column registered null, stored as text,
        that column can only become ``json`` or ``str``. A state binding such a segment and a later ``int`` one would return
        the number as text."""
        from .types import TAGS

        self._require_own_store()
        reg = json.loads(canonical(self.types()))
        new, conflicts = [], []
        for table, columns in declared.items():
            have = reg.setdefault(table, {})
            for column, tag in columns.items():
                if tag is not None and tag not in TAGS:
                    conflicts.append(f"{table}.{column}: unknown type {tag!r}")
                    continue
                old = have.get(column, "__absent__")
                if old is None and tag not in (None, "json") and self._holds_values(table, column):
                    # section 4 point 6: values stored under a null registration are JSON text, so their type is json
                    conflicts.append(f"{table}.{column}: segments already hold values as JSON text, the type is json, not {tag}")
                elif old is None and tag not in (None, "json", "str") and self._carries_column(table, column):
                    conflicts.append(f"{table}.{column}: segments already carry the column as text, the type is json or str, not {tag}")
                elif old == "__absent__" or (old is None and tag is not None):
                    have[column] = tag
                    new.append(f"{table}.{column}={tag}")
                elif tag is not None and tag != old:
                    conflicts.append(f"{table}.{column}: registered {old}, declared {tag}")
        if conflicts:
            raise StoreError("type registry: explicit schema evolution required: " + "; ".join(conflicts[:10]))
        if new:
            replace_json(self.root / "TYPES.json", reg)
            self.append_registry({"event": "TYPES", "source": source, "registered": new[:200], "count": len(new),
                                  "types_sha256": sha256_bytes(canonical(reg).encode("utf-8"))})
            self._types = reg
        return new

    def _carries_column(self, table: str, column: str) -> bool:
        return any(header["table"] == table and column in header["columns"] for header in self.segments().values())

    def _holds_values(self, table: str, column: str) -> bool:
        """Does any segment of ``table`` hold a value of ``column``? A segment that cannot be read counts as holding one: the
        answer only ever keeps a column from being typed as something other than ``json``."""
        import pyarrow.parquet as pq

        for sha, header in self.segments().items():
            if header["table"] != table or column not in header["columns"]:
                continue
            path = self.object_path(sha) if self.object_path(sha).is_file() else self.retired_path(sha)
            try:
                values = pq.read_table(path, columns=[column]).column(0)
                if values.null_count != len(values):
                    return True
            except (OSError, ValueError, KeyError):
                return True
        return False

    # --- segments, catalogues, locations (sections 5, 6.1, 6.2) ---------------------------------------------------------------
    def object_path(self, sha: str) -> Path:
        return self.root / "objects" / sha[:2] / f"{sha}.parquet"

    def retired_path(self, sha: str) -> Path:
        return self.root / "retired" / sha[:2] / f"{sha}.parquet"

    def quarantine_path(self, sha: str) -> Path:
        return self.root / "quarantine" / sha[:2] / f"{sha}.parquet"

    def withdrawn(self) -> dict[str, dict[str, Any]]:
        """document_id -> the WITHDRAW record that removed it (section 6.3), from the registry of every epoch."""
        if self._withdrawn is None:
            out: dict[str, dict[str, Any]] = {}
            for epoch in self.registry_epochs():
                for raw in epoch:
                    if b'"WITHDRAW"' not in raw:
                        continue
                    event = json.loads(raw)
                    if event.get("event") == "WITHDRAW":
                        for d in event["documents"]:
                            out.setdefault(d, {"decision": event["decision"], "basis": event["basis"]})
            self._withdrawn = out
        return self._withdrawn

    def segments(self) -> dict[str, dict[str, Any]]:
        """Catalogue headers by segment id."""
        if self._segments is None:
            segments: dict[str, dict[str, Any]] = {}
            digests: dict[str, str] = {}
            d = self.root / "segments"
            if d.exists():
                for name, data in ordered_map(lambda p: (p.name, p.read_bytes()), list(d.glob("*.json"))):
                    header = json.loads(data.decode("utf-8"))
                    segments[header["segment"]] = header
                    digests[name] = sha256_bytes(data)
            self._segments, self._header_sha = segments, digests        # whole or not at all
        return self._segments

    def header_sha256(self, sha: str) -> str | None:
        """SHA-256 of the header file of ``sha`` as ``segments()`` read and parsed it in this instance; ``None`` when it was
        not read from disk here (a segment added since)."""
        return self._header_sha.get(f"{sha}.json")

    def _catalogue_rows(self, sha: str, columns: list[str] | None = None) -> list[dict[str, Any]]:
        """The raw catalogue rows of one segment, in either form of section 6.2 (3.3): a header with embedded ``parts``
        (section 5; binds are objects), or a header with ``parts_table`` (``file`` beside the header, checked against its
        ``sha256`` before any use, location lookups included; binds are canonical text of the non-hoisted rest)."""
        header = self.segments()[sha]
        if "parts" in header:
            rows = [dict(p) for p in header["parts"]]
            return [{k: r.get(k) for k in columns} for r in rows] if columns else rows
        return self._parts_table(sha, columns).to_pylist()

    def _parts_table(self, sha: str, columns: list[str] | None = None) -> Any:
        """The parts table of one segment from **one** read: the bytes that are hashed are the bytes that are parsed. Checked on
        every read, never cached. Safe to call from several threads once ``segments()`` is loaded."""
        import pyarrow as pa
        import pyarrow.parquet as pq

        table = self.segments()[sha].get("parts_table")
        if not isinstance(table, dict) or not table.get("file") or not table.get("sha256"):
            raise StoreError(f"catalogue of {sha} has neither parts nor a parts_table")
        path = self.root / "segments" / Path(table["file"]).name
        try:
            data = path.read_bytes()
        except OSError:
            if path.is_file():                      # there and unreadable: the error itself, as before
                raise
            data = None
        if data is None or sha256_bytes(data) != table["sha256"]:
            raise StoreError(f"catalogue parts table of {sha} does not match its header")
        return pq.read_table(pa.BufferReader(data), columns=columns)

    def catalogue_parts(self, sha: str) -> list[dict[str, Any]]:
        """The parts of one segment, binds restored: ``binds_common`` merged with each part's own binds (both forms)."""
        common = self.segments()[sha].get("binds_common") or {}
        out = []
        for row in self._catalogue_rows(sha):
            own = row.get("binds") or {}
            row["binds"] = {**common, **(json.loads(own) if isinstance(own, str) else own)}
            out.append(row)
        return out

    def available(self, sha: str) -> bool:
        return self.object_path(sha).is_file()

    def location_index(self) -> dict[str, list[tuple[int, str, int, int]]]:
        """part_id -> [(seq, segment, row_start, rows)], every location (available or not), oldest first."""
        if self._locations is None:
            loc: dict[str, list[tuple[int, str, int, int]]] = {}
            lacking = [sha for sha, h in self.segments().items() if not isinstance(h.get("seq"), int)]
            if lacking:                     # section 5: seq orders the segments; relocation needs it (newest available)
                raise StoreError(f"{len(lacking)} catalogue(s) without seq (section 5), e.g. {lacking[0]}")
            wanted = ["part_id", "row_start", "rows"]

            def read(header: dict[str, Any]) -> tuple[dict[str, Any], Any]:     # in a thread: file read, hash, parquet
                return header, None if "parts" in header else self._parts_table(header["segment"], wanted)

            for header, table in ordered_map(read, sorted(self.segments().values(), key=lambda h: h["seq"])):
                for r in self._catalogue_rows(header["segment"], columns=wanted) if table is None else table.to_pylist():
                    if r.get("row_start") is None or r.get("rows") is None:
                        raise StoreError(f"catalogue of {header['segment']}: part {r.get('part_id')} without row_start/rows (section 5)")
                    loc.setdefault(r["part_id"], []).append((header["seq"], header["segment"], int(r["row_start"]),
                                                             int(r["rows"])))
            self._locations = loc
        return self._locations

    def has_part(self, part_id: str) -> bool:
        return part_id in self.location_index()

    def available_segments(self) -> set[str]:
        """The catalogued segments whose object is in service (``available``): one listing per object directory (at most 256),
        for a caller that resolves many parts at once (``current_location(..., available=)``) -- on a network share a look per
        part, and a look per segment, is the cost."""
        shas = list(self.segments())
        prefixes = sorted({sha[:2] for sha in shas})
        names = dict(zip(prefixes, list(ordered_map(lambda aa: _file_names(self.root / "objects" / aa), prefixes))))
        return {sha for sha in shas if os.path.normcase(f"{sha}.parquet") in names[sha[:2]]}

    def current_location(self, part_id: str, *, available: set[str] | None = None) -> tuple[str, int, int]:
        """(segment, row_start, rows) of the newest AVAILABLE segment holding the part; fail closed when there is none.
        ``available``: the set of ``available_segments()`` taken by the caller for this pass (otherwise one look per location)."""
        for seq, sha, start, rows in reversed(self.location_index().get(part_id, [])):
            if (sha in available) if available is not None else self.available(sha):
                return sha, start, rows
        raise StoreError(f"part {part_id}: no available location (retired without another copy, withdrawn or missing)")

    def next_seq(self) -> int:
        return max((h["seq"] for h in self.segments().values()), default=0) + 1

    def add_segment(self, tmp_file: Path, *, table: str, layer: str, columns: list[str], parts: list[dict[str, Any]],
                    intake: str, cluster: str, compacted_from: list[str] | None = None, row_groups: int | None = None,
                    withdrawal_of: str | None = None, derived_from: str | None = None) -> dict[str, Any]:
        """Register a written segment file: move it to its content address, write its catalogue, record the event
        (``SEGMENT``; ``COMPACTED_SEGMENT`` for a compaction output; ``DERIVED_SEGMENT`` for a package's rewrite of one source
        segment down to the cleared documents' parts)."""
        if compacted_from and derived_from:
            raise StoreError("a segment is either a compaction output or a minimised rewrite, not both")
        self._require_own_store()
        import pyarrow as pa
        import pyarrow.parquet as pq

        sha = sha256_file(tmp_file)
        dest = self.object_path(sha)
        if sha in self.segments():
            os.replace(tmp_file, self.root / ".tmp" / f"duplicate-{sha}.parquet")     # never two catalogues for one object
            raise StoreError(f"segment {sha} is already registered")
        dest.parent.mkdir(parents=True, exist_ok=True)
        replace_with_retry(tmp_file, dest)                    # a virus scanner may hold the file that was just written
        os.chmod(dest, 0o444)
        start = 0
        for p in parts:
            p["row_start"] = start
            start += int(p["rows"])
        keys = set.intersection(*(set(p["binds"]) for p in parts)) if parts else set()
        common = {k: parts[0]["binds"][k] for k in sorted(keys)
                  if all(canonical(p["binds"][k]) == canonical(parts[0]["binds"][k]) for p in parts)}
        table_rows = {
            "part_id": [p["part_id"] for p in parts], "document_id": [p["document_id"] for p in parts],
            "content_digest": [p["content_digest"] for p in parts], "rows": [int(p["rows"]) for p in parts],
            "row_start": [p["row_start"] for p in parts], "anchor": [p.get("anchor") for p in parts],
            "binds": [canonical({k: v for k, v in p["binds"].items() if k not in common}) for p in parts],
            "cluster": [p["cluster"] for p in parts]}
        schema = pa.schema([("part_id", pa.string()), ("document_id", pa.string()), ("content_digest", pa.string()),
                            ("rows", pa.int64()), ("row_start", pa.int64()), ("anchor", pa.string()), ("binds", pa.string()),
                            ("cluster", pa.string())])
        parts_path = self.root / "segments" / f"{sha}.parts.parquet"
        parts_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_parts = self.root / ".tmp" / f"{sha}.parts.parquet"
        pq.write_table(pa.table(table_rows, schema=schema), tmp_parts, compression="zstd", compression_level=9,
                       use_dictionary=["document_id", "anchor", "binds", "cluster"])
        os.replace(tmp_parts, parts_path)
        os.chmod(parts_path, 0o444)
        seq = self.next_seq()
        header = {"segment": sha, "seq": seq, "table": table, "layer": layer, "columns": columns, "rows": start,
                  "bytes": dest.stat().st_size, "cluster": cluster, "intake": intake, "written_utc": utc_now(),
                  "parts_count": len(parts), "binds_common": common, "row_groups": row_groups,
                  "parts_table": {"file": parts_path.name, "sha256": sha256_file(parts_path), "rows": len(parts)},
                  **({"compacted_from": compacted_from} if compacted_from else {}),
                  **({"withdrawal_of": withdrawal_of} if withdrawal_of else {}),
                  **({"derived_from": derived_from} if derived_from else {})}
        write_json_once(self.root / "segments" / f"{sha}.json", header)
        self.segments()[sha] = header
        if self._locations is not None:
            for p in parts:
                self._locations.setdefault(p["part_id"], []).append((seq, sha, p["row_start"], int(p["rows"])))
        event = "COMPACTED_SEGMENT" if compacted_from else "DERIVED_SEGMENT" if derived_from else "SEGMENT"
        self.append_registry({"event": event, "segment": sha, "seq": seq,
                              "table": table, "layer": layer, "rows": start, "bytes": header["bytes"], "parts": len(parts),
                              "cluster": cluster, "intake": intake, "catalogue_sha256": header["parts_table"]["sha256"],
                              **({"compacted_from": compacted_from} if compacted_from else {}),
                              **({"withdrawal_of": withdrawal_of} if withdrawal_of else {}),
                              **({"derived_from": derived_from} if derived_from else {})})
        return header

    def tmp_dir(self) -> Path:
        d = self.root / ".tmp"
        d.mkdir(parents=True, exist_ok=True)
        return d

    # --- retirement (section 6.1) ---------------------------------------------------------------------------------------------
    def retire(self, segments: Iterable[str], *, decision: str, actor: str) -> dict[str, Any]:
        """Move segment objects out of service (``retired/``; never deleted) under a recorded decision -- refused unless every part
        they hold has another available location outside the set."""
        self._require_own_store()
        segments = list(dict.fromkeys(segments))
        if not decision or not str(decision).strip():
            raise StoreError("retirement needs a recorded decision reference")
        out = set(segments)
        for sha in segments:
            if sha not in self.segments():
                raise StoreError(f"{sha}: not a segment of this store")
            if not self.available(sha):
                raise StoreError(f"{sha}: not available (already retired?)")
            missing = []
            for p in self.catalogue_parts(sha):
                if not any(s not in out and self.available(s) for _seq, s, _a, _b in self.location_index()[p["part_id"]]):
                    missing.append(p["part_id"])
            if missing:
                raise StoreError(f"{sha}: {len(missing)} part(s) have no other available location, e.g. {missing[0]}; nothing retired")
        for sha in segments:
            dest = self.retired_path(sha)
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(self.object_path(sha), dest)
            self.append_registry({"event": "RETIRE", "segment": sha, "decision": decision, "actor": actor})
        return {"retired": segments, "decision": decision}

    # --- registry (section 6; rotation and head: CO.RA.PAN handover 4, point 2) -------------------------------------------------
    def _registry_path(self) -> Path:
        return self.root / "REGISTRY.jsonl"

    def _last_line(self, path: Path) -> bytes | None:
        if not path.exists() or not path.stat().st_size:
            return None
        with open(path, "rb") as handle:
            size = path.stat().st_size
            handle.seek(max(0, size - (1 << 20)))
            lines = handle.read().splitlines()
        return lines[-1] if lines else None

    def _sealed_files(self) -> list[Path]:
        """The sealed epoch files in epoch order (text 4.0, R4.10): ``provenance/registry/epoch-<kkkk>.jsonl`` under the store
        root, the same relative path as in a package's ``data/``. A missing epoch, a gap, a duplicate ``k`` or a file at the
        pre-4.0 location ``registry/`` fails closed (no store of this implementation had rotated before 4.0).

        A package's ``data/`` is the exception, found by the file section 10 puts in it (``provenance/CSD_RELEASE.json``): there
        ``provenance/registry/epoch-<kkkk>.jsonl`` is the SOURCE store's registry prefix (section 10), not epochs of the payload's
        own chain, which is a single open epoch (``data/REGISTRY.jsonl``). Text 4.0 R4.10 and section 10 name the same relative
        path for the two; this is how this implementation keeps them apart (reported to CO.RA.PAN as a point for the next text)."""
        if (self.root / "provenance" / "CSD_RELEASE.json").is_file():
            return []
        files, problems = epoch_files(self.root / "provenance" / "registry")
        legacy = self.root / "registry"
        if legacy.is_dir() and any(legacy.glob("epoch-*.jsonl")):
            problems.append("sealed epochs lie at registry/, the location before text 4.0; the location is provenance/registry/")
        if problems:
            raise StoreError("registry epochs: " + "; ".join(problems))
        return files

    def _epoch(self) -> int:
        """The open epoch's number: the count of sealed epoch files (epoch 0 is the first)."""
        return len(self._sealed_files())

    def _sealed_path(self, k: int) -> Path:
        return self.root / "provenance" / "registry" / f"epoch-{k:04d}.jsonl"

    def append_registry(self, event: Mapping[str, Any]) -> str:
        """Append one event to the open epoch. The first line of an epoch has ``previous_line_sha256: null`` (section 6.4)."""
        self._require_own_store()
        path = self._registry_path()
        last = self._last_line(path)
        line = canonical({**event, "at_utc": utc_now(), "previous_line_sha256": None if last is None else line_sha256(last)})
        with open(path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        return line_sha256(line.encode("utf-8"))

    def registry_head(self) -> dict[str, Any]:
        """``{epoch, lines, last_line_sha256}`` (section 6.4): the state of the chain, recorded by every frozen state."""
        path = self._registry_path()
        lines = 0
        if path.exists():
            with open(path, "rb") as handle:
                lines = sum(1 for _ in handle)
        last = self._last_line(path)
        return {"epoch": self._epoch(), "lines": lines, "last_line_sha256": None if last is None else line_sha256(last)}

    def registry_epochs(self) -> list[list[bytes]]:
        """The lines (without newlines) of every epoch, sealed ones first, the open one last."""
        out = [f.read_bytes().splitlines() for f in self._sealed_files()]
        path = self._registry_path()
        out.append(path.read_bytes().splitlines() if path.exists() else [])
        return out

    def seal_epoch(self, *, reason: str) -> dict[str, Any]:
        """Rotation (section 6.4): ``{"event": "SEAL", "epoch": k}`` closes epoch k, whose file moves to
        ``provenance/registry/epoch-<kkkk>.jsonl``; epoch k+1 opens with ``{"event": "EPOCH_OPEN", "epoch": k+1, "sealed_head": <head of k
        including the SEAL line>}`` and ``previous_line_sha256: null``. A head recorded before the seal stays checkable."""
        k = self._epoch()
        self.append_registry({"event": "SEAL", "epoch": k, "reason": reason})
        sealed = self.registry_head()
        dest = self._sealed_path(k)
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.replace(self._registry_path(), dest)
        os.chmod(dest, 0o444)
        self.append_registry({"event": "EPOCH_OPEN", "epoch": k + 1, "sealed_head": sealed})
        return {"sealed": dest.name, "sealed_head": sealed}

    def check_registry(self) -> list[str]:
        """The whole registry is an unbroken chain of epochs: the current head is a state of it (section 6.4)."""
        try:
            head = self.registry_head()
            if head["lines"] == 0 and head["epoch"] == 0:
                return []
            return registry_head_problems(self.registry_epochs(), head)
        except StoreError as error:                       # R4.10: a missing or doubled epoch is a finding, never a crash
            return [str(error)]

    def check_head(self, head: Mapping[str, Any]) -> list[str]:
        """A recorded head is a state of this registry (section 6.4), also after later seals."""
        if head.get("lines", 0) == 0 and head.get("epoch", 0) == 0:
            return []
        try:
            return registry_head_problems(self.registry_epochs(), head)
        except StoreError as error:
            return [str(error)]

    def registry_prefix(self, head: Mapping[str, Any]) -> list[list[bytes]]:
        """The epochs up to ``head``, the last one cut at it -- what a package carries (section 10)."""
        problems = self.check_head(head)
        if problems:
            raise StoreError("; ".join(problems))
        epochs = self.registry_epochs()[: int(head["epoch"]) + 1]
        epochs[-1] = epochs[-1][: int(head["lines"])]
        return epochs

    # --- receipts and evidence ------------------------------------------------------------------------------------------------
    def append_intake(self, receipt: Mapping[str, Any]) -> None:
        with open(self.root / "INTAKES.jsonl", "a", encoding="utf-8", newline="\n") as handle:
            handle.write(canonical(receipt) + "\n")

    def intakes(self) -> list[dict[str, Any]]:
        p = self.root / "INTAKES.jsonl"
        return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []

    def release_dir(self, state_id: str) -> Path:
        return self.root / "releases" / state_id

    def states(self) -> list[str]:
        d = self.root / "releases"
        # a name starting with a dot is never a state: an interrupted freeze set aside (release.set_aside_unfinished)
        return sorted(p.name for p in d.iterdir() if not p.name.startswith(".") and (p / "CSD_RELEASE.json").exists()) if d.exists() else []

    def sizes(self) -> dict[str, int]:
        """Bytes and files by class (measured on disk, never estimated)."""
        out = {"segment_files": 0, "segment_bytes": 0, "catalogue_files": 0, "catalogue_bytes": 0, "release_files": 0,
               "release_bytes": 0, "register_bytes": 0, "retired_files": 0, "retired_bytes": 0, "other_bytes": 0}
        for p in self.root.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(self.root).parts
            size = p.stat().st_size
            if rel[0] == "objects":
                out["segment_files"] += 1
                out["segment_bytes"] += size
            elif rel[0] == "segments":
                out["catalogue_files"] += 1
                out["catalogue_bytes"] += size
            elif rel[0] == "releases":
                out["release_files"] += 1
                out["release_bytes"] += size
            elif rel[0] == "retired":
                out["retired_files"] += 1
                out["retired_bytes"] += size
            elif rel[0] in ("REGISTRY.jsonl", "INTAKES.jsonl", "EVIDENCE.jsonl", "TYPES.json", "STORE.json", "registry", "provenance"):
                out["register_bytes"] += size
            else:
                out["other_bytes"] += size
        return out


__all__ = ["Store", "StoreError", "FORMAT", "CONTRACT_REVISION", "IMPLEMENTATION", "utc_now", "write_json_once", "replace_json"]
