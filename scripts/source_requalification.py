"""Source requalification of 2026-12-19 (design: docs/intake/validation/source_requalification_2026-12-19/REQUALIFICATION_DESIGN.md).
Offline. Reads stored pages of the runtime workspace; writes publisher text only outside the repository.

    python scripts/source_requalification.py materialise --runtime <ws> --out-dir <package dir>
    python scripts/source_requalification.py inputs      --package <package dir>
    python scripts/source_requalification.py score       --package <package dir> --reference <sealed reference.json> --runtime <ws> --out <result.json>

``materialise`` builds a ``DIAGNOSTIC`` gold package of the fresh set of ``SAMPLE_DESIGN.json`` (no extractor, gate or status runs).
``inputs`` writes the annotator inputs (``agent-annotator/2``, codebook 2 with amended point 4.6, the compact packet; for pages that state
a platform access class, one deterministic header line with it). ``score`` refuses before the reference is committed (tracked by git,
unmodified against HEAD), then compares the BODY of ``article_html/0.4.2`` (baseline) and ``0.4.3`` (candidate) word by word with the
reference and the CORE decision of ``content-quality/5`` (baseline) and ``/7`` (candidate) with the reference's CORE answer.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import agent_reference as AR, canary_driver as D, content_quality as Q, content_quality_7 as Q7, core_pipeline  # noqa: E402
from coprepan import extraction as E, extraction_body as B, gold_review as G, gold_score as GS, pack  # noqa: E402

V = REPOSITORY / "docs" / "intake" / "validation"
DESIGN_DIR = V / "source_requalification_2026-12-19"
SAMPLE = DESIGN_DIR / "SAMPLE_DESIGN.json"
INSTRUCTIONS = V / "AGENT_ANNOTATOR_INSTRUCTIONS_2.md"
OUTLETS = {"cr_la_nacion": "C", "co_el_nuevo_siglo": "K"}
COUNTRY = {"cr_la_nacion": "cr", "co_el_nuevo_siglo": "co"}
FAIL_RECALL, FAIL_CONTAMINATION = 0.90, 0.10          # the soft-warning case failure of the BODY studies (design, L1)


def _write(path: Path, value) -> str:
    data = (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def _decoded(stored, body) -> str:
    try:
        html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                            E.declared_charset_of(stored["response"]["headers"]))
    except E.ContentDecodingError:
        html = ""
    return html


def _locate(workspace, wanted: set[str]):
    found = {}
    for path in sorted(workspace.packs.glob("*.warc.gz*")):
        if path.name.endswith((".pack.json", ".index.jsonl")) or ".torn-" in path.name:
            continue
        try:
            entries = pack.scan(path, path.name.split(".")[0])
        except (pack.PackError, OSError):
            continue
        for e in entries:
            if e.fetch_id in wanted and e.body_sha256 is not None:
                found[e.fetch_id] = (path, e)
    return found


def _cases() -> list[dict]:
    design = json.loads(SAMPLE.read_text(encoding="utf-8"))
    cases = []
    for outlet, prefix in OUTLETS.items():
        for n, item in enumerate(design[outlet]["fresh"], 1):
            cases.append({"case_id": f"{prefix}{n:03d}", "fetch_id": item["fetch_id"], "outlet_id": outlet,
                          "country_id": COUNTRY[outlet], "stratum": item["stratum"], "component": "requalification_fresh"})
    return cases


def materialise(arguments) -> int:
    cases = _cases()
    workspace = core_pipeline.Workspace(Path(arguments.runtime))
    wanted = {c["fetch_id"] for c in cases}
    records = {r["fetch_id"]: r for r in D.fetch_records(workspace) if r["fetch_id"] in wanted}
    located = _locate(workspace, wanted)
    if len(records) != len(wanted) or len(located) != len(wanted):
        raise SystemExit(f"fresh pages not all found: records {len(records)}, packs {len(located)}, wanted {len(wanted)}")
    materials = {}
    for c in cases:
        record = records[c["fetch_id"]]
        path, entry = located[c["fetch_id"]]
        stored = pack.read_fetch_record(path, entry)
        page = {"fetch_id": c["fetch_id"], "outlet_id": c["outlet_id"], "url": record["request"]["requested_url"],
                "fetched_at": record["fetch_started_at"], "body_sha256": stored["body_sha256"]}
        html = _decoded(stored, pack.read_body(path, entry))
        c["platform_class"] = Q7.platform_access_class(html, page["url"])      # the package's source.html is sanitised: read it here
        materials[c["fetch_id"]] = G.case_material(c["case_id"], page, html, country_id=c["country_id"])
    design = {"design": (DESIGN_DIR / "REQUALIFICATION_DESIGN.md").relative_to(REPOSITORY).as_posix(),
              "sample_design_sha256": hashlib.sha256(SAMPLE.read_bytes()).hexdigest()}
    manifest = G.write_package(Path(arguments.out_dir), kind="DIAGNOSTIC", cases=cases, materials=materials, design=design,
                               meta={"label": "source requalification 2026-12-19: fresh sets of cr_la_nacion and co_el_nuevo_siglo"},
                               repository=REPOSITORY)
    print(json.dumps({"package_id": manifest["package_id"], "cases": len(cases), "by_outlet": dict(Counter(c["outlet_id"] for c in cases))}))
    return 0


def _platform_line(package: G.Package, cid: str) -> str | None:
    """One deterministic header line with the page's own platform access class (only for hosts of ``content_quality_7``)."""
    kind = next(c for c in package.design()["cases"] if c["case_id"] == cid).get("platform_class")
    if kind is None:
        return None
    return (f"platform.access_class: {kind} (the page's own field -- data layer, content restrictions and article tag agree; "
            f"classes this site uses: {', '.join(Q7.PLATFORM_CLASSES)}; it says how the publisher classes the article, not whether a reader was stopped)")


