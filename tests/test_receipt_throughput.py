"""Throughput of the receipt path of intake-controller/6 (offline, no network).

The controller applies the preservation worker's receipts and derives the packs. It used to replay the whole ledger (and read the identity
tables, the label table and the target's manifest cache again) for every pack. Now one pass reads each of them once: ``Ledger.tracked``,
``core_pipeline.LedgerCache``, ``canary_driver.DerivationSession``. Shown here: the tracked view equals what the old scan gave; the cache
sees what another ledger object appends, refuses a torn tail, resyncs a cut file and finds a record changed behind its back at the periodic
verification; the new path leaves **byte-identical** results to the old one; it replays the ledger once per pass (not per pack); a time
budget, a crash in a derivation and a second run lose or change nothing.
"""

from __future__ import annotations

import json
import shutil
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from coprepan import acquisition, admission, canary_driver as D, core_pipeline as C, document_identity, extraction, intake as I
from coprepan import preservation_worker as W
from coprepan.acquisition import RecordedExchange
from coprepan.jsonl import CHAIN_FIELD
from coprepan.ledger import PRESERVATION, Ledger, LedgerError, LedgerTornTail
from test_canary_findings import OUTLET, WWW
from test_intake_async_preservation import sim  # noqa: F401
from test_intake_interleaved import PAGE, T0, Bench, plan_of, sites  # noqa: F401  (sites: the fixture)

PENDING = "PRESERVATION_PENDING"
AT = datetime(2026, 12, 19, 8, 0, 0, tzinfo=timezone.utc)


# --- the ledger's tracked view ---------------------------------------------------------------------------------------


def walk(ledger, subject, upto, *, pack_id="__none__", note=None):
    """Bring ``subject`` along the happy path as far as ``upto``; the transition into PENDING names ``pack_id`` (unless ``None``)."""
    for state in ("DISCOVERED", "FETCH_PLANNED", "FETCHED", "RAW_VERIFIED", PENDING, "RAW_PRESERVED"):
        details = {"note": note} if note and state == "DISCOVERED" else {}
        if state == PENDING and pack_id != "__none__" and pack_id is not None:
            details = {"pack_id": pack_id}
        ledger.transition(subject, state, at=AT, details=details)
        if state == upto:
            return


def old_tracked(ledger):
    """What ``pending_pack_ids`` computed before: a scan of the states and then of all the records."""
    pending = {subject for subject, held in ledger.states().items() if held == PENDING}
    named: dict[str, str | None] = {subject: None for subject in pending}
    for record in ledger.records():
        if record.subject in pending and record.new_state == PENDING and isinstance(record.details.get("pack_id"), str):
            named[record.subject] = record.details["pack_id"]
    return named


def build_ledger(path, **kwargs):
    ledger = Ledger(path, PRESERVATION, **kwargs)
    walk(ledger, "f1", PENDING, pack_id="pk1-x-20261201-000")
    walk(ledger, "f2", PENDING, pack_id="pk1-x-20261201-001")
    walk(ledger, "f3", "RAW_PRESERVED", pack_id="pk1-x-20261201-000")          # pending, then preserved: leaves the view
    walk(ledger, "f4", PENDING, pack_id=None)                                   # a pending transition that names no pack
    walk(ledger, "f5", "FETCHED")                                               # not pending at all
    ledger.transition("f6", "DISCOVERED", at=AT)
    return ledger


def test_tracked_equals_the_old_scan_after_replay_and_after_each_transition(tmp_path):
    path = tmp_path / "preservation.jsonl"
    ledger = Ledger(path, PRESERVATION, track_state=PENDING)
    assert ledger.tracked() == {}
    walk(ledger, "f1", PENDING, pack_id="pk1-x-20261201-000")
    assert ledger.tracked() == {"f1": "pk1-x-20261201-000"} == old_tracked(ledger)
    walk(ledger, "f2", PENDING, pack_id="pk1-x-20261201-001")
    walk(ledger, "f4", PENDING, pack_id=None)
    ledger.transition("f1", "RAW_PRESERVED", at=AT)                              # a subject that moves on leaves the view
    assert ledger.tracked() == {"f2": "pk1-x-20261201-001", "f4": None} == old_tracked(ledger)
    reopened = Ledger(path, PRESERVATION, track_state=PENDING)                  # a replay gives the same
    assert reopened.tracked() == ledger.tracked() == old_tracked(reopened)
    ledger.transition("f4", "RAW_PRESERVED", at=AT)
    assert "f4" not in ledger.tracked() and ledger.tracked() == old_tracked(ledger)


