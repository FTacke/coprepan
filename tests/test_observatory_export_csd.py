"""The CSD composition of the Observatory export on a small synthetic store, read through the dataset's own reader.

Needs the CANDIDATE pins pyarrow/duckdb (skipped without them). Everything is written below ``tmp_path``.
"""

import json

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("duckdb")

from coprepan import observatory_export as E  # noqa: E402
from coprepan.csd import release as R, spec as S, verify  # noqa: E402
from coprepan.csd.intake import Intake  # noqa: E402
from coprepan.csd.store import Store  # noqa: E402

WORDS = ("body", "title", "subtitle", "subheading", "caption")
SPEC = {
    "corpus": "synthetic", "name": "synthetic-press/1",
    "tables": [
        {"name": "documents", "kind": "release_wide", "base": "document", "doc_column": "document_id",
         "layers": {"document": ["country_id", "outlet_id", "publication_month"], "core": ["core_ruleset", "core_decision"],
                    "nlp": ["nlp_parser_words_by_text_type"], "provenance": ["fetch_started_at"]}},
        {"name": "relations", "kind": "release_wide", "base": "reuse", "doc_column": "document_id",
         "layers": {"reuse": ["relation", "target_document_id", "text_match"]}},
    ],
    "layers": {**{name: {"version": {"constant": f"{name}/1"}, "status": "ACCEPTED_WITH_LIMITATION"} for name in ("document", "core", "nlp", "provenance")},
               "reuse": {"version": {"constant": "text-reuse/2"}, "status": "ACCEPTED_WITH_LIMITATION", "scope": "release"}},
    "documents_table": "documents", "cluster": ["country_id", "publication_month"], "cluster_null": "undated",
}
TYPES = {"documents": {**{c: "str" for c in ("country_id", "outlet_id", "publication_month", "core_ruleset", "core_decision", "fetch_started_at")},
                       "nlp_parser_words_by_text_type": "json"},
         "relations": {c: "str" for c in ("relation", "target_document_id", "text_match")}}


def key(i):
    return f"x:doc:{i:04d}:v:aaa"


def doc(i, words, *, country="ar", outlet="ar_a", month="2026-11", decision="ACCEPT", relations=()):
    tables = {"documents": {"document": [{"country_id": country, "outlet_id": outlet, "publication_month": month}],
                            "core": [{"core_ruleset": "content-quality/5", "core_decision": decision}],
                            "nlp": [{"nlp_parser_words_by_text_type": words}], "provenance": [{"fetch_started_at": "2026-12-08T07:41:13Z"}]}}
    if relations:
        tables["relations"] = {"reuse": [{"relation": r, "target_document_id": key(t), "text_match": m} for r, t, m in relations]}
    return key(i), tables


DOCS = [
    doc(1, dict(zip(WORDS, (100, 5, 4, 3, 2)))),
    doc(2, {"body": 50, "title": 1}, relations=[("syndicated_copy_of", 1, "near_identical"), ("syndicated_copy_of", 4, "near_identical")]),
    doc(3, {"body": 30}, relations=[("duplicate_of", 1, "exact"), ("syndicated_copy_of", 4, "contained")]),
    doc(4, {"body": 20}, country="bo", outlet="bo_a", month=None),
    doc(5, {"title": 7}, country="bo", outlet="bo_a", month="2027-01"),                  # annotated, but no figure for body
    doc(6, {"body": 999}, decision="UNSURE"),
]


def freeze(root, state, docs):
    store, spec = Store(root, create=True), S.load(SPEC)
    store.register_types(TYPES, source="test")
    intake = Intake(store, spec, intake_id=f"in-{state}")
    for name, tables in docs:
        intake.add_document(name, tables)
    intake.close()
    R.freeze(store, spec, state_id=state, kind="working_state", documents=intake.order, cluster_of=intake.cluster_of, binding=intake.binding,
             groups=intake.groups)
    assert verify.verify_state(store, state)["ok"]
    return store, spec


@pytest.fixture
def world(tmp_path):
    store, spec = freeze(tmp_path / "ws" / "csd" / "store", "w-20261222T100000", DOCS)
    R.freeze_release(store, spec, from_state="w-20261222T100000", release_id="rel-1", decision={"id": "D-1", "by": "test", "at": "2026-12-22"},
                     members=[key(i) for i in (1, 2, 3, 4)])
    assert verify.verify_state(store, "rel-1")["ok"]
    return E.Roots(tmp_path / "ws", tmp_path / "checkout"), store


