"""The rules of the layer ``morph_post`` in Python (PREPARED, NOT ACTIVE): the bundle's vectors, its pins, no second correction."""

from __future__ import annotations

import ast
import csv
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

from coprepan import nlp_postcorrection as post

REPO = Path(__file__).resolve().parents[1]
BUNDLE = REPO / "contracts" / "morph-post-v1"
MODULE = REPO / "src" / "coprepan" / "nlp_postcorrection.py"
INPUTS = ("form", "upos", "lemma", "mood", "tense", "person", "number")


@pytest.fixture(scope="module")
def rules():
    return post.load_rules(BUNDLE)


def vectors():
    with (BUNDLE / "vectors.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def judged(rules, row):
    return post.judge(rules, *(row[name] for name in INPUTS))


def test_every_vector_of_the_bundle(rules):
    rows, wrong = vectors(), []
    for row in rows:
        have = judged(rules, row)._asdict()
        have["stated"] = "TRUE" if have["stated"] else "FALSE"
        wrong += [(row["form"], row["upos"], name, row[name], value) for name, value in have.items() if row[name] != value]
    assert rows and wrong == []
    digest = json.loads((BUNDLE / "DIGEST.json").read_bytes())
    assert (rules.correction_id, rules.version, rules.bundle_sha256) == ("morph_es_3", 3, digest["bundle_sha256"])
    # a missing value is None or "", and a repeated observation is judged once
    first = post.judge(rules, "tuvo", "VERB", "tener", None, None, None, None)
    assert first is post.judge(rules, "tuvo", "VERB", "tener", "", "", "", "")


def test_a_second_pass_on_corrected_values_corrects_nothing(rules):
    corrected = [(row, out) for row in vectors() if (out := judged(rules, row)).rule_id]
    assert any(out.rule_id != "LEMMA" for _, out in corrected)
    for row, out in corrected:
        again = post.judge(rules, row["form"], row["upos"], out.post_lemma, out.post_mood, out.post_tense, out.post_person,
                           out.post_number)
        assert (again.rule_id, again.post_lemma, again.post_mood) == ("", "", ""), (row, out, again)


@pytest.mark.parametrize("name", post.BUNDLE_FILES)
def test_a_changed_or_missing_bundle_file_is_refused(tmp_path, name):
    bundle = Path(shutil.copytree(BUNDLE, tmp_path / "bundle"))
    (bundle / name).write_bytes((bundle / name).read_bytes() + b"\n")
    with pytest.raises(post.BundleRefused, match=name.replace(".", r"\.")):
        post.load_rules(bundle)
    (bundle / name).unlink()
    with pytest.raises(post.BundleRefused, match="cannot be read"):
        post.load_rules(bundle)


def test_a_new_file_digest_without_the_bundle_digest_is_refused(tmp_path):
    bundle = Path(shutil.copytree(BUNDLE, tmp_path / "bundle"))
    changed = (bundle / "lemma_rules.csv").read_bytes() + b"inventa,VERB,inventar,form_of_one_verb\n"
    (bundle / "lemma_rules.csv").write_bytes(changed)
    digest = json.loads((bundle / "DIGEST.json").read_bytes())
    digest["files"]["lemma_rules.csv"] = hashlib.sha256(changed).hexdigest()
    (bundle / "DIGEST.json").write_bytes(json.dumps(digest).encode("utf-8"))
    with pytest.raises(post.BundleRefused, match="bundle_sha256"):
        post.load_rules(bundle)


def test_features_reads_both_encodings():
    ud = "Mood=Ind|Number=Sing|Person=1,3|Tense=Past|VerbForm=Fin"
    text = '{"Mood":"Ind","Number":"Sing","Person":"1,3","Tense":"Past","VerbForm":"Fin"}'
    assert post.features(ud) == post.features(text) == ("Ind", "Past", "1,3", "Sing")
    assert post.features('{"Mood":"Imp","Person":["1","3"]}') == ("Imp", "", "1,3", "")
    assert post.features("Number[psor]=Plur|Number=Sing") == ("", "", "", "Sing")
    assert post.features(None) == post.features("") == post.features("_") == post.features("{}") == ("", "", "", "")
    for broken in ("Mood", "Mood=Ind|", "{not json"):
        with pytest.raises(ValueError):
            post.features(broken)


def test_double_correction_is_refused():
    post.refuse_double(["tokens", "sentences"])
    for layers in (["tokens", "morph_post"], {"morph_post": {}}, "morph_post"):
        with pytest.raises(post.DoubleCorrection):
            post.refuse_double(layers)


def imported(path: Path) -> list[str]:
    """Every module name an import statement of ``path`` mentions, relative ones with their leading dots."""
    names: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = "." * node.level + (node.module or "")
            names += [base, *(f"{base}.{alias.name}" for alias in node.names)]
    return names


def test_the_module_stands_alone_and_nothing_productive_imports_it():
    own = imported(MODULE)
    assert own and [name for name in own if name.startswith(".") or name.split(".")[0] not in sys.stdlib_module_names] == []
    users = [path.name for path in (REPO / "src" / "coprepan").rglob("*.py")
             if path != MODULE and any("nlp_postcorrection" in name for name in imported(path))]
    assert users == []
