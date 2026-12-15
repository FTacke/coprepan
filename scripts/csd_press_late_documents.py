"""Qualification item 6 (late documents) on an incremental replay chain: per state, the members it adds and how many of them
fall into a cluster (country + month) the previous state already held -- documents that arrive after their cluster was
written -- and how many are ``undated``. Also: members dropped or replaced between states (corrections as new versions).
Reads only. Usage:
    csd_press_late_documents.py --store <replay store> --states s1 s2 ... > result.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from coprepan.csd import release as R
from coprepan.csd.store import Store


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", type=Path, required=True)
    ap.add_argument("--states", nargs="+", required=True)
    a = ap.parse_args()
    store = Store(a.store)
    out = []
    prev_docs: set[str] = set()
    prev_clusters: set[str] = set()
    for state in a.states:
        docs, cluster_of, _binding, _groups = R.binding_of(store, state)
        now = set(docs)
        added = [d for d in docs if d not in prev_docs]
        late = [d for d in added if cluster_of[d] in prev_clusters]
        months = Counter(cluster_of[d].split("|")[-1] for d in late)
        out.append({"state": state, "members": len(docs), "added": len(added), "dropped": len(prev_docs - now),
                    "added_into_existing_cluster": len(late),
                    "added_undated": sum(1 for d in added if cluster_of[d].endswith("|undated")),
                    "new_clusters": len({cluster_of[d] for d in added} - prev_clusters),
                    "late_by_month_top": months.most_common(5)})
        prev_docs, prev_clusters = now, set(cluster_of.values())
    json.dump({"states": out}, sys.stdout, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
