"""Item 4: what a CSD state keeps beyond the analysis export (columns, tables, rows). Read-only."""
import json
import sys
from pathlib import Path

from coprepan.csd import views

store, state, bundle = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
con = views.connect(store, state, allow_working_state=True, verification="unverified")
out = {"state": state, "bundle_release": json.loads((bundle / "release.json").read_text(encoding="utf-8")).get("release_id"),
       "tables": {}}
state_tables = [r[0] for r in con.execute(
    "select table_name from information_schema.tables where table_schema='main' and table_type='VIEW' order by 1").fetchall()]
for t in state_tables:
    if t.startswith("csd_") or t.startswith("_"):
        continue
    cols = [r[0] for r in con.execute(f"select column_name from information_schema.columns where table_name='{t}' order by ordinal_position").fetchall()]
    rows = con.execute(f'select count(*) from "{t}"').fetchone()[0]
    f = bundle / f"{t}.jsonl"
    bcols, brows = None, None
    if f.exists():
        with f.open(encoding="utf-8") as fh:
            first = fh.readline()
        bcols = sorted(json.loads(first).keys()) if first.strip() else []
        brows = 0 if not first.strip() else None
    entry = {"state_rows": rows, "state_columns": len(cols)}
    if bcols is None:
        entry["in_bundle"] = False
    else:
        entry.update({"in_bundle": True, "bundle_columns": len(bcols),
                      "columns_only_in_state": sorted(set(cols) - set(bcols)),
                      "columns_only_in_bundle": sorted(set(bcols) - set(cols))})
        if brows == 0:
            entry["bundle_rows"] = 0
    out["tables"][t] = entry
json.dump(out, sys.stdout, indent=1)
print()
