"""Autonomous reference control ``autonomous-reference-control/1`` (CPD-0055; design ``AUTONOMOUS_REFERENCE_CONTROL_1.md``). Offline.

    python scripts/autonomous_control.py inputs   --runtime <ws>          blind inputs of the 87 items
    python scripts/autonomous_control.py freeze   --runtime <ws> --out <freeze.json>
    python scripts/autonomous_control.py compare  --runtime <ws>          checker answers against the references; bundles
    python scripts/autonomous_control.py seal     --runtime <ws> --out-dir <repository directory>

The control directory ``<ws>/review/control_2026-12-07/`` (outside the repository: publisher text) holds ``inputs/``, the checkers'
``answers/``, ``bundles/``, the adjudications in ``decisions/`` and ``sealed/xy_key.json``. No step reads a candidate or a layer.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import random
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY / "src"))
sys.path.insert(0, str(REPOSITORY / "scripts"))

from coprepan import agent_reference as AR, gold_review as G  # noqa: E402
import metadata_qualification as MQ  # noqa: E402

V = REPOSITORY / "docs" / "intake" / "validation"
DESIGN = V / "AUTONOMOUS_REFERENCE_CONTROL_1.md"
READER = V / "AGENT_CONTROL_READER_1.md"
SEED = 20261207
AGENCY_NAMES = {"efe": r"\befe\b", "afp": r"\bafp\b|france[- ]presse", "ap": r"\bap\b|associated press", "reuters": r"reuters",
                "europa_press": r"europa ?press", "dpa": r"\bdpa\b", "ansa": r"\bansa\b", "noticias_argentinas": r"noticias argentinas|\bna\b",
                "bloomberg": r"bloomberg", "agencias": r"agencias?", "unspecified": r"agencias?"}
AI_TERM = r"(?:inteligencia artificial|\bIA\b)"
AI_VERB = r"(?:generad|cread|elaborad|redactad|producid|escrit|asistid|traducid|resumid|ayuda de|asistencia de|apoyo de)"
AI_WORDING = re.compile(rf"{AI_VERB}[^.\n]{{0,60}}{AI_TERM}|{AI_TERM}[^.\n]{{0,60}}(?:redact|gener|elabor|resum|tradu)", re.I)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def _text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


class Paths:
    def __init__(self, runtime: Path):
        review = Path(runtime) / "review"
        self.core = review / "core_reserve_2026-12-04"
        self.meta = review / "metadata_2026-12-04"
        self.control = review / "control_2026-12-07"

    def items(self) -> list[dict]:
        """The 87 items of the joint review package, with the component and the random/targeted part drawn there."""
        core = [{**i, "component": "CORE", "key": i["case_id"]} for i in _read(self.core / "agent" / "core_expert_items.json")["items"]]
        meta = [{**i, "key": i.get("case_id") or i.get("pair_id") or i.get("entry")}
                for i in _read(self.meta / "metadata_expert_items.json")["items"]]
        return core + meta


def _section(heading: str) -> str:
    text = READER.read_text(encoding="utf-8")
    body = text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]
    return f"# {heading}\n{body.rstrip()}\n"


def table_head(paths: Paths) -> str:
    return (paths.meta / "table_input.md").read_text(encoding="utf-8").split("## entries")[0]


def table_entry_line(paths: Paths, entry_id: str) -> str:
    entry = _read(paths.meta / "table_entries.json")[entry_id]
    return f"{entry_id} | {json.dumps({k: v for k, v in entry.items() if k != 'label'}, ensure_ascii=False)}"


def evidence_text(paths: Paths, component: str, key: str) -> str:
    """The instructions and evidence an annotator had for this item -- no answer, no machine output."""
    if component == "CORE":
        return (paths.core / "agent" / "inputs_core" / f"{key}.md").read_text(encoding="utf-8")
    if component == "M2":
        return (paths.meta / "inputs" / f"{key}.md").read_text(encoding="utf-8")
    if component == "M3":
        return (paths.meta / "reuse_inputs" / f"{key}.md").read_text(encoding="utf-8")
    return table_head(paths) + "## entry (id | what it says)\n\n" + table_entry_line(paths, key) + "\n"


def inputs(arguments) -> int:
    paths = Paths(arguments.runtime)
    written = {}
    items = paths.items()
    for item in items:
        if item["component"] == "M1":
            continue
        name = f"{item['component']}_{item['key']}.md"
        _text(paths.control / "inputs" / name, _section("Control reader") + "\n---\n\n" + evidence_text(paths, item["component"], item["key"]))
        written[name] = _sha(paths.control / "inputs" / name)
    entries = sorted(i["key"] for i in items if i["component"] == "M1")
    _text(paths.control / "inputs" / "M1_TABLE.md",
          _section("Control reader") + "\n---\n\n" + table_head(paths) + "## entries (id | what it says)\n\n"
          + "\n".join(table_entry_line(paths, e) for e in entries) + "\n")
    written["M1_TABLE.md"] = _sha(paths.control / "inputs" / "M1_TABLE.md")
    _write(paths.control / "inputs.json", dict(sorted(written.items())))
    print(json.dumps({"inputs": len(written), "items": len(items), "by_component": Counter(i["component"] for i in items)}))
    return 0


def freeze(arguments) -> int:
    paths = Paths(arguments.runtime)
    code = ["scripts/autonomous_control.py", "scripts/core_requalification.py", "scripts/metadata_qualification.py",
            "src/coprepan/content_quality.py", "src/coprepan/enrichment.py", "src/coprepan/editorial_metadata.py",
            "src/coprepan/provenance.py", "src/coprepan/publisher_metadata.py", "src/coprepan/text_reuse.py",
            "src/coprepan/survey_stats.py", "src/coprepan/extraction_body.py", "config/taxonomy/section-map_1.json",
            "config/taxonomy/iptc-mediatopic_2026-09-30.json"]
    documents = ["AUTONOMOUS_REFERENCE_CONTROL_1.md", "AGENT_CONTROL_READER_1.md", "CORE_REQUALIFICATION_DESIGN_2026-12-04.md",
                 "CORE_REQUALIFICATION_PRECISION_2026-12-04.md", "METADATA_QUALIFICATION_DESIGN_2026-12-04.md",
                 "AGENT_ANNOTATOR_CORE_1.md", "GOLD_CODEBOOK_2.md", "AGENT_ANNOTATOR_METADATA_1.md", "AGENT_ANNOTATOR_REUSE_1.md",
                 "AGENT_REVIEWER_SECTION_MAP_1.md"]
    items = paths.items()
    record = {
        "schema": "autonomous-control-freeze/v1", "control": "autonomous-reference-control/1", "seed": SEED,
        "human_gate": "NOT_PERFORMED",
        "references_before_control": {"core_reference.json": _sha(paths.core / "agent" / "core_reference.json"),
                                      "metadata_reference.json": _sha(paths.meta / "metadata_reference.json")},
        "item_files": {"core_expert_items.json": _sha(paths.core / "agent" / "core_expert_items.json"),
                       "metadata_expert_items.json": _sha(paths.meta / "metadata_expert_items.json")},
        "items": dict(sorted(Counter(f"{i['component']}:{i['part']}" for i in items).items())),
        "inputs_sha256": hashlib.sha256((paths.control / "inputs.json").read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        "documents": {name: _sha(V / name) for name in documents},
        "code": {name: _sha(REPOSITORY / name) for name in code},
    }
    _write(Path(arguments.out), record)
    print(json.dumps(record["items"]))
    return 0


# --- the reference value, the checker's value and the mechanical observations -----------------------------------------


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", unicodedata.normalize("NFC", text).casefold())


def _fold(text: str) -> str:
    folded = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).casefold()
    return re.sub(r"[-_\s]+", " ", folded).strip()


def check_core(case: dict, value: str) -> list[str]:
    if value != "yes":
        return []
    found = []
    shown = sum(len(_words(s["text"])) for s in case["view"]["segments"] if "hidden" not in s["flags"])
    if shown < 150:
        found.append(f"the view's non-hidden segments hold {shown} words, fewer than 150")
    stated = AR.stated_evidence(case)
    outside = stated["words_in_no_segment"]
    if outside is not None and outside > 0.5 * stated["article_body_words"]:
        found.append(f"{outside} of the {stated['article_body_words']} words of the stated body are in no segment of the view")
    return found


def check_m2(packet: str, answers: dict) -> list[str]:
    folded, found = _fold(packet), []
    for label in answers["Q-SEC"]:
        if any(_fold(part) not in folded for part in label.split(">")):
            found.append(f"Q-SEC: the label '{label}' does not occur in the packet")
    for kind in answers["Q-TYPE"]:
        if kind not in packet:
            found.append(f"Q-TYPE: the type '{kind}' does not occur in the packet")
    for agency in answers["Q-AGENCY"]:
        pattern = AGENCY_NAMES.get(agency[0], re.escape(agency[0].replace("_", " ")))
        if not re.search(pattern, folded):
            found.append(f"Q-AGENCY: no wording of '{agency[0]}' occurs in the packet")
    wording = AI_WORDING.search(packet)
    value = answers["Q-AI"][0]
    if value != "none_declared" and not re.search(AI_TERM, packet, re.I):
        found.append(f"Q-AI: '{value}', but the packet names no artificial intelligence")
    if value == "none_declared" and wording:
        found.append("Q-AI: 'none_declared', but the packet has a wording about production with artificial intelligence")
    return found


def pair_texts(pair_input: str) -> tuple[str, str]:
    first = pair_input.split("## first text", 1)[1].split("\n", 1)[1]
    first, second = first.split("## second text", 1)
    return first, second.split("\n", 1)[1]


def check_m3(pair_input: str, value: dict) -> list[str]:
    a, b = (_words(t) for t in pair_texts(pair_input))
    if a == b:
        return [] if value["class"] == "exact" else [f"the two word sequences are identical, the class says '{value['class']}'"]
    shorter, longer = sorted((a, b), key=len)
    matched = sum(m.size for m in difflib.SequenceMatcher(None, shorter, longer, autojunk=False).get_matching_blocks())
    share = matched / len(shorter) if shorter else 0.0
    found = []
    if value["same_text"] == "yes" and share < 0.5:
        found.append(f"'same text', but only {share:.0%} of the shorter text's words align with the longer")
    if value["same_text"] == "no" and share >= 0.95 and len(shorter) >= 0.9 * len(longer):
        found.append(f"'not the same text', but {share:.0%} of the words align and the lengths are within 10 %")
    return found


def check_m1(entry: dict) -> list[str]:
    if entry["kind"] != "topic":
        return []
    concepts = {c["qcode"]: c for c in _read(MQ.MEDIATOPIC)["concepts"]}
    return [f"the code {code} is {'retired' if code in concepts else 'not in the pinned vocabulary'}"
            for code, _ in entry["maps_to"] if code not in concepts or concepts[code].get("retired")]


def reference_value(paths: Paths, component: str, key: str) -> tuple[dict, str]:
    """``({question: value}, note)`` as the reference holds it."""
    if component == "CORE":
        ref = _read(paths.core / "agent" / "core_reference.json")["cases"][key]
        source = paths.core / "agent" / "core_decisions" / f"{key}.json"
        if ref["basis"] != "adjudicated":
            source = paths.core / "agent" / "core_answers" / f"{key}_A.json"
        data = _read(source)
        return {"CORE": ref["core"]}, (data.get("core") or {}).get("note") or data.get("note") or ""
    ref = _read(paths.meta / "metadata_reference.json")
    if component == "M2":
        note = _read(paths.meta / "answers" / f"{key}_A.json").get("note", "")
        return ref["m2"][key]["answers"], note
    if component == "M3":
        entry = ref["m3"][key]
        source = paths.meta / "decisions" / f"{key}.json"
        if entry["basis"] != "adjudicated":
            source = paths.meta / "reuse_answers" / f"{key}_A.json"
        return {"class": {"class": entry["class"], "same_text": entry["same_text"]}}, _read(source).get("note", "")
    entry = ref["m1"][key]
    note = ""
    for path in sorted((paths.meta / "table_answers").glob("*.json")):
        note = note or _read(path)["entries"].get(key, {}).get("why", "")
    return {"class": {"class": entry["class"], "correction": entry.get("correction")}}, note


def checker_value(paths: Paths, component: str, key: str) -> tuple[dict, str]:
    answers = paths.control / "answers"
    if component == "M1":
        data = _read(answers / "M1_TABLE.json")["entries"][key]
        return {"class": {"class": data["class"], "correction": data.get("correction")}}, data.get("why", "")
    data = _read(answers / f"{component}_{key}.json")
    if component == "CORE":
        return {"CORE": data["core"]["value"]}, data["core"].get("note") or data.get("note", "")
    if component == "M2":
        problems = MQ.check_m2(data)
        if problems or data.get("case_id") != key:
            raise SystemExit(f"M2 {key}: invalid checker answer {problems}")
        return MQ._m2_view(data), data.get("note", "")
    if data.get("class") not in MQ.REUSE_CLASSES or data.get("same_text") not in ("yes", "no"):
        raise SystemExit(f"M3 {key}: invalid checker answer")
    return {"class": {"class": data["class"], "same_text": data["same_text"]}}, data.get("note", "")


def differing(component: str, reference: dict, checker: dict) -> list[str]:
    if component in ("M1", "M3"):
        return ["class"] if reference["class"]["class"] != checker["class"]["class"] else []
    return [q for q in reference if reference[q] != checker[q]]


def observations(paths: Paths, component: str, key: str, reference: dict) -> list[str]:
    if component == "CORE":
        return check_core(G.Package(paths.core).cases[key], reference["CORE"])
    if component == "M2":
        return check_m2(evidence_text(paths, "M2", key).split("\n---\n", 1)[-1], reference)
    if component == "M3":
        return check_m3(evidence_text(paths, "M3", key), reference["class"])
    return check_m1(_read(paths.meta / "table_entries.json")[key])


ANSWER_FORM = """## What to write

