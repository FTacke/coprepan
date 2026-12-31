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

A CO.PRE.PAN release is in addition checked against the ceiling of words per country and quarter (``quarter_ceiling``,
CPD-0095): above it, the outcome is ``FAIL`` and no seal is written.

Equivalence with a source (e.g. the analysis export) is a sixth kind of evidence, recorded by :func:`record_equivalence` from a
qualification and reported as coverage of the bound content digests.

Evidence lives in ``EVIDENCE.jsonl``: append-only and hash-chained. Fixity evidence is reused only for the same copy, while the
object's size and mtime are unchanged and the evidence is younger than ``max_age_days``; a deterministic rotation re-hashes 1/B
of the objects on every run regardless (bucket = first 8 hex digits of the address mod B), so every object is re-hashed at least
once every B runs. Negative evidence is recorded and never counts as fresh; another copy's evidence never counts; an interrupted
run keeps what it appended: the evidence of each object is appended as soon as the object is done, so a run that is killed or
stopped by its caller (``stop``: outcome ``INCOMPLETE``, no verdict, no seal) loses at most the object in hand, and the next
incremental run (``full=False``) continues from there.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import sys
import time
from typing import Any, Callable, Iterable

from . import release as R
from .identity import bound_part_id, canonical, content_digest, line_sha256, sha256_file
from .store import Store, utc_now

VERIFIER = "coprepan-csd-verify/3"          # /3: one read per object for fixity and content (P5); the verification seal
ROTATION_BUCKETS = 16
MAX_AGE_DAYS = 90
SINGLE_READ_MAX_BYTES = 1 << 30              # an object larger than this is hashed streaming and read again for content
SEAL_SCHEMA = "coprepan-csd-verification-seal/1"
SEAL_MAX_AGE_DAYS = 7                        # how old a seal a reader accepts by default (CO.RA.PAN SC III: 7-day content check age)
APPEND_BUFFER_BYTES = 1 << 20
INCOMPLETE = "INCOMPLETE"                    # the outcome of a run its caller stopped (``stop``): no verdict, no seal
STRUCTURAL_COLUMNS = ("part_id", "document_id", "row_ix")      # section 5: every segment's own, never a layer's data column


class _Evidence:
    """The hash-chained evidence register of one store."""

    def __init__(self, store: Store, *, compact: bool = False):
        self.path = store.evidence_path
        self.copy_id = store.copy_id
        # ``compact`` (2026-12-22, verify_states): keep only what a verification reads back -- the sets ``content_ok`` and
        # ``content_objects`` -- not the row of every content check (``content``). A controlled copy of the real store holds
        # about a million content rows; kept as dicts they cost over a gigabyte and ended a measured run with a MemoryError
        # at state 316 of 437 on a machine whose commit limit is shared with the intake. Since 2026-12-25 every verification
        # of this module reads the compact form (2.0 million rows: 1.15 GB against 0.4 GB).
        self.compact = compact
        self.content_rows = 0
        self.fixity: dict[str, dict[str, Any]] = {}
        self.content: dict[str, dict[str, Any]] = {}
        self.content_ok: set[str] = set()       # content digests whose LATEST content row (of any copy) is OK
        self.content_objects: set[tuple[str, str]] = set()   # (content digest, object) with an OK content check on THIS copy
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
                    self._take(e)

    def _take(self, e: dict[str, Any]) -> None:
        kind = e.get("statement")
        if kind == "fixity" and e.get("copy") == self.copy_id:
            self.fixity[e["object"]] = e
        elif kind == "content":
            self.content_rows += 1
            digest = e["content_digest"]
            if not self.compact:
                self.content[digest] = e
            (self.content_ok.add if e.get("result") == "OK" else self.content_ok.discard)(digest)
            if e.get("copy") == self.copy_id:
                held = e.get("object")
                if isinstance(held, str):
                    held = sys.intern(held)              # one string per object, not one per row that names it
                (self.content_objects.add if e.get("result") == "OK" else self.content_objects.discard)((digest, held))
        elif kind == "equivalence":
            self.equivalence.setdefault(e["content_digest"], []).append(e)
        elif kind == "run":
            self.runs += 1

    def append(self, rows: Iterable[dict[str, Any]]) -> None:
        # one large buffer: a full verification appends hundreds of thousands of rows, and on a network share every small
        # write is a round trip
        with open(self.path, "a", encoding="utf-8", newline="\n", buffering=APPEND_BUFFER_BYTES) as handle:
            for r in rows:
                line = canonical({**r, "previous_line_sha256": None if self.last is None else line_sha256(self.last)})
                handle.write(line + "\n")
                self.last = line.encode("utf-8")
                self._take(r)       # 2026-12-22: an evidence object kept across states of one run sees what the run wrote
            handle.flush()
            os.fsync(handle.fileno())