def test_a_full_mixed_ledger_tracks_exactly_the_pending_subjects(tmp_path):
    ledger = build_ledger(tmp_path / "l.jsonl", track_state=PENDING)
    assert ledger.tracked() == {"f1": "pk1-x-20261201-000", "f2": "pk1-x-20261201-001", "f4": None} == old_tracked(ledger)
    assert Ledger(ledger.path, PRESERVATION, track_state=PENDING).tracked() == ledger.tracked()


def test_a_ledger_opened_without_track_state_tracks_nothing(tmp_path):
    ledger = build_ledger(tmp_path / "l.jsonl")
    assert ledger.tracked() == {} and old_tracked(ledger) != {}
    assert Ledger(ledger.path, PRESERVATION).tracked() == {}


def test_tracked_returns_a_copy_the_caller_cannot_corrupt_the_view_with(tmp_path):
    ledger = build_ledger(tmp_path / "l.jsonl", track_state=PENDING)
    ledger.tracked().clear()
    assert len(ledger.tracked()) == 3


def test_refresh_keeps_the_tracked_view_current(tmp_path):
    path = tmp_path / "l.jsonl"
    mine = Ledger(path, PRESERVATION, track_state=PENDING)
    other = Ledger(path, PRESERVATION)
    walk(other, "f1", PENDING, pack_id="pk1-x-20261201-000")
    assert mine.tracked() == {} and mine.refresh() == 5
    assert mine.tracked() == {"f1": "pk1-x-20261201-000"}
    other = Ledger(path, PRESERVATION)
    other.transition("f1", "RAW_PRESERVED", at=AT)
    mine.refresh()
    assert mine.tracked() == {}


def make_packs(workspace, names):
    workspace.packs.mkdir(parents=True, exist_ok=True)
    for name in names:
        (workspace.packs / f"{name}.warc.gz").write_bytes(b"x")


def test_pending_pack_ids_gives_the_same_list_with_a_ledger_as_without_one(tmp_path):
    workspace = C.Workspace(tmp_path / "ws")
    ledger = Ledger(workspace.ledger_path, PRESERVATION, track_state=PENDING)
    walk(ledger, "f1", PENDING, pack_id="pk1-x-20261201-000")
    walk(ledger, "f2", PENDING, pack_id="pk1-x-20261201-001")
    walk(ledger, "f3", PENDING, pack_id="pk1-x-20261201-002")
    walk(ledger, "f3b", "RAW_PRESERVED", pack_id="pk1-x-20261201-003")
    make_packs(workspace, ["pk1-x-20261201-000", "pk1-x-20261201-001", "pk1-x-20261201-003"])      # -002 is named but not sealed here
    without = D.pending_pack_ids(workspace)
    assert without == ["pk1-x-20261201-000", "pk1-x-20261201-001"]
    assert D.pending_pack_ids(workspace, ledger=ledger) == without
    assert D.pending_pack_ids(workspace, ledger=workspace.ledger()) == without


def test_pending_pack_ids_does_not_trust_a_ledger_that_does_not_track_and_replays_afresh(tmp_path):
    workspace = C.Workspace(tmp_path / "ws")
    walk(Ledger(workspace.ledger_path, PRESERVATION), "f0", "FETCHED")
    stale = Ledger(workspace.ledger_path, PRESERVATION)                                               # opened before the pending transition
    walk(Ledger(workspace.ledger_path, PRESERVATION), "f1", PENDING, pack_id="pk1-x-20261201-000")
    make_packs(workspace, ["pk1-x-20261201-000"])
    assert stale.tracked() == {}                                                                      # it would answer []
    assert D.pending_pack_ids(workspace, ledger=stale) == ["pk1-x-20261201-000"]                      # but the fresh replay is used


# --- the cache -----------------------------------------------------------------------------------------------------------


class Ticker:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def cached(tmp_path, *, verify=600.0, records=True):
    workspace = C.Workspace(tmp_path / "ws")
    if records:
        walk(Ledger(workspace.ledger_path, PRESERVATION), "f0", PENDING, pack_id="pk1-x-20261201-000")
    ticker = Ticker()
    return workspace, C.LedgerCache(workspace, verify_every_seconds=verify, monotonic=ticker), ticker


