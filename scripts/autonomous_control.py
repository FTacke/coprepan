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


# --- the one repair (design §4): error class, affected cases, second random control -----------------------------------

SEED_REPAIR = 20261208
HOME_LEVELS = {"inicio", "home", "hogar", "portada", "principal", "pagina principal", "pagina de inicio", "portal"}
TEMPLATE_LEVELS = {"articulo", "notas", "blog", "edicion", "noticia"}
ERROR_CLASS = ("a section level that the page states in its breadcrumb is missing from the reference's Q-SEC; a breadcrumb level is the "
               "home or outlet root, a generic template word, a date and the article's own headline excluded")


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def _packet_parts(packet: str) -> tuple[list, list[dict]]:
    body = packet.split("# metadata packet", 1)[1]
    ld = body.split("## JSON-LD (article bodies removed)", 1)[1].split("## meta statements", 1)[0].strip()
    segments = []
    for line in body.split("## text view", 1)[1].splitlines():
        p = line.split("|", 4)
        if len(p) == 5 and p[0].strip().isdigit():
            segments.append({"tag": p[1], "link": int(p[3]), "text": p[4]})
    return ([] if ld == "none" else json.loads(ld)), segments


def breadcrumb_levels(packet: str, outlet_id: str) -> list[str]:
    """The section levels the page's breadcrumb states (JSON-LD ``BreadcrumbList``, or a visible line or run starting at home)."""
    ld, segments = _packet_parts(packet)
    outlet = re.sub(r"[^a-z]", "", outlet_id.split("_", 1)[1])
    names = [outlet] + [re.sub(r"[^a-z]", "", _fold(str(n.get("name", "")))) for n in _walk(ld)
                        if str(n.get("@type", "")).endswith(("Organization", "WebSite"))]
    headline = " ".join(_words(_fold(" ".join(s["text"] for s in segments if s["tag"] == "h1"))))
    found: list[str] = []
    for node in _walk(ld):
        if node.get("@type") == "BreadcrumbList":
            items = [x for x in node.get("itemListElement") or [] if isinstance(x, dict)]
            found += [str(x.get("name") or (x["item"].get("name") if isinstance(x.get("item"), dict) else "") or "") for x in items]
    first_h1 = next((k for k, s in enumerate(segments) if s["tag"] == "h1"), None)
    for k, s in enumerate(segments):
        parts = [p.strip() for p in re.split(r"\s*[|>»›/]\s*", s["text"]) if p.strip()]
        if 2 <= len(parts) <= 6 and _fold(parts[0]) in HOME_LEVELS and all(len(p.split()) <= 6 for p in parts):
            found += parts
        elif _fold(s["text"]) in HOME_LEVELS and first_h1 is not None and 0 <= first_h1 - k <= 8:
            found += [x["text"] for x in segments[k:first_h1] if x["link"] >= 50 and len(x["text"].split()) <= 4]
    levels = []
    for label in found:
        name = _fold(label.strip(" >·»›|-"))
        plain = re.sub(r"[^a-z]", "", name)
        if not plain or name in HOME_LEVELS or name in TEMPLATE_LEVELS or len(name.split()) > 4:
            continue
        if any(other and (plain in other or other in plain) for other in names if len(other) >= 3):
            continue
        if len(name.split()) >= 3 and headline and " ".join(_words(name)) in headline:
            continue
        if headline and " ".join(_words(name)) == headline:
            continue
        levels.append(name)
    return list(dict.fromkeys(levels))


def affected_cases(paths: Paths) -> dict[str, list[str]]:
    """``{case: breadcrumb levels the reference does not hold}`` over every M2 case."""
    holdout = paths.meta.parent / "holdout_2026-11-28" / "cases"
    out = {}
    for cid, ref in sorted(_read(paths.meta / "metadata_reference.json")["m2"].items()):
        outlet = _read(holdout / cid / "case.json")["outlet_id"]
        levels = breadcrumb_levels(evidence_text(paths, "M2", cid), outlet)
        held = {_fold(part) for label in ref["answers"]["Q-SEC"] for part in [label, *label.split(">")]}
        missing = [name for name in levels if name not in held]
        if missing:
            out[cid] = missing
    return out


