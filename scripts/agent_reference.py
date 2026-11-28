"""Agent reference annotation (CPD-0045): packets for independent annotators, ingestion and validation, triage into
adjudication / conservative exclusion / BAEA, resolution into a sealed agent reference. Offline; the annotators are Claude
subagents of the authorised development workflow (no paid external API); they see packets only.

Usage:
  python scripts/agent_reference.py packets  --package <gold package> [--cases H001,H002]
  python scripts/agent_reference.py ingest   --package <gold package> --annotation <file.json> [...]
  python scripts/agent_reference.py triage   --package <gold package>
  python scripts/agent_reference.py resolve  --package <gold package> --out <reference.json> [--model-a ...] [--model-b ...]

Layout inside the package (outside the repository): ``agent/packets/<case>.json``, ``agent/annotations/<case>_<role>.json``,
``agent/triage/<case>.json`` (items and routes), ``agent/adjudication/<case>.json`` (the adjudication packet: packet, both
annotations, the items to decide), ``agent/decisions/<case>.json`` (the adjudicator's answers), ``agent/baea_items.json``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))

from coprepan import agent_reference as AR, gold_review as G  # noqa: E402

INSTRUCTIONS = REPOSITORY / "docs" / "intake" / "validation" / "AGENT_ANNOTATOR_INSTRUCTIONS_2.md"
INSTRUCTIONS_1 = REPOSITORY / "docs" / "intake" / "validation" / "AGENT_ANNOTATOR_INSTRUCTIONS_1.md"
CODEBOOK = REPOSITORY / "docs" / "intake" / "validation" / "GOLD_CODEBOOK_2.md"


def _write(path: Path, value) -> str:
    data = (json.dumps(value, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def _text_once(path: Path, text: str) -> str:
    data = text.encode("utf-8")
    if path.exists() and path.read_bytes() != data:
        raise AR.ReferenceError(f"{path.name}: written once, and differs now -- the frozen inputs changed")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def packets(arguments) -> int:
    """v1: ``agent/packets/<case>.json``. v2 (the frozen workflow of CPD-0046): ``agent/inputs/<case>.md`` -- the one file an
    annotator reads (instructions ``agent-annotator/2``, the codebook, the compact packet) -- and a listing of their digests."""
    package = G.Package(arguments.package)
    cases = arguments.cases.split(",") if arguments.cases else package.case_ids
    out = {}
    if arguments.format == "v1":
        for cid in cases:
            out[cid] = _write(package.directory / "agent" / "packets" / f"{cid}.json", AR.packet(package, cid))
        print(json.dumps({"packets": len(out), "dir": str(package.directory / "agent" / "packets")}))
        return 0
    instructions, codebook = INSTRUCTIONS.read_text(encoding="utf-8"), CODEBOOK.read_text(encoding="utf-8")
    for cid in cases:
        out[cid] = _text_once(package.directory / "agent" / "inputs" / f"{cid}.md",
                              AR.annotator_input(package, cid, instructions=instructions, codebook=codebook))
    listing = package.directory / "agent" / "inputs.json"
    known = json.loads(listing.read_text(encoding="utf-8"))["inputs"] if listing.exists() else {}
    known.update(out)
    _write(listing, {"schema": "agent-reference-inputs/v1", "packet": AR.PACKET_SCHEMA_2,
                     "instructions_sha256": hashlib.sha256(INSTRUCTIONS.read_bytes()).hexdigest(),
                     "codebook_sha256": hashlib.sha256(CODEBOOK.read_bytes()).hexdigest(), "inputs": dict(sorted(known.items()))})
    print(json.dumps({"inputs": len(out), "dir": str(package.directory / "agent" / "inputs")}))
    return 0


def ingest(arguments) -> int:
    package = G.Package(arguments.package)
    for path in arguments.annotation:
        data = AR.check_annotation(package, json.loads(Path(path).read_text(encoding="utf-8")))
        target = package.directory / "agent" / "annotations" / f"{data['case_id']}_{data['annotator']}.json"
        if target.exists():
            raise AR.ReferenceError(f"{target.name}: an annotation is written once")
        _write(target, data)
        print(f"ingested {target.name}")
    return 0


def _annotations(package, cid):
    base = package.directory / "agent" / "annotations"
    a, b = base / f"{cid}_A.json", base / f"{cid}_B.json"
    if not (a.exists() and b.exists()):
        return None
    return json.loads(a.read_text(encoding="utf-8")), json.loads(b.read_text(encoding="utf-8"))


def _adjudicator_task() -> str:
    """The adjudicator's part of the frozen instructions (the section headed 'Adjudicator') with the general rules before it."""
    text = INSTRUCTIONS.read_text(encoding="utf-8")
    head, _, tail = text.partition("## Adjudicator")
    general = head.split("## Your task")[0]
    return general.rstrip() + "\n\n## Adjudicator" + tail


