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
from coprepan.csd.identity import sha256_file  # noqa: E402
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


@pytest.mark.parametrize("kind", ["release", "working_state"])
def test_holding_is_stated_for_a_press_release_only(tmp_path, kind):
    """Section 7 (text 4.2, CPD-0074): every member of the press corpus is press; a working state states nothing."""
    raw = json.loads(json.dumps(SPEC))
    raw["corpus"] = R.OWN_CORPUS
    raw["layers"]["meta"]["status"] = "ACCEPTED_WITH_LIMITATION"
    raw["tables"][0]["layers"]["doc"].append("date")     # a press release states each member's publication date (CPD-0095)
    spec = S.load(raw)
    store = Store(tmp_path / "s", create=True)
    store.register_types({**TYPES, "documents": {**TYPES["documents"], "date": "str"}}, source="test")
    intake = Intake(store, spec, intake_id="in-h")
    dvid, tables = doc(1)
    tables["documents"]["doc"][0]["date"] = "2026-12-01"
    intake.add_document(dvid, tables)
    intake.close()
    R.freeze(store, spec, state_id="h1", kind=kind, documents=intake.order, cluster_of=intake.cluster_of, binding=intake.binding,
             readings={"release_decision": {"id": "TEST", "by": "test", "at": "2026-12-26"}} if kind == "release" else None)
    assert R.manifest(store, "h1").get("holding") == ("PRESS" if kind == "release" else None)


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
    con = views.connect(store.root, state, allow_working_state=True, verification="unverified")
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


def test_bounded_buffers_give_the_same_rows(tmp_path):
    """The intake's memory is bounded: with a tiny buffer the writers flush often; the rows and part ids are the same."""
    docs = [doc(i, country=c) for i, c in enumerate(["ar", "mx", "ar", "cl", "mx", "ar"])]
    big = build(tmp_path / "a", docs)
    store = Store(tmp_path / "b", create=True)
    spec = S.load(SPEC)
    store.register_types(TYPES, source="test")
    small = Intake(store, spec, intake_id="small", max_buffer_bytes=1)
    for dvid, tables in docs:
        small.add_document(dvid, tables)
    receipt = small.close()
    assert receipt["buffer_flushes"] > 0 and small.buffered_total == 0
    assert small.binding == big[2].binding
    R.freeze(store, spec, state_id="s1", kind="working_state", documents=small.order, cluster_of=small.cluster_of,
             binding=small.binding)
    assert read_tokens(store, "s1") == expected_tokens(docs)
    assert verify.verify_state(store, "s1")["ok"]


def test_single_layer_revision_carries_every_other_part(tmp_path):
    """A new version of ONE stand-off layer for one member: only that part changes; the rows read the same; the base layer is
    refused (a layer revision never rewrites the base)."""
    from coprepan.csd import press_qualify

    docs = [doc(1), doc(2, words=("a", "b", "c"))]
    store, spec, intake, *_ = build(tmp_path / "s", docs)
    out = press_qualify.revise_layer(store.root, "s1", "s2", table="tokens", layer="pos", new_version="nlp/2",
                                     documents=[docs[1][0]], staging=False)
    assert out["documents_revised"] == 1 and out["parts_changed"] == 1
    assert read_tokens(store, "s2") == read_tokens(store, "s1") == expected_tokens(docs)
    result = verify.verify_state(store, "s2")             # this instance cached the catalogue before the revision wrote
    assert result["ok"], result
    with pytest.raises(IntakeRefused):
        Intake(store, spec, intake_id="bad").add_layer_part("tokens", "text", docs[0][0], [], anchor_part=None, merged={},
                                                            doc_parts={}, cluster="ar|2026-12")


def test_document_first_filter_and_layer_views(tmp_path):
    docs = [doc(1), doc(2, words=("a", "b", "c"))]
    store, *_ = build(tmp_path / "s", docs)
    con = views.connect(store.root, "s1", allow_working_state=True, verification="unverified")
    n = con.execute(f"SELECT count(*) FROM tokens_for_documents(['{docs[1][0]}'])").fetchone()[0]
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
    con = views.connect(store.root, "s2", allow_working_state=True, verification="unverified")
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


def test_the_regular_compaction_run_compacts_what_is_due_once(tmp_path):
    docs = [doc(i, country=c, month=m) for i, (c, m) in enumerate([("ar", "2026-12"), ("mx", "2026-12"), ("ar", "2026-11")] * 2)]
    store, spec, *_ = build(tmp_path / "s", docs, staging=True)
    before = read_tokens(store, "s1")
    policy = {"min_staging_segments": 1}
    plan = compaction.run_due(store, state_id="s1", policy=policy, dry_run=True)
    assert plan["due_pairs"] >= 1 and all(r["dry_run"] for r in plan["runs"]) and compaction.due(store, policy=policy)["due_pairs"]
    with store.writer("test compact-due"):
        out = compaction.run_due(store, state_id="s1", policy=policy)
    assert out["runs"] and all(r["segments_written"] >= 1 for r in out["runs"])
    store = Store(store.root)
    again = compaction.run_due(store, state_id="s1", policy=policy)          # the inputs are compacted: nothing is due again
    assert again["due_pairs"] == 0 and again["runs"] == []
    assert compaction.candidates(store, "tokens", "text") == []
    assert read_tokens(store, "s1") == before and verify.verify_state(store, "s1")["ok"]


def test_lifecycle_plan_keeps_releases_pins_recovery_and_the_last_n(tmp_path):
    from coprepan.csd import lifecycle

    store, spec, intake, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    documents, cluster_of, binding, groups = R.binding_of(store, "s1")
    for i in range(2, 13):
        R.freeze(store, spec, state_id=f"s{i}", kind="working_state", documents=documents, cluster_of=cluster_of, binding=binding,
                 previous=f"s{i - 1}")
    R.freeze_release(store, spec, from_state="s3", release_id="r1", without_layers=["meta"],
                     decision={"id": "T-1", "by": "test", "at": "2026-12-15"})
    with pytest.raises(ValueError):
        lifecycle.pin(store, "s1", reason=" ", by="test")
    lifecycle.pin(store, "s1", reason="used by a study", by="test")
    out = lifecycle.plan(store, recovery=["s12"], protected={"s4": "qualification state"})
    assert out["kept"]["r1"] == ["release"] and "release r1 frozen from it" in out["kept"]["s3"]
    assert out["kept"]["s1"][0].startswith("pinned") and "s4" in out["kept"]
    assert {f"s{i}" for i in range(5, 13)} <= set(out["kept"])                       # the last eight
    assert out["candidates"] == ["s2"] and out["candidate_bytes"] > 0
    assert all(s in store.states() for s in out["candidates"])                         # a plan: nothing removed


def test_compacted_from_names_exactly_the_contributing_inputs(tmp_path):
    # contract 3.3 section 6.1 (b8e5b68cb): an output's compacted_from lists exactly the inputs that contributed at least one
    # part to it; an unchanged input is in no compacted_from
    docs = [doc(i, country=c, month=m) for i, (c, m) in enumerate([("ar", "2026-12"), ("mx", "2026-12"), ("ar", "2026-11")])]
    store, spec, *_ = build(tmp_path / "s", docs, staging=True)
    first = compaction.candidates(store, "tokens", "text")
    pure = compaction.compact(store, "tokens", "text")["written"]          # three cluster-pure segments
    store.retire(first, decision="TEST-RETIRE-FIRST", actor="test")        # the pure segments become the only locations
    late = Intake(store, spec, intake_id="in-late", staging=True)
    late.add_document(*doc(20, country="ar", month="2026-12"))
    late.close()
    staging = [s for s in compaction.candidates(store, "tokens", "text") if s not in first]
    assert len(staging) == 1
    result = compaction.compact(store, "tokens", "text", inputs=pure + staging)
    assert result["segments_written"] == 1 and len(result["unchanged_inputs"]) == 2
    header = store.segments()[result["written"][0]]
    out_ids = {p["part_id"] for p in store.catalogue_parts(header["segment"])}
    assert set(header["compacted_from"]) == {s for s in pure + staging
                                             if {p["part_id"] for p in store.catalogue_parts(s)} & out_ids}
    assert len(header["compacted_from"]) == 2
    named = {s for h in store.segments().values() for s in h.get("compacted_from", [])}
    assert not named & set(result["unchanged_inputs"])
    with pytest.raises(StoreError):            # being named nowhere, an unchanged input keeps its parts' only location
        store.retire(result["unchanged_inputs"][:1], decision="TEST-RETIRE-UNCHANGED", actor="test")


def to_embedded_form(store: Store) -> int:
    """Rewrite every catalogue of a store into the section 5 form: a header with embedded ``parts`` (binds as objects),
    no ``parts_table``, no ``binds_common``, no informative fields, and no sidecar left beside it."""
    n = 0
    for sha in list(store.segments()):
        parts = store.catalogue_parts(sha)
        header = {k: v for k, v in store.segments()[sha].items()
                  if k not in ("parts_table", "binds_common", "parts_count", "row_groups")}
        header["parts"] = [{k: p[k] for k in ("part_id", "document_id", "rows", "row_start", "anchor", "binds", "cluster",
                                               "content_digest")} for p in parts]
        head = store.root / "segments" / f"{sha}.json"
        side = store.root / "segments" / f"{sha}.parts.parquet"
        os.chmod(head, 0o644)
        head.write_text(json.dumps(header, ensure_ascii=False), encoding="utf-8")
        os.chmod(side, 0o644)
        side.unlink()
        n += 1
    store.refresh()
    return n


def test_a_reader_accepts_both_catalogue_forms_including_for_relocation(tmp_path):
    # contract 3.3 section 6.2: a reader MUST accept both catalogue forms, including for retired-segment relocation (6.1)
    docs = [doc(i, country=c, month=m) for i, (c, m) in enumerate([("ar", "2026-12"), ("mx", "2026-12"), ("ar", "2026-11")] * 2)]
    store, spec, intake, receipt, frozen = build(tmp_path / "s", docs, staging=True)
    before = read_tokens(store, "s1")
    staging = compaction.candidates(store, "tokens", "text")
    compaction.compact(store, "tokens", "text")
    header_form = {sha: store.catalogue_parts(sha) for sha in store.segments()}
    locations = store.location_index()
    assert to_embedded_form(store) == len(header_form)
    embedded = Store(store.root)
    assert not list((embedded.root / "segments").glob("*.parts.parquet"))
    assert {sha: embedded.catalogue_parts(sha) for sha in embedded.segments()} == header_form   # same content, other form
    assert embedded.location_index() == locations
    embedded.retire(staging, decision="TEST-RETIRE-EMBEDDED", actor="test")
    assert read_tokens(embedded, "s1") == before == expected_tokens(docs)      # parts relocated through embedded catalogues
    assert verify.verify_state(embedded, "s1")["ok"]
    with pytest.raises(StoreError):                          # relocation still refuses to retire a part's only location
        embedded.retire([s for s in embedded.segments() if s not in staging and embedded.available(s)][:1],
                        decision="TEST-RETIRE-EMBEDDED-2", actor="test")
    # an embedded catalogue missing a section 5 field is refused cleanly, never a crash (found on prototype stores)
    head = next((embedded.root / "segments").glob("*.json"))
    header = json.loads(head.read_text(encoding="utf-8"))
    del header["parts"][0]["row_start"]
    head.write_text(json.dumps(header), encoding="utf-8")
    with pytest.raises(StoreError, match="row_start"):
        Store(embedded.root).location_index()
    del header["seq"]
    head.write_text(json.dumps(header), encoding="utf-8")
    with pytest.raises(StoreError, match="without seq"):
        Store(embedded.root).location_index()