JSON: {{"schema": "autonomous-control-decision/v1", "item": "{item}", "decisions": {{"<question>": {{"value": ..., "why": "..."}}}}}}
with one entry for each of these questions: {questions}.

{form}
"""
FORMS = {
    "CORE": 'Question "CORE": value "yes", "no", "unsure", "unresolvable" or "escalate"; add "reasons" (the codebook\'s reason codes) for no/unsure.',
    "M2": ('Values in the annotators\' form: Q-SEC a list of labels; Q-TYPE a list of types; Q-GENRE a string ("none" if none); '
           'Q-AI ["<value>", ["<component>", ...]]; Q-AGENCY a list of ["<agency>", "<role>", "<use>"]; or "unresolvable" / "escalate".'),
    "M3": 'Question "class": value {"class": "...", "same_text": "yes"|"no"}, or "unresolvable" / "escalate".',
    "M1": 'Question "class": value {"class": "correct"|"defensible"|"incorrect"|"unsure", "correction": ...}, or "unresolvable" / "escalate".',
}


def compare(arguments) -> int:
    paths = Paths(arguments.runtime)
    rng = random.Random(SEED)
    rows, key_map = [], {}
    for item in paths.items():
        component, key = item["component"], item["key"]
        name = f"{component}_{re.sub(r'[^A-Za-z0-9]+', '-', key)}"
        reference, ref_note = reference_value(paths, component, key)
        checker, check_note = checker_value(paths, component, key)
        diff = differing(component, reference, checker)
        found = observations(paths, component, key, reference)
        questions = sorted(set(diff) | {q for q in reference for o in found if o.startswith(q)}) or (list(reference) if found else [])
        rows.append({"item": name, "component": component, "key": key, "part": item["part"], "differs": diff,
                     "observations": found, "adjudicate": questions})
        if not questions:
            continue
        flip = rng.random() < 0.5
        sides = [(reference, ref_note, "reference"), (checker, check_note, "checker")]
        if flip:
            sides.reverse()
        key_map[name] = {"X": sides[0][2], "Y": sides[1][2]}
        judgements = "".join(f"\n**{letter}:** " + json.dumps({"values": {q: side[0][q] for q in questions}, "note": side[1]}, ensure_ascii=False) + "\n"
                             for letter, side in zip("XY", sides))
        mechanical = "".join(f"- {o}\n" for o in found) or "none\n"
        _text(paths.control / "bundles" / f"{name}.md",
              _section("Adjudicator") + "\n---\n\n" + evidence_text(paths, component, key) + "\n---\n\n# The two judgements\n" + judgements
              + "\n## Mechanical observation (it decides nothing by itself)\n\n" + mechanical + "\n"
              + ANSWER_FORM.format(item=name, questions=", ".join(questions), form=FORMS[component]))
    _write(paths.control / "comparison.json", rows)
    _write(paths.control / "sealed" / "xy_key.json", key_map)
    print(json.dumps({"items": len(rows), "differs": sum(bool(r["differs"]) for r in rows),
                      "observed": sum(bool(r["observations"]) for r in rows), "to_adjudicate": len(key_map),
                      "bundles": sorted(key_map)}, indent=1))
    return 0


# --- applying the decisions and sealing -------------------------------------------------------------------------------


def _normal(component: str, question: str, value):
    if component == "M2":
        base = {"sections": [], "types": [], "genre": "none", "ai": {"value": "none_declared", "components": []}, "agencies": []}
        if question == "Q-AGENCY":
            value = [{"agency": a[0], "role": a[1], "use": a[2]} if isinstance(a, list) else a for a in value]
        return MQ._m2_view({**base, **MQ._decision_fields(question, value)})[question]
    return value


def material(component: str, question: str, old, new) -> bool:
    """The frozen designs' material error; ``unresolvable`` counts as one."""
    if new == "unresolvable":
        return component != "M2" or question in ("Q-SEC", "Q-AI", "Q-AGENCY")
    if component == "CORE":
        return old != new
    if component == "M2":
        return question in ("Q-SEC", "Q-AI", "Q-AGENCY") and old != new
    if component == "M3":
        return old["same_text"] != new["same_text"]
    return old["class"] == "correct" and new["class"] not in ("correct", "defensible")


