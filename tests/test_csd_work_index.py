"""The persistent work index (``coprepan.csd.work_index``): ledger cursor, text-reuse/2 index, head binding, journal, transactions.

The reuse index is compared with its two references: ``text_reuse.relations`` (version /2) and the in-memory ``press.ReuseState``.
All files live under pytest's ``tmp_path``; the documents are synthetic and seeded.
"""

from __future__ import annotations

import json
import random

import pytest

from coprepan import text_reuse as TR
from coprepan.csd import press, work_index
from coprepan.csd.work_index import LedgerChanged, WorkIndex, WorkIndexError


# --- helpers ---------------------------------------------------------------------------------------------------------------------

def _write_lines(path, start, stop, *, final_newline=True):
    lines = [json.dumps({"n": i, "pad": "p" * (i % 17)}) for i in range(start, stop)]
    text = "\n".join(lines) + ("\n" if final_newline else "")
    with open(path, "ab") as h:
        h.write(text.encode("utf-8"))
    return lines


def _ingest(idx, ledger):
    rows, cursor, blocks = idx.read_new(ledger)
    idx.advance(cursor, blocks)
    return rows, cursor


@pytest.fixture
def small_blocks(monkeypatch):
    monkeypatch.setattr(work_index, "BLOCK", 256)
    return 256


# --- 1. cursor basics ------------------------------------------------------------------------------------------------------------