def test_section_7_manifest_keys(tmp_path, monkeypatch):
    # contract 3.3 section 7 (7295f1012): binding {NAME: {file, rows, sha256}} checked (hash and rows) before any read; a v1
    # release without binding is refused; binding_files only for this corpus's own pre-naming stores; the document column
    # comes from the frozen CORPUS_SPEC.json, and a manifest that repeats it must agree
    store, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    man = R.manifest(store, "s1")
    assert "binding_files" not in man and set(R.BINDING_NAMES) <= set(man["binding"])
    d = store.release_dir("s1")
    for name, e in man["binding"].items():
        assert e["file"] == f"{name}.parquet" and e["sha256"] == sha256_file(d / e["file"])
    assert man["binding"]["DOCUMENTS"]["rows"] == 2
    assert all(isinstance(v["versions"], list) for v in man["layers"].values())
    assert not R.check_release(store, "s1")
    views.connect(store.root, "s1", allow_working_state=True, verification="unverified").close()
    real = R.manifest

    def patched(change):
        monkeypatch.setattr(R, "manifest", lambda st, sid: change(json.loads(json.dumps(real(st, sid)))))

    def rows_off(m):
        m["binding"]["DOCUMENTS"]["rows"] += 1
        return m
    patched(rows_off)
    assert any("(rows)" in p for p in R.check_release(store, "s1"))
    with pytest.raises(StoreError, match="rows"):
        views.connect(store.root, "s1", allow_working_state=True, verification="unverified")

    def unknown_entry(m):                # section 7 (6e1beef88): an entry the reader does not know refuses the release
        m["binding"]["EXTRA"] = dict(m["binding"]["DOCUMENTS"])
        return m
    patched(unknown_entry)
    assert any("does not know: EXTRA" in p for p in R.check_release(store, "s1"))

    def no_binding(m):
        del m["binding"]
        return m
    patched(no_binding)
    assert any("no binding" in p for p in R.check_release(store, "s1"))

    def legacy(m):                       # this corpus's own earlier form: accepted, labelled pre-naming
        m["binding_files"] = {e["file"]: e["sha256"] for e in m.pop("binding").values()}
        m["corpus"] = R.OWN_CORPUS
        return m
    patched(legacy)
    assert not R.check_release(store, "s1") and R.binding_entries(R.manifest(store, "s1"))[1] == "pre-naming"

    def foreign_legacy(m):               # the same form from another corpus: refused
        m = legacy(m)
        m["corpus"] = "other"
        return m
    patched(foreign_legacy)
    assert any("no binding" in p for p in R.check_release(store, "s1"))

    def doc_column_differs(m):
        m["tables"]["tokens"]["doc_column"] = "something_else"
        return m
    patched(doc_column_differs)
    with pytest.raises(StoreError, match="doc_column"):
        views.connect(store.root, "s1", allow_working_state=True, verification="unverified")

    def doc_column_absent(m):            # absent means: the frozen specification's
        for info in m["tables"].values():
            info.pop("doc_column", None)
        return m
    patched(doc_column_absent)
    views.connect(store.root, "s1", allow_working_state=True, verification="unverified").close()
    monkeypatch.undo()
    path = d / "DOCUMENTS.parquet"       # a tampered binding file is refused on open
    os.chmod(path, 0o644)
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 0xFF
    path.write_bytes(bytes(data))
    with pytest.raises(StoreError, match="DOCUMENTS"):
        views.connect(store.root, "s1", allow_working_state=True, verification="unverified")


def test_other_store_and_manifest_formats_are_refused(tmp_path, monkeypatch):
    # contract 3.3 sections 6/7: format = crosscorpus-scientific-dataset/v1 in STORE.json and CSD_RELEASE.json; any other
    # value is refused (pre-v1 development stores are no conformance test)
    store, *_ = build(tmp_path / "s", [doc(1)])
    assert R.manifest(store, "s1")["format"] == store.info["format"] == "crosscorpus-scientific-dataset/v1"
    assert not R.check_release(store, "s1")
    real = R.manifest
    monkeypatch.setattr(R, "manifest", lambda st, sid: {**real(st, sid), "format": "corapan-csd/v0-prototype"})
    assert any("manifest format" in p for p in R.check_release(store, "s1"))
    monkeypatch.undo()
    meta = store.root / "STORE.json"
    os.chmod(meta, 0o644)
    meta.write_text(json.dumps({**store.info, "format": "corapan-csd/v0-prototype"}), encoding="utf-8")
    with pytest.raises(StoreError, match="format"):
        Store(store.root)


def test_location_lookups_check_the_parts_table_hash(tmp_path):
    # contract 3.3 section 6.2: parts_table.sha256 is checked before any use of the table, location lookups included
    store, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    seg = next(s for s, h in store.segments().items() if h["layer"] == "text")
    assert store.segments()[seg]["parts_table"]["file"] == f"{seg}.parts.parquet"
    path = store.root / "segments" / f"{seg}.parts.parquet"
    os.chmod(path, 0o644)
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 0xFF
    path.write_bytes(bytes(data))
    with pytest.raises(StoreError, match="does not match"):
        Store(store.root).location_index()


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


def test_a_chain_continues_under_its_previous_specification(tmp_path):
    """A state continued from a previous one keeps that state's specification; a changed specification is refused before
    anything is frozen (CO.RA.PAN's chain defect of 2026-12-14, checked here)."""
    docs = [doc(1)]
    store, spec, intake, *_ = build(tmp_path / "s", docs)
    R.freeze(store, spec, state_id="s2", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
             binding=intake.binding, previous="s1")
    changed = json.loads(json.dumps(SPEC))
    changed["layers"]["meta"]["version"] = {"constant": "editorial-metadata/4"}
    other = S.load(changed)
    assert other.sha256() != spec.sha256()
    with pytest.raises(R.FreezeRefused):
        R.check_continuation(store, "s2", other)
    with pytest.raises(R.FreezeRefused):
        R.freeze(store, other, state_id="s3", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
                 binding=intake.binding, previous="s2")
    assert "s3" not in store.states()
    with pytest.raises(R.FreezeRefused):                     # a declared change must name the previous specification
        R.check_continuation(store, "s2", other, {"from_spec_sha256": other.sha256(), "reason": "x"})
    with pytest.raises(R.FreezeRefused):                     # and a reason
        R.check_continuation(store, "s2", other, {"from_spec_sha256": spec.sha256(), "reason": ""})
    change = {"from_spec_sha256": spec.sha256(), "reason": "test: metadata layer version 4"}
    out = R.freeze(store, other, state_id="s3", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
                   binding=intake.binding, previous="s2", spec_change=change)
    recorded = R.manifest(store, "s3")["provenance"]["spec_change"]
    assert recorded == {**change, "to_spec_sha256": other.sha256()} and out["release_id"] == "s3"


def test_layer_metadata_and_csd_layers(tmp_path):
    """Section 3.5 (text 3.3): layer metadata is accepted, never part of a part's identity, repeated in the manifest and offered
    by the reader as csd_layers; unknown layer fields and a declared instrument version (not implemented) are refused."""
    raw = json.loads(json.dumps(SPEC))
    raw["layers"]["pos"].update({"area": "morphosyntax", "scientific_id": "upos", "role": "annotation",
                                 "instrument": {"id": "test-tagger"}, "validation": {"status": "VALIDATED", "basis": "test"}})
    with_meta = S.load(raw)
    plain = S.load(SPEC)
    for bad in ({"colour": "red"}, {"instrument": {"id": "x", "version": {"constant": "1"}}}, {"validation": {"basis": "x"}},
                {"role": ""}):
        broken = json.loads(json.dumps(SPEC))
        broken["layers"]["pos"].update(bad)
        with pytest.raises(S.SpecError):
            S.load(broken)
    docs = [doc(1)]
    a = Store(tmp_path / "a", create=True)
    b = Store(tmp_path / "b", create=True)
    bindings = []
    for store, spec in ((a, plain), (b, with_meta)):
        store.register_types(TYPES, source="test")
        intake = Intake(store, spec, intake_id="in")
        for dvid, tables in docs:
            intake.add_document(dvid, tables)
        intake.close()
        R.freeze(store, spec, state_id="s1", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
                 binding=intake.binding)
        bindings.append(intake.binding)
    assert bindings[0] == bindings[1]                                # metadata never enters a part id
    layers = R.manifest(b, "s1")["layers"]
    assert layers["pos"]["admission_status"] == "PRODUCTION" and layers["pos"]["scientific_id"] == "upos"
    con = views.connect(b.root, "s1", allow_working_state=True, verification="unverified")
    row = con.execute("SELECT \"table\", admission_status, area, role, instrument_id, validation_status FROM csd_layers "
                      "WHERE layer = 'pos'").fetchone()
    assert row == ("tokens", "PRODUCTION", "morphosyntax", "annotation", "test-tagger", "VALIDATED")
    assert con.execute("SELECT count(*) FROM csd_layers").fetchone()[0] == len(layers)
    con = views.connect(a.root, "s1", allow_working_state=True, verification="unverified")
    assert con.execute("SELECT area FROM csd_layers WHERE layer = 'pos'").fetchone() == (None,)


def test_leaving_out_layers_refuses_every_dependency_route():
    """Section 3.5 (text 3.3): a release may leave out stand-off layers, never a base layer, and never one a kept part depends
    on by inputs, on_document_layers, a pins or version meta column, or a cluster/size/meta column lying in it."""
    spec = S.load(SPEC)
    reduced = spec.without_layers(["meta"])
    assert "meta" not in reduced.layers and "meta" not in reduced.table("documents").layers
    assert reduced.sha256() != spec.sha256()
    with pytest.raises(S.SpecError):
        spec.without_layers(["doc"])                                 # a base layer
    with pytest.raises(S.SpecError):
        spec.without_layers(["quality"])                             # pos binds on_document_layers quality
    routes = [
        {"layers": {"pos": {"inputs": ["meta"]}}},                   # inputs
        {"layers": {"pos": {"pins": ["nlp_artifact", "section"]}}},  # a pins column lying in meta
        {"layers": {"pos": {"version": {"meta": "section"}}}},       # a version meta column lying in meta
        {"meta": ["section"]},                                       # a spec meta column lying in meta
        {"cluster": ["country_id", "section"]},                      # a cluster column lying in meta
    ]
    for change in routes:
        raw = json.loads(json.dumps(SPEC))
        for k, v in change.items():
            if k == "layers":
                for layer, fields in v.items():
                    raw["layers"][layer].update(fields)
            else:
                raw[k] = v
        with pytest.raises(S.SpecError):
            S.load(raw).without_layers(["meta"])


def test_json_text_keeps_the_delivered_key_order(tmp_path):
    """Section 4.2 (text 3.3 correction): stored json text is compact JSON in the delivered key order; the identity uses the
    canonical form, so both orders give the same part id."""
    texts, bindings = [], []
    for name, feats in (("a", {"Number": "Sing", "Gender": "Fem"}), ("b", {"Gender": "Fem", "Number": "Sing"})):
        dvid, tables = doc(1, words=("casa",))
        tables["tokens"]["pos"][0]["feats"] = feats
        store, _spec, intake, *_ = build(tmp_path / name, [(dvid, tables)])
        con = views.connect(store.root, "s1", allow_working_state=True, verification="unverified")
        texts.append(con.execute("SELECT feats FROM tokens").fetchone()[0])
        bindings.append(intake.binding)
    assert texts == ['{"Number":"Sing","Gender":"Fem"}', '{"Gender":"Fem","Number":"Sing"}']
    assert bindings[0] == bindings[1]


def test_epoch_files_are_ordered_by_number(tmp_path):
    """Section 10 (text 3.3): epoch-<kkkk>.jsonl ordered by the parsed k, never by name; unpadded names accepted."""
    d = tmp_path / "registry"
    d.mkdir()
    for name in ("epoch-0000.jsonl", "epoch-1.jsonl", "epoch-0002.jsonl", "epoch-10.jsonl", *[f"epoch-{k}.jsonl" for k in range(3, 10)]):
        (d / name).write_text("", encoding="utf-8")
    ordered, problems = archive.epoch_files(d)
    assert [int(p.name[6:-6]) for p in ordered] == list(range(11)) and problems == []
    (d / "epoch-0001.jsonl").write_text("", encoding="utf-8")       # epoch 1 twice
    (d / "epoch-12.jsonl").write_text("", encoding="utf-8")         # a gap at 11
    _ordered, problems = archive.epoch_files(d)
    assert any("twice" in p for p in problems) and any("gap" in p for p in problems)


def test_release_frozen_from_a_working_state(tmp_path):
    """Section 6.5 (text revision 3.3): a release is the working state's parts for the decided members, under a recorded
    decision {id, by, at}; it adds no part; readers refuse a working state unless they opt in, and an unknown kind always."""
    raw = json.loads(json.dumps(SPEC))
    raw["layers"]["meta"]["status"] = "ACCEPTED_WITH_LIMITATION"             # a release refuses PROVISIONAL layers
    spec = S.load(raw)
    store = Store(tmp_path / "s", create=True)
    store.register_types(TYPES, source="test")
    docs = [doc(1), doc(2), doc(3, country="mx")]
    intake = Intake(store, spec, intake_id="in-w1")
    for dvid, tables in docs:
        intake.add_document(dvid, tables)
    intake.close()
    R.freeze(store, spec, state_id="w1", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
             binding=intake.binding)
    with pytest.raises(StoreError):                                          # a working state needs the opt-in
        views.connect(store.root, "w1", verification="unverified")
    decision = {"id": "TEST-REL-1", "by": "test", "at": "2026-12-14"}
    with pytest.raises(R.FreezeRefused):                                     # no decision, no release
        R.freeze_release(store, spec, from_state="w1", release_id="r1", decision={"id": "TEST-REL-1"})
    segments_before = set(store.segments())
    rel = R.freeze_release(store, spec, from_state="w1", release_id="r1", decision=decision, members=[docs[2][0], docs[0][0]])
    assert set(Store(store.root).segments()) == segments_before               # no part added
    man = R.manifest(store, "r1")
    assert man["freeze_kind"] == "release" and man["previous_release"] == "w1"
    assert "holding" not in man and "holding" not in R.manifest(store, "w1")   # section 7 (text 4.2): press releases only
    assert man["provenance"]["from_state"] == "w1" and man["readings"]["release_decision"] == decision
    assert man["documents"] == 2 and rel["membership_sha256"] != R.manifest(store, "w1")["membership_sha256"]
    con = views.connect(store.root, "r1", verification="unverified")                                     # a release is read without opting in
    assert {r[0] for r in con.execute("SELECT DISTINCT document_id FROM tokens").fetchall()} == {docs[0][0], docs[2][0]}
    with pytest.raises(R.FreezeRefused):                                     # only members the working state binds
        R.freeze_release(store, spec, from_state="w1", release_id="r2", decision=decision, members=["x:doc:9999:v:zzz"])
    with pytest.raises(R.FreezeRefused):                                     # only from a working state
        R.freeze_release(store, spec, from_state="r1", release_id="r3", decision=decision)
    assert verify.verify_state(store, "r1")["ok"]


