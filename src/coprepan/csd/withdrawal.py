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


# --- references to withdrawn documents (text 4.0, section 15.4, R4.5) -----------------------------------------------------------
#
# A withdrawal removes the documents' own parts. A part of ANOTHER document can still name a withdrawn one -- a text-reuse
# relation whose target it is, an exclusion row naming it as the newer version. The specification declares every column that
# holds a document id of the corpus with what a withdrawal does to it (``recompute``, ``null`` or ``remove_row``); a state passes
# only if no bound row names a withdrawn document in a declared column. The checks live in ``relations`` (shared by verify, the
# views and the package); the names below stay for existing callers.
from .relations import check_references, reference_findings          # noqa: E402,F401
from .spec import REFERENCE_RULES                                      # noqa: E402,F401

__all__ = ["withdraw", "reference_findings", "check_references", "REFERENCE_RULES"]