def compositions(roots, out, state):
    """The csd block with ``state`` as the head the cycle names."""
    status = roots.runtime / "csd" / "status"
    status.mkdir(exist_ok=True)
    (status / "csd_cycle_status.json").write_text(json.dumps({"at": "2026-12-22T10:00:00Z", "outcome": "OK", "state": state}), encoding="utf-8")
    block = E.csd_block(roots, out, None, E.datetime(2026, 12, 22, 12, tzinfo=E.timezone.utc))
    read = lambda entry: json.loads((out / entry["composition_file"]).read_text(encoding="utf-8"))  # noqa: E731
    return block, read


def test_working_state_counts_accepted_documents_once(world, tmp_path):
    roots, _ = world
    block, read = compositions(roots, tmp_path / "out", "w-20261222T100000")
    state = block["working_state"]
    assert state["key"] == f"ws-{state['membership_sha256'][:16]}" and state["composition_file"] == f"composition/{state['key']}.json"
    got = read(state)
    assert (got["schema"], got["perspective"]["kind"], got["perspective"]["state_id"]) == ("coprepan-observatory-composition/v1", "working_state", "w-20261222T100000")
    assert (got["documents"], got["body_words"]) == (5, 200)                                    # the UNSURE document is shown below, not counted
    assert got["core"] == [{"decision": "ACCEPT", "ruleset": "content-quality/5", "documents": 5}, {"decision": "UNSURE", "ruleset": "content-quality/5", "documents": 1}]
    assert got["rows"] == [["ar", "ar_a", "2026-Q4", "2026-11", 3, 180, 6, 4, 3, 2], ["bo", "bo_a", "2027-Q1", "2027-01", 1, 0, 7, 0, 0, 0],
                           ["bo", "bo_a", None, None, 1, 20, 0, 0, 0, 0]]
    assert got["unknown"] == {"publication_month": 1, "outlet": 0, "body_words": 1}
    assert got["acquired"][0] == {"month_published": "2026-11", "month_fetched": "2026-12", "documents": 3, "body_words": 180}
    assert all(c["ok"] for c in got["checks"]) and len(got["checks"]) == 4


def test_a_copy_with_several_relations_is_one_document(world, tmp_path):
    roots, _ = world
    block, read = compositions(roots, tmp_path / "out", "w-20261222T100000")
    reuse = read(block["working_state"])["reuse"]
    assert (reuse["available"], reuse["instrument"], reuse["admission_status"]) == (True, "text-reuse/2", "ACCEPTED_WITH_LIMITATION") and reuse["limitation"]
    assert reuse["by_class"] == [
        {"relation": "duplicate_of", "text_match": "exact", "relations": 1, "documents": 1, "body_words": 30},
        {"relation": "syndicated_copy_of", "text_match": "contained", "relations": 1, "documents": 1, "body_words": 30},
        {"relation": "syndicated_copy_of", "text_match": "near_identical", "relations": 2, "documents": 1, "body_words": 50}]
    assert reuse["by_country"] == [{"country_id": "ar", "same_outlet_documents": 1, "same_outlet_body_words": 30, "syndicated_documents": 2,
                                    "syndicated_body_words": 80}]
    assert reuse["totals"] == {"same_outlet_documents": 1, "same_outlet_body_words": 30, "syndicated_documents": 2, "syndicated_body_words": 80,
                               "any_reuse_documents": 2, "any_reuse_body_words": 80}            # document 3 has both kinds: once in any_reuse


def test_release_is_its_own_population(world, tmp_path):
    roots, _ = world
    block, read = compositions(roots, tmp_path / "out", "w-20261222T100000")
    release = block["releases"][0]
    got = read(release)
    assert release["composition_file"] == "composition/rel-1.json" and got["perspective"]["kind"] == "release" and got["perspective"]["frozen_at"]
    assert (got["documents"], got["body_words"], release["documents"]) == (4, 200, 4) and release["verified"]["outcome"] == "PASS"
    assert release["predecessor"] is None and release["manifest_sha256"] == got["perspective"]["manifest_sha256"]


