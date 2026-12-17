"""The declared admission-status change of named CSD layers (``restate.restate_status``, CPD-0063) on a small synthetic store.

What is checked: exactly the named layers' parts are bound again, with byte-identical rows; a release freeze accepts the result;
the work index's head moves so that the next intake continues (and carries) under the new specification; an interrupted
restatement leaves the head where it was and is redone or adopted; refusals (no decision, unknown status, a layer others depend
on, a specification the code does not give). Needs the CANDIDATE pins pyarrow / duckdb; everything is written below ``tmp_path``.
"""

import json
from pathlib import Path

import pytest

pa = pytest.importorskip("pyarrow")
duckdb = pytest.importorskip("duckdb")

from coprepan.csd import release as R, restate, spec as S, verify  # noqa: E402
from coprepan.csd.identity import sha256_file  # noqa: E402
from coprepan.csd.intake import Intake  # noqa: E402
from coprepan.csd.press_incremental import proven_carry  # noqa: E402
from coprepan.csd.store import Store  # noqa: E402
from coprepan.csd.work_index import WorkIndex  # noqa: E402

AWL = "ACCEPTED_WITH_LIMITATION"
SPEC = {
    "corpus": "synthetic", "name": "synthetic-restate/1",
    "tables": [
        {"name": "documents", "kind": "release_wide", "base": "doc", "doc_column": "document_id",
         "layers": {"doc": ["country_id", "month", "outlet_id", "nlp_artifact"], "quality": ["core"],
                    "meta": ["section", "m_version", "m_layers"]}},
        {"name": "tokens", "kind": "per_document", "base": "text", "doc_column": "document_id", "anchor": ["token_id"],
         "layers": {"text": ["token_id", "form", "counted"], "pos": ["upos", "feats"]}},
        {"name": "relations", "kind": "release_wide", "base": "reuse", "doc_column": "document_id",
         "layers": {"reuse": ["target_document_id", "text_match", "containment"]}},
        {"name": "decisions", "kind": "corpus_scoped", "base": "ledger", "doc_column": "run_id", "group_column": "run_id",
         "layers": {"ledger": ["fetch_id", "state"]}},
    ],
    "layers": {
        "doc": {"version": {"constant": "doc/1"}, "status": AWL},
        "quality": {"version": {"constant": "content-quality/5"}, "status": AWL},
        "meta": {"version": {"meta": "m_version"}, "status": "PROVISIONAL", "pins": ["nlp_artifact"]},
        "text": {"version": {"constant": "nlp/1"}, "status": AWL, "pins": ["nlp_artifact"]},
        "pos": {"version": {"constant": "nlp/1"}, "status": AWL, "pins": ["nlp_artifact"], "on_document_layers": ["quality"]},
        "reuse": {"version": {"constant": "text-reuse/2"}, "status": "PROVISIONAL", "scope": "release"},
        "ledger": {"version": {"constant": "scientific-processing-ledger/1"}, "status": AWL},
    },
    "documents_table": "documents", "cluster": ["country_id", "month"], "cluster_null": "undated",
}
TYPES = {"documents": {"country_id": "str", "month": "str", "outlet_id": "str", "nlp_artifact": "str", "core": "str", "section": "str",
                       "m_version": "str", "m_layers": "json"},
         "tokens": {"token_id": "str", "form": "str", "counted": "bool", "upos": "str", "feats": "json"},
         "relations": {"target_document_id": "str", "text_match": "str", "containment": "json"},
         "decisions": {"fetch_id": "str", "state": "str"}}
LAYERS = ("meta", "reuse")


def target_spec(spec=SPEC, layers=LAYERS, status=AWL):
    raw = json.loads(json.dumps(spec))
    for layer in layers:
        raw["layers"][layer]["status"] = status
    return S.load(raw)


def doc(i, *, country="ar", month="2026-12", target=None):
    dvid = f"x:doc:{i:04d}:v:aaa"
    toks = [{"token_id": f"{dvid}:TOKEN:{n}", "form": w, "counted": True} for n, w in enumerate(("Hola", "señor", f"n{i}"))]
    pos = [{"token_id": t["token_id"], "upos": "NOUN", "feats": {"Number": "Sing", "Case": "Nom"} if n else None}
           for n, t in enumerate(toks)]
    # m_layers keeps a key order that is not sorted: the stored JSON text must come back byte for byte
    tables = {"documents": {"doc": [{"country_id": country, "month": month, "outlet_id": "x", "nlp_artifact": f"fp{i}"}],
                            "quality": [{"core": "ACCEPT"}],
                            "meta": [{"section": "política", "m_version": "editorial-metadata/3",
                                      "m_layers": {"z": 1, "a": [0.1, None, "ñ"]}}]},
              "tokens": {"text": toks, "pos": pos}}
    if target:
        tables["relations"] = {"reuse": [{"target_document_id": target, "text_match": "near_identical",
                                          "containment": {"b_in_a": 0.9123456789, "a_in_b": 1.0}}]}
    return dvid, tables