def repair_plan(arguments) -> int:
    """Writes the repair record (repository) and the blind inputs of round 2 (control directory)."""
    paths = Paths(arguments.runtime)
    first = {i["key"] for i in paths.items() if i["component"] == "M2" and i["part"] == "random_control"}
    affected = affected_cases(paths)
    corrected_in_round_1 = {"H001"}
    repair = sorted(set(affected) - corrected_in_round_1)
    reference = _read(paths.meta / "metadata_reference.json")["m2"]
    clear = sorted(c for c, v in reference.items() if all(b == "agreed" for b in v["basis"].values()) and c not in first)
    second = sorted(random.Random(SEED_REPAIR).sample(clear, 20))
    read_before = {p.stem.split("_")[1] for p in (paths.control / "answers").glob("M2_*.json")}
    fresh = sorted((set(repair) - read_before) | set(second))
    written = {}
    for cid in fresh:
        name = f"M2_{cid}.md"
        _text(paths.control / "inputs2" / name, _section("Control reader") + "\n---\n\n" + evidence_text(paths, "M2", cid))
        written[name] = _sha(paths.control / "inputs2" / name)
    record = {"schema": "autonomous-control-repair/v1", "component": "M2", "error_class": ERROR_CLASS,
              "found_in": "round 1, random control, case H001 (Q-SEC)", "affected_cases": len(affected), "repair_cases": repair,
              "read_again": "the Q-SEC of every repair case: a blind reading (round 1's where the case was read there), then adjudication",
              "second_control": {"seed": SEED_REPAIR, "pool": "cases agreed by the annotators, without the first random 20",
                                 "cases": second, "gate": "0 material errors, against the repaired reference"},
              "q_type_note": ("the adjudicators of round 1 read a WebPage node differently; the reference keeps their decisions, and "
                              "Q-TYPE is also reported with WebPage set aside on both sides -- fixed before any layer is compared"),
              "inputs_sha256": {k: written[k] for k in sorted(written)}, "code": _sha(Path(__file__))}
    _write(Path(arguments.out), record)
    print(json.dumps({"affected": len(affected), "repair": len(repair), "second_control": len(second), "fresh_readings": len(fresh),
                      "fresh": fresh}))
    return 0


def _blind_bundle(paths: Paths, rng, name: str, cid: str, questions, reference, ref_note, checker, check_note, found, folder: str) -> dict:
    sides = [(reference, ref_note, "reference"), (checker, check_note, "checker")]
    if rng.random() < 0.5:
        sides.reverse()
    judgements = "".join(f"\n**{letter}:** " + json.dumps({"values": {q: side[0][q] for q in questions}, "note": side[1]}, ensure_ascii=False) + "\n"
                         for letter, side in zip("XY", sides))
    mechanical = "".join(f"- {o}\n" for o in found) or "none\n"
    _text(paths.control / folder / f"{name}.md",
          _section("Adjudicator") + "\n---\n\n" + evidence_text(paths, "M2", cid) + "\n---\n\n# The two judgements\n" + judgements
          + "\n## Mechanical observation (it decides nothing by itself)\n\n" + mechanical + "\n"
          + ANSWER_FORM.format(item=name, questions=", ".join(questions), form=FORMS["M2"]))
    return {"X": sides[0][2], "Y": sides[1][2]}


def _fresh_value(paths: Paths, cid: str) -> tuple[dict, str]:
    fresh = paths.control / "answers2" / f"M2_{cid}.json"
    data = _read(fresh if fresh.exists() else paths.control / "answers" / f"M2_{cid}.json")
    if MQ.check_m2(data) or data.get("case_id") != cid:
        raise SystemExit(f"M2 {cid}: invalid checker answer")
    return MQ._m2_view(data), data.get("note", "")


def repair_bundles(arguments) -> int:
    """Round 2a: one bundle per repair case, Q-SEC, with the breadcrumb's levels as a neutral observation."""
    paths = Paths(arguments.runtime)
    record = _read(Path(arguments.record))
    affected, rng = affected_cases(paths), random.Random(SEED_REPAIR)
    holdout = paths.meta.parent / "holdout_2026-11-28" / "cases"
    keys, rows = {}, []
    for cid in record["repair_cases"]:
        reference, ref_note = reference_value(paths, "M2", cid)
        checker, check_note = _fresh_value(paths, cid)
        levels = breadcrumb_levels(evidence_text(paths, "M2", cid), _read(holdout / cid / "case.json")["outlet_id"])
        found = [f"the page's breadcrumb states these levels: {', '.join(levels)}"]
        name = f"M2_{cid}"
        keys[name] = _blind_bundle(paths, rng, name, cid, ["Q-SEC"], reference, ref_note, checker, check_note, found, "bundles2")
        rows.append({"item": name, "component": "M2", "key": cid, "part": "repair", "differs": differing("M2", reference, checker),
                     "observations": [f"breadcrumb levels not in the reference: {', '.join(affected[cid])}"], "adjudicate": ["Q-SEC"]})
    _write(paths.control / "comparison_repair.json", rows)
    _write(paths.control / "sealed" / "xy_key_repair.json", keys)
    print(json.dumps({"bundles": len(rows), "reread_differs": sum("Q-SEC" in r["differs"] for r in rows)}))
    return 0


def _repaired(paths: Paths, core_ref: dict, meta_ref: dict) -> dict:
    """Round 1's decisions, then the repair's, applied in order; returns both records."""
    first = apply_decisions(_read(paths.control / "comparison.json"),
                            {p.stem: _read(p) for p in sorted((paths.control / "decisions").glob("*.json"))}, core_ref, meta_ref)
    rows = _read(paths.control / "comparison_repair.json")
    decisions = {p.stem: _read(p) for p in sorted((paths.control / "decisions2").glob("*.json"))}
    repair = apply_decisions(rows, decisions, core_ref, meta_ref)
    return {"round_1": first, "repair": repair}