def triage(arguments) -> int:
    package = G.Package(arguments.package)
    summary = {}
    for cid in package.case_ids:
        pair = _annotations(package, cid)
        if pair is None:
            continue
        case = package.cases[cid]
        items = AR.triggers(case, *pair)
        for item in items:
            item["route"] = AR.route(item)
        _write(package.directory / "agent" / "triage" / f"{cid}.json", {"case_id": cid, "items": items})
        decide = [i for i in items if i["route"] == "adjudicate"]
        if decide and arguments.format == "v1":
            _write(package.directory / "agent" / "adjudication" / f"{cid}.json",
                   {"schema": "agent-reference-adjudication-packet/v1", "packet": AR.packet(package, cid),
                    "annotation_A": pair[0], "annotation_B": pair[1], "items": decide})
        elif decide:
            text = (_adjudicator_task() + "\n\n---\n\n" + CODEBOOK.read_text(encoding="utf-8").rstrip() + "\n\n---\n\n"
                    + AR.adjudication_text(package, cid, pair[0], pair[1], decide))
            (package.directory / "agent" / "adjudication").mkdir(parents=True, exist_ok=True)
            (package.directory / "agent" / "adjudication" / f"{cid}.md").write_bytes(text.encode("utf-8"))
        summary[cid] = {"items": len(items), "adjudicate": len(decide),
                        "conservative_exclusion": sum(1 for i in items if i["route"] == "conservative_exclusion")}
    print(json.dumps(summary, indent=1))
    return 0


def resolve(arguments) -> int:
    package = G.Package(arguments.package)
    cases, baea = {}, []
    for cid in package.case_ids:
        pair = _annotations(package, cid)
        if pair is None:
            continue
        triaged = json.loads((package.directory / "agent" / "triage" / f"{cid}.json").read_text(encoding="utf-8"))["items"]
        dpath = package.directory / "agent" / "decisions" / f"{cid}.json"
        decisions = json.loads(dpath.read_text(encoding="utf-8"))["decisions"] if dpath.exists() else {}
        result = AR.resolve(package.cases[cid], *pair, triaged, decisions)
        result["items_routed"] = sum(1 for i in triaged if i["route"] != "record")
        cases[cid] = result
        for item in triaged:
            d = decisions.get(item["item_id"])
            if d and d.get("decision") == "escalate":
                baea.append(AR.baea_item(package.cases[cid], item, d))
    provenance = {"annotator_A": arguments.model_a, "annotator_B": arguments.model_b, "adjudicator": arguments.model_adjudicator,
                  "contexts": "each annotator a fresh subagent context that read its packet, the codebook and the instructions only",
                  "codebook_sha256": hashlib.sha256(CODEBOOK.read_bytes()).hexdigest() if CODEBOOK.exists() else None,
                  "instructions_sha256": hashlib.sha256(INSTRUCTIONS.read_bytes()).hexdigest() if INSTRUCTIONS.exists() else None}
    ref = AR.reference(package, cases, provenance=provenance)
    sha = _write(arguments.out, ref)
    _write(package.directory / "agent" / "baea_items.json", {"schema": "baea-items/v1", "package_id": package.package_id,
                                                              "reference_sha256": sha, "items": baea})
    print(json.dumps({"reference": str(arguments.out), "sha256": sha, "cases": len(cases), "baea_items": len(baea)}))
    return 0