def test_a_composition_is_reused_until_members_or_layers_change(world, tmp_path):
    roots, _ = world
    out = tmp_path / "out"
    compositions(roots, out, "w-20261222T100000")
    before = {p.name: p.stat().st_mtime_ns for p in (out / "composition").iterdir()}
    block, _read = compositions(roots, out, "w-20261222T100000")
    assert block["working_state"]["composition_reused"] and block["releases"][0]["composition_reused"]
    assert {p.name: p.stat().st_mtime_ns for p in (out / "composition").iterdir()} == before
    # a new state with other members has another key; the old file is dropped by the export, not here
    freeze(roots.runtime / "csd" / "store", "w-20261222T101500", DOCS[:4])
    block, read = compositions(roots, out, "w-20261222T101500")
    assert not block["working_state"]["composition_reused"] and block["working_state"]["key"] + ".json" not in before
    assert read(block["working_state"])["documents"] == 4
    # the same members in other layers, or a file whose checks failed: computed again under the same name
    path = out / block["working_state"]["composition_file"]
    for change in (lambda d: d["perspective"].update(layers_key="0" * 64), lambda d: d["checks"][0].update(ok=False), lambda d: d.update(composer="other")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        change(doc)
        path.write_text(json.dumps(doc), encoding="utf-8")
        block, read = compositions(roots, out, "w-20261222T101500")
        assert not block["working_state"]["composition_reused"] and all(c["ok"] for c in read(block["working_state"])["checks"])


def test_an_unverified_state_gives_no_figures(world, tmp_path):
    roots, store = world
    (store.root / "seals" / "w-20261222T100000.json").unlink()
    block, _read = compositions(roots, tmp_path / "out", "w-20261222T100000")
    state = block["working_state"]
    assert state["composition_file"] is None and "not verified" in state["composition_reason"] and state["documents"] == 6
    assert block["releases"][0]["composition_file"] == "composition/rel-1.json"                  # the other perspective stands
    assert tmp_path.name not in json.dumps(block)


#: SPEC with the column of the second, named count: a stand-off layer of documents
BY_FORM = {**SPEC, "tables": [{**SPEC["tables"][0], "layers": {**SPEC["tables"][0]["layers"], "words_by_form": ["words_by_form"]}}, SPEC["tables"][1]],
           "layers": {**SPEC["layers"], "words_by_form": {"version": {"constant": "phs-word-count/v1"}, "status": "ACCEPTED_WITH_LIMITATION"}}}


def test_words_by_form_stands_beside_body_words_or_is_not_available(world, tmp_path):
    roots, _ = world
    block, read = compositions(roots, tmp_path / "out", "w-20261222T100000")
    got = read(block["working_state"])["words_by_form"]
    assert (got["rule"], got["available"], got["words"], got["rows"]) == ("phs-word-count/v1", False, None, None)
    assert got["reason"] == "this state carries no column words_by_form"

    def state(name, values):
        store, spec = Store(roots.runtime / "csd" / "store"), S.load(BY_FORM)
        store.register_types({"documents": {"words_by_form": "int"}}, source="test")
        intake = Intake(store, spec, intake_id=f"in-{name}")
        for (dvid, tables), n in zip(DOCS, values):
            extra = {} if n is None else {"words_by_form": [{"words_by_form": n}]}
            intake.add_document(dvid, {**tables, "documents": {**tables["documents"], **extra}})
        intake.close()
        R.freeze(store, spec, state_id=name, kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
                 binding=intake.binding, groups=intake.groups)
        assert verify.verify_state(store, name)["ok"]
        block, read = compositions(roots, tmp_path / name, name)        # a directory of its own: the same segments keep a file
        return read(block["working_state"])

    got = state("w-20261223T100000", (90, 45, 30, 19, 0, 900))                        # the last one is not accepted
    by_form = got["words_by_form"]
    assert (got["body_words"], by_form["available"], by_form["words"]) == (200, True, 184) and "reason" not in by_form
    assert by_form["cols"] == ["country_id", "outlet_id", "quarter", "month", "words"]
    assert by_form["rows"] == [["ar", "ar_a", "2026-Q4", "2026-11", 165], ["bo", "bo_a", "2027-Q1", "2027-01", 0], ["bo", "bo_a", None, None, 19]]
    assert [r[:4] for r in by_form["rows"]] == [r[:4] for r in got["rows"]]

    lacking = state("w-20261224T100000", (90, None, 30, 19, 0, 900))["words_by_form"]
    assert (lacking["available"], lacking["words"], lacking["rows"]) == (False, None, None)
    assert lacking["reason"] == "1 accepted document(s) have no value"