def test_the_cache_reads_the_file_once_and_sees_what_another_ledger_object_appends(tmp_path):
    workspace, cache, _ = cached(tmp_path)
    assert len(cache.get()) == 5 and cache.replays == 1
    for k in range(25):
        other = workspace.ledger()
        other.transition(f"g{k}", "DISCOVERED", at=AT)
        got = cache.get()
        assert len(got) == 5 + k + 1 and got.state(f"g{k}") == "DISCOVERED"
    assert cache.replays == 1 and cache.resyncs == 0 and cache.refreshes >= 25
    assert cache.get() is cache.get()


def test_a_transition_made_through_the_cached_object_and_an_append_by_another_are_both_seen(tmp_path):
    workspace, cache, _ = cached(tmp_path)
    mine = cache.get()
    walk(mine, "m1", PENDING, pack_id="pk1-x-20261201-009")
    other = workspace.ledger()                                              # opened after, so it knows my records
    other.transition("g1", "DISCOVERED", at=AT)
    got = cache.get()
    assert got is mine and got.state("g1") == "DISCOVERED" and got.state("m1") == PENDING
    assert got.tracked() == {"f0": "pk1-x-20261201-000", "m1": "pk1-x-20261201-009"}
    mine.transition("g1", "FETCH_PLANNED", at=AT)                              # and it can go on writing
    assert workspace.ledger().state("g1") == "FETCH_PLANNED" and cache.replays == 1


def test_a_ledger_cut_back_to_an_earlier_line_is_resynced_and_the_shorter_ledger_is_read(tmp_path):
    workspace, cache, _ = cached(tmp_path)
    assert len(cache.get()) == 5
    lines = workspace.ledger_path.read_bytes().splitlines(keepends=True)
    workspace.ledger_path.write_bytes(b"".join(lines[:3]))                    # what recovery.repair leaves: complete lines only
    got = cache.get()
    assert cache.resyncs == 1 and len(got) == 3 and got.state("f0") == "FETCHED"
    assert cache.replays == 2
    workspace.ledger().transition("f0", "RAW_VERIFIED", at=AT)             # and the new view goes on from there
    assert cache.get().state("f0") == "RAW_VERIFIED" and cache.resyncs == 1


def test_a_torn_tail_is_raised_not_resynced(tmp_path):
    workspace, cache, _ = cached(tmp_path)
    cache.get()
    with open(workspace.ledger_path, "ab") as handle:
        handle.write(b'{"schema": "coprepan-ledger-rec')                      # an incomplete last line
    with pytest.raises(LedgerTornTail):
        cache.get()
    assert cache.resyncs == 0 and cache.replays == 1


def test_an_earlier_record_changed_in_place_is_not_seen_by_refresh_but_is_found_at_the_periodic_verification(tmp_path):
    workspace = C.Workspace(tmp_path / "ws")
    ledger = Ledger(workspace.ledger_path, PRESERVATION)
    ledger.transition("f0", "DISCOVERED", at=AT, details={"note": "aaaa"})
    walk(Ledger(workspace.ledger_path, PRESERVATION), "f1", PENDING, pack_id="pk1-x-20261201-000")
    ticker = Ticker()
    cache = C.LedgerCache(workspace, verify_every_seconds=600.0, monotonic=ticker)
    before = len(cache.get())
    data = workspace.ledger_path.read_bytes()
    workspace.ledger_path.write_bytes(data.replace(b"aaaa", b"aaab", 1))        # same length, earlier record
    assert workspace.ledger_path.stat().st_size == len(data)
    ticker.t = 599.0                                                           # before the verification: refresh sees no change
    assert len(cache.get()) == before and cache.replays == 1
    ticker.t = 601.0                                                           # past it: the whole file is replayed and the chain breaks
    with pytest.raises(LedgerError):
        cache.get()


def test_an_unchanged_file_passes_the_periodic_verification_and_costs_one_more_replay(tmp_path):
    workspace, cache, ticker = cached(tmp_path, verify=600.0)
    cache.get()
    assert cache.replays == 1
    ticker.t = 700.0
    got = cache.get()
    assert len(got) == 5 and cache.replays == 2 and cache.resyncs == 0
    cache.get()
    ticker.t = 800.0                                                           # 100 s after the verification: not due again
    cache.get()
    assert cache.replays == 2
    ticker.t = 1301.0
    cache.get()
    assert cache.replays == 3


