"""CO.PRE.PAN reads and verifies the golden stores of both CSD writers (``tests/fixtures/csd_golden``), writes only its own
implementation's stores, and never types a column as a number once a segment carries it as text (CPD-0071, addendum).

The fixtures are frozen bytes written by the writers themselves; every test works on a copy under ``tmp_path``. Needs the CSD
pins (pyarrow, duckdb); skipped where they are absent.
"""

import hashlib
import json
import shutil
from pathlib import Path

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("duckdb")

from coprepan.csd import release as R, verify, views  # noqa: E402
from coprepan.csd.store import Store, StoreError  # noqa: E402

GOLD = Path(__file__).parent / "fixtures" / "csd_golden"
WRITERS = ("corapan", "coprepan")
TABLES = ("documents", "tokens", "turns")


def golden(tmp_path: Path, writer: str, part: str = "store") -> Path:
    return Path(shutil.copytree(GOLD / writer / part, tmp_path / f"{writer}-{part}"))


def rotated(tmp_path: Path) -> Path:
    """The CO.PRE.PAN store after a withdrawal (d4) and a sealed registry epoch, with release r3 frozen in the next epoch."""
    root = golden(tmp_path, "coprepan")
    overlay = GOLD / "coprepan" / "rotated"
    for name in json.loads((overlay / "REMOVED.json").read_text(encoding="utf-8")):
        (root / name).unlink()
    shutil.copytree(overlay / "files", root, dirs_exist_ok=True)
    return root


def expected(writer: str) -> dict:
    return json.loads((GOLD / writer / "expected.json").read_text(encoding="utf-8"))


def decoded(con, root: Path, state: str) -> dict:
    """The rows of the consumer views in binding order, ``json`` and null-typed columns decoded (contract section 4 point 6)."""
    types = json.loads((root / "releases" / state / "TYPES.json").read_text(encoding="utf-8"))
    order = [r[0] for r in con.execute("SELECT document_id FROM csd_documents ORDER BY doc_order").fetchall()]
    tables = {}
    for table in TABLES:
        cursor = con.execute(f'SELECT * FROM "{table}" ORDER BY _csd_doc_order, _csd_row_ix')
        names = [d[0] for d in cursor.description]
        rows = views.decode_rows([dict(zip(names, values)) for values in cursor.fetchall()], types.get(table, {}))
        tables[table] = [{"document_id": r["_csd_document_id"], **{c: v for c, v in r.items() if not c.startswith("_csd_")
                                                                   and c != "schema"}} for r in rows]
    return {"documents_in_order": order, "tables": tables}


@pytest.mark.parametrize("writer", WRITERS)
def test_both_writers_stores_verify_and_read_as_expected(tmp_path, writer):
    root = golden(tmp_path, writer)
    for state, truth in expected(writer).items():
        if state == "r3":
            continue
        assert verify.verify_state(Store(root), state, full=True)["outcome"] == "PASS"
        assert decoded(views.connect(root, state, allow_working_state=True), root, state) == truth, state


@pytest.mark.parametrize("writer", WRITERS)
def test_both_writers_packages_verify_and_read_as_expected(tmp_path, writer):
    data = golden(tmp_path, writer, "package") / "data"
    assert verify.verify_state(Store(data, copy_state=tmp_path / "evidence"), "r1", full=True)["outcome"] == "PASS"
    got, truth = decoded(views.connect(data, "r1", verification="unverified"), data, "r1"), expected(writer)["r1"]
    assert got["documents_in_order"] == truth["documents_in_order"]
    for table in TABLES:                        # a minimised package may leave columns out, never add or change one
        assert len(got["tables"][table]) == len(truth["tables"][table])
        assert got["tables"][table] == [{c: full[c] for c in row} for row, full in zip(got["tables"][table], truth["tables"][table])]


