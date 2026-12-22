"""The discovery tables read the event file once and keep where the rows are, not the rows (audit LTD-2, 2026-12-22).

The reference is the implementation before that change, kept here in full: every public query of ``DiscoveryTables`` (and
``read_unchanged``, ``DateIndex``) must give exactly its answer, over random sequences of appends and over files that are
torn, tampered with or malformed — including which error is raised first. Everything below ``tmp_path``.
"""

from __future__ import annotations

import gc
import json
import random
import tracemalloc
from pathlib import Path
from typing import Any, Mapping

import pytest

from coprepan import discovery as D
from coprepan import http_acquisition as H
from coprepan import jsonl, quarter_intake as QI
from coprepan.canonical import sha256_bytes
from coprepan.jsonl import CHAIN_FIELD, ChainBroken, JsonlError, TornTail

CHANNELS = ["o:ch:a", "o:ch:b", "o:ch:c"]
RUNS = ["run-1", "run-2", "run-3"]
FETCHES = [f"ft1:{index:064x}" for index in range(6)]
SITEMAPS = [f"https://x.test/sitemap-{index}.xml" for index in range(4)]


# --- the reference: the tables as they were before the change ---------------------------------------------------------


def legacy_read_chained(path: Path, schema: str) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.exists():
        return []
    data = path.read_bytes()
    if data and not data.endswith(b"\n"):
        raise TornTail(f"{path.name}: ends in an incomplete line")
    rows, previous = [], None
    for number, line in enumerate(data.split(b"\n")[:-1], 1):
        try:
            row = json.loads(line.decode("utf-8"))
            if row["schema"] != schema:
                raise ValueError(f"schema {row['schema']!r}")
            claimed = row[CHAIN_FIELD]
        except (ValueError, KeyError, TypeError) as error:
            raise JsonlError(f"{path.name}: line {number} is not a {schema} row: {error}") from error
        if claimed != previous:
            raise ChainBroken(f"{path.name}: line {number} does not follow the row before it: "
                              "an earlier row was changed, removed, inserted or moved")
        rows.append(row)
        previous = sha256_bytes(line + b"\n")
    return rows


class LegacyTables:
    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)
        self._inputs, self._events, self._candidates = (self.directory / f"{name}.jsonl" for name in ("inputs", "events", "candidates"))
        self.inputs = legacy_read_chained(self._inputs, D.INPUT_SCHEMA)
        self.events = jsonl.keyed(legacy_read_chained(self._events, D.EVENT_SCHEMA), lambda row: row["event_id"], "discovery events")
        self.candidates = jsonl.keyed(jsonl.read_rows(self._candidates, D.CANDIDATE_SCHEMA), lambda row: row["candidate_id"], "candidates")
        self._seen_inputs = {(row["channel_id"], row["input_fetch_id"]) for row in self.inputs}
        self._first_event: dict[str, dict[str, Any]] = {}
        for row in self.events.values():
            if row["candidate_id"] is not None:
                self._first_event.setdefault(row["candidate_id"], row)

    def add_input(self, row: Mapping[str, Any]) -> bool:
        key = (row["channel_id"], row["input_fetch_id"])
        if key in self._seen_inputs:
            return False
        self.inputs.append(jsonl.append_chained(self._inputs, D.INPUT_SCHEMA, row))
        self._seen_inputs.add(key)
        return True

    def add_event(self, row: Mapping[str, Any]) -> bool:
        if row["event_id"] in self.events:
            return False
        self.events[row["event_id"]] = jsonl.append_chained(self._events, D.EVENT_SCHEMA, row)
        if row["candidate_id"] is not None:
            self._first_event.setdefault(row["candidate_id"], self.events[row["event_id"]])
        return True

    def first_event_of(self, candidate: str) -> dict[str, Any] | None:
        return self._first_event.get(candidate)

    def add_candidate(self, row: Mapping[str, Any]) -> bool:
        if row["candidate_id"] in self.candidates:
            return False
        self.candidates[row["candidate_id"]] = jsonl.append_row(self._candidates, D.CANDIDATE_SCHEMA, row)
        return True

    def events_from(self, start: int = 0):
        import itertools
        return itertools.islice(self.events.values(), start, None)


