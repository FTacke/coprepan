"""``content-quality/6`` against ``/5`` on the development population (CPD-0054). Offline; counts only, no page text.

    python scripts/study_core_candidate_6.py --runtime <workspace> --out <summary.json>

Only the outlets of the verified hosts are extracted: by construction ``/6`` decides every other page as ``/5`` does. The
holdout runs and the protected reserve are never opened. This describes what the candidate changes; it measures no accuracy.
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

from coprepan import content_quality as Q, content_quality_6 as Q6, core_pipeline, extraction as E  # noqa: E402
from scientific_pipeline import development_ids, extract, pages  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    outlets = {entry["outlet_id"] for entry in Q6.VERIFIED_DECLARATIONS.values()}
    pages_in = []
    for record, path, entry in pages(core_pipeline.Workspace(arguments.runtime), development_ids()):
        if record["fetch_kind"] != "item" or record["outcome"] != "FETCHED" or record["outlet_id"] not in outlets:
            continue
        rec, _, html = extract(path, entry)
        extracted = rec["outcome"] == E.OUTCOME_EXTRACTED
        pages_in.append({"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "url": record["request"]["requested_url"],
                         "fetched_at": record["fetch_started_at"], "extracted": extracted,
                         "features": Q.features(rec, http_status=record["response"]["status"], html=html) if extracted else None,
                         "access": Q.access_features(html, rec) if extracted and html is not None else None})
    five = Q.assess_corpus(pages_in, ruleset=Q.RULESET_5)
    six = Q6.assess_corpus(pages_in)
    result = {"schema": "coprepan-core-candidate-6-study/v1", "population": "development_population_2026-11-16",
              "verified_declarations": Q6.VERIFIED_DECLARATIONS, "outlets": {}}
    for outlet in sorted(outlets):
        own = [p["fetch_id"] for p in pages_in if p["outlet_id"] == outlet]
        result["outlets"][outlet] = {
            "pages": len(own), "content-quality/5": dict(Counter(five[i]["decision"] for i in own)),
            "content-quality/6": dict(Counter(six[i]["decision"] for i in own)),
            "transitions": dict(Counter(f"{five[i]['decision']}->{six[i]['decision']}" for i in own)),
        }
    arguments.out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result["outlets"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
