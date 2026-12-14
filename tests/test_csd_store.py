"""crosscorpus-scientific-dataset/v1, CO.PRE.PAN's implementation: behaviour on a small synthetic corpus (contract sections 4-10).

Needs the CANDIDATE pins pyarrow 26.0.1 / duckdb 2.0.1 (config/stack/csd-requirements.txt, an environment of their own); skipped
where they are absent (the shared interpreter has neither). Everything is written below ``tmp_path``.
"""

import json
import os
from pathlib import Path

import pytest

pa = pytest.importorskip("pyarrow")
duckdb = pytest.importorskip("duckdb")

from coprepan.csd import archive, compaction, release as R, spec as S, verify, views  # noqa: E402
from coprepan.csd.intake import Intake, IntakeRefused  # noqa: E402
from coprepan.csd.store import Store, StoreError  # noqa: E402

CONTRACT_DIR = Path(__file__).resolve().parents[1] / "contracts" / "crosscorpus-scientific-dataset-v1"

SPEC = {
    "corpus": "synthetic", "name": "synthetic-press/1",
    "tables": [
        {"name": "documents", "kind": "release_wide", "base": "doc", "doc_column": "document_id",
         "layers": {"doc": ["country_id", "month", "outlet_id", "nlp_artifact"], "quality": ["core"], "meta": ["section"]}},
        {"name": "tokens", "kind": "per_document", "base": "text", "doc_column": "document_id", "anchor": ["token_id"],
         "layers": {"text": ["token_id", "form", "counted"], "pos": ["upos", "feats"]}},
        {"name": "relations", "kind": "release_wide", "base": "reuse", "doc_column": "document_id",
         "layers": {"reuse": ["target_document_id", "text_match"]}},
        {"name": "decisions", "kind": "corpus_scoped", "base": "ledger", "doc_column": "run_id", "group_column": "run_id",
         "layers": {"ledger": ["fetch_id", "state"]}},
    ],
    "layers": {
        "doc": {"version": {"constant": "doc/1"}, "status": "PRODUCTION"},
        "quality": {"version": {"constant": "content-quality/5"}, "status": "ACCEPTED_WITH_LIMITATION"},
        "meta": {"version": {"constant": "editorial-metadata/3"}, "status": "PROVISIONAL"},
        "text": {"version": {"constant": "nlp/1"}, "status": "PRODUCTION", "pins": ["nlp_artifact"]},
        "pos": {"version": {"constant": "nlp/1"}, "status": "PRODUCTION", "pins": ["nlp_artifact"], "on_document_layers": ["quality"]},
        "reuse": {"version": {"constant": "text-reuse/2"}, "status": "ACCEPTED_WITH_LIMITATION", "scope": "release"},
        "ledger": {"version": {"constant": "scientific-processing/3"}, "status": "PRODUCTION"},
    },
    "documents_table": "documents", "cluster": ["country_id", "month"], "cluster_null": "undated",
}
TYPES = {"documents": {"country_id": "str", "month": "str", "outlet_id": "str", "nlp_artifact": "str", "core": "str", "section": "str"},
         "tokens": {"token_id": "str", "form": "str", "counted": "bool", "upos": "str", "feats": "json"},
         "relations": {"target_document_id": "str", "text_match": "str"},
         "decisions": {"fetch_id": "str", "state": "str"}}


def doc(i: int, *, country="ar", month="2026-12", words=("Hola", "señor"), section="política", target=None):
    dvid = f"x:doc:{i:04d}:v:aaa"
    toks = [{"token_id": f"{dvid}:TOKEN:{n}", "form": w, "counted": w.isalpha()} for n, w in enumerate(words)]
    pos = [{"token_id": t["token_id"], "upos": "NOUN", "feats": {"Number": "Sing"} if n else None} for n, t in enumerate(toks)]
    tables = {"documents": {"doc": [{"country_id": country, "month": month, "outlet_id": "x", "nlp_artifact": f"fp{i}"}],
                            "quality": [{"core": "ACCEPT"}], "meta": [{"section": section}]},
              "tokens": {"text": toks, "pos": pos}}
    if target:
        tables["relations"] = {"reuse": [{"target_document_id": target, "text_match": "exact"}]}
    return dvid, tables


