"""Source profiles and drift on stored pages (CPD-0045). Offline; numbers, outlets and sections only.

Usage:
  python scripts/source_monitor.py run (--runtime <ws> | --page-cache <cache>) --split <YYYY-MM-DD> --out <monitor.json>

Every page is processed with the preferred candidates (``article_html/0.4.2``, ``content-features/2`` / ``content-quality/4``
page by page, ``body-quality/2``, ``text-types/1``); windows are ``before`` and ``after`` the split date of the fetch. Profiles per
outlet and per outlet section; drift between the two windows where both have enough pages.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import body_quality as BQ, content_quality as Q, extraction as E, extraction_body as B, source_monitor as M, text_types as T  # noqa: E402
import study_phase3_metadata as S3  # noqa: E402
import study_body_quality as SB  # noqa: E402


def run(arguments) -> int:
    rows = []
    for page, body in S3.stored_pages(arguments):
        x = B.PREFERRED.run(body, body_sha256=page["body_sha256"], **page["args"])
        if x.outcome != E.OUTCOME_EXTRACTED:
            continue
        html = SB._decoded(page, body)
        f = Q.features(x.record, http_status=page["status"], html=html)
        core = Q.assess(f, url=page["url"], ruleset=Q.RULESET_4)["decision"]
        bq = BQ.assess(x.record, html=html, version=BQ.VERSION_2)["state"]
        m = M.page_metrics(x.record, T.units(x.record), f, core, bq)
        rows.append({**m, "outlet_id": page["outlet_id"], "section": M.section_of(page["url"]), "fetched_at": page["fetched_at"] or ""})
    window = lambda r: "before" if r["fetched_at"] < arguments.split else "after"  # noqa: E731
    profiles = M.profiles(rows, window)
    drifts = {key: M.drift(w["before"], w["after"]) for key, w in profiles.items() if "before" in w and "after" in w}
    states = Counter(d["state"] for d in drifts.values())
    metrics = Counter(a["metric"] for d in drifts.values() for a in d["anomalies"])
    out = {"schema": "coprepan-source-monitor-run/v1", "decision": "CPD-0045", "split": arguments.split,
           "versions": {"profile": M.PROFILE_VERSION, "drift": M.DRIFT_VERSION, "extractor": B.PREFERRED.stage_version,
                        "quality": Q.RULESET_4, "body_quality": BQ.VERSION_2, "text_types": T.VERSION},
           "pages": len(rows), "sources_profiled": len(profiles), "sources_compared": len(drifts), "states": dict(states),
           "anomalies_by_metric": dict(metrics.most_common()),
           "text_type_presence": {t: round(sum(1 for r in rows if r[t]) / len(rows), 4) for t in ("title", "subtitle", "subheading", "caption")},
           "drift": {k: v for k, v in sorted(drifts.items()) if v["state"] == "ANOMALY"}, "profiles": profiles}
    arguments.out.write_bytes((json.dumps(out, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(json.dumps({k: out[k] for k in ("pages", "sources_profiled", "sources_compared", "states", "anomalies_by_metric", "text_type_presence")}))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--runtime", type=Path)
    src.add_argument("--page-cache", type=Path)
    p.add_argument("--split", required=True)
    p.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return {"run": run}[arguments.command](arguments)


if __name__ == "__main__":
    sys.exit(main())
