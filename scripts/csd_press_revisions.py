"""Qualification items 9 and 10 on a frozen state: one stand-off layer revised for a subset of members, then one layer revised
corpus-wide (qualification scenarios: the rows are read back unchanged under a new layer version; no instrument runs).
After each, the new working state is verified incrementally and its query digests are compared with the source state's
(the rows must read the same). Writes working states into the given store. Usage:
    csd_press_revisions.py --store <store> --state <state> --queries <sql> > result.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from coprepan.csd import press_qualify, release as R, verify
from coprepan.csd.store import Store


def run_verify(store_root: Path, state: str) -> dict:
    t0 = time.perf_counter()
    r = verify.verify_state(Store(store_root), state)
    return {"outcome": r["outcome"], "seconds": round(time.perf_counter() - t0, 1),
            "fixity_checked": r["fixity"]["checked"], "fixity_reused": r["fixity"]["reused"],
            "content_checked": r["content"]["checked"], "content_reused": r["content"]["reused"],
            "bytes_read": r["fixity"]["bytes_read"] + r["content"]["bytes_read"]}


def digests(store_root: Path, state: str, queries: Path) -> dict[str, str]:
    q = press_qualify.query_digests(store_root, state, queries)["queries"]
    return {k: v.get("digest", "ERROR") for k, v in q.items()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", type=Path, required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--queries", type=Path, required=True)
    ap.add_argument("--subset", type=int, default=100)
    a = ap.parse_args()
    base = digests(a.store, a.state, a.queries)
    docs = R.binding_of(Store(a.store), a.state)[0]
    out = {"source_state": a.state, "members": len(docs)}
    single = press_qualify.revise_layer(a.store, a.state, f"{a.state}-core-subset", table="documents", layer="core",
                                        new_version="content-quality/5+qualification-revision", documents=docs[:: max(1, len(docs) // a.subset)][: a.subset])
    single["verify"] = run_verify(a.store, single["state"])
    single["digests_equal_to_source"] = digests(a.store, single["state"], a.queries) == base
    out["single_layer_subset"] = single
    wide = press_qualify.revise_layer(a.store, single["state"], f"{a.state}-ner-all", table="tokens", layer="ner",
                                      new_version="coprepan-nlp/1:ner+qualification-revision")
    wide["verify"] = run_verify(a.store, wide["state"])
    wide["digests_equal_to_source"] = digests(a.store, wide["state"], a.queries) == base
    out["corpus_wide_layer"] = wide
    json.dump(out, sys.stdout, indent=1, default=str)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