def build(root: Path, docs, *, state="s1", staging=False, previous=None, kind="working_state", decision=None, groups=None):
    store = Store(root, create=True)
    spec = S.load(SPEC)
    store.register_types(TYPES, source="test")
    intake = Intake(store, spec, intake_id=f"in-{state}", staging=staging, row_group_rows=3)
    for dvid, tables in docs:
        intake.add_document(dvid, tables)
    for run, rows in (groups or {}).items():
        intake.add_group("decisions", run, {"ledger": rows})
    receipt = intake.close()
    frozen = R.freeze(store, spec, state_id=state, kind=kind, documents=intake.order, cluster_of=intake.cluster_of,
                      binding=intake.binding, groups=intake.groups, previous=previous, decision=decision)
    return store, spec, intake, receipt, frozen


def expected_tokens(docs):
    out = []
    for dvid, tables in docs:
        pos = {r["token_id"]: r for r in tables["tokens"]["pos"]}
        for r in tables["tokens"]["text"]:
            out.append({"document_id": dvid, **r, "upos": pos[r["token_id"]]["upos"], "feats": pos[r["token_id"]]["feats"]})
    return out


def read_tokens(store, state):
    con = views.connect(store.root, state)
    rows = con.execute('SELECT * EXCLUDE (_csd_document_id, _csd_doc_order) FROM tokens ORDER BY _csd_doc_order, _csd_row_ix').fetchall()
    cols = [d[0] for d in con.description]
    out = [dict(zip(cols, r)) for r in rows]
    out = views.decode_rows(out, {"feats": "json"})
    for r in out:
        del r["_csd_row_ix"]
    return out


def test_intake_freeze_read_equivalence(tmp_path):
    docs = [doc(1), doc(2, words=("La", "casa", ".")), doc(3, country="mx", month="2026-11")]
    store, spec, intake, receipt, frozen = build(tmp_path / "s", docs)
    assert receipt["parts_new"] == 3 * 5 and receipt["parts_reused"] == 0
    assert read_tokens(store, "s1") == expected_tokens(docs)
    clusters = {h["cluster"] for h in store.segments().values()}
    assert clusters == {"ar|2026-12", "mx|2026-11"}                     # cluster-pure
    assert frozen["freeze_kind"] == "working_state" and frozen["registry_head"]["lines"] > 0
    assert verify.verify_state(store, "s1")["ok"]


def test_document_first_filter_and_layer_views(tmp_path):
    docs = [doc(1), doc(2, words=("a", "b", "c"))]
    store, *_ = build(tmp_path / "s", docs)
    con = views.connect(store.root, "s1")
    n = con.execute(f"SELECT count(*) FROM tokens_docs(['{docs[1][0]}'])").fetchone()[0]
    assert n == 3
    assert con.execute('SELECT count(*) FROM "layer_tokens__pos"').fetchone()[0] == 5


def test_reuse_delta_correction_withdrawal(tmp_path):
    root = tmp_path / "s"
    docs = [doc(1), doc(2), doc(3)]
    store, spec, *_ = build(root, docs)
    documents, cluster_of, binding, groups = R.binding_of(store, "s1")
    # state 2: doc 2 corrected (a new version of its text), doc 3 withdrawn, doc 4 added late into an old month
    intake = Intake(store, spec, intake_id="in-s2", staging=True)
    new2 = doc(2, words=("Hola", "señora"))
    intake.add_document(*new2)
    intake.add_document(*doc(4, month="2026-10"))
    intake.close()
    keep = {k: v for k, v in binding.items() if k[2] not in (docs[1][0], docs[2][0])}
    keep.update(intake.binding)
    order = [d for d in documents if d not in (docs[1][0], docs[2][0])] + intake.order
    R.freeze(store, spec, state_id="s2", kind="working_state", documents=order,
             cluster_of={**cluster_of, **intake.cluster_of}, binding=keep, previous="s1")
    assert intake.stats["parts_reused"] >= 1                 # unchanged layers of the corrected document are reused
    assert read_tokens(store, "s2") == expected_tokens([docs[0], new2, doc(4, month="2026-10")])
    assert read_tokens(store, "s1") == expected_tokens(docs)         # the earlier state is unchanged
    con = views.connect(store.root, "s2")
    assert docs[2][0] not in {r[0] for r in con.execute("SELECT document_id FROM documents").fetchall()}