def test_an_interrupted_release_freeze_is_set_aside_and_frozen_again(tmp_path):
    """Addendum 2026-12-17 item 4B: a freeze that stopped before its RELEASE event (with or without its manifest) leaves a directory
    whose id was never registered. The next freeze of that id sets it aside (never deleted) and freezes; a registered id is never moved."""
    raw = json.loads(json.dumps(SPEC))
    raw["layers"]["meta"]["status"] = "ACCEPTED_WITH_LIMITATION"
    spec = S.load(raw)
    store = Store(tmp_path / "s", create=True)
    store.register_types(TYPES, source="test")
    intake = Intake(store, spec, intake_id="in-w1")
    for dvid, tables in [doc(1), doc(2)]:
        intake.add_document(dvid, tables)
    intake.close()
    R.freeze(store, spec, state_id="w1", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
             binding=intake.binding)
    decision = {"id": "TEST-REL-1", "by": "test", "at": "2026-12-17"}
    for with_manifest in (False, True):
        rid = f"r-{int(with_manifest)}"
        partial = store.release_dir(rid)
        partial.mkdir(parents=True)
        (partial / "CORPUS_SPEC.json").write_text("{}", encoding="utf-8")               # the freeze's first write
        if with_manifest:
            (partial / "CSD_RELEASE.json").write_text('{"release_id": "%s"}' % rid, encoding="utf-8")   # its manifest, no event
        assert rid not in R.recorded_manifests(store)
        R.freeze_release(store, spec, from_state="w1", release_id=rid, decision=decision)
        assert rid in R.recorded_manifests(store) and verify.verify_state(store, rid)["ok"]
        aside = [p for p in (store.root / "releases").iterdir() if p.name.startswith(f".abandoned-{rid}-")]
        assert len([p for p in aside if p.is_dir()]) == 1 and len([p for p in aside if p.suffix == ".json"]) == 1
        assert all(not s.startswith(".") for s in Store(store.root).states())
    with pytest.raises(R.FreezeRefused):                                                  # a registered release is never set aside
        R.set_aside_unfinished(store, "r-1")
    with pytest.raises(R.FreezeRefused):                                                  # and never frozen twice
        R.freeze_release(store, spec, from_state="w1", release_id="r-1", decision=decision)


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
    first = verify.verify_state(store, "s1", buckets=0)
    assert first["outcome"] == "PASS" and first["fixity"]["checked"] > 0 and first["content"]["checked"] > 0
    second = verify.verify_state(store, "s1", buckets=0)
    assert second["ok"] and second["fixity"]["checked"] == 0 and second["fixity"]["reused"] == first["fixity"]["checked"]
    assert second["content"]["checked"] == 0 and second["content"]["coverage"] == 1.0      # keyed on content digests
    seg = next(s for s, h in store.segments().items() if h["layer"] == "text")
    path = store.object_path(seg)
    os.chmod(path, 0o644)
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 0xFF
    path.write_bytes(bytes(data))
    third = verify.verify_state(store, "s1", buckets=0)
    assert third["outcome"] == "FAIL" and any("hash" in p for p in third["fixity"]["problems"])
    fourth = verify.verify_state(store, "s1", buckets=0)        # negative evidence never counts as fresh
    assert fourth["outcome"] == "FAIL" and fourth["fixity"]["checked"] >= 1
    reg = store.root / "REGISTRY.jsonl"
    lines = reg.read_text(encoding="utf-8").splitlines()
    lines[1] = lines[1].replace('"SEGMENT"', '"SEGMENTX"')
    reg.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert store.check_registry()
    early = verify.verify_state(store, "s1")
    assert early["release"]["ok"] is False and early["ok"] is False      # the release's head no longer checks: stop early


def test_one_read_per_object_and_a_reader_refuses_what_is_not_verified(tmp_path):
    """P5: an object needing fixity and content is read once. The reader (views.connect) opens a state only with this copy's
    verification seal and nothing changed since -- no re-hash per query; an unverified reading is an explicit, labelled opt-in."""
    store, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    with pytest.raises(StoreError, match="no verification seal"):                       # missing evidence refuses
        views.connect(store.root, "s1", allow_working_state=True)
    con = views.connect(store.root, "s1", allow_working_state=True, verification="unverified")
    assert con.execute("SELECT verification FROM csd_access").fetchone()[0] == "UNVERIFIED_BY_OPT_IN"
    first = verify.verify_state(store, "s1", buckets=0)
    assert first["outcome"] == "PASS" and first["fixity"]["checked"] == first["fixity"]["objects"] > 0
    assert first["content"]["read_once_with_fixity"] == first["fixity"]["checked"] and first["content"]["segments_read"] == 0
    assert first["content"]["read_twice"] == 0 and first["seal"] == "s1.json"
    con = views.connect(store.root, "s1", allow_working_state=True)
    assert con.execute("SELECT verification FROM csd_access").fetchone()[0] == "VERIFIED"
    assert verify.check_seal(store, "s1") == [] and verify.check_seal(store, "s1", max_age_days=-1)    # stale is refused
    with pytest.raises(StoreError, match="older than"):
        views.connect(store.root, "s1", allow_working_state=True, max_seal_age_days=-1)
    small = verify.verify_state(store, "s1", buckets=0, full=True, single_read_max_bytes=0)              # above the bound: counted
    assert small["content"]["read_twice"] == small["fixity"]["checked"] and small["ok"]
    # an object damaged in place: the reader refuses without re-hashing (size/mtime against the seal) ...
    seg = next(s for s, h in store.segments().items() if h["layer"] == "text")
    path = store.object_path(seg)
    os.chmod(path, 0o644)
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 0xFF
    path.write_bytes(bytes(data))
    with pytest.raises(StoreError, match="changed or missing since its verification"):
        views.connect(store.root, "s1", allow_working_state=True)
    # ... verify finds it and withdraws the seal (negative evidence is never fresh): still refused
    assert verify.verify_state(store, "s1", buckets=0)["outcome"] == "FAIL"
    assert any("no verification seal" in p for p in verify.check_seal(store, "s1"))
    # a catalogue header changed after a passing verification: refused too
    store2, *_ = build(tmp_path / "t", [doc(3)])
    assert verify.verify_state(store2, "s1")["ok"]
    header = next((store2.root / "segments").glob("*.json"))
    os.chmod(header, 0o644)
    header.write_text(header.read_text(encoding="utf-8").replace('"written_utc"', '"written_utc" '), encoding="utf-8")
    assert any("catalogue of" in p for p in verify.check_seal(store2, "s1"))
    os.remove(header)                                                                   # missing: a finding, not a crash
    assert any("catalogue of" in p for p in verify.check_seal(store2, "s1"))


def test_a_reference_to_a_withdrawn_document_is_found(tmp_path):
    """The case of 2026-12-14: after a withdrawal, a relation of ANOTHER document still names the withdrawn one. Revision 3.3
    verified such a state PASS; the declared reference rule (revision-4 candidate) makes it a finding, and the reader refuses."""
    from coprepan.csd import withdrawal as W

    a, b = doc(1), doc(2, target="x:doc:0001:v:aaa")
    store, spec, *_ = build(tmp_path / "s", [a, b])
    refs = [{"table": "relations", "layer": "reuse", "column": "target_document_id", "rule": "recompute"}]
    assert verify.verify_state(store, "s1", references=refs)["outcome"] == "PASS"
    W.withdraw(store, [a[0]], decision="test-decision", basis="test basis", actor="test")
    intake = Intake(store, spec, intake_id="in-s2")                      # the next state binds B only -- its relation unchanged
    intake.add_document(*b)
    intake.close()
    R.freeze(store, spec, state_id="s2", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
             binding=intake.binding, previous="s1")
    assert verify.verify_state(store, "s2")["outcome"] == "PASS"                 # 3.3: nothing finds it
    found = verify.verify_state(store, "s2", references=refs)
    assert found["outcome"] == "WITHDRAWN_REFERENCES" and found["references"]["findings"] == 1
    assert found["references"]["examples"][0]["value"] == a[0]
    with pytest.raises(StoreError, match="WITHDRAWN_REFERENCES"):
        views.connect(store.root, "s2", allow_working_state=True)
    with pytest.raises(StoreError, match="rule"):
        W.check_references([{"table": "relations", "layer": "reuse", "column": "target_document_id", "rule": "filter"}])
    # recomputed (rule `recompute`): B without its relation to the withdrawn A -- no finding
    c = (b[0], {k: v for k, v in b[1].items() if k != "relations"})
    intake = Intake(store, spec, intake_id="in-s3")
    intake.add_document(*c)
    intake.close()
    R.freeze(store, spec, state_id="s3", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
             binding=intake.binding, previous="s2")
    assert verify.verify_state(store, "s3", references=refs)["outcome"] == "PASS"


def test_revision_4_candidate_reference_vectors(tmp_path):
    """docs/crosscorpus/csd_rev4_reference_vectors.json, every case through this implementation."""
    from coprepan.csd import withdrawal as W

    vectors = json.loads((Path(__file__).resolve().parents[1] / "docs" / "crosscorpus" / "csd_rev4_reference_vectors.json")
                         .read_text(encoding="utf-8"))
    ids = {f"d{i}": doc(i)[0] for i in range(1, 6)}

    def docs_of(members):
        out = []
        for name, target in members.items():
            i = int(name[1:])
            if target == "NULL":
                d = doc(i)
                d[1]["relations"] = {"reuse": [{"target_document_id": None, "text_match": "exact"}]}
            else:
                d = doc(i, target=ids[target] if target else None)
            out.append(d)
        return out

    for case in vectors["cases"]:
        root = tmp_path / case["id"]
        store, spec, *_ = build(root, docs_of(case["members"]))
        if case["expect"] == "REFUSED_DECLARATION":
            with pytest.raises(StoreError):
                verify.verify_state(store, "s1", references=case["references"])
            continue
        if case["withdrawn"]:
            W.withdraw(store, [ids[d] for d in case["withdrawn"]], decision="vector", basis="vector", actor="test")
        intake = Intake(store, spec, intake_id="in-s2")
        for dvid, tables in docs_of(case["members_after"]):
            intake.add_document(dvid, tables)
        intake.close()
        R.freeze(store, spec, state_id="s2", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
                 binding=intake.binding, previous="s1")
        result = verify.verify_state(store, "s2", references=case["references"])
        assert result["outcome"] == case["expect"], case["id"]
        assert result.get("references", {}).get("findings", 0) == case["findings"], case["id"]


def test_compaction_due_measures_and_compacts_nothing(tmp_path):
    store, *_ = build(tmp_path / "s", [doc(1), doc(2, country="bo")], staging=True)
    before = sorted(store.segments())
    plan = compaction.due(store, state_id="s1", policy={"min_staging_segments": 1})
    assert plan["policy_status"] == "PROPOSAL" and plan["due_pairs"] >= 1
    tok = next(r for r in plan["pairs"] if (r["table"], r["layer"]) == ("tokens", "text"))
    assert tok["staging_segments"] >= 1 and tok["staging_bytes"] > 0 and "staging_segments" in tok["because"]
    assert compaction.due(store)["due_pairs"] == 0                       # the proposed thresholds: nothing due for two documents
    assert sorted(store.segments()) == before                            # a report, never a compaction


def test_a_damaged_catalogue_is_a_finding_not_a_crash(tmp_path):
    store, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    seg = next(s for s, h in store.segments().items() if h["layer"] == "text")
    path = store.root / "segments" / f"{seg}.parts.parquet"
    os.chmod(path, 0o644)
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 0xFF
    path.write_bytes(bytes(data))
    result = verify.verify_state(store, "s1")
    assert result["outcome"] == "FAIL" and any("catalogue" in p for p in result["referential"]["problems"])


