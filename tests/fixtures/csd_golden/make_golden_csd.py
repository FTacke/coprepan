"""Golden CSD stores: one small store per writer, written by that writer's own code, plus the rows every reader must return.

    python make_golden_csd.py corapan  <out>     # PYTHONPATH = <CO.RA.PAN checkout>/src
    python make_golden_csd.py coprepan <out>     # PYTHONPATH = <CO.PRE.PAN checkout>/src

Writes ``<out>/<writer>/store``, ``<out>/<writer>/package`` (a minimised BagIt package of release r1) and
``<out>/<writer>/expected.json``; for CO.PRE.PAN also ``<out>/coprepan/rotated`` (what changes in the store when a document is
withdrawn, the registry epoch is sealed and a third release is frozen). All content is synthetic.

The stores hold: a column that stays null, columns null at first whose first values arrive in the second state, two versions of one
document, a removed document, two releases, a compaction with retirement and a package. The expected rows come from the source rows
below, never from a reader. Copy state (COPY_ID, EVIDENCE.jsonl, seals, the holding stamp, caches) is not kept: it is bound to
one physical copy and names local paths.
"""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

SPEC = {
    "corpus": "synthetic", "name": "golden-mini/1",
    "tables": [
        {"name": "documents", "kind": "release_wide", "base": "doc", "doc_column": "document_id",
         "layers": {"doc": ["country", "month", "nlp_id", "title", "never", "score", "n", "ok", "tags", "meta"], "quality": ["core"]}},
        {"name": "tokens", "kind": "per_document", "base": "text", "doc_column": "document_id", "anchor": ["token_id"],
         "layers": {"text": ["token_id", "form", "start_ms", "case_form"], "pos": ["upos", "feats", "lemmas"]}},
        {"name": "turns", "kind": "per_document", "base": "turn", "doc_column": "document_id",
         "layers": {"turn": ["speaker", "weight"], "corev": ["core_words", "core_note"]}},
    ],
    "layers": {
        "doc": {"version": {"constant": "doc/1"}, "status": "PRODUCTION"},
        "quality": {"version": {"constant": "q/1"}, "status": "ACCEPTED_WITH_LIMITATION"},
        "text": {"version": {"constant": "nlp/1"}, "status": "PRODUCTION", "pins": ["nlp_id"]},
        "pos": {"version": {"constant": "ud/1"}, "status": "PRODUCTION", "pins": ["nlp_id"], "inputs": ["text"]},
        "turn": {"version": {"constant": "turn/1"}, "status": "PRODUCTION"},
        "corev": {"version": {"constant": "core/3"}, "status": "PRODUCTION", "on_document_layers": ["quality"]},
    },
    "documents_table": "documents", "cluster": ["country", "month"], "cluster_null": "unknown",
}
TYPES = {"documents": {"country": "str", "month": "str", "nlp_id": "str", "title": None, "never": None, "score": "float",
                       "n": "int", "ok": "bool", "tags": "list_str", "meta": "json", "core": "str"},
         "tokens": {"token_id": "str", "form": "str", "start_ms": "int", "case_form": None, "upos": "str", "feats": "json",
                    "lemmas": "list_str"},
         "turns": {"speaker": "str", "weight": "float", "core_words": "int", "core_note": None}}
# the logical types a reader decodes the columns with (a column registered null is read as json, contract section 4 point 6)
TABLES = ("documents", "tokens", "turns")
CONTRACT_STUB = {"CONTRACT.md": "Stand-in for the contract text in a golden package.\n", "conformance/VECTORS.json": "{}\n"}


def document(i, *, version=1, country="ar", month="2026-12", title=None, case=None, note=None):
    d = f"d{i}-ñ" if i == 2 else f"d{i}"
    docs = {"document_id": d, "country": country, "month": month, "nlp_id": f"nlp-{i}-{version}", "title": title, "never": None,
            "score": [0.1, 1e-07, 1e21, -0.5][i % 4], "n": [2 ** 40, -7, 0, 2 ** 53 - 1][i % 4], "ok": bool(i % 2),
            "tags": [["a", "ü"], [], None, ["x"]][i % 4], "meta": {"MID": 65, "LOW": {"k": [1, 2.5, None]}, "q": "'\"\\/\n"},
            "core": "ACCEPT"}
    toks = [{"document_id": d, "token_id": f"{d}:T:{j}", "form": w, "start_ms": 100 * j + version,
             "case_form": case if j == 1 else None, "upos": "NOUN" if j % 2 else None, "feats": {"b": j, "a": "ñ"} if j else None,
             "lemmas": [w.lower(), ""] if j != 1 else None}
            for j, w in enumerate(["Señal", "de", "«radio»\t", "", "v%d" % version][: 3 + i % 3])]
    turns = [{"document_id": d, "speaker": f"S{j}", "weight": j / 4, "core_words": j if j else None,
              "core_note": note if j == 1 else None} for j in range(1 + i)]
    return d, {"documents": [docs], "tokens": toks, "turns": turns}