def test_staging_compaction_and_retirement(tmp_path):
    docs = [doc(i, country=c, month=m) for i, (c, m) in enumerate([("ar", "2026-12"), ("mx", "2026-12"), ("ar", "2026-11")] * 2)]
    store, spec, intake, receipt, frozen = build(tmp_path / "s", docs, staging=True)
    staging = compaction.candidates(store, "tokens", "text")
    assert len(staging) == 1 and store.segments()[staging[0]]["cluster"] == "mixed"
    before = read_tokens(store, "s1")
    result = compaction.compact(store, "tokens", "text")
    assert result["segments_written"] == 3 and result["retirement_candidates"] == staging
    with pytest.raises(StoreError):
        store.retire(staging, decision="", actor="test")
    store.retire(staging, decision="TEST-RETIRE-1", actor="test")
    assert not store.available(staging[0]) and store.retired_path(staging[0]).is_file()      # moved, not deleted
    assert read_tokens(store, "s1") == before                # the frozen state resolves its parts to their current locations
    assert verify.verify_state(store, "s1")["ok"]
    with pytest.raises(StoreError):                          # the only location of a part is never retired
        store.retire(result["written"][:1], decision="TEST-RETIRE-2", actor="test")
    # a cluster that is already one segment is not rewritten
    again = compaction.compact(store, "tokens", "pos")
    assert again["segments_written"] == 3
    single = Store(tmp_path / "t", create=True)
    single.register_types(TYPES, source="t")
    one = Intake(single, spec, intake_id="one", staging=True)
    one.add_document(*doc(9))
    one.close()
    out = compaction.compact(single, "tokens", "text")
    assert out["segments_written"] == 0 and len(out["unchanged_inputs"]) == 1 and out["retirement_candidates"] == []


def test_fail_closed_validation(tmp_path):
    spec = S.load(SPEC)
    store = Store(tmp_path / "s", create=True)
    store.register_types(TYPES, source="test")
    intake = Intake(store, spec, intake_id="bad")
    dvid, tables = doc(1)
    bad = json.loads(json.dumps(tables))
    bad["tokens"]["pos"][0]["extra"] = 1
    with pytest.raises(IntakeRefused):                       # one key set per table
        intake.add_document(dvid, bad)
    bad = json.loads(json.dumps(tables))
    bad["tokens"]["pos"][0]["token_id"] = "nowhere"
    with pytest.raises(IntakeRefused):                       # a stand-off row must anchor on a base row
        intake.add_document(dvid, bad)
    bad = json.loads(json.dumps(tables))
    bad["tokens"]["text"][0]["counted"] = "yes"
    with pytest.raises(Exception):                           # a value that does not fit its registered type
        intake.add_document(dvid, bad)
        intake.close()
    with pytest.raises(StoreError):                          # a type is never changed silently
        store.register_types({"tokens": {"counted": "int"}}, source="test")


def test_release_rules(tmp_path):
    docs = [doc(1)]
    with pytest.raises(R.FreezeRefused):                     # a release needs a recorded decision
        build(tmp_path / "a", docs, kind="release")
    with pytest.raises(R.FreezeRefused):                     # and refuses a PROVISIONAL layer
        build(tmp_path / "b", docs, kind="release", decision="TEST")
    store, spec, intake, *_ = build(tmp_path / "c", docs)
    with pytest.raises(R.FreezeRefused):                     # a state id is frozen once
        R.freeze(store, spec, state_id="s1", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
                 binding=intake.binding)
    broken = dict(intake.binding)
    broken[("tokens", "pos", docs[0][0])] = next(v for k, v in intake.binding.items() if k[1] == "text")
    with pytest.raises(R.FreezeRefused):                     # a stand-off part must anchor on the bound base part
        R.freeze(store, spec, state_id="s9", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
                 binding=broken)
    with pytest.raises(R.FreezeRefused):                     # a member without its documents base part
        R.freeze(store, spec, state_id="s8", kind="working_state", documents=intake.order + ["ghost"],
                 cluster_of={**intake.cluster_of, "ghost": "x"}, binding=intake.binding)


