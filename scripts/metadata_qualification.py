"""Metadata qualification (CPD-0052, design ``METADATA_QUALIFICATION_DESIGN_2026-12-04.md``). Offline; packets never carry a layer's
output; the layers are compared only with sealed, committed references.

    python scripts/metadata_qualification.py packets   --runtime <ws> --holdout <holdout package> --out-dir <metadata package>
    python scripts/metadata_qualification.py reuse     --runtime <ws> --holdout <holdout package> --out-dir <metadata package>
    python scripts/metadata_qualification.py table     --out-dir <metadata package>
    python scripts/metadata_qualification.py check     --out-dir <metadata package>
    python scripts/metadata_qualification.py bundles   --out-dir <metadata package>
    python scripts/metadata_qualification.py reference --out-dir <metadata package> --out <references.json>
    python scripts/metadata_qualification.py expert-draw --out-dir <metadata package> --reference <references.json> --out <items.json>
    python scripts/metadata_qualification.py score     --out-dir <metadata package> --sealed <sealed.json> --runtime <ws> --out <result.json>

The metadata package (outside the repository: publisher text) holds ``inputs/`` (M2 packets), ``reuse_inputs/`` (M3 pairs),
``table_input.md`` (M1), the annotators' answers under ``answers/``, ``reuse_answers/``, ``table_answers/``, adjudications under
``decisions/``, and the reuse strata's machine classes in ``sealed/reuse_key.json`` (never in an input).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import core_pipeline, extraction as E, pack, text_reuse  # noqa: E402

V = REPOSITORY / "docs" / "intake" / "validation"
M_INSTR, R_INSTR, T_INSTR = V / "AGENT_ANNOTATOR_METADATA_1.md", V / "AGENT_ANNOTATOR_REUSE_1.md", V / "AGENT_REVIEWER_SECTION_MAP_1.md"
SECTION_MAP = REPOSITORY / "config" / "taxonomy" / "section-map_1.json"
MEDIATOPIC = REPOSITORY / "config" / "taxonomy" / "iptc-mediatopic_2026-09-30.json"
SEED = 20261204
_LD = re.compile(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', re.S | re.I)
_META = re.compile(r"<meta\b[^>]*>", re.I)
_ATTR = re.compile(r'(\w[\w:-]*)\s*=\s*("([^"]*)"|\'([^\']*)\')', re.S)
_META_KEYS = re.compile(r"(section|genre|author|keyword|og:type|og:site_name|article:|parsely|dc\.|sailthru|news_keywords|category|tag)", re.I)
REUSE_CLASSES = ("exact", "near_identical", "contained", "shared_source_partial", "topical_only", "unrelated")
AI_VALUES = ("generated", "assisted", "translated", "unclear", "none_declared")
ROLES = ("credited", "co_credited", "material_source", "quoted_only")
USES = ("verbatim_declared", "edited_declared", "material_used_declared", "not_stated")


def _write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def _strip(node, depth=0):
    """JSON-LD as evidence: every articleBody removed, long strings cut, long lists shortened."""
    if isinstance(node, dict):
        return {k: ("[article body removed]" if k == "articleBody" else _strip(v, depth + 1)) for k, v in node.items()}
    if isinstance(node, list):
        return [_strip(v, depth + 1) for v in node[:25]] + (["[… list shortened]"] if len(node) > 25 else [])
    if isinstance(node, str) and len(node) > 300:
        return node[:300] + "…"
    return node


def raw_pages(runtime: Path, wanted: set[str]):
    import study_content_quality as S  # noqa: PLC0415

    for record, path, entry in S.pages(core_pipeline.Workspace(runtime), include_holdout=True):
        if record["fetch_id"] in wanted:
            stored = pack.read_fetch_record(path, entry)
            body = pack.read_body(path, entry)
            try:
                html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                                    E.declared_charset_of(stored["response"]["headers"]))
            except E.ContentDecodingError:
                html = ""
            yield record, stored, body, html


def packet_text(case: dict, html: str) -> str:
    ld = []
    for block in _LD.findall(html):
        try:
            ld.append(_strip(json.loads(block.strip())))
        except ValueError:
            continue
    metas = []
    for tag in _META.findall(html):
        attrs = {m.group(1).lower(): (m.group(3) if m.group(3) is not None else m.group(4)) for m in _ATTR.finditer(tag)}
        key = attrs.get("name") or attrs.get("property") or attrs.get("itemprop")
        if key and attrs.get("content") and _META_KEYS.search(key):
            metas.append(f"{key}: {attrs['content'][:200]}")
    lines = ["# metadata packet agent-reference-metadata-packet/v1", f"case_id: {case['case_id']}", f"outlet_id: {case['outlet_id']}",
             f"url: {case['url']}", "", "## JSON-LD (article bodies removed)", "",
             json.dumps(ld, ensure_ascii=False, indent=1) if ld else "none", "", "## meta statements", ""] + (metas or ["none"]) + [
             "", f"## text view: {len(case['view']['segments'])} segments, one per line: i | tag | flags | link% | text", ""]
    for s in case["view"]["segments"]:
        flat = re.sub(r"\s+", " ", s["text"]).strip()
        lines.append(f"{s['i']}|{s['tag']}|{','.join(s['flags'])}|{round(100 * (s['link_share'] or 0))}|{flat}")
    return "\n".join(lines) + "\n"


def _cases(holdout: Path) -> dict[str, dict]:
    out = {}
    for path in sorted((holdout / "cases").glob("H*/case.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        out[case["case_id"]] = case
    return out


def packets(arguments) -> int:
    holdout, out_dir = Path(arguments.holdout), Path(arguments.out_dir)
    cases = _cases(holdout)
    freeze = json.loads((V / "METADATA_QUALIFICATION_FREEZE_2026-12-04.json").read_text(encoding="utf-8"))
    ids = sorted(c["fetch_id"] for c in cases.values())
    if hashlib.sha256("\n".join(ids).encode("ascii")).hexdigest() != freeze["cases"]["fetch_ids_sha256"]:
        raise SystemExit("the primary cases are not the frozen ones")
    by_fetch = {c["fetch_id"]: cid for cid, c in cases.items()}
    instructions = M_INSTR.read_text(encoding="utf-8")
    written = {}
    for record, _, _, html in raw_pages(Path(arguments.runtime), set(by_fetch)):
        cid = by_fetch[record["fetch_id"]]
        text = instructions.rstrip() + "\n\n---\n\n" + packet_text(cases[cid], html)
        path = out_dir / "inputs" / f"{cid}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        written[cid] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    _write(out_dir / "inputs.json", {"schema": "metadata-inputs/v1", "instructions_sha256": hashlib.sha256(M_INSTR.read_bytes()).hexdigest(),
                                     "inputs": dict(sorted(written.items()))})
    print(json.dumps({"inputs": len(written), "missing": sorted(set(cases) - set(written))}))
    return 0


def reuse(arguments) -> int:
    """M3: pairs with a primary holdout case on one side. Partners: the other pages of the holdout runs (never read by
    development) and the development pages -- never the reserve. Strata S1-S5 (design §3), seeded; machine classes sealed."""
    from coprepan.extraction_body import ARTICLE_4_2  # noqa: PLC0415
    from coprepan.validation_holdout import holdout_runs  # noqa: PLC0415

    def body_of(path, entry):
        stored = pack.read_fetch_record(path, entry)
        rec = ARTICLE_4_2.run(pack.read_body(path, entry), body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored)).record
        return E.body_text(rec["blocks"]) if rec["outcome"] == E.OUTCOME_EXTRACTED else None

    holdout, out_dir = Path(arguments.holdout), Path(arguments.out_dir)
    design = json.loads((holdout / "sealed" / "design.json").read_text(encoding="utf-8"))
    primary = {c["fetch_id"]: c["case_id"] for c in design["cases"]}
    reserve = {d["fetch_id"] for d in design["reserve"]["documents"]}
    development = set(json.loads((V / "development_population_2026-11-16.json").read_text(encoding="utf-8"))["fetch_ids"])
    import study_content_quality as S  # noqa: PLC0415

    runs = frozenset(iter(holdout_runs()))          # the listed holdout runs (iteration gives the listed ids only)
    docs = {}
    for record, path, entry in S.pages(core_pipeline.Workspace(arguments.runtime), include_holdout=True):
        fid = record["fetch_id"]
        if fid in reserve or not (fid in development or record["run_id"] in runs):
            continue
        text = body_of(path, entry)
        if text is None:
            continue
        docs[fid] = {"document_id": fid, "outlet_id": record["outlet_id"], "body_text": text, "fetched_at": record["fetch_started_at"],
                     "published": None, "day": record["fetch_started_at"][:10]}
    index = text_reuse.ReuseIndex(version=text_reuse.VERSION_2)
    relations = []
    for d in sorted(docs.values(), key=lambda d: (d["fetched_at"], d["document_id"])):
        relations += index.add(d["document_id"], outlet_id=d["outlet_id"], body_text=d["body_text"], fetched_at=d["fetched_at"])
    rng = random.Random(SEED)
    strata = defaultdict(list)
    for r in relations:
        if r["document_id"] in primary or r["target_document_id"] in primary:
            strata[{"exact": "S1_exact", "near_identical": "S2_near_identical", "contained": "S3_contained"}[r["text_match"]]].append(
                (r["document_id"], r["target_document_id"], r["text_match"], r["containment"]))
    related = {frozenset(p[:2]) for v in strata.values() for p in v}
    # S4: the highest containment below the threshold (>= 0.3) of each primary case with any indexed document
    near, same_day = [], []
    shingles = {fid: text_reuse.shingles(text_reuse.words(d["body_text"])) for fid, d in docs.items()}
    for fid in sorted(primary):
        if fid not in docs or not shingles[fid]:
            continue
        best = None
        for other, sh in shingles.items():
            if other == fid or not sh or frozenset((fid, other)) in related:
                continue
            common = len(shingles[fid] & sh)
            if not common:
                if docs[other]["outlet_id"] == docs[fid]["outlet_id"] and docs[other]["day"] == docs[fid]["day"]:
                    same_day.append((fid, other, "none", [0.0, 0.0]))
                continue
            c = max(common / len(shingles[fid]), common / len(sh))
            if 0.3 <= c < text_reuse.MIN_CONTAINMENT and (best is None or c > best[1]):
                best = (other, c)
        if best:
            near.append((fid, best[0], "below_threshold", [round(best[1], 4)]))
    strata["S4_high_overlap_below_threshold"] = sorted(near, key=lambda p: -p[3][0])
    strata["S5_same_outlet_day_no_overlap"] = same_day
    size = {"S1_exact": 10, "S2_near_identical": 10, "S3_contained": 10, "S4_high_overlap_below_threshold": 10, "S5_same_outlet_day_no_overlap": 6}
    pairs, key = [], {}
    for name in sorted(size):
        found = sorted(strata.get(name, []))
        rng.shuffle(found)
        seen = set()
        for a, b, cls, cont in found:
            if len([p for p in pairs if p["stratum"] == name]) >= size[name]:
                break
            if frozenset((a, b)) in seen:
                continue
            seen.add(frozenset((a, b)))
            pid = f"P{len(pairs) + 1:03d}"
            pairs.append({"pair_id": pid, "stratum": name, "first": a, "second": b})
            key[pid] = {"stratum": name, "machine": cls, "containment": cont}
    instructions = R_INSTR.read_text(encoding="utf-8")
    for p in pairs:
        a, b = docs[p["first"]], docs[p["second"]]
        text = (instructions.rstrip() + "\n\n---\n\n" + f"# pair agent-reference-reuse-packet/v1\npair_id: {p['pair_id']}\n\n"
                f"## first text — outlet {a['outlet_id']}, fetched {a['day']}\n\n{a['body_text']}\n\n"
                f"## second text — outlet {b['outlet_id']}, fetched {b['day']}\n\n{b['body_text']}\n")
        path = out_dir / "reuse_inputs" / f"{p['pair_id']}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    _write(out_dir / "reuse_pairs.json", {"schema": "metadata-reuse-pairs/v1", "pairs": [{k: v for k, v in p.items()} for p in pairs],
                                          "available": {k: len(v) for k, v in strata.items()}, "indexed_documents": len(docs)})
    _write(out_dir / "sealed" / "reuse_key.json", key)
    print(json.dumps({"pairs": len(pairs), "by_stratum": Counter(p["stratum"] for p in pairs), "available": {k: len(v) for k, v in strata.items()}}))
    return 0


def table(arguments) -> int:
    """M1: one line per entry of section-map/1, the table's semantics, its notes and the referenced IPTC topics."""
    smap = json.loads(SECTION_MAP.read_text(encoding="utf-8"))
    vocab = json.loads(MEDIATOPIC.read_text(encoding="utf-8"))
    # the pinned extract (coprepan-iptc-extract/v1): concepts with qcode, label_en, label_es, broader
    labels = {c["qcode"].replace("medtop:", ""): f"{c['label_en']} / {c['label_es']}"
              + (f" (broader: {', '.join(c['broader'])})" if c.get("broader") else "") for c in vocab["concepts"]}
    entries = {}
    for label, targets in smap["topics"].items():
        entries[f"topic::{label}"] = {"kind": "topic", "label": label, "maps_to": targets}
    for scope, names in smap["scopes"].items():
        for name in names:
            entries[f"scope::{name}"] = {"kind": "scope", "label": name, "maps_to": scope}
    for name, code in smap["country_labels"].items():
        entries[f"country::{name}"] = {"kind": "country_label", "label": name, "maps_to": code}
    for outlet, mapping in smap["outlet_scopes"].items():
        for name, scope in mapping.items():
            entries[f"outlet_scope::{outlet}::{name}"] = {"kind": "outlet_scope", "outlet": outlet, "label": name, "maps_to": scope}
    for genre, names in smap["genre_placements"].items():
        for name in names:
            entries[f"genre::{name}"] = {"kind": "genre_placement", "label": name, "maps_to": genre}
    for reason, names in smap["not_mapped"].items():
        for name in names:
            entries[f"not_mapped::{name}"] = {"kind": "not_mapped", "label": name, "reason": reason}
    codes = sorted({t[0].replace("medtop:", "") for v in smap["topics"].values() for t in v})
    text = (T_INSTR.read_text(encoding="utf-8").rstrip() + "\n\n---\n\n# section-map/1: what a mapping says\n\n" + smap["what_a_mapping_says"]
            + "\n\n## notes\n\n" + json.dumps(smap["notes"], ensure_ascii=False, indent=1)
            + "\n\n## IPTC Media Topics referenced\n\n" + "\n".join(f"medtop:{c} — {labels.get(c, '(label not in the extract)')}" for c in codes)
            + "\n\n## entries (id | what it says)\n\n" + "\n".join(f"{eid} | {json.dumps({k: v for k, v in e.items() if k != 'label'}, ensure_ascii=False)}"
                                                               for eid, e in sorted(entries.items())) + "\n")
    out_dir = Path(arguments.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "table_input.md").write_text(text, encoding="utf-8", newline="\n")
    _write(out_dir / "table_entries.json", entries)
    print(json.dumps({"entries": len(entries), "codes": len(codes), "labelled": sum(c in labels for c in codes)}))
    return 0


