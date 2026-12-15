"""Withdrawal: a legally required removal of documents (contract section 6.3, revision 3).

Not to be confused with **exclusion** (a new state does not bind a document; bytes unchanged) or **retirement** (a segment whose
every part lives on elsewhere is moved aside). A withdrawal needs a recorded decision **and** its legal basis. It:

* rewrites every available segment holding parts of the documents without them; the other parts keep their ids and rows (each is
  compared with its rows in the original before the replacement is registered, ``SEGMENT`` with ``withdrawal_of``);
* moves the original object, and any retired copy that holds the documents, to ``quarantine/``;
* records one ``WITHDRAW`` event per affected segment (segment, documents, decision, basis, selector, replacement).

A selector (e.g. an outlet) is resolved to document ids by the caller **at decision time**; the event records the resolved list
and the selector as stated. Nothing here erases anything: erasing the quarantine is a separate operator/legal decision (CO.PRE.PAN
CPD-0017 section 6: an opt-out is a HOLD and is never deleted automatically). Frozen states that bound the documents then fail
closed on reading unless a reduced reading is declared (``views.view_sql(reduced_reading=True)``, ``csd_withdrawn``); an intake
refuses the documents from then on.
"""

from __future__ import annotations

import os
import time
import uuid
from typing import Any, Iterable, Mapping

from .compaction import _write
from .store import Store, StoreError


def withdraw(store: Store, documents: Iterable[str], *, decision: str, basis: str, actor: str,
             selector: Mapping[str, Any] | None = None, intake_id: str | None = None, row_group_rows: int = 1_000_000
             ) -> dict[str, Any]:
    import pyarrow.parquet as pq

    started = time.perf_counter()
    docs = sorted(set(documents))
    if not decision or not str(decision).strip():
        raise StoreError("a withdrawal needs a recorded decision reference")
    if not basis or not str(basis).strip():
        raise StoreError("a withdrawal needs its legal basis")
    if not docs:
        raise StoreError("a withdrawal names at least one document (a selector is resolved to documents at decision time)")
    wanted = set(docs)
    intake_id = intake_id or f"withdrawal-{uuid.uuid4().hex[:12]}"
    affected = []
    for sha, header in sorted(store.segments().items(), key=lambda kv: kv[1]["seq"]):
        parts = store.catalogue_parts(sha)
        hit = sorted({p["document_id"] for p in parts if p["document_id"] in wanted})
        if hit:
            affected.append((sha, header, parts, hit))
    replaced, quarantined, bytes_read = [], [], 0
    for sha, header, parts, hit in affected:
        replacement = None
        if store.available(sha):
            keep = [p for p in parts if p["document_id"] not in wanted]
            if keep:
                table = pq.read_table(store.object_path(sha))
                bytes_read += header["bytes"]
                slices = [table.slice(p["row_start"], p["rows"]) for p in keep]
                import pyarrow as pa

                out = pa.concat_tables(slices)
                path, groups = _write(store, out, table.schema, row_group_rows)
                check = pq.read_table(path)
                offset = 0
                for p, original in zip(keep, slices):
                    if not check.slice(offset, p["rows"]).equals(original):
                        raise StoreError(f"withdrawal: part {p['part_id']} differs after rewriting; nothing registered")
                    offset += p["rows"]
                new = store.add_segment(path, table=header["table"], layer=header["layer"], columns=list(header["columns"]),
                                        parts=[{k: p[k] for k in ("part_id", "document_id", "content_digest", "rows", "anchor",
                                                                  "binds", "cluster")} for p in keep],
                                        intake=intake_id, cluster=header["cluster"], row_groups=groups, withdrawal_of=sha)
                replacement = new["segment"]
                replaced.append(replacement)
            source = store.object_path(sha)
            origin = "objects"
        elif store.retired_path(sha).is_file():
            source, origin = store.retired_path(sha), "retired"
        else:
            source, origin = None, "absent"
        if source is not None:
            dest = store.quarantine_path(sha)
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(source, dest)
            quarantined.append(sha)
        store.append_registry({"event": "WITHDRAW", "segment": sha, "documents": hit, "decision": decision, "basis": basis,
                               "selector": dict(selector) if selector else None, "actor": actor, "from": origin,
                               "replacement": replacement})
    store._withdrawn = None
    if not affected:
        # the documents hold no part here: the decision is still recorded, so an intake refuses them from now on
        store.append_registry({"event": "WITHDRAW", "segment": None, "documents": docs, "decision": decision, "basis": basis,
                               "selector": dict(selector) if selector else None, "actor": actor, "from": "none",
                               "replacement": None})
        store._withdrawn = None
    return {"documents": docs, "segments_affected": len(affected), "replacements": replaced, "quarantined": quarantined,
            "bytes_read": bytes_read, "seconds": round(time.perf_counter() - started, 3)}


