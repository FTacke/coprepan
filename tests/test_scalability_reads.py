"""How often the large records are read (2026-12-25, long-term scalability).

The faults these tests keep out are not wrong answers but work that grows with the number of runs, segments or versions: a table
read once per run, a catalogue read twice to be hashed and parsed, a look at every object file, a search through every version
for one article. Each is measured here in reads and calls, never in seconds. The answers themselves are covered by the modules of
the code concerned; here only where the order of an answer could now depend on threads."""

from __future__ import annotations

import builtins
import collections
import io
import json
import os
import random
import time
import tracemalloc
from pathlib import Path
from types import SimpleNamespace

import pytest

from coprepan import core_pipeline as C, document_identity, evidence, http_acquisition as H, ledger, recovery, scientific_processing as SP
from coprepan.identity import OutletUrlRules
from coprepan.ordered_threads import ordered_map
from test_core_pipeline import Canary


def counted_opens(monkeypatch, where) -> collections.Counter:
    """Every ``open`` below ``where``, by path relative to it (``Path.read_bytes``/``read_text`` go through ``io.open``)."""
    counts: collections.Counter = collections.Counter()
    real = io.open
    root = os.path.normcase(str(where))

    def opening(file, *args, **kwargs):
        if not isinstance(file, int):
            path = os.path.normcase(os.fspath(file))
            if path.startswith(root):
                counts[path[len(root):].lstrip("\\/").replace("\\", "/")] += 1
        return real(file, *args, **kwargs)

    monkeypatch.setattr(io, "open", opening)
    monkeypatch.setattr(builtins, "open", opening)
    return counts


def sha(line: bytes) -> str:
    return evidence.sha256_bytes(line)


# --- what the acquisition recorded about a fetch ----------------------------------------------------------------------------