def apply_decisions(rows: list[dict], decisions: dict, core_ref: dict, meta_ref: dict) -> dict:
    """Changes the two references in place; returns the control record (outcome per item, gates)."""
    record, errors, escalations = [], Counter(), []
    for row in rows:
        component, key, name = row["component"], row["key"], row["item"]
        outcome = {"item": name, "component": component, "part": row["part"], "differs": row["differs"],
                   "observations": row["observations"], "questions": {}}
        if not row["adjudicate"]:
            outcome["result"] = "confirmed"
            record.append(outcome)
            continue
        decision = decisions.get(name)
        if decision is None:
            raise SystemExit(f"{name}: no adjudication stored")
        is_material = False
        for question in row["adjudicate"]:
            d = decision["decisions"].get(question)
            if d is None:
                raise SystemExit(f"{name}: no decision on {question}")
            new = d["value"]
            if new == "escalate":
                escalations.append({"item": name, "question": question, "why": d.get("why", "")})
                outcome["questions"][question] = {"result": "escalated", "why": d.get("why", "")}
                continue
            if component == "CORE":
                old = core_ref["cases"][key]["core"]
            elif component == "M2":
                old = meta_ref["m2"][key]["answers"][question]
            elif component == "M3":
                old = {k: meta_ref["m3"][key][k] for k in ("class", "same_text")}
            else:
                old = {"class": meta_ref["m1"][key]["class"], "correction": meta_ref["m1"][key].get("correction")}
            if new != "unresolvable":
                new = _normal(component, question, new)
                if component == "CORE" and new not in ("yes", "no", "unsure"):
                    raise SystemExit(f"{name}: value {new!r}")
                if component in ("M1", "M3") and not isinstance(new, dict):
                    raise SystemExit(f"{name}: value {new!r}")
            same = new != "unresolvable" and (old == new if component in ("CORE", "M2") else old["class"] == new["class"])
            result = "upheld" if same else "unresolvable" if new == "unresolvable" else "corrected"
            if not same and material(component, question, old, new):
                is_material = True
            outcome["questions"][question] = {"result": result, "old": old, "new": new, "why": d.get("why", "")}
            if same:
                continue
            if component == "CORE":
                value = "unsure" if new == "unresolvable" else new
                reasons = d.get("reasons") or ([] if value == "yes" else core_ref["cases"][key].get("reasons") or ["other"])
                core_ref["cases"][key] = {**core_ref["cases"][key], "core": value, "reasons": reasons if value != "yes" else [],
                                          "basis": "control_corrected"}
            elif component == "M2":
                case = meta_ref["m2"][key]
                if new == "unresolvable":
                    case["unresolved"] = sorted(set(case.get("unresolved") or []) | {question})
                else:
                    case["answers"][question] = new
                case["basis"][question] = "control_corrected"
            elif component == "M3":
                if new == "unresolvable":
                    meta_ref.setdefault("m3_excluded", {})[key] = meta_ref["m3"].pop(key)
                else:
                    meta_ref["m3"][key] = {"class": new["class"], "same_text": new["same_text"], "basis": "control_corrected"}
            else:
                meta_ref["m1"][key] = {"class": "unsure" if new == "unresolvable" else new["class"],
                                       "correction": None if new == "unresolvable" else new.get("correction"), "basis": "control_corrected"}
        results = {q["result"] for q in outcome["questions"].values()}
        outcome["result"] = next((r for r in ("escalated", "unresolvable", "corrected") if r in results), "upheld")
        outcome["material"] = is_material
        if is_material and row["part"] == "random_control":
            errors[component] += 1
        record.append(outcome)
    gates = {c: ("PASSED" if errors[c] == 0 else f"FAILED ({errors[c]} material in the random control)") for c in ("CORE", "M1", "M2", "M3")}
    return {"items": record, "gates": gates, "escalations": escalations,
            "summary": dict(sorted(Counter(f"{r['component']}:{r['part']}:{r['result']}" for r in record).items()))}