def control_two(arguments) -> int:
    """Round 2b: the fresh readings of the new random 20 against the repaired reference; bundles for what differs."""
    paths = Paths(arguments.runtime)
    record = _read(Path(arguments.record))
    core_ref = _read(paths.core / "agent" / "core_reference.json")
    meta_ref = _read(paths.meta / "metadata_reference.json")
    _repaired(paths, core_ref, meta_ref)
    rng = random.Random(SEED_REPAIR + 1)
    rows, keys = [], {}
    for cid in record["second_control"]["cases"]:
        reference = meta_ref["m2"][cid]["answers"]
        ref_note = _read(paths.meta / "answers" / f"{cid}_A.json").get("note", "")
        checker, check_note = _fresh_value(paths, cid)
        if not (paths.control / "answers2" / f"M2_{cid}.json").exists():
            raise SystemExit(f"{cid}: the second control needs a fresh reading")
        diff = differing("M2", reference, checker)
        found = check_m2(evidence_text(paths, "M2", cid).split("\n---\n", 1)[-1], reference)
        questions = sorted(set(diff) | {q for q in reference for o in found if o.startswith(q)})
        name = f"C2_{cid}"
        rows.append({"item": name, "component": "M2", "key": cid, "part": "random_control", "differs": diff, "observations": found,
                     "adjudicate": questions})
        if questions:
            keys[name] = _blind_bundle(paths, rng, name, cid, questions, reference, ref_note, checker, check_note, found, "bundles2b")
    _write(paths.control / "comparison_control2.json", rows)
    _write(paths.control / "sealed" / "xy_key_control2.json", keys)
    print(json.dumps({"items": len(rows), "to_adjudicate": len(keys), "bundles": sorted(keys)}))
    return 0


def seal_metadata(arguments) -> int:
    """The metadata reference after the repair: sealed when the second control passes (and M1, M3 passed in round 1)."""
    paths = Paths(arguments.runtime)
    core_ref = _read(paths.core / "agent" / "core_reference.json")
    meta_ref = _read(paths.meta / "metadata_reference.json")
    records = _repaired(paths, core_ref, meta_ref)
    decisions = {p.stem: _read(p) for p in sorted((paths.control / "decisions2b").glob("*.json"))}
    second = apply_decisions(_read(paths.control / "comparison_control2.json"), decisions, core_ref, meta_ref)
    gates = {"M1": records["round_1"]["gates"]["M1"], "M2": second["gates"]["M2"], "M3": records["round_1"]["gates"]["M3"]}
    escalations = records["round_1"]["escalations"] + records["repair"]["escalations"] + second["escalations"]
    # design §4: a component whose gate fails the second time keeps its reference unsealed and stays unqualified; the others
    # are sealed. An unsealed component is not in the sealed file, so nothing can be compared with it.
    passed = gates["M1"] == "PASSED" and gates["M3"] == "PASSED" and not escalations
    meta_ref["state"] = "SEALED_AFTER_AUTONOMOUS_CONTROL" if passed else "CONTROL_GATE_FAILED"
    meta_ref["human_gate"] = "NOT_PERFORMED"
    meta_ref["autonomous_control"] = {"design_sha256": _sha(DESIGN), "gates": gates, "m2_first_control": records["round_1"]["gates"]["M2"],
                                      "m2_repair": ERROR_CLASS, "unsealed": [c for c in ("M2",) if gates[c] != "PASSED"]}
    m2_cases = len(meta_ref["m2"])
    if gates["M2"] != "PASSED":
        meta_ref["m2"] = {}
    meta_ref["counts"] = {"m1": dict(Counter(v["class"] for v in meta_ref["m1"].values())), "m2_cases_sealed": len(meta_ref["m2"]),
                          "m2_cases": m2_cases, "m3": dict(Counter(v["class"] for v in meta_ref["m3"].values()))}
    out = Path(arguments.out_dir)
    _write(out / "metadata_reference_sealed.json", meta_ref)
    _write(out / "control_record_round2.json", {"schema": "autonomous-control-record/v1", "repair": records["repair"], "second_control": second})
    print(json.dumps({"gates": gates, "state": meta_ref["state"], "escalations": len(escalations),
                      "repair": records["repair"]["summary"], "second": second["summary"]}, indent=1))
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
    commands = {"inputs": inputs, "freeze": freeze, "compare": compare, "seal": seal, "repair-plan": repair_plan,
                "repair-bundles": repair_bundles, "control-two": control_two, "seal-metadata": seal_metadata}
    for name in commands:
        p = sub.add_parser(name)
        p.add_argument("--runtime", type=Path, required=True)
        if name in ("freeze", "repair-plan"):
            p.add_argument("--out", type=Path, required=True)
        if name in ("seal", "seal-metadata"):
            p.add_argument("--out-dir", type=Path, required=True)
        if name in ("repair-bundles", "control-two"):
            p.add_argument("--record", type=Path, required=True)
    arguments = parser.parse_args(argv)
    return commands[arguments.command](arguments)


if __name__ == "__main__":
    raise SystemExit(main())
