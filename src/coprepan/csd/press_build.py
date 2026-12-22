"""Building CO.PRE.PAN states of the scientific dataset from the native objects -- full or incremental, from a pinned ledger.

One call of :func:`build_state` makes one ``working_state`` from a ledger file (a pinned copy, or a prefix of it: the ledger as it
stood at an earlier moment, since it is append-only):

1. ``scientific_processing.export_candidates`` selects the annotated documents the export would take and replays their extraction
   from the sealed packs (checked against the ledger row); fetches handled by an earlier state (``skip``) are not read again;
2. each new document becomes its CSD rows (``press.document_input``) and is taken in; one version per work (the newest fetch, the
   export's rule): a newer version replaces a member (a correction), an older one arriving late is recorded as superseded;
3. the members' text reuse (``text-reuse/2``) is brought up to date incrementally and stated per subject document;
4. the corpus-state tables (every ledger row, why a fetch is not a member, the outlet rows) are stated for the whole state;
5. the binding -- the previous state's parts for every member kept, plus what this intake bound -- is frozen.

A work directory beside the store holds two regenerable caches (``memo.json``: what each processed fetch became; ``reuse.pickle``:
the reuse index). Both can be rebuilt from the store and the ledger; neither is part of the dataset.
"""

from __future__ import annotations

import json
import os
import pickle
import time
from pathlib import Path
from typing import Any, Mapping

from . import press as P
from . import release as R
from .intake import Intake
from .store import Store, utc_now

PER_DOCUMENT_TABLES = ("documents", "units", "sentences", "tokens")
VIOLATION = "analysis_contract_violation"    # the analysis export would refuse the document's rows (exclusion reason)


def _memo(workdir: Path) -> dict[str, Any]:
    p = workdir / "memo.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"fetches": {}, "members": {}, "states": []}


