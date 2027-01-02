"""The bundle itself: seal it (canonical home only), check it, copy it. Standard library only.

  python bundle.py check [--sha256 <pin>]     the files are the sealed ones and give the sealed answers (no model needed)
  python bundle.py parser                     this environment is the pinned instrument and parses the reference texts as recorded
  python bundle.py copy <bundle directory>    byte-identical copy into another repository; prints the digest to pin there
                  [--candidate]               a candidate (id ``...-candidate``) only with this, and only onto a working branch
  python bundle.py seal                       after a change in the canonical home: digests into INSTRUMENT.json

The process ends with 0 only when everything asked for holds.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True                                  # a cache file inside the bundle would change its digest
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from linguistic_annotation import approval, identity, layers, lemmas, morphology, parsing, verbal_complex, verbal_complex_v3, word_count  # noqa: E402
from linguistic_annotation.tokens import AnnotatedToken, AnnotatedView  # noqa: E402

RULES = "rules/morph-post-v1"
#: files that decide what a component answers
FILES = {"parser": ["linguistic_annotation/parsing.py", "linguistic_annotation/tokens.py"], "entities": ["linguistic_annotation/parsing.py"],
         "morphology": ["linguistic_annotation/morphology.py", *(f"{RULES}/{name}" for name in ("lemma_rules.csv", "lexicon.csv.xz", "rules.json", "transitions.csv"))],
         "ambiguity": ["linguistic_annotation/morphology.py", f"{RULES}/lexicon.csv.xz", f"{RULES}/rules.json"],
         "verbal_complexes": ["linguistic_annotation/verbal_complex_v3.py", "linguistic_annotation/verbal_complex.py", "linguistic_annotation/tokens.py"], "word_count": ["linguistic_annotation/word_count.py"],
         "lemmas": ["linguistic_annotation/lemmas.py", *lemmas.TABLES, lemmas.NOMINAL, lemmas.LEXICON]}


def listing(root: Path) -> list[dict[str, object]]:
    out = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            data = path.read_bytes()
            out.append({"path": path.relative_to(root).as_posix(), "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)})
    return out


def tree_sha256(root: Path = HERE) -> str:
    """The tree digest of the joint contracts (crosscorpus-release/v1 section 4)."""
    return hashlib.sha256(b"".join(line + b"\n" for line in sorted(identity.canonical(row) for row in listing(root)))).hexdigest()


def read_instrument(root: Path = HERE) -> dict:
    return json.loads((root / "INSTRUMENT.json").read_text(encoding="utf-8"))


def sealed(instrument: dict, root: Path = HERE) -> dict:
    """The instrument with the digests its files have now."""
    out = json.loads(json.dumps(instrument))
    for name, files in FILES.items():
        part = {key: value for key, value in out["components"][name].items() if key not in ("sha256", "files", "same_answers_as")}
        part["files"] = {file: hashlib.sha256((root / file).read_bytes()).hexdigest() for file in files}
        out["components"][name] = {**part, "sha256": identity.digest(part), "same_answers_as": instrument["components"][name].get("same_answers_as", [])}
    out["sha256"] = identity.digest({key: value for key, value in out.items() if key != "sha256"})
    return out


def view_of(case: dict) -> AnnotatedView:
    return AnnotatedView(case["name"], tuple(AnnotatedToken(**token) for token in case["tokens"]), case["text"])


def complexes_of(case: dict, rules: morphology.Rules) -> tuple[list[dict], list[dict]]:
    """Both layers of a reference text, the way a corpus makes them."""
    judged = {token["index"]: morphology.judge(rules, token["text"], token["pos"], token["lemma"], *morphology.features("|".join(f"{key}={value}" for key, value in sorted(token["morph"].items()))))
              for token in case["tokens"]}
    return layers.verbal_complexes(case["name"], view_of(case).tokens, {index: row._asdict() for index, row in judged.items() if row.stated})


def conformance(root: Path = HERE) -> list[str]:
    """What the bundle answers differently from its reference answers. No model needed."""
    instrument, wrong = read_instrument(root), []
    rules = morphology.load_rules(root / RULES)
    with (root / RULES / "vectors.csv").open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            have = morphology.judge(rules, *(row[name] for name in ("form", "upos", "lemma", "mood", "tense", "person", "number")))._asdict()
            have["stated"] = "TRUE" if have["stated"] else "FALSE"
            wrong += [f"morphology {row['form']!r}: {name}" for name in have if have[name] != row[name]]
    with (root / "conformance/word_count.csv").open(encoding="utf-8", newline="") as handle:
        wrong += [f"word count {row['form']!r}" for row in csv.DictReader(handle) if word_count.counts_as_word(row["form"]) != (row["counts"] == "yes")]
    for case in json.loads((root / "conformance/texts.json").read_text(encoding="utf-8"))["texts"]:
        if [cx.to_dict() for cx in verbal_complex.derive(view_of(case))] != case["verbal_complexes"]:
            wrong.append(f"verbal complexes v2 of {case['name']}")
        if list(complexes_of(case, rules)) != case["layer"]:
            wrong.append(f"verbal complexes of {case['name']}")
    wrong += lemma_conformance(instrument, root)
    wrong += preparation_problems(instrument)
    cases = json.loads((root / "conformance/identity.json").read_text(encoding="utf-8"))
    for case in cases["recorded"]:
        if (identity.from_radio if case["corpus"] == "corapan" else identity.from_press)(case["stored"]) != case["identity"]:
            wrong.append(f"identity {case['name']}")
    for case in cases["compare"]:
        if identity.compare(case["a"], case["b"], case["uses"], cases["instrument"]) != case["verdicts"]:
            wrong.append(f"comparison {case['name']}")
    for case in cases["updates"]:
        if identity.updates(case["recorded"], cases["instrument"], case["layers"]) != case["steps"]:
            wrong.append(f"updates {case['name']}")
    for case in json.loads((root / "conformance/approval.json").read_text(encoding="utf-8"))["cases"]:
        if (approval.refusal(case["instrument"], case.get("component", "verbal_complexes")) is None) != case["usable"]:
            wrong.append(f"approval {case['name']}")
    groups = instrument["approval"]["verbal_complexes"]["groups"]
    if set(verbal_complex_v3.CONSTRUCTIONS) != {verb for group in groups.values() for verb in group.get("verbs", [])}:
        wrong.append("the approval does not name the verbs the rules apply")
    if "-candidate" not in instrument["id"] and (refused := approval.refusal(instrument, "verbal_complexes")):
        wrong.append(refused)
    if sealed(instrument, root) != instrument:
        wrong.append("INSTRUMENT.json does not state the digests of the files beside it: seal the bundle in its canonical home")
    if rules.correction_sha256 not in instrument["components"]["morphology"]["same_answers_as"] or rules.version != instrument["components"]["morphology"]["version"]:
        wrong.append("INSTRUMENT.json names another correction than the rules")
    if verbal_complex_v3.RULES_VERSION != instrument["components"]["verbal_complexes"]["id"] or word_count.WORD_COUNT != instrument["components"]["word_count"]["id"]:
        wrong.append("INSTRUMENT.json names another rule version than the modules")
    return wrong


def preparation_problems(instrument: dict) -> list[str]:
    """A profile that states the identity of a prepared text states it once: the digest is that of its parts, and every text it produces names it."""
    wrong = []
    for profile, medium in instrument["profiles"].items():
        stated = medium.get("punct_2")
        if not stated:
            continue
        parts = {key: stated[key] for key in ("preparation", "model_sha256", "settings_sha256", "rules_version", "port_version")}
        if identity.digest(parts) != stated["identity_sha256"]:
            wrong.append(f"{profile}: the punct_2 identity is not the digest of its parts")
        mark = f"punctuation_policy=punct_2:{stated['identity_sha256'][:16]}"
        if any(mark not in text for text in medium["text_preparation"]) or any(mark in text for text in (medium.get("earlier") or {}).get("text_preparation", ())):
            wrong.append(f"{profile}: the produced and the earlier text do not agree with the stated punct_2 identity")
    return wrong


def lemma_conformance(instrument: dict, root: Path = HERE) -> list[str]:
    """The reference cases of the lemma layer, with its rules on and with each of two switched off, and the words of its approval."""
    wrong, cases = [], json.loads((root / "conformance/lemmas.json").read_text(encoding="utf-8"))
    try:
        on = lemmas.load_rules(root, instrument)
    except lemmas.Refused as error:
        return [f"lemma tables: {error}"]
    for case in cases["cases"]:
        given = (case["form"], case["upos"], case["lemma"], case.get("start", False), tuple(case.get("around") or (None, None, None)))
        if list(lemmas.judge(on._replace(off=frozenset(), cache={}), *given)) != case["on"]:
            wrong.append(f"lemma of {case['form']!r}")
        for rule in ("CLITIC_HOST", "NO_INFINITIVE"):                           # the other state of each switch, for the same files
            if list(lemmas.judge(on._replace(off=frozenset({rule}), cache={}), *given)) != case.get(f"{rule.lower()}_off", case["on"]):
                wrong.append(f"lemma of {case['form']!r} with {rule} switched off")
    groups = instrument["approval"]["lemmas"]["groups"]
    if sorted(rule for group in groups.values() for rule in group["rules"]) != sorted(lemmas.RULES):
        wrong.append("the approval of the lemmas does not name every rule once")
    if instrument["components"]["lemmas"]["id"] != lemmas.VERSION_ID:
        wrong.append("INSTRUMENT.json names another lemma version than the module")
    return wrong


def parser_conformance(root: Path = HERE, *, threads: int | None = None) -> list[str]:
    """Problems of this environment, then every reference text whose parse is not the recorded one."""
    instrument = read_instrument(root)
    problems = parsing.environment_problems(instrument)
    if problems:
        return problems
    parser, wrong = parsing.Parser(instrument, threads=threads), []
    for case in json.loads((root / "conformance/texts.json").read_text(encoding="utf-8"))["texts"]:
        found = parser.parse(case["text"], name=case["name"], sentence_starts=case["sentence_starts"])
        if found.tokens != view_of(case).tokens or found.sentence_contract != case["sentence_contract"]:
            wrong.append(f"parse of {case['name']}")
    return wrong


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check").add_argument("--sha256")
    commands.add_parser("parser").add_argument("--threads", type=int)
    copying = commands.add_parser("copy")
    copying.add_argument("target", type=Path)
    copying.add_argument("--candidate", action="store_true", help="hand a candidate to a working branch of another repository; never to a main branch")
    commands.add_parser("seal")
    args = parser.parse_args(argv)
    if args.command == "seal":
        (HERE / "INSTRUMENT.json").write_text(json.dumps(sealed(read_instrument()), indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    wrong = parser_conformance(threads=args.threads) if args.command == "parser" else conformance()
    if args.command == "check" and args.sha256 and args.sha256 != tree_sha256():
        wrong.append(f"the bundle is {tree_sha256()}, pinned is {args.sha256}")
    if args.command == "copy" and not args.candidate and "-candidate" in read_instrument()["id"]:
        wrong.append("a candidate is not handed to another repository")
    if args.command == "copy" and not wrong:
        if args.target.name != HERE.name or args.target.parent.name != "contracts":
            wrong.append(f"the target has to be contracts/{HERE.name} of a repository")
        elif (args.target / ".git").exists() or args.target.resolve() == HERE:
            wrong.append("the target is this bundle or a repository of its own")
        else:
            if args.target.exists():
                shutil.rmtree(args.target)
            shutil.copytree(HERE, args.target, ignore=shutil.ignore_patterns("__pycache__"))
            if tree_sha256(args.target) != tree_sha256():
                wrong.append("the copy is not identical")
    for line in wrong:
        print("FAIL", line)
    print("bundle", tree_sha256(), "instrument", read_instrument()["sha256"], "FAILED" if wrong else "OK")
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main())