def seal(arguments) -> int:
    paths = Paths(arguments.runtime)
    rows = _read(paths.control / "comparison.json")
    decisions = {p.stem: _read(p) for p in sorted((paths.control / "decisions").glob("*.json"))}
    core_ref = _read(paths.core / "agent" / "core_reference.json")
    meta_ref = _read(paths.meta / "metadata_reference.json")
    record = apply_decisions(rows, decisions, core_ref, meta_ref)
    gates, escalated = record["gates"], {e["item"].split("_")[0] for e in record["escalations"]}
    out = Path(arguments.out_dir)
    for ref, components, file in ((core_ref, ("CORE",), "core_reference_sealed.json"),
                                  (meta_ref, ("M1", "M2", "M3"), "metadata_reference_sealed.json")):
        passed = all(gates[c] == "PASSED" and c not in escalated for c in components)
        ref["state"] = "SEALED_AFTER_AUTONOMOUS_CONTROL" if passed else "CONTROL_GATE_FAILED"
        ref["human_gate"] = "NOT_PERFORMED"
        ref["autonomous_control"] = {"design_sha256": _sha(DESIGN), "gates": {c: gates[c] for c in components}}
    core_ref["counts"] = dict(Counter(c["core"] for c in core_ref["cases"].values()))
    meta_ref["counts"] = {"m1": dict(Counter(v["class"] for v in meta_ref["m1"].values())), "m2_cases": len(meta_ref["m2"]),
                          "m3": dict(Counter(v["class"] for v in meta_ref["m3"].values()))}
    _write(out / "core_reference_sealed.json", core_ref)
    _write(out / "metadata_reference_sealed.json", meta_ref)
    _write(out / "control_record.json", {"schema": "autonomous-control-record/v1", **record})
    print(json.dumps({"gates": gates, "escalations": len(record["escalations"]), "summary": record["summary"],
                      "core": core_ref["state"], "metadata": meta_ref["state"]}, indent=1))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("inputs", "freeze", "compare", "seal"):
        p = sub.add_parser(name)
        p.add_argument("--runtime", type=Path, required=True)
        if name == "freeze":
            p.add_argument("--out", type=Path, required=True)
        if name == "seal":
            p.add_argument("--out-dir", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return {"inputs": inputs, "freeze": freeze, "compare": compare, "seal": seal}[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