S1 = [document(1), document(2, country="mx", month=None), document(3)]
# s2: document 2 in a second version, document 3 removed, document 4 new with the first values of the columns registered as null
S2_CHANGED = [document(2, version=2, country="mx", month=None), document(4, title='He said "sí"', case="Yo", note=5)]
STATE_ROWS = {"s1": S1, "s2": [S1[0], *S2_CHANGED], "r1": S2_CHANGED, "r2": S2_CHANGED}
DECISION = {"id": "TEST-1", "by": "test", "at": "2026-12-24"}


def state_rows(order, rows) -> dict:
    return {"documents_in_order": order, "tables": {t: [r for d in order for r in rows[d][t]] for t in TABLES}}


def expected(store_root: Path) -> dict:
    """Per state: the document order of the state's DOCUMENTS binding file and the source rows of its members."""
    import pyarrow.parquet as pq

    out = {}
    for state, members in STATE_ROWS.items():
        docs = pq.read_table(store_root / "releases" / state / "DOCUMENTS.parquet").to_pylist()
        order = [r["document_id"] for r in sorted(docs, key=lambda r: r["doc_order"])]
        rows = dict(members)
        assert sorted(order) == sorted(rows), (state, order, sorted(rows))
        out[state] = state_rows(order, rows)
    return out


def clean(store: Path) -> None:
    """Drop copy state, the holding stamp, caches and writer leftovers: none of it is read, and some of it names local paths."""
    for name in ("COPY_ID", "COPY_ID.binding.json", "EVIDENCE.jsonl", "HOLDING.json", "INTAKES.jsonl", "SOURCE_MEMO.jsonl",
                 ".writer.lock", ".writer.lock.released"):
        p = store / name
        if p.exists():
            p.chmod(0o666)
            p.unlink()
    for name in ("cache", "seals", "tmp", ".tmp"):
        if (store / name).is_dir():
            rmtree(store / name)
    for p in store.rglob("*"):
        if p.is_file():
            p.chmod(0o666)


def rmtree(p: Path) -> None:
    for f in p.rglob("*"):
        if f.is_file():
            f.chmod(0o666)
    shutil.rmtree(p)


def stub_contract(work: Path) -> Path:
    for name, text in CONTRACT_STUB.items():
        p = work / "contract" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    return work / "contract"


