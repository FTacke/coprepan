"""CORE requalification of ``content-quality/5`` on the protected reserve (CPD-0050 design, CPD-0052 precision). Offline.

    python scripts/core_requalification.py materialise --runtime <ws> --holdout <holdout package> --out-dir <reserve package>
    python scripts/core_requalification.py inputs   --package <reserve package>
    python scripts/core_requalification.py check    --package <reserve package>
    python scripts/core_requalification.py bundles  --package <reserve package>
    python scripts/core_requalification.py reference --package <reserve package> --out <reference.json>
    python scripts/core_requalification.py expert-draw --package <reserve package> --reference <reference.json> --out <items.json>
    python scripts/core_requalification.py seal     --package <reserve package> --reference <reference.json> --answers <expert answers.json> --out <sealed.json>
    python scripts/core_requalification.py score    --package <reserve package> --sealed <sealed.json> --runtime <ws> --out <result.json>

The reserve is opened only for this question (operator brief of 2026-12-04, §3). ``score`` refuses a reference that is not sealed
after its expert check, and refuses to run before the sealed reference is committed (it checks the file is tracked by git and
unmodified). Annotator inputs follow ``agent-annotator-core/1``; no machine output enters an input or a bundle.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import agent_reference as AR, core_pipeline, gold_review as G, pack  # noqa: E402

INSTRUCTIONS = REPOSITORY / "docs" / "intake" / "validation" / "AGENT_ANNOTATOR_CORE_1.md"
CODEBOOK = REPOSITORY / "docs" / "intake" / "validation" / "GOLD_CODEBOOK_2.md"
PRECISION = REPOSITORY / "docs" / "intake" / "validation" / "CORE_REQUALIFICATION_PRECISION_2026-12-04.json"
CORE_VALUES = ("yes", "no", "unsure")
CORE_REASONS = ("too_short", "not_an_article", "live_or_updates", "list_or_service", "mostly_structured", "paywall_or_truncated",
                "sponsored", "not_editorial", "not_spanish", "other")
SOURCE_STATES = ("complete", "truncated", "not_visible", "not_an_article_page", "not_assessable")
ACCESS = ("free_evident", "wall_shown", "declared_not_free_only", "unclear", "not_applicable")
SEED = 20261204


def _write(path: Path, value) -> str:
    data = (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def materialise(arguments) -> int:
    """The 154 reserve documents of the holdout's sealed design as cases ``R001…`` of a package of their own. Nothing else."""
    import gold_review as GR  # noqa: PLC0415  (the script's helpers)
    import study_content_quality as S  # noqa: PLC0415

    precision = json.loads(PRECISION.read_text(encoding="utf-8"))
    holdout = json.loads((Path(arguments.holdout) / "sealed" / "design.json").read_text(encoding="utf-8"))
    reserve = holdout["reserve"]["documents"]
    ids = sorted(d["fetch_id"] for d in reserve)
    if hashlib.sha256("\n".join(ids).encode("ascii")).hexdigest() != precision["reserve"]["fetch_ids_sha256"]:
        raise SystemExit("the reserve's fetch ids are not the ones the precision record froze")
    frame = holdout["frame"]["by_outlet"]
    per_outlet = Counter(d["outlet_id"] for d in reserve)
    country = GR._country()
    order = sorted(reserve, key=lambda d: (d["outlet_id"], d["replicate"], d["fetch_id"]))
    cases = []
    for n, d in enumerate(order, 1):
        cases.append({"case_id": f"R{n:03d}", "fetch_id": d["fetch_id"], "outlet_id": d["outlet_id"],
                      "country_id": country.get(d["outlet_id"], "unknown"), "component": "reserve", "stratum": d["outlet_id"],
                      "replicate": d["replicate"], "frame_size": frame[d["outlet_id"]], "sampled_in_stratum": per_outlet[d["outlet_id"]],
                      "weight_documents": frame[d["outlet_id"]] / per_outlet[d["outlet_id"]], "weight_outlets": 1 / per_outlet[d["outlet_id"]],
                      "cluster": f"R{n:03d}"})
    wanted = {c["fetch_id"] for c in cases}
    materials = {}
    workspace = core_pipeline.Workspace(arguments.runtime)
    for record, path, entry in S.pages(workspace, include_holdout=True):
        if record["fetch_id"] not in wanted or record["fetch_id"] in materials:
            continue
        stored = pack.read_fetch_record(path, entry)
        page = {"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "url": record["request"]["requested_url"],
                "fetched_at": record["fetch_started_at"], "body_sha256": stored["body_sha256"],
                "args": core_pipeline._extraction_arguments(stored)}
        case_id = next(c["case_id"] for c in cases if c["fetch_id"] == record["fetch_id"])
        materials[record["fetch_id"]] = G.case_material(case_id, page, GR._decoded(page, pack.read_body(path, entry)),
                                                        country_id=country.get(record["outlet_id"], "unknown"))
    missing = wanted - set(materials)
    if missing:
        raise SystemExit(f"{len(missing)} reserve document(s) not found among the stored pages")
    design = {"design": "the protected reserve of holdout_2026-11-28 (replicates 3-4), opened for the CORE requalification only "
                        "(operator brief 2026-12-04 §3)", "source_package": holdout["package_id"], "seed": holdout["seed"],
              "frame": holdout["frame"], "reserve_fetch_ids_sha256": precision["reserve"]["fetch_ids_sha256"]}
    manifest = G.write_package(Path(arguments.out_dir), kind="HOLDOUT", cases=cases, materials=materials, design=design,
                               meta={"label": "protected reserve of the 2026-11-28 holdout -- CORE requalification of content-quality/5 only"},
                               repository=REPOSITORY)
    print(json.dumps({"package_id": manifest["package_id"], "cases": len(cases), "outlets": len(per_outlet)}))
    return 0


