"""Descriptive breakdowns of a scored holdout qualification (CPD-0046): per text type, per outlet, per page type, paired case
differences between candidate and baseline. Reads the score result (``gold_review score``), the package's sealed design and the
agent annotations' page types; writes counts and estimates only -- no publisher text. The primary result is the score result
itself; this adds no criterion and changes no estimate.

Usage:
  python scripts/study_holdout_qualification.py --result <qualification_result.json> --package <package dir> --out <json>
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import survey_stats as SS  # noqa: E402

TYPES = ("title", "subtitle", "subheading", "caption")
SYSTEMS = ("candidate", "baseline", "predecessor")


def _weights(design: dict, rows: list[dict]) -> dict[str, dict[str, float]]:
    """Realised weights from the cases scored: n_h counted among them, N_h from the frame."""
    frame = {c["case_id"]: c["frame_size"] for c in design["cases"]}
    n_h = collections.Counter(r["outlet_id"] for r in rows)
    return {r["case_id"]: {"outlets": 1.0 / n_h[r["outlet_id"]], "documents": frame[r["case_id"]] / n_h[r["outlet_id"]]} for r in rows}


def _ratio(rows, w, est, y, x):
    keep = [r for r in rows if x(r) > 0]
    if not keep:
        return None
    out = SS.ratio([y(r) for r in keep], [x(r) for r in keep], weights=[w[r["case_id"]][est] for r in keep],
                   strata=[r["outlet_id"] for r in keep], clusters=[r["case_id"] for r in keep])
    return {k: out[k] for k in ("estimate", "se", "interval", "n") if k in out}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--result", type=Path, required=True)
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args(argv)
    result = json.loads(a.result.read_text(encoding="utf-8"))
    design = json.loads((a.package / "sealed" / "design.json").read_text(encoding="utf-8"))
    rows = result["per_case"]
    w = _weights(design, rows)
    ann = a.package / "agent" / "annotations"
    page_types = {}
    for r in rows:
        t = set()
        for role in "AB":
            f = ann / f"{r['case_id']}_{role}.json"
            if f.exists():
                t |= set(json.loads(f.read_text(encoding="utf-8")).get("page_types") or [])
        page_types[r["case_id"]] = sorted(t)
    out = {"schema": "coprepan-holdout-qualification-breakdown/v1", "decision": "CPD-0046", "result_sha256": result.get("predictions_sha256"),
           "note": "descriptive; the primary estimates are those of the score result. Recall = included / reference words of the type; "
                   "precision = included / (included + words of other labels the machine put into the type)", "text_types": {}}
    for est in ("outlets", "documents"):
        for t in TYPES:
            for s in SYSTEMS:
                g = lambda r: r[s]["types"][t]  # noqa: E731
                out["text_types"].setdefault(est, {}).setdefault(t, {})[s] = {
                    "recall": _ratio(rows, w, est, lambda r: g(r)["included_body_words"], lambda r: g(r)["gold_body_words"]),
                    "precision": _ratio(rows, w, est, lambda r: g(r)["included_body_words"],
                                        lambda r: g(r)["included_body_words"] + g(r)["contamination_words"]),
                    "cases_with_reference_words": sum(1 for r in rows if g(r)["gold_body_words"] > 0)}
        for s in SYSTEMS:
            out.setdefault("body_mixing_share", {}).setdefault(est, {})[s] = _ratio(
                rows, w, est, lambda r: r[s]["mixing_words"], lambda r: r[s]["included_body_words"] + r[s]["contamination_words"])
            out.setdefault("body_foreign_share", {}).setdefault(est, {})[s] = _ratio(
                rows, w, est, lambda r: r[s]["foreign_words"], lambda r: r[s]["included_body_words"] + r[s]["contamination_words"])
    # per outlet (descriptive; two cases each)
    by_outlet = collections.defaultdict(list)
    for r in rows:
        by_outlet[r["outlet_id"]].append(r)
    outlets = {}
    for o, rs in sorted(by_outlet.items()):
        row = {"cases": len(rs)}
        for s in SYSTEMS:
            gw = sum(r[s]["gold_body_words"] for r in rs)
            inc = sum(r[s]["included_body_words"] for r in rs)
            con = sum(r[s]["contamination_words"] for r in rs)
            row[s] = {"recall": round(inc / gw, 4) if gw else None, "precision": round(inc / (inc + con), 4) if inc + con else None,
                      "missed_words": gw - inc, "contamination_words": con,
                      "core_false_accepts": sum(1 for r in rs if r["gold"]["core"] == "no" and r[s]["core"] == "ACCEPT"),
                      "core_false_rejects": sum(1 for r in rs if r["gold"]["core"] == "yes" and r[s]["core"] == "REJECT")}
        row["soft_warning_both_cases_fail"] = all(
            (r["candidate"]["gold_body_words"] and r["candidate"]["included_body_words"] / r["candidate"]["gold_body_words"] < 0.9)
            or r["candidate"]["contamination_words"] > 0.1 * max(1, r["candidate"]["included_body_words"]) for r in rs)
        outlets[o] = row
    out["outlets"] = outlets
    out["soft_warnings"] = sorted(o for o, v in outlets.items() if v["soft_warning_both_cases_fail"])
    # per page type (either annotator's page types)
    by_type = collections.defaultdict(list)
    for r in rows:
        for t in page_types[r["case_id"]] or ["(none)"]:
            by_type[t].append(r)
    out["page_types"] = {}
    for t, rs in sorted(by_type.items()):
        row = {"cases": len(rs)}
        for s in SYSTEMS:
            gw = sum(r[s]["gold_body_words"] for r in rs)
            inc = sum(r[s]["included_body_words"] for r in rs)
            con = sum(r[s]["contamination_words"] for r in rs)
            row[s] = {"recall": round(inc / gw, 4) if gw else None, "precision": round(inc / (inc + con), 4) if inc + con else None}
        out["page_types"][t] = row
    # paired case differences candidate vs baseline (BODY)
    better = worse = same = 0
    deltas = []
    for r in rows:
        c, b = r["candidate"], r["baseline"]
        dc = (c["included_body_words"] - c["contamination_words"]) - (b["included_body_words"] - b["contamination_words"])
        deltas.append({"case_id": r["case_id"], "outlet_id": r["outlet_id"], "recall_gain_words": c["included_body_words"] - b["included_body_words"],
                       "contamination_change_words": c["contamination_words"] - b["contamination_words"]})
        if dc > 0:
            better += 1
        elif dc < 0:
            worse += 1
        else:
            same += 1
    out["paired_cases"] = {"rule": "net words = included reference BODY words minus contamination words; candidate against baseline",
                           "better": better, "worse": worse, "same": same,
                           "worse_cases": [d for d in deltas if d["recall_gain_words"] - d["contamination_change_words"] < 0]}
    a.out.write_bytes((json.dumps(out, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(json.dumps({"soft_warnings": out["soft_warnings"], "paired": {k: out["paired_cases"][k] for k in ("better", "worse", "same")}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