def test_a_forgotten_cache_replays_again(tmp_path):
    workspace, cache, _ = cached(tmp_path)
    first = cache.get()
    cache.forget()
    assert cache.get() is not first and cache.replays == 2


# --- a workspace with packs, a worker and receipts ---------------------------------------------------------------------------


CHANNEL = b'<rss version="2.0"><channel><item><link>' + WWW.encode() + b'/seed0</link></item></channel></rss>'
WORKER_AT = T0 + timedelta(hours=1)
DAY = T0 - timedelta(days=20)


def make_bench(base):
    return Bench(Path(base), types.SimpleNamespace(port=1), types.SimpleNamespace(port=1), plan_of(controller=I.CONTROLLER_6))


def fix_clock(bench, at=WORKER_AT):
    bench.environment.clock = lambda: at


def exchange(url, at, body, **kwargs):
    return RecordedExchange(requested_url=f"{WWW}{url}", fetch_started_at=at, fetch_finished_at=at + timedelta(seconds=1), status=200,
                            response_headers=(("Content-Type", "text/html; charset=utf-8"),), body=body, channel_id=f"{OUTLET}:ch:rss_001", **kwargs)


def pack_specs():
    """Eight packs of one outlet: plain items; a pack with a channel document between two items; a second observation of an earlier URL
    with the same body (the same version) and one with another body (a new version)."""
    page = lambda n: PAGE.format(n=n).encode("utf-8")  # noqa: E731
    channel = dict(fetch_kind=acquisition.FETCH_KIND_CHANNEL_DOCUMENT)
    return [
        [("/seed0", page(0))], [("/seed1", page(1))],
        [("/seed2", page(2)), ("/rss.xml", CHANNEL, channel), ("/seed2b", page(22))],
        [("/seed3", page(3))],
        [("/seed0", page(0))],                       # the same document and version again
        [("/seed1", page(51))],                      # the same document, a new version
        [("/seed6", page(6))], [("/seed7", page(7))],
    ]


def seed_packs(bench, count=8, *, seal=True):
    """Packs recorded one by one on the same day (so one pack each), sealed and pending, handed over unless ``seal`` is false (left open)."""
    ids = []
    for k, spec in enumerate(pack_specs()[:count]):
        at = DAY + timedelta(days=k)                                  # one UTC day a pack: also open packs stay one each
        run = C.recorded_replay_run(at, [OUTLET], {"seed": k})
        exchanges = [exchange(url, at + timedelta(seconds=n), body, **(rest[0] if rest else {})) for n, (url, body, *rest) in enumerate(spec)]
        got = C.acquire_recorded(bench.workspace, bench.environment.registry, run, OUTLET, exchanges)
        acquisition.close_run(bench.workspace.root, run, finished_at=at, status="COMPLETED", counts={}, pack_ids=[], errors=[])
        for identifier in got["open_pack_ids"]:
            if seal:
                W.seal_for_worker(bench.workspace, [identifier], now=at)
            ids.append(identifier)
    return ids


def run_worker(bench, count):
    done = W.run_step(bench.workspace, lambda: bench.root, now=lambda: WORKER_AT, max_packs=50)
    assert len(done["receipted"]) == count and not done["refused"], done
    return done


def prepared(base, count=8):
    bench = make_bench(base)
    ids = seed_packs(bench, count)
    run_worker(bench, count)
    fix_clock(bench)
    return bench, ids


def twins(base, count=8):
    """Two workspaces that are byte for byte the same (the worker's receipts record its own measured seconds, so the second is a copy of the
    first and not a second run of the worker)."""
    first, ids = prepared(Path(base) / "a", count)
    shutil.copytree(Path(base) / "a", Path(base) / "b")
    second = make_bench(Path(base) / "b")
    fix_clock(second)
    same(snapshot(first), snapshot(second))
    return first, second, ids


