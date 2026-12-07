"""``publication-date/1`` on the development population (CPD-0057). Offline; counts and date statements, no page text.

    python scripts/study_publication_date.py --runtime <workspace> --out <summary.json> [--rows <rows.jsonl>]

Each page is judged against the quarter of its own retrieval, with the feed statements recorded for its address. The holdout
runs and the protected reserve are never opened. The summary describes coverage and verdicts; it measures no accuracy.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import core_pipeline, extraction as E, pack, publication_date as P, scientific_processing as SP  # noqa: E402
from scientific_pipeline import development_ids, pages  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--rows", type=Path, default=None)
    arguments = parser.parse_args(argv)
    workspace = core_pipeline.Workspace(arguments.runtime)
    context = SP.acquisition_context(workspace)
    zones = SP.outlet_zones()
    rows = []
    for record, path, entry in pages(workspace, development_ids()):
        if record["fetch_kind"] != "item" or record["outcome"] != "FETCHED" or not 200 <= record["response"]["status"] < 300:
            continue
        stored = pack.read_fetch_record(path, entry)
        try:
            html, _ = E._decode(E.decode_content(pack.read_body(path, entry), stored["response"].get("content_encoding") or "identity"),
                                E.declared_charset_of(stored["response"]["headers"]))
        except E.ContentDecodingError:
            html = None
        found = context.of(record)
        verdict = P.decide(html=html, url=record["request"]["requested_url"], timezone_name=zones.get(record["outlet_id"]),
                           retrieved_at=record["fetch_started_at"], scope_at=found["scope_at"], feed_published=found["feed_published"])
        rows.append({"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "url": record["request"]["requested_url"],
                     **{k: verdict[k] for k in ("verdict", "reason", "date", "basis", "precision", "quarter_in_force")},
                     "deciding": verdict.get("deciding"), "feed": bool(found["feed_published"])})
    by_outlet: dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        by_outlet[row["outlet_id"]][row["verdict"]] += 1
    summary = {"schema": "coprepan-publication-date-study/v1", "rule": P.RULE, "population": "development_population_2026-11-16",
               "pages": len(rows), "verdicts": dict(Counter(r["verdict"] for r in rows)),
               "reasons": dict(Counter(r["reason"] for r in rows)),
               "basis_of_dated": dict(Counter(r["basis"] for r in rows if r["date"])),
               "deciding": dict(Counter(str(r["deciding"]) for r in rows)),
               "pages_with_a_feed_statement": sum(r["feed"] for r in rows),
               "outlets_with_no_in_quarter_page": sorted(o for o, c in by_outlet.items() if not c[P.IN_QUARTER]),
               "by_outlet": {o: dict(c) for o, c in sorted(by_outlet.items())}}
    arguments.out.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if arguments.rows:
        with open(arguments.rows, "w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({k: summary[k] for k in ("pages", "verdicts", "reasons", "basis_of_dated", "deciding")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