def test_a_rotated_store_verifies_reads_and_keeps_the_withdrawal_of_the_sealed_epoch(tmp_path):
    root = rotated(tmp_path)
    for release in ("r1", "r2"):
        assert verify.verify_state(Store(root), release, full=True)["outcome"] == "WITHDRAWN_PARTS"
        with pytest.raises(StoreError, match="withdrawn"):
            views.connect(root, release, verification="unverified")
        truth = expected("coprepan")[release]
        rows = decoded(views.connect(root, release, verification="unverified", reduced_reading=True), root, release)["tables"]
        for table in TABLES:
            assert rows[table] == [r for r in truth["tables"][table] if r["document_id"] != "d4"]
    assert verify.verify_state(Store(root), "r3", full=True)["outcome"] == "PASS"
    assert decoded(views.connect(root, "r3"), root, "r3") == expected("coprepan")["r3"]


def test_a_column_a_segment_carries_as_text_only_becomes_json_or_str(tmp_path):
    root = golden(tmp_path, "coprepan")                     # documents.never: registered null, all null, carried by segments
    before = (root / "TYPES.json").read_bytes()
    for tag in ("int", "float", "bool", "list_str"):
        with pytest.raises(StoreError, match="the type is json or str"):
            Store(root).register_types({"documents": {"never": tag}}, source="test")
    assert (root / "TYPES.json").read_bytes() == before
    assert Store(root).register_types({"documents": {"never": "str"}}, source="test") == ["documents.never=str"]
    other = golden(tmp_path / "other", "coprepan")
    assert Store(other).register_types({"documents": {"never": "json"}}, source="test") == ["documents.never=json"]


def test_a_column_no_segment_carries_still_takes_any_type(tmp_path):
    store = Store(golden(tmp_path, "coprepan"))
    store.register_types({"documents": {"later": None}}, source="test")
    assert store.register_types({"documents": {"later": "int"}}, source="test") == ["documents.later=int"]


def files(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_another_implementations_store_is_read_and_never_written(tmp_path):
    root = golden(tmp_path, "corapan")
    before = files(root)
    store = Store(root)
    segment = next(iter(store.segments()))
    writes = [
        lambda: store.writer("test").__enter__(),
        lambda: store.register_types({"documents": {"later": "int"}}, source="test"),
        lambda: store.append_registry({"event": "TEST"}),
        lambda: store.add_segment(tmp_path / "none", table="documents", layer="doc", columns=[], parts=[], intake="x", cluster="x"),
        lambda: store.retire([segment], decision="TEST", actor="test"),
        lambda: R.freeze(store, None, state_id="x1", kind="release", documents=[], cluster_of={}, binding={}),
    ]
    for write in writes:
        with pytest.raises(StoreError, match="STORE_OF_OTHER_CORPUS"):
            write()
    assert files(root) == before


@pytest.mark.parametrize("writer", WRITERS)
def test_verify_fails_on_a_doc_column_reading_refuses(tmp_path, writer):
    root = golden(tmp_path, writer)
    path = root / "releases" / "r2" / "CSD_RELEASE.json"
    man = json.loads(path.read_text(encoding="utf-8"))
    man["tables"]["tokens"]["doc_column"] = "other_id"
    path.write_bytes(json.dumps(man, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8"))
    registry = root / "REGISTRY.jsonl"
    lines = registry.read_bytes().rstrip(b"\n").split(b"\n")
    event = json.loads(lines[-1])                           # r2 is the last line: the lines before it stay as written
    assert (event["event"], event["release_id"]) == ("RELEASE", "r2")
    event["csd_manifest_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    lines[-1] = json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    registry.write_bytes(b"".join(x + b"\n" for x in lines))
    result = verify.verify_state(Store(root), "r2", full=True)
    assert result["outcome"] == "FAIL", result
    assert any("doc_column" in p for p in R.check_release(Store(root), "r2"))
    with pytest.raises(StoreError, match="doc_column"):
        views.connect(root, "r2", verification="unverified")
