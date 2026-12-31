"""A declared admission-status change of named layers (``restate``): a step of its own, never a side effect of an intake.

A part binds ``{layer_version, status, pins, readings}`` (contract section 3.3), so a layer whose admission status changes needs
new parts: the same rows under the new status. :func:`restate_status` makes them from the work index's head state, under the
store's writer lock:

1. the head state's own specification (``CORPUS_SPEC.json``) with the named layers' ``status`` changed -- nothing else; it must
   be the specification the code gives (``expected_spec``, the press spec), so that the next intake continues under it;
2. every bound part of the named layers is read back from its segment and taken in again (``Intake.restate_part``): its rows must
   give its content digest and its binds must be the old ones but for the status, before anything is written. No row is
   recomputed and no other part changes;
3. the state is frozen as a ``working_state`` whose ``previous_release`` is the head, with a declared ``spec_change``
   (``from_spec_sha256`` of the head, a reason naming the decision);
4. the work index's head binding, ``head`` and ``head_validation`` move to the new state in one transaction, so that the next
   ``increment`` continues from it and carries its proven entries (no full rebuild).

Crash safety follows ``press_incremental``: the journal entry (kind ``restate``) is committed first; the index changes commit with
the new head only after the freeze. An interruption before the freeze leaves the head where it was (new parts stay stored,
unbound, and are found again by identity); a state frozen but not committed is adopted on the rerun only if it is exactly the
state recomputed. An intake refuses to run while a restatement is begun.

:func:`restate_versions` is the second declared step: a layer whose version was one constant of the specification gets the version
of each document (the extraction and block layers, for a change of extractor). It writes and rebinds no part -- the new state
binds exactly the head's parts, after proving that an intake under the new specification would bind each of them so.

:func:`layer_rows_digest` is the proof that the rows did not change: one digest per layer over every bound part's stored cell
values (JSON text as stored), computed from each state's own binding files.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import release as R
from . import spec as S
from .identity import canonical
from .intake import Intake
from .press_incremental import _adopt, _sha_file, proven_carry
from .store import Store, StoreError, utc_now
from .work_index import WorkIndex, WorkIndexError

KIND = "restate"
VERSION_PROVENANCE_KIND = "csd-version-restatement/v1"
PROVENANCE_KIND = "csd-status-restatement/v1"


class RestateRefused(ValueError):
    pass


def restated_spec_raw(raw: Mapping[str, Any], layers: Sequence[str], status: str) -> tuple[dict[str, Any], dict[str, str]]:
    """The specification ``raw`` with the named layers' status set to ``status`` (nothing else), and each layer's former status.
    Refused: an unknown status or layer, or a layer that already has the status."""
    if status not in S.STATUSES:
        raise RestateRefused(f"status {status!r} is not one of {S.STATUSES}")
    if not layers:
        raise RestateRefused("no layer named")
    out = json.loads(canonical(raw))
    before: dict[str, str] = {}
    for name in sorted(set(layers)):
        if name not in out["layers"]:
            raise RestateRefused(f"{name}: no layer of the specification")
        before[name] = out["layers"][name].get("status", "PRODUCTION")
        if before[name] == status:
            raise RestateRefused(f"{name}: already {status}")
        out["layers"][name]["status"] = status
    return out, before


def _check_layers(spec: S.CorpusSpec, layers: Sequence[str]) -> dict[str, S.TableSpec]:
    """The table of each named layer. Refused: a layer whose parts other parts depend on by identity -- a base layer with
    stand-off layers (their anchor is its part id), a layer another names in ``on_document_layers`` -- and corpus_scoped
    tables (not needed; their groups would be restated by ``add_group``)."""
    owner = {l: t for t in spec.tables for l in t.layers}
    problems = []
    for name in layers:
        t = owner.get(name)
        if t is None:
            problems.append(f"{name}: no table holds it")
            continue
        if sum(name in other.layers for other in spec.tables) > 1:
            problems.append(f"{name}: a layer spread over several tables is not restated here")
        if t.kind == "corpus_scoped":
            problems.append(f"{name}: a layer of the corpus_scoped table {t.name} is not restated here")
        if t.base == name and len(t.layers) > 1:
            problems.append(f"{name}: the base layer of {t.name}, on which its stand-off layers anchor")
        problems += [f"{name}: {other.name} binds on it" for other in spec.layers.values() if name in other.on_document_layers]
    if problems:
        raise RestateRefused("; ".join(problems))
    return {name: owner[name] for name in layers}


def _members(store: Store, state_id: str) -> tuple[list[str], dict[str, str], dict[str, list[str]]]:
    """Membership, clusters and groups of a frozen state, from its (checked) binding files."""
    import pyarrow.parquet as pq

    d = store.release_dir(state_id)
    entries, _label = R.binding_entries(R.manifest(store, state_id))
    for file in ("DOCUMENTS.parquet", "GROUPS.parquet"):
        if file in entries:
            problem = R.check_binding_file(d, file, entries[file])
            if problem:
                raise StoreError(f"{state_id}: {problem}")
    docs = pq.read_table(d / "DOCUMENTS.parquet").to_pylist()
    documents = [r["document_id"] for r in sorted(docs, key=lambda r: r["doc_order"])]
    cluster_of = {r["document_id"]: r["cluster"] for r in docs}
    groups: dict[str, list[str]] = {}
    if "GROUPS.parquet" in entries:
        for r in pq.read_table(d / "GROUPS.parquet").to_pylist():
            groups.setdefault(r["table"], []).append(r["group_key"])
    return documents, cluster_of, groups


def _frozen_spec(store: Store, state_id: str) -> dict[str, Any]:
    man = R.manifest(store, state_id)
    raw = json.loads((store.release_dir(state_id) / "CORPUS_SPEC.json").read_text(encoding="utf-8"))
    if S.load(raw).sha256() != man["corpus_spec"]["sha256"]:
        raise StoreError(f"{state_id}: CORPUS_SPEC.json is not the specification the state names")
    return raw


def _freeze_and_move_head(idx: WorkIndex, store: Store, *, state_id: str, previous: str, head: Mapping[str, Any], prev: Mapping,
                          new_binding: Mapping, documents: list[str], cluster_of: Mapping[str, str], groups: Mapping[str, list[str]],
                          new_spec: S.CorpusSpec, old_man: Mapping[str, Any], spec_change: Mapping[str, str],
                          provenance: Mapping[str, Any], adopt: bool, intake_no: int, cursor_offset: int,
                          journal: Mapping[str, Any], fail_at: str | None, timings: dict[str, float]) -> tuple[dict, dict, list]:
    """The end of a restatement: the new binding located, frozen as a working state continuing ``previous`` under ``new_spec``
    (a declared ``spec_change``), and the index's head moved to it in one transaction. Returns ``(frozen, head change, segments
    newly catalogued)``."""
    t = timings
    # --- locations: carried from the head when still available, else the newest available location ---------------------------
    synced = idx.sync_catalogue(store)
    avail: dict[str, bool] = {}

    def available(seg: str) -> bool:
        if seg not in avail:
            avail[seg] = store.available(seg)
        return avail[seg]

    located: dict[tuple[str, str, str], tuple] = {}
    for k, pid in new_binding.items():
        p = prev.get(k)                                # a key the head did not have: a layer added by ``csd.linguistic``
        if p is not None and p[0] == pid and available(p[1]):
            located[k] = tuple(p[:4])
            continue
        where = next(((s, a, n) for s, a, n in idx.locations(pid) if available(s)), None)
        if where is None:
            raise WorkIndexError(f"part {pid}: no available location")
        located[k] = (pid, *where)
    starts = {v[0]: (v[1], v[2], v[3]) for v in located.values()}
    if fail_at == "before_freeze":
        raise RuntimeError("injected failure before the freeze (test)")

    t0 = time.perf_counter()
    if adopt:
        frozen = _adopt(store, state_id, documents, cluster_of, new_binding, groups)
        man = R.manifest(store, state_id)
        if man["corpus_spec"]["sha256"] != new_spec.sha256() or man.get("previous_release") != previous or \
                (man.get("provenance") or {}).get("spec_change", {}).get("from_spec_sha256") != (spec_change or {}).get("from_spec_sha256"):
            raise WorkIndexError(f"{state_id} is frozen but is not this restatement: a person decides")
        frozen["freeze_validation"] = {"mode": "adopted"}
    else:
        frozen = R.freeze(store, new_spec, state_id=state_id, kind="working_state", documents=documents, cluster_of=cluster_of,
                          binding=new_binding, groups=groups, previous=previous,
                          provenance=dict(provenance),
                          readings=old_man.get("readings"), spec_change=spec_change,
                          catalogue=idx.catalogue, locate=lambda pid: starts[pid],
                          catalogue_entries=idx.catalogue_entries, parts_count=idx.parts_count)
    t["freeze"] = round(time.perf_counter() - t0, 3)
    if fail_at == "after_freeze":
        raise RuntimeError("injected failure after the freeze, before the index commits (test)")

    # --- the index: head binding (with catalogue values), head, validation record, journal -- one transaction ----------------
    t0 = time.perf_counter()
    need: dict[str, set[str]] = {}
    for k, v in located.items():
        p = prev.get(k)
        if p is not None and p[0] == v[0] and p[1] == v[1]:
            located[k] = (*v[:4], p[4], p[5])
        else:
            need.setdefault(v[1], set()).add(v[0])
    values = {}
    for seg, pids in need.items():
        for e in idx.catalogue_entries(seg, pids):
            values[(seg, e["part_id"])] = (str(e["binds"]["layer_version"]), e["binds"]["status"])
    for k, v in located.items():
        if len(v) == 4:
            located[k] = (*v, *values[(v[1], v[0])])
    head_change = idx.set_head(located, groups, old=prev)
    idx.put("head", {"state": state_id, "manifest_sha256": frozen["manifest_sha256"]})
    if adopt:
        idx.db.execute("DELETE FROM meta WHERE key='head_validation'")        # the next freeze validates in full
    else:
        idx.put("head_validation", {"state": state_id, "manifest_sha256": frozen["manifest_sha256"], "validator": R.FREEZE_VALIDATOR,
                                    "spec_sha256": new_spec.sha256(), "types_sha256": frozen["types_sha256"],
                                    "binding_sha256": WorkIndex.binding_digest(located), "mode": frozen["freeze_validation"]["mode"]})
    idx.journal_end(intake_no, "ADOPTED" if adopt else "COMMITTED", cursor_offset,
                    {"kind": KIND, "state": state_id, "manifest_sha256": frozen["manifest_sha256"], "from_state": previous,
                     **journal})
    idx.commit()
    t["index"] = round(time.perf_counter() - t0, 3)
    return frozen, head_change, synced


def restate_status(*, store_root: Path | str, index_path: Path | str, state_id: str, layers: Sequence[str], status: str,
                   decision: str, expected_spec: S.CorpusSpec | None = None, staging: bool = True,
                   fail_at: str | None = None) -> dict[str, Any]:
    """Restate the admission status of ``layers`` from the index's head into the new working state ``state_id``. ``decision``:
    the reference of the recorded decision (required). ``expected_spec``: the specification the result must have (the code's;
    the CLI passes ``press.load_spec()``). ``fail_at`` (tests): ``before_freeze`` or ``after_freeze`` raises there."""
    if not str(decision or "").strip():
        raise RestateRefused("a status change is made only under a recorded decision (decision reference missing)")
    if status not in S.STATUSES:
        raise RestateRefused(f"status {status!r} is not one of {S.STATUSES}")
    layers = sorted(set(layers))
    started = time.perf_counter()
    t: dict[str, float] = {}
    idx = WorkIndex(index_path)
    lock = contextlib.ExitStack()
    try:
        store = Store(store_root)
        lock.enter_context(store.writer(f"csd restate-status {state_id}"))
        head = idx.get("head")
        if not head:
            raise RestateRefused("the work index has no head state to restate")
        previous = head["state"]
        if previous not in store.states() or _sha_file(store.release_dir(previous) / "CSD_RELEASE.json") != head["manifest_sha256"]:
            raise WorkIndexError(f"the index's head {previous} is not the state frozen in this store")
        begun = idx.begun()
        adopt = False
        if begun:
            if begun.get("kind") != KIND or begun["state_id"] != state_id:
                raise WorkIndexError(f"journal entry {begun['intake_no']} ({begun.get('kind', 'intake')} of {begun['state_id']}) is "
                                     "begun and not committed: resume it with its own command first")
            if state_id in store.states():
                adopt = True
            else:
                idx.journal_end(begun["intake_no"], "ABANDONED", None, {"kind": KIND, "reason": "not frozen; redone"})
        elif state_id in store.states():
            raise RestateRefused(f"{state_id} is already frozen in this store")
        old_man = R.manifest(store, previous)
        old_raw = _frozen_spec(store, previous)
        new_raw, before = restated_spec_raw(old_raw, layers, status)
        new_spec = S.load(new_raw)
        if expected_spec is not None and expected_spec.sha256() != new_spec.sha256():
            raise RestateRefused(f"the restated specification {new_spec.sha256()[:12]} is not the expected one "
                                 f"{expected_spec.sha256()[:12]}: the head's specification differs from it by more than the status "
                                 "of the named layers, or the code's specification was not changed")
        tables = _check_layers(new_spec, layers)
        reason = (f"declared admission-status change of layer(s) {', '.join(layers)}: "
                  + ", ".join(f"{l} {before[l]} -> {status}" for l in layers) + f" (decision {decision}); no row recomputed")
        cursor_offset = idx.cursor()["offset"]
        intake_no = begun["intake_no"] if adopt else idx.journal_begin(state_id, cursor_offset, kind=KIND)

        idx.begin()
        t0 = time.perf_counter()
        idx.sync_catalogue(store)
        prev = idx.head_binding()
        record = idx.get("head_validation")
        carried, why = proven_carry(record, head, prev)
        if carried is None:
            raise WorkIndexError(f"the index's head binding is not proven ({why}): reconcile it before a restatement")
        documents, cluster_of, groups = _members(store, previous)
        dtable = new_spec.documents_table
        dbase = new_spec.table(dtable).base
        if {k[2] for k in prev if k[0] == dtable and k[1] == dbase} != set(documents) or \
                {tb: sorted(v) for tb, v in groups.items()} != idx.head_groups():
            raise WorkIndexError(f"the index's head binding does not hold the members and groups of {previous}")
        t["read_head"] = round(time.perf_counter() - t0, 3)

        # --- every bound part of the named layers, taken in again under the new status -------------------------------------------
        t0 = time.perf_counter()
        import pyarrow.parquet as pq

        targets = sorted(k for k in prev if k[1] in tables)
        by_seg: dict[str, list[tuple[str, str, str]]] = {}
        for k in targets:
            by_seg.setdefault(prev[k][1], []).append(k)
        types = store.types()
        intake = Intake(store, new_spec, intake_id=f"restate-{state_id}", staging=staging, part_lookup=idx.has_part)
        counts = {l: {"parts": 0, "rows": 0} for l in layers}
        for seg, keys in sorted(by_seg.items()):
            entries = {p["part_id"]: p for p in store.catalogue_parts(seg)}
            table = tables[keys[0][1]]
            for k in keys:
                if tables[k[1]] is not table:
                    raise WorkIndexError(f"segment {seg} holds parts of two tables")
            layer_cols = {k[1]: table.layer_columns(k[1]) for k in keys}
            cols = sorted({c for v in layer_cols.values() for c in v})
            data = pq.read_table(store.object_path(seg), columns=cols)
            for k in keys:
                pid, _s, start, n = prev[k][:4]
                entry = entries.get(pid)
                if entry is None or int(entry["row_start"]) != int(start) or int(entry["rows"]) != int(n):
                    raise WorkIndexError(f"{k}: part {pid} is not where the index says ({seg})")
                own = layer_cols[k[1]]
                rows = data.slice(int(start), int(n)).select(own).to_pylist()
                js = [c for c in own if types.get(table.name, {}).get(c) in ("json", None)]
                for r in rows:
                    for c in js:
                        if r[c] is not None:
                            r[c] = json.loads(r[c])
                intake.restate_part(table.name, k[1], k[2], rows, entry=entry, cluster=entry.get("cluster") or cluster_of[k[2]])
                counts[k[1]]["parts"] += 1
                counts[k[1]]["rows"] += int(n)
        receipt = intake.close(provenance={"kind": PROVENANCE_KIND, "from_state": previous, "layers": layers, "status": status,
                                           "decision": decision})
        t["intake"] = round(time.perf_counter() - t0, 3)
        new_binding = {k: v[0] for k, v in prev.items()}
        changed = {k: intake.binding[k] for k in targets}
        new_binding.update(changed)

        spec_change = {"from_spec_sha256": old_man["corpus_spec"]["sha256"], "reason": reason}
        provenance = {"kind": PROVENANCE_KIND, "builder": "restate", "from_state": previous,
                      "from_state_manifest_sha256": head["manifest_sha256"], "decision": decision,
                      "layers": {l: {"table": tables[l].name, "from_status": before[l], "to_status": status, **counts[l]}
                                 for l in layers},
                      "intake": receipt["intake"], "rows_recomputed": 0}
        frozen, head_change, synced = _freeze_and_move_head(
            idx, store, state_id=state_id, previous=previous, head=head, prev=prev, new_binding=new_binding, documents=documents,
            cluster_of=cluster_of, groups=groups, new_spec=new_spec, old_man=old_man, spec_change=spec_change, provenance=provenance,
            adopt=adopt, intake_no=intake_no, cursor_offset=cursor_offset,
            journal={"decision": decision, "layers": layers, "status": status}, fail_at=fail_at, timings=t)
    except BaseException:
        idx.rollback()
        idx.close()
        lock.close()
        raise
    lock.close()
    idx.close()
    return {"state": state_id, "previous": previous, "manifest_sha256": frozen["manifest_sha256"], "adopted": adopt,
            "spec_sha256": {"from": old_man["corpus_spec"]["sha256"], "to": new_spec.sha256()}, "spec_change_reason": reason,
            "layers": {l: {"from_status": before[l], "to_status": status, **counts[l]} for l in layers},
            "parts_rebound": len(changed), "parts_unchanged": len(new_binding) - len(changed), "receipt": receipt,
            "catalogues_synced": len(synced), "freeze_validation": frozen["freeze_validation"], **head_change,
            "timings": t, "seconds": round(time.perf_counter() - started, 3), "finished_utc": utc_now()}


def restated_version_spec_raw(raw: Mapping[str, Any], expected: S.CorpusSpec, layers: Sequence[str]) \
        -> tuple[dict[str, Any], dict[str, tuple[str, str]]]:
    """The specification ``raw`` with the named layers' version changed from a constant to the documents column ``expected`` takes
    it from (and that column named in ``meta``), nothing else; and per layer ``(former constant, column)``."""
    if not layers:
        raise RestateRefused("no layer named")
    out = json.loads(canonical(raw))
    change: dict[str, tuple[str, str]] = {}
    for name in sorted(set(layers)):
        if name not in out["layers"] or name not in expected.layers:
            raise RestateRefused(f"{name}: no layer of the specification")
        old, new = out["layers"][name]["version"], dict(expected.layers[name].version)
        if set(old) != {"constant"} or set(new) != {"meta"}:
            raise RestateRefused(f"{name}: only a change from a constant version to a per-document one is restated ({old} -> {new})")
        change[name] = (old["constant"], new["meta"])
        out["layers"][name]["version"] = new
        if new["meta"] not in out.get("meta", []):
            out["meta"] = [*out.get("meta", []), new["meta"]]
    return out, change


def restate_versions(*, store_root: Path | str, index_path: Path | str, state_id: str, layers: Sequence[str], decision: str,
                     expected_spec: S.CorpusSpec, fail_at: str | None = None) -> dict[str, Any]:
    """Restate the named layers from one constant version to a version **per document**, from the index's head into the new
    working state ``state_id`` under ``expected_spec`` (the code's specification).

    No part is written and none rebound: the new state binds exactly the head's parts. It is made only if that is what an intake
    under the new specification would bind -- every bound part of the named layers carries the former constant as its version,
    and so does the version column of its document; otherwise it is refused before anything is written. Crash safety, the journal
    and the move of the index's head are those of :func:`restate_status`."""
    if not str(decision or "").strip():
        raise RestateRefused("a specification change is made only under a recorded decision (decision reference missing)")
    layers = sorted(set(layers))
    started = time.perf_counter()
    t: dict[str, float] = {}
    idx = WorkIndex(index_path)
    lock = contextlib.ExitStack()
    try:
        store = Store(store_root)
        lock.enter_context(store.writer(f"csd restate-versions {state_id}"))
        head = idx.get("head")
        if not head:
            raise RestateRefused("the work index has no head state to restate")
        previous = head["state"]
        if previous not in store.states() or _sha_file(store.release_dir(previous) / "CSD_RELEASE.json") != head["manifest_sha256"]:
            raise WorkIndexError(f"the index's head {previous} is not the state frozen in this store")
        begun = idx.begun()
        adopt = False
        if begun:
            if begun.get("kind") != KIND or begun["state_id"] != state_id:
                raise WorkIndexError(f"journal entry {begun['intake_no']} ({begun.get('kind', 'intake')} of {begun['state_id']}) is "
                                     "begun and not committed: resume it with its own command first")
            if state_id in store.states():
                adopt = True
            else:
                idx.journal_end(begun["intake_no"], "ABANDONED", None, {"kind": KIND, "reason": "not frozen; redone"})
        elif state_id in store.states():
            raise RestateRefused(f"{state_id} is already frozen in this store")
        old_man = R.manifest(store, previous)
        new_raw, change = restated_version_spec_raw(_frozen_spec(store, previous), expected_spec, layers)
        new_spec = S.load(new_raw)
        if expected_spec.sha256() != new_spec.sha256():
            raise RestateRefused(f"the restated specification {new_spec.sha256()[:12]} is not the expected one "
                                 f"{expected_spec.sha256()[:12]}: the head's specification differs from it by more than the "
                                 "version of the named layers")
        owner = {l: table for table in new_spec.tables for l in table.layers}
        if any(owner[l].kind == "corpus_scoped" for l in layers):
            raise RestateRefused("a layer of a corpus_scoped table has no version per document")
        if any(sum(l in table.layers for table in new_spec.tables) > 1 for l in layers):
            raise RestateRefused("a layer spread over several tables is not restated here")

        idx.begin()
        t0 = time.perf_counter()
        idx.sync_catalogue(store)
        prev = idx.head_binding()
        carried, why = proven_carry(idx.get("head_validation"), head, prev)
        if carried is None:
            raise WorkIndexError(f"the index's head binding is not proven ({why}): reconcile it before a restatement")
        documents, cluster_of, groups = _members(store, previous)
        dtable = new_spec.table(new_spec.documents_table)
        if {k[2] for k in prev if k[0] == dtable.name and k[1] == dtable.base} != set(documents) or \
                {tb: sorted(v) for tb, v in groups.items()} != idx.head_groups():
            raise WorkIndexError(f"the index's head binding does not hold the members and groups of {previous}")
        t["read_head"] = round(time.perf_counter() - t0, 3)

        # --- what an intake under the new specification would bind: the same version per document -----------------------------
        t0 = time.perf_counter()
        import pyarrow.parquet as pq

        values: dict[str, dict[str, str]] = {}
        for column in sorted({c for _old, c in change.values()}):
            holder = next((l for l, cols in dtable.layers.items() if column in cols), None)
            if holder is None:
                raise RestateRefused(f"{column}: not a column of the documents table")
            by_seg: dict[str, list[tuple[str, int]]] = {}
            for key, v in prev.items():
                if key[0] == dtable.name and key[1] == holder:
                    by_seg.setdefault(v[1], []).append((key[2], int(v[2])))
            values[column] = {}
            for seg, wanted in by_seg.items():
                data = pq.read_table(store.object_path(seg), columns=[column]).column(column)
                for document, start in wanted:
                    values[column][document] = data[start].as_py()
        counts = {l: {"parts": 0, "rows": 0} for l in layers}
        differing: list[str] = []
        for key, v in prev.items():
            if key[1] not in change:
                continue
            old, column = change[key[1]]
            if v[4] != old or values[column].get(key[2]) != old:
                differing.append(f"{key[1]}/{key[2]}: part version {v[4]}, document {column} {values[column].get(key[2])}")
            counts[key[1]]["parts"] += 1
            counts[key[1]]["rows"] += int(v[3])
        if differing:
            raise RestateRefused(f"{len(differing)} part(s) would not be bound so by an intake, e.g. {sorted(differing)[0]}")
        t["verify_versions"] = round(time.perf_counter() - t0, 3)

        reason = (f"declared version change of layer(s) {', '.join(layers)}: "
                  + ", ".join(f"{l} constant {change[l][0]} -> per document ({change[l][1]})" for l in layers)
                  + f" (decision {decision}); no part rewritten")
        cursor_offset = idx.cursor()["offset"]
        intake_no = begun["intake_no"] if adopt else None
        if intake_no is None:                          # committed before the store is touched, as an intake's journal entry is
            idx.commit()
            intake_no = idx.journal_begin(state_id, cursor_offset, kind=KIND)
            idx.begin()
        new_binding = {k: v[0] for k, v in prev.items()}
        spec_change = {"from_spec_sha256": old_man["corpus_spec"]["sha256"], "reason": reason}
        provenance = {"kind": VERSION_PROVENANCE_KIND, "builder": "restate", "from_state": previous,
                      "from_state_manifest_sha256": head["manifest_sha256"], "decision": decision,
                      "layers": {l: {"table": owner[l].name, "from_version": {"constant": change[l][0]},
                                     "to_version": {"meta": change[l][1]}, **counts[l]} for l in layers},
                      "rows_recomputed": 0}
        frozen, head_change, synced = _freeze_and_move_head(
            idx, store, state_id=state_id, previous=previous, head=head, prev=prev, new_binding=new_binding, documents=documents,
            cluster_of=cluster_of, groups=groups, new_spec=new_spec, old_man=old_man, spec_change=spec_change, provenance=provenance,
            adopt=adopt, intake_no=intake_no, cursor_offset=cursor_offset,
            journal={"decision": decision, "layers": layers, "change": "version"}, fail_at=fail_at, timings=t)
    except BaseException:
        idx.rollback()
        idx.close()
        lock.close()
        raise
    lock.close()
    idx.close()
    return {"state": state_id, "previous": previous, "manifest_sha256": frozen["manifest_sha256"], "adopted": adopt,
            "spec_sha256": {"from": old_man["corpus_spec"]["sha256"], "to": new_spec.sha256()}, "spec_change_reason": reason,
            "layers": {l: {"from_version": change[l][0], "version_column": change[l][1], **counts[l]} for l in layers},
            "parts_rebound": 0, "parts_unchanged": len(new_binding), "catalogues_synced": len(synced),
            "freeze_validation": frozen["freeze_validation"], **head_change, "timings": t,
            "seconds": round(time.perf_counter() - started, 3), "finished_utc": utc_now()}


def layer_rows_digest(store_root: Path | str, state_id: str, layers: Sequence[str]) -> dict[str, dict[str, Any]]:
    """Per layer: the bound parts, their rows, their statuses and one SHA-256 over every bound part's stored cell values (JSON
    columns as the stored text, nothing decoded), keyed and ordered by document or group -- from the state's own binding files.
    Two states whose digests agree for a layer bind byte-identical rows for it."""
    import pyarrow.parquet as pq

    store = Store(store_root)
    d = store.release_dir(state_id)
    man = R.manifest(store, state_id)
    entries, _label = R.binding_entries(man)
    for file, entry in entries.items():
        problem = R.check_binding_file(d, file, entry)
        if problem:
            raise StoreError(f"{state_id}: {problem}")
    spec = S.load(_frozen_spec(store, state_id))
    spread = {l for l in layers if sum(l in t.layers for t in spec.tables) > 1}        # one digest over every table of the layer
    wanted = set(layers)
    partial: dict[str, set[str]] = {}
    for r in pq.read_table(d / "PARTS.parquet").to_pylist():
        if r["layer"] in wanted:
            partial.setdefault(r["segment"], set()).add(r["part_id"])
    per: dict[str, dict[str, str]] = {l: {} for l in layers}
    out: dict[str, dict[str, Any]] = {l: {"parts": 0, "rows": 0, "statuses": set()} for l in layers}
    for s in pq.read_table(d / "SEGMENTS.parquet").to_pylist():
        if s["layer"] not in wanted:
            continue
        layer = s["layer"]
        cols = sorted(spec.table(s["table"]).layer_columns(layer))
        chosen = [p for p in store.catalogue_parts(s["segment"])
                  if (s["mode"] == "ALL" or p["part_id"] in partial.get(s["segment"], ()))
                  and str(p["binds"]["layer_version"]) == s["layer_version"] and p["binds"]["status"] == s["status"]]
        data = pq.read_table(store.object_path(s["segment"]), columns=cols) if store.available(s["segment"]) else None
        for p in chosen:
            if data is not None:
                part = data.slice(int(p["row_start"]), int(p["rows"]))
            else:                                       # the bound segment was retired: the part's newest available copy
                seg, start, n = store.current_location(p["part_id"])
                part = pq.read_table(store.object_path(seg), columns=cols).slice(start, n)
            values = [[r[c] for c in cols] for r in part.to_pylist()]
            key = f"{s['table']}\x1f{p['document_id']}" if layer in spread else p["document_id"]
            per[layer][key] = hashlib.sha256(canonical(values).encode("utf-8")).hexdigest()
            out[layer]["parts"] += 1
            out[layer]["rows"] += len(values)
            out[layer]["statuses"].add(s["status"])
    for layer in layers:
        h = hashlib.sha256()
        for key in sorted(per[layer]):
            h.update(f"{key}\x1f{per[layer][key]}\n".encode("utf-8"))
        out[layer]["rows_sha256"] = h.hexdigest()
        out[layer]["statuses"] = sorted(out[layer]["statuses"])
    return out


def rows_identical(a: Mapping[str, Mapping[str, Any]], b: Mapping[str, Mapping[str, Any]]) -> bool:
    return set(a) == set(b) and all(a[l]["rows_sha256"] == b[l]["rows_sha256"] and a[l]["parts"] == b[l]["parts"]
                                    and a[l]["rows"] == b[l]["rows"] for l in a)


__all__ = ["restate_status", "restate_versions", "restated_version_spec_raw", "restated_spec_raw", "layer_rows_digest",
           "rows_identical", "RestateRefused", "KIND"]