def expert_check(arguments) -> int:
    """Add the initial expert check's case checks to the BAEA items: a random sample of the clear cases (and, if given, of named
    strata), each shown over its article region with the reference's text types."""
    package = G.Package(arguments.package)
    reference = json.loads(arguments.reference.read_text(encoding="utf-8"))
    refs = {c["case_id"]: c for c in reference["cases"]}
    strata = json.loads(arguments.strata.read_text(encoding="utf-8")) if arguments.strata else _strata(package, refs)
    chosen = AR.expert_check(refs, n_random=arguments.n_random, seed=arguments.seed, strata=strata)
    path = package.directory / "agent" / "baea_items.json"
    items = json.loads(path.read_text(encoding="utf-8"))
    if items.get("expert_check"):
        raise AR.ReferenceError("the expert check is drawn once: agent/baea_items.json holds one already")
    targeted = {}
    for name, ids in chosen["targeted"].items():
        for cid in ids:
            targeted.setdefault(cid, []).append(name)
    for cid in list(chosen["random_clear_cases"]) + sorted(targeted):
        n = len(package.cases[cid]["view"]["segments"])
        runs = refs[cid]["resolved"]["segments"]
        text = [r for r in runs if r[2] not in ("foreign", G.IMPLICIT)]
        first, last = (text[0][0], text[-1][1]) if text else (0, 0)
        random_part = cid in chosen["random_clear_cases"]
        items["items"].append({"schema": AR.BAEA_ITEM_SCHEMA, "item_id": f"{cid}-check", "case_id": cid, "kind": "case_check",
                               # the whole view: BODY missed outside the proposed article region must be visible (brief §8)
                               "segments": [first, last], "context": [0, n - 1],
                               "part": "random_control" if random_part else "targeted_audit",
                               "question": "case check", "recommendation": None, "alternative": None, "rationale": "",
                               "evidence": "random clear case" if random_part else "targeted: " + ", ".join(targeted[cid])})
    for cid, k in chosen["exclusion_audit"]:
        n = len(package.cases[cid]["view"]["segments"])
        loss = k in (refs[cid].get("possible_body_loss") or {}).get("segments", [])
        items["items"].append({"schema": AR.BAEA_ITEM_SCHEMA, "item_id": f"{cid}-x{k:03d}", "case_id": cid, "kind": "exclusion_audit",
                               "segments": [k, k], "context": [max(0, k - 5), min(n - 1, k + 5)], "part": "exclusion_audit",
                               "question": "Conservatively left out of the reference: is it really not article text of this type?",
                               "recommendation": "foreign", "alternative": "body" if loss else None,
                               "rationale": "one annotator read running text here" if loss else "an unclear optional part",
                               "evidence": "possible BODY loss" if loss else "conservative exclusion"})
    items["expert_check"] = {**chosen, "strata_rule": "derived from the agent reference and the annotators' page types (no extractor)"
                             if not arguments.strata else str(arguments.strata)}
    _write(path, items)
    print(json.dumps({"case_checks": len(chosen["random_clear_cases"]) + len(targeted), "exclusion_audit": len(chosen["exclusion_audit"]),
                      "selection": chosen}, ensure_ascii=False))
    return 0


STRATA_PAGE_TYPES = {"live_or_updates": {"live_ticker"}, "structured": {"recipe_or_howto", "sports_with_tables", "list_or_ranking"},
                     "interview": {"interview"}, "opinion": {"opinion"}, "paywall_hidden_text": {"paywall_or_teaser"}}


