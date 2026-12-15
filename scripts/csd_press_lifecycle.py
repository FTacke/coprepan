"""Qualification scenarios of a store's life after intake (Phase II items 11-13), on an ISOLATED COPY of a store.

1. compaction of every staging (table, layer), then every earlier state must still resolve and give the same query
   digests (historically correct resolution through the newest available location);
2. retirement of the compacted inputs under a recorded (qualification) decision; the same digests again; retiring an
   object whose parts have no other location is refused;
3. withdrawal of three documents (qualification decision; no legal basis exists, the copy is thrown away afterwards):
   a normal reading fails closed, a reduced reading exposes ``csd_withdrawn``, verification says WITHDRAWN_PARTS, an intake
   and a freeze refuse the documents; relation rows of OTHER documents that name a withdrawn one are counted.

The source store is only read (copied). Usage:
    csd_press_lifecycle.py --source <store> --work <dir> --queries <sql> --states s1 s2 ... > result.json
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

from coprepan.csd import compaction, press_qualify, release as R, spec as S, verify, views, withdrawal
from coprepan.csd.intake import MIXED, Intake, IntakeRefused
from coprepan.csd.store import Store, StoreError

DECISION = "QUALIFICATION-PHASE-II-ISOLATED-COPY (no institutional decision; the copy is discarded)"


def digests(root: Path, states: list[str], queries: Path, **kw) -> dict[str, dict[str, str]]:
    out = {}
    for s in states:
        q = press_qualify.query_digests(root, s, queries, **kw)["queries"]
        out[s] = {k: v.get("digest", "ERROR " + v.get("error", "")) for k, v in q.items()}
    return out


def verify_all(root: Path, states: list[str]) -> dict[str, str]:
    return {s: verify.verify_state(Store(root), s)["outcome"] for s in states}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--queries", type=Path, required=True)
    ap.add_argument("--states", nargs="+", required=True)
    a = ap.parse_args()
    root = a.work / "store"
    if root.exists():
        raise SystemExit(f"{root} exists; use an empty work directory")
    t0 = time.perf_counter()
    shutil.copytree(a.source, root)
    for p in root.rglob("*"):
        if p.is_file():
            os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
    (root / "COPY_ID").write_text("copy-lifecycle-qualification\n", encoding="utf-8")
    res: dict = {"source": a.source.name, "states": a.states, "copy_seconds": round(time.perf_counter() - t0, 1),
                 "sizes_before": Store(root).sizes()}
    base = digests(root, a.states, a.queries)
    res["digests_before"] = base
    res["verify_before"] = verify_all(root, a.states)

    # 1. compaction
    store = Store(root)
    pairs = sorted({(h["table"], h["layer"]) for h in store.segments().values() if h["cluster"] == MIXED})
    comp, retirable = [], []
    t0 = time.perf_counter()
    with store.writer("lifecycle qualification: compaction"):
        for table, layer in pairs:
            r = compaction.compact(store, table, layer)
            comp.append({k: r[k] for k in ("table", "layer", "inputs", "segments_written", "bytes_written", "bytes_read", "seconds")})
            retirable += r["retirement_candidates"]
            store.refresh()
    res["compaction"] = {"pairs": comp, "seconds": round(time.perf_counter() - t0, 3),
                         "segments_written": sum(c["segments_written"] for c in comp), "inputs": sum(c["inputs"] for c in comp)}
    after = digests(root, a.states, a.queries)
    res["compaction"]["digests_equal"] = after == base
    res["compaction"]["verify"] = verify_all(root, a.states)

    # 2. retirement
    store = Store(root)
    t0 = time.perf_counter()
    with store.writer("lifecycle qualification: retirement"):
        store.retire(retirable, decision=DECISION, actor="qualification")
    res["retirement"] = {"retired": len(retirable), "seconds": round(time.perf_counter() - t0, 3)}
    store = Store(root)
    after = digests(root, a.states, a.queries)
    res["retirement"]["digests_equal"] = after == base
    res["retirement"]["verify"] = verify_all(root, a.states)
    written = [s for s, h in store.segments().items() if h.get("compacted_from") and store.available(s)]
    try:
        with store.writer("lifecycle qualification: refused retirement"):
            store.retire(written[:1], decision=DECISION, actor="qualification")
        res["retirement"]["sole_copy_refused"] = False
    except StoreError as e:
        res["retirement"]["sole_copy_refused"] = True
        res["retirement"]["sole_copy_message"] = str(e)[:200]
    res["sizes_after_retirement"] = Store(root).sizes()

    # 3. withdrawal
    last = a.states[-1]
    con = views.connect(root, last, allow_working_state=True, verification="unverified")
    picks = [r[0] for r in con.execute(
        "SELECT min(document_id) FROM csd_documents GROUP BY cluster ORDER BY count(*) DESC LIMIT 3").fetchall()]
    con.close()
    store = Store(root)
    t0 = time.perf_counter()
    with store.writer("lifecycle qualification: withdrawal"):
        w = withdrawal.withdraw(store, picks, decision=DECISION, basis="none (qualification scenario on a discarded copy)",
                                actor="qualification")
    wd = {"documents": picks, "seconds": round(time.perf_counter() - t0, 3),
          "result": {"segments_affected": w["segments_affected"], "replacements": len(w["replacements"]),
                     "quarantined": len(w["quarantined"]), "bytes_read": w["bytes_read"]}}
    try:
        views.connect(root, last, allow_working_state=True, verification="unverified")
        wd["normal_reading_refused"] = False
    except views.WithdrawnParts as e:
        wd["normal_reading_refused"] = True
        wd["normal_reading_message"] = str(e)[:200]
    con = views.connect(root, last, reduced_reading=True, allow_working_state=True, verification="unverified")
    wd["csd_withdrawn_rows"] = con.execute("SELECT count(*) FROM csd_withdrawn").fetchone()[0]
    wd["csd_withdrawn_documents"] = con.execute("SELECT count(DISTINCT document_id) FROM csd_withdrawn").fetchone()[0]
    try:
        quoted = ", ".join("'" + d.replace("'", "''") + "'" for d in picks)
        wd["tokens_of_withdrawn_in_reduced_reading"] = con.execute(
            f"SELECT count(*) FROM tokens WHERE document_id IN ({quoted})").fetchone()[0]
        wd["relation_rows_of_others_naming_withdrawn"] = con.execute(
            f"SELECT count(*) FROM relations WHERE target_document_id IN ({quoted})").fetchone()[0]
    except Exception as e:  # noqa: BLE001 -- recorded
        wd["reduced_reading_query_error"] = str(e)[:200]
    con.close()
    wd["verify"] = verify.verify_state(Store(root), last)["outcome"]
    store = Store(root)
    spec = S.load(json.loads((store.release_dir(last) / "CORPUS_SPEC.json").read_text(encoding="utf-8")))
    try:
        Intake(store, spec, intake_id="lifecycle-refusal").add_document(picks[0], {})
        wd["intake_refused"] = False
    except IntakeRefused as e:
        wd["intake_refused"] = True
        wd["intake_message"] = str(e)[:160]
    docs, cluster_of, binding, groups = R.binding_of(store, last)
    try:
        R.freeze(store, spec, state_id="lifecycle-refused", kind="working_state", documents=docs, cluster_of=cluster_of,
                 binding=binding, groups=groups)
        wd["freeze_refused"] = False
    except Exception as e:  # noqa: BLE001
        wd["freeze_refused"] = True
        wd["freeze_message"] = f"{type(e).__name__}: {str(e)[:160]}"
    res["withdrawal"] = wd
    res["sizes_after_withdrawal"] = Store(root).sizes()
    json.dump(res, sys.stdout, indent=1, ensure_ascii=False)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