def write_corapan(out: Path, work: Path) -> None:
    """CO.RA.PAN's writer as production runs it: a first value under a null registration is stored as JSON text."""
    from corapan_playground.scientific_dataset import archive as AR, compaction as CP, continuous as CN, ingest as IN
    from corapan_playground.scientific_dataset.store import Store

    def put(path, rows, root):
        path.parent.mkdir(parents=True, exist_ok=True)
        data = b"".join((json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode() for r in rows)
        path.write_bytes(data)
        return {"file": path.relative_to(root).as_posix(), "rows": len(rows), "content_sha256": hashlib.sha256(data).hexdigest()}

    def source(root, rid, docs, previous=None, removed=()):
        tables = {"documents": put(root / "documents.jsonl", [t["documents"][0] for _d, t in docs], root)}
        for tab in ("tokens", "turns"):
            tables[tab] = {"files": {d: put(root / tab / f"{i}.jsonl", t[tab], root) for i, (d, t) in enumerate(docs)}}
        man = {"format": "csd-delta-source/v1" if previous else "csd-directory-source/v1", "release_id": rid, "tables": tables,
               "provenance": {}}
        if previous:
            man.update(previous_release=previous, removed=list(removed))
        (root / "SOURCE_MANIFEST.json").write_text(json.dumps(man), encoding="utf-8")
        (root / "CORPUS_SPEC.json").write_text(json.dumps(SPEC), encoding="utf-8")
        return (IN.DeltaSource if previous else IN.DirectorySource).open(root)

    st = out / "store"
    store = Store(st, create=True)
    kw = dict(workers=1, policy=IN.SegmentPolicy(cluster_split=False), freeze_kind="working_state", register_first_values=False)
    IN.Intake(store, source(work / "src1", "s1", S1), **kw).run()
    IN.Intake(Store(st), source(work / "src2", "s2", S2_CHANGED, previous="s1", removed=["d3"]), **kw).run()
    CN.freeze_release(st, release_id="r1", from_state="s2", members=["d4", "d2-ñ"], decision=DECISION, workers=1)
    AR.build_package(st, "r1", out / "package", minimise=True, contract_dir=stub_contract(work))
    store = Store(st)
    segs = [s["segment"] for s in sorted(store.segments().values(), key=lambda s: s["seq"]) if (s["table"], s["layer"]) == ("tokens", "text")]
    CP.compact(store, "tokens", "text", segs)
    store.retire(segs, decision="TEST-RETIRE")
    CN.freeze_release(st, release_id="r2", from_state="s2", members=["d4", "d2-ñ"], decision={**DECISION, "id": "TEST-2"}, workers=1)


def write_coprepan(out: Path, work: Path) -> None:
    """CO.PRE.PAN's writer: the columns registered as null are typed json before their first value."""
    from coprepan.csd import archive as AR, compaction as CP, release as R, spec as S, withdrawal as W
    from coprepan.csd.intake import Intake
    from coprepan.csd.store import Store

    spec = S.load(SPEC)

    def layers(tables):
        return {t.name: t.split([{k: v for k, v in r.items() if k != "document_id"} for r in tables[t.name]]) for t in spec.tables}

    st = out / "store"
    store = Store(st, create=True)
    store.register_types(TYPES, source="test")
    i1 = Intake(store, spec, intake_id="in-s1", staging=True)
    for d, t in S1:
        i1.add_document(d, layers(t))
    i1.close()
    R.freeze(store, spec, state_id="s1", kind="working_state", documents=i1.order, cluster_of=i1.cluster_of, binding=i1.binding)
    store.refresh()
    store.register_types({"documents": {"title": "json"}, "tokens": {"case_form": "json"}, "turns": {"core_note": "json"}}, source="late")
    i2 = Intake(store, spec, intake_id="in-s2", staging=True)
    for d, t in S2_CHANGED:
        i2.add_document(d, layers(t))
    i2.close()
    _docs, clusters, binding, _groups = R.binding_of(store, "s1")
    keep = {k: p for k, p in binding.items() if k[2] == "d1"}
    R.freeze(store, spec, state_id="s2", kind="working_state", documents=["d1", "d2-ñ", "d4"], cluster_of={**clusters, **i2.cluster_of},
             binding={**keep, **i2.binding}, previous="s1")
    R.freeze_release(store, spec, from_state="s2", release_id="r1", decision=DECISION, members=["d2-ñ", "d4"])
    AR.package(store, spec, "r1", out / "package", cleared=None, external=False, contract_dir=stub_contract(work))
    compacted = CP.compact(store, "tokens", "text")
    store.refresh()
    store.retire(compacted["retirement_candidates"], decision="TEST-RETIRE", actor="test")
    store.refresh()
    R.freeze_release(store, spec, from_state="s2", release_id="r2", decision={**DECISION, "id": "TEST-2"}, members=["d2-ñ", "d4"])

    # rotated: a withdrawal recorded in the epoch that is then sealed, and a release frozen in the next one
    turned = work / "rotated"
    shutil.copytree(st, turned)
    store = Store(turned)
    W.withdraw(store, ["d4"], decision="W-1", basis="synthetic test", actor="test")
    store.refresh()
    store.seal_epoch(reason="test")
    store.refresh()
    R.freeze_release(store, spec, from_state="s2", release_id="r3", decision={**DECISION, "id": "TEST-3"}, members=["d1", "d2-ñ"])
    clean(st)
    clean(turned)
    before = {p.relative_to(st).as_posix(): p.read_bytes() for p in st.rglob("*") if p.is_file()}
    after = {p.relative_to(turned).as_posix(): p.read_bytes() for p in turned.rglob("*") if p.is_file()}
    overlay = out / "rotated"
    for name, data in sorted(after.items()):
        if before.get(name) != data:
            (overlay / "files" / name).parent.mkdir(parents=True, exist_ok=True)
            (overlay / "files" / name).write_bytes(data)
    (overlay / "REMOVED.json").write_bytes((json.dumps(sorted(set(before) - set(after)), indent=1) + "\n").encode("utf-8"))


def main(writer: str, out: Path) -> None:
    out = out / writer
    if out.exists():
        rmtree(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent, ignore_cleanup_errors=True) as tmp:
        work = Path(tmp)
        {"corapan": write_corapan, "coprepan": write_coprepan}[writer](out, work)
        clean(out / "store")
        for p in out.rglob("*"):
            if p.is_file():
                p.chmod(0o666)
        result = expected(out / "store")
        if writer == "coprepan":                      # r3 of the rotated store: d1 and d2, frozen after the withdrawal of d4
            result["r3"] = state_rows(["d1", "d2-ñ"], dict([S1[0], S2_CHANGED[0]]))
        (out / "expected.json").write_bytes((json.dumps(result, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8"))
    for p in sorted(out.rglob("*")):
        if p.is_dir() and not any(p.iterdir()):
            p.rmdir()


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]).resolve())
