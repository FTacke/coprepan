"""crosscorpus-scientific-dataset/v1: CO.PRE.PAN's own identities reproduce every conformance vector (contract section 13).

The vectors are the vendored, unedited copy of draft revision 3 (CO.RA.PAN commit a1110a2fa). Standard library only; the reader
vector, which needs pyarrow and DuckDB, is executed in ``tests/test_csd_store.py``.
"""

import json
from pathlib import Path

import pytest

from coprepan.csd import CONTRACT, CONTRACT_COMMIT, CONTRACT_REVISION
from coprepan.csd.identity import (bound_part_id, canonical, catalogue_entry_problems, content_digest, membership_sha256,
                                   registry_head_problems, types_sha256)

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "contracts" / "crosscorpus-scientific-dataset-v1"
VECTORS = json.loads((BUNDLE / "conformance" / "VECTORS.json").read_text(encoding="utf-8"))
VECTORS_REV4 = json.loads((BUNDLE / "conformance" / "VECTORS_REV4.json").read_text(encoding="utf-8"))
ADOPTED_DIGEST = "aba2663e9853777d41a49ff3bb41801d82bb41f1bdf6ddd08579b201a8219d99"      # text 4.2, CO.RA.PAN bf6947468 (D223)
VECTORS_41 = json.loads((BUNDLE / "conformance" / "VECTORS_TEXT_4_1.json").read_text(encoding="utf-8"))


def test_the_vendored_bundle_is_the_pinned_one():
    pins = json.loads((ROOT / "config" / "crosscorpus" / "contract_pins.json").read_text(encoding="utf-8"))
    pin = pins["contracts"][CONTRACT]
    assert pin["taken_from_commit"] == CONTRACT_COMMIT
    assert pin["revision"] == VECTORS_REV4["revision"] == 4          # the revision of the text; vector set 4 adds VECTORS_REV4.json
    assert pin["vector_set"] == 4 and pin["files"] == 4
    assert VECTORS["revision"] == CONTRACT_REVISION == 3             # the revision a manifest records by default (section 7)
    from coprepan.release_contract import bundle_digest

    assert bundle_digest(BUNDLE) == pin["bundle_sha256"] == ADOPTED_DIGEST
    assert VECTORS["contract"] == CONTRACT
    # 2026-12-22 (CPD-0069): the pin said activated=false although the contract was in productive use since 2026-12-17
    # (release coprepan-csd-2026-12-17.001); the pin states the activation with its authority and the release
    activation = pin["joint_adoption"]["activation"]
    assert pin["status"] == "ADOPTED" and pin["joint_adoption"]["activated"] is True
    assert activation["release"] == "coprepan-csd-2026-12-17.001" and activation["coprepan_record"] == "CPD-0069"
    # the text 4.1, 4.0 and 3.3 bundles stay named as previous revisions, unchanged
    assert pin["previous_revisions"][0]["bundle_sha256"] == "3e3baa9a0098d573fbd7f32c202ed0920cee1d2d75b13b8fdad737dee3b00e99"
    assert pin["previous_revisions"][1]["bundle_sha256"] == "7150c214ebb0a3717ad2b19b9eeb51949b7c358ad48a177aca43aa986aed4f33"
    assert pin["previous_revisions"][2]["bundle_sha256"] == "38a5128ee82f25812af5af344318eda418d6a8e3ca52dc35358554b093dce398"


def test_text_4_1_a_null_column_reads_as_json_and_structural_columns_enter_no_digest():
    case = VECTORS_41["layer_part"]
    own = [c for c in case["catalogue_columns"] if c not in VECTORS_41["structural_columns"]]
    assert own == case["layer_columns"]
    decoded = [{c: (json.loads(v) if v is not None and case["types"][c] in ("json", None) else v)
                for c, v in ((c, case["stored"][c][i]) for c in own)} for i in range(len(case["rows"]))]
    assert decoded == case["rows"]
    assert content_digest(case["document_id"], case["layer"], own, decoded) == case["content_digest"]
    assert types_sha256(VECTORS_41["types_sha256"]["types"]) == VECTORS_41["types_sha256"]["types_sha256"]
    from coprepan.csd import verify

    assert list(verify.STRUCTURAL_COLUMNS) == VECTORS_41["structural_columns"]


@pytest.mark.parametrize("case", VECTORS["canonical"], ids=lambda c: c["canonical"][:24])
def test_canonical(case):
    assert canonical(case["value"]) == case["canonical"]