def build(root: Path, *, staging=False):
    store = Store(root, create=True)
    spec = S.load(SPEC)
    store.register_types(TYPES, source="test")
    intake = Intake(store, spec, intake_id="in-s1", staging=staging, row_group_rows=3)
    docs = [doc(1), doc(2, target=doc(1)[0]), doc(3, country="mx", target=doc(1)[0])]
    for dvid, tables in docs:
        intake.add_document(dvid, tables)
    intake.add_group("decisions", "run-1", {"ledger": [{"fetch_id": "f1", "state": "DONE_ANNOTATED"}]})
    intake.close()
    R.freeze(store, spec, state_id="s1", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
             binding=intake.binding, groups=intake.groups)
    return store, spec, docs


def seed_index(store: Store, state: str, path: Path) -> None:
    """What ``press_incremental`` leaves after committing ``state``: the head binding with locations and catalogue values, the
    head, its validation record and a committed journal entry."""
    idx = WorkIndex(path)
    idx.begin()
    idx.sync_catalogue(store)
    _docs, _clusters, binding, groups = R.binding_of(store, state)
    located = {}
    for k, pid in binding.items():
        seg, start, rows = store.current_location(pid)
        binds = next(p for p in idx.catalogue(seg) if p["part_id"] == pid)["binds"]
        located[k] = (pid, seg, start, rows, str(binds["layer_version"]), binds["status"])
    idx.set_head(located, groups)
    man = R.manifest(store, state)
    sha = sha256_file(store.release_dir(state) / "CSD_RELEASE.json")
    idx.put("head", {"state": state, "manifest_sha256": sha})
    idx.put("head_validation", {"state": state, "manifest_sha256": sha, "validator": R.FREEZE_VALIDATOR,
                                "spec_sha256": man["corpus_spec"]["sha256"], "types_sha256": man["types_sha256"],
                                "binding_sha256": WorkIndex.binding_digest(located), "mode": "full"})
    n = idx.journal_begin(state, 0)
    idx.journal_end(n, "COMMITTED", 0, {"state": state})
    idx.commit()
    idx.close()


@pytest.fixture
def seeded(tmp_path):
    store, spec, docs = build(tmp_path / "store", staging=True)
    index = tmp_path / "index.sqlite"
    seed_index(store, "s1", index)
    return store, spec, docs, index


def run(store, index, *, state="s2", layers=LAYERS, status=AWL, decision="CPD-TEST", expected=None, **kw):
    return restate.restate_status(store_root=store.root, index_path=index, state_id=state, layers=layers, status=status,
                                  decision=decision, expected_spec=expected if expected is not None else target_spec(), **kw)


def head_of(index):
    idx = WorkIndex(index)
    try:
        return idx.get("head"), idx.get("head_validation"), idx.head_binding(), idx.begun()
    finally:
        idx.close()


def test_restate_rebinds_exactly_the_named_layers_with_byte_identical_rows(seeded):
    store, spec, docs, index = seeded
    out = run(store, index)
    store = Store(store.root)
    assert out["state"] == "s2" and out["previous"] == "s1" and not out["adopted"]
    assert out["layers"] == {"meta": {"from_status": "PROVISIONAL", "to_status": AWL, "parts": 3, "rows": 3},
                             "reuse": {"from_status": "PROVISIONAL", "to_status": AWL, "parts": 2, "rows": 2}}
    d1, c1, b1, g1 = R.binding_of(store, "s1")
    d2, c2, b2, g2 = R.binding_of(store, "s2")
    assert (d1, c1, g1) == (d2, c2, g2) and set(b1) == set(b2)
    changed = {k for k in b1 if b1[k] != b2[k]}
    assert changed == {k for k in b1 if k[1] in LAYERS} and len(changed) == 5
    every = sorted({k[1] for k in b1})
    before, after = restate.layer_rows_digest(store.root, "s1", every), restate.layer_rows_digest(store.root, "s2", every)
    assert restate.rows_identical(before, after)                       # every layer's rows, the restated ones included
    assert before["meta"]["statuses"] == ["PROVISIONAL"] and after["meta"]["statuses"] == [AWL]
    assert after["reuse"]["statuses"] == [AWL] and after["pos"]["statuses"] == [AWL]
    # the stored content digests are the old ones: only the binds (status) differ
    cat = {p["part_id"]: p for seg in store.segments() for p in store.catalogue_parts(seg)}
    for k in changed:
        old, new = cat[b1[k]], cat[b2[k]]
        assert old["content_digest"] == new["content_digest"] and old["anchor"] == new["anchor"]
        assert {**old["binds"], "status": AWL} == new["binds"]
    man = R.manifest(store, "s2")
    assert man["previous_release"] == "s1" and man["corpus_spec"]["sha256"] == target_spec().sha256()
    change = man["provenance"]["spec_change"]
    assert change["from_spec_sha256"] == S.load(SPEC).sha256() and change["to_spec_sha256"] == target_spec().sha256()
    assert "CPD-TEST" in change["reason"] and man["provenance"]["rows_recomputed"] == 0
    assert man["layers"]["meta"]["admission_status"] == AWL and man["layers"]["reuse"]["status"] == AWL
    assert verify.verify_state(store, "s2", full=True)["ok"]
    # the index: head and validation record name s2, the stored binding is s2's and is proven
    head, record, binding, begun = head_of(index)
    assert head == {"state": "s2", "manifest_sha256": out["manifest_sha256"]} and begun is None
    assert record["spec_sha256"] == target_spec().sha256() and record["state"] == "s2"
    assert {k: v[0] for k, v in binding.items()} == b2
    assert proven_carry(record, head, binding)[0] is not None