def legacy_read_unchanged(tables: LegacyTables, channel_id: str, *, before_run: str | None = None) -> dict[str, str]:
    parsed = {(row["run_id"], row["document_url"]): row["input_fetch_id"] for row in tables.inputs
              if row["channel_id"] == channel_id and row["outcome"] == D.OUTCOME_PARSED and row.get("depth", 0) > 0
              and row["run_id"] != before_run}
    cut = {row["input_fetch_id"] for row in tables.events.values()
           if row["channel_id"] == channel_id and row["problem"] == "candidate_budget_exhausted"}
    out: dict[str, str] = {}
    for row in tables.events.values():
        if row["channel_id"] == channel_id and row["relation"] == D.RELATION_CHILD_DOCUMENT and row["resolved_url"]:
            read_as = parsed.get((row["run_id"], row["resolved_url"]))
            stated = (row["hints"].get("lastmod") or "").strip()
            if read_as is not None and read_as not in cut and stated:
                out[row["resolved_url"]] = stated
    return out


# --- random evidence --------------------------------------------------------------------------------------------------


def random_input(rng: random.Random) -> dict[str, Any]:
    channel, run, url = rng.choice(CHANNELS), rng.choice(RUNS), rng.choice(SITEMAPS + ["https://x.test/feed.xml"])
    return {"run_id": run, "channel_id": channel, "document_url": url, "depth": rng.choice([0, 1, 1, 2]), "parent_fetch_id": None,
            "read_at": "2026-12-01T00:00:00Z", "parser": "channel-parser/6", "input_fetch_id": rng.choice(FETCHES),
            "final_url": url, "outcome": rng.choice([D.OUTCOME_PARSED] * 4 + [D.OUTCOME_UNPARSEABLE]),
            "format": rng.choice(["rss", "sitemap_index", "html_listing"]), "problems": [], "body_sha256": None, "entries": 3}


def random_event(rng: random.Random) -> dict[str, Any]:
    channel, fetch, run = rng.choice(CHANNELS), rng.choice(FETCHES), rng.choice(RUNS)
    relation = rng.choice(["item"] * 6 + ["child_document"] * 3 + ["next_page"])
    position = rng.randrange(25)
    url = f"https://x.test/artículo/{rng.randrange(60)}" if relation == "item" else rng.choice(SITEMAPS)
    hints: dict[str, str] = {}
    if rng.random() < 0.7:
        hints["lastmod"] = rng.choice(["2026-12-01T00:00:00+00:00", "2026-12-02", " 2026-12-03 ", ""])
    if rng.random() < 0.5:
        hints["published"] = "Thu, 08 Oct 2026 13:22:00 GMT"
        hints["title"] = "Cuál es el estado de salud — ñandú"
    return {"event_id": D.event_id(channel, fetch, position, url), "run_id": run, "channel_id": channel, "outlet_id": "o",
            "input_fetch_id": fetch, "position": position, "relation": relation, "observed_url": url, "resolved_url": url,
            "hints": hints, "problem": rng.choice([None] * 7 + ["off_origin", "candidate_budget_exhausted", "invalid_url"]),
            "url_key": url if relation == "item" else None,
            "candidate_id": f"o:cand:{rng.randrange(30):04d}" if relation == "item" and rng.random() < 0.8 else None,
            "discovered_at": "2026-12-01T00:00:00.000000Z", "parser": "channel-parser/6"}


def apply_random_operations(tables: Any, rng: random.Random, count: int) -> None:
    for _ in range(count):
        kind = rng.random()
        if kind < 0.15:
            tables.add_input(random_input(rng))
        elif kind < 0.8:
            event = random_event(rng)
            tables.add_event(event)
            if rng.random() < 0.15:
                tables.add_event(event)                                   # the same event again: a repeated append is refused
        else:
            identifier = f"o:cand:{rng.randrange(30):04d}"
            first = tables.first_event_of(identifier)
            if first is not None:
                tables.add_candidate(D.candidate_from_event(first))


