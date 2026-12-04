"""CORE repair study (CPD-0050): ``content-quality/4`` and ``/5`` on every page of the development population, offline.

    python scripts/study_core_repair.py run --runtime <workspace> --out <rows.jsonl> [--summary <summary.json>]
    python scripts/study_core_repair.py summary --rows <rows.jsonl> --out <summary.json>

Reads only the development population (``docs/intake/validation/development_population_2026-11-16.json``); the holdout runs and
the protected reserve are never opened. Per page: identifiers, the URL, the two decisions with their reasons, the access features
(``access-features/1``) and the BODY measures they rest on -- no text of a page.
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

from coprepan import content_quality as Q, core_pipeline, extraction as E  # noqa: E402
from scientific_pipeline import development_ids, extract, pages  # noqa: E402


def cmd_run(arguments) -> int:
    workspace = core_pipeline.Workspace(arguments.runtime)
    wanted = development_ids()
    pages_in, rows = [], []
    for record, path, entry in pages(workspace, wanted):
        if record["fetch_kind"] != "item" or record["outcome"] != "FETCHED":
            continue
        extraction_record, _, html = extract(path, entry)
        extracted = extraction_record["outcome"] == E.OUTCOME_EXTRACTED
        f = Q.features(extraction_record, http_status=record["response"]["status"], html=html) if extracted else None
        access = Q.access_features(html, extraction_record) if (extracted and html is not None) else None
        pages_in.append({"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "url": record["request"]["requested_url"],
                         "fetched_at": record["fetch_started_at"], "features": f, "extracted": extracted, "access": access})
    d4 = Q.assess_corpus(pages_in, ruleset=Q.RULESET_4)
    d5 = Q.assess_corpus(pages_in, ruleset=Q.RULESET_5)
    with open(arguments.out, "w", encoding="utf-8", newline="\n") as out:
        for page in pages_in:
            f = page["features"] or {}
            row = {"fetch_id": page["fetch_id"], "outlet_id": page["outlet_id"], "url": page["url"],
                   "core_4": d4[page["fetch_id"]]["decision"], "reasons_4": d4[page["fetch_id"]]["reasons"],
                   "core_5": d5[page["fetch_id"]]["decision"], "reasons_5": d5[page["fetch_id"]]["reasons"],
                   "unsure_5": d5[page["fetch_id"]].get("unsure", []), "access": page["access"],
                   "words": f.get("words"), "body_characters": f.get("body_characters"),
                   "stated_body_text_characters": f.get("stated_body_text_characters")}
            rows.append(row)
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    summary = summarize(rows)
    if arguments.summary:
        Path(arguments.summary).write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: summary[k] for k in ("pages", "core_4", "core_5", "transitions")}, indent=1))
    return 0


def summarize(rows: list[dict]) -> dict:
    transitions = Counter(f"{r['core_4']}->{r['core_5']}" for r in rows)
    changed = [r for r in rows if r["core_4"] != r["core_5"]]
    by_reason = Counter()
    for r in changed:
        for reason in [x for x in r["reasons_5"] if x not in r["reasons_4"]] + r["unsure_5"]:
            by_reason[reason] += 1
    by_outlet = defaultdict(Counter)
    for r in changed:
        by_outlet[r["outlet_id"]][f"{r['core_4']}->{r['core_5']}"] += 1
    declared = Counter(str((r["access"] or {}).get("declared_not_free")) for r in rows)
    prompt = sum(1 for r in rows if (r["access"] or {}).get("paywall_prompt_hits"))
    return {"schema": "coprepan-core-repair-study/v1", "population": "development_population_2026-11-16 (4,759 pages)",
            "pages": len(rows), "core_4": dict(Counter(r["core_4"] for r in rows)), "core_5": dict(Counter(r["core_5"] for r in rows)),
            "transitions": dict(transitions), "new_reasons_of_changed_pages": dict(by_reason),
            "declared_not_free": dict(declared), "pages_with_paywall_prompt": prompt,
            "changed_by_outlet": {k: dict(v) for k, v in sorted(by_outlet.items(), key=lambda kv: -sum(kv[1].values()))},
            "changed": [{k: r[k] for k in ("fetch_id", "outlet_id", "url", "core_4", "core_5", "reasons_5", "unsure_5")} for r in changed]}


def cmd_summary(arguments) -> int:
    rows = [json.loads(line) for line in open(arguments.rows, encoding="utf-8")]
    summary = summarize(rows)
    Path(arguments.out).write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: summary[k] for k in ("pages", "core_4", "core_5", "transitions", "new_reasons_of_changed_pages")}, indent=1))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    c = commands.add_parser("run")
    c.add_argument("--runtime", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    c.add_argument("--summary", type=Path, default=None)
    c = commands.add_parser("summary")
    c.add_argument("--rows", type=Path, required=True)
    c.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return {"run": cmd_run, "summary": cmd_summary}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