def test_on_document_layer_binding(tmp_path):
    """A stand-off part computed on a document-level reading names that reading: another CORE reading gives another part."""
    spec = S.load(SPEC)
    store = Store(tmp_path / "s", create=True)
    store.register_types(TYPES, source="test")
    dvid, tables = doc(1)
    a = Intake(store, spec, intake_id="a")
    a.add_document(dvid, tables)
    a.close()
    tables["documents"]["quality"] = [{"core": "REJECT"}]
    b = Intake(store, spec, intake_id="b")
    b.add_document(dvid, tables)
    b.close()
    assert a.binding[("tokens", "text", dvid)] == b.binding[("tokens", "text", dvid)]
    assert a.binding[("tokens", "pos", dvid)] != b.binding[("tokens", "pos", dvid)]


def test_tampering_is_found(tmp_path):
    store, spec, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    first = verify.verify_state(store, "s1")
    assert first["ok"] and first["fixity_checked"] > 0
    second = verify.verify_state(store, "s1")
    assert second["ok"] and second["fixity_checked"] == 0 and second["fixity_reused"] == first["fixity_checked"]
    seg = next(s for s, h in store.segments().items() if h["layer"] == "text")
    path = store.object_path(seg)
    os.chmod(path, 0o644)
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 0xFF
    path.write_bytes(bytes(data))
    third = verify.verify_state(store, "s1")
    assert not third["ok"] and any("hash" in p for p in third["problems"])
    reg = store.root / "REGISTRY.jsonl"
    lines = reg.read_text(encoding="utf-8").splitlines()
    lines[1] = lines[1].replace('"SEGMENT"', '"SEGMENTX"')
    reg.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert store.check_registry()


def test_registry_rotation_keeps_heads_checkable(tmp_path):
    store, spec, intake, receipt, frozen = build(tmp_path / "s", [doc(1)])
    head = frozen["registry_head"]
    store.seal_epoch(reason="test")
    store.append_registry({"event": "NOTE"})
    assert store.check_registry() == []
    assert store.check_head(head) == []
    assert store.check_head({**head, "last_line_sha256": "0" * 64}) != []


def test_corpus_scoped_groups(tmp_path):
    store, *_ = build(tmp_path / "s", [doc(1)], groups={"run-1": [{"fetch_id": "f1", "state": "DONE_NOT_CORE"}]})
    con = views.connect(store.root, "s1")
    assert con.execute("SELECT run_id, fetch_id, state FROM decisions").fetchall() == [("run-1", "f1", "DONE_NOT_CORE")]


def test_physically_minimised_package(tmp_path):
    docs = [doc(1), doc(2), doc(3, country="mx")]
    store, spec, *_ = build(tmp_path / "s", docs, groups={"run-1": [{"fetch_id": "f1", "state": "DONE_NOT_CORE"}]})
    out = tmp_path / "pkg"
    with pytest.raises(StoreError):
        archive.package(store, spec, "s1", tmp_path / "x", cleared=None, external=True, contract_dir=CONTRACT_DIR)
    result = archive.package(store, spec, "s1", out, cleared=[docs[0][0], docs[2][0]], external=True, contract_dir=CONTRACT_DIR)
    assert result["documents"] == 2 and result["segments_rewritten"] >= 1
    checked = archive.verify_package(out, forbidden=[docs[1][0], "run-1"])
    assert checked["ok"], checked
    con = views.connect(out / "data", "s1")
    assert con.execute("SELECT count(DISTINCT document_id) FROM tokens").fetchone()[0] == 2
    sql = (out / "data" / "views.sql").read_text(encoding="utf-8")
    assert "${PACKAGE}" in sql and str(tmp_path.as_posix()) not in sql