def assert_same_answers(new: D.DiscoveryTables, old: LegacyTables) -> None:
    """Every public query of the class, and the module functions that read it."""
    assert len(new.events) == len(old.events)
    assert list(new.events) == list(old.events)                                 # keys, in file order
    assert list(new.events.values()) == list(old.events.values())
    assert list(new.events.items()) == list(old.events.items())
    assert dict(new.events.items()) == old.events
    for key, row in old.events.items():
        assert key in new.events and new.events[key] == row and new.events.get(key) == row
    for key in ("de1:" + "0" * 32, "de1:" + "A" * 32, "other", None, 7):
        assert (key in new.events) == (key in old.events) and new.events.get(key) == old.events.get(key)
        if key not in old.events:
            with pytest.raises(KeyError):
                new.events[key]
    assert new.inputs == old.inputs
    assert new.candidates == old.candidates
    assert list(new.candidates) == list(old.candidates)
    assert list(new._first_event.items()) == list(old._first_event.items())
    for number in range(32):
        identifier = f"o:cand:{number:04d}"
        assert new.first_event_of(identifier) == old.first_event_of(identifier)
    for start in (0, 1, 5, len(old.events) - 1, len(old.events), len(old.events) + 3):
        assert list(new.events_from(start)) == list(old.events_from(start))
    for channel in CHANNELS + ["o:ch:none"]:
        for before in (None, *RUNS):
            expected = legacy_read_unchanged(old, channel, before_run=before)
            got = D.read_unchanged(new, channel, before_run=before)
            assert got == expected and list(got.items()) == list(expected.items())


def build_pair(tmp_path: Path, seed: int, operations: int) -> tuple[D.DiscoveryTables, LegacyTables, Path, Path]:
    one, two = tmp_path / f"new-{seed}" / "discovery", tmp_path / f"old-{seed}" / "discovery"
    new, old = D.DiscoveryTables(one), LegacyTables(two)
    apply_random_operations(new, random.Random(seed), operations)
    apply_random_operations(old, random.Random(seed), operations)
    return new, old, one, two


# --- equivalence over random sequences --------------------------------------------------------------------------------


@pytest.mark.parametrize("seed", range(8))
def test_every_query_answers_as_the_tables_held_in_memory_did(tmp_path, seed):
    new, old, one, two = build_pair(tmp_path, seed, 150)
    assert (one / "events.jsonl").read_bytes() == (two / "events.jsonl").read_bytes()          # the same evidence is written
    assert (one / "inputs.jsonl").read_bytes() == (two / "inputs.jsonl").read_bytes()
    assert (one / "candidates.jsonl").read_bytes() == (two / "candidates.jsonl").read_bytes()
    assert_same_answers(new, old)
    assert_same_answers(D.DiscoveryTables(one), LegacyTables(two))                             # and after a restart


@pytest.mark.parametrize("seed", range(4))
def test_queries_agree_after_every_batch_and_a_restart_in_between(tmp_path, seed):
    rng_new, rng_old = random.Random(seed), random.Random(seed)
    one, two = tmp_path / "new" / "discovery", tmp_path / "old" / "discovery"
    new, old = D.DiscoveryTables(one), LegacyTables(two)
    for _ in range(5):
        apply_random_operations(new, rng_new, 30)
        apply_random_operations(old, rng_old, 30)
        assert_same_answers(new, old)
        new, old = D.DiscoveryTables(one), LegacyTables(two)                                    # a crash: only the files survive
        assert_same_answers(new, old)


def test_the_date_index_follows_the_growing_table_as_it_did(tmp_path):
    new, old, *_ = build_pair(tmp_path, 3, 0)
    index_new, index_old = QI.DateIndex(), QI.DateIndex()
    rng_new, rng_old = random.Random(11), random.Random(11)
    for _ in range(6):
        apply_random_operations(new, rng_new, 40)
        apply_random_operations(old, rng_old, 40)
        index_new.update(new)
        index_old.update(old)
        assert (index_new.published, index_new.modified, index_new.feed) == (index_old.published, index_old.modified, index_old.feed)
        assert index_new._read == index_old._read == len(old.events)


# --- the same files are refused for the same reason, in the same order -------------------------------------------------


