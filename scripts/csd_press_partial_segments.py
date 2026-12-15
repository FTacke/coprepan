"""Section 10 of the CSD phase II brief (binding size): for a frozen state, every PARTIAL segment with its parts in the
catalogue, the parts the state binds in it, and the parts it leaves unbound. A PARTIAL segment lists every bound part in
PARTS.parquet, so a few unbound parts in a large segment make the binding large. Reads only. Usage:
    csd_press_partial_segments.py <store> <state>
"""

import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

from coprepan.csd.store import Store

store = Store(Path(sys.argv[1]))
state = sys.argv[2]
d = store.release_dir(state)
segs = pq.read_table(d / "SEGMENTS.parquet").to_pylist()
parts = pq.read_table(d / "PARTS.parquet").to_pylist()
bound = Counter(p["segment"] for p in parts)
seen = set()
rows = []
for s in segs:
    if s["mode"] != "PARTIAL" or s["segment"] in seen:
        continue
    seen.add(s["segment"])
    total = len(store.catalogue_parts(s["segment"]))
    rows.append((s["table"], s["layer"], s["segment"][:10], total, bound[s["segment"]], total - bound[s["segment"]]))
rows.sort(key=lambda r: -r[4])
print("partial segments", len(rows), "parts listed", len(parts), "unbound in them", sum(r[5] for r in rows))
for r in rows:
    print(r)
