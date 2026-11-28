"""The agent-reference trial against human gold (CPD-0045): the agents' reference of a DIAGNOSTIC package of BODY-control cases
compared with the operator's frozen verdicts of that control (development material; a diagnosis of the procedure, never an
independent validation). Results hold numbers and case ids only.

Usage:
  python scripts/study_agent_reference.py --package <diagnostic package> --reference <agent reference.json>
                                          (--page-cache <cache> | --runtime <ws>) --out <result.json>

Per case: the control sheet's blocks (the union of the 0.3.0 and 0.4.0 BODY, as the operator saw them, numbered) are located
word by word in the text view; a block is *article* in the agent reference when most of its words carry ``body`` or
``subheading``, *not article* otherwise, *unsure* when most are unsure. The operator's FOREIGN answer (block numbers) is gold
for *not article*; blocks the operator left open are left out. CORE: the operator's answer against the reference's. Also the
agreement of the two annotators (segment text types, word-weighted) before adjudication.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import agent_reference as AR, extraction_article as A, extraction_body as B, gold_review as G, gold_score as GS  # noqa: E402
import study_body_quality as SB  # noqa: E402
import study_phase3_metadata as S3  # noqa: E402

CONTROL = REPOSITORY / "docs" / "intake" / "quality" / "body_quality_control_2026-11-15"


def _set(value: str) -> set[int]:
    return {int(x) for x in SB._set(value or "")} if value and value.strip() not in ("", "0") else set()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--runtime", type=Path)
    src.add_argument("--page-cache", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    package = G.Package(arguments.package)
    reference = json.loads(arguments.reference.read_text(encoding="utf-8"))
    ref = {c["case_id"]: c for c in reference["cases"]}
    manifest = json.loads((CONTROL / "manifest.json").read_text(encoding="utf-8"))
    control_case = {c["fetch_id"]: c["case_id"] for c in manifest["cases"]}
    verdicts = list(csv.DictReader((CONTROL / "verdicts_filled_2026-11-15.csv").open(encoding="utf-8-sig")))
    gold = {(v["case_id"], v["question"]): v for v in verdicts}
    wanted = {package.cases[c]["fetch_id"]: c for c in package.case_ids}
    rows, totals = [], {"blocks": 0, "agree": 0, "agent_article_gold_foreign": 0, "agent_foreign_gold_article": 0, "unsure": 0,
                        "open_left_out": 0, "words_disagree": 0, "core_agree": 0, "core_cases": 0,
                        "annotator_words": 0, "annotator_words_agree": 0}
    for page, body in S3.stored_pages(arguments):
        cid = wanted.get(page["fetch_id"])
        if cid is None:
            continue
        case = package.cases[cid]
        bcase = control_case[page["fetch_id"]]
        three = A.ARTICLE_3.run(body, body_sha256=page["body_sha256"], **page["args"])
        four = B.ARTICLE_4.run(body, body_sha256=page["body_sha256"], **page["args"])
        union, _, _ = SB._union_blocks(three, four)
        labels = G.char_labels(case, ref[cid]["resolved"])
        tokens, token_labels = GS.view_tokens(case, labels)
        g = gold[(bcase, "FOREIGN")]
        foreign, opened = _set(g.get("operator_answer") or g["answer"]), _set(g.get("operator_open") or "")
        details = []
        for n, _, text in union:
            if n in opened:
                totals["open_left_out"] += 1
                continue
            covered, _ = GS.align(tokens, [text])
            kinds = [token_labels[k] for k, c in enumerate(covered) if c]
            if not kinds:
                continue
            art = sum(1 for k in kinds if k in ("body", "subheading"))
            uns = sum(1 for k in kinds if k == "unsure")
            agent = "unsure" if uns > len(kinds) / 2 else ("article" if art > len(kinds) / 2 else "foreign")
            human = "foreign" if n in foreign else "article"
            totals["blocks"] += 1
            if agent == "unsure":
                totals["unsure"] += 1
            elif agent == human:
                totals["agree"] += 1
            else:
                totals["agent_article_gold_foreign" if agent == "article" else "agent_foreign_gold_article"] += 1
                totals["words_disagree"] += len(text.split())
                details.append({"block": n, "agent": agent, "operator": human, "words": len(text.split())})
        gc = gold[(bcase, "CORE")]
        human_core = (gc.get("operator_answer") or gc["answer"]).strip().lower()
        agent_core = ref[cid]["core"]["value"]
        totals["core_cases"] += 1
        totals["core_agree"] += int(human_core == agent_core)
        ann = [json.loads((package.directory / "agent" / "annotations" / f"{cid}_{r}.json").read_text(encoding="utf-8")) for r in ("A", "B")]
        ta, tb = AR.segment_types(case, ann[0]), AR.segment_types(case, ann[1])
        for k, s in enumerate(case["view"]["segments"]):
            w = len(s["text"].split())
            totals["annotator_words"] += w
            totals["annotator_words_agree"] += w * (ta[k] == tb[k])
        rows.append({"case_id": cid, "control_case": bcase, "outlet_id": case["outlet_id"], "disagreements": details,
                     "core": {"operator": human_core, "agent": agent_core, "operator_basis": gc.get("basis")},
                     "baea_pending": ref[cid].get("baea_pending", [])})
    out = {"schema": "agent-reference-trial/v1", "decision": "CPD-0045", "population": "development pages: BODY-control random cases",
           "reference_sha256": __import__("hashlib").sha256(arguments.reference.read_bytes()).hexdigest(), "totals": totals,
           "annotator_word_agreement": round(totals["annotator_words_agree"] / max(1, totals["annotator_words"]), 4),
           "cases": sorted(rows, key=lambda r: r["case_id"]),
           "note": "diagnostic: 6 development cases; the operator's FOREIGN verdicts are gold for blocks of the 0.3.0/0.4.0 BODY only "
                   "(text outside those blocks was not judged by the operator); no population rate follows"}
    arguments.out.write_bytes((json.dumps(out, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(json.dumps({k: out[k] for k in ("totals", "annotator_word_agreement")}, ensure_ascii=False))
    for r in out["cases"]:
        print(r["case_id"], r["control_case"], r["outlet_id"], r["core"], r["disagreements"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