def mutate(rng: random.Random, data: bytes) -> bytes:
    lines = data.split(b"\n")[:-1]
    kind = rng.choice(["flip", "drop", "duplicate", "swap", "truncate", "garbage_tail", "blank", "garbage_line", "schema", "flip_last", "nonjson"])
    index = rng.randrange(len(lines))
    if kind == "flip":                                                                         # same size, one byte changed
        position = rng.randrange(len(lines[index]))
        lines[index] = lines[index][:position] + bytes([lines[index][position] ^ 0x01]) + lines[index][position + 1:]
    elif kind == "flip_last":
        lines[-1] = lines[-1].replace(b"o:cand", b"o:cond", 1) if b"o:cand" in lines[-1] else lines[-1][:-2] + b"X}"
    elif kind == "drop":
        del lines[index]
    elif kind == "duplicate":
        lines.insert(index, lines[index])
    elif kind == "swap" and len(lines) > 1:
        other = rng.randrange(len(lines))
        lines[index], lines[other] = lines[other], lines[index]
    elif kind == "truncate":
        return b"\n".join(lines)[: rng.randrange(1, len(data))]
    elif kind == "garbage_tail":
        return data + b'{"schema": "x'
    elif kind == "blank":
        lines.insert(index, b"")
    elif kind == "garbage_line":
        lines.insert(index, b"\xff\xfe not json")
    elif kind == "nonjson":
        lines.insert(index, b"[1, 2]")
    elif kind == "schema":
        lines[index] = lines[index].replace(b"coprepan-discovery-event/v2", b"coprepan-discovery-event/v1")
    return b"\n".join(lines) + b"\n"


def outcome(factory) -> tuple[str, Any]:
    try:
        return "ok", factory()
    except Exception as error:                      # the type and the message are what a caller (and a person) sees
        return "raised", (type(error).__name__, str(error))


@pytest.mark.parametrize("seed", range(40))
def test_a_damaged_event_file_is_refused_as_before_or_read_as_before(tmp_path, seed):
    rng = random.Random(1000 + seed)
    _, _, one, two = build_pair(tmp_path, seed, 60)
    damaged = mutate(rng, (one / "events.jsonl").read_bytes())
    (one / "events.jsonl").write_bytes(damaged)
    (two / "events.jsonl").write_bytes(damaged)
    new, old = outcome(lambda: D.DiscoveryTables(one)), outcome(lambda: LegacyTables(two))
    assert new[0] == old[0]
    if new[0] == "raised":
        assert new[1] == old[1]
    else:
        assert_same_answers(new[1], old[1])


@pytest.mark.parametrize("name", ["inputs", "candidates"])
def test_a_torn_or_damaged_sibling_table_is_refused_as_before(tmp_path, name):
    _, _, one, two = build_pair(tmp_path, 5, 80)
    for folder in (one, two):
        with open(folder / f"{name}.jsonl", "ab") as handle:
            handle.write(b'{"schema": "torn')
    new, old = outcome(lambda: D.DiscoveryTables(one)), outcome(lambda: LegacyTables(two))
    assert new == old and new[0] == "raised" and new[1][0] == "TornTail"


def raw_chained_line(previous_line: bytes | None, row: dict[str, Any]) -> bytes:
    written = {**row, "schema": D.EVENT_SCHEMA, CHAIN_FIELD: sha256_bytes(previous_line) if previous_line else None}
    return jsonl.line_json(written)


def event_file(folder: Path, rows: list[dict[str, Any]]) -> None:
    folder.mkdir(parents=True)
    lines: list[bytes] = []
    for row in rows:
        lines.append(raw_chained_line(lines[-1] if lines else None, row))
    (folder / "events.jsonl").write_bytes(b"".join(lines))


def test_two_different_rows_of_one_event_id_are_refused_and_a_broken_chain_comes_first(tmp_path):
    rng = random.Random(1)
    first, second, third = random_event(rng), random_event(rng), random_event(rng)
    clash = {**second, "event_id": first["event_id"]}
    event_file(tmp_path / "a" / "discovery", [first, clash, third])
    new, old = outcome(lambda: D.DiscoveryTables(tmp_path / "a" / "discovery")), outcome(lambda: LegacyTables(tmp_path / "a" / "discovery"))
    assert new == old and new[1][0] == "JsonlError" and "two different rows" in new[1][1]
    # the same clash, and a row further down whose chain is wrong: the chain is what is reported
    lines = (tmp_path / "a" / "discovery" / "events.jsonl").read_bytes().split(b"\n")[:-1]
    lines.append(jsonl.line_json({**third, "event_id": "de1:" + "1" * 32, "schema": D.EVENT_SCHEMA, CHAIN_FIELD: "0" * 64}).rstrip(b"\n"))
    (tmp_path / "b" / "discovery").mkdir(parents=True)
    (tmp_path / "b" / "discovery" / "events.jsonl").write_bytes(b"\n".join(lines) + b"\n")
    new, old = outcome(lambda: D.DiscoveryTables(tmp_path / "b" / "discovery")), outcome(lambda: LegacyTables(tmp_path / "b" / "discovery"))
    assert new == old and new[1][0] == "ChainBroken"


