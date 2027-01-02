"""The shared Linguistic Annotation in this repository (CPD-0094, PREPARED, NOT ACTIVE): the copy is the pinned one, another copy is refused, and the active
annotator of the press still says the same as the bundle. The rules themselves are tested in their canonical home and by ``bundle.py check``."""

from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from coprepan import nlp_annotation, release_contract, shared_annotation, text_normalization, text_types

REPO = Path(__file__).resolve().parents[1]
PIN = json.loads((REPO / release_contract.PINS_PATH).read_text(encoding="utf-8"))["contracts"][shared_annotation.CONTRACT]


def test_the_copy_is_the_pinned_one_and_gives_its_reference_answers():
    bundle = shared_annotation.load()
    assert bundle.conformance() == []
    assert (bundle.tree_sha256(), bundle.read_instrument()["sha256"]) == (PIN["bundle_sha256"], PIN["instrument_sha256"])
    assert PIN["canonical_home"] == "corapan"


def _checkout(folder):
    shutil.copytree(REPO / PIN["path"], folder / PIN["path"], ignore=shutil.ignore_patterns("__pycache__"))
    (folder / release_contract.PINS_PATH).parent.mkdir(parents=True)
    shutil.copy(REPO / release_contract.PINS_PATH, folder / release_contract.PINS_PATH)


def test_a_second_start_is_not_refused_because_of_a_cache_of_the_first(tmp_path):
    """As in production: Python may write caches, and every start compares the digest again."""
    _checkout(tmp_path)
    say = "import sys, pathlib; from coprepan import shared_annotation as s; b = s.load(pathlib.Path(sys.argv[1])); print(len(b.layers.COLUMNS), sys.dont_write_bytecode)"
    env = {name: value for name, value in os.environ.items() if name != "PYTHONDONTWRITEBYTECODE"} | {"PYTHONPATH": str(REPO / "src")}
    for _ in range(2):
        done = subprocess.run([sys.executable, "-c", say, str(tmp_path)], capture_output=True, text=True, env=env)
        assert (done.returncode, done.stdout.split()) == (0, ["9", "False"]), done.stderr
    assert not list(tmp_path.rglob("__pycache__"))


def test_an_edited_copy_is_refused_before_it_runs(tmp_path):
    _checkout(tmp_path)
    code = tmp_path / PIN["path"] / "bundle.py"
    code.write_text("raise SystemExit('ran')\n" + code.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    with pytest.raises(shared_annotation.SharedAnnotationRefused, match="never edited here"):
        shared_annotation.load(tmp_path)


def test_the_active_annotator_is_the_instrument_of_the_bundle():
    """Until the press annotates through the bundle, its own module may not drift from it."""
    bundle = shared_annotation.load()
    instrument, stated = bundle.read_instrument(), nlp_annotation.instrument_identity()
    assert bundle.identity.updates(bundle.identity.from_press(stated), instrument, ()) == []
    pins = {name: version for name, version in nlp_annotation.RUNTIME_PINS.items() if name in instrument["libraries"]}
    assert pins == {name: versions[0] for name, versions in instrument["libraries"].items()}
    assert instrument["profiles"][shared_annotation.PROFILE]["text_preparation"][0] == f"normalization={text_normalization.VERSION}; text_types={text_types.VERSION}"


def test_the_radio_s_prepared_text_is_never_the_press_s():
    """punct_2 is the radio's text preparation (CO.RA.PAN D248). The press keeps its own text: its profile names that alone, and a press record claiming punct_2 is not current."""
    bundle = shared_annotation.load()
    instrument = bundle.read_instrument()
    press, radio = instrument["profiles"][shared_annotation.PROFILE], instrument["profiles"]["radio/v1"]
    assert not any("punct_2" in text for text in press["text_preparation"]) and "earlier" not in press and "punct_2" not in press
    claimed = bundle.identity.from_press(nlp_annotation.instrument_identity())
    claimed["components"]["text_preparation"]["id"] = radio["text_preparation"][0]
    assert "parse" in bundle.identity.updates(claimed, instrument, ())


def test_one_document_of_the_press():
    tokens = [{"token_id": f"d:{n}", "form": form, "upos": upos, "lemma": lemma, "morph": json.dumps(morph)} for n, (form, upos, lemma, morph) in enumerate([
        ("casa", "NOUN", "casa", {"Gender": "Fem"}), ("hablamos", "VERB", "hablar", {"Mood": "Ind", "Number": "Plur", "Person": "1", "Tense": "Pres"}),
        ("acordás", "VERB", "acordás", {"Mood": "Ind", "Number": "Sing", "Person": "3", "Tense": "Past"})])]
    stated = json.dumps(nlp_annotation.instrument_identity())
    rows, document = shared_annotation.morph_post(stated, tokens, input_sha256="c" * 64)
    assert [row["token_id"] for row in rows] == ["d:1", "d:2"] and (document["n_rows"], document["correction_id"]) == (2, shared_annotation.load().read_instrument()["components"]["morphology"]["id"])
    assert rows[1]["post_tense"] == "Pres" and json.loads(document["annotation_identity"])["profile"] == shared_annotation.PROFILE
    with pytest.raises(shared_annotation.load().morphology.DoubleCorrection):
        shared_annotation.morph_post(stated, tokens, input_sha256="c" * 64, existing_layers=["morph_post"])


def test_nothing_productive_uses_it_while_nothing_is_switched_on():
    """Its one user is the layer registry, and as committed it loads nothing of it (LA-P2, prepared and inactive)."""
    users = [path.name for path in (REPO / "src/coprepan").rglob("*.py") if path.name != "shared_annotation.py" and any(
        "shared_annotation" in (getattr(node, "module", None) or "") + " ".join(alias.name for alias in node.names)
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(node, (ast.Import, ast.ImportFrom)))]
    assert users == ["linguistic_layers.py"]
    say = ("from coprepan import linguistic_layers as L, shared_annotation as s; on = L.load_switches().on; "
           "print(len(on), s.load.cache_info().currsize)")
    done = subprocess.run([sys.executable, "-c", say], capture_output=True, text=True, env=os.environ | {"PYTHONPATH": str(REPO / "src")})
    assert (done.returncode, done.stdout.split()) == (0, ["0", "0"]), done.stderr