def _age_days(utc: str) -> float:
    then = _dt.datetime.fromisoformat(utc.replace("Z", "+00:00"))
    return (_dt.datetime.now(_dt.timezone.utc) - then).total_seconds() / 86400


def record_equivalence(store: Store, digests: Iterable[str], *, source: str, method: str, result: str = "OK") -> int:
    """Record that the rows with these content digests equal a named source (a qualification's finding)."""
    ev = _Evidence(store, compact=True)
    rows = [{"statement": "equivalence", "content_digest": d, "source": source, "method": method, "result": result,
             "verified_utc": utc_now(), "verifier": VERIFIER} for d in sorted(set(digests))]
    ev.append(rows)
    return len(rows)


def verify_state(store: Store, state_id: str, *, content: bool = True, full: bool = False, buckets: int = ROTATION_BUCKETS,
                 max_age_days: float = MAX_AGE_DAYS, single_read_max_bytes: int = SINGLE_READ_MAX_BYTES,
                 references: Iterable[dict[str, Any]] | None = None, report_objects: bool = False,
                 stop: Callable[[], str | None] | None = None, evidence: "_Evidence | None" = None,
                 content_by_object: bool = False, refresh: bool = True) -> dict[str, Any]:
    """``report_objects``: list in ``fixity.ok_objects`` the objects whose bytes this run hashed and found equal to their id
    (a caller that would otherwise hash them again -- the package verifier -- relies on it; P5).

    ``evidence``, ``content_by_object``, ``refresh`` (2026-12-22; used by :func:`verify_states` for the states of ONE copy in one
    run): ``evidence`` is the register already read and kept up to date by an earlier call on the same copy, so it is not read
    again from disk; ``content_by_object`` reuses a content check only for the same content digest read from the same
    OBJECT (a part relocated into another object is read again), not for the digest alone; ``refresh=False`` keeps the catalogue
    and location caches of the store instance. Defaults give the behaviour of before.

    ``stop``: asked before each object; a non-empty answer (the reason) ends the run there. The evidence of the objects done is
    kept (it was appended object by object), but the run gives no verdict: outcome ``INCOMPLETE`` (``ok`` false), no seal is
    written and an earlier seal is left as it is -- unless a failure was already found, which makes it ``FAIL`` as always."""
    import pyarrow.parquet as pq

    started = time.perf_counter()
    if refresh:
        store.refresh()                   # verify what is on disk, not what this instance cached before another writer ran
    binding = store.bind_copy()           # a copy carried over from elsewhere gets its own id first: no other copy's evidence counts
    out: dict[str, Any] = {"state": state_id, "copy": store.copy_id, "verifier": VERIFIER, "copy_binding": binding}
    release_problems = R.check_release(store, state_id)
    out["release"] = {"ok": not release_problems, "problems": release_problems[:20]}
    if release_problems:                                    # stop before any binding file is parsed
        out["outcome"] = "FAIL"
        out["ok"] = False
        out["seconds"] = round(time.perf_counter() - started, 3)
        return out
    ev = evidence if evidence is not None and evidence.copy_id == store.copy_id else _Evidence(store, compact=True)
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
    bound_keys: dict[tuple[str, str, str], str] = {}        # (table, layer, key) -> part id: the binding, for R4.4 / R4.5
    by_seg: dict[str, list[str]] = {}
    # one look at each object for the whole pass, not one per part: a state binds hundreds of thousands of parts, and on a
    # network share each look is a round trip (measured 2026-12-17: ~70 ms on PRESERVATION; the per-part look made a full
    # verification of base-1 there take hours)
    available = store.available_segments()
    for s in pq.read_table(d / "SEGMENTS.parquet").to_pylist():
        sha = s["segment"]
        if sha not in store.segments():
            ref_problems.append(f"segment {sha}: not catalogued")
            continue
        if sha not in available:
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
                current, _a, _b = store.current_location(p["part_id"], available=available)
            except Exception as error:  # noqa: BLE001 -- a missing location is a finding, never a crash
                ref_problems.append(str(error))
                continue
            relocated += current != sha
            bound[p["part_id"]] = p
            bound_keys[(s["table"], s["layer"], p["document_id"])] = p["part_id"]
            by_seg.setdefault(current, []).append(p["part_id"])
    for pid in partial.get("", ()):
        ref_problems.append(f"{pid}: listed without a segment")
    out["referential"] = {"ok": not ref_problems, "problems": ref_problems[:20], "parts": len(bound),
                          "relocated_parts": relocated, "withdrawn_parts": len(withdrawn_parts)}

    # fixity (copy-bound, incremental, rotating) and content (keyed on content digest; never inferred from fixity), segment by
    # segment in ONE pass (P5): an object that needs both is read once -- its bytes are hashed and the same buffer is parsed for
    # the content check. Only an object above ``single_read_max_bytes`` (memory) is read twice, and that is counted.
    import pyarrow as pa

    run_no = ev.runs
    new_rows: list[dict[str, Any]] = []
    fix = {"objects": len(by_seg), "checked": 0, "reused": 0, "rotated": 0, "failed": 0, "bytes_read": 0}
    fixity_ok: dict[str, bool] = {}
    hashed_ok: list[str] = []
    con = {"parts": len(bound), "checked": 0, "reused": 0, "failed": 0, "segments_read": 0, "bytes_read": 0, "not_read": 0,
           "read_once_with_fixity": 0, "read_twice": 0}
    con_problems: list[str] = []
    types = store.types()
    stats: dict[str, tuple[int, int]] = {}
    stopped: str | None = None
    oldest_evidence: str | None = None
    for seg in sorted(by_seg):
        if new_rows:                      # the evidence of the objects done so far: kept, whatever ends this run
            ev.append(new_rows)
            new_rows.clear()
        if stop is not None:
            stopped = stop()
            if stopped:
                break
        path = store.object_path(seg)
        st = os.stat(path)
        stats[seg] = (st.st_size, st.st_mtime_ns)
        pids = by_seg[seg]
        if content_by_object:             # the same digest read from this very object, on this copy (a relocated part is read again)
            todo = [pid for pid in pids if full or (bound[pid]["content_digest"], seg) not in ev.content_objects]
        else:
            todo = [pid for pid in pids if full or bound[pid]["content_digest"] not in ev.content_ok]
        if not content:
            todo = []
        e = ev.fixity.get(seg)
        rotate = buckets > 0 and int(seg[:8], 16) % buckets == run_no % buckets
        fresh = (not full and e is not None and e["result"] == "OK" and e["size"] == st.st_size and e["mtime_ns"] == st.st_mtime_ns
                 and _age_days(e["verified_utc"]) <= max_age_days)
        buffer = None
        if fresh and not rotate:
            fix["reused"] += 1
            fixity_ok[seg] = True
            if oldest_evidence is None or e["verified_utc"] < oldest_evidence:   # 2026-12-22 (CSD-3): the oldest fixity evidence this run relies on
                oldest_evidence = e["verified_utc"]
        else:
            fix["rotated"] += bool(fresh and rotate)
            fix["checked"] += 1
            fix["bytes_read"] += st.st_size
            if todo and st.st_size <= single_read_max_bytes:
                buffer = path.read_bytes()
                ok = hashlib.sha256(buffer).hexdigest() == seg
            else:
                ok = sha256_file(path) == seg
            fixity_ok[seg] = ok
            if ok:
                hashed_ok.append(seg)
            fix["failed"] += not ok
            new_rows.append({"statement": "fixity", "object": seg, "copy": store.copy_id, "size": st.st_size, "mtime_ns": st.st_mtime_ns,
                             "result": "OK" if ok else "FAIL", "verified_utc": utc_now(), "verifier": VERIFIER})
        if not content:
            continue
        con["reused"] += len(pids) - len(todo)
        if not todo:
            continue
        if not fixity_ok.get(seg):                          # an object that failed fixity is not read for content
            con["not_read"] += len(todo)
            continue
        try:
            if buffer is not None:
                table = pq.read_table(pa.BufferReader(buffer))
                con["read_once_with_fixity"] += 1
            else:
                table = pq.read_table(path)
                con["segments_read"] += 1
                con["bytes_read"] += st.st_size
                con["read_twice"] += int(not (fresh and not rotate))       # hashed and read again (above the memory bound)
        except Exception as error:  # noqa: BLE001 -- unreadable is a finding
            con_problems.append(f"segment {seg}: unreadable ({type(error).__name__})")
            con["failed"] += len(todo)
            continue
        buffer = None
        header = store.segments()[seg]
        tags = types.get(header["table"], {})
        locs = {p["part_id"]: p for p in store.catalogue_parts(seg)}
        # section 5 gives every segment part_id, document_id and row_ix with fixed types; a catalogue may name them beside the
        # layer's columns (CO.RA.PAN's do), but they are no data columns: not typed, not decoded, not in the digest (section 3.2)
        own = [c for c in header["columns"] if c not in STRUCTURAL_COLUMNS]
        untyped = [c for c in own if c not in tags]
        if untyped:                     # section 4.2: a data column without a registered type is named, never read as JSON
            con_problems.append(f"segment {seg}: column(s) without a registered type in table {header['table']}: "
                                f"{', '.join(untyped)}")
            con["failed"] += len(todo)
            continue
        for pid in todo:
            p, key = locs[pid], bound[pid]["document_id"]
            rows = table.slice(p["row_start"], p["rows"]).to_pylist()
            ok = all(r["part_id"] == pid and r["document_id"] == key for r in rows) and \
                [r["row_ix"] for r in rows] == list(range(len(rows)))
            if ok:
                decoded = [{c: (json.loads(r[c]) if r[c] is not None and tags[c] in ("json", None) else r[c])
                            for c in own} for r in rows]
                digest = content_digest(key, header["layer"], own, decoded)
                ok = digest == p["content_digest"] and bound_part_id(digest, p["binds"], p.get("anchor")) == pid
            con["checked"] += 1
            con["failed"] += not ok
            if not ok:
                con_problems.append(f"{pid}: content does not give its digest / part id")
            new_rows.append({"statement": "content", "content_digest": p["content_digest"], "object": seg, "copy": store.copy_id,
                             "result": "OK" if ok else "FAIL", "verified_utc": utc_now(), "verifier": VERIFIER})
    out["fixity"] = {"ok": fix["failed"] == 0, **fix, "oldest_evidence_utc": oldest_evidence,   # None: every object was hashed by this run

                     "problems": [f"segment {s}: bytes do not hash to its id" for s, ok in sorted(fixity_ok.items()) if not ok][:20],
                     **({"ok_objects": sorted(hashed_ok)} if report_objects else {})}
    out["content"] = {"ok": not con_problems and con["not_read"] == 0, **con, "problems": con_problems[:20],
                      "coverage": round((con["reused"] + con["checked"] - con["failed"]) / len(bound), 6) if bound else 1.0}
    eq = sum(1 for p in bound.values() if any(e["result"] == "OK" for e in ev.equivalence.get(p["content_digest"], [])))
    out["equivalence"] = {"parts_with_evidence": eq, "coverage": round(eq / len(bound), 6) if bound else 1.0,
                          "note": "evidence that a part's rows equal a source; recorded by qualifications"}
    new_rows.append({"statement": "run", "state": state_id, "copy": store.copy_id, "run": run_no, "verified_utc": utc_now(),
                     "verifier": VERIFIER, "copy_binding": binding["action"],
                     **({"inherited_from": binding["from"]} if "from" in binding else {}),
                     **({"stopped": str(stopped)[:300]} if stopped else {})})
    seal_path = _seal_path(store, state_id)
    if stopped:
        # stopped by the caller before every object was done: the evidence appended so far stands (each row is a check that
        # happened), but there is no verdict -- no seal, and the coverage above is partial. A failure already found is a FAIL.
        found = fix["failed"] > 0 or con["failed"] > 0 or not out["registry"]["ok"] or not out["referential"]["ok"]
        done = len(fixity_ok)
        out["fixity"].update(ok=False, incomplete=True, objects_done=done)
        out["content"].update(ok=False, incomplete=True)
        out["stopped"] = str(stopped)
        out["references"] = {"status": "NOT_CHECKED", "note": "the run was stopped before the relation and reference checks"}
        out["outcome"] = "FAIL" if found else INCOMPLETE
        out["ok"] = False
        if found and seal_path.exists():
            os.replace(seal_path, seal_path.with_suffix(f".withdrawn-{run_no}.json"))
            new_rows.append({"statement": "seal_withdrawn", "state": state_id, "copy": store.copy_id, "run": run_no,
                             "verified_utc": utc_now(), "verifier": VERIFIER})
        ev.append(new_rows)
        out["seconds"] = round(time.perf_counter() - started, 3)
        return out
    # text 4.0, section 15.3 (R4.4): every target of a bound release-scope relation row is a member (or a withdrawn document,
    # which is R4.5): the verification fails otherwise. Section 15.4 (R4.5): no bound row names a withdrawn document in a
    # declared column; the declaration is the frozen specification's (``references`` overrides it, for a qualification run).
    from . import relations as RL

    facts = RL.frozen_facts(store, state_id)
    relations_ok = True
    from .release import manifest as _manifest

    if facts["relations"] and (_manifest(store, state_id).get("package_derivation") or {}).get("kind") == "SUBSET":
        # section 10: a SUBSET package is a selection of the release, another dataset; a relation row of a kept member may name
        # a member that was left out, so R4.4 (every target is a member of the state) is a rule of whole states, not of selections
        out["relations"] = {"ok": True, "findings": 0, "skipped": "SUBSET package: a selection of the release (section 10)"}
    elif facts["relations"]:
        members = {r["document_id"] for r in pq.read_table(d / "DOCUMENTS.parquet", columns=["document_id"]).to_pylist()}
        rel = RL.relation_target_findings(store, state_id, binding=bound_keys, members=members, withdrawn=withdrawn_docs, facts=facts,
                                          available=available)
        out["relations"] = {"ok": rel["ok"], "findings": len(rel["findings"]), "rows_read": rel["rows_read"],
                            "examples": rel["findings"][:5]}
        relations_ok = rel["ok"]
    # CPD-0095: a press release that holds a country above a quarter's ceiling is a release failure, however it was made
    ceiling_ok = True
    man = _manifest(store, state_id)
    if man.get("freeze_kind") == "release" and man.get("corpus") == R.OWN_CORPUS and out["referential"]["ok"]:
        from . import quarter_ceiling
        from .spec import load

        spec = load(json.loads((d / "CORPUS_SPEC.json").read_text(encoding="utf-8")))
        present = [r["document_id"] for r in pq.read_table(d / "DOCUMENTS.parquet", columns=["document_id"]).to_pylist()
                   if r["document_id"] not in withdrawn_docs]
        found_over = quarter_ceiling.release_problems(store, spec, bound_keys, present)
        out["quarter_ceiling"] = {"ok": not found_over, "problems": found_over[:20]}
        ceiling_ok = not found_over
    failed = (any(not out[k]["ok"] for k in ("registry", "referential", "fixity")) or (content and not out["content"]["ok"])
              or not relations_ok or not ceiling_ok)
    refs_ok = True
    declared = list(references) if references else facts["references"]
    if declared:
        found = RL.reference_findings(store, state_id, declared, binding=bound_keys, withdrawn=withdrawn_docs, available=available)
        out["references"] = {"declared": len(declared), "ok": found["ok"], "findings": len(found["findings"]),
                             "rows_read": found["rows_read"], "examples": found["findings"][:5]}
        refs_ok = found["ok"]
    else:                                  # section 15.4(c): not checked, and it says so; never a pass on references
        out["references"] = {"declared": 0, "status": RL.UNDECLARED, "note": "references undeclared; no claim about references"}
    out["outcome"] = "FAIL" if failed else ("WITHDRAWN_PARTS" if withdrawn_parts else
                                            "WITHDRAWN_REFERENCES" if not refs_ok else "PASS")
    out["ok"] = out["outcome"] == "PASS"
    if not failed and content:
        # the verification seal: what a reader checks before it opens the state (check_seal) -- this copy, this manifest, the
        # outcome, and per object and catalogue the size and mtime it had when it was verified (a stat, not a re-hash)
        seal = {"schema": SEAL_SCHEMA, "state": state_id, "copy": store.copy_id, "verifier": VERIFIER, "outcome": out["outcome"],
                "verified_utc": utc_now(), "manifest_sha256": sha256_file(d / "CSD_RELEASE.json"),
                "objects": {s: list(v) for s, v in sorted(stats.items())},
                # the header hash of the bytes this run parsed and verified; check_seal hashes what is on disk then
                "catalogues": {s: _catalogue_files(store, s, header_sha=store.header_sha256(s)) for s in sorted(by_seg)}}
        seal_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = seal_path.with_suffix(".tmp")
        tmp.write_text(canonical(seal) + "\n", encoding="utf-8", newline="\n")
        os.replace(tmp, seal_path)
        new_rows.append({"statement": "seal", "state": state_id, "copy": store.copy_id, "seal_sha256": sha256_file(seal_path),
                         "outcome": out["outcome"], "verified_utc": seal["verified_utc"], "verifier": VERIFIER})
        out["seal"] = str(seal_path.name)
    elif seal_path.exists():
        # a failed (or content-less) run withdraws an earlier seal: negative evidence is never stale-but-fresh
        os.replace(seal_path, seal_path.with_suffix(f".withdrawn-{run_no}.json"))
        new_rows.append({"statement": "seal_withdrawn", "state": state_id, "copy": store.copy_id, "run": run_no,
                         "verified_utc": utc_now(), "verifier": VERIFIER})
    ev.append(new_rows)
    out["seconds"] = round(time.perf_counter() - started, 3)
    return out