def _strata(package, refs) -> dict:
    """The targeted strata of the frozen expert check, from the agent reference and the annotators' answers only: page types
    either annotator gave; paywall-hidden text (also a CORE reason or a hidden-BODY item); captions and subheadings in the
    reference; script-only text (a hidden-BODY item, or the source state ``not_visible``)."""
    out = {name: [] for name in (*STRATA_PAGE_TYPES, "captions", "subheadings", "script_only_text")}
    for cid, ref in sorted(refs.items()):
        pair = _annotations(package, cid)
        if pair is None:
            continue
        types = set((pair[0].get("page_types") or []) + (pair[1].get("page_types") or []))
        reasons = set(((pair[0].get("core") or {}).get("reasons") or []) + ((pair[1].get("core") or {}).get("reasons") or []))
        triage_path = package.directory / "agent" / "triage" / f"{cid}.json"
        kinds = {i["kind"] for i in json.loads(triage_path.read_text(encoding="utf-8"))["items"]} if triage_path.exists() else set()
        labels = {r[2] for r in ref["resolved"]["segments"]}
        for name, wanted in STRATA_PAGE_TYPES.items():
            if types & wanted or (name == "paywall_hidden_text" and "paywall_or_truncated" in reasons):
                out[name].append(cid)
        if "caption" in labels:
            out["captions"].append(cid)
        if "subheading" in labels:
            out["subheadings"].append(cid)
        if "hidden_body" in kinds or "not_visible" in {pair[0].get("source_state"), pair[1].get("source_state")}:
            out["script_only_text"].append(cid)
    return out


def finalize(arguments) -> int:
    """The final reference: the operator's expert-check answers applied (``AR.finalize``); written once (in the repository, so
    that it is committed before any prediction)."""
    package = G.Package(arguments.package)
    data = arguments.reference.read_bytes()
    reference = json.loads(data)
    items = json.loads((package.directory / "agent" / "baea_items.json").read_text(encoding="utf-8"))
    if items.get("reference_sha256") != hashlib.sha256(data).hexdigest():
        raise AR.ReferenceError("the expert check was drawn on another reference")
    events = [json.loads(line) for line in (package.directory / "agent" / "baea_events.jsonl").read_text(encoding="utf-8").splitlines()
              if line.strip()]
    gate = json.loads(arguments.gate.read_text(encoding="utf-8"))["gate"]
    if gate.get("result") != "PASSED":
        raise AR.ReferenceError("the reference gate did not pass: no final reference")
    if arguments.out.exists():
        raise AR.ReferenceError(f"{arguments.out}: a final reference is written once")
    out = AR.finalize(reference, items, events, gate=gate)
    sha = _write(arguments.out, out)
    print(json.dumps({"final_reference": str(arguments.out), "sha256": sha, "corrections": out["expert_check"]["corrections"]},
                     ensure_ascii=False))
    return 0


def serve_baea(arguments) -> int:
    from coprepan import baea  # noqa: PLC0415
    package = G.Package(arguments.package)
    reference = json.loads(arguments.reference.read_text(encoding="utf-8"))
    server = baea.make_server(package, reference, port=arguments.port)
    print(f"BAEA for package {package.package_id} at http://127.0.0.1:{server.server_address[1]}/ (Ctrl+C to stop)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("packets")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--cases")
    p.add_argument("--format", choices=("v1", "v2"), default="v2")
    p = sub.add_parser("ingest")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--annotation", nargs="+", required=True)
    p = sub.add_parser("triage")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--format", choices=("v1", "v2"), default="v2")
    p = sub.add_parser("resolve")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model-a", default="claude-opus-5-5")
    p.add_argument("--model-b", default="claude-sonnet-5-5")
    p.add_argument("--model-adjudicator", default="claude-opus-5-5")
    p = sub.add_parser("expert-check")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--n-random", type=int, default=20)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--strata", type=Path)
    p = sub.add_parser("finalize")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--gate", type=Path, required=True, help="the expert-check result record (its gate must be PASSED)")
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("serve-baea")
    p.add_argument("--package", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--port", type=int, default=8767)
    arguments = parser.parse_args(argv)
    try:
        return {"packets": packets, "ingest": ingest, "triage": triage, "resolve": resolve, "expert-check": expert_check,
                "finalize": finalize, "serve-baea": serve_baea}[arguments.command](arguments)
    except (AR.ReferenceError, G.GoldError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
