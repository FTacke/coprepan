"""crosscorpus-scientific-dataset/v1: CO.PRE.PAN's own identities reproduce every conformance vector (contract section 13).

The vectors are the vendored, unedited copy of draft revision 2 (CO.RA.PAN commit 11d6b4dd5). Standard library only.
"""

import json
from pathlib import Path

import pytest

from coprepan.csd import CONTRACT, CONTRACT_COMMIT
from coprepan.csd.identity import bound_part_id, canonical, content_digest

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "contracts" / "crosscorpus-scientific-dataset-v1"
VECTORS = json.loads((BUNDLE / "conformance" / "VECTORS.json").read_text(encoding="utf-8"))


def test_the_vendored_bundle_is_the_pinned_one():
    pins = json.loads((ROOT / "config" / "crosscorpus" / "contract_pins.json").read_text(encoding="utf-8"))
    pin = pins["contracts"][CONTRACT]
    assert pin["taken_from_commit"] == CONTRACT_COMMIT
    from coprepan.release_contract import bundle_digest

    assert bundle_digest(BUNDLE) == pin["bundle_sha256"]
    assert VECTORS["contract"] == CONTRACT


@pytest.mark.parametrize("case", VECTORS["canonical"], ids=lambda c: c["canonical"][:24])
def test_canonical(case):
    assert canonical(case["value"]) == case["canonical"]


@pytest.mark.parametrize("case", VECTORS["part_digest"], ids=lambda c: f"{c['document_id']}/{c['layer']}")
def test_part_digest(case):
    assert content_digest(case["document_id"], case["layer"], case["columns"], case["rows"]) == case["content_digest"]


@pytest.mark.parametrize("case", VECTORS["bound_part_id"], ids=lambda c: c["part_id"][:12])
def test_bound_part_id(case):
    assert bound_part_id(case["content_digest"], case["binds"], case["anchor"]) == case["part_id"]


def test_every_vector_kind_is_covered():
    assert set(VECTORS) - {"contract", "revision", "status"} == {"canonical", "part_digest", "bound_part_id"}


def test_floats_nan_and_column_order():
    with pytest.raises(ValueError):
        canonical(float("nan"))
    rows = [{"b": 1, "a": "x"}]
    assert content_digest("d", "l", ["b", "a"], rows) == content_digest("d", "l", ["a", "b"], rows)
    with pytest.raises(ValueError):
        content_digest("d", "l", ["document_id", "a"], rows)
