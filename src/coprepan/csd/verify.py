"""Verification of a frozen state (contract section 9.2, revision 3): separated and incremental.

Five results, kept apart; none stands in for another:

* ``release``     -- :func:`release.check_release`: the manifest is the one the registry recorded, binding files, spec, types and
                     membership digests hold, the head is a state of the registry. A failure stops the run before any binding file
                     is parsed.
* ``registry``    -- the whole chain, every epoch.
* ``referential`` -- every named segment is catalogued; a segment that is not available is retired or withdrawn by a recorded
                     event (otherwise ``MISSING``); every bound part resolves, or belongs to a withdrawn document
                     (``WITHDRAWN_PARTS``: the state is then never ``PASS``).
* ``fixity``      -- copy-bound: the object's bytes hash to its name, on THIS copy (``COPY_ID``).
* ``content``     -- the rows of a part give its catalogued content digest, and its part id follows from that digest, its binds and
                     its anchor (section 3). Keyed on the content digest, so the evidence carries over to a re-binding of the same
                     rows. Reported as coverage; never inferred from fixity.

Equivalence with a source (e.g. the analysis export) is a sixth kind of evidence, recorded by :func:`record_equivalence` from a
qualification and reported as coverage of the bound content digests.

Evidence lives in ``EVIDENCE.jsonl``: append-only and hash-chained. Fixity evidence is reused only for the same copy, while the
object's size and mtime are unchanged and the evidence is younger than ``max_age_days``; a deterministic rotation re-hashes 1/B
of the objects on every run regardless (bucket = first 8 hex digits of the address mod B), so every object is re-hashed at least
once every B runs. Negative evidence is recorded and never counts as fresh; another copy's evidence never counts; an interrupted
run keeps what it appended.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import time
from typing import Any, Iterable

from . import release as R
from .identity import bound_part_id, canonical, content_digest, line_sha256, sha256_file
from .store import Store, utc_now

VERIFIER = "coprepan-csd-verify/2"
ROTATION_BUCKETS = 16
MAX_AGE_DAYS = 90


class _Evidence:
    """The hash-chained evidence register of one store."""

    def __init__(self, store: Store):
        self.path = store.root / "EVIDENCE.jsonl"
        self.copy_id = store.copy_id
        self.fixity: dict[str, dict[str, Any]] = {}
        self.content: dict[str, dict[str, Any]] = {}
        self.equivalence: dict[str, list[dict[str, Any]]] = {}
        self.runs = 0
        self.last: bytes | None = None
        self.problems: list[str] = []
        self.legacy = 0
        if self.path.exists():
            prev = None
            with open(self.path, "rb") as handle:
                for i, raw in enumerate(handle, 1):
                    raw = raw.rstrip(b"\r\n")
                    e = json.loads(raw)
                    if e.get("verifier") == "coprepan-csd-verify/1" and "previous_line_sha256" not in e:
                        self.legacy += 1                # unchained evidence of the earlier verifier: never counted
                        continue
                    if e.get("previous_line_sha256") != prev:
                        self.problems.append(f"EVIDENCE.jsonl line {i}: chain broken")
                    prev = line_sha256(raw)
                    self.last = raw
                    kind = e.get("statement")
                    if kind == "fixity" and e.get("copy") == self.copy_id:
                        self.fixity[e["object"]] = e
                    elif kind == "content":
                        self.content[e["content_digest"]] = e
                    elif kind == "equivalence":
                        self.equivalence.setdefault(e["content_digest"], []).append(e)
                    elif kind == "run":
                        self.runs += 1

    def append(self, rows: Iterable[dict[str, Any]]) -> None:
        with open(self.path, "a", encoding="utf-8", newline="\n") as handle:
            for r in rows:
                line = canonical({**r, "previous_line_sha256": None if self.last is None else line_sha256(self.last)})
                handle.write(line + "\n")
                self.last = line.encode("utf-8")
            handle.flush()
            os.fsync(handle.fileno())


def _age_days(utc: str) -> float:
    then = _dt.datetime.fromisoformat(utc.replace("Z", "+00:00"))
    return (_dt.datetime.now(_dt.timezone.utc) - then).total_seconds() / 86400


def record_equivalence(store: Store, digests: Iterable[str], *, source: str, method: str, result: str = "OK") -> int:
    """Record that the rows with these content digests equal a named source (a qualification's finding)."""
    ev = _Evidence(store)
    rows = [{"statement": "equivalence", "content_digest": d, "source": source, "method": method, "result": result,
             "verified_utc": utc_now(), "verifier": VERIFIER} for d in sorted(set(digests))]
    ev.append(rows)
    return len(rows)


def verify_state(store: Store, state_id: str, *, content: bool = True, full: bool = False, buckets: int = ROTATION_BUCKETS,
                 max_age_days: float = MAX_AGE_DAYS) -> dict[str, Any]:
    import pyarrow.parquet as pq

    started = time.perf_counter()
    store.refresh()                       # verify what is on disk, not what this instance cached before another writer ran
    store.ensure_copy_id()
    out: dict[str, Any] = {"state": state_id, "copy": store.copy_id, "verifier": VERIFIER}
    release_problems = R.check_release(store, state_id)
    out["release"] = {"ok": not release_problems, "problems": release_problems[:20]}
    if release_problems:                                    # stop before any binding file is parsed
        out["outcome"] = "FAIL"
        out["ok"] = False
        out["seconds"] = round(time.perf_counter() - started, 3)
        return out
    ev = _Evidence(store)
    registry_problems = store.check_registry() + ev.problems
    out["registry"] = {"ok": not registry_problems, "problems": registry_problems[:20]}

    # referential
    d = store.release_dir(state_id)
    partial: dict[str, set[str]] = {}
    for r in pq.read_table(d / "PARTS.parquet").to_pylist():
        partial.setdefault(r["segment"], set()).add(r["part_id"])
    retired_events, withdrawn_segments = set(), set()
    for epoch in store.registry_epochs():
        for raw in epoch:
            if b'"RETIRE"' in raw or b'"WITHDRAW"' in raw:
                e = json.loads(raw)
                (retired_events if e["event"] == "RETIRE" else withdrawn_segments).add(e.get("segment"))
    withdrawn_docs = store.withdrawn()
    ref_problems, withdrawn_parts, relocated = [], [], 0
    bound: dict[str, dict[str, Any]] = {}                   # part id -> catalogue entry
    by_seg: dict[str, list[str]] = {}
    for s in pq.read_table(d / "SEGMENTS.parquet").to_pylist():
        sha = s["segment"]
        if sha not in store.segments():
            ref_problems.append(f"segment {sha}: not catalogued")
            continue
        if not store.available(sha):
            if sha in withdrawn_segments and store.quarantine_path(sha).is_file():
                pass
            elif sha in retired_events and store.retired_path(sha).is_file():
                pass
            else:
                ref_problems.append(f"segment {sha}: MISSING (neither available nor retired or withdrawn by a recorded event)")
                continue
        try:
            catalogue = store.catalogue_parts(sha)
        except Exception as error:  # noqa: BLE001 -- a damaged catalogue is a finding, never a crash
            ref_problems.append(f"segment {sha}: catalogue unreadable or inconsistent ({str(error)[:160]})")
            continue
        for p in catalogue:
            if not (s["mode"] == "ALL" or p["part_id"] in partial.get(sha, ())):
                continue
            if str(p["binds"].get("layer_version")) != s["layer_version"] or p["binds"].get("status") != s["status"]:
                continue
            if p["document_id"] in withdrawn_docs:
                withdrawn_parts.append(p["part_id"])
                continue
            try:
                current, _a, _b = store.current_location(p["part_id"])
            except Exception as error:  # noqa: BLE001 -- a missing location is a finding, never a crash
                ref_problems.append(str(error))
                continue
            relocated += current != sha
            bound[p["part_id"]] = p
            by_seg.setdefault(current, []).append(p["part_id"])
    for pid in partial.get("", ()):
        ref_problems.append(f"{pid}: listed without a segment")
    out["referential"] = {"ok": not ref_problems, "problems": ref_problems[:20], "parts": len(bound),
                          "relocated_parts": relocated, "withdrawn_parts": len(withdrawn_parts)}

    # fixity (copy-bound, incremental, rotating)
    run_no = ev.runs
    new_rows: list[dict[str, Any]] = []
    fix = {"objects": len(by_seg), "checked": 0, "reused": 0, "rotated": 0, "failed": 0, "bytes_read": 0}
    fixity_ok: dict[str, bool] = {}
    for seg in sorted(by_seg):
        path = store.object_path(seg)
        st = os.stat(path)
        e = ev.fixity.get(seg)
        rotate = buckets > 0 and int(seg[:8], 16) % buckets == run_no % buckets
        fresh = (not full and e is not None and e["result"] == "OK" and e["size"] == st.st_size and e["mtime_ns"] == st.st_mtime_ns
                 and _age_days(e["verified_utc"]) <= max_age_days)
        if fresh and not rotate:
            fix["reused"] += 1
            fixity_ok[seg] = True
            continue
        fix["rotated"] += bool(fresh and rotate)
        fix["checked"] += 1
        fix["bytes_read"] += st.st_size
        ok = sha256_file(path) == seg
        fixity_ok[seg] = ok
        fix["failed"] += not ok
        new_rows.append({"statement": "fixity", "object": seg, "copy": store.copy_id, "size": st.st_size, "mtime_ns": st.st_mtime_ns,
                         "result": "OK" if ok else "FAIL", "verified_utc": utc_now(), "verifier": VERIFIER})
    out["fixity"] = {"ok": fix["failed"] == 0, **fix,
                     "problems": [f"segment {s}: bytes do not hash to its id" for s, ok in sorted(fixity_ok.items()) if not ok][:20]}

    # content (keyed on content digest; never inferred from fixity)
    con = {"parts": len(bound), "checked": 0, "reused": 0, "failed": 0, "segments_read": 0, "bytes_read": 0, "not_read": 0}
    con_problems: list[str] = []
    types = store.types()
    if content:
        for seg, pids in sorted(by_seg.items()):
            todo = [pid for pid in pids if full or ev.content.get(bound[pid]["content_digest"], {}).get("result") != "OK"]
            con["reused"] += len(pids) - len(todo)
            if not todo:
                continue
            if not fixity_ok.get(seg):                      # an object that failed fixity is not read for content
                con["not_read"] += len(todo)
                continue
            try:
                table = pq.read_table(store.object_path(seg))
            except Exception as error:  # noqa: BLE001 -- unreadable is a finding
                con_problems.append(f"segment {seg}: unreadable ({type(error).__name__})")
                con["failed"] += len(todo)
                continue
            con["segments_read"] += 1
            con["bytes_read"] += store.segments()[seg]["bytes"]
            header = store.segments()[seg]
            tags = types.get(header["table"], {})
            locs = {p["part_id"]: p for p in store.catalogue_parts(seg)}
            for pid in todo:
                p, key = locs[pid], bound[pid]["document_id"]
                rows = table.slice(p["row_start"], p["rows"]).to_pylist()
                ok = all(r["part_id"] == pid and r["document_id"] == key for r in rows) and \
                    [r["row_ix"] for r in rows] == list(range(len(rows)))
                if ok:
                    decoded = [{c: (json.loads(r[c]) if r[c] is not None and tags.get(c) in ("json", None) else r[c])
                                for c in header["columns"]} for r in rows]
                    digest = content_digest(key, header["layer"], header["columns"], decoded)
                    ok = digest == p["content_digest"] and bound_part_id(digest, p["binds"], p.get("anchor")) == pid
                con["checked"] += 1
                con["failed"] += not ok
                if not ok:
                    con_problems.append(f"{pid}: content does not give its digest / part id")
                new_rows.append({"statement": "content", "content_digest": p["content_digest"], "object": seg,
                                 "result": "OK" if ok else "FAIL", "verified_utc": utc_now(), "verifier": VERIFIER})
    out["content"] = {"ok": not con_problems and con["not_read"] == 0, **con, "problems": con_problems[:20],
                      "coverage": round((con["reused"] + con["checked"] - con["failed"]) / len(bound), 6) if bound else 1.0}
    eq = sum(1 for p in bound.values() if any(e["result"] == "OK" for e in ev.equivalence.get(p["content_digest"], [])))
    out["equivalence"] = {"parts_with_evidence": eq, "coverage": round(eq / len(bound), 6) if bound else 1.0,
                          "note": "evidence that a part's rows equal a source; recorded by qualifications"}
    new_rows.append({"statement": "run", "state": state_id, "copy": store.copy_id, "run": run_no, "verified_utc": utc_now(),
                     "verifier": VERIFIER})
    ev.append(new_rows)
    failed = any(not out[k]["ok"] for k in ("registry", "referential", "fixity")) or (content and not out["content"]["ok"])
    out["outcome"] = "FAIL" if failed else ("WITHDRAWN_PARTS" if withdrawn_parts else "PASS")
    out["ok"] = out["outcome"] == "PASS"
    out["seconds"] = round(time.perf_counter() - started, 3)
    return out


__all__ = ["verify_state", "record_equivalence", "VERIFIER"]