def snapshot(bench):
    """Every file the receipt path writes, by path relative to the workspace: the ledger, the identity tables, the labels, the layer
    store, the applied receipts."""
    ws = bench.workspace
    out = {}
    for place in (ws.ledger_path, ws.identity, ws.layers, ws.root / "admission", W.worker_directory(ws) / "applied",
                  W.worker_directory(ws) / W.RECEIPTS):
        files = [place] if place.is_file() else sorted(p for p in place.rglob("*") if p.is_file()) if place.is_dir() else []
        for path in files:
            out[path.relative_to(ws.root).as_posix()] = path.read_bytes()
    return out


def sorted_lines(blob):
    """The rows of a chained table without their chain field, in a canonical order (the same rows written in another order)."""
    rows = [json.loads(line) for line in blob.splitlines()]
    return sorted(json.dumps({k: v for k, v in row.items() if k != CHAIN_FIELD}, sort_keys=True) for row in rows)


def same(left, right, *, unordered=()):
    assert sorted(left) == sorted(right), (sorted(set(left) ^ set(right)))
    for name in sorted(left):
        if name.endswith(tuple(unordered)):
            assert sorted_lines(left[name]) == sorted_lines(right[name]), name
        else:
            assert left[name] == right[name], f"{name} differs"


def old_style(bench):
    """What ``_derive_applied`` did before: a fresh replay for each chunk of receipts, and everything read again for every pack."""
    env, ws = bench.environment, bench.workspace
    while True:
        got = W.apply_receipts(ws, now=env.clock(), limit=I.APPLY_CHUNK)
        if not (got["preserved"] or got["rejected"] or got["already"]):
            return
        for identifier, result in got["preserved"].items():
            D._derive(ws, env.registry, env.read_root or env.preservation_root, {identifier: result}, extraction.BASELINE, env.clock)


def test_the_new_path_leaves_byte_identical_results_to_the_old_one(tmp_path):
    old, new, ids = twins(tmp_path)
    assert len(ids) >= 6
    kinds = {r["fetch_kind"] for r in D.fetch_records(old.workspace)}
    assert acquisition.FETCH_KIND_CHANNEL_DOCUMENT in kinds and acquisition.FETCH_KIND_ITEM in kinds
    same(snapshot(old), snapshot(new))                                                  # before: the same inputs, the same receipts

    old_style(old)
    state = {}
    done = I._apply_and_derive(new.environment, state)
    assert sorted(done["applied"]) == sorted(ids) and not state.get("derive_errors") and not state.get("derive_backlog")

    a, b = snapshot(old), snapshot(new)
    assert any(name.startswith("identity/") for name in a) and any(name.startswith("layers/") for name in a)
    assert "admission/labels.jsonl" in a and any(name.startswith("work/preservation_worker/applied/") for name in a)
    assert len(a["ledgers/preservation.jsonl"].splitlines()) == len(b["ledgers/preservation.jsonl"].splitlines())
    same(a, b)
    assert old.workspace.ledger().states() == new.workspace.ledger().states()
    assert D.pending_pack_ids(new.workspace) == [] and not set(new.workspace.ledger().states().values()) - {"RAW_PRESERVED"}


# --- fewer replays ------------------------------------------------------------------------------------------------------------


class Counting:
    def __init__(self, monkeypatch):
        self.ledgers = self.tables = self.labels = 0
        self.paused = False
        real_init, real_tables, real_label_table = Ledger.__init__, document_identity.IdentityTables.__init__, admission.label_table

        def ledger_init(me, *args, **kwargs):
            self.ledgers += 0 if self.paused else 1
            return real_init(me, *args, **kwargs)

        def tables_init(me, *args, **kwargs):
            self.tables += 0 if self.paused else 1
            return real_tables(me, *args, **kwargs)

        def label_table(*args, **kwargs):
            self.labels += 0 if self.paused else 1
            return real_label_table(*args, **kwargs)

        monkeypatch.setattr(Ledger, "__init__", ledger_init)
        monkeypatch.setattr(document_identity.IdentityTables, "__init__", tables_init)
        monkeypatch.setattr(admission, "label_table", label_table)

    def reset(self):
        self.ledgers = self.tables = self.labels = 0