def test_a_row_without_an_event_id_or_a_candidate_id_fails_as_before(tmp_path):
    rng = random.Random(2)
    good, bad = random_event(rng), random_event(rng)
    for label, field_name in (("no_event_id", "event_id"), ("no_candidate", "candidate_id")):
        broken = {key: value for key, value in bad.items() if key != field_name}
        event_file(tmp_path / label / "discovery", [good, broken, random_event(rng)])
        new = outcome(lambda: D.DiscoveryTables(tmp_path / label / "discovery"))
        old = outcome(lambda: LegacyTables(tmp_path / label / "discovery"))
        assert new == old and new[0] == "raised" and new[1][0] == "KeyError"


def test_read_chained_is_the_function_it_was(tmp_path):
    rng = random.Random(5)
    folder = tmp_path / "chain"
    table = D.DiscoveryTables(folder)
    apply_random_operations(table, rng, 120)
    path = folder / "events.jsonl"
    good = path.read_bytes()
    assert jsonl.read_chained(path, D.EVENT_SCHEMA) == legacy_read_chained(path, D.EVENT_SCHEMA)
    assert jsonl.read_chained(tmp_path / "missing.jsonl", D.EVENT_SCHEMA) == [] == legacy_read_chained(tmp_path / "missing.jsonl", D.EVENT_SCHEMA)
    for index in range(30):
        path.write_bytes(mutate(random.Random(index), good))
        assert outcome(lambda: jsonl.read_chained(path, D.EVENT_SCHEMA)) == outcome(lambda: legacy_read_chained(path, D.EVENT_SCHEMA))
    path.write_bytes(b"")
    assert jsonl.read_chained(path, D.EVENT_SCHEMA) == []


# --- reading the tables again after a failed call ----------------------------------------------------------------------


def workspace_of(root: Path):
    return type("Workspace", (), {"root": root})()


def test_tables_that_are_what_is_on_disk_are_kept_and_nothing_else(tmp_path):
    root = tmp_path / "ws"
    workspace = workspace_of(root)
    tables = H.discovery_tables(workspace)
    assert tables.current()                                            # empty files: nothing to read again
    apply_random_operations(tables, random.Random(3), 80)
    assert tables.current() and H.reloaded_discovery_tables(workspace, tables) is tables
    restarted = H.discovery_tables(workspace)
    assert restarted.current() and H.reloaded_discovery_tables(workspace, restarted) is restarted
    assert H.reloaded_discovery_tables(workspace, None) is not tables                      # nothing held: read
    other = workspace_of(tmp_path / "elsewhere")
    assert H.reloaded_discovery_tables(other, tables) is not tables                         # held for another workspace: read
    assert list(H.reloaded_discovery_tables(workspace, tables).events.values()) == list(tables.events.values())


@pytest.mark.parametrize("what", ["foreign_event", "foreign_input", "foreign_candidate", "torn_events", "torn_inputs", "torn_candidates",
                                  "last_line_rewritten", "middle_rewritten", "truncated"])