# --- answers ----------------------------------------------------------------------------------------------------------


def _load(directory: Path) -> dict:
    out = defaultdict(dict)
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        key = data.get("case_id") or data.get("pair_id") or "table"
        out[key][data.get("annotator") or data.get("reviewer")] = data
    return out


def check_m2(data) -> list[str]:
    p = []
    if data.get("schema") != "agent-reference-metadata/v1":
        p.append("schema")
    if not isinstance(data.get("sections"), list) or not isinstance(data.get("types"), list):
        p.append("sections/types")
    ai = data.get("ai") or {}
    if ai.get("value") not in AI_VALUES or not set(ai.get("components") or []) <= {"summary", "audio", "image"}:
        p.append("ai")
    for a in data.get("agencies") or []:
        if a.get("role") not in ROLES or a.get("use") not in USES or not a.get("agency"):
            p.append("agencies")
    return p


def check(arguments) -> int:
    out_dir = Path(arguments.out_dir)
    m2, m3, m1 = _load(out_dir / "answers"), _load(out_dir / "reuse_answers"), _load(out_dir / "table_answers")
    bad = {f"{k}_{r}": check_m2(v) for k, roles in m2.items() for r, v in roles.items() if check_m2(v)}
    bad.update({f"{k}_{r}": ["class"] for k, roles in m3.items() for r, v in roles.items()
                if v.get("class") not in REUSE_CLASSES or v.get("same_text") not in ("yes", "no")})
    entries = json.loads((out_dir / "table_entries.json").read_text(encoding="utf-8")) if (out_dir / "table_entries.json").exists() else {}
    for r, v in m1.get("table", {}).items():
        missing = set(entries) - set(v.get("entries", {}))
        if missing:
            bad[f"table_{r}"] = [f"{len(missing)} entries unanswered"]
    inputs = sorted(p.stem for p in (out_dir / "inputs").glob("*.md"))
    pairs = sorted(p.stem for p in (out_dir / "reuse_inputs").glob("*.md"))
    print(json.dumps({"m2_missing": [f"{c}_{r}" for c in inputs for r in "AB" if r not in m2.get(c, {})],
                      "m3_missing": [f"{c}_{r}" for c in pairs for r in "AB" if r not in m3.get(c, {})],
                      "m1_reviewers": sorted(m1.get("table", {})), "invalid": bad}, indent=1))
    return 0 if not bad else 1