def test_one_pass_that_seals_hands_over_applies_and_derives_eight_packs_replays_the_ledger_at_most_twice(tmp_path, monkeypatch):
    n = 8
    bench = make_bench(tmp_path / "new")
    ids = seed_packs(bench, n, seal=False)                                                # open packs: the pass seals and hands over
    fix_clock(bench)
    env = bench.environment
    env.ledger_cache = C.LedgerCache(bench.workspace, monotonic=Ticker())
    counting = Counting(monkeypatch)
    real_reconcile = W.reconcile

    def reconcile_then_worker(*args, **kwargs):
        got = real_reconcile(*args, **kwargs)
        counting.paused = True                                                            # the worker is another process: not counted
        try:
            run_worker(bench, n)
        finally:
            counting.paused = False
        return got

    monkeypatch.setattr(W, "reconcile", reconcile_then_worker)
    state = {}
    waiting = I._worker_pass(env, state, [OUTLET])
    assert waiting == set() and state["worker_pass"]["applied"] == n and not state.get("derive_errors") and not state.get("derive_backlog")
    assert D.pending_pack_ids(bench.workspace) == [] and sorted(p.name[:-len(".warc.gz")] for p in bench.workspace.packs.glob("*.warc.gz")) == sorted(ids)
    assert counting.ledgers <= 2, f"{counting.ledgers} ledger replays for {n} packs (the cache's one and at most one more)"
    assert env.ledger_cache.replays == 1
    assert counting.tables <= 1 and counting.labels <= 1, (counting.tables, counting.labels)

    old, _ = prepared(tmp_path / "old", n)
    counting.reset()
    old_style(old)
    assert counting.ledgers >= n, f"the old style replayed {counting.ledgers} times for {n} packs"
    assert counting.tables >= n and counting.labels >= n


def test_a_pass_with_nothing_waiting_replays_nothing_and_reads_no_table(tmp_path, monkeypatch):
    bench, _ = prepared(tmp_path / "new")
    env = bench.environment
    env.ledger_cache = C.LedgerCache(bench.workspace, monotonic=Ticker())
    state = {}
    assert I._worker_pass(env, state, [OUTLET]) == set()
    assert state["worker_pass"]["applied"] == 8
    counting = Counting(monkeypatch)
    again = {"derive_backlog": []}
    assert I._worker_pass(env, again, [OUTLET]) == set()
    assert (counting.ledgers, counting.tables, counting.labels) == (0, 0, 0), (counting.ledgers, counting.tables, counting.labels)
    assert again["worker_pass"]["applied"] == 0 and again["worker_pass"]["derived_late"] == 0
    before = snapshot(bench)
    out = I._apply_and_derive(env, {})
    assert out["applied"] == [] and (counting.ledgers, counting.tables, counting.labels) == (0, 0, 0)
    same(before, snapshot(bench))


# --- the budget, a crash, a second run --------------------------------------------------------------------------------------------


class StepClock:
    """Constant until told: a derivation takes ``step`` seconds of it."""

    def __init__(self, at=WORKER_AT):
        self.now = at

    def __call__(self):
        return self.now


def timed_derive(monkeypatch, clock, seconds=10):
    real = D._derive

    def derive(*args, **kwargs):
        got = real(*args, **kwargs)
        clock.now += timedelta(seconds=seconds)
        return got

    monkeypatch.setattr(D, "_derive", derive)


def test_a_small_budget_leaves_the_packs_not_reached_on_the_backlog_and_a_second_call_finishes_them(tmp_path, monkeypatch):
    reference, bounded, ids = twins(tmp_path)
    clock = StepClock()
    timed_derive(monkeypatch, clock)
    reference.environment.clock = clock
    I._apply_and_derive(reference.environment, {})                                       # one call, no budget (the clock steps 10 s per pack)

    clock = StepClock()
    timed_derive(monkeypatch, clock)
    bounded.environment.clock = clock
    state = {}
    first = I._apply_and_derive(bounded.environment, state, max_seconds=25)
    assert 0 < len(first["applied"]) < len(ids) and len(first["applied"]) == 3, first["applied"]           # 10, 20, 30 s: then it is spent
    assert sorted(state["derive_backlog"]) == sorted(set(ids) - set(first["applied"])) and sorted(first["derive_failed"]) == state["derive_backlog"]
    assert not state.get("derive_errors"), state.get("derive_errors")                       # not reached is not an error
    assert not set(bounded.workspace.ledger().states().values()) - {"RAW_PRESERVED"}      # all applied, not all derived

    second = I._apply_and_derive(bounded.environment, state)
    assert state["derive_backlog"] == [] and sorted(second["derived_late"]) == sorted(set(ids) - set(first["applied"]))
    assert not state.get("derive_errors")
    same(snapshot(reference), snapshot(bounded))