def _save(workdir: Path, memo: Mapping[str, Any], reuse: P.ReuseState) -> None:
    tmp = workdir / "memo.json.tmp"
    tmp.write_text(json.dumps(memo, sort_keys=True), encoding="utf-8")
    os.replace(tmp, workdir / "memo.json")
    with open(workdir / "reuse.pickle.tmp", "wb") as handle:
        pickle.dump(reuse, handle, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(workdir / "reuse.pickle.tmp", workdir / "reuse.pickle")


def _reuse(workdir: Path) -> P.ReuseState:
    p = workdir / "reuse.pickle"
    if p.exists():
        with open(p, "rb") as handle:
            return pickle.load(handle)
    return P.ReuseState()


def build_state(*, runtime: Path, ledger: Path, store_root: Path, workdir: Path, state_id: str, staging: bool,
                previous: str | None = None, limit: int | None = None, progress=None) -> dict[str, Any]:
    from .. import core_pipeline, analysis_export, enrichment, layer_store, registry, scientific_processing as SP
    from ..analysis_contract import ContractViolation

    started = time.perf_counter()
    timings: dict[str, float] = {}
    workdir.mkdir(parents=True, exist_ok=True)
    store = Store(store_root, create=True)
    spec = P.load_spec()
    store.register_types(P.types_json(), source=P.SPEC_NAME)
    memo = _memo(workdir)
    if (previous or None) != (memo["states"][-1] if memo["states"] else None):
        raise ValueError(f"the work directory's last state is {memo['states'][-1] if memo['states'] else None}, not {previous}")
    if previous:
        R.check_continuation(store, previous, spec)                # before any part is written
    reuse = _reuse(workdir)
    workspace = core_pipeline.Workspace(Path(runtime))
    scope = SP.load_scope()
    reg = registry.load_registry(SP._REPOSITORY / "config" / "outlet_registry.json")
    layers = layer_store.LayerStore(Path(runtime) / "layers")
    members: dict[str, str] = dict(memo["members"])               # work -> fetch id
    fetches: dict[str, dict[str, Any]] = memo["fetches"]
    superseded: dict[str, tuple[str, str]] = {}
    left_ids: dict[str, list[str]] = {}
    left: dict[str, int] = {}
    violations: dict[str, str] = {}                               # fetch id -> the analysis contract's finding

    with store.writer(f"press build {state_id}"):
        intake = Intake(store, spec, intake_id=f"press-{state_id}", staging=staging)
        t0 = time.perf_counter()
        n = 0
        for found in SP.export_candidates(workspace, scope, store_root=Path(runtime) / "layers", ledger=ledger, left=left, reg=reg,
                                          skip=set(fetches) | set(memo.get("refused", {})), left_ids=left_ids):
            row = found["row"]
            fp = (row.get("metadata") or {}).get("fingerprint")
            found = {**found, "enrichment": json.loads(layers.read(enrichment.STAGE, fp).decode("utf-8")) if fp else None}
            try:
                doc = P.document_input(found, reg.resolve(found["candidate"]["outlet_id"]))
            except ContractViolation as error:
                # the analysis export refuses the document's rows (crosscorpus-analysis/v1); it is not a member, and the
                # exclusion says why -- one document never stops the build, and nothing is repaired here
                fid = row["fetch_id"]
                violations[fid] = str(error)[:500]
                left_ids.setdefault(VIOLATION, []).append(fid)
                left[VIOLATION] = left.get(VIOLATION, 0) + 1
                continue
            fetches[doc.fetch_id] = {"work": doc.work_id, "dvid": doc.document_id, "fetched_at": doc.fetched_at, "published": doc.published,
                                     "outlet": doc.outlet_id, "cluster": doc.cluster, "run": row.get("run_id")}
            current = members.get(doc.work_id)
            cur = fetches.get(current) if current else None
            if cur and cur["fetched_at"] >= doc.fetched_at:
                superseded[doc.fetch_id] = (doc.document_id, cur["dvid"])
            else:
                if cur:
                    superseded[current] = (cur["dvid"], doc.document_id)
                    if cur["dvid"] in intake.cluster_of:
                        intake.forget(cur["dvid"])
                if doc.document_id in intake.cluster_of:              # the same text fetched twice in this intake
                    intake.forget(doc.document_id)
                intake.add_document(doc.document_id, doc.tables)
                members[doc.work_id] = doc.fetch_id
            reuse.add(doc.document_id, outlet_id=doc.outlet_id, body_text=doc.body_text, published=doc.published or None,
                      fetched_at=doc.fetched_at)
            n += 1
            if progress and n % 500 == 0:
                progress({"documents": n, "seconds": round(time.perf_counter() - t0, 1)})
            if limit and n >= limit:
                break
        timings["documents"] = round(time.perf_counter() - t0, 3)
        # members of this state
        member_fetch = {f: w for w, f in members.items()}
        held = set(left_ids.get("held_since_processing", ()))
        for f in sorted(held & set(member_fetch)):                  # a hold that now covers a member withdraws it
            del members[member_fetch[f]]
        dvids = {fetches[f]["dvid"]: fetches[f] for f in members.values()}
        order = sorted(dvids, key=lambda d: (dvids[d]["published"] or "9999", dvids[d]["fetched_at"], d))
        cluster_of = {d: dvids[d]["cluster"] for d in dvids}
        binding: dict[tuple[str, str, str], str] = {}
        if previous:
            _docs, _clusters, prev_binding, _groups = R.binding_of(store, previous)
            binding.update({k: v for k, v in prev_binding.items() if k[0] in PER_DOCUMENT_TABLES and k[2] in dvids})
        binding.update({k: v for k, v in intake.binding.items() if k[2] in dvids})
        missing = [d for d in dvids if ("documents", "document", d) not in binding]
        if missing:
            raise ValueError(f"{len(missing)} member(s) without parts, e.g. {missing[0]}: the work directory and the store disagree")
        # text reuse among the members
        t0 = time.perf_counter()
        rel = P.relation_rows(reuse.relations(dvids), set(dvids))
        for subject, rows in rel.items():
            intake.add_table("relations", subject, {"reuse": rows}, cluster=cluster_of[subject])
        binding.update({k: v for k, v in intake.binding.items() if k[0] == "relations"})
        timings["relations"] = round(time.perf_counter() - t0, 3)
        # corpus-state tables
        t0 = time.perf_counter()
        lines = []
        with open(ledger, encoding="utf-8") as handle:
            for i, line in enumerate(handle, 1):
                if line.strip():
                    lines.append((i, json.loads(line)))
        run_of = {r["fetch_id"]: r.get("run_id") or "unknown" for _i, r in lines}
        # CPD-0068: a ledger row processed from a *local* unit whose regular unit is not admitted yet (raw data not preserved) is not a
        # decision of the dataset; it is named in the exclusions as PRESERVATION_PENDING_LOCAL (export_candidates) and joins once preserved
        regular = (SP.unit_admissions(workspace, check=False, local=False)["regular_runs"]
                   if any((r.get("delivery") or {}).get("raw_basis") == SP.LOCAL_VERIFIED for _i, r in lines) else set())
        decided = [(i, r) for i, r in lines if SP.row_raw_basis(r, regular) == SP.RAW_PRESERVED]
        for run, rows in P.decision_groups(decided).items():
            intake.add_group("decisions", run, {"decision": rows})
        refused = {k: v for k, v in left_ids.items()}
        memo_refused = memo.get("refused", {})                    # fetch id -> reason; refused once, never read again
        memo_details = memo.get("refused_details", {})
        for reason in ("not_in_bundle_unit_kind", VIOLATION):
            for f in left_ids.get(reason, []):
                memo_refused[f] = reason
        memo_details.update(violations)
        for reason in ("not_in_bundle_unit_kind", VIOLATION):
            ids = sorted(f for f, r in memo_refused.items() if r == reason)
            if ids:
                refused[reason] = ids
        all_superseded = {**memo.get("superseded", {}), **{k: list(v) for k, v in superseded.items()}}
        for f in list(all_superseded):
            if f in members.values():
                del all_superseded[f]
        for run, rows in P.exclusion_groups(refused, run_of, {k: tuple(v) for k, v in all_superseded.items()},
                                            refused=memo_details).items():
            intake.add_group("exclusions", run, {"exclusion": rows})
        for outlet in sorted({dvids[d]["outlet"] for d in dvids}):
            row = analysis_export.outlet_row(reg.resolve(outlet))
            intake.add_group("outlets", outlet, {"outlet": [{k: v for k, v in row.items() if k != "outlet_id"}]})
        binding.update({k: v for k, v in intake.binding.items() if k[0] in ("decisions", "exclusions", "outlets")})
        timings["corpus_tables"] = round(time.perf_counter() - t0, 3)
        t0 = time.perf_counter()
        receipt = intake.close(provenance={"ledger": str(ledger.name), "ledger_lines": len(lines), "previous": previous})
        timings["segments_close"] = round(time.perf_counter() - t0, 3)
        t0 = time.perf_counter()
        frozen = R.freeze(store, spec, state_id=state_id, kind="working_state", documents=order, cluster_of=cluster_of, binding=binding,
                          groups=intake.groups, previous=previous,
                          provenance={"source": "coprepan native layer objects", "ledger_file": ledger.name,
                                      "ledger_lines": len(lines), "ledger_sha256": _sha(ledger), "intake": receipt["intake"],
                                      "left_out": left, "superseded": len(all_superseded)},
                          readings={"holds": "config of the repository at the build commit (source_monitor.holds)"})
        timings["freeze"] = round(time.perf_counter() - t0, 3)
    memo.update({"fetches": fetches, "members": members, "states": memo["states"] + [state_id], "refused": memo_refused,
                 "refused_details": memo_details,
                 "superseded": all_superseded})
    _save(workdir, memo, reuse)
    return {"state": state_id, "documents": len(order), "new_documents_read": n, "receipt": receipt, "timings": timings,
            "seconds": round(time.perf_counter() - started, 3), "left_out": left, "superseded": len(all_superseded),
            "relations": sum(len(v) for v in rel.values()), "relation_subjects": len(rel), "manifest_sha256": frozen["manifest_sha256"],
            "built_utc": utc_now()}


def _sha(path: Path) -> str:
    from .identity import sha256_file

    return sha256_file(path)


__all__ = ["build_state", "PER_DOCUMENT_TABLES"]