def test_cursor_read_new_advance_and_append(tmp_path, small_blocks):
    ledger = tmp_path / "ledger.jsonl"
    first = _write_lines(ledger, 0, 300)
    idx = WorkIndex(tmp_path / "idx" / "work.sqlite")
    assert idx.cursor()["offset"] == 0

    rows, cursor, blocks = idx.read_new(ledger)
    data = ledger.read_bytes()
    assert len(data) > 4 * small_blocks
    assert len(rows) == 300
    assert [r[0] for r in rows] == list(range(1, 301))
    expected_offset = 0
    for (line, offset, length, row), text in zip(rows, first):
        assert offset == expected_offset
        assert length == len(text.encode("utf-8")) + 1
        assert data[offset:offset + length] == (text + "\n").encode("utf-8")
        assert json.loads(data[offset:offset + length]) == row
        expected_offset += length
    assert cursor["offset"] == len(data) == expected_offset
    assert cursor["lines"] == 300
    assert [ix for ix, _ in blocks] == list(range(len(data) // small_blocks))
    assert idx.cursor()["offset"] == 0            # read_new stores nothing

    idx.advance(cursor, blocks)
    assert idx.cursor() == cursor
    assert idx.verify_prefix(ledger)["offset"] == len(data)

    second = _write_lines(ledger, 300, 340)
    assert idx.verify_prefix(ledger)["offset"] == len(data)
    rows2, cursor2 = _ingest(idx, ledger)
    assert [r[0] for r in rows2] == list(range(301, 341))
    assert [r[3]["n"] for r in rows2] == list(range(300, 340))
    whole = ledger.read_bytes()
    for line, offset, length, row in rows2:
        assert json.loads(whole[offset:offset + length]) == row
    assert cursor2["lines"] == 340 and cursor2["offset"] == len(whole)
    assert len(second) == 40
    idx.close()


def test_incomplete_last_line_is_left_for_the_next_read(tmp_path, small_blocks):
    ledger = tmp_path / "ledger.jsonl"
    _write_lines(ledger, 0, 50)
    idx = WorkIndex(tmp_path / "work.sqlite")
    rows, cursor = _ingest(idx, ledger)
    assert len(rows) == 50
    complete = cursor["offset"]

    partial = json.dumps({"n": 50, "pad": "xyz"})
    with open(ledger, "ab") as h:
        h.write(partial.encode("utf-8"))                  # no line end yet
    rows, cursor2, blocks = idx.read_new(ledger)
    assert rows == []
    assert cursor2["offset"] == complete and cursor2["lines"] == 50
    idx.advance(cursor2, blocks)
    idx.verify_prefix(ledger)                            # the prefix is intact with a partial line after it

    with open(ledger, "ab") as h:
        h.write(b"\n")
    rows, cursor3 = _ingest(idx, ledger)
    assert [(r[0], r[3]["n"]) for r in rows] == [(51, 50)]
    assert rows[0][1] == complete
    assert cursor3["offset"] == complete + len(partial) + 1
    idx.close()


# --- 2. changed prefix -----------------------------------------------------------------------------------------------------------

def _tamper(path, position):
    data = bytearray(path.read_bytes())
    data[position] = ord("Q") if data[position] != ord("Q") else ord("R")
    path.write_bytes(bytes(data))


def test_changed_block_is_found_by_full_check_and_by_rotation(tmp_path, small_blocks):
    ledger = tmp_path / "ledger.jsonl"
    _write_lines(ledger, 0, 300)
    idx = WorkIndex(tmp_path / "work.sqlite")
    _, cursor = _ingest(idx, ledger)
    nfull = cursor["offset"] // small_blocks
    assert nfull >= 3
    idx.verify_prefix(ledger, full=True)
    assert idx.verify_prefix(ledger)["blocks_checked"] == sorted({nfull - 1, cursor["checks"] % nfull})

    _tamper(ledger, 10)                                   # inside block 0, an already processed full block
    with pytest.raises(LedgerChanged):
        idx.verify_prefix(ledger, full=True)

    # the rotation checks block ``checks % nfull`` (and the last one): block 0 is not looked at yet ...
    stay = dict(cursor)
    stay["checks"] = 1
    idx.advance(stay, [])
    idx.verify_prefix(ledger)
    # ... and is, once the rotation reaches it
    reached = None
    for k in range(1, nfull + 1):
        c = dict(cursor)
        c["checks"] = k
        idx.advance(c, [])
        try:
            idx.verify_prefix(ledger)
        except LedgerChanged:
            reached = k
            break
    assert reached is not None and reached % nfull == 0
    idx.close()


def test_truncated_and_changed_tail_are_refused(tmp_path, small_blocks):
    ledger = tmp_path / "ledger.jsonl"
    _write_lines(ledger, 0, 120)
    idx = WorkIndex(tmp_path / "work.sqlite")
    _, cursor = _ingest(idx, ledger)
    original = ledger.read_bytes()
    assert cursor["offset"] % small_blocks != 0           # there is a tail

    _tamper(ledger, cursor["offset"] - 3)                 # inside the tail
    with pytest.raises(LedgerChanged):
        idx.verify_prefix(ledger)
    with pytest.raises(LedgerChanged):
        idx.verify_prefix(ledger, full=True)

    ledger.write_bytes(original[:cursor["offset"] - 5])   # shorter than the processed prefix
    with pytest.raises(LedgerChanged):
        idx.verify_prefix(ledger)
    with pytest.raises(LedgerChanged):
        idx.verify_prefix(ledger, full=True)

    ledger.write_bytes(original)
    idx.verify_prefix(ledger, full=True)                  # restored: accepted again
    idx.close()


# --- 3. prefix digest ------------------------------------------------------------------------------------------------------------

def test_prefix_sha256_is_stable_and_follows_the_prefix(tmp_path, small_blocks):
    ledger = tmp_path / "ledger.jsonl"
    _write_lines(ledger, 0, 200)
    idx = WorkIndex(tmp_path / "work.sqlite")
    _ingest(idx, ledger)
    d1 = idx.prefix_sha256()
    assert d1 == idx.prefix_sha256() == idx.prefix_sha256(idx.cursor())
    assert len(d1) == 64

    other = WorkIndex(tmp_path / "other.sqlite")          # the same prefix gives the same digest
    _ingest(other, ledger)
    assert other.prefix_sha256() == d1

    _write_lines(ledger, 200, 230)
    _ingest(idx, ledger)
    assert idx.prefix_sha256() != d1
    idx.close()
    other.close()


# --- 4. reuse index equivalence --------------------------------------------------------------------------------------------------

_SYLLABLES = ["ca", "sa", "lo", "mi", "ta", "re", "pu", "en", "or", "di", "go", "ba", "ne", "su", "al", "ro", "fi", "ma", "ve", "tu"]


def _vocabulary(rng, n=500):
    out = set()
    while len(out) < n:
        out.add("".join(rng.choice(_SYLLABLES) for _ in range(rng.randint(2, 4))))
    return sorted(out)


def _make_documents():
    rng = random.Random(20261215)
    vocab = _vocabulary(rng)

    def text(n):
        return [rng.choice(vocab) for _ in range(n)]

    docs = []

    def add(did, outlet, words, published, fetched):
        body = words if isinstance(words, str) else " ".join(words)
        docs.append({"document_id": did, "outlet_id": outlet, "body_text": body, "published": published, "fetched_at": fetched})

    base = text(250)
    add("d-base", "out-a", base, "2026-01-01", "2026-01-01T10:00:00Z")
    add("d-copy", "out-b", base, "2026-01-02", "2026-01-02T10:00:00Z")                      # syndicated, exact
    changed = list(base)
    changed[50], changed[150] = "zzzxx", "qqqyy"
    add("d-near", "out-c", changed, "2026-01-03", "2026-01-03T10:00:00Z")                   # near identical
    add("d-long", "out-d", base + text(120), "2026-01-04", "2026-01-04T10:00:00Z")          # contains base
    add("d-short", "out-e", base[:60], None, "2026-01-05T10:00:00Z")                        # contained in the others, no date

    second = text(200)
    add("d-dup1", "out-a", second, "2026-02-01", "2026-02-01T08:00:00Z")
    add("d-dup2", "out-a", second, "2026-02-03", "2026-02-03T08:00:00Z")                    # same outlet: duplicate

    third = text(120)
    plain = " ".join(third[:30]) + " canción " + " ".join(third[30:])
    messy = " ".join(third[:30]).replace(" ", "  ") + " ­ canción".replace("ó", "ó") + "\n\n ­" \
        + " ".join(third[30:]).replace(" ", "  ", 3)
    assert plain != messy and TR.canonical_text(plain) == TR.canonical_text(messy)
    add("d-ws1", "out-f", plain, "2026-03-01", "2026-03-01T09:00:00Z")
    add("d-ws2", "out-g", messy, "2026-03-02", "2026-03-02T09:00:00Z")                      # exact after canonicalisation

    for i in range(16):                                                                  # unrelated
        add(f"d-un{i:02d}", f"out-{'hijk'[i % 4]}", text(rng.randint(60, 180)), f"2026-04-{i + 1:02d}", f"2026-04-{i + 1:02d}T07:00:00Z")
    add("d-tiny", "out-a", text(20), "2026-05-01", "2026-05-01T07:00:00Z")                 # below MIN_WORDS
    return docs


def _key(r):
    return (r["document_id"], r["target_document_id"])


@pytest.fixture
def reuse_pair(tmp_path):
    docs = _make_documents()
    assert len(docs) >= 25
    idx = WorkIndex(tmp_path / "work.sqlite")
    state = press.ReuseState()
    order = list(docs)
    random.Random(7).shuffle(order)
    for d in order:
        args = dict(outlet_id=d["outlet_id"], body_text=d["body_text"], published=d["published"], fetched_at=d["fetched_at"])
        idx.reuse_add(d["document_id"], **args)
        state.add(d["document_id"], **args)
    yield docs, idx, state
    idx.close()


def test_reuse_relations_equal_the_references(reuse_pair):
    docs, idx, state = reuse_pair
    ids = [d["document_id"] for d in docs]
    reference = sorted(TR.relations(docs, version=TR.VERSION_2), key=_key)
    assert reference, "the synthetic corpus must contain relations"
    matches = {r["text_match"] for r in reference}
    assert matches == {"exact", "near_identical", "contained"}
    kinds = {r["relation"] for r in reference}
    assert kinds == {TR.SYNDICATED, TR.DUPLICATE}
    exact_ws = [r for r in reference if {r["document_id"], r["target_document_id"]} == {"d-ws1", "d-ws2"}]
    assert len(exact_ws) == 1 and exact_ws[0]["text_match"] == "exact"

    got = sorted(idx.reuse_relations(ids, members=set(ids)), key=_key)
    assert got == reference
    assert got == state.relations(ids)


def test_reuse_relations_restricted_to_members(reuse_pair):
    docs, idx, state = reuse_pair
    ids = [d["document_id"] for d in docs]
    reference = sorted(TR.relations(docs, version=TR.VERSION_2), key=_key)
    subset = {i for i in ids if i not in {"d-copy", "d-un03", "d-dup1"}}
    expected = [r for r in reference if r["document_id"] in subset and r["target_document_id"] in subset]
    assert expected and len(expected) < len(reference)
    got = sorted(idx.reuse_relations(sorted(subset), subset), key=_key)
    assert got == expected
    assert got == state.relations(subset)


def test_reuse_partners_counts_and_idempotence(reuse_pair):
    docs, idx, state = reuse_pair
    ids = [d["document_id"] for d in docs]
    reference = TR.relations(docs, version=TR.VERSION_2)
    for i in ids:
        want = {r["target_document_id"] for r in reference if r["document_id"] == i} | \
               {r["document_id"] for r in reference if r["target_document_id"] == i}
        assert idx.reuse_partners([i]) == want
    assert idx.reuse_partners(["d-base"]) >= {"d-copy", "d-near"}
    assert idx.reuse_partners(["no-such-document"]) == set()

    counts = idx.reuse_counts()
    assert idx.reuse_partners(["d-tiny"]) == set()
    assert counts["rdoc"] == len(ids) - 1                 # d-tiny is below MIN_WORDS and is not indexed
    d = next(x for x in docs if x["document_id"] == "d-base")
    assert idx.reuse_add("d-base", outlet_id=d["outlet_id"], body_text=d["body_text"], published=d["published"],
                         fetched_at=d["fetched_at"]) == []
    assert idx.reuse_counts() == counts
    tiny = next(x for x in docs if x["document_id"] == "d-tiny")
    assert idx.reuse_add("d-tiny", outlet_id="o", body_text=tiny["body_text"], published=None, fetched_at="x") == []
    assert idx.reuse_counts() == counts


# --- 5. head binding and groups --------------------------------------------------------------------------------------------------

def test_set_head_writes_the_difference_only(tmp_path):
    idx = WorkIndex(tmp_path / "work.sqlite")
    binding = {
        ("docs", "core", "k1"): ("p1", "seg-a", 0, 10, "v1", "ADMITTED"),
        ("docs", "core", "k2"): ("p2", "seg-a", 10, 5, "v1", "ADMITTED"),
        ("fetch", "raw", "k3"): ("p3", "seg-b", 0, 7, "v2", "PROVISIONAL"),
    }
    first = idx.set_head(binding, {"docs": ["b", "a"], "fetch": ["z"]})
    assert first == {"bind_deleted": 0, "bind_inserted": 3}
    assert idx.head_binding() == binding
    assert idx.head_groups() == {"docs": ["a", "b"], "fetch": ["z"]}

    new = dict(binding)
    new[("docs", "core", "k2")] = ("p2", "seg-c", 0, 6, "v1", "ADMITTED")    # changed
    del new[("fetch", "raw", "k3")]                                           # removed
    second = idx.set_head(new, {"fetch": ["y", "x"], "docs": ["c"]})
    assert second == {"bind_deleted": 2, "bind_inserted": 1}
    assert idx.head_binding() == new
    assert idx.head_groups() == {"docs": ["c"], "fetch": ["x", "y"]}

    assert idx.set_head(new, {"docs": ["c"], "fetch": ["x", "y"]}) == {"bind_deleted": 0, "bind_inserted": 0}
    # a value without its catalogue values is stored with NULLs, and filling them in is a change of the row
    bare = {k: v[:4] for k, v in new.items()}
    assert idx.set_head(bare, {}) == {"bind_deleted": 2, "bind_inserted": 2}
    assert all(v[4:] == (None, None) for v in idx.head_binding().values())
    assert idx.set_head(new, {}) == {"bind_deleted": 2, "bind_inserted": 2}
    assert WorkIndex.binding_digest(idx.head_binding()) == WorkIndex.binding_digest(new)
    assert WorkIndex.binding_digest(bare) != WorkIndex.binding_digest(new)
    idx.close()


def test_a_schema_1_index_is_migrated_and_drops_its_validation_record(tmp_path):
    import sqlite3

    path = tmp_path / "work.sqlite"
    db = sqlite3.connect(str(path))
    db.executescript(
        "CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);"
        "CREATE TABLE bind (tbl TEXT NOT NULL, layer TEXT NOT NULL, key TEXT NOT NULL, pid TEXT NOT NULL, segment TEXT NOT NULL,"
        " row_start INTEGER NOT NULL, rows INTEGER NOT NULL, PRIMARY KEY (tbl, layer, key));"
        "INSERT INTO meta VALUES ('schema', '\"coprepan-csd-work-index/1\"');"
        "INSERT INTO meta VALUES ('head_validation', '{\"state\": \"s\"}');"
        "INSERT INTO bind VALUES ('docs', 'core', 'k1', 'p1', 'seg-a', 0, 10);")
    db.commit()
    db.close()
    idx = WorkIndex(path)
    assert idx.get("schema") == "coprepan-csd-work-index/2"
    assert idx.get("head_validation") is None
    assert idx.head_binding() == {("docs", "core", "k1"): ("p1", "seg-a", 0, 10, None, None)}
    idx.close()


def test_catalogue_entries_reads_only_the_parts_asked_for(tmp_path):
    idx = WorkIndex(tmp_path / "work.sqlite")
    idx.db.execute("INSERT INTO seg(segment, seq, parts_count) VALUES ('seg-a', 1, 3)")
    idx.db.executemany("INSERT INTO cat(segment, part_id, document_id, anchor, binds, rows, row_start) VALUES (?,?,?,?,?,?,?)",
                       [("seg-a", f"p{i}", f"d{i}", None, '{"layer_version": "1", "status": "ADMITTED"}', i, 0) for i in range(3)])
    got = idx.catalogue_entries("seg-a", ["p2", "p0", "p9"])
    assert sorted(e["part_id"] for e in got) == ["p0", "p2"]
    assert got[0]["binds"] == {"layer_version": "1", "status": "ADMITTED"}
    assert idx.parts_count("seg-a") == 3
    idx.close()


# --- 6. journal ------------------------------------------------------------------------------------------------------------------

def test_journal_begin_end_and_begun(tmp_path):
    idx = WorkIndex(tmp_path / "work.sqlite")
    assert idx.begun() is None
    one = idx.journal_begin("state-1", 0)
    two = idx.journal_begin("state-2", 100)
    assert two > one >= 1
    assert idx.begun() == {"intake_no": two, "state_id": "state-2", "cursor_from": 100}
    idx.journal_end(two, "COMMITTED", 250, {"rows": 3})
    assert idx.begun() == {"intake_no": one, "state_id": "state-1", "cursor_from": 0}
    idx.journal_end(one, "COMMITTED", 100)
    assert idx.begun() is None
    assert idx.journal_begin("state-3", 250) > two
    idx.close()


# --- 7. transactions -------------------------------------------------------------------------------------------------------------

def test_rollback_and_commit(tmp_path):
    path = tmp_path / "work.sqlite"
    idx = WorkIndex(path)
    idx.begin()
    idx.put("x", 1)
    assert idx.get("x") == 1
    idx.rollback()
    assert idx.get("x") is None
    idx.rollback()                                          # no transaction open: harmless

    idx.begin()
    idx.put("x", {"a": [1, 2]})
    idx.commit()
    idx.close()
    again = WorkIndex(path)
    assert again.get("x") == {"a": [1, 2]}
    again.close()


# --- 8. schema -------------------------------------------------------------------------------------------------------------------

def test_foreign_schema_is_refused(tmp_path):
    path = tmp_path / "work.sqlite"
    idx = WorkIndex(path)
    assert idx.get("schema") == work_index.SCHEMA
    idx.db.execute("UPDATE meta SET value=? WHERE key='schema'", (json.dumps("something-else/9"),))
    idx.close()
    with pytest.raises(WorkIndexError):
        WorkIndex(path)