def test_a_crash_in_one_derivation_puts_the_pack_on_the_backlog_resets_the_session_and_a_second_pass_finishes(tmp_path, monkeypatch):
    reference, crashed, ids = twins(tmp_path)
    I._apply_and_derive(reference.environment, {})

    victim = sorted(ids)[2]                                                               # the pack with the channel document
    failures, resets = [], []
    real_identify, real_reset = C.identify_and_extract, D.DerivationSession.reset_after_failure

    def identify(*args, **kwargs):
        got = real_identify(*args, **kwargs)                                              # the identity is assigned, and then the crash
        if kwargs.get("identifier") == victim and not failures:
            failures.append(victim)
            raise OSError("the share went away")
        return got

    def reset(self):
        resets.append(1)
        return real_reset(self)

    monkeypatch.setattr(C, "identify_and_extract", identify)
    monkeypatch.setattr(D.DerivationSession, "reset_after_failure", reset)
    state = {}
    first = I._apply_and_derive(crashed.environment, state)
    assert failures == [victim] and state["derive_backlog"] == [victim] and first["derive_failed"] == [victim]
    assert [e["pack_id"] for e in state["derive_errors"]] == [victim] and "OSError" in state["derive_errors"][0]["error"]
    assert sorted(first["applied"]) == sorted(set(ids) - {victim}) and resets == [1]
    assert len(crashed.workspace.ledger().states()) == len(reference.workspace.ledger().states())

    second = I._apply_and_derive(crashed.environment, state)
    assert state["derive_backlog"] == [] and second["derived_late"] == [victim]
    a, b = snapshot(reference), snapshot(crashed)
    same(a, b, unordered=("admission/labels.jsonl",))                                    # the labels of the late pack come last: the same lines
    assert len(a["admission/labels.jsonl"].splitlines()) == len(b["admission/labels.jsonl"].splitlines())


def test_running_the_apply_and_derive_twice_changes_nothing_the_second_time(tmp_path):
    bench, ids = prepared(tmp_path / "ws")
    state = {}
    first = I._apply_and_derive(bench.environment, state)
    assert sorted(first["applied"]) == sorted(ids)
    before, records = snapshot(bench), len(bench.workspace.ledger())
    second = I._apply_and_derive(bench.environment, state)
    assert second["applied"] == [] and second["rejected"] == {} and second["already"] == [] and second["derived_late"] == []
    same(before, snapshot(bench))
    assert len(bench.workspace.ledger()) == records


def test_a_session_derivation_twice_over_the_same_packs_is_idempotent(tmp_path):
    """The derive of a pack already derived (a backlog entry that was in fact done) writes nothing new."""
    bench, ids = prepared(tmp_path / "ws")
    state = {}
    I._apply_and_derive(bench.environment, state)
    before = snapshot(bench)
    state["derive_backlog"] = sorted(ids)
    again = I._apply_and_derive(bench.environment, state)
    assert state["derive_backlog"] == [] and sorted(again["derived_late"]) == sorted(ids)
    same(before, snapshot(bench))


# --- the controller, end to end ----------------------------------------------------------------------------------------------------


def test_a_six_run_with_a_backlog_of_six_packs_and_a_live_worker_finishes_with_a_cheap_ledger(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=True)
    s.seed(6)
    state = s.b.run()
    assert s.pending() == [], s.pending()
    assert not state.get("derive_errors") and not state.get("derive_backlog"), (state.get("derive_errors"), state.get("derive_backlog"))
    assert not s.states() - {"RAW_PRESERVED", "FETCH_FAILED"}
    cache = s.b.environment.ledger_cache
    assert cache is not None and cache.replays <= 3, f"{cache.replays} replays of the ledger in one run"
    assert state["pre_cycle_seconds"] and max(state["pre_cycle_seconds"].values()) <= I.PRE_CYCLE_SECONDS
    assert s.controller_promotions == 0 and s.worker_promotions >= 12


# --- the measuring tool --------------------------------------------------------------------------------------------------------------