@pytest.mark.parametrize("case", VECTORS["part_digest"], ids=lambda c: f"{c['document_id']}/{c['layer']}")
def test_part_digest(case):
    assert content_digest(case["document_id"], case["layer"], case["columns"], case["rows"]) == case["content_digest"]


@pytest.mark.parametrize("case", VECTORS["bound_part_id"], ids=lambda c: c["part_id"][:12])
def test_bound_part_id(case):
    assert bound_part_id(case["content_digest"], case["binds"], case["anchor"]) == case["part_id"]


@pytest.mark.parametrize("case", VECTORS["catalogue_entry"], ids=lambda c: c.get("note", "valid"))
def test_catalogue_entry(case):
    assert (catalogue_entry_problems(case["entry"]) == []) == case["valid"]


@pytest.mark.parametrize("case", VECTORS["membership_sha256"], ids=lambda c: str(len(c["document_ids"])))
def test_membership_sha256(case):
    assert membership_sha256(case["document_ids"]) == case["membership_sha256"]


@pytest.mark.parametrize("case", VECTORS["types_sha256"], ids=lambda c: c["types_sha256"][:12])
def test_types_sha256(case):
    assert types_sha256(case["types"]) == case["types_sha256"]


@pytest.mark.parametrize("case", VECTORS["registry_head"]["cases"], ids=lambda c: c["note"])
def test_registry_head(case):
    epochs = [[line.encode("utf-8") for line in epoch] for epoch in VECTORS["registry_head"]["epochs"]]
    assert (registry_head_problems(epochs, case["head"]) == []) == case["valid"]


def test_a_forged_opening_is_refused():
    epochs = [[line.encode("utf-8") for line in epoch] for epoch in VECTORS["registry_head"]["epochs"]]
    opening = json.loads(epochs[1][0])
    opening["sealed_head"]["lines"] = 2
    forged = [epochs[0], [json.dumps(opening, sort_keys=True).encode("utf-8")]]
    assert registry_head_problems(forged, {"epoch": 1, "lines": 1, "last_line_sha256": "x"}) != []


def test_every_vector_kind_is_covered():
    covered = {"canonical", "part_digest", "bound_part_id", "catalogue_entry", "membership_sha256", "types_sha256",
               "registry_head", "reader"}
    assert set(VECTORS) - {"contract", "revision", "status"} == covered


def test_floats_nan_and_column_order():
    with pytest.raises(ValueError):
        canonical(float("nan"))
    rows = [{"b": 1, "a": "x"}]
    assert content_digest("d", "l", ["b", "a"], rows) == content_digest("d", "l", ["a", "b"], rows)
    with pytest.raises(ValueError):
        content_digest("d", "l", ["document_id", "a"], rows)


def test_proposed_revision4_vectors_recompute():
    """The vectors CO.PRE.PAN proposes for revision 4 (open points 6 and 7; docs/crosscorpus) are what this implementation
    computes. A proposal, not the vendored contract: they only use revision-3 functions."""
    import hashlib

    p = json.loads((ROOT / "docs" / "crosscorpus" / "CSD_REV4_PROPOSAL_VECTORS_2026-12-14.json").read_text(encoding="utf-8"))
    for part in p["corpus_scoped"]["parts"]:
        d = content_digest(part["key"], part["layer"], part["columns"], part["rows"])
        assert d == part["content_digest"] and bound_part_id(d, part["binds"], part["anchor"]) == part["part_id"]
    cs = p["corpus_scoped"]
    assert hashlib.sha256(canonical(cs["groups"]).encode("utf-8")).hexdigest() == cs["groups_sha256"]
    assert hashlib.sha256(canonical(cs["groups_sha256_refused"]["groups"]).encode("utf-8")).hexdigest() != cs["groups_sha256"]
    td = p["table_delta"]
    change = td["delta"]["table_changes"][td["table"]]
    binding = dict(td["previous_binding"])
    for doc in change["documents"]:
        rows = change["rows"][doc]
        binding.pop(doc, None)
        if rows:                                                  # no rows: the document has no part in this table
            binding[doc] = bound_part_id(content_digest(doc, td["layer"], ["target_document_id", "text_match"], rows), td["binds"], None)
    assert binding == td["expected_binding"]
    assert sorted(set(binding.values()) - set(td["previous_binding"].values())) == td["expected_parts_new"]