def _input_text(package: G.Package, cid: str, instructions: str, codebook: str) -> str:
    text = AR.annotator_input(package, cid, instructions=instructions, codebook=codebook)
    line = _platform_line(package, cid)
    if line is None:
        return text
    marker = "stated.is_accessible_for_free:"
    head, found, tail = text.partition(marker)
    rest, newline, after = tail.partition("\n")
    return head + found + rest + newline + line + "\n" + after


def inputs(arguments) -> int:
    package = G.Package(Path(arguments.package))
    instructions = INSTRUCTIONS.read_text(encoding="utf-8")
    codebook = (V / "GOLD_CODEBOOK_2.md").read_text(encoding="utf-8").rstrip() + "\n\n---\n\n" + (V / "GOLD_CODEBOOK_3.md").read_text(encoding="utf-8")
    out = {}
    for cid in sorted(package.cases):
        text = _input_text(package, cid, instructions, codebook)
        path = package.directory / "agent" / "inputs" / f"{cid}.md"
        if path.exists() and path.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{path.name}: written once, and differs now")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        out[cid] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    _write(package.directory / "agent" / "inputs.json",
           {"schema": "agent-reference-inputs/v1", "packet": AR.PACKET_SCHEMA_2, "codebook": "gold-body-codebook/2 + 3 (point 4.6)",
            "instructions_sha256": hashlib.sha256(INSTRUCTIONS.read_bytes()).hexdigest(), "inputs": out})
    print(json.dumps({"inputs": len(out), "with_platform_class": sum(1 for c in package.case_ids if _platform_line(package, c)),
                      "dir": str(package.directory / "agent" / "inputs")}))
    return 0


def _committed(path: Path) -> bool:
    rel = path.resolve().relative_to(REPOSITORY).as_posix()
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", "--", rel], cwd=REPOSITORY, capture_output=True).returncode == 0
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", rel], cwd=REPOSITORY).returncode == 0
    return tracked and clean


def _system_row(case, gold_case, blocks):
    m = GS.case_metrics(case, gold_case, blocks)
    gold, got, mixed = m["gold_body_words"], m["included_body_words"], m["contamination_words"]
    included = got + mixed
    return {**{k: m[k] for k in ("gold_body_words", "included_body_words", "missed_body_words", "contamination_words", "missed_spans")},
            "machine_words": m["machine_words"], "recall": got / gold if gold else None,
            "contamination_share": mixed / included if included else 0.0,
            "failed": (gold > 0 and got / gold < FAIL_RECALL) or (included > 0 and mixed / included > FAIL_CONTAMINATION)}