def inputs(arguments) -> int:
    package = G.Package(Path(arguments.package))
    instructions, codebook = INSTRUCTIONS.read_text(encoding="utf-8"), CODEBOOK.read_text(encoding="utf-8")
    out = {}
    for cid in sorted(package.cases):
        text = AR.annotator_input(package, cid, instructions=instructions, codebook=codebook)
        path = package.directory / "agent" / "inputs_core" / f"{cid}.md"
        if path.exists() and path.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{path.name}: written once, and differs now")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        out[cid] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    _write(package.directory / "agent" / "inputs_core.json",
           {"schema": "agent-reference-core-inputs/v1", "instructions_sha256": hashlib.sha256(INSTRUCTIONS.read_bytes()).hexdigest(),
            "codebook_sha256": hashlib.sha256(CODEBOOK.read_bytes()).hexdigest(), "inputs": out})
    print(json.dumps({"inputs": len(out), "dir": str(package.directory / "agent" / "inputs_core")}))
    return 0


def check_answer(package, data) -> list[str]:
    problems = []
    if data.get("schema") != "agent-reference-core/v1":
        problems.append("schema")
    cid = data.get("case_id")
    if cid not in package.cases:
        return problems + ["case_id"]
    if data.get("view_sha256") != package.cases[cid]["view"]["sha256"]:
        problems.append("view_sha256")
    if data.get("annotator") not in ("A", "B"):
        problems.append("annotator")
    core = data.get("core") or {}
    if core.get("value") not in CORE_VALUES:
        problems.append("core.value")
    reasons = core.get("reasons") or []
    if any(r not in CORE_REASONS for r in reasons) or (core.get("value") in ("no", "unsure") and not reasons):
        problems.append("core.reasons")
    if data.get("source_state") not in SOURCE_STATES:
        problems.append("source_state")
    if data.get("access") not in ACCESS:
        problems.append("access")
    return problems


