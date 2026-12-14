"""Verification of a frozen state -- fixity and scientific content, incremental by evidence.

Two statements, kept apart (storage proposal P4: one row of evidence per (copy, object) and statement):

* ``fixity``  -- the segment object's bytes hash to its name (its id);
* ``content`` -- every part the state binds from that segment, decoded, gives its catalogued content digest, and its bound part id
  follows from that digest, its binds and its anchor (contract section 3).

Evidence (``EVIDENCE.jsonl``) is reused only for the same statement on the same copy while the object's size and mtime are unchanged
(proposal P5: no redundant reads); ``full=True`` ignores it. The registry chain and the state's recorded head are always checked.
"""

from __future__ import annotations

import json
import os
import time
from typing import Any

from . import release as R
from .identity import bound_part_id, content_digest, sha256_file
from .store import Store, utc_now

VERIFIER = "coprepan-csd-verify/1"


def _evidence(store: Store) -> dict[tuple[str, str], dict[str, Any]]:
    p = store.root / "EVIDENCE.jsonl"
    out: dict[tuple[str, str], dict[str, Any]] = {}
    if p.exists():
        with open(p, encoding="utf-8") as handle:
            for line in handle:
                e = json.loads(line)
                out[(e["object"], e["statement"])] = e
    return out


def _record(store: Store, rows: list[dict[str, Any]]) -> None:
    if rows:
        with open(store.root / "EVIDENCE.jsonl", "a", encoding="utf-8", newline="\n") as handle:
            for r in rows:
                handle.write(json.dumps(r, sort_keys=True) + "\n")


def verify_state(store: Store, state_id: str, *, content: bool = True, full: bool = False, copy_role: str = "STORE") -> dict[str, Any]:
    import pyarrow.parquet as pq

    started = time.perf_counter()
    problems: list[str] = []
    man = R.manifest(store, state_id)
    problems += store.check_registry()
    problems += store.check_head(man["registry_head"])
    _documents, _cluster, binding, _groups = R.binding_of(store, state_id)       # binding files re-hashed there
    by_seg: dict[str, list[tuple[str, str, str, str]]] = {}
    for (table, layer, key), pid in binding.items():
        try:
            seg, _a, _b = store.current_location(pid)
        except Exception as error:  # noqa: BLE001 -- a missing location is a finding, never a crash
            problems.append(str(error))
            continue
        by_seg.setdefault(seg, []).append((table, layer, key, pid))
    evidence = {} if full else _evidence(store)
    new_rows, stats = [], {"segments": len(by_seg), "fixity_checked": 0, "fixity_reused": 0, "content_checked": 0,
                           "content_reused": 0, "parts_checked": 0, "bytes_read": 0}
    types = store.types()
    for seg, bound in sorted(by_seg.items()):
        path = store.object_path(seg)
        st = os.stat(path)
        ident = {"size": st.st_size, "mtime_ns": st.st_mtime_ns}

        def fresh(statement: str) -> bool:
            e = evidence.get((seg, statement))
            return bool(e and e["copy"] == copy_role and e["size"] == ident["size"] and e["mtime_ns"] == ident["mtime_ns"]
                        and e["result"] == "OK")

        fixity_ok = fresh("fixity")
        if fixity_ok:
            stats["fixity_reused"] += 1
        else:
            stats["fixity_checked"] += 1
            stats["bytes_read"] += st.st_size
            fixity_ok = sha256_file(path) == seg
            new_rows.append({"object": seg, "statement": "fixity", "copy": copy_role, **ident, "verified_utc": utc_now(),
                             "mode": "buffered", "verifier": VERIFIER, "result": "OK" if fixity_ok else "FAIL"})
            if not fixity_ok:
                problems.append(f"segment {seg}: bytes do not hash to its id")
        if not content or not fixity_ok:          # content of an object that failed fixity is not read
            continue
        if fresh("content"):
            stats["content_reused"] += 1
            continue
        stats["content_checked"] += 1
        try:
            table = pq.read_table(path)
        except Exception as error:  # noqa: BLE001 -- unreadable is a finding
            problems.append(f"segment {seg}: unreadable ({type(error).__name__})")
            continue
        header = store.segments()[seg]
        tags = types.get(header["table"], {})
        ok = True
        layer = header["layer"]
        # every part of the segment, bound or not: the evidence is then a statement about the whole object and can be reused
        for p in store.catalogue_parts(seg):
            pid, key = p["part_id"], p["document_id"]
            rows = table.slice(p["row_start"], p["rows"]).to_pylist()
            decoded = [{c: (json.loads(r[c]) if r[c] is not None and tags.get(c) in ("json", None) else r[c]) for c in header["columns"]}
                       for r in rows]
            if any(r["part_id"] != pid or r["document_id"] != key for r in rows) or [r["row_ix"] for r in rows] != list(range(len(rows))):
                ok = False
                problems.append(f"{pid}: rows are not this part's rows")
                continue
            digest = content_digest(key, layer, header["columns"], decoded)
            if digest != p["content_digest"] or bound_part_id(digest, p["binds"], p.get("anchor")) != pid:
                ok = False
                problems.append(f"{pid}: content does not give its digest / part id")
            stats["parts_checked"] += 1
        if ok:
            new_rows.append({"object": seg, "statement": "content", "copy": copy_role, **ident, "verified_utc": utc_now(),
                             "mode": "buffered", "verifier": VERIFIER, "result": "OK"})
    _record(store, new_rows)
    return {"state": state_id, "ok": not problems, "problems": problems[:50], **stats,
            "seconds": round(time.perf_counter() - started, 3)}


__all__ = ["verify_state", "VERIFIER"]