def score(arguments) -> int:
    package = G.Package(Path(arguments.package))
    ref_path = Path(arguments.reference)
    reference = json.loads(ref_path.read_text(encoding="utf-8"))
    if not _committed(ref_path):
        raise SystemExit("the reference must be committed (tracked, unmodified against HEAD) before any prediction")
    ref_sha = hashlib.sha256(ref_path.read_bytes()).hexdigest()
    workspace = core_pipeline.Workspace(Path(arguments.runtime))
    gold = {c["case_id"]: c for c in reference["cases"]}
    located = _locate(workspace, {c["fetch_id"] for c in gold.values()})
    rows = []
    for cid in sorted(gold):
        case, gc = package.cases[cid], gold[cid]
        path, entry = located[case["fetch_id"]]
        stored = pack.read_fetch_record(path, entry)
        body = pack.read_body(path, entry)
        args = core_pipeline._extraction_arguments(stored)
        html = _decoded(stored, body)
        row = {"case_id": cid, "outlet_id": case["outlet_id"], "reference_core": gc["core"]["value"],
               "source_state": gc["source_state"], "systems": {}}
        row["design"] = next(c for c in package.design()["cases"] if c["case_id"] == cid)["stratum"]
        platform = Q7.platform_access_class(html, case["url"])
        row["platform_class"] = platform
        for name, extractor in (("baseline_0.4.2", B.ARTICLE_4_2), ("candidate_0.4.3", B.ARTICLE_4_3)):
            x = extractor.run(body, body_sha256=stored["body_sha256"], **args)
            blocks = [b["text"] for b in x.record["blocks"] if b["role"] == E.ROLE_BODY] if x.outcome == E.OUTCOME_EXTRACTED else []
            entry_row = _system_row(case, gc, blocks)
            if x.outcome == E.OUTCOME_EXTRACTED:
                f = Q.features(x.record, http_status=stored["response"]["status"], html=html)
                access = Q.access_features(html, x.record)
                five = Q.assess(f, url=case["url"], ruleset=Q.RULESET_5, access=access)
                seven = Q7.assess(f, url=case["url"], access=access, platform=platform)
                seven_m = Q7.assess(f, url=case["url"], access=access, platform=platform, metered_counts_as_free=True)
                entry_row["core"] = {"five": five["decision"], "five_reasons": five["reasons"] + five.get("unsure", []),
                                     "seven": seven["decision"], "seven_reasons": seven["reasons"] + seven.get("unsure", []),
                                     "seven_metered_free": seven_m["decision"]}
            row["systems"][name] = entry_row
        rows.append(row)
    result = {"schema": "source-requalification-result/v1", "package_id": package.package_id, "reference_sha256": ref_sha,
              "reference_not_human_gold": True, "cases": len(rows), "per_case": rows, "summary": _summary(rows)}
    sha = _write(Path(arguments.out), result)
    print(json.dumps({"result": str(arguments.out), "sha256": sha, "summary": result["summary"]}, indent=1))
    return 0


def _summary(rows):
    out = {}
    for outlet in sorted({r["outlet_id"] for r in rows}):
        sel = [r for r in rows if r["outlet_id"] == outlet]
        part = {"cases": len(sel), "reference_core": dict(Counter(r["reference_core"] for r in sel)), "systems": {}}
        for name in ("baseline_0.4.2", "candidate_0.4.3"):
            gold = sum(r["systems"][name]["gold_body_words"] for r in sel)
            got = sum(r["systems"][name]["included_body_words"] for r in sel)
            mixed = sum(r["systems"][name]["contamination_words"] for r in sel)
            included = got + mixed
            usable = [r for r in sel if r["systems"][name]["gold_body_words"] > 0]
            part["systems"][name] = {"word_recall": got / gold if gold else None, "word_precision": got / included if included else None,
                                     "gold_body_words": gold, "cases_with_gold_body": len(usable),
                                     "failed_cases": sum(1 for r in usable if r["systems"][name]["failed"]),
                                     "share_failed": sum(1 for r in usable if r["systems"][name]["failed"]) / len(usable) if usable else None}
        core = defaultdict(Counter)
        for r in sel:
            c = r["systems"]["candidate_0.4.3"].get("core") or {}
            for key in ("five", "seven", "seven_metered_free"):
                core[key + "_on_0.4.3"][(c.get(key), r["reference_core"])] += 1
            core["five_production_on_0.4.2"][((r["systems"]["baseline_0.4.2"].get("core") or {}).get("five"), r["reference_core"])] += 1
        part["core_confusion_machine_vs_reference"] = {k: {f"{m}|{g}": n for (m, g), n in sorted(v.items(), key=str)} for k, v in core.items()}
        out[outlet] = part
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    m = sub.add_parser("materialise")
    m.add_argument("--runtime", required=True)
    m.add_argument("--out-dir", required=True)
    m.set_defaults(function=materialise)
    i = sub.add_parser("inputs")
    i.add_argument("--package", required=True)
    i.set_defaults(function=inputs)
    s = sub.add_parser("score")
    s.add_argument("--package", required=True)
    s.add_argument("--reference", required=True)
    s.add_argument("--runtime", required=True)
    s.add_argument("--out", required=True)
    s.set_defaults(function=score)
    arguments = parser.parse_args(argv)
    return arguments.function(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