# --- references to withdrawn documents (revision-4 candidate; docs/crosscorpus/CSD_REVISION_4_PROPOSAL_2026-12-15.md) -----------
#
# A withdrawal removes the documents' own parts. A part of ANOTHER document can still name a withdrawn one -- a text-reuse
# relation whose target it is, an exclusion row naming it as the newer version. Revision 3.3 says nothing about such references,
# and a logical filter in a reader does not help an archive package that leaves the store. The candidate rule: every column that
# holds a document id of the corpus is declared with what a withdrawal does to it, in advance --
#
#   ``recompute``  the producer restates the referring part in the next state without the withdrawn document (text reuse: the
#                  relation is a function of the members, so the subject is restated);
#   ``null``       the value is replaced by null in the next state (the row stays: e.g. "superseded by a version that is withdrawn");
#   ``remove_row`` the row is dropped in the next state.
#
# Whatever the rule, a state (and a package) is checkable: no bound row may name a withdrawn document in a declared column.
# A state frozen before the withdrawal fails that check -- it is read only by a declared reduced reading, never packaged.
REFERENCE_RULES = ("recompute", "null", "remove_row")


def check_references(references: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for r in references:
        if r.get("rule") not in REFERENCE_RULES or not r.get("table") or not r.get("layer") or not r.get("column"):
            raise StoreError(f"reference declaration {dict(r)}: table, layer, column and a rule of {REFERENCE_RULES} are required")
        out.append({"table": r["table"], "layer": r["layer"], "column": r["column"], "path": list(r.get("path") or []),
                    "rule": r["rule"]})
    return out


def reference_findings(store: Store, state_id: str, references: Iterable[Mapping[str, Any]], *,
                       withdrawn: Iterable[str] | None = None) -> dict[str, Any]:
    """Every bound row of ``state_id`` whose declared reference column (or JSON path inside it) names a withdrawn document:
    ``{"ok", "findings": [{table, layer, column, path, rule, part_id, key, value}], "rows_read"}``. Reads only the parts of the
    declared tables."""
    import json

    import pyarrow.parquet as pq

    from . import release as R

    refs = check_references(references)
    gone = set(store.withdrawn() if withdrawn is None else withdrawn)
    out = {"ok": True, "findings": [], "rows_read": 0, "withdrawn_documents": len(gone)}
    if not gone or not refs:
        return out
    _docs, _clusters, binding, _groups = R.binding_of(store, state_id)
    for ref in refs:
        for (table, layer, key), pid in sorted(binding.items()):
            if table != ref["table"] or layer != ref["layer"]:
                continue
            seg, start, rows = store.current_location(pid)
            data = pq.read_table(store.object_path(seg), columns=[ref["column"]]).slice(start, rows).to_pylist()
            out["rows_read"] += len(data)
            for row in data:
                value = row[ref["column"]]
                if ref["path"]:
                    value = json.loads(value) if isinstance(value, str) else value
                    for step in ref["path"]:
                        value = value.get(step) if isinstance(value, Mapping) else None
                if value in gone:
                    out["findings"].append({**ref, "part_id": pid, "key": key, "value": value})
    out["ok"] = not out["findings"]
    return out


__all__ = ["withdraw", "reference_findings", "check_references", "REFERENCE_RULES"]
