"""Section 10 of the CSD phase II brief (binding size after compaction), on an ISOLATED COPY of a store: compact every staging
(table, layer), then freeze the given state's binding again as a new working state (parts resolve to their current
locations) and compare the two bindings: files and bytes of the release directory, segments ALL / PARTIAL, parts listed in
PARTS.parquet, freeze time, and that the part ids and the query digests are unchanged. The source store is only read
(copied). Usage:
    csd_press_compacted_binding.py --source <store> --work <empty dir> --state <state> --queries <sql> > result.json
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import sys
import time
from pathlib import Path

import pyarrow.parquet as pq

from coprepan.csd import compaction, press_qualify, release as R, spec as S
from coprepan.csd.intake import MIXED
from coprepan.csd.store import Store


def binding_size(store: Store, state: str) -> dict:
    d = store.release_dir(state)
    segs = pq.read_table(d / "SEGMENTS.parquet").to_pylist()
    modes = {}
    for s in segs:
        modes.setdefault(s["segment"], s["mode"])
    return {"files": sum(1 for p in d.iterdir() if p.is_file()), "bytes": sum(p.stat().st_size for p in d.iterdir() if p.is_file()),
            "parts_parquet_bytes": (d / "PARTS.parquet").stat().st_size, "parts_listed": pq.read_metadata(d / "PARTS.parquet").num_rows,
            "segments": len(modes), "segments_all": sum(1 for m in modes.values() if m == "ALL"),
            "segments_partial": sum(1 for m in modes.values() if m == "PARTIAL")}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--queries", type=Path, required=True)
    a = ap.parse_args()
    root = a.work / "store"
    if root.exists():
        raise SystemExit(f"{root} exists; use an empty work directory")
    shutil.copytree(a.source, root)
    for p in root.rglob("*"):
        if p.is_file():
            os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
    store = Store(root)
    res = {"state": a.state, "before": binding_size(store, a.state)}
    before_digests = press_qualify.query_digests(root, a.state, a.queries)["queries"]
    pairs = sorted({(h["table"], h["layer"]) for h in store.segments().values() if h["cluster"] == MIXED})
    t0 = time.perf_counter()
    with store.writer("qualification: compaction before a re-freeze"):
        for table, layer in pairs:
            compaction.compact(store, table, layer)
            store.refresh()
    res["compaction_seconds"] = round(time.perf_counter() - t0, 1)
    store = Store(root)
    spec = S.load(json.loads((store.release_dir(a.state) / "CORPUS_SPEC.json").read_text(encoding="utf-8")))
    man = R.manifest(store, a.state)
    documents, cluster_of, binding, groups = R.binding_of(store, a.state)
    new = f"{a.state}-after-compaction"
    t0 = time.perf_counter()
    with store.writer("qualification: re-freeze after compaction"):
        R.freeze(store, spec, state_id=new, kind="working_state", documents=documents, cluster_of=cluster_of, binding=binding,
                 groups=groups, previous=a.state, readings=man.get("readings"),
                 provenance={"scenario": "binding size after compaction (qualification copy)", "from_state": a.state})
    res["freeze_seconds"] = round(time.perf_counter() - t0, 2)
    store = Store(root)
    res["after"] = binding_size(store, new)
    res["part_ids_equal"] = R.binding_of(store, new)[2] == binding
    after_digests = press_qualify.query_digests(root, new, a.queries)["queries"]
    res["digests_equal"] = {k: v.get("digest") for k, v in after_digests.items()} == {k: v.get("digest") for k, v in before_digests.items()}
    json.dump(res, sys.stdout, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
