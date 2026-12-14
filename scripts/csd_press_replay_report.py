"""Qualification items 5-8 and section 10 of the CSD phase II brief: summarise an incremental replay chain built with
``csd_press.py build --staging --previous`` (one state per ledger cut).

Per state: the intake's receipt (time, parts new/reused, rows, bytes, segments), the freeze time, relations, superseded
versions, and a verification in chain order (the first one full, the rest incremental, so the cost of an incremental
verification is measured). Then the store's size, and the final state compared with a reference state built in one intake
(membership, part ids per table and layer, manifest digests). Reads only; the verifications write fixity evidence. Usage:

    csd_press_replay_report.py --replay <dir with replay-<cut>.json> --store <replay store> \
        [--reference-store <store> --reference-state <state>] > report.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

from coprepan.csd import release as R, verify
from coprepan.csd.store import Store


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", type=Path, required=True)
    ap.add_argument("--store", type=Path, required=True)
    ap.add_argument("--reference-store", type=Path)
    ap.add_argument("--reference-state")
    a = ap.parse_args()
    results = sorted((json.loads(p.read_text(encoding="utf-8")) for p in a.replay.glob("replay-*.json") if p.stat().st_size),
                     key=lambda r: r["receipt"]["provenance"]["ledger_lines"])
    store = Store(a.store)
    out: dict = {"states": []}
    for r in results:
        rc = r["receipt"]
        t0 = time.perf_counter()
        v = verify.verify_state(store, r["state"])
        man = R.manifest(store, r["state"])
        out["states"].append({
            "state": r["state"], "ledger_lines": rc["provenance"]["ledger_lines"], "previous": rc["provenance"]["previous"],
            "members": r["documents"] if rc["provenance"]["previous"] is None else man["documents"],
            "new_documents_read": r.get("new_documents_read"), "intake_documents": rc["documents"],
            "parts_new": rc["parts_new"], "parts_reused": rc["parts_reused"], "rows_new": rc["rows_new"],
            "bytes_written": rc["bytes_written"], "segments_written": rc["segments_written"],
            "seconds_total": r["seconds"], "seconds_intake": rc["seconds"], "timings": r["timings"],
            "relations": r["relations"], "relation_subjects": r["relation_subjects"], "superseded": r["superseded"],
            "left_out": r["left_out"], "bound_parts": man["statistics"]["parts"], "bound_segments": man["statistics"]["segments"],
            "segments_partial": man["statistics"]["segments_partial"], "manifest_sha256": r["manifest_sha256"],
            "verify": {"outcome": v["outcome"], "seconds": round(time.perf_counter() - t0, 1),
                       "fixity_checked": v["fixity"]["checked"], "fixity_reused": v["fixity"]["reused"],
                       "content_checked": v["content"]["checked"], "content_reused": v["content"]["reused"],
                       "bytes_read": v["fixity"]["bytes_read"] + v["content"]["bytes_read"]}})
    out["store_sizes"] = store.sizes()
    if a.reference_store and a.reference_state and results:
        final = results[-1]["state"]
        ref = Store(a.reference_store)
        mf, mr = R.manifest(store, final), R.manifest(ref, a.reference_state)
        bf, br = R.binding_of(store, final), R.binding_of(ref, a.reference_state)
        layers_f = Counter((k[0], k[1]) for k in bf[2])
        same = Counter((k[0], k[1]) for k, v in bf[2].items() if br[2].get(k) == v)
        out["final_vs_reference"] = {
            "final": final, "reference": a.reference_state,
            "membership_equal": mf["membership_sha256"] == mr["membership_sha256"],
            "member_set_equal": set(bf[0]) == set(br[0]), "member_order_equal": bf[0] == br[0],
            "members": [len(bf[0]), len(br[0])], "types_equal": mf["types_sha256"] == mr["types_sha256"],
            "spec_equal": mf["corpus_spec"] == mr["corpus_spec"],
            "bound_parts": [len(bf[2]), len(br[2])],
            "part_ids_equal_by_table_layer": {f"{t}/{l}": [same[(t, l)], n] for (t, l), n in sorted(layers_f.items())},
            "rows": [mf["statistics"]["rows"], mr["statistics"]["rows"]]}
    json.dump(out, sys.stdout, indent=1, default=str)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