def test_fixity_evidence_is_copy_bound_and_rotates(tmp_path):
    import shutil

    store, *_ = build(tmp_path / "s", [doc(i, country=c) for i, c in enumerate(["ar", "mx", "cl", "pe", "uy"])])
    assert verify.verify_state(store, "s1", buckets=0)["ok"]
    objects = verify.verify_state(store, "s1", buckets=0)["fixity"]["objects"]
    rotated = sum(verify.verify_state(store, "s1", buckets=2)["fixity"]["checked"] for _ in range(2))
    assert rotated == objects                                   # every object re-hashed once within B runs
    copy = tmp_path / "copy"
    shutil.copytree(store.root, copy)
    (copy / "COPY_ID").write_text("copy-other\n", encoding="utf-8")
    other = verify.verify_state(Store(copy), "s1", buckets=0)
    assert other["fixity"]["reused"] == 0 and other["fixity"]["checked"] == objects    # another copy's evidence never counts
    assert other["content"]["checked"] == 0                     # content evidence is about rows, keyed on their digest


def test_release_check_fails_closed(tmp_path):
    store, spec, *_ = build(tmp_path / "s", [doc(1)])
    assert R.check_release(store, "s1", spec_sha256=spec.sha256()) == []
    assert R.check_release(store, "s1", spec_sha256="0" * 64) != []
    path = store.release_dir("s1") / "CSD_RELEASE.json"
    os.chmod(path, 0o644)
    man = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**man, "contract_revision": 99}), encoding="utf-8")
    assert any("recorded" in p for p in R.check_release(store, "s1"))
    with pytest.raises(StoreError):
        views.connect(store.root, "s1", allow_working_state=True, verification="unverified")
    types_file = store.release_dir("s1") / "TYPES.json"
    assert json.loads(types_file.read_text(encoding="utf-8"))["tokens"]["feats"] == "json"