def verify_states(store: Store, states: Iterable[str], *, stop: Callable[[], str | None] | None = None,
                  max_seconds: float | None = None, must: int = 0, buckets: int = 0, resume: bool = False,
                  on_result: Callable[[str, dict[str, Any]], None] | None = None) -> dict[str, Any]:
    """Verify the frozen states of ONE NEW copy in one run, each distinct object read once (2026-12-22, OPS-1).

    For a copy that has no evidence yet (a controlled copy just made: ``copying.copy_store``), so that every piece of evidence the
    register holds was written by THIS run on THIS copy. The states are verified in the order given, each with its own passing
    seal, exactly as ``verify_state`` does -- but the evidence register is read once and kept up to date across the states, the
    store's catalogue caches are kept, and a state reuses what an earlier state of the run established: an object whose bytes
    were hashed in this run (same size and mtime) is not hashed again, and a part's rows are checked once per (content digest,
    object): a part relocated into another object is read again. Nothing is claimed for an object no verified state references.
    The rotation (re-hashing 1/B of the objects on every run regardless) is off by default (``buckets=0``): the whole run is the
    first and only read of every object, so there is nothing older to rotate.

    ``stop`` and ``max_seconds`` end the run between states (and ``stop`` between objects; ``max_seconds`` only after the first
    ``must`` states, which are always verified): the states not reached are listed in
    ``not_verified`` -- never claimed. A state whose verification fails is listed in ``failed`` and the run goes on, so the
    report names every failing state.

    ``resume`` (2026-12-23): the copy already holds evidence that earlier, stopped runs of this verification wrote ON IT (copy state is
    never copied); it is read once and continued, exactly as ``verify_state`` continues it. Without ``resume`` a copy with evidence is
    refused. ``on_result``: called after each state with its id and result, so that a caller can record progress.
    Returns ``verified`` (ids in order), ``failed``, ``not_verified``, ``results``
    (id -> the result of ``verify_state``), ``stopped`` and ``ok`` (every state asked for is verified and passed)."""
    ids = list(states)
    store.refresh()
    binding = store.bind_copy()
    ev = _Evidence(store, compact=True)
    if not resume and (ev.runs or ev.fixity or ev.content_rows):
        raise ValueError("verify_states is for a copy without earlier evidence (its evidence is reused as this run's own)")
    started = time.perf_counter()
    results: dict[str, dict[str, Any]] = {}
    verified: list[str] = []
    failed: list[str] = []
    stopped: str | None = None
    todo = list(ids)
    while todo:
        if stop is not None:
            stopped = stop()
        if not stopped and max_seconds is not None and len(ids) - len(todo) >= must and time.perf_counter() - started >= max_seconds:
            stopped = f"the verification time budget of {max_seconds} s is spent"
        if stopped:
            break
        state = todo[0]
        try:
            res = verify_state(store, state, full=False, buckets=buckets, evidence=ev, content_by_object=True, refresh=False, stop=stop)
        except MemoryError:
            # 2026-12-22: the machine's commit limit is shared with the intake. A state that does not fit is not a crash of the
            # whole copy: free what the run holds, try once more with the caches dropped, and otherwise stop here -- the states
            # not reached are named in ``not_verified`` (never claimed); the evidence of the objects done stands
            import gc

            gc.collect()
            store.refresh()
            try:
                res = verify_state(store, state, full=False, buckets=buckets, evidence=ev, content_by_object=True, refresh=False, stop=stop)
            except MemoryError:
                stopped = f"MemoryError while verifying {state}: the states from here on are not verified"
                break
        if res.get("outcome") == INCOMPLETE:
            stopped = str(res.get("stopped") or "stopped")
            break
        todo.pop(0)
        results[state] = res
        (verified if res.get("ok") else failed).append(state)
        if on_result is not None:
            on_result(state, res)
    return {"copy": store.copy_id, "copy_binding": binding, "verified": verified, "failed": failed, "not_verified": todo,
            "stopped": stopped, "results": results, "seconds": round(time.perf_counter() - started, 3), "ok": bool(ids) and not failed and not todo}