def _answers(package):
    out = defaultdict(dict)
    for path in sorted((package.directory / "agent" / "core_answers").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        out[data.get("case_id")][data.get("annotator")] = data
    return out


def check(arguments) -> int:
    package = G.Package(Path(arguments.package))
    answers, bad, missing = _answers(package), {}, []
    for cid in sorted(package.cases):
        for role in ("A", "B"):
            data = answers.get(cid, {}).get(role)
            if data is None:
                missing.append(f"{cid}_{role}")
            else:
                problems = check_answer(package, data)
                if problems:
                    bad[f"{cid}_{role}"] = problems
    print(json.dumps({"cases": len(package.cases), "missing": missing, "invalid": bad}, indent=1))
    return 0 if not bad else 1


def bundles(arguments) -> int:
    """One adjudication bundle per case whose two ``core.value`` differ: instructions, codebook, packet, both answers."""
    package = G.Package(Path(arguments.package))
    answers = _answers(package)
    instructions, codebook = INSTRUCTIONS.read_text(encoding="utf-8"), CODEBOOK.read_text(encoding="utf-8")
    made = []
    for cid in sorted(package.cases):
        a, b = answers[cid].get("A"), answers[cid].get("B")
        if not a or not b:
            raise SystemExit(f"{cid}: both annotations are needed before bundling")
        if a["core"]["value"] == b["core"]["value"]:
            continue
        keep = ("source_state", "core", "access", "running_text", "page_types", "note")
        text = (instructions.rstrip() + "\n\n---\n\n" + codebook.rstrip() + "\n\n---\n\n" + AR.packet_text(package, cid)
                + "\n---\n\n# The two annotators' answers (decide the CORE value)\n\n"
                + "A: " + json.dumps({k: a.get(k) for k in keep}, ensure_ascii=False) + "\n"
                + "B: " + json.dumps({k: b.get(k) for k in keep}, ensure_ascii=False) + "\n")
        path = package.directory / "agent" / "core_bundles" / f"{cid}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        made.append(cid)
    print(json.dumps({"bundles": len(made), "cases": made}))
    return 0


def _decision(package, cid):
    path = package.directory / "agent" / "core_decisions" / f"{cid}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def reference(arguments) -> int:
    package = G.Package(Path(arguments.package))
    answers = _answers(package)
    cases, escalations = {}, []
    for cid in sorted(package.cases):
        a, b = answers[cid]["A"], answers[cid]["B"]
        if a["core"]["value"] == b["core"]["value"]:
            cases[cid] = {"core": a["core"]["value"], "basis": "agreed", "access": [a["access"], b["access"]],
                          "reasons": sorted(set(a["core"]["reasons"]) | set(b["core"]["reasons"]))}
            continue
        d = _decision(package, cid)
        if d is None:
            raise SystemExit(f"{cid}: annotators differ and no adjudication is stored")
        if d.get("decision") == "escalate":
            escalations.append({"case_id": cid, **d})
            cases[cid] = {"core": None, "basis": "escalated"}
            continue
        if d["core"]["value"] not in CORE_VALUES:
            raise SystemExit(f"{cid}: adjudication value {d['core']['value']!r}")
        cases[cid] = {"core": d["core"]["value"], "basis": "adjudicated", "access": [d.get("access")], "reasons": d["core"].get("reasons", []),
                      "annotators": [a["core"]["value"], b["core"]["value"]]}
    ref = {"schema": "agent-reference-core-reference/v1", "package_id": json.loads((package.directory / "manifest.json").read_text(encoding="utf-8"))["package_id"],
           "instructions_sha256": hashlib.sha256(INSTRUCTIONS.read_bytes()).hexdigest(), "state": "AGENT_REFERENCE_NOT_YET_EXPERT_CHECKED",
           "counts": dict(Counter(c["core"] for c in cases.values())), "bases": dict(Counter(c["basis"] for c in cases.values())),
           "escalations": escalations, "cases": cases}
    _write(Path(arguments.out), ref)
    print(json.dumps({k: ref[k] for k in ("counts", "bases")}))
    return 0


def declared_not_free(package, cid) -> bool:
    ev = AR.stated_evidence(package.cases[cid])
    return any(str(v).strip().lower() == "false" for v in ev["is_accessible_for_free"]) or bool(ev["not_free_parts"])


def expert_draw(arguments) -> int:
    """Precision §4: 20 random clear cases (seed 20261204), every adjudicated case, every case declaring itself not free."""
    package = G.Package(Path(arguments.package))
    ref = json.loads(Path(arguments.reference).read_text(encoding="utf-8"))
    clear = sorted(cid for cid, c in ref["cases"].items() if c["basis"] == "agreed")
    random_part = sorted(random.Random(SEED).sample(clear, min(20, len(clear))))
    targeted = sorted({cid for cid, c in ref["cases"].items() if c["basis"] in ("adjudicated", "escalated")}
                      | {cid for cid in ref["cases"] if declared_not_free(package, cid)})
    targeted = [cid for cid in targeted if cid not in random_part]
    items = [{"item_id": f"core-{cid}", "part": "random_control" if cid in random_part else "targeted_audit", "case_id": cid,
              "question": "CORE", "agent_answer": ref["cases"][cid]["core"], "basis": ref["cases"][cid]["basis"]}
             for cid in random_part + targeted]
    out = {"schema": "core-expert-check/v1", "seed": SEED, "random": len(random_part), "targeted": len(targeted), "items": items,
           "gate": "0 material errors (any corrected CORE value) among the random items"}
    _write(Path(arguments.out), out)
    print(json.dumps({"random": len(random_part), "targeted": len(targeted)}))
    return 0


def seal(arguments) -> int:
    """The agent reference with the operator's expert answers applied; refused when the gate fails."""
    ref = json.loads(Path(arguments.reference).read_text(encoding="utf-8"))
    answers = json.loads(Path(arguments.answers).read_text(encoding="utf-8"))
    corrections, material_random = [], 0
    for item in answers["items"]:
        cid, answer = item["case_id"], item["expert_answer"]
        if answer not in CORE_VALUES and answer != "confirm":
            raise SystemExit(f"{cid}: expert answer {answer!r}")
        if answer != "confirm" and answer != ref["cases"][cid]["core"]:
            corrections.append({"case_id": cid, "old": ref["cases"][cid]["core"], "new": answer, "part": item["part"]})
            material_random += item["part"] == "random_control"
            ref["cases"][cid] = {**ref["cases"][cid], "core": answer, "basis": "expert_corrected"}
    ref["state"] = "SEALED_AFTER_EXPERT_CHECK" if material_random == 0 else "EXPERT_GATE_FAILED"
    ref["expert_check"] = {"corrections": corrections, "material_errors_in_random": material_random}
    ref["counts"] = dict(Counter(c["core"] for c in ref["cases"].values()))
    _write(Path(arguments.out), ref)
    print(json.dumps({"state": ref["state"], "corrections": len(corrections)}))
    return 0 if material_random == 0 else 1


def classify(ref_value: str | None, four: str, five: str) -> str:
    """Precision §1, classes K1–K7."""
    if four != "ACCEPT":
        return "K7_unchanged_reject"
    if five == "ACCEPT":
        return "K6_unchanged_accept"
    if ref_value == "no":
        return "K1_corrected_rejected" if five == "REJECT" else "K2_corrected_withheld"
    if ref_value == "unsure":
        return "K3_unsure_stays_out"
    if ref_value == "yes":
        return "K4_new_false_reject" if five == "REJECT" else "K5_correct_accept_withheld"
    return "undecided_reference"


def _tracked_and_clean(path: Path) -> bool:
    rel = path.resolve().relative_to(REPOSITORY.resolve()).as_posix()
    listed = subprocess.run(["git", "-C", str(REPOSITORY), "ls-files", "--error-unmatch", rel], capture_output=True)
    dirty = subprocess.run(["git", "-C", str(REPOSITORY), "diff", "--quiet", "HEAD", "--", rel])
    return listed.returncode == 0 and dirty.returncode == 0


def score(arguments) -> int:
    """Predictions of /4 and /5 on the sealed cases, and the classes and population effects of the precision (§1, §3)."""
    from coprepan import content_quality as Q, extraction as E  # noqa: PLC0415
    from coprepan.extraction_body import ARTICLE_4_2  # noqa: PLC0415
    import study_content_quality as S  # noqa: PLC0415

    sealed_path = Path(arguments.sealed)
    sealed = json.loads(sealed_path.read_text(encoding="utf-8"))
    if sealed.get("state") not in ("SEALED_AFTER_EXPERT_CHECK", "SEALED_AFTER_AUTONOMOUS_CONTROL"):
        raise SystemExit("the reference is not sealed after a passed control")
    if not _tracked_and_clean(sealed_path):
        raise SystemExit("the sealed reference must be committed before any prediction")
    package = G.Package(Path(arguments.package))
    by_fetch = {package.cases[cid]["fetch_id"]: cid for cid in package.cases}
    design = {c["case_id"]: c for c in package.design()["cases"]}
    pages_in = []
    for record, path, entry in S.pages(core_pipeline.Workspace(arguments.runtime), include_holdout=True):
        if record["fetch_id"] not in by_fetch:
            continue
        stored = pack.read_fetch_record(path, entry)
        body = pack.read_body(path, entry)
        rec = ARTICLE_4_2.run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored)).record
        try:
            html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                                E.declared_charset_of(stored["response"]["headers"]))
        except E.ContentDecodingError:
            html = None
        extracted = rec["outcome"] == E.OUTCOME_EXTRACTED
        f = Q.features(rec, http_status=record["response"]["status"], html=html) if extracted else None
        pages_in.append({"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "url": record["request"]["requested_url"],
                         "fetched_at": record["fetch_started_at"], "features": f, "extracted": extracted,
                         "access": Q.access_features(html, rec) if (extracted and html is not None) else None,
                         "body_words": (f or {}).get("words", 0)})
    d4, d5 = Q.assess_corpus(pages_in, ruleset=Q.RULESET_4), Q.assess_corpus(pages_in, ruleset=Q.RULESET_5)
    rows = []
    for p in pages_in:
        cid = by_fetch[p["fetch_id"]]
        case = package.cases[cid]
        ref_value = sealed["cases"][cid]["core"]
        rows.append({"case_id": cid, "outlet_id": p["outlet_id"], "country_id": case.get("country_id"), "reference": ref_value,
                     "core_4": d4[p["fetch_id"]]["decision"], "core_5": d5[p["fetch_id"]]["decision"],
                     "reasons_5": d5[p["fetch_id"]]["reasons"], "unsure_5": d5[p["fetch_id"]].get("unsure", []),
                     "class": classify(ref_value, d4[p["fetch_id"]]["decision"], d5[p["fetch_id"]]["decision"]),
                     "body_words": p["body_words"], "declared_not_free": declared_not_free(package, cid),
                     "reference_reasons": sealed["cases"][cid].get("reasons", []),
                     "weight_outlets": design[cid]["weight_outlets"], "weight_documents": design[cid]["weight_documents"]})
    result = summarize(rows)
    result["estimates"] = estimates(rows)
    _write(Path(arguments.out), {"schema": "coprepan-core-requalification-result/v1", "reference_state": sealed["state"], "rows": rows, **result})
    print(json.dumps({k: result[k] for k in ("classes", "frozen_rule", "precised_rule", "recommendation")}, indent=1))
    return 0