def _m2_view(d) -> dict:
    return {"Q-SEC": sorted(s.strip().lower() for s in d["sections"]), "Q-TYPE": sorted(d["types"]), "Q-GENRE": str(d.get("genre", "none")).strip().lower(),
            "Q-AI": [d["ai"]["value"], sorted(d["ai"].get("components") or [])],
            "Q-AGENCY": sorted([a["agency"].lower(), a["role"], a["use"]] for a in d.get("agencies") or [])}


def bundles(arguments) -> int:
    out_dir = Path(arguments.out_dir)
    made = Counter()
    m2 = _load(out_dir / "answers")
    for cid, roles in sorted(m2.items()):
        a, b = _m2_view(roles["A"]), _m2_view(roles["B"])
        diff = [q for q in a if a[q] != b[q]]
        if not diff:
            continue
        text = (M_INSTR.read_text(encoding="utf-8") + "\n\n---\n\n" + (out_dir / "inputs" / f"{cid}.md").read_text(encoding="utf-8").split("\n---\n", 1)[-1]
                + f"\n---\n\n# Decide the questions on which the annotators differ: {', '.join(diff)}\n\nA: "
                + json.dumps(roles["A"], ensure_ascii=False) + "\nB: " + json.dumps(roles["B"], ensure_ascii=False) + "\n")
        (out_dir / "bundles").mkdir(exist_ok=True)
        (out_dir / "bundles" / f"{cid}.md").write_text(text, encoding="utf-8", newline="\n")
        made["m2"] += 1
    for pid, roles in sorted(_load(out_dir / "reuse_answers").items()):
        if roles["A"]["class"] == roles["B"]["class"]:
            continue
        text = ((out_dir / "reuse_inputs" / f"{pid}.md").read_text(encoding="utf-8") + "\n---\n\n# The two answers (decide the class)\n\nA: "
                + json.dumps(roles["A"], ensure_ascii=False) + "\nB: " + json.dumps(roles["B"], ensure_ascii=False) + "\n")
        (out_dir / "bundles").mkdir(exist_ok=True)
        (out_dir / "bundles" / f"{pid}.md").write_text(text, encoding="utf-8", newline="\n")
        made["m3"] += 1
    table_answers = _load(out_dir / "table_answers").get("table", {})
    if {"A", "B"} <= set(table_answers):
        good = ("correct", "defensible")
        differing = {e: {"A": table_answers["A"]["entries"][e], "B": table_answers["B"]["entries"][e]}
                     for e in table_answers["A"]["entries"] if (table_answers["A"]["entries"][e]["class"] in good)
                     != (table_answers["B"]["entries"].get(e, {}).get("class") in good)}
        head = (out_dir / "table_input.md").read_text(encoding="utf-8").split("## entries")[0]
        (out_dir / "bundles").mkdir(exist_ok=True)
        (out_dir / "bundles" / "TABLE.md").write_text(head + "\n## entries to decide, with both reviewers' answers\n\n"
                                                      + json.dumps(differing, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        made["m1_entries"] = len(differing)
    print(json.dumps(made))
    return 0


def reference(arguments) -> int:
    out_dir = Path(arguments.out_dir)
    dec = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (out_dir / "decisions").glob("*.json")} if (out_dir / "decisions").exists() else {}
    m2 = {}
    for cid, roles in sorted(_load(out_dir / "answers").items()):
        a, b = _m2_view(roles["A"]), _m2_view(roles["B"])
        ref, basis = dict(a), {q: "agreed" for q in a}
        for q in a:
            if a[q] != b[q]:
                d = dec.get(cid)
                if d is None or q not in d.get("answers", {}):
                    raise SystemExit(f"{cid} {q}: no adjudication")
                ref[q] = _m2_view({**roles["A"], **_decision_fields(q, d["answers"][q])})[q]
                basis[q] = "adjudicated"
        m2[cid] = {"answers": ref, "basis": basis}
    m3 = {}
    for pid, roles in sorted(_load(out_dir / "reuse_answers").items()):
        if roles["A"]["class"] == roles["B"]["class"]:
            m3[pid] = {"class": roles["A"]["class"], "same_text": roles["A"]["same_text"], "basis": "agreed"}
        else:
            d = dec.get(pid) or {}
            if d.get("class") not in REUSE_CLASSES:
                raise SystemExit(f"{pid}: no adjudication")
            m3[pid] = {"class": d["class"], "same_text": d["same_text"], "basis": "adjudicated"}
    m1 = {}
    table_answers = _load(out_dir / "table_answers").get("table", {})
    if {"A", "B"} <= set(table_answers):
        good = ("correct", "defensible")
        tdec = (dec.get("TABLE") or {}).get("entries", {})
        for e, a in table_answers["A"]["entries"].items():
            b = table_answers["B"]["entries"].get(e, {})
            if (a["class"] in good) == (b.get("class") in good):
                m1[e] = {"class": a["class"] if a["class"] == b.get("class") else ("defensible" if a["class"] in good else "incorrect"
                                                                                  if "incorrect" in (a["class"], b.get("class")) else "unsure"),
                         "correction": a.get("correction") or b.get("correction"), "basis": "agreed"}
            else:
                if e not in tdec:
                    raise SystemExit(f"table {e}: no adjudication")
                m1[e] = {**tdec[e], "basis": "adjudicated"}
    ref = {"schema": "metadata-reference/v1", "state": "AGENT_REFERENCE_NOT_YET_EXPERT_CHECKED", "m1": m1, "m2": m2, "m3": m3,
           "counts": {"m1": dict(Counter(v["class"] for v in m1.values())), "m2_cases": len(m2), "m3": dict(Counter(v["class"] for v in m3.values()))}}
    _write(Path(arguments.out), ref)
    print(json.dumps(ref["counts"]))
    return 0


def _decision_fields(question, value):
    if question == "Q-AI":
        return {"ai": value if isinstance(value, dict) else {"value": value[0], "components": value[1]}}
    return {{"Q-SEC": "sections", "Q-TYPE": "types", "Q-GENRE": "genre", "Q-AGENCY": "agencies"}[question]: value}


def expert_draw(arguments) -> int:
    ref = json.loads(Path(arguments.reference).read_text(encoding="utf-8"))
    rng = random.Random(SEED)
    clear = sorted(c for c, v in ref["m2"].items() if all(b == "agreed" for b in v["basis"].values()))
    m2_random = sorted(rng.sample(clear, min(20, len(clear))))
    m2_targeted = sorted(c for c, v in ref["m2"].items() if c not in m2_random and any(b == "adjudicated" for b in v["basis"].values())
                         and (v["answers"]["Q-AI"][0] != "none_declared" or v["answers"]["Q-AGENCY"]))
    correct = sorted(e for e, v in ref["m1"].items() if v["class"] == "correct")
    m1_random = sorted(random.Random(SEED + 1).sample(correct, min(10, len(correct))))
    m1_targeted = sorted(e for e, v in ref["m1"].items() if v["class"] in ("incorrect", "unsure"))
    m3_random = sorted(random.Random(SEED + 2).sample(sorted(ref["m3"]), min(10, len(ref["m3"]))))
    items = ([{"item_id": f"m2-{c}", "component": "M2", "part": "random_control", "case_id": c, "agent_answer": ref["m2"][c]["answers"]} for c in m2_random]
             + [{"item_id": f"m2-{c}", "component": "M2", "part": "targeted_audit", "case_id": c, "agent_answer": ref["m2"][c]["answers"]} for c in m2_targeted]
             + [{"item_id": f"m1-{e}", "component": "M1", "part": "random_control", "entry": e, "agent_answer": ref["m1"][e]} for e in m1_random]
             + [{"item_id": f"m1-{e}", "component": "M1", "part": "targeted_audit", "entry": e, "agent_answer": ref["m1"][e]} for e in m1_targeted]
             + [{"item_id": f"m3-{p}", "component": "M3", "part": "random_control", "pair_id": p, "agent_answer": ref["m3"][p]} for p in m3_random])
    _write(Path(arguments.out), {"schema": "metadata-expert-check/v1", "seed": SEED, "items": items,
                                 "gates": {"M2": "0 material errors (Q-SEC, Q-AI, Q-AGENCY corrected) among the random 20",
                                           "M1": "none of the random 10 correct entries corrected",
                                           "M3": "0 corrections between same-text and not-same-text among the random 10"}})
    print(json.dumps(Counter(f"{i['component']}:{i['part']}" for i in items)))
    return 0


def seal(arguments) -> int:
    """The references with the operator's answers: a confirmed item stays; a corrected one is marked ``expert_corrected`` with the
    operator's note (an M2 correction is applied from ``--corrections`` when given as structured answers, otherwise the case is
    left out of the comparison and listed). Each component's gate is decided on its own (design §5)."""
    ref = json.loads(Path(arguments.reference).read_text(encoding="utf-8"))
    answers = json.loads(Path(arguments.answers).read_text(encoding="utf-8"))["items"]
    structured = json.loads(Path(arguments.corrections).read_text(encoding="utf-8")) if arguments.corrections else {}
    gates = {"M1": 0, "M2": 0, "M3": 0}
    corrections = []
    for a in answers:
        if a["expert_answer"] == "confirm":
            continue
        comp = a["component"]
        if comp == "M3":
            old = ref["m3"][a["pair_id"]]
            new_same = "yes" if a["expert_answer"] in ("exact", "near_identical", "contained") else "no"
            if a["part"] == "random_control" and new_same != old["same_text"]:
                gates["M3"] += 1
            ref["m3"][a["pair_id"]] = {"class": a["expert_answer"], "same_text": new_same, "basis": "expert_corrected"}
        elif comp == "M1":
            if a["part"] == "random_control":
                gates["M1"] += 1
            ref["m1"][a["entry"]] = {**ref["m1"][a["entry"]], "basis": "expert_corrected", "expert_note": a.get("note", "")}
        else:
            cid = a["case_id"]
            if a["part"] == "random_control":
                gates["M2"] += 1    # a corrected answer to Q-SEC, Q-AI or Q-AGENCY; the note says which (read when sealing)
            if cid in structured:
                ref["m2"][cid]["answers"].update(structured[cid])
                ref["m2"][cid]["basis"] = {q: "expert_corrected" if q in structured[cid] else b for q, b in ref["m2"][cid]["basis"].items()}
            else:
                ref["m2"][cid]["excluded"] = "expert correction without a structured answer: " + a.get("note", "")
        corrections.append({k: a.get(k) for k in ("item_id", "component", "part", "expert_answer", "note")})
    ref["state"] = "SEALED_AFTER_EXPERT_CHECK"
    ref["expert_check"] = {"corrections": corrections,
                           "gates": {k: ("PASSED" if v == 0 else f"FAILED ({v} material in the random control)") for k, v in gates.items()}}
    _write(Path(arguments.out), ref)
    print(json.dumps(ref["expert_check"]["gates"]))
    return 0


def _tracked_and_clean(path: Path) -> bool:
    rel = path.resolve().relative_to(REPOSITORY.resolve()).as_posix()
    listed = subprocess.run(["git", "-C", str(REPOSITORY), "ls-files", "--error-unmatch", rel], capture_output=True)
    dirty = subprocess.run(["git", "-C", str(REPOSITORY), "diff", "--quiet", "HEAD", "--", rel])
    return listed.returncode == 0 and dirty.returncode == 0


def _norm(label: str) -> str:
    import unicodedata  # noqa: PLC0415
    folded = "".join(c for c in unicodedata.normalize("NFKD", label) if not unicodedata.combining(c)).lower()
    return re.sub(r"[-_\s]+", " ", folded).strip()


def _outcome(given: bool, correct: bool, ref_has: bool) -> str:
    """One question of one case: what the layer gives against what the reference holds."""
    if given:
        return "agree" if correct else ("ref_none" if not ref_has else "disagree")
    return "layer_none" if ref_has else "agree_none"


def compare_case(ref: dict, layers: dict, publisher: dict, smap, *, outlet_id: str = "", country_id: str = "",
                 wrong_entries: frozenset = frozenset()) -> dict:
    """One case: each question's outcome, the layers against the sealed reference (design §3-§4).

    A question's value is ``{"status", "given", "correct", "ref_has"}``: *given* the layer states a value (a known value, whose
    correctness is the precision-type figure), *ref_has* the reference holds one (coverage). ``wrong_entries`` are the entries of
    section-map/1 the table review judged incorrect."""
    from coprepan import editorial_metadata as M, provenance as P  # noqa: PLC0415

    answers = ref["answers"]

    def row(given, correct, ref_has, status=None):
        return {"status": status or _outcome(given, correct, ref_has), "given": bool(given), "correct": bool(given and correct),
                "ref_has": bool(ref_has)}

    out = {}
    # Q-SEC: the label the layer uses is the first source in its order of precedence (JSON-LD, meta, breadcrumb, address)
    known = set(smap.topics) | set(smap.scope_of) | set(smap.placement_of) | set(smap.country_of) | set(smap.outlet_scopes.get(outlet_id, {}))
    sources = M._sources(publisher, known)
    labels = {_norm(part) for s in answers["Q-SEC"] for part in [s, *s.split(">")] if _norm(part)}
    primary = {_norm(part) for part in [sources[0][1], *sources[0][1].split(">")] if _norm(part)} if sources else set()
    out["Q-SEC"] = row(sources, primary & labels, labels)
    # Q-TYPE
    types, stated = set(publisher.get("article_types") or []), set(answers["Q-TYPE"])
    status = None if not types else "agree" if types == stated else "subset" if types <= stated else "disagree"
    out["Q-TYPE"] = row(types, types <= stated, stated, status)
    # Q-GENRE: a genre the layer reads from a schema.org subtype must rest on a type the page states; one read from a genre
    # property must be the stated genre
    genre = layers.get("genre-declared/1", {})
    given = genre.get("value_state") == "known"
    stated_genre = "" if answers["Q-GENRE"] in ("none", "") else _norm(answers["Q-GENRE"])
    basis = genre.get("basis") or []
    supported = all((b["value"] in stated) if b["basis"] == "json_ld_type" else (_norm(b["value"]) in stated_genre) for b in basis)
    by_type_only = given and all(b["basis"] == "json_ld_type" for b in basis)
    status = "agree" if given and supported else "disagree" if given else None
    out["Q-GENRE"] = row(given, supported, stated_genre or by_type_only, status)
    # Q-AI: the value for the text and the declared components; unknown is none_declared, never "human"
    ai = layers.get("ai-disclosure/1", {})
    value = ai.get("value") if ai.get("value_state") == "known" else "none_declared"
    components = sorted((ai.get("attributes") or {}).get("components") or [])
    want, want_components = answers["Q-AI"][0], sorted(answers["Q-AI"][1])
    out["Q-AI"] = row(value != "none_declared" or components, value == want and components == want_components,
                      want != "none_declared" or want_components)
    # Q-AGENCY: which agencies are credited (a quoted source is no credit), then each one's role and declared use
    agency = layers.get("agency-credit/3", {})
    given_agencies = set(agency.get("value") or []) if agency.get("value_state") == "known" else set()
    stated_agencies = {("unspecified" if a[0] in ("agencias", "agencies") else a[0]): (a[1], a[2])
                       for a in answers["Q-AGENCY"] if a[1] != "quoted_only"}
    out["Q-AGENCY"] = row(given_agencies, given_agencies == set(stated_agencies), stated_agencies)
    evidence = (agency.get("attributes") or {}).get("evidence") or []
    both = sorted(given_agencies & set(stated_agencies))
    roles = {a: {e["role"] for e in evidence if a in e["agencies"]} for a in both}
    uses = {a: min((e["use_declared"] for e in evidence if a in e["agencies"]), key=P.AGENCY_USE_DECLARED.index, default="not_stated")
            for a in both}
    for name, correct in (("Q-AGENCY-role", all(stated_agencies[a][0] in roles[a] for a in both)),
                          ("Q-AGENCY-use", all(stated_agencies[a][1] == uses[a] for a in both))):
        out[name] = row(both, correct, both, None if both else "n/a")
    # the mapped layers as a chain: each reference label through section-map/1 alone; the layer's value must be among them
    expected = {"section-iptc/1": set(), "editorial-scope/1": set(), "genre-placement/1": set()}
    for label in answers["Q-SEC"]:
        classified = M.classify({"sections": [{"value": label, "basis": "json_ld_articleSection"}]}, outlet_id=outlet_id,
                                country_id=country_id, section_map=smap)
        for layer_id, found in expected.items():
            value = classified[layer_id].get("value")
            found.update(value if isinstance(value, list) else [value] if value else [])
    for layer_id, found in expected.items():
        item = layers.get(layer_id, {})
        got = item.get("value") if item.get("value_state") == "known" else None
        got = set(got if isinstance(got, list) else [got] if got else [])
        used = [c["label"] for c in (item.get("attributes") or {}).get("concepts") or []] + [b.get("label") or b.get("value")
                                                                                            for b in item.get("basis") or []]
        entries = {f"{kind}::{M.fold(str(u))}" for u in used if u for kind in ("topic", "scope", "country", "genre")}
        entries |= {f"outlet_scope::{outlet_id}::{M.fold(str(u))}" for u in used if u}
        status = "table_error" if got and entries & wrong_entries else None
        out[layer_id] = row(got, got <= found and status is None, found, status)
    return out


def _wilson(k: int, n: int):
    from coprepan.survey_stats import _wilson as interval  # noqa: PLC0415

    return interval(k / n, n) if n else None


def summarise_metadata(rows: dict) -> dict:
    """Per question: the outcomes, the precision of the known values and the coverage of the reference's values, apart."""
    summary = {}
    for q in sorted({q for r in rows.values() for q in r}):
        values = [(c, r[q]) for c, r in rows.items() if r[q]["status"] != "n/a"]
        given = [v for _, v in values if v["given"]]
        held = [v for _, v in values if v["ref_has"]]
        k, covered = sum(v["correct"] for v in given), sum(v["correct"] for v in held)
        summary[q] = {"cases": len(values), "outcomes": dict(Counter(v["status"] for _, v in values)),
                      "known_values": {"given": len(given), "correct": k, "share": round(k / len(given), 4) if given else None,
                                       "wilson95": _wilson(k, len(given))},
                      "coverage": {"reference_has": len(held), "given_and_correct": covered,
                                   "share": round(covered / len(held), 4) if held else None, "wilson95": _wilson(covered, len(held))},
                      "errors": sorted(c for c, v in values if v["status"] in ("disagree", "ref_none", "table_error", "layer_none"))}
    return summary


def score(arguments) -> int:
    """Each layer against the sealed reference (design §4). Refused before the sealed reference is committed."""
    from coprepan import editorial_metadata as M, enrichment, provenance as P  # noqa: PLC0415
    from coprepan.extraction_body import ARTICLE_4_2  # noqa: PLC0415

    sealed_path = Path(arguments.sealed)
    sealed = json.loads(sealed_path.read_text(encoding="utf-8"))
    if sealed.get("state") not in ("SEALED_AFTER_EXPERT_CHECK", "SEALED_AFTER_AUTONOMOUS_CONTROL"):
        raise SystemExit("the metadata reference is not sealed after its control")
    if not _tracked_and_clean(sealed_path):
        raise SystemExit("the sealed reference must be committed before any comparison")
    out_dir = Path(arguments.out_dir)
    holdout = json.loads((Path(arguments.holdout) / "sealed" / "design.json").read_text(encoding="utf-8"))
    cases = {c["fetch_id"]: c for c in holdout["cases"]}
    reserve = {d["fetch_id"] for d in holdout["reserve"]["documents"]}
    outlets = {c["outlet_id"] for c in cases.values()}
    development = set(json.loads((V / "development_population_2026-11-16.json").read_text(encoding="utf-8"))["fetch_ids"])
    from coprepan.validation_holdout import holdout_runs  # noqa: PLC0415
    import study_content_quality as S  # noqa: PLC0415

    runs = frozenset(iter(holdout_runs()))
    smap = M.load_section_map()
    statements, mine = [], {}
    for record, path, entry in S.pages(core_pipeline.Workspace(arguments.runtime), include_holdout=True):
        fid = record["fetch_id"]
        if record["outlet_id"] not in outlets or fid in reserve or not (fid in development or record["run_id"] in runs):
            continue
        stored = pack.read_fetch_record(path, entry)
        body = pack.read_body(path, entry)
        rec = ARTICLE_4_2.run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored)).record
        statements.append({"outlet_id": record["outlet_id"], "statements": P.ai_statements(rec)})
        if fid in cases:
            try:
                html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                                    E.declared_charset_of(stored["response"]["headers"]))
            except E.ContentDecodingError:
                html = ""
            mine[fid] = (record, rec, html)
    site = P.site_wide_statements(statements)
    wrong = frozenset(e for e, v in sealed["m1"].items() if v["class"] == "incorrect")
    rows, details = {}, {}
    for fid, (record, rec, html) in mine.items():
        cid = cases[fid]["case_id"]
        ref = sealed["m2"].get(cid)
        if ref is None or ref.get("excluded"):
            continue
        md = enrichment.derive(html=html, url=record["request"]["requested_url"], record=rec, outlet_id=record["outlet_id"],
                               country_id=cases[fid]["country_id"], section_map=smap, site_wide=frozenset(site.get(record["outlet_id"], set())),
                               version=enrichment.VERSION_3)
        rows[cid] = compare_case(ref, md["layers"], md["publisher"], smap, outlet_id=record["outlet_id"],
                                 country_id=cases[fid]["country_id"], wrong_entries=wrong)
        for question in ref.get("unresolved") or []:
            rows[cid][question] = {"status": "n/a", "given": False, "correct": False, "ref_has": False}
        details[cid] = {"outlet_id": record["outlet_id"], "publisher": md["publisher"],
                        "layers": {name: {k: v.get(k) for k in ("value", "value_state", "basis", "reason", "attributes")}
                                   for name, v in md["layers"].items()}}
    summary = summarise_metadata(rows)
    _write(out_dir / "scored_details.json", details)      # outside git: what each layer said, for the cause of each error
    key = json.loads((out_dir / "sealed" / "reuse_key.json").read_text(encoding="utf-8"))
    m3 = {"pairs": {pid: {"stratum": key[pid]["stratum"], "machine": key[pid]["machine"], "reference": v["class"], "same_text": v["same_text"]}
                    for pid, v in sealed["m3"].items()}}
    by = defaultdict(Counter)
    for p in m3["pairs"].values():
        by[p["stratum"]][f"{p['machine']}->{p['reference']}"] += 1
    m3["by_stratum"] = {k: dict(v) for k, v in by.items()}
    detected = {name: [p for p in m3["pairs"].values() if p["stratum"] == name] for name in ("S1_exact", "S2_near_identical", "S3_contained")}
    m3["precision_by_detected_class"] = {name: {"pairs": len(v), "same_class": sum(p["machine"] == p["reference"] for p in v),
                                               "same_text": sum(p["same_text"] == "yes" for p in v)} for name, v in detected.items()}
    m3["reuse_below_threshold_or_unrelated"] = {name: {"pairs": sum(p["stratum"] == name for p in m3["pairs"].values()),
                                                      "same_text": sum(p["stratum"] == name and p["same_text"] == "yes" for p in m3["pairs"].values())}
                                               for name in ("S4_high_overlap_below_threshold", "S5_same_outlet_day_no_overlap")}
    m1 = {"counts": dict(Counter(v["class"] for v in sealed["m1"].values())),
          "incorrect": {e: v for e, v in sealed["m1"].items() if v["class"] in ("incorrect", "unsure")}}
    control = sealed.get("autonomous_control") or sealed.get("expert_check")
    _write(Path(arguments.out), {"schema": "coprepan-metadata-qualification-result/v1", "m2": summary, "m2_rows": rows, "m3": m3, "m1": m1,
                                 "gates": control["gates"], "reference_state": sealed["state"]})
    print(json.dumps({q: {k: v for k, v in s.items() if k != "errors"} for q, s in summary.items()}, indent=1))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("packets", "reuse"):
        p = sub.add_parser(name)
        p.add_argument("--runtime", type=Path, required=True)
        p.add_argument("--holdout", type=Path, required=True)
        p.add_argument("--out-dir", type=Path, required=True)
    for name in ("table", "check", "bundles"):
        sub.add_parser(name).add_argument("--out-dir", type=Path, required=True)
    p = sub.add_parser("reference")
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("expert-draw")
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("seal")
    p.add_argument("--reference", type=Path, required=True)
    p.add_argument("--answers", type=Path, required=True)
    p.add_argument("--corrections", type=Path, default=None, help="structured M2 corrections {case_id: {question: value}}")
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("score")
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--holdout", type=Path, required=True)
    p.add_argument("--sealed", type=Path, required=True)
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return {"packets": packets, "reuse": reuse, "table": table, "check": check, "bundles": bundles, "reference": reference,
            "expert-draw": expert_draw, "seal": seal, "score": score}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