def object_stat(store: Store, sha: str) -> tuple[int, int] | None:
    """``(size, mtime_ns)`` of a segment's object wherever the store holds it (in service, retired or quarantined)."""
    for path in (store.object_path(sha), store.retired_path(sha), store.quarantine_path(sha)):
        try:
            st = os.stat(path)
        except (FileNotFoundError, NotADirectoryError):
            continue
        return st.st_size, st.st_mtime_ns
    return None


def check_objects(store: Store, segments: Iterable[str]) -> dict[str, Any]:
    """Fixity alone, on this copy, of objects no state of this run reads: each is hashed against its name unless this copy's
    evidence already holds it with the same size and mtime, and the evidence is appended. No verdict about any state."""
    wanted = list(segments)
    out: dict[str, Any] = {"objects": len(wanted), "checked": 0, "reused": 0, "bytes_read": 0, "failed": []}
    if not wanted:
        return out
    store.bind_copy()
    ev = _Evidence(store, compact=True)
    rows: list[dict[str, Any]] = []
    for seg in wanted:
        path = store.object_path(seg)
        st = os.stat(path) if path.is_file() else None
        e = ev.fixity.get(seg)
        if st is not None and e is not None and e["result"] == "OK" and (e["size"], e["mtime_ns"]) == (st.st_size, st.st_mtime_ns):
            out["reused"] += 1
            continue
        ok = st is not None and sha256_file(path) == seg
        out["checked"] += 1
        if not ok:
            out["failed"].append(seg)
        if st is not None:
            out["bytes_read"] += st.st_size
            rows.append({"statement": "fixity", "object": seg, "copy": store.copy_id, "size": st.st_size, "mtime_ns": st.st_mtime_ns,
                         "result": "OK" if ok else "FAIL", "verified_utc": utc_now(), "verifier": VERIFIER})
    if rows:
        ev.append(rows)
    return out