def estimates(rows: list[dict]) -> dict:
    """The design's questions Q-1 to Q-6 (CPD-0050 design §1): design-based, one stratum per outlet, outlet-equal weights as the
    estimand and document weights beside them; paired differences /5 minus /4 on the same cases."""
    from coprepan import survey_stats as SS  # noqa: PLC0415

    decided = [r for r in rows if r["reference"] in CORE_VALUES]
    out = {}
    for label, weight in (("outlet_equal", "weight_outlets"), ("document_weighted", "weight_documents")):
        def ratio(y, x, subset=decided):
            return SS.ratio([float(y(r)) for r in subset], [float(x(r)) for r in subset], weights=[r[weight] for r in subset],
                            strata=[r["outlet_id"] for r in subset])

        def paired(y4, x4, y5, x5):
            return SS.ratio_difference([float(y5(r)) for r in decided], [float(x5(r)) for r in decided], [float(y4(r)) for r in decided],
                                       [float(x4(r)) for r in decided], weights=[r[weight] for r in decided],
                                       strata=[r["outlet_id"] for r in decided])

        acc4, acc5 = (lambda r: r["core_4"] == "ACCEPT"), (lambda r: r["core_5"] == "ACCEPT")
        fa4 = lambda r: acc4(r) and r["reference"] == "no"  # noqa: E731
        fa5 = lambda r: acc5(r) and r["reference"] == "no"  # noqa: E731
        yes = lambda r: r["reference"] == "yes"  # noqa: E731
        block = {
            "Q1_false_accept_share_4": ratio(fa4, acc4), "Q1_false_accept_share_5": ratio(fa5, acc5),
            "Q1_difference_5_minus_4": paired(fa4, acc4, fa5, acc5),
            "Q2_new_false_rejects_among_yes": ratio(lambda r: yes(r) and acc4(r) and r["core_5"] == "REJECT", yes),
            "Q3_yes_made_unsure": ratio(lambda r: yes(r) and acc4(r) and r["core_5"] == "UNSURE", yes),
            "yes_admitted_4": ratio(lambda r: yes(r) and acc4(r), yes), "yes_admitted_5": ratio(lambda r: yes(r) and acc5(r), yes),
            "Q6_body_words_of_yes_kept_by_5": ratio(lambda r: r["body_words"] if yes(r) and acc5(r) else 0,
                                                   lambda r: r["body_words"] if yes(r) and acc4(r) else 0),
        }
        out[label] = block
    paid = [r for r in decided if r["reference"] == "no" and "paywall_or_truncated" in r["reference_reasons"]]
    out["Q4_reference_no_for_access"] = {"cases": len(paid), "accepted_4": sum(r["core_4"] == "ACCEPT" for r in paid),
                                         "not_accepted_5": sum(r["core_5"] != "ACCEPT" for r in paid)}
    out["Q5_declared_not_free"] = dict(Counter(f"reference_{r['reference']}/5_{r['core_5']}" for r in decided if r["declared_not_free"]))
    return out


