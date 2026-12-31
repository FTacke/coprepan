"""The shared Linguistic Annotation in this repository (CPD-0094, PREPARED, NOT ACTIVE): the copy is the pinned one, another copy is refused, and the active
annotator of the press still says the same as the bundle. The rules themselves are tested in their canonical home and by ``bundle.py check``."""

from __future__ import annotations

import ast
import json
import shutil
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


def test_an_edited_copy_is_refused_before_it_runs(tmp_path):
    shutil.copytree(REPO / PIN["path"], tmp_path / PIN["path"])
    (tmp_path / release_contract.PINS_PATH).parent.mkdir(parents=True)
    shutil.copy(REPO / release_contract.PINS_PATH, tmp_path / release_contract.PINS_PATH)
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


def test_one_document_of_the_press():
    tokens = [{"token_id": f"d:{n}", "form": form, "upos": upos, "lemma": lemma, "morph": json.dumps(morph)} for n, (form, upos, lemma, morph) in enumerate([
        ("casa", "NOUN", "casa", {"Gender": "Fem"}), ("hablamos", "VERB", "hablar", {"Mood": "Ind", "Number": "Plur", "Person": "1", "Tense": "Pres"}),
        ("acordás", "VERB", "acordás", {"Mood": "Ind", "Number": "Sing", "Person": "3", "Tense": "Past"})])]
    stated = json.dumps(nlp_annotation.instrument_identity())
    rows, document = shared_annotation.morph_post(stated, tokens, input_sha256="c" * 64)
    assert [row["token_id"] for row in rows] == ["d:1", "d:2"] and (document["n_rows"], document["correction_id"]) == (2, "morph_es_3")
    assert rows[1]["post_tense"] == "Pres" and json.loads(document["annotation_identity"])["profile"] == shared_annotation.PROFILE
    with pytest.raises(shared_annotation.load().morphology.DoubleCorrection):
        shared_annotation.morph_post(stated, tokens, input_sha256="c" * 64, existing_layers=["morph_post"])


def test_nothing_productive_uses_it_yet():
    users = [path.name for path in (REPO / "src/coprepan").rglob("*.py") if path.name != "shared_annotation.py" and any(
        "shared_annotation" in (getattr(node, "module", None) or "") + " ".join(alias.name for alias in node.names)
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(node, (ast.Import, ast.ImportFrom)))]
    assert users == []