def test_a_release_freeze_accepts_the_restated_state(seeded):
    store, spec, docs, index = seeded
    decision = {"id": "REL-TEST", "by": "test", "at": "2026-12-17T10:00:00+01:00"}
    with pytest.raises(R.FreezeRefused, match="PROVISIONAL"):
        R.freeze_release(store, spec, from_state="s1", release_id="r0", decision=decision)
    run(store, index)
    store = Store(store.root)
    with pytest.raises(R.FreezeRefused):                                # the state's own specification is required
        R.freeze_release(store, spec, from_state="s2", release_id="r1", decision=decision)
    out = R.freeze_release(store, target_spec(), from_state="s2", release_id="r1", decision=decision)
    man = R.manifest(store, "r1")
    assert out["freeze_kind"] == "release" and "spec_change" not in man["provenance"]
    assert set(man["layers"]) >= set(LAYERS) and all(v["status"] != "PROVISIONAL" for v in man["layers"].values())
    assert verify.verify_state(store, "r1")["ok"]


def test_the_next_intake_continues_from_the_restated_head_and_carries(seeded):
    """What ``press_incremental`` checks and does after a restatement: continuation under the new specification, and a freeze
    that carries the proven head entries (no full validation, no rebuild)."""
    store, spec, docs, index = seeded
    run(store, index)
    store = Store(store.root)
    new = target_spec()
    R.check_continuation(store, "s2", new)
    with pytest.raises(R.FreezeRefused, match="previous state's own specification"):
        R.check_continuation(store, "s2", spec)
    head, record, prev, _begun = head_of(index)
    carried, why = proven_carry(record, head, prev)
    assert why is None
    later = Intake(store, new, intake_id="in-s3", staging=True)
    later.add_document(*doc(4))
    later.close()
    documents, cluster_of, binding, groups = R.binding_of(store, "s2")
    binding.update(later.binding)
    out = R.freeze(store, new, state_id="s3", kind="working_state", documents=documents + later.order,
                   cluster_of={**cluster_of, **later.cluster_of}, binding=binding, groups=groups, previous="s2", carried=carried,
                   carried_pins={k: record[k] for k in ("validator", "spec_sha256", "types_sha256")})
    v = out["freeze_validation"]
    assert v["mode"] == "incremental" and "fallback" not in v and v["entries_carried"] == len(prev)
    assert verify.verify_state(Store(store.root), "s3")["ok"]


def test_an_interruption_before_the_freeze_leaves_the_head_and_is_redone(seeded):
    store, spec, docs, index = seeded
    with pytest.raises(RuntimeError, match="before the freeze"):
        run(store, index, fail_at="before_freeze")
    store = Store(store.root)
    head, record, _b, begun = head_of(index)
    assert head["state"] == "s1" and record["state"] == "s1" and "s2" not in store.states()
    assert begun["kind"] == "restate" and begun["state_id"] == "s2"
    assert not (store.root / ".writer.lock").exists()
    with pytest.raises(Exception, match="resume it with its own command"):        # another state id does not take it over
        run(store, index, state="s9")
    out = run(store, index)
    assert out["receipt"]["parts_new"] == 0 and out["receipt"]["parts_reused"] == 5      # the parts written before, found again
    assert head_of(index)[0]["state"] == "s2"
    assert restate.rows_identical(restate.layer_rows_digest(store.root, "s1", LAYERS),
                                  restate.layer_rows_digest(store.root, "s2", LAYERS))
    idx = WorkIndex(index)
    statuses = [s for (s,) in idx.db.execute("SELECT status FROM journal ORDER BY intake_no")]
    idx.close()
    assert statuses == ["COMMITTED", "ABANDONED", "COMMITTED"]