def _share(numerator, denominator):
    return round(numerator / denominator, 4) if denominator else None


def summarize(rows: list[dict]) -> dict:
    classes = Counter(r["class"] for r in rows)
    corrections_frozen = classes["K1_corrected_rejected"] + classes["K2_corrected_withheld"] + classes["K3_unsure_stays_out"]
    corrections = classes["K1_corrected_rejected"] + classes["K2_corrected_withheld"]
    harms, withheld = classes["K4_new_false_reject"], classes["K5_correct_accept_withheld"]
    yes = [r for r in rows if r["reference"] == "yes"]
    words = {"reference_yes_body_words": sum(r["body_words"] for r in yes),
             "in_positive_core_4": sum(r["body_words"] for r in yes if r["core_4"] == "ACCEPT"),
             "in_positive_core_5": sum(r["body_words"] for r in yes if r["core_5"] == "ACCEPT")}
    by_outlet, by_country = defaultdict(Counter), defaultdict(Counter)
    for r in rows:
        by_outlet[r["outlet_id"]][r["class"]] += 1
        by_country[r["country_id"]][r["class"]] += 1
    accepted4 = Counter(r["outlet_id"] for r in rows if r["core_4"] == "ACCEPT")
    accepted5 = Counter(r["outlet_id"] for r in rows if r["core_5"] == "ACCEPT")
    country4 = Counter(r["country_id"] for r in rows if r["core_4"] == "ACCEPT")
    country5 = Counter(r["country_id"] for r in rows if r["core_5"] == "ACCEPT")
    accepted_4 = [r for r in rows if r["core_4"] == "ACCEPT"]
    accepted_5 = [r for r in rows if r["core_5"] == "ACCEPT"]
    harm_reasons = Counter(reason for r in rows if r["class"] == "K4_new_false_reject" for reason in r["reasons_5"])
    new_harm_classes = sorted(harm_reasons)
    systematic = sorted(reason for reason, n in harm_reasons.items() if n >= 3)    # one cause behind three or more harms
    recommend = corrections > harms and not systematic
    return {"cases": len(rows), "classes": dict(sorted(classes.items())),
            "false_accept_share_among_accepted": {"content-quality/4": _share(sum(r["reference"] == "no" for r in accepted_4), len(accepted_4)),
                                                  "content-quality/5": _share(sum(r["reference"] == "no" for r in accepted_5), len(accepted_5))},
            "frozen_rule": {"corrections": corrections_frozen, "harms": harms, "withheld": withheld},
            "precised_rule": {"corrections_K1_K2": corrections, "harms_K4": harms, "cost_K5": withheld, "K3_not_counted": classes["K3_unsure_stays_out"]},
            "body_population": {**words, "share_kept_by_5": _share(words["in_positive_core_5"], words["in_positive_core_4"])},
            "outlets_losing_all_positive_core": sorted(o for o in accepted4 if accepted5[o] == 0),
            "countries_losing_all_positive_core": sorted(c for c in country4 if country5[c] == 0),
            "by_outlet": {k: dict(v) for k, v in sorted(by_outlet.items())}, "by_country": {k: dict(v) for k, v in sorted(by_country.items())},
            "new_harm_reasons": new_harm_classes, "systematic_harm_reasons": systematic,
            "recommendation": ("corrections exceed harms and no new harm class: /5 may be recommended -- the K5 cost is for the operator to weigh"
                               if recommend else "not recommended on this evidence")}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("materialise")
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--holdout", type=Path, required=True)
    p.add_argument("--out-dir", type=Path, required=True)
    for name in ("inputs", "check", "bundles"):
        sub.add_parser(name).add_argument("--package", type=Path, required=True)
    p = sub.add_parser("reference")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("expert-draw")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("seal")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--answers", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("score")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--sealed", type=Path, required=True)
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return {"materialise": materialise, "inputs": inputs, "check": check, "bundles": bundles, "reference": reference,
            "expert-draw": expert_draw, "seal": seal, "score": score}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