def _seal_path(store: Store, state_id: str):
    return store.evidence_path.parent / "seals" / f"{state_id}.json"


def _catalogue_files(store: Store, segment: str, *, header_sha: str | None = None) -> list[Any]:
    """The header's SHA-256 and the parts table's size and mtime (its hash is checked on every read anyway). ``header_sha``:
    the hash of the header the caller has read and verified; left out, the header is read and hashed here."""
    table = store.root / "segments" / f"{segment}.parts.parquet"
    try:
        ts = os.stat(table)
    except (FileNotFoundError, NotADirectoryError):
        ts = None
    if header_sha is None:
        header = store.root / "segments" / f"{segment}.json"
        header_sha = sha256_file(header) if header.exists() else None
    return [header_sha, [ts.st_size, ts.st_mtime_ns] if ts else None]


def check_seal(store: Store, state_id: str, *, max_age_days: float = SEAL_MAX_AGE_DAYS, accept_withdrawn_parts: bool = False,
               seen: dict[tuple[str, str], Any] | None = None) -> list[str]:
    """What stands between a reader and a VERIFIED reading of ``state_id`` on this copy; ``[]`` means none. No object is re-hashed:
    the seal of the last passing verification must name this copy and this manifest, be younger than ``max_age_days``, and every
    verified object and catalogue must still have the size, mtime (and header digest) it had then. Missing, stale or negative
    evidence is a problem; a reader refuses unless its caller opts in to an unverified reading explicitly.

    ``seen``: what a caller that checks several states of one copy in one pass already looked at. States share their objects and
    catalogues; over a share each is then looked at once, not once per state. Never carried from one run to another."""
    unbound = store.copy_binding_problem()
    if unbound:
        return [f"{state_id}: {unbound}"]
    path = _seal_path(store, state_id)
    if not path.exists():
        return [f"{state_id}: no verification seal on copy {store.copy_id} (run verify)"]
    seal = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    if seal.get("schema") != SEAL_SCHEMA or seal.get("copy") != store.copy_id or seal.get("state") != state_id:
        return [f"{state_id}: the seal is not this copy's seal of this state"]
    if seal["outcome"] != "PASS" and not (accept_withdrawn_parts and seal["outcome"] in ("WITHDRAWN_PARTS", "WITHDRAWN_REFERENCES")):
        problems.append(f"{state_id}: sealed with outcome {seal['outcome']}")
    if _age_days(seal["verified_utc"]) > max_age_days:
        problems.append(f"{state_id}: verified {seal['verified_utc']}, older than {max_age_days} days")
    manifest = store.release_dir(state_id) / "CSD_RELEASE.json"
    if not manifest.exists() or sha256_file(manifest) != seal["manifest_sha256"]:
        problems.append(f"{state_id}: the manifest is not the one verified")
    seen = {} if seen is None else seen
    for seg, (size, mtime) in seal["objects"].items():
        if ("object", seg) not in seen:
            p = store.object_path(seg)
            st = os.stat(p) if p.exists() else None
            seen["object", seg] = (st.st_size, st.st_mtime_ns) if st else None
        if seen["object", seg] != (size, mtime):
            problems.append(f"segment {seg}: changed or missing since its verification")
    for seg, (header_sha, table_stat) in seal["catalogues"].items():
        if ("catalogue", seg) not in seen:
            seen["catalogue", seg] = _catalogue_files(store, seg)
        if seen["catalogue", seg] != [header_sha, table_stat]:
            problems.append(f"catalogue of {seg}: changed since its verification")
    return problems


__all__ = ["verify_state", "verify_states", "check_objects", "object_stat", "record_equivalence", "check_seal", "VERIFIER", "SEAL_MAX_AGE_DAYS", "INCOMPLETE"]