def test_a_foreign_torn_or_rewritten_table_is_read_again_and_found_as_before(tmp_path, what):
    root = tmp_path / "ws"
    workspace = workspace_of(root)
    tables = H.discovery_tables(workspace)
    apply_random_operations(tables, random.Random(4), 80)
    directory = root / "discovery"
    assert tables.current()
    if what == "foreign_event":
        jsonl.append_chained(directory / "events.jsonl", D.EVENT_SCHEMA, random_event(random.Random(99)))
    elif what == "foreign_input":
        jsonl.append_chained(directory / "inputs.jsonl", D.INPUT_SCHEMA, random_input(random.Random(98)))
    elif what == "foreign_candidate":
        jsonl.append_row(directory / "candidates.jsonl", D.CANDIDATE_SCHEMA, {"candidate_id": "o:cand:foreign"})
    elif what.startswith("torn_"):
        with open(directory / f"{what[5:]}.jsonl", "ab") as handle:
            handle.write(b'{"schema": "torn')
    elif what == "last_line_rewritten":
        path = directory / "events.jsonl"
        data = path.read_bytes()
        path.write_bytes(data[:-3] + b"X}\n")                              # the same size, another last line
    elif what == "middle_rewritten":
        path = directory / "events.jsonl"
        data = bytearray(path.read_bytes())
        data[len(data) // 2] ^= 0x01                                        # the same size, one byte in the middle
        path.write_bytes(bytes(data))
    elif what == "truncated":
        path = directory / "events.jsonl"
        path.write_bytes(path.read_bytes()[:-40])
    assert not tables.current()
    again = outcome(lambda: H.reloaded_discovery_tables(workspace, tables))
    full = outcome(lambda: H.discovery_tables(workspace))
    assert again[0] == full[0]
    if again[0] == "raised":
        assert again[1] == full[1]
        if what in ("torn_events", "torn_inputs", "torn_candidates", "truncated"):
            assert again[1][0] in ("TornTail", "JsonlError", "ChainBroken")
        if what.startswith("torn_"):
            assert again[1][0] == "TornTail"
    else:
        assert again[1] is not tables and list(again[1].events.values()) == list(full[1].events.values())


def test_a_call_that_failed_after_writing_leaves_tables_that_are_read_again(tmp_path, monkeypatch):
    root = tmp_path / "ws"
    workspace = workspace_of(root)
    tables = H.discovery_tables(workspace)
    apply_random_operations(tables, random.Random(6), 40)
    real = D.append_chained_at

    def write_then_fail(*args, **kwargs):
        real(*args, **kwargs)
        raise OSError("the call failed after the line was on disk")
    monkeypatch.setattr(D, "append_chained_at", write_then_fail)
    event = random_event(random.Random(123))
    while event["event_id"] in tables.events:
        event = random_event(random.Random(len(tables.events) + 500))
    with pytest.raises(OSError):
        tables.add_event(event)
    monkeypatch.undo()
    assert not tables.current()                                         # the file holds a row the object does not
    healed = H.reloaded_discovery_tables(workspace, tables)
    assert healed is not tables and event["event_id"] in healed.events and event["event_id"] not in tables.events


def test_appends_by_another_writer_make_the_object_inexact_for_good(tmp_path):
    root = tmp_path / "ws"
    workspace = workspace_of(root)
    tables = H.discovery_tables(workspace)
    apply_random_operations(tables, random.Random(8), 20)
    jsonl.append_chained(root / "discovery" / "inputs.jsonl", D.INPUT_SCHEMA, random_input(random.Random(77)))
    # this object appends after the foreign line: it does not know the line, so it can never again be taken for the file
    tables.add_input({**random_input(random.Random(78)), "input_fetch_id": "ft1:" + "f" * 64})
    assert not tables.current()


# --- memory -------------------------------------------------------------------------------------------------------------


def test_what_the_tables_hold_in_memory_is_a_fraction_of_the_file(tmp_path):
    folder = tmp_path / "big" / "discovery"
    rng = random.Random(7)
    folder.mkdir(parents=True)
    path = folder / "events.jsonl"
    previous: bytes | None = None
    with open(path, "wb") as handle:
        for number in range(20000):
            row = random_event(rng)
            row.update(event_id=f"de1:{number:032x}", observed_url=f"https://x.test/{number}/" + "slug-" * 12, resolved_url=f"https://x.test/{number}/" + "slug-" * 12,
                       candidate_id=f"o:cand:{number % 7000:04d}" if number % 5 else None)
            line = raw_chained_line(previous, row)
            handle.write(line)
            previous = line

    def measure(factory) -> tuple[int, int, Any]:
        gc.collect()
        tracemalloc.start()
        try:
            held = factory()
            current, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        return current, peak, held

    old_current, old_peak, old = measure(lambda: LegacyTables(folder))
    new_current, new_peak, new = measure(lambda: D.DiscoveryTables(folder))
    file_size = path.stat().st_size
    assert len(new.events) == len(old.events) == 20000
    assert new_current < 0.2 * old_current, (new_current, old_current)                  # what stays resident
    assert new_peak < 0.35 * old_peak, (new_peak, old_peak)                             # and what loading needs at most
    assert new_peak < file_size, (new_peak, file_size)                                  # less than the file itself
    assert new.first_event_of("o:cand:0001") == old.first_event_of("o:cand:0001")