def test_the_measuring_tool_grows_a_ledger_validly_and_refuses_a_work_directory_inside_the_source(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location("measure_receipt_throughput", Path(__file__).resolve().parents[1] / "scripts" / "measure_receipt_throughput.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    path = tmp_path / "preservation.jsonl"
    ledger = build_ledger(path)
    records = len(ledger)
    grown = tool.grow_ledger(path, records * 3, Path(__file__).resolve().parents[1] / "src")
    reopened = Ledger(path, PRESERVATION, track_state=PENDING)          # the real replay: chain, schema and machine are checked
    assert len(reopened) == grown >= records * 3 and reopened.tracked().keys() >= ledger.tracked().keys()
    with pytest.raises(SystemExit):
        tool.prepare(tmp_path, tmp_path / "inside", 1, 1, Path(__file__).resolve().parents[1] / "src")


# --- the pacing waits do the local work -------------------------------------------------------------------------------------------


class Waits:
    """An environment for ``pause``: a clock that only the sleeps move, and a record of what ran and when."""

    def __init__(self, idle_work=True):
        self.now, self.slept, self.worked = T0, [], []
        self.clock = lambda: self.now
        self.idle_work = (lambda until: self.worked.append((self.now, until))) if idle_work else None

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += timedelta(seconds=seconds)


def test_a_wait_is_a_plain_sleep_when_no_idle_work_is_set():
    env = Waits(idle_work=False)
    I.pause(env, 7.5)
    assert env.slept == [7.5] and env.worked == []


def test_a_long_wait_does_the_work_until_one_second_before_its_end_and_sleeps_only_the_rest():
    env = Waits()
    I.pause(env, 5.0)
    (began, until), = env.worked
    assert until == T0 + timedelta(seconds=5.0 - I.IDLE_WORK_MARGIN_SECONDS)
    assert env.slept == [5.0]                                         # the work took no time on this clock: the whole wait is still slept
    env = Waits()
    env.idle_work = lambda until: setattr(env, "now", env.now + timedelta(seconds=3.0))      # the work used 3 s of a 5 s wait
    I.pause(env, 5.0)
    assert env.slept == [2.0] and env.now == T0 + timedelta(seconds=5.0)       # the wait ends when it would have ended


def test_a_wait_that_the_work_overran_is_not_slept_at_all_and_a_short_wait_does_no_work():
    env = Waits()
    env.idle_work = lambda until: setattr(env, "now", env.now + timedelta(seconds=6.0))      # one pack past the margin and past the wait
    I.pause(env, 5.0)
    assert env.slept == []
    env = Waits()
    I.pause(env, I.IDLE_WORK_MIN_SECONDS - 0.5)
    assert env.worked == [] and env.slept == [I.IDLE_WORK_MIN_SECONDS - 0.5]


def test_the_idle_work_applies_and_derives_the_receipts_that_stand_and_leaves_what_a_plain_pass_leaves(tmp_path):
    bench, reference, ids = twins(tmp_path)
    state = {}
    I._make_idle_work(bench.environment, state)(bench.environment.clock() + timedelta(hours=1))
    assert state["idle_work"]["applied"] == len(ids) and state["idle_work"]["calls"] == 1
    I._apply_and_derive(reference.environment, {})
    same(snapshot(bench), snapshot(reference))                           # the result is the one of the pass the cycle's start makes
    I._make_idle_work(bench.environment, state)(bench.environment.clock() + timedelta(hours=1))   # nothing stands: nothing changes, nothing is counted
    assert state["idle_work"]["calls"] == 1


def test_the_idle_work_does_nothing_when_its_time_is_already_over(tmp_path):
    bench, ids = prepared(tmp_path / "a")
    before = snapshot(bench)
    state = {}
    I._make_idle_work(bench.environment, state)(bench.environment.clock() - timedelta(seconds=1))
    same(before, snapshot(bench))


def test_a_cycle_of_the_six_sets_the_idle_work_and_ends_clean_with_the_waits_used(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=True)
    s.seed(6)
    state = s.b.run()
    assert s.b.environment.idle_work is not None
    assert s.pending() == [] and not state.get("derive_errors") and not state.get("derive_backlog")
    assert not s.states() - {"RAW_PRESERVED", "FETCH_FAILED"}
    assert s.controller_promotions == 0


def test_the_older_controllers_never_set_the_idle_work(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_5, worker=False)
    s.seed(2, hand_over=False)
    s.b.run()
    assert s.b.environment.idle_work is None