def test_the_acquisition_context_holds_no_more_than_one_event_at_a_time(tmp_path, monkeypatch):
    """Held whole, the events took ten times their size in memory (29.7 GB on 2026-12-25) to keep a small map of dates."""
    discovery = tmp_path / "discovery"
    discovery.mkdir()
    inputs = [{"input_fetch_id": "f0", "format": "rss"}, {"input_fetch_id": "f1", "format": "html"},
              {"input_fetch_id": "f2", "format": "sitemap_urlset"}]
    (discovery / "inputs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in inputs), encoding="utf-8")
    events = [{"input_fetch_id": f"f{n % 3}", "candidate_id": f"c{n % 40}" if n % 7 else None, "filler": "x" * 4000,
               "hints": {"published": f"2026-12-{1 + n % 5:02d}"} if n % 4 else None} for n in range(2000)]
    (discovery / "events.jsonl").write_text("\n".join(json.dumps(r) for r in events) + "\n\n", encoding="utf-8")
    monkeypatch.setattr(H, "request_rows", lambda workspace: [{"candidate_id": "c1", "fetch_ids": ["a", "b"]}, {"fetch_ids": ["c"]}])

    expected: dict[str, list[str]] = {}
    for row in events:
        stated = (row["hints"] or {}).get("published")
        if stated and row["candidate_id"] and row["input_fetch_id"] in ("f0", "f2") and stated not in expected.setdefault(row["candidate_id"], []):
            expected[row["candidate_id"]].append(stated)

    tracemalloc.start()
    try:
        context = SP.acquisition_context(SimpleNamespace(root=tmp_path))
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert context.feed == expected and list(context.feed) == list(expected)
    assert context.candidate == {"a": "c1", "b": "c1"}
    assert peak < (discovery / "events.jsonl").stat().st_size / 8


# --- the recorded heads of the closed runs ----------------------------------------------------------------------------------


def table_with_records(root: Path, rows: int = 50):
    """A line file and the heads a run would have recorded after each tenth row."""
    path = root / "discovery" / "events.jsonl"
    path.parent.mkdir(parents=True)
    lines = [f'{{"row":{n}}}'.encode() + b"\n" for n in range(rows)]
    path.write_bytes(b"".join(lines))
    records = [{"discovery/events.jsonl": {"rows": n, "head_sha256": sha(lines[n - 1])}} for n in range(10, rows + 1, 10)]
    return path, lines, records


def test_the_heads_of_many_runs_are_checked_with_one_read_of_each_table(tmp_path, monkeypatch):
    path, _lines, records = table_with_records(tmp_path)
    records += [{"ledgers/preservation.jsonl": {"rows": 3, "head_sha256": "0" * 64}}] * 4      # a table that is not there
    opens = counted_opens(monkeypatch, tmp_path)
    check = evidence.HeadCheck(tmp_path, records)
    answers = [check.mismatches(record) for record in records]
    assert answers[:5] == [[]] * 5 and answers[5] == ["ledgers/preservation.jsonl: 0 rows, 3 were recorded"]
    assert opens == {"discovery/events.jsonl": 1}


def test_one_pass_over_many_runs_answers_as_one_run_at_a_time(tmp_path):
    path, lines, records = table_with_records(tmp_path)
    changed = list(lines)
    changed[29] = b'{"row":"other"}\n'
    for data in (b"".join(lines), b"".join(changed), b"".join(lines[:25]), b"".join(lines[:40]) + b'{"row":40', b""):
        path.write_bytes(data)
        check = evidence.HeadCheck(tmp_path, records)
        assert [check.mismatches(r) for r in records] == [evidence.mismatches(tmp_path, r) for r in records]
    path.write_bytes(b"".join(changed))
    assert [bool(evidence.mismatches(tmp_path, r)) for r in records] == [False, False, True, False, False]


def test_the_full_audit_reads_the_record_tables_no_more_often_for_more_runs(tmp_path, monkeypatch):
    world = Canary(tmp_path).all()
    ledger = "ledgers/preservation.jsonl"

    def audit():
        with monkeypatch.context() as patch:
            opens = counted_opens(patch, world.workspace.root)
            seconds: dict = {}
            out = recovery.diagnose(world.workspace.root, world.root, part_seconds=seconds)
        return out, opens, seconds

    first, before, seconds = audit()
    assert {"ledger", "packs", "evidence_heads", "chains", "layers"} <= set(seconds)
    assert first == recovery.diagnose(world.workspace.root, world.root)          # the timers are beside the answer, not in it
    run = next(p for p in (world.workspace.root / "runs").iterdir() if (p / "run.json").exists())
    for n in range(5):                                       # five more closed runs that recorded the same heads
        target = run.with_name(f"{run.name}-copy{n}")
        target.mkdir()
        for source in run.iterdir():
            (target / source.name).write_bytes(source.read_bytes())
    _out, after, _seconds = audit()
    assert before[ledger] >= 1 and after[ledger] == before[ledger]


def test_the_candidate_checks_load_the_discovery_tables_once(tmp_path, monkeypatch):
    world = Canary(tmp_path).all()
    real, loads = H.discovery_tables, []
    monkeypatch.setattr(H, "discovery_tables", lambda ws: (loads.append(ws), real(ws))[1])
    H.candidate_consistency(world.workspace)
    H.complete_candidates(world.workspace)
    assert len(loads) == 2


# --- the heads recorded at a close, the request log, a 304 -------------------------------------------------------------------


def test_the_heads_at_a_close_are_taken_from_a_stream(tmp_path, monkeypatch):
    path = tmp_path / "discovery" / "events.jsonl"
    path.parent.mkdir(parents=True)
    rows = [f'{{"row":{n},"filling":"{"x" * 4000}"}}'.encode() + b"\n" for n in range(3000)]     # about 12 MB
    path.write_bytes(b"".join(rows) + b'{"row":"incomplete')
    (tmp_path / "admission").mkdir()
    (tmp_path / "admission" / "labels.jsonl").write_bytes(b"")                                    # empty: not listed
    (tmp_path / "requests").mkdir()
    (tmp_path / "requests" / "requests.jsonl").write_bytes(b'{"never ended')                      # no complete row
    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", lambda self: pytest.fail(f"{self.name} loaded whole"))
        tracemalloc.start()
        try:
            out = evidence.heads(tmp_path)
            _now, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
    assert out == {"discovery/events.jsonl": {"rows": 3000, "head_sha256": sha(rows[-1])}}
    assert peak < 4_000_000, peak
    assert evidence.mismatches(tmp_path, out) == []


class NeverSearched(list):
    def index(self, *_):
        raise AssertionError("the request log was searched row by row")

    __contains__ = index


def test_the_pending_requests_of_the_full_audit_are_found_by_index(tmp_path, monkeypatch):
    rng = random.Random(11)
    rows = []
    for n in range(400):
        url, kind = f"https://www.diario-ejemplo.test/{rng.randrange(30)}", rng.choice(["item", "feed"])
        rows.append({"event": "PLANNED", "request_id": f"r{n}", "url": url, "fetch_kind": kind})
        if rng.random() < 0.6:
            rows.append({"event": "FINISHED", "request_id": f"r{n}", "url": url, "fetch_kind": kind})
    # as it was defined: an intent without an end, unless the same address was asked again later and that request ended
    finished = {r["request_id"] for r in rows if r["event"] == "FINISHED"}
    unfinished = [r for r in rows if r["event"] == "PLANNED" and r["request_id"] not in finished]
    pending = [r for r in unfinished
               if not any(e["event"] == "FINISHED" and (e["url"], e["fetch_kind"]) == (r["url"], r["fetch_kind"]) and at > rows.index(r)
                          for at, e in enumerate(rows))]
    assert 0 < len(pending) < len(unfinished)
    (tmp_path / "requests").mkdir()
    (tmp_path / "requests" / "requests.jsonl").write_bytes(b"")
    monkeypatch.setattr(H, "request_rows", lambda ws: NeverSearched(rows))
    out = recovery.diagnose(tmp_path)
    assert (out["requests_planned_without_end"], out["interrupted_requests_repeated_later"]) == (
        len(pending), len(unfinished) - len(pending))
    assert H.unfinished_requests(C.Workspace(tmp_path)) == unfinished


def test_a_304_asks_the_ledger_by_subject_and_replays_it_once(tmp_path, monkeypatch):
    path = tmp_path / "preservation.jsonl"
    book = ledger.Ledger(path, ledger.PRESERVATION)

    def preserve(subject, pack_id):
        for state in ("DISCOVERED", "FETCH_PLANNED", "FETCHED", "RAW_VERIFIED", "PRESERVATION_PENDING", "RAW_PRESERVED"):
            book.transition(subject, state, details={"pack_id": pack_id} if state == "RAW_PRESERVED" and pack_id else {})

    preserve("a", "pack-1"), preserve("b", None)
    book.transition("c", "DISCOVERED")
    book = ledger.Ledger(path, ledger.PRESERVATION)                             # as a later process opens it
    real, replays = ledger.Ledger.records, []
    monkeypatch.setattr(ledger.Ledger, "records", lambda self: (replays.append(1), real(self))[1])

    def scan(subject):
        return next((r.details.get("pack_id") for r in real(book)
                     if r.subject == subject and r.new_state == "RAW_PRESERVED"), None)

    def asked():
        return [book.pack_named_on(s, "RAW_PRESERVED") for s in ("a", "b", "c", "d", "e")]

    assert asked() == [scan(s) for s in ("a", "b", "c", "d", "e")] == ["pack-1", None, None, None, None]
    preserve("d", "pack-2")                                                     # appended by this object
    other = ledger.Ledger(path, ledger.PRESERVATION)                            # and by another one, then read here
    for state in ("DISCOVERED", "FETCH_PLANNED", "FETCHED", "RAW_VERIFIED", "PRESERVATION_PENDING", "RAW_PRESERVED"):
        other.transition("e", state, details={"pack_id": "pack-3"})
    assert book.refresh() == 6
    assert asked() == [scan(s) for s in ("a", "b", "c", "d", "e")] == ["pack-1", None, None, "pack-2", "pack-3"]
    assert len(replays) == 1


# --- the identity lookups ---------------------------------------------------------------------------------------------------


class NeverWalked(dict):
    def items(self):
        raise AssertionError("every version was searched")

    values = __iter__ = items


class NeverSorted(set):
    def __iter__(self):
        raise AssertionError("every (version, fetch) pair was walked")


def test_a_new_version_and_a_304_look_up_and_do_not_search(tmp_path):
    rules = OutletUrlRules("uy_portal", ("https://www.diario-ejemplo.test",), "uy_portal-url-rules/v1")
    fid = lambda n: "ft1:" + sha(f"fetch{n}".encode())
    tables = document_identity.IdentityTables(tmp_path)

    def fetch(n):
        url = f"https://www.diario-ejemplo.test/nota-{n}"
        return tables.assign_document(rules, {"fetch_id": fid(n), "outlet_id": "uy_portal", "request": {"requested_url": url},
                                              "response": {"final_url": url, "content_encoding": []}}, None).document_id

    def version(n, document, text, body):
        return tables.assign_version(document, fid(n), extracted_text_sha256=sha(text), body_text_sha256=sha(body),
                                     extractor="x", extractor_version="1", extraction_fingerprint="a" * 64)

    documents = [fetch(n) for n in range(4)]
    assert version(0, documents[0], b"t0", b"same").duplicate_of is None
    assert version(1, documents[1], b"t1", b"same").duplicate_of == documents[0]
    version(2, documents[2], b"t2", b"other")
    version(2, documents[2], b"t2b", b"same")                                   # a second version of one fetch
    versions_in_order = [v for v, row in tables.versions.items() if row["document_id"] == documents[2]]
    tables = document_identity.IdentityTables(tmp_path)                         # the lookups as a new process builds them
    tables.versions, tables.version_observations = NeverWalked(tables.versions), NeverSorted(tables.version_observations)
    # the first document that showed the body, among the versions seen before this one
    assert version(3, documents[3], b"t3", b"same").duplicate_of == documents[0]
    assert version(0, documents[0], b"t0", b"same").duplicate_of is None        # said again after an interruption
    document, versions = tables.assign_revalidation(
        {"fetch_id": fid(9), "revalidates": {"fetch_id": fid(2)},
         "request": {"requested_url": "https://www.diario-ejemplo.test/nota-2"},
         "response": {"final_url": "https://www.diario-ejemplo.test/nota-2"}})
    assert document == documents[2] and len(versions) == 2 and versions == sorted(versions)
    assert tables.versions_of(documents[2]) == versions_in_order and tables.versions_of("uy_portal:doc:none") == []


# --- reading in threads -----------------------------------------------------------------------------------------------------


def test_threads_change_neither_the_order_of_the_results_nor_the_first_error():
    rng = random.Random(5)
    waits = [rng.random() / 200 for _ in range(40)]

    def one(n):
        time.sleep(waits[n])
        if n in (17, 18, 31):
            raise KeyError(n)
        return n * 2

    assert list(ordered_map(one, range(17))) == [n * 2 for n in range(17)]
    seen = []
    with pytest.raises(KeyError) as error:
        for value in ordered_map(one, range(40)):
            seen.append(value)
    assert error.value.args == (17,) and seen == [n * 2 for n in range(17)]
    assert list(ordered_map(one, [])) == [] and list(ordered_map(one, [3], workers=1)) == [6]


# --- the dataset store ------------------------------------------------------------------------------------------------------


def dataset_store(tmp_path, n: int = 12):
    pytest.importorskip("pyarrow")
    pytest.importorskip("duckdb")
    from test_csd_store import build, doc

    store, *_ = build(tmp_path / "store", [doc(1)] + [doc(i, target=doc(1)[0]) for i in range(2, n + 1)])
    return store.root


def test_a_verification_reads_each_catalogue_once_and_looks_at_no_object_to_resolve_parts(tmp_path, monkeypatch):
    root = dataset_store(tmp_path)
    from coprepan.csd import verify
    from coprepan.csd.store import Store

    import pyarrow.parquet as pq

    segments = sorted(Store(root).segments())
    asked, real_available, real_read = [], Store.available_segments, pq.read_table

    def read_table(source, *args, **kwargs):
        assert not str(getattr(source, "name", source)).endswith(".parts.parquet"), "a catalogue hashed, then read again"
        return real_read(source, *args, **kwargs)

    with monkeypatch.context() as patch:
        opens = counted_opens(patch, root)
        patch.setattr(pq, "read_table", read_table)
        patch.setattr(Store, "available_segments", lambda self: (asked.append(1), real_available(self))[1])
        patch.setattr(Store, "available", lambda self, sha: pytest.fail("one look per segment or part"))
        assert verify.verify_state(Store(root), "s1", full=True)["ok"]
    headers = {s: opens[f"segments/{s}.json"] for s in segments}
    tables = {s: opens[f"segments/{s}.parts.parquet"] for s in segments}
    assert set(headers.values()) == {1}, headers            # parsed and hashed from one read, and reused for the seal
    # one read each for the location index, the referential pass and the content check
    assert max(tables.values()) <= 3 and min(tables.values()) >= 1, tables
    assert len(asked) == 1


def test_a_segment_retired_during_a_verification_is_resolved_again(tmp_path, monkeypatch):
    pytest.importorskip("pyarrow")
    pytest.importorskip("duckdb")
    from coprepan.csd import compaction, relations, verify
    from coprepan.csd.store import Store
    from test_csd_store import build, doc

    target = doc(1)[0]
    built, *_ = build(tmp_path / "store", [doc(1)] + [doc(i, target=target, country=c)
                                                      for i, c in ((2, "ar"), (3, "mx"), (4, "ar"), (5, "mx"))], staging=True)
    newest = compaction.compact(built, "relations", "reuse")["written"]     # the newest location; the staging segment holds them too
    assert len(newest) == 2
    real, seen = relations.relation_target_findings, []

    def retired_in_between(store, state_id, **given):
        assert set(newest) <= given["available"]                            # listed at the start of the verification
        Store(built.root).retire(newest[:1], decision="TEST-RETIRE-DURING", actor="another process")
        seen.append(real(store, state_id, **given))
        return seen[-1]

    monkeypatch.setattr(relations, "relation_target_findings", retired_in_between)
    out = verify.verify_state(Store(built.root), "s1", full=True)
    assert out["ok"], out
    assert seen[0]["ok"] and seen[0]["rows_read"] == 4


def test_a_damaged_catalogue_is_the_same_refusal_and_leaves_nothing_half_read(tmp_path):
    root = dataset_store(tmp_path)
    from coprepan.csd.store import Store, StoreError

    store = Store(root)
    ordered = [h["segment"] for h in sorted(store.segments().values(), key=lambda h: h["seq"])]
    paths = [root / "segments" / f"{s}.parts.parquet" for s in ordered]
    good = [p.read_bytes() for p in paths]
    for path, data in ((paths[-1], good[-1][:-3]), (paths[1], good[1] + b"x")):
        os.chmod(path, 0o644)
        path.write_bytes(data)
    for _ in range(3):
        with pytest.raises(StoreError, match=f"catalogue parts table of {ordered[1]} does not match its header"):
            store.location_index()
    paths[1].write_bytes(good[1])
    with pytest.raises(StoreError, match=ordered[-1]):
        store.location_index()
    paths[-1].unlink()                                                          # missing: the same refusal as changed
    with pytest.raises(StoreError, match="does not match its header"):
        store.location_index()
    paths[-1].write_bytes(good[-1])
    assert len(store.location_index()) == len(Store(root).location_index()) > 0


def test_a_header_that_cannot_be_read_leaves_no_partial_catalogue(tmp_path):
    root = dataset_store(tmp_path)
    from coprepan.csd.store import Store

    store = Store(root)
    header = sorted((root / "segments").glob("*.json"))[-1]
    good = header.read_bytes()
    os.chmod(header, 0o644)
    header.write_bytes(b"{")
    for _ in range(2):
        with pytest.raises(ValueError):
            store.segments()
    header.write_bytes(good)
    assert len(store.segments()) == len(list((root / "segments").glob("*.json")))
    assert all(store.header_sha256(s) == sha((root / "segments" / f"{s}.json").read_bytes()) for s in store.segments())


def test_available_segments_are_the_objects_in_service(tmp_path):
    root = dataset_store(tmp_path)
    from coprepan.csd.store import Store

    store = Store(root)
    one_by_one = lambda: {s for s in store.segments() if store.available(s)}
    assert store.available_segments() == one_by_one() == set(store.segments())
    gone, *_ = sorted(store.segments())
    path = store.object_path(gone)
    os.chmod(path, 0o644)
    path.unlink()
    assert store.available_segments() == one_by_one() == set(store.segments()) - {gone}
    path.mkdir()                                                                # a directory is not the object
    assert store.available_segments() == one_by_one()


def test_verification_evidence_keeps_digests_and_the_latest_row_decides(tmp_path):
    root = dataset_store(tmp_path)
    from coprepan.csd import verify
    from coprepan.csd.store import Store

    assert verify.verify_state(Store(root), "s1", full=True)["ok"]
    store = Store(root)
    full, compact = verify._Evidence(store), verify._Evidence(store, compact=True)
    assert compact.content == {} and compact.content_ok == {d for d, row in full.content.items() if row["result"] == "OK"}
    assert compact.content_ok == full.content_ok and compact.content_rows == full.content_rows > 0
    digest = sorted(compact.content_ok)[0]
    row = {"statement": "content", "content_digest": digest, "object": "x", "copy": "another-copy"}
    compact._take({**row, "result": "FAIL"})
    assert digest not in compact.content_ok
    compact._take({**row, "result": "OK"})
    assert digest in compact.content_ok and (digest, "x") not in compact.content_objects      # another copy's check