def test_a_state_frozen_but_not_committed_is_adopted(seeded):
    store, spec, docs, index = seeded
    with pytest.raises(RuntimeError, match="after the freeze"):
        run(store, index, fail_at="after_freeze")
    store = Store(store.root)
    head, _r, _b, begun = head_of(index)
    assert head["state"] == "s1" and "s2" in store.states() and begun["kind"] == "restate"
    frozen_sha = sha256_file(store.release_dir("s2") / "CSD_RELEASE.json")
    out = run(store, index)
    assert out["adopted"] and out["manifest_sha256"] == frozen_sha
    head, record, binding, begun = head_of(index)
    assert head == {"state": "s2", "manifest_sha256": frozen_sha} and record is None and begun is None
    assert {k: v[0] for k, v in binding.items()} == R.binding_of(Store(store.root), "s2")[2]


@pytest.mark.parametrize("case", ["no_decision", "unknown_status", "already", "dependency", "base_with_standoff", "corpus_scoped",
                                  "unexpected_spec", "unknown_layer"])
def test_refusals_change_nothing(seeded, case):
    store, spec, docs, index = seeded
    args = {"no_decision": {"decision": "  "}, "unknown_status": {"status": "FINAL"},
            "already": {"layers": ("doc",)}, "dependency": {"layers": ("quality",), "status": "PRODUCTION"},
            "base_with_standoff": {"layers": ("text",), "status": "PRODUCTION"},
            "corpus_scoped": {"layers": ("ledger",), "status": "PRODUCTION"},
            "unexpected_spec": {"expected": S.load(SPEC)}, "unknown_layer": {"layers": ("nope",)}}[case]
    if "layers" in args and "expected" not in args:
        args["expected"] = None if case in ("already", "unknown_layer") else target_spec(layers=args["layers"], status=args["status"])
    with pytest.raises(restate.RestateRefused):
        run(store, index, **args)
    head, record, _b, begun = head_of(index)
    assert head["state"] == "s1" and begun is None and "s2" not in Store(store.root).states()
    assert not (store.root / ".writer.lock").exists()


def test_the_cli_restates_and_proves_the_rows(seeded, monkeypatch, capsys):
    import importlib.util

    from coprepan.csd import press

    store, spec, docs, index = seeded
    path = Path(__file__).resolve().parents[1] / "scripts" / "csd_press.py"
    module_spec = importlib.util.spec_from_file_location("csd_press_restate_under_test", path)
    cli = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(cli)
    monkeypatch.setattr(press, "load_spec", lambda: target_spec())
    base = ["restate-status", "--store", str(store.root), "--index", str(index), "--state", "s2", "--layer", "meta",
            "--layer", "reuse", "--status", AWL]
    assert cli.main(base) == 3                                          # no decision reference
    assert json.loads(capsys.readouterr().out)["outcome"] == "REFUSED"
    assert cli.main(base[:-1] + ["FINAL", "--decision", "CPD-TEST"]) == 3
    capsys.readouterr()
    assert cli.main(base + ["--decision", "CPD-TEST"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["rows_proof"]["identical"] and out["rows_proof"]["to"]["meta"]["statuses"] == [AWL]
    assert out["parts_rebound"] == 5 and head_of(index)[0]["state"] == "s2"


def test_the_press_spec_admits_metadata_and_reuse_with_limitation():
    """CPD-0063: the press specification's metadata and reuse layers are ACCEPTED_WITH_LIMITATION, nothing else differs from the
    specification of the clean baseline (base-1) but these two statuses."""
    from coprepan.csd import press

    raw = press.spec_json()
    assert raw["layers"]["metadata"]["status"] == AWL and raw["layers"]["reuse"]["status"] == AWL
    assert all(v["status"] != "PROVISIONAL" for v in raw["layers"].values())
    old = json.loads(json.dumps(raw))
    old["layers"]["metadata"]["status"] = old["layers"]["reuse"]["status"] = "PROVISIONAL"
    again, before = restate.restated_spec_raw(old, ["metadata", "reuse"], AWL)
    assert S.load(again).sha256() == press.load_spec().sha256() and before == {"metadata": "PROVISIONAL", "reuse": "PROVISIONAL"}