def test_registry_rotation_keeps_heads_checkable(tmp_path):
    store, spec, intake, receipt, frozen = build(tmp_path / "s", [doc(1)])
    head = frozen["registry_head"]
    sealed = store.seal_epoch(reason="test")
    assert sealed["sealed"] == "epoch-0000.jsonl" and store.registry_head()["epoch"] == 1
    opening = json.loads((store.root / "REGISTRY.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert opening["event"] == "EPOCH_OPEN" and opening["previous_line_sha256"] is None
    assert opening["sealed_head"] == sealed["sealed_head"]
    store.append_registry({"event": "NOTE"})
    assert store.check_registry() == []
    assert store.check_head(head) == []
    assert store.check_head({**head, "last_line_sha256": "0" * 64}) != []
    assert store.check_head({"epoch": 2, "lines": 1, "last_line_sha256": "0" * 64}) != []
    assert verify.verify_state(store, "s1")["ok"]                # a state frozen before the seal still verifies


def test_withdrawal_quarantines_and_fails_closed(tmp_path):
    docs = [doc(1), doc(2), doc(3)]
    store, spec, intake, receipt, frozen = build(tmp_path / "s", docs)
    gone = docs[1][0]
    from coprepan.csd import withdrawal

    with pytest.raises(StoreError):
        withdrawal.withdraw(store, [gone], decision="W-1", basis="", actor="test")
    result = withdrawal.withdraw(store, [gone], decision="W-1", basis="test basis", actor="test", selector={"outlet_id": "x"})
    assert result["segments_affected"] >= 1 and result["quarantined"]
    for sha in result["quarantined"]:
        assert store.quarantine_path(sha).is_file() and not store.available(sha)       # moved, never erased
    with pytest.raises(views.WithdrawnParts):                    # the frozen state fails closed on the withdrawn parts
        views.connect(store.root, "s1", allow_working_state=True, verification="unverified")
    con = views.connect(store.root, "s1", reduced_reading=True, allow_working_state=True, verification="unverified")
    assert {r[0] for r in con.execute("SELECT DISTINCT document_id FROM csd_withdrawn").fetchall()} == {gone}
    assert read_reduced(con) == expected_tokens([docs[0], docs[2]])                      # the other parts keep ids and rows
    checked = verify.verify_state(store, "s1")
    assert checked["outcome"] == "WITHDRAWN_PARTS" and not checked["ok"]
    again = Intake(store, spec, intake_id="again")
    with pytest.raises(IntakeRefused):                           # an intake refuses the document from now on
        again.add_document(*docs[1])
    with pytest.raises(R.FreezeRefused):                         # and a delta cannot carry it
        R.freeze(store, spec, state_id="s2", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
                 binding=intake.binding)
    keep = {k: v for k, v in intake.binding.items() if k[2] != gone}
    R.freeze(store, spec, state_id="s2", kind="working_state", documents=[d for d in intake.order if d != gone],
             cluster_of=intake.cluster_of, binding=keep, previous="s1")
    assert verify.verify_state(store, "s2")["outcome"] == "PASS"


def read_reduced(con):
    rows = con.execute('SELECT * EXCLUDE (_csd_document_id, _csd_doc_order, _csd_row_ix) FROM tokens '
                       'ORDER BY _csd_doc_order, _csd_row_ix').fetchall()
    cols = [d[0] for d in con.description]
    return views.decode_rows([dict(zip(cols, r)) for r in rows], {"feats": "json"})


def test_reader_vector(tmp_path):
    """Contract section 13 (revision 3): the reader vector, executed against DuckDB by this implementation's own reader."""
    vec = json.loads((CONTRACT_DIR / "conformance" / "VECTORS.json").read_text(encoding="utf-8"))["reader"]
    columns = {"documents": sorted({c for d in vec["documents"] for c in d} - {"document_id"}),
               "tokens": sorted({c for rows in vec["tokens"].values() for r in rows for c in r} - {"document_id"})}
    spec = S.load(vec["corpus_spec"], columns=columns)
    store = Store(tmp_path / "s", create=True)
    store.register_types({"documents": {"title": "str"},
                          "tokens": {"token_id": "str", "form": "str", "upos": "str", "feats": "json"}}, source="vector")
    intake = Intake(store, spec, intake_id="vector")
    for d in vec["documents"]:
        rows = [{k: v for k, v in r.items() if k != "document_id"} for r in vec["tokens"][d["document_id"]]]
        intake.add_document(d["document_id"], {"documents": {"document": [{"title": d["title"]}]},
                                               "tokens": spec.table("tokens").split(rows)})
    intake.close()
    R.freeze(store, spec, state_id="r-vector", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
             binding=intake.binding)
    con = views.connect(store.root, "r-vector", allow_working_state=True, verification="unverified")
    for q in vec["queries"]:
        ids = "[" + ", ".join("'" + i.replace("'", "''") + "'" for i in q["document_ids"]) + "]::VARCHAR[]"
        rows = con.execute(f"SELECT * FROM {q['macro']}({ids})").fetchall()
        cols = [c[0] for c in con.description]
        got = views.decode_rows([dict(zip(cols, r)) for r in rows], {"feats": "json"})
        want = q["expected_rows"]
        assert len(got) == len(want)
        assert [{k: r[k] for k in (want[0] if want else {})} for r in got] == want


def test_corpus_scoped_groups(tmp_path):
    store, *_ = build(tmp_path / "s", [doc(1)], groups={"run-1": [{"fetch_id": "f1", "state": "DONE_NOT_CORE"}]})
    con = views.connect(store.root, "s1", allow_working_state=True, verification="unverified")
    assert con.execute("SELECT run_id, fetch_id, state FROM decisions").fetchall() == [("run-1", "f1", "DONE_NOT_CORE")]
    macros = {r[0] for r in con.execute("SELECT function_name FROM duckdb_functions() WHERE function_type = 'table_macro'").fetchall()}
    assert "tokens_for_documents" in macros and "decisions_for_documents" not in macros     # keyed by group, not by document


def test_the_controlled_copy_never_carries_copy_state_and_verifies_itself(tmp_path):
    from coprepan.csd import copying

    store, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    assert verify.verify_state(store, "s1", buckets=0)["ok"]
    with pytest.raises(StoreError):
        copying.copy_store(store.root, store.root)                                  # never into an existing directory
    raw = copying.copy_store(store.root, tmp_path / "unverified", verify_copy=False)
    assert raw["copy_state_left_out"] >= 3 and not raw["ok"]
    assert not (tmp_path / "unverified" / "COPY_ID").exists() and not (tmp_path / "unverified" / "seals").exists()
    with pytest.raises(StoreError):                                                  # no copy id, no evidence: refused
        views.connect(tmp_path / "unverified", "s1", allow_working_state=True)
    out = copying.copy_store(store.root, tmp_path / "backup")
    assert out["ok"] and out["verified"]["s1"]["ok"] and out["copy_id"] != store.copy_id
    con = views.connect(tmp_path / "backup", "s1", allow_working_state=True)
    assert con.execute("SELECT copy, copy_binding FROM csd_access").fetchone() == (out["copy_id"], "BOUND")
    assert read_tokens(Store(tmp_path / "backup"), "s1") == read_tokens(store, "s1")
    assert verify.check_seal(Store(store.root), "s1") == [] and not (store.root / ".writer.lock").exists()
    # a restore to the place of a lost original is a new copy, verified on its own
    lost = store.root
    os.replace(lost, tmp_path / "lost-original")
    back = copying.copy_store(tmp_path / "backup", lost)
    assert back["ok"] and back["copy_id"] not in (store.copy_id, out["copy_id"])


def _csd_press_cli():
    import importlib.util

    spec = importlib.util.spec_from_file_location("csd_press_under_test", Path(__file__).resolve().parents[1] / "scripts" / "csd_press.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_freeze_command_leaves_out_provisional_layers_on_request(tmp_path, monkeypatch, capsys):
    """A release refuses PROVISIONAL layers; ``freeze --without-layer`` leaves them out (section 3.5) as the release's declared
    specification change (the first binding CO.PRE.PAN release, 2026-12-17: editorial metadata and text reuse are PROVISIONAL)."""
    from coprepan.csd import press

    store, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    monkeypatch.setattr(press, "load_spec", lambda: S.load(SPEC))
    assert S.load(SPEC).layers["meta"].status == "PROVISIONAL"
    cli = _csd_press_cli()
    base = ["freeze", "--store", str(store.root), "--from-state", "s1", "--decision-id", "TEST-REL", "--by", "test"]
    with pytest.raises(R.FreezeRefused):
        cli.main(base + ["--release-id", "r1"])
    assert "r1" not in R.recorded_manifests(store)
    assert cli.main(base + ["--release-id", "r1", "--without-layer", "meta"]) == 0
    out = json.loads(capsys.readouterr().out)
    man = R.manifest(store, "r1")
    assert out["release_id"] == "r1" and man["freeze_kind"] == "release" and "meta" not in man["layers"]
    assert man["provenance"]["spec_change"]["reason"].startswith("the release leaves out layer(s) meta")
    assert verify.verify_state(store, "r1")["ok"]


def _backup_log(root: Path) -> list[dict]:
    return [json.loads(x) for x in (root / "backup_log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


def test_the_daily_backup_copies_and_verifies_once_a_day(tmp_path, capsys):
    """D7: the first run of a day copies (copy-store, fully verified) and records the verification beside the copy; a second run
    the same day is a no-op. Driven through the CLI for the exit codes."""
    from coprepan.csd import backup

    store, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    root = tmp_path / "backup" / "csd"
    (tmp_path / "backup").mkdir()
    cli = _csd_press_cli()
    argv = ["backup", "--store", str(store.root), "--to-root", str(root), "--keep", "3", "--date", "2026-12-17"]
    assert cli.main(argv) == 0
    first = json.loads(capsys.readouterr().out)
    assert first["outcome"] == "COPIED" and first["copy"]["ok"] and first["copy"]["verified"]["s1"]["ok"]
    record = json.loads((root / "2026-12-17" / backup.RECORD).read_text(encoding="utf-8"))
    assert record["ok"] is True and record["copy_id"] == first["copy"]["copy_id"] and record["date"] == "2026-12-17"
    assert (root / "2026-12-17" / "store" / "COPY_ID").exists()          # the copy holds its own id; the record is outside it
    assert not (root / "2026-12-17" / "store" / backup.RECORD).exists()
    before = sorted(p.name for p in root.rglob("*"))
    assert cli.main(argv) == 0
    second = json.loads(capsys.readouterr().out)
    assert second["outcome"] == "ALREADY_VERIFIED" and "copy" not in second
    assert sorted(p.name for p in root.rglob("*")) == before            # nothing copied, nothing removed
    # 2026-12-22 (audit OPS-1): a run that copies also logs a ``backup_started`` line (pid, time) before the copy
    assert [e["outcome"] for e in _backup_log(root) if e["event"] != "backup_started"] == ["COPIED", "ALREADY_VERIFIED"]
    assert [e["event"] for e in _backup_log(root)].count("backup_started") == 1
    assert not (store.root / ".writer.lock").exists() and not (store.root / "backup_log.jsonl").exists()
    # never inside the preservation BACKUP root (its marker: nothing in it is deleted by a tool)
    preservation_backup = tmp_path / "preservation-backup"
    preservation_backup.mkdir()
    (preservation_backup / "BACKUP_ROOT.json").write_text("{}", encoding="utf-8")
    refused = ["backup", "--store", str(store.root), "--to-root", str(preservation_backup / "csd"), "--date", "2026-12-17"]
    assert cli.main(refused) == 3
    assert json.loads(capsys.readouterr().out)["outcome"] == "REFUSED" and not (preservation_backup / "csd").exists()


def test_the_daily_backup_keeps_the_newest_verified_copies_and_nothing_else_is_touched(tmp_path):
    from coprepan.csd import backup

    store, *_ = build(tmp_path / "s", [doc(1)])
    root = tmp_path / "csd"
    root.mkdir()
    (root / "notes").mkdir()                                            # not a date: never touched
    (root / "notes" / "keep.txt").write_text("a person's file", encoding="utf-8")
    (root / "2026-13-01").mkdir()                                       # looks like a date, is none
    (root / "2026-11-30").mkdir()                                       # an interrupted copy: no record
    (root / "2026-11-30" / "store").mkdir()
    (root / "2026-11-30" / "store" / "partial.bin").write_bytes(b"x")
    days = ["2026-12-01", "2026-12-02", "2026-12-03"]
    for day in days:                                                    # up to keep verified copies: nothing removed
        out = backup.run_backup(store.root, root, keep=3, today=day)
        assert out["outcome"] == "COPIED" and out["retention"]["removed"] == []
    (root / "2026-12-01" / "operator-note.txt").write_text("hands off", encoding="utf-8")   # more than copy + record
    for day in ("2026-12-04", "2026-12-05"):
        out = backup.run_backup(store.root, root, keep=3, today=day)
        assert out["outcome"] == "COPIED"
    ret = out["retention"]
    assert ret["verified"][:3] == ["2026-12-05", "2026-12-04", "2026-12-03"]
    assert [r["dir"] for r in ret["removed"]] == ["2026-12-02"] and ret["removed"][0]["outcome"] == "REMOVED"
    assert ret["removed"][0]["bytes"] > 0 and ret["removed"][0]["files"] > 0
    assert [k["dir"] for k in ret["kept_back"]] == ["2026-12-01"]
    assert sorted(p.name for p in root.iterdir()) == ["2026-11-30", "2026-12-01", "2026-12-03", "2026-12-04", "2026-12-05",
                                                      "2026-13-01", "backup_log.jsonl", "notes"]
    assert ret["unverified"] == ["2026-11-30"] and set(ret["foreign"]) == {"2026-13-01", "notes"}
    assert (root / "notes" / "keep.txt").exists() and (root / "2026-11-30" / "store" / "partial.bin").exists()
    receipts = [e for e in _backup_log(root) if e["event"] == "remove"]
    assert len(receipts) == 1 and receipts[0]["dir"] == "2026-12-02" and receipts[0]["bytes"] == ret["removed"][0]["bytes"]
    assert "D7 retention" in receipts[0]["why"] and receipts[0]["record"]["date"] == "2026-12-02"
    with pytest.raises(ValueError):
        backup.run_backup(store.root, root, keep=0, today="2026-12-06")


def test_a_failed_backup_verification_leaves_no_record_and_prunes_nothing(tmp_path, monkeypatch):
    from coprepan.csd import backup

    store, *_ = build(tmp_path / "s", [doc(1)])
    root = tmp_path / "csd"
    root.mkdir()
    for day in ("2026-12-01", "2026-12-02"):
        assert backup.run_backup(store.root, root, keep=1, today=day)["outcome"] == "COPIED"
    assert sorted(p.name for p in root.iterdir() if p.is_dir()) == ["2026-12-02"]           # keep=1 removed the older one
    monkeypatch.setattr(verify, "verify_state", lambda *a, **k: {"ok": False, "outcome": "INJECTED_FAILURE"})
    out = backup.run_backup(store.root, root, keep=1, today="2026-12-03")
    assert out["outcome"] == "VERIFY_FAILED" and backup.EXIT_CODES[out["outcome"]] == 1
    assert not (root / "2026-12-03" / backup.RECORD).exists() and (root / "2026-12-03" / "store").is_dir()
    assert "skipped" in out["retention"] and (root / "2026-12-02" / backup.RECORD).exists()
    monkeypatch.undo()
    again = backup.run_backup(store.root, root, keep=1, today="2026-12-03")                  # a failed run is no retry licence
    assert again["outcome"] == "BLOCKED_UNVERIFIED_PRESENT" and backup.EXIT_CODES[again["outcome"]] == 3
    assert (root / "2026-12-02").exists() and (root / "2026-12-03" / "store").exists()
    nxt = backup.run_backup(store.root, root, keep=1, today="2026-12-04")
    assert nxt["outcome"] == "COPIED" and [r["dir"] for r in nxt["retention"]["removed"]] == ["2026-12-02"]
    assert nxt["retention"]["unverified"] == ["2026-12-03"]                                  # left for a person
    with store.writer("an intake"):                                                           # a live writer: nothing copied
        held = backup.run_backup(store.root, root, keep=1, today="2026-12-05")
    assert held["outcome"] == "BLOCKED_LOCK" and not (root / "2026-12-05").exists()


def test_a_byte_copy_of_a_verified_store_is_not_verified(tmp_path):
    """Evidence is valid for one physical copy: a byte copy (backup, restore, duplicate; sizes and mtimes kept) carries COPY_ID
    and the seal, but not the identity of the file that holds the id -- the reader refuses it; verify on the copy sets the
    inherited id aside, gives the copy its own and verifies it from scratch; the original stays verified."""
    import shutil

    store, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    assert store.copy_binding_problem() is None
    assert verify.verify_state(store, "s1", buckets=0)["ok"]
    copy_root = tmp_path / "copy"
    shutil.copytree(store.root, copy_root)                          # copy2: mtimes kept, so size/mtime alone would match
    copy = Store(copy_root)
    assert copy.copy_id == store.copy_id
    assert "carried over from another physical copy" in copy.copy_binding_problem()
    with pytest.raises(StoreError, match="carried over"):
        views.connect(copy_root, "s1", allow_working_state=True)
    opted = views.connect(copy_root, "s1", allow_working_state=True, verification="unverified")     # the status is exposed
    assert opted.execute("SELECT verification, copy_binding FROM csd_access").fetchone() == ("UNVERIFIED_BY_OPT_IN", "INHERITED")
    res = verify.verify_state(copy, "s1", buckets=0)
    assert res["copy_binding"]["action"] == "replaced_inherited" and res["copy_binding"]["from"] == store.copy_id
    assert res["copy"] != store.copy_id and res["ok"]
    # no fixity evidence of the original counted: every object re-hashed on this copy. Content evidence is a statement about
    # bytes named by their hash, so it stands wherever fixity has just been shown on this copy.
    assert res["fixity"]["reused"] == 0 and res["fixity"]["checked"] == res["fixity"]["objects"] > 0
    assert (copy_root / f"COPY_ID.inherited-{store.copy_id}").exists()        # set aside, not deleted
    con = views.connect(copy_root, "s1", allow_working_state=True)
    assert con.execute("SELECT copy, copy_binding FROM csd_access").fetchone() == (res["copy"], "BOUND")
    assert verify.check_seal(Store(store.root), "s1") == []                     # the original is untouched
    moved = tmp_path / "moved"                                                  # a move on the same volume is the same copy
    os.replace(copy_root, moved)
    assert Store(moved).copy_binding_problem() is None and Store(moved).copy_binding_status() == "BOUND"
    assert views.connect(moved, "s1", allow_working_state=True) is not None                     # moved: still verified
    os.remove(moved / "COPY_ID.binding.json")                                                  # a store without a binding
    assert Store(moved).copy_binding_status() == "UNBOUND"
    with pytest.raises(StoreError, match="not bound"):                                         # our reader is strict
        views.connect(moved, "s1", allow_working_state=True)


def test_a_group_key_listed_twice_is_refused(tmp_path):
    """Revision 4 candidate R4.2: (table, group_key) is unique -- the freeze refuses a duplicate, the reader a GROUPS file
    that lists one twice."""
    store = Store(tmp_path / "s", create=True)
    spec = S.load(SPEC)
    store.register_types(TYPES, source="test")
    intake = Intake(store, spec, intake_id="in-g", staging=False, row_group_rows=3)
    d = doc(1)
    intake.add_document(d[0], d[1])
    intake.add_group("decisions", "run-1", {"ledger": [{"fetch_id": "f1", "state": "DONE_NOT_CORE"}]})
    intake.close()
    with pytest.raises(R.FreezeRefused, match="listed twice"):
        R.freeze(store, spec, state_id="g1", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
                 binding=intake.binding, groups={"decisions": ["run-1", "run-1"]})
    R.freeze(store, spec, state_id="g2", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
             binding=intake.binding, groups={"decisions": ["run-1"]})
    assert R.check_release(store, "g2") == []
    # the reader gate sees the group keys the binding binds, and the GROUPS rows in (table, group_key) order
    man = R.manifest(store, "g2")
    assert R._bound_group_keys(store, store.release_dir("g2"), man) == {"decisions": {"run-1"}}


REV4_GROUPS_VECTORS = CONTRACT_DIR.parents[1] / "docs" / "crosscorpus" / "csd_rev4_groups_vectors.json"


def _rev4_groups_cases():
    return json.loads(REV4_GROUPS_VECTORS.read_text(encoding="utf-8"))["groups_cases"]


@pytest.mark.parametrize("case", _rev4_groups_cases(), ids=lambda c: c["id"])
def test_the_rev4_groups_vectors_give_their_verdict_in_the_reader_rule(tmp_path, case):
    """The revision-4 candidate vectors for R4.2 (drafted for both implementations) run through the reader's own rules:
    the binding-file check for a digest case, otherwise ``groups_problems``, which ``check_release`` -- and so every read
    path (views, verify, package) -- applies."""
    import pyarrow as pa

    rows = [tuple(r) for r in case["rows"]]
    if "entry" in case:
        s = pa.string()
        R._write_parquet(tmp_path / "GROUPS.parquet", {"table": [t for t, _k in rows], "group_key": [k for _t, k in rows]},
                         pa.schema([("table", s), ("group_key", s)]))
        problem = R.check_binding_file(tmp_path, "GROUPS.parquet", {"file": "GROUPS.parquet", **case["entry"]})
        assert (problem is None) == (case["expect"] == "accept")
        return
    problems = R.groups_problems(revision=case["contract_revision"], manifest_groups=case["manifest_groups"],
                                 has_groups_entry=case["has_groups_entry"], rows=rows,
                                 bound={t: set(v) for t, v in case["bound"].items()})
    if case["expect"] == "accept":
        assert problems == []
    else:
        assert problems and any(p.startswith(case["finding"] + ":") for p in problems), problems


def test_the_rev4_binding_order_vector_is_the_writers_order(tmp_path):
    """R4.9 candidate vector: both input orders give the expected PARTS and SEGMENTS order. The writer itself is held to it by
    ``test_the_binding_files_do_not_depend_on_the_bindings_order``."""
    case = json.loads(REV4_GROUPS_VECTORS.read_text(encoding="utf-8"))["binding_order_cases"][0]
    cols = case["parts_columns"]
    key = lambda r: tuple(r[cols.index(c)] for c in case["parts_order_key"])           # noqa: E731
    assert sorted(case["input_a"], key=key) == sorted(case["input_b"], key=key) == case["expected_parts"]
    assert sorted(case["segments_input"]) == case["expected_segments"]


def test_physically_minimised_package(tmp_path):
    docs = [doc(1), doc(2), doc(3, country="mx")]
    store, spec, *_ = build(tmp_path / "s", docs, groups={"run-1": [{"fetch_id": "f1", "state": "DONE_NOT_CORE"}]})
    out = tmp_path / "pkg"
    with pytest.raises(StoreError):                              # section 6.5: a working state is never packaged externally
        archive.package(store, spec, "s1", tmp_path / "w", cleared=[docs[0][0]], external=True, contract_dir=CONTRACT_DIR,
                        selection_decision="test selection")
    # a release frozen from the working state; the PROVISIONAL layer "meta" is left out (section 3.5, text 3.3)
    R.freeze_release(store, spec, from_state="s1", release_id="r1", without_layers=["meta"],
                     decision={"id": "TEST-1", "by": "test", "at": "2026-12-15"})
    spec = S.load(json.loads((store.release_dir("r1") / "CORPUS_SPEC.json").read_text(encoding="utf-8")))
    with pytest.raises(StoreError):
        archive.package(store, spec, "r1", tmp_path / "x", cleared=None, external=True, contract_dir=CONTRACT_DIR)
    with pytest.raises(StoreError):                              # a SUBSET needs the decision that chose it
        archive.package(store, spec, "r1", tmp_path / "z", cleared=[docs[0][0]], external=True, contract_dir=CONTRACT_DIR)
    result = archive.package(store, spec, "r1", out, cleared=[docs[0][0], docs[2][0]], external=True, contract_dir=CONTRACT_DIR,
                             selection_decision="test selection")
    assert result["documents"] == 2 and result["segments_rewritten"] >= 1
    checked = archive.verify_package(out, forbidden=[docs[1][0], "run-1"])
    assert checked["ok"], checked
    assert checked["store_verification"] == {"r1": "PASS"}                 # the unchanged store verifier on data/
    assert not (out / "data" / "COPY_ID").exists() and not (out / "data" / "EVIDENCE.jsonl").exists()   # copy state never payload
    assert archive.verify_package(out, forbidden=[docs[1][0]])["ok"]      # verifying again: the bag was not changed
    # P5: objects and catalogues are not hashed again at packaging (their registration hashed this copy's files); every other
    # file once. The package verifier leaves each object to the store verifier's full fixity pass (one read)
    assert result["hashing"]["reused_from_registration"] >= 2 * result["segments_rewritten"]
    assert checked["hashing"]["objects_hashed_here"] == 0 and checked["hashing"]["objects_confirmed_by_store_verifier"] > 0
    con = views.connect(out / "data", "r1", verification="unverified")
    assert con.execute("SELECT count(DISTINCT document_id) FROM tokens").fetchone()[0] == 2
    assert "section" not in [r[0] for r in con.execute("DESCRIBE documents").fetchall()]      # the left-out layer
    sql = (out / "data" / "views.sql").read_text(encoding="utf-8")
    assert "${PACKAGE}" in sql and str(tmp_path.as_posix()) not in sql
    man = R.manifest(Store(out / "data"), "r1")
    derivation = man["package_derivation"]
    assert derivation["selection"] == {"members_kept": 2, "members_of_release": 3, "tables_left_out": ["decisions"],
                                       "decision": "test selection"}
    with pytest.raises(StoreError):                              # a reader asking for the release refuses a SUBSET
        views.connect(out / "data", "r1", whole_release=True, verification="unverified")
    assert derivation["kind"] == "SUBSET" and derivation["from_release_manifest_sha256"] == \
        json.loads(json.dumps(R.recorded_manifests(store)))["r1"]
    source = R.manifest(store, "r1")
    assert derivation["source_registry_head"] == source["registry_head"]
    assert man["provenance"] == source["provenance"] and man["previous_release"] == source["previous_release"]
    # a SUBSET with fewer members and tables states its own membership and bound types (the release's stay in provenance/);
    # every packaged table's types are the release's
    assert all(source["types"][t] == cols for t, cols in man["types"].items()) and "decisions" not in man["types"]
    assert man["membership_sha256"] != source["membership_sha256"]
    assert (out / "data" / "provenance" / "CSD_RELEASE.json").is_file()
    last = json.loads((out / "data" / "REGISTRY.jsonl").read_text(encoding="utf-8").splitlines()[-1])   # section 10, rev 3.1
    from coprepan.csd.identity import sha256_file

    assert last["event"] == "RELEASE" and last["release_id"] == "r1"
    events = [json.loads(x)["event"] for x in (out / "data" / "REGISTRY.jsonl").read_text(encoding="utf-8").splitlines()]
    assert "DERIVED_SEGMENT" in events and "COMPACTED_SEGMENT" not in events      # a rewrite down to cleared parts
    assert last["csd_manifest_sha256"] == sha256_file(out / "data" / "releases" / "r1" / "CSD_RELEASE.json")
    assert (out / "data" / "provenance" / "registry" / "epoch-0000.jsonl").is_file()
    assert (out / "data" / "contract" / "CONTRACT.md").is_file() and (out / "data" / "contract" / "VECTORS.json").is_file()
    crate = json.loads((out / "data" / "ro-crate-metadata.json").read_text(encoding="utf-8"))
    assert crate["@graph"][1]["csd:freezeKind"] == "release"
    # an internal package of the working state, whole content: allowed, and its RO-Crate says it is not a release
    whole_spec = S.load(SPEC)
    whole = archive.package(store, whole_spec, "s1", tmp_path / "whole", cleared=None, external=False, contract_dir=CONTRACT_DIR,
                            include_corpus_scoped=True)      # the state's whole content: no decision needed
    s1 = R.manifest(store, "s1")
    wman = R.manifest(Store(tmp_path / "whole" / "data"), "s1")
    assert wman["package_derivation"]["kind"] in ("PACKAGED", "MINIMISED") and "selection" not in wman["package_derivation"]
    assert all(wman[f] == s1[f] for f in ("membership_sha256", "types_sha256", "corpus_spec"))
    assert R.release_fields_differing(wman, s1) == [] and wman["frozen_utc"] == s1["frozen_utc"]
    assert archive.verify_package(tmp_path / "whole")["ok"] and whole["documents"] == 3
    crate = json.loads((tmp_path / "whole" / "data" / "ro-crate-metadata.json").read_text(encoding="utf-8"))
    assert "NOT A RELEASE" in crate["@graph"][1]["description"]

    views.connect(tmp_path / "whole" / "data", "s1", whole_release=True, allow_working_state=True, verification="unverified")
    other = S.load({**SPEC, "name": "another/1"})
    with pytest.raises(StoreError):                              # a package is refused for another specification
        archive.package(store, other, "s1", tmp_path / "y", cleared=[docs[0][0]], external=False, contract_dir=CONTRACT_DIR)
    # a changed object is still found: the store verifier's fixity fails and the object is hashed against the bag manifest
    obj = next((tmp_path / "whole" / "data" / "objects").rglob("*.parquet"))
    os.chmod(obj, 0o644)
    raw = bytearray(obj.read_bytes())
    raw[len(raw) // 2] ^= 0xFF
    obj.write_bytes(bytes(raw))
    bad = archive.verify_package(tmp_path / "whole", evidence_root=tmp_path / ".whole-second-verifier")
    assert not bad["ok"] and any("does not match" in p for p in bad["problems"])

def test_structural_columns_in_a_catalogue_are_no_data_and_an_untyped_data_column_is_named(tmp_path, monkeypatch):
    """Sections 3.2, 4.2 and 5: a catalogue may name part_id, document_id and row_ix beside the layer's columns (CO.RA.PAN's do);
    they are not decoded and not in the content digest. A data column without a registered type is a named finding, and a changed
    value is still found."""
    store, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    seg = next(s for s, h in store.segments().items() if h["table"] == "tokens" and h["layer"] == "pos")
    header = tmp_path / "s" / "segments" / f"{seg}.json"
    catalogue = json.loads(header.read_text(encoding="utf-8"))
    catalogue["columns"] = ["part_id", "document_id", "row_ix", *catalogue["columns"]]
    os.chmod(header, 0o644)
    header.write_text(json.dumps(catalogue), encoding="utf-8")
    result = verify.verify_state(Store(tmp_path / "s"), "s1", full=True)
    assert result["ok"] and result["content"]["checked"] > 0, result["content"]

    real_types = Store.types
    monkeypatch.setattr(Store, "types", lambda self: {t: {c: v for c, v in cols.items() if (t, c) != ("tokens", "upos")}
                                                     for t, cols in real_types(self).items()})
    refused = verify.verify_state(Store(tmp_path / "s"), "s1", full=True)
    assert not refused["ok"] and not refused["content"]["ok"]
    assert any(p.endswith("without a registered type in table tokens: upos") for p in refused["content"]["problems"]), refused["content"]
    monkeypatch.undo()

    import pyarrow.parquet as pq

    real_read = pq.read_table

    def changed(*args, **kwargs):
        table = real_read(*args, **kwargs)
        if "upos" not in table.column_names:
            return table
        values = table.column("upos").to_pylist()
        return table.set_column(table.column_names.index("upos"), "upos", pa.array(["VERB", *values[1:]], type=pa.string()))

    monkeypatch.setattr(pq, "read_table", changed)
    found = verify.verify_state(Store(tmp_path / "s"), "s1", full=True)
    assert not found["ok"] and any("does not give its digest" in p for p in found["content"]["problems"]), found["content"]


@pytest.mark.parametrize("case", json.loads((Path(__file__).resolve().parents[1] / "contracts" / "crosscorpus-scientific-dataset-v1"
                                             / "conformance" / "VECTORS_TEXT_4_1.json").read_text(encoding="utf-8"))["first_registration"],
                         ids=lambda c: f"{c['registered']}-{c['wanted']}-{c['segments_hold_values']}")
def test_the_first_registration_of_a_null_column_follows_contract_text_4_1(tmp_path, case):
    """Section 4 point 6: under null, stored values are JSON text; a column that holds some is never typed str afterwards."""
    store, *_ = build(tmp_path / "s", [doc(1)])
    table, column = "documents", "a_column_of_the_case"
    store.register_types({table: {column: case["registered"]}}, source="vector")
    store._holds_values = lambda t, c: case["segments_hold_values"]
    try:
        store.register_types({table: {column: case["wanted"]}}, source="vector")
    except StoreError:
        refused = True
    else:
        refused = False
    now = store.types()[table][column]
    if case["conforming"]:
        # a refusal keeps the registry as it was; the vectors allow it ("registers json or refuses")
        assert now in case["conforming"] or (refused and now == case["registered"])
    else:
        assert refused and now == case["registered"]
    assert now != "str" or "str" in case["conforming"] or case["registered"] == "str"


def test_a_column_with_stored_values_is_found_in_the_segments(tmp_path):
    store, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    header = next(iter(store.segments().values()))
    assert any(store._holds_values(header["table"], column) for column in header["columns"])
    assert store._holds_values(header["table"], "no_such_column") is False


def test_whole_package_of_a_release_carries_every_manifest_field(tmp_path, monkeypatch):
    """Section 10: a PACKAGED or MINIMISED package's manifest differs from the release's in binding, registry head and
    package_derivation only; the packaging time is never the freeze time, and the verifier refuses a package that says so."""
    docs = [doc(1), doc(2), doc(3, country="mx")]
    store, spec, *_ = build(tmp_path / "s", docs, groups={"run-1": [{"fetch_id": "f1", "state": "DONE_NOT_CORE"}]})
    R.freeze_release(store, spec, from_state="s1", release_id="r1", without_layers=["meta"],
                     decision={"id": "TEST-1", "by": "test", "at": "2026-12-15"})
    spec = S.load(json.loads((store.release_dir("r1") / "CORPUS_SPEC.json").read_text(encoding="utf-8")))
    source = R.manifest(store, "r1")

    def build_package(name):
        archive.package(store, spec, "r1", tmp_path / name, cleared=None, external=False, contract_dir=CONTRACT_DIR,
                        include_corpus_scoped=True)
        return R.manifest(Store(tmp_path / name / "data"), "r1")

    man = build_package("pkg")
    assert man["package_derivation"]["kind"] in ("PACKAGED", "MINIMISED")
    assert R.release_fields_differing(man, source) == []
    assert {k for k in source if man[k] != source[k]} <= {"binding", "registry_head"}
    assert man["frozen_utc"] == source["frozen_utc"] and man["statistics"] == source["statistics"]
    assert man["readings"] == source["readings"] and man["layers"] == source["layers"]
    checked = archive.verify_package(tmp_path / "pkg")
    assert checked["ok"], checked
    # a package written as before (the manifest of the packaging run) is refused, field by field
    monkeypatch.setattr(R, "_packaged_manifest", lambda own, release: dict(own))
    old = build_package("old")
    assert old["frozen_utc"] != source["frozen_utc"]
    refused = archive.verify_package(tmp_path / "old")
    assert not refused["ok"]
    assert any("does not carry the release's frozen_utc" in p for p in refused["problems"]), refused["problems"]
    monkeypatch.undo()
    # content that is not the release's is refused at packaging, never overwritten with the release's values
    with pytest.raises(R.FreezeRefused, match="membership_sha256"):
        R._packaged_manifest(man, {**source, "membership_sha256": "0" * 64})


# --- incremental freeze validation (carried entries) ------------------------------------------------------------------------------

def carried_of(store, state):
    """What a work index records for a frozen state: each entry's part, location and catalogue values."""
    _d, _c, binding, _g = R.binding_of(store, state)
    cats, out = {}, {}
    for k, pid in binding.items():
        seg, _start, rows = store.current_location(pid)
        if seg not in cats:
            cats[seg] = {p["part_id"]: p for p in store.catalogue_parts(seg)}
        b = cats[seg][pid]["binds"]
        out[k] = (pid, seg, str(b["layer_version"]), b["status"], rows)
    return out


def pins_of(store, spec, state):
    return {"validator": R.FREEZE_VALIDATOR, "spec_sha256": spec.sha256(), "types_sha256": R.manifest(store, state)["types_sha256"]}


def same_freeze(store, a, b):
    """Two freezes of one binding write the same binding files and the same manifest but for name, time and registry head."""
    ma, mb = R.manifest(store, a), R.manifest(store, b)
    strip = lambda m: {k: v for k, v in m.items() if k not in ("release_id", "frozen_utc", "seconds", "registry_head")}  # noqa: E731
    return ma["binding"] == mb["binding"] and strip(ma) == strip(mb)


def _two_states(tmp_path, *, staging=False):
    docs = [doc(1), doc(2, words=("a", "b", "c")), doc(3, country="mx")]
    store, spec, *_ = build(tmp_path / "s", docs, staging=staging, groups={"run-1": [{"fetch_id": "f1", "state": "DONE"}]})
    later = Intake(store, spec, intake_id="in-s2", staging=staging)
    later.add_document(*doc(4))
    later.close()
    documents, cluster_of, binding, groups = R.binding_of(store, "s1")
    binding.update(later.binding)
    return store, spec, docs, dict(documents=documents + later.order, cluster_of={**cluster_of, **later.cluster_of},
                                   binding=binding, groups=groups, previous="s1")


def test_incremental_freeze_carries_unchanged_keys_and_equals_the_reference(tmp_path):
    store, spec, docs, args = _two_states(tmp_path)
    carried = carried_of(store, "s1")
    inc = R.freeze(store, spec, state_id="s2", kind="working_state", **args, carried=carried, carried_pins=pins_of(store, spec, "s1"))
    ref = R.freeze(store, spec, state_id="s2-ref", kind="working_state", **args)
    assert inc["freeze_validation"] == {"validator": R.FREEZE_VALIDATOR, "mode": "incremental",
                                        "entries_carried": len(carried), "entries_validated": 5}       # doc 4's five parts
    assert ref["freeze_validation"]["mode"] == "full" and ref["freeze_validation"]["entries_validated"] == len(args["binding"])
    assert "freeze_validation" not in R.manifest(store, "s2")
    assert same_freeze(store, "s2", "s2-ref")
    assert read_tokens(store, "s2") == read_tokens(store, "s2-ref")


def test_the_binding_files_do_not_depend_on_the_bindings_order(tmp_path):
    store, spec, docs, args = _two_states(tmp_path, staging=True)
    gone = docs[1][0]                                                      # leaving one member out: PARTIAL segments
    args["documents"] = [d for d in args["documents"] if d != gone]
    args["binding"] = {k: v for k, v in args["binding"].items() if k[2] != gone}
    R.freeze(store, spec, state_id="s2", kind="working_state", **args)
    R.freeze(store, spec, state_id="s2-rev", kind="working_state", **{**args, "binding": dict(reversed(list(args["binding"].items())))})
    assert R.manifest(store, "s2")["statistics"]["segments_partial"] > 0
    assert same_freeze(store, "s2", "s2-rev")


@pytest.mark.parametrize("bad", ["spec_sha256", "validator", "types_sha256", "missing"])
def test_a_carry_under_other_pins_falls_back_to_full_validation(tmp_path, bad):
    store, spec, _docs, args = _two_states(tmp_path)
    pins = pins_of(store, spec, "s1")
    pins = {} if bad == "missing" else {**pins, bad: "0" * 64}
    out = R.freeze(store, spec, state_id="s2", kind="working_state", **args, carried=carried_of(store, "s1"), carried_pins=pins)
    v = out["freeze_validation"]
    assert v["mode"] == "full" and v["entries_carried"] == 0 and "predecessor validated under another" in v["fallback"]
    R.freeze(store, spec, state_id="s2-ref", kind="working_state", **args)
    assert same_freeze(store, "s2", "s2-ref")


def test_a_changed_relocated_or_shrunk_key_is_validated_whole(tmp_path):
    store, spec, docs, args = _two_states(tmp_path)
    carried = carried_of(store, "s1")
    d1, d2, d3 = (d[0] for d in docs)
    k = ("tokens", "pos", d1)
    carried[k] = ("another-part", *carried[k][1:])                        # the key binds another part now
    k = ("documents", "doc", d2)
    carried[k] = (carried[k][0], "another-segment", *carried[k][2:])      # the part was relocated
    args["binding"].pop(("documents", "meta", d3))                         # the key lost an entry
    out = R.freeze(store, spec, state_id="s2", kind="working_state", **args, carried=carried, carried_pins=pins_of(store, spec, "s1"))
    # validated: doc 4 (5), doc 1 (5), doc 2 (5), doc 3 without meta (4); carried: the group
    assert out["freeze_validation"]["entries_validated"] == 19 and out["freeze_validation"]["entries_carried"] == 1
    R.freeze(store, spec, state_id="s2-ref", kind="working_state", **args)
    assert same_freeze(store, "s2", "s2-ref")


def test_a_carried_key_that_lost_a_dependency_is_refused_like_the_reference(tmp_path):
    store, spec, docs, args = _two_states(tmp_path)
    args["binding"].pop(("documents", "quality", docs[0][0]))              # pos is computed on quality (rule 3)
    for state, extra in (("s2", {"carried": carried_of(store, "s1"), "carried_pins": pins_of(store, spec, "s1")}), ("s2-ref", {})):
        with pytest.raises(R.FreezeRefused, match="computed on another quality"):
            R.freeze(store, spec, state_id=state, kind="working_state", **args, **extra)


def test_a_withdrawn_document_in_the_carried_set_is_refused(tmp_path):
    from coprepan.csd import withdrawal

    store, spec, docs, args = _two_states(tmp_path)
    carried, pins = carried_of(store, "s1"), pins_of(store, spec, "s1")
    withdrawal.withdraw(store, [docs[2][0]], decision="W-T", basis="test basis", actor="test")
    with pytest.raises(R.FreezeRefused, match="withdrawn"):
        R.freeze(Store(store.root), spec, state_id="s2", kind="working_state", **args, carried=carried, carried_pins=pins)


def test_rule_6_runs_on_carried_entries(tmp_path):
    store, spec, _docs, args = _two_states(tmp_path)
    decision = {"release_decision": {"id": "T-1", "by": "test", "at": "2026-12-15"}}
    with pytest.raises(R.FreezeRefused, match="PROVISIONAL layer in a release"):          # meta is PROVISIONAL, carried
        R.freeze(store, spec, state_id="r2", kind="release", **args, readings=decision, carried=carried_of(store, "s1"),
                 carried_pins=pins_of(store, spec, "s1"))


def test_a_compaction_relocates_and_the_moved_keys_are_validated(tmp_path):
    store, spec, docs, args = _two_states(tmp_path, staging=True)
    carried, pins = carried_of(store, "s1"), pins_of(store, spec, "s1")
    compaction.compact(store, "tokens", "text")
    store = Store(store.root)                                              # the new locations
    out = R.freeze(store, spec, state_id="s2", kind="working_state", **args, carried=carried, carried_pins=pins)
    moved = {k for k, v in carried.items() if store.current_location(v[0])[0] != v[1]}
    assert moved and all(k[0] == "tokens" and k[1] == "text" for k in moved)
    # every document whose text part moved is validated whole (5 parts each), doc 4 as new
    keys = {k[2] for k in moved} | {doc(4)[0]}
    assert out["freeze_validation"]["entries_validated"] == 5 * len(keys)
    R.freeze(store, spec, state_id="s2-ref", kind="working_state", **args)
    assert same_freeze(store, "s2", "s2-ref")


def _child_env():
    import coprepan

    src = str(Path(coprepan.__file__).resolve().parents[1])
    return {**os.environ, "PYTHONPATH": src + os.pathsep + os.environ.get("PYTHONPATH", "")}


def test_a_reader_never_passes_an_unknown_contract_revision_in_any_path(tmp_path, monkeypatch):
    """Text 4.0, section 7 and vectors ``unknown-contract-revision`` / ``known-contract-revision-4``: revision 4 is known, so a
    state that records it is read; revision 5 is not, and the check, the verification and the view all refuse it -- no path
    passes what another refuses."""
    store, spec, *_ = build(tmp_path / "s", [doc(1)])
    documents, cluster_of, binding, groups = R.binding_of(store, "s1")
    for revision, known in ((4, True), (5, False)):
        monkeypatch.setattr(R, "CONTRACT_REVISION", revision)
        R.freeze(store, spec, state_id=f"s{revision}", kind="working_state", documents=documents, cluster_of=cluster_of,
                 binding=binding)
        monkeypatch.undo()
        unknown = [p for p in R.check_release(store, f"s{revision}") if "unknown to this reader" in p]
        assert bool(unknown) != known
        out = verify.verify_state(store, f"s{revision}")
        assert (out["outcome"] == "PASS") == known and out["ok"] == known
        if known:
            views.connect(store.root, f"s{revision}", allow_working_state=True, verification="unverified")
        else:
            with pytest.raises(StoreError):
                views.connect(store.root, f"s{revision}", allow_working_state=True, verification="unverified")
            seal_problems = verify.check_seal(store, f"s{revision}")
            assert seal_problems                                   # the qualification path refuses it too: no seal was written


REV4_BUNDLE = json.loads((CONTRACT_DIR / "conformance" / "VECTORS_REV4.json").read_text(encoding="utf-8"))
SPEC_REFS = [{"table": "relations", "layer": "reuse", "column": "target_document_id", "rule": "recompute"}]


def test_rev4_vector_bundle_carries_our_drafted_cases_verbatim():
    """The bundle's reference and groups cases are the ones CO.PRE.PAN drafted (docs/crosscorpus), not edited on the way."""
    docs = Path(__file__).resolve().parents[1] / "docs" / "crosscorpus"
    ours = json.loads((docs / "csd_rev4_reference_vectors.json").read_text(encoding="utf-8"))["cases"]
    mine = json.loads((docs / "csd_rev4_groups_vectors.json").read_text(encoding="utf-8"))
    assert REV4_BUNDLE["reference_cases"] == ours
    assert REV4_BUNDLE["groups_cases"] == mine["groups_cases"]
    assert REV4_BUNDLE["binding_order_cases"] == mine["binding_order_cases"]


@pytest.mark.parametrize("case", REV4_BUNDLE["relation_target_cases"], ids=lambda c: c["id"])
def test_rev4_relation_target_cases(case):
    from coprepan.csd import relations

    rows = [(r["document_id"], r["target_document_id"]) for r in case["release_scope_rows"]]
    found = relations.relation_target_problems(rows, case["members"], case.get("withdrawn", ()))
    if case["expect"] == "refuse":
        assert found and all(case["finding"] in f for f in found)
    else:                                                    # a withdrawn target is no R4.4 finding (it is R4.5's)
        assert found == []


@pytest.mark.parametrize("case", REV4_BUNDLE["epoch_cases"], ids=lambda c: c["id"])
def test_rev4_epoch_cases(case):
    from coprepan.csd.identity import epoch_names

    names, problems = epoch_names(case["files"])
    assert bool(problems) == (case["expect"] == "refuse")
    if case["expect"] == "accept":
        assert names == ["epoch-0000.jsonl", "epoch-1.jsonl"]            # in epoch order of the parsed k, not by name


def test_a_store_refuses_a_missing_or_duplicate_sealed_epoch_and_the_legacy_location(tmp_path):
    store, *_ = build(tmp_path / "s", [doc(1)])
    reg = store.root / "provenance" / "registry"
    reg.mkdir(parents=True, exist_ok=True)
    (reg / "epoch-0002.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(StoreError):
        Store(store.root).registry_epochs()
    (reg / "epoch-0002.jsonl").unlink()
    legacy = store.root / "registry"
    legacy.mkdir(exist_ok=True)
    (legacy / "epoch-0000.jsonl").write_text("", encoding="utf-8")
    assert any("registry" in p for p in Store(store.root).check_registry())


def test_declared_references_are_frozen_in_the_spec_and_the_reader_applies_them(tmp_path, monkeypatch):
    """R4.5(a)-(c): a spec that declares ``references`` records revision 4; the reader takes the declaration from the state, so
    it refuses a withdrawn reference without the caller naming one, and an undeclared state is never claimed to pass."""
    from coprepan.csd import relations, withdrawal as W

    a, b = doc(1), doc(2, target="x:doc:0001:v:aaa")
    store, spec, *_ = build(tmp_path / "plain", [a, b])
    assert R.manifest(store, "s1")["contract_revision"] == 3                                 # nothing declared: revision 3
    assert relations.reader_references(store, "s1")["status"] == "UNDECLARED"
    assert verify.verify_state(store, "s1")["references"]["status"] == "UNDECLARED"           # reports it, never a pass
    monkeypatch.setitem(SPEC, "references", SPEC_REFS)
    store, spec, *_ = build(tmp_path / "declared", [a, b])
    assert R.manifest(store, "s1")["contract_revision"] == 4 and R.check_release(store, "s1") == []
    assert verify.verify_state(store, "s1")["references"]["declared"] == 1
    W.withdraw(store, [a[0]], decision="test-decision", basis="test basis", actor="test")
    intake = Intake(store, spec, intake_id="in-s2")
    intake.add_document(*b)
    intake.close()
    R.freeze(store, spec, state_id="s2", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of,
             binding=intake.binding, previous="s1")
    out = verify.verify_state(store, "s2")                                                    # no references= argument
    assert out["outcome"] == "WITHDRAWN_REFERENCES" and out["references"]["findings"] == 1
    with pytest.raises(StoreError, match="WITHDRAWN_REFERENCES"):
        views.connect(store.root, "s2", allow_working_state=True, verification="unverified")
    reduced = relations.reader_references(store, "s2", reduced_reading=True)
    assert reduced["status"] == relations.REDUCED and len(reduced["findings"]) == 1
    with pytest.raises(StoreError):                                                           # and never packaged
        archive.package(store, spec, "s2", tmp_path / "pkg", cleared=None, external=False, contract_dir=CONTRACT_DIR)
    # a state that declares references but records revision 3 is refused
    man_path = store.release_dir("s1") / "CSD_RELEASE.json"
    os.chmod(man_path, 0o644)
    man = json.loads(man_path.read_text(encoding="utf-8"))
    man["contract_revision"] = 3
    man_path.write_text(json.dumps(man), encoding="utf-8")
    assert R.check_release(store, "s1")


def test_the_press_spec_declares_its_references_from_the_first_state():
    """Text 4.0 (CPD-0062), contract section 11 and 15.4(a): CO.PRE.PAN's clean baseline starts with ``references`` in the spec."""
    from coprepan.csd import press

    raw = press.spec_json()
    assert raw["references"] == press.REFERENCES                          # the key, in declaration order
    spec = press.load_spec()                                              # S.load checks that every table, layer and column exists
    assert [(r["table"], r["layer"], r["column"], r["path"], r["rule"]) for r in spec.references] == [
        ("relations", "reuse", "target_document_id", [], "recompute"),
        ("exclusions", "exclusion", "document_version_id", [], "null"),
        ("exclusions", "exclusion", "detail", ["newer"], "null")]


@pytest.mark.parametrize("bad", [{"rule": "filter"}, {"column": "no_such_column"}, {"table": "no_such_table"}, {"layer": "doc"}])
def test_an_invalid_references_declaration_is_refused(bad):
    with pytest.raises(Exception):
        S.load({**SPEC, "references": [{**SPEC_REFS[0], **bad}]})


def test_the_cycle_records_retries_blocks_and_recovers(tmp_path):
    from coprepan.csd import cycle

    store, spec, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    documents, cluster_of, binding, groups = R.binding_of(store, "s1")
    status_dir = tmp_path / "status"
    calls = {"fail": False}

    def increment(state_id):
        if calls["fail"]:
            raise RuntimeError("injected intake failure: the ledger prefix changed")      # an INTEGRITY failure (an unknown one is retried)
        s = Store(store.root)
        with s.writer(f"press increment {state_id}"):
            out = R.freeze(s, spec, state_id=state_id, kind="working_state", documents=documents, cluster_of=cluster_of,
                           binding=binding)
        return {"documents": len(documents), "manifest_sha256": out["manifest_sha256"]}

    kw = dict(store_root=store.root, index_path=tmp_path / "none.sqlite", status_dir=status_dir, increment=increment)
    ok = cycle.run_cycle(**kw, state_prefix="a")
    assert ok["outcome"] == "OK" and ok["steps"]["verify"]["ok"] and ok["steps"]["lock"] == {"status": "FREE"}
    assert views.connect(store.root, ok["state"], allow_working_state=True)            # sealed: a gated reader opens it
    calls["fail"] = True
    assert cycle.run_cycle(**kw, state_prefix="b")["outcome"] == "FAILED"
    assert cycle.run_cycle(**kw, state_prefix="c")["outcome"] == "FAILED"
    third = cycle.run_cycle(**kw, state_prefix="d")
    assert third["outcome"] == "BLOCKED_FAILURES" and "3 failures in a row" in third["blocker"] and third["blocked_cause"] == "INTEGRITY"
    calls["fail"] = False
    assert cycle.run_cycle(**kw, state_prefix="e")["outcome"] == "BLOCKED_FAILURES"        # stays blocked until a person resets
    cycle.reset(status_dir, by="test operator", reason="cause fixed")
    with Store(store.root).writer("a live writer"):                                        # a live writer: the cycle waits
        assert cycle.run_cycle(**kw, state_prefix="f")["outcome"] == "BLOCKED_LOCK"
    assert cycle.run_cycle(**kw, state_prefix="g")["outcome"] == "OK"
    log = (status_dir / cycle.LOG).read_text(encoding="utf-8").splitlines()
    assert len(log) == 8 and cycle.read_status(status_dir)["consecutive_failures"] == 0


def test_lock_judgement_needs_a_provably_dead_owner():
    from coprepan.csd.lock_recovery import judge

    rec = {"holder": "h", "since": "t", "pid": 4242, "host": "here", "process_started": 1000}
    assert judge(rec, host="here", probe=lambda p: ("absent", None))[0]
    assert judge(rec, host="here", probe=lambda p: ("running", 2000))[0]              # the pid was reused
    assert judge(rec, host="here", probe=lambda p: ("exited", 1000))[0]
    assert not judge(rec, host="here", probe=lambda p: ("running", 1000))[0]          # the owner runs
    assert not judge(rec, host="here", probe=lambda p: ("unknown", None))[0]          # cannot be inspected: alive
    assert not judge(rec, host="elsewhere", probe=lambda p: ("absent", None))[0]      # another host
    old = {"holder": "h", "since": "t", "pid": 4242}                                    # before host and start time were recorded
    assert "pid reuse" in judge(old, host="here", probe=lambda p: ("absent", None))[1]
    assert not judge(None, host="here")[0] and not judge({"pid": "x"}, host="here")[0]


def test_a_killed_writer_lock_is_recovered_and_kept_as_evidence(tmp_path):
    import subprocess
    import sys
    from coprepan.csd import lock_recovery as L

    store = Store(tmp_path / "s", create=True)
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        state, started = L.process_state(child.pid)
        assert state == "running" and started is not None
        lock = store.root / L.LOCK
        lock.write_text(json.dumps({"holder": "press increment t", "since": "t", "pid": child.pid, "host": L.this_host(),
                                    "process_started": started}), encoding="utf-8")
        blocked = L.recover(store.root)
        assert blocked["status"] == "BLOCKED" and "is running" in blocked["why"] and lock.exists()
        with pytest.raises(StoreError, match="another writer"):                          # a competing writer is refused
            with store.writer("competitor"):
                pass
    finally:
        child.kill()
        child.wait()
    out = L.recover(store.root)
    assert out["status"] == "RECOVERED" and not lock.exists()
    assert (store.root / out["evidence"]).is_file()                                       # the old lock, kept
    log = [json.loads(x) for x in (store.root / L.LOG).read_text(encoding="utf-8").splitlines()]
    assert log[-1]["event"] == "STALE_WRITER_LOCK_RECOVERED" and log[-1]["lock"]["pid"] == child.pid
    assert L.recover(store.root) == {"status": "FREE"}                                    # idempotent
    with store.writer("after recovery"):
        assert json.loads(lock.read_text(encoding="utf-8"))["process_started"] is not None


def test_a_hard_exit_inside_the_writer_leaves_a_recoverable_lock(tmp_path):
    import subprocess
    import sys
    from coprepan.csd import lock_recovery as L

    root = tmp_path / "s"
    Store(root, create=True)
    code = ("import os, sys; from coprepan.csd.store import Store; s = Store(sys.argv[1]);\n"
            "with s.writer('press increment hard'):\n    os._exit(75)\n")
    assert subprocess.run([sys.executable, "-c", code, str(root)], env=_child_env()).returncode == 75
    rec = json.loads((root / L.LOCK).read_text(encoding="utf-8"))
    assert rec["host"] == L.this_host() and rec["process_started"] is not None
    assert L.recover(root)["status"] == "RECOVERED"


def test_lock_recovery_refuses_unclear_cases(tmp_path):
    import sqlite3
    from coprepan.csd import lock_recovery as L

    root = tmp_path / "s"
    Store(root, create=True)
    lock = root / L.LOCK
    me = {"holder": "x", "since": "t", **L.own_lock_fields()}
    lock.write_text(json.dumps({**me, "process_started": me["process_started"] - 1}), encoding="utf-8")    # pid reused
    (root / L.SECTION).write_text("{}", encoding="utf-8")
    assert "another recovery" in L.recover(root)["why"] and lock.exists()                 # a recovery in progress
    (root / L.SECTION).unlink()
    index = tmp_path / "index.sqlite"
    db = sqlite3.connect(str(index))
    db.execute("CREATE TABLE journal (intake_no INTEGER PRIMARY KEY, state_id TEXT, status TEXT, cursor_from INTEGER)")
    db.executemany("INSERT INTO journal(state_id, status, cursor_from) VALUES (?, 'BEGUN', 0)", [("a",), ("b",)])
    db.commit()
    db.close()
    out = L.recover(root, index_path=index)
    assert out["status"] == "BLOCKED" and "journal" in out["why"] and lock.exists()
    bad = tmp_path / "bad.sqlite"
    bad.write_bytes(b"not a database" * 100)
    assert L.recover(root, index_path=bad)["status"] == "BLOCKED"
    lock.write_text("{not json", encoding="utf-8")
    assert L.recover(root)["status"] == "BLOCKED"
    lock.write_text(json.dumps({**me, "process_started": me["process_started"] - 1}), encoding="utf-8")
    assert L.recover(root, index_path=tmp_path / "none.sqlite")["status"] == "RECOVERED"
    with Store(root).writer("live"):                                                       # this process holds it: alive
        assert L.recover(root)["status"] == "BLOCKED"


def test_proven_carry_needs_the_record_and_the_stored_binding(tmp_path):
    from coprepan.csd.press_incremental import proven_carry
    from coprepan.csd.work_index import WorkIndex

    prev = {("documents", "doc", "d1"): ("p1", "seg-a", 0, 1, "doc/1", "PRODUCTION"),
            ("decisions", "ledger", "run-1"): ("p2", "seg-b", 0, 3, "scientific-processing/3", "PRODUCTION")}
    head = {"state": "s1", "manifest_sha256": "m" * 64}
    record = {**head, "validator": R.FREEZE_VALIDATOR, "spec_sha256": "s", "types_sha256": "t",
              "binding_sha256": WorkIndex.binding_digest(prev)}
    carried, why = proven_carry(record, head, prev)
    assert why is None and carried[("documents", "doc", "d1")] == ("p1", "seg-a", "doc/1", "PRODUCTION", 1)
    assert proven_carry(record, head, prev, reference_freeze=True) == (None, "reference freeze requested")
    assert proven_carry(None, head, prev)[1] == "no validation record for the head"
    assert proven_carry(record, None, prev)[1] == "no previous state"
    assert proven_carry({**record, "manifest_sha256": "x" * 64}, head, prev)[1] == "the validation record names another state"
    assert proven_carry(record, {**head, "state": "s0"}, prev)[1] == "the validation record names another state"
    tampered = {**prev, ("documents", "doc", "d1"): ("p1", "seg-a", 0, 1, "doc/1", "PROVISIONAL")}
    assert proven_carry(record, head, tampered)[0] is None                 # a changed bind row
    bare = {k: v[:4] + (None, None) for k, v in prev.items()}
    assert proven_carry({**record, "binding_sha256": WorkIndex.binding_digest(bare)}, head, bare)[0] is None   # values missing
    assert proven_carry({**record, "binding_sha256": "0" * 64}, head, prev)[0] is None                       # a changed record


def test_a_scanner_that_holds_a_new_segment_for_a_moment_ends_nothing(tmp_path, monkeypatch):
    """2026-12-28: WinError 32 on the move of a file written a moment ago ended a whole intake; the move is repeated for a bounded time."""
    import os

    real, held = os.replace, set()

    def replace(src, dst, *a, **k):
        if "objects" in Path(dst).parts and str(dst) not in held:
            held.add(str(dst))
            raise PermissionError(13, "in use", str(src), 32) if os.name == "nt" else PermissionError(13, "in use")
        return real(src, dst, *a, **k)

    monkeypatch.setattr(os, "replace", replace)
    docs = [doc(1), doc(2)]
    store, *_ = build(tmp_path / "s", docs)
    assert held and read_tokens(store, "s1") == expected_tokens(docs)
