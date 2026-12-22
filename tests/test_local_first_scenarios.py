"""CPD-0068, the end-to-end qualification of local-first resilience against outages of the preservation share (offline, virtual time).

Everything here runs the *real* machinery with the share switched down and up on the virtual clock: the controller
(``intake.run`` / ``drain`` / ``finalize``), the worker (``preservation_worker.run_step``), the real ledger, pack, receipt and spool code,
the local units (``intake_adaptive.publish_units``) and the scientific admission (``scientific_processing.unit_admissions`` / ``plan`` /
``exportable``). Only two things are not real: the disk (a test's volumes lie on one device, so ``local_first.independent_volumes`` is told
they differ -- except in S10, which shows what happens when they do not) and the NLP model (``process_document`` is a row maker).

S1  an outage before the start          S6  repeated outages, also during the catch-up
S2  an outage during the acquisition    S7  an idempotent catch-up (nothing changes once everything is preserved)
S3  a restart with pending packs        S8  a spool record stranded by an inline preservation
S4  local processing during the outage  S9  the disarm does not wait for the share
S5  the reconnection                    S10 one copy only: nothing is weakened

The harness is ``test_intake_async_preservation.Sim`` (the controller's bench and a worker that lives in virtual time, each promotion 15 s):
the share is "down" for whoever asks while ``share_down(virtual time)`` holds.
"""

from __future__ import annotations

import collections
import dataclasses
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from coprepan import canary_driver as D, exchange as X, intake as I, intake_adaptive as IA, local_first, outage_spool, preservation, preservation_worker as W
from coprepan import resource_policy as R, scientific_processing as SP, storage_roots as S
from coprepan.canonical import record_json
from coprepan.validation_holdout import HoldoutRuns
from test_canary_findings import OTHER_WWW, WWW
from test_intake_async_preservation import Sim
from test_intake_interleaved import T0, Bench, sites  # noqa: F401  (sites: the fixture)
from test_intake_operator import PLAN_PATH, git, states, tool, world  # noqa: F401  (world: the fixture)
from test_local_first_science import SCOPE, fake_rows
from test_quarter_intake import Killed, serve

REPO = Path(__file__).resolve().parents[1]
INTAKE = "in3-test"
AUTH = "DIA-x"
CYCLE = 1200                                                    # seconds; three cycles make an intake of 60 minutes
SPOOL_POLICY = outage_spool.SpoolPolicy(min_free_bytes=1, max_spool_bytes=1 << 30)
DOWN_FOR_EVER = lambda at: True  # noqa: E731


def resource(local=(), **changes):
    """The repository's resource policy (its ``local_first`` section included), the free-space floors lifted (a test disk); ``local`` adjusts
    the ``local_first`` section, ``None`` removes it, other keywords the resource policy itself."""
    base = R.load_policy(REPO / "config" / "resource_policy.json")
    assert base.local_first is not None, "the repository's resource policy must carry a local_first section"
    if local is None:
        changes["local_first"] = None
    elif local:
        changes["local_first"] = dataclasses.replace(base.local_first, **dict(local))
    return dataclasses.replace(base, free_space_floor_bytes={"RUNTIME": 0, "SPOOL": 0, "BACKUP": 0}, **changes)


def minutes(m):
    return T0 + timedelta(minutes=m)


def during(*spans):
    """A share that is away between minutes (after the intake's start, in virtual time) of each span."""
    return lambda at: any(minutes(a) <= at < minutes(b) for a, b in spans)


def started(row):
    return datetime.fromisoformat(row["fetch_started_at"].replace("Z", "+00:00"))


class LF(Sim):
    """The controller's bench with a worker in virtual time, the repository's local-first resource policy and a feed of many items."""

    def __init__(self, tmp_path, sites, monkeypatch, *, items=60, dual=True, cycles=3, limits=None, local=(), **kwargs):  # noqa: F811
        monkeypatch.setattr(local_first, "independent_volumes", lambda runtime, spool: dual)         # the one thing a test cannot make true
        monkeypatch.setattr(SP, "intake_authorizations", lambda root=None: {INTAKE: AUTH})
        monkeypatch.setattr(SP.reservations, "load", lambda: [])
        monkeypatch.setattr("coprepan.validation_holdout.holdout_runs", lambda *a, **k: HoldoutRuns(()))
        kwargs.setdefault("controller", I.CONTROLLER_6)
        kwargs.setdefault("cycle_seconds", CYCLE)
        kwargs.setdefault("duration_seconds", cycles * CYCLE)
        self.steps: list[dict] = []                                                                  # every step of the worker, as it ended
        real_step = W.run_step
        monkeypatch.setattr(W, "run_step", lambda *a, **k: self.steps.append(real_step(*a, **k)) or self.steps[-1])
        super().__init__(tmp_path, sites, monkeypatch, **kwargs)
        first, second = sites
        serve(first, WWW, "a", [(f"/a{n}", T0 + timedelta(minutes=1)) for n in range(items)])
        serve(second, OTHER_WWW, "b", [])
        self.base, self._sites, self.resource = tmp_path, sites, resource(local, **(limits or {}))
        self.wire()

    def wire(self):
        env = self.b.environment
        env.resource_policy, env.sleep, env.worker_alive = self.resource, self.sleep, lambda: self.worker_alive
        env.preservation_root, env.read_root = self.controller_root, lambda: self.b.root

    # --- the machine the intake runs on ---------------------------------------------------------------------------------------
    workspace = property(lambda self: self.b.workspace)
    spool = property(lambda self: self.b.spool)
    root = property(lambda self: self.b.root)
    state_dir = property(lambda self: self.b.state_dir)
    env = property(lambda self: self.b.environment)
    plan = property(lambda self: self.b.plan)

    def start(self):
        I.write_state(self.state_dir, I.initial_state(self.plan, started_at=self.b.clock(),
                                                      baseline={"manifest_sha256": "b" * 64, "authorization": {"authorization_id": AUTH}}))

    def run(self):
        self.start()
        return I.run(self.plan, self.state_dir, self.env)

    def reboot(self, *, after=300):
        """The machine restarts: a new process (a new environment, the clock where the old one stopped plus ``after`` seconds, no ledger cache,
        no dual-copy memory) over the same workspace and state directory, and a worker that begins with a new status."""
        old = self.b
        new = Bench(self.base, *self._sites, self.plan)
        new.clock = type(old.clock)(old.clock.now + timedelta(seconds=after))
        new.environment.clock, new.environment.sleep = new.clock, new.clock.sleep
        new.environment.fetcher_options = old.environment.fetcher_options
        self.b = new
        self.wire()
        self.worker_time = max(self.worker_time, new.clock.now)
        status = W.worker_directory(self.workspace) / W.STATUS_FILE
        if status.exists():
            status.unlink()

    def wait(self, seconds):
        self.b.clock.sleep(seconds)
        self.worker_time = max(self.worker_time, self.b.clock.now)

    def to(self, minute):
        left = (minutes(minute) - self.b.clock.now).total_seconds()
        if left > 0:
            self.wait(left)

    def step(self, max_packs=50):
        """One step of the worker at its own time (the share is down for it while ``share_down`` holds then)."""
        self.worker_time = max(self.worker_time, self.b.clock.now)
        self.in_worker = True
        try:
            return W.run_step(self.workspace, self.worker_root, now=lambda: self.worker_time, max_packs=max_packs, hold=self.hold,
                              spool_root=lambda: self.spool, spool_policy=SPOOL_POLICY)
        finally:
            self.in_worker = False

    def drain(self):
        return I.drain(self.plan, self.state_dir, self.env)

    def catch_up(self, *, rounds=40):
        """The share is (or comes) back: the worker steps and the controller's drain alternate until nothing is pending and no spool record is left."""
        for _ in range(rounds):
            self.step()
            if self.drain() == 0 and not self.spool_records() and not self.receipts_waiting():
                return
            self.wait(120)
        raise AssertionError(f"no catch-up in {rounds} rounds: pending {self.pending()}, spool {len(self.spool_records())} records")

    def finalize(self):
        return I.finalize(self.plan, self.state_dir, self.env)

    # --- what the tests ask ------------------------------------------------------------------------------------------------------
    def sealed(self):
        return sorted(p.name[: -len(".warc.gz")] for p in self.workspace.packs.glob("*.warc.gz"))

    def ledger_rows(self):
        return [json.loads(line) for line in self.workspace.ledger_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def ledger_digest(self):
        return hashlib.sha256(self.workspace.ledger_path.read_bytes()).hexdigest()

    def preserved_rows(self):
        return [r for r in self.ledger_rows() if r.get("new_state") == "RAW_PRESERVED"]

    def spool_files(self):
        return [p for p in self.spool.rglob("*") if p.is_file()]

    def spool_records(self):
        return outage_spool.pending_records(self.spool)

    def copy_states(self):
        return {i: local_first.copy_state(self.workspace, self.spool, i)["state"] for i in self.pending()}

    def receipts_waiting(self):
        return W._names(W.worker_directory(self.workspace) / W.RECEIPTS)

    def applied(self, identifier):
        return W._entry_path(self.workspace, W.APPLIED, identifier).is_file()

    def item_times(self):
        return [started(r) for r in self.b.items()]

    def log(self):
        return (self.state_dir / "controller.log").read_text(encoding="utf-8")

    def units(self):
        return sorted(X.unit_files(self.workspace.root, INTAKE)), sorted(X.local_units_directory(self.workspace.root, INTAKE).glob("*.json"))

    def assert_preserved_and_consistent(self):
        """Every sealed pack is preserved exactly once -- one receipt, one transition per fetch, a verified master on the share -- and nothing
        local is left: the ledger chain verifies, no pack is pending, no receipt waits, the spool holds no file."""
        sealed = self.sealed()
        assert sealed and self.pending() == [] and not self.receipts_waiting()
        self.workspace.ledger()                                                              # the hash chain verifies
        assert set(self.states()) <= {"RAW_PRESERVED", "FETCH_FAILED"}, self.states()
        rows = self.preserved_rows()
        per_fetch = collections.Counter(r["subject"] for r in rows)
        assert per_fetch and set(per_fetch.values()) == {1}, "a fetch became RAW_PRESERVED more than once"
        assert {r["details"]["pack_id"] for r in rows} == set(sealed), "a sealed pack none of whose fetches is RAW_PRESERVED"
        for identifier in sealed:
            assert self.applied(identifier), f"{identifier}: no applied receipt"
            assert all(preservation.verify_master(self.root, area, identifier) for area in W.AREAS), f"{identifier}: no verified master"
        assert self.spool_files() == [] and self.spool_records() == []
        directory = W.worker_directory(self.workspace)
        receipts = [p.name for p in (directory / W.APPLIED).glob("*.json") if not p.name.endswith(".inbox.json")]          # (the inbox entries are archived beside them)
        assert sorted(receipts) == sorted(f"{i}.json" for i in sealed)                         # one receipt per pack: no second, no settled one
        assert not list((directory / W.REJECTED).glob("*"))


@pytest.fixture
def make(tmp_path, sites, monkeypatch):  # noqa: F811
    def build(**kwargs):
        return LF(tmp_path, sites, monkeypatch, **kwargs)
    return build


def finalized_pass(s):
    receipt = s.finalize()
    checks = {c["check"]: c["status"] for c in receipt["verification"]["checks"]}
    assert receipt["verification"]["status"] == "PASS", checks
    return receipt


# --- S1: an outage before the start ------------------------------------------------------------------------------------------------


def test_s1_a_controller_whose_share_is_away_from_its_first_second_acquires_makes_dual_copy_packs_and_hits_no_bound(make):
    s = make(share_down=DOWN_FOR_EVER, limits={"pending_max_packs": 2})
    state = s.run()
    assert state["status"] == I.FINALIZING and state["cycle"] == 3 and state["held_because"] is None and "no request" not in s.log()
    assert len(s.b.items()) > 30 and s.controller_promotions == 0                          # the requests were made; the controller never touched the share
    n = len(s.sealed())
    assert n >= 4 and len(s.pending()) == n and "RAW_PRESERVED" not in s.states()            # acquired, never preserved
    assert state["local_copies"]["dual_copy"] >= 2 and "preservation_risk" in state
    # the worker's held spooling gave every pack its second copy (the last cycle's packs at its next step)
    assert any(step["stopped_because"].startswith("target_unavailable") and step["spool"]["spooled"] for step in s.steps)
    s.step()
    assert set(s.copy_states().values()) == {local_first.DUAL} and len(s.spool_records()) == 2 * n            # two objects per pack
    assert not s.preserved_rows() and s.receipts_waiting() == []
    # what the pending bound says: more packs than the single-copy bound of 2 would have stopped the requests, the dual-copy bound does not
    assert n > 2 and I.pending_refusal(s.env, s.pending(), s.b.clock.now) is None
    s.env.resource_policy = dataclasses.replace(s.resource, local_first=None)
    assert f"{n} packs pending, more than the policy's 2" in I.pending_refusal(s.env, s.pending(), s.b.clock.now)
    s.env.resource_policy = s.resource
    assert s.drain() == n                                                               # the finalizer is not asked: the packs wait for the share
    lifecycle = I.lifecycle(I.read_state(s.state_dir))
    assert lifecycle["preservation"]["state"] == "PRESERVATION_PENDING_LOCAL" and lifecycle["preservation"]["dual_copy"] == n
    assert lifecycle["release_eligible"] is False


def test_s1_the_same_intake_ends_in_pass_when_the_share_comes_back_afterwards(make):
    s = make(share_down=during((0, 70)), limits={"pending_max_packs": 2})
    s.run()
    s.step()
    assert s.drain() == len(s.pending()) >= 4 and not s.preserved_rows()
    s.to(75)
    s.catch_up()
    s.assert_preserved_and_consistent()
    finalized_pass(s)


# --- S2: an outage during the acquisition ------------------------------------------------------------------------------------------


def test_s2_requests_go_on_during_an_outage_and_the_worker_preserves_releases_and_the_finalization_passes_afterwards(make):
    s = make(share_down=during((10, 40)))
    state = s.run()
    inside = [at for at in s.item_times() if minutes(10) <= at < minutes(40)]
    assert inside and state["cycle"] == 3 and "no request" not in s.log()                  # requests were made while the share was away
    assert s.controller_promotions == 0
    outage = [step for step in s.steps if step["stopped_because"] and step["stopped_because"].startswith("target_unavailable")]
    assert outage and any(step["spool"]["spooled"] for step in outage)                         # held spooling during the outage
    assert any(step["receipted"] for step in s.steps) and s.pending() and s.spool_records()     # the share is back: the catch-up has begun, not ended
    s.catch_up()
    assert any(step["spool_released"] for step in s.steps)                                  # the copies were released once the share carried the packs
    s.assert_preserved_and_consistent()
    finalized_pass(s)
    assert I.lifecycle(I.read_state(s.state_dir))["finalization"]["state"] == "FINALIZED"


# --- S3: a restart with pending preservation ---------------------------------------------------------------------------------------


def test_s3_a_restart_during_an_outage_loses_nothing_duplicates_nothing_and_the_catch_up_completes(make):
    s = make(share_down=during((0, 50)))
    s.env.still_permitted = lambda: (_ for _ in ()).throw(Killed()) if s.b.clock.now >= minutes(25) else None
    with pytest.raises(Killed):
        s.run()                                                                         # the machine goes down in the second cycle, the share is away
    before = s.pending()
    assert before and I.read_state(s.state_dir)["status"] == I.RUNNING and acquisition_unfinished(s)
    assert not s.preserved_rows() and s.spool_records()                                    # nothing preserved; copies of the packs of the first cycle wait
    s.reboot(after=600)                                                                  # a new process, a new worker status
    state = I.run(s.plan, s.state_dir, s.env)
    assert state["status"] == I.FINALIZING and state["restarts"] == 1 and state["cycle"] >= 3
    assert set(before) <= set(s.sealed()) and s.pending()                                  # the packs of the first process are not lost
    s.to(55)
    s.catch_up()
    s.assert_preserved_and_consistent()
    assert set(before) <= set(s.sealed())
    assert all(W._entry_path(s.workspace, W.APPLIED, i).is_file() for i in before)
    receipt = finalized_pass(s)
    assert receipt["outcome"]


def acquisition_unfinished(s):
    from coprepan import acquisition
    return bool(acquisition.unfinished_runs(s.workspace.root))


# --- S4 / S5: local processing during the outage and the reconnection ------------------------------------------------------------


def outage_with_local_units(make):
    """An intake of two cycles with the share away throughout; afterwards the local units are published and processed (still away)."""
    s = make(share_down=during((0, 90)), cycles=2)
    s.run()
    s.step()                                                                            # the last cycle's packs get their second copy
    s.wait(IA.LOCAL_UNIT_RETRY_SECONDS + 1)
    assert s.drain() == len(s.pending()) > 0
    return s


def process(s, monkeypatch):
    fake_rows(monkeypatch)
    return SP.run(s.workspace, SCOPE, store_root=s.workspace.root / "layers", regular=True, annotator=object())


def test_s4_a_closed_run_with_dual_copy_packs_is_processed_locally_while_the_share_is_away_and_is_not_exportable(make, monkeypatch, tmp_path):
    s = outage_with_local_units(make)
    regular, local = s.units()
    runs = I.read_state(s.state_dir)["run_ids"]
    assert regular == [] and len(local) == len(runs) == 2                                  # one local unit per closed run, no regular unit
    units = [X.read_local_unit(p) for p in local]
    assert {u["raw_basis"] for u in units} == {"LOCAL_VERIFIED"} and all(u["counts"]["raw_preserved"] == 0 for u in units)
    assert not s.preserved_rows() and set(s.copy_states().values()) == {local_first.DUAL}
    assert SP.local_units_allowed() is True
    planned = SP.plan(s.workspace, SCOPE)
    assert planned["units"]["admitted_local"] == 2 and planned["units"]["refused"] == [] and planned["due"]
    assert {r["_delivery"]["raw_basis"] for r in planned["due"]} == {"LOCAL_VERIFIED"}
    admitted = SP.unit_admissions(s.workspace)
    assert set(admitted["admitted"]) == set(runs) and {a["raw_basis"] for a in admitted["admitted"].values()} == {"LOCAL_VERIFIED"}
    done = process(s, monkeypatch)
    assert done["processed"] == len(planned["due"])
    rows = SP.ledger_rows(s.workspace)
    assert {r["delivery"]["raw_basis"] for r in rows} == {"LOCAL_VERIFIED"}
    basis = SP.current_raw_basis(s.workspace)
    assert set(basis.values()) == {"LOCAL_VERIFIED"} and len(basis) == len(rows)
    # an export takes preserved documents only: these are left out, counted apart
    (tmp_path / "layers").mkdir(exist_ok=True)
    left, ids = {}, {}
    assert list(SP.export_candidates(s.workspace, SCOPE, store_root=tmp_path / "layers", left=left, left_ids=ids)) == []
    assert left == {"PRESERVATION_PENDING_LOCAL": len(rows)} and sorted(ids["PRESERVATION_PENDING_LOCAL"]) == sorted(basis)
    assert SP.exportable(rows, SCOPE.version, lambda row: False, {f for f, b in basis.items() if b != "RAW_PRESERVED"})[0] == []
    assert not s.preserved_rows()                                                      # processing wrote no preservation claim


def test_s5_after_the_share_returns_the_regular_unit_supersedes_the_local_one_which_stays_as_it_was(make, monkeypatch, tmp_path):
    s = outage_with_local_units(make)
    local_before = {p.name: p.read_bytes() for p in s.units()[1]}
    process(s, monkeypatch)
    rows_before = SP.ledger_rows(s.workspace)
    basis_before = SP.current_raw_basis(s.workspace)
    s.to(95)                                                                            # the share is back
    s.catch_up()
    s.assert_preserved_and_consistent()
    regular, local = s.units()
    assert [p.name for p in regular] == [p.name for p in local] and len(regular) == 2                  # the regular unit of every run
    assert {p.name: p.read_bytes() for p in local} == local_before                       # the local unit: bytes identical, never rewritten
    assert {X.read_unit(p)["counts"]["raw_preserved"] > 0 for p in regular} == {True}
    admitted = SP.unit_admissions(s.workspace)
    assert {a["raw_basis"] for a in admitted["admitted"].values()} == {"RAW_PRESERVED"} and admitted["refused"] == []
    assert SP.plan(s.workspace, SCOPE)["due"] == []                                      # nothing processed twice
    assert process(s, monkeypatch)["processed"] == 0 and SP.ledger_rows(s.workspace) == rows_before
    assert {r["delivery"]["raw_basis"] for r in rows_before} == {"LOCAL_VERIFIED"}          # the rows say what they said at the time ...
    basis = SP.current_raw_basis(s.workspace)
    assert set(basis) == set(basis_before) and set(basis.values()) == {"RAW_PRESERVED"}      # ... the current basis moved on by itself
    (tmp_path / "layers").mkdir(exist_ok=True)
    left, ids = {}, {}
    assert list(SP.export_candidates(s.workspace, SCOPE, store_root=tmp_path / "layers", left=left, left_ids=ids, skip=set(basis))) == []
    assert "PRESERVATION_PENDING_LOCAL" not in left
    chosen, left = SP.exportable(rows_before, SCOPE.version, lambda row: False, {f for f, b in basis.items() if b != "RAW_PRESERVED"})
    assert len(chosen) == len(rows_before) and left == {}                                # the export takes them now
    finalized_pass(s)


# --- S6: repeated outages ---------------------------------------------------------------------------------------------------------


def test_s6_repeated_outages_during_the_acquisition_and_the_catch_up_lose_nothing(make):
    s = make(share_down=during((5, 18), (30, 45), (50, 80), (82, 92)))             # two outages in the acquisition, one over its end, one in the catch-up
    state = s.run()
    assert state["cycle"] == 3 and "no request" not in s.log()
    stops = [step for step in s.steps if step["stopped_because"] and step["stopped_because"].startswith("target_unavailable")]
    assert len(stops) >= 3 and len(s.item_times()) > 30
    waiting = s.pending()
    assert len(waiting) >= 2                                                              # the controller ended with packs the share has not taken
    s.to(80.5)                                                                          # the share is up for two minutes: one pack
    one = s.step(max_packs=1)
    assert len(one["receipted"]) == 1
    assert s.drain() == len(waiting) - 1 and s.applied(one["receipted"][0])                # applied to the ledger by the controller
    s.to(83)                                                                            # the fourth outage, during the catch-up
    down = s.step()
    assert down["receipted"] == [] and down["stopped_because"].startswith("target_unavailable")
    assert s.drain() == len(waiting) - 1 and s.applied(one["receipted"][0])               # what was preserved stays preserved
    assert len(s.preserved_rows()) >= 1 and s.spool_records()                             # the packs that wait keep their verified copies
    assert set(s.copy_states().values()) == {local_first.DUAL} and len(s.copy_states()) == len(waiting) - 1
    s.to(95)
    s.catch_up()
    s.assert_preserved_and_consistent()
    finalized_pass(s)


# --- S7: an idempotent catch-up ---------------------------------------------------------------------------------------------------


def test_s7_nothing_changes_when_the_catch_up_is_repeated_after_everything_is_preserved(make):
    s = make(share_down=during((0, 25)), cycles=2)
    s.run()
    s.to(30)
    s.catch_up()
    s.assert_preserved_and_consistent()
    ledger, applied = s.ledger_digest(), sorted(p.name for p in (W.worker_directory(s.workspace) / W.APPLIED).iterdir())
    records, units = len(s.ledger_rows()), [p.read_bytes() for ps in s.units() for p in ps]
    for _ in range(3):
        step = s.step()
        assert step["receipted"] == [] and step["queue_before"] == 0 and step["spool_released"] == 0
        assert s.drain() == 0
        s.wait(300)
    assert I.release_preserved_spool(s.env) is None
    assert outage_spool.drain(s.spool, preservation_root=lambda: s.root, now=s.b.clock.now) == []                  # an already released set: a no-op
    assert s.ledger_digest() == ledger and len(s.ledger_rows()) == records                  # no ledger growth, not a byte
    assert sorted(p.name for p in (W.worker_directory(s.workspace) / W.APPLIED).iterdir()) == applied and s.receipts_waiting() == []
    assert [p.read_bytes() for ps in s.units() for p in ps] == units
    assert s.spool_files() == [] and s.spool_records() == []
    s.assert_preserved_and_consistent()
    finalized_pass(s)


# --- S8: a spool record stranded by an inline preservation ----------------------------------------------------------------------


def stranded(make, packs=2):
    flag = {"down": True}
    s = make(worker=False, share_down=lambda at: flag["down"])
    s.flag = flag
    ids = s.seed(packs, hand_over=False)
    spooled = D._preserve(s.workspace, ids, s.controller_root, lambda: s.spool, SPOOL_POLICY, s.b.clock)             # the share is away: spooled
    assert {r["state"] for r in spooled.values()} == {preservation.STATE_PENDING} and len(s.spool_records()) == 2 * packs
    s.start()
    flag["down"] = False
    done = D._preserve(s.workspace, ids, s.controller_root, lambda: s.spool, SPOOL_POLICY, s.b.clock)               # inline, with no worker
    assert {r["state"] for r in done.values()} == {preservation.STATE_PRESERVED}
    return s, ids


def test_s8_a_spool_record_stranded_by_an_inline_preservation_is_released_by_the_drain_not_by_the_worker(make):
    s, ids = stranded(make)
    assert s.pending() == [] and len(s.spool_records()) == 4 and len(s.spool_files()) == 8        # preserved, and the spool still holds them
    step = s.step()                                                                     # a worker with no receipt for them
    assert step["receipted"] == [] and step["spool_released"] == 0 and step["spool_kept_without_receipt"] == 2   # two packs
    assert len(s.spool_records()) == 4                                                    # the worker never releases it
    s.env.resource_policy = dataclasses.replace(s.resource, local_first=None)
    assert I.release_preserved_spool(s.env) is None and len(s.spool_records()) == 4         # without local_first nothing changes: the drain leaves it alone
    s.env.resource_policy = s.resource
    s.flag["down"] = True                                                               # the share is away at the moment of the drain
    assert s.drain() == 0
    assert I.read_state(s.state_dir)["spool_release"] == {"released": 0, "kept_pending": 4, "stopped": "StorageRootUnreachable"}
    assert len(s.spool_records()) == 4 and len(s.spool_files()) == 8                        # it stops and keeps the copy
    s.flag["down"] = False
    assert s.drain() == 0
    assert I.read_state(s.state_dir)["spool_release"] == {"released": 4, "kept_pending": 0, "stopped": None}
    assert s.spool_records() == [] and s.spool_files() == []
    assert all(preservation.verify_master(s.root, area, i) for i in ids for area in W.AREAS)         # the masters are verified on the share
    assert I.release_preserved_spool(s.env) is None                                         # nothing is left to release


def flip_a_byte(path):
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 0xFF
    path.write_bytes(bytes(data))


def test_s8_a_damaged_spool_copy_is_never_released_and_never_overwrites_the_master(make):
    s, (identifier,) = stranded(make, packs=1)
    record = local_first.spool_records(s.spool, identifier)[local_first.AREAS[0]]
    flip_a_byte(s.spool / record["spool_relative_path"])                                  # the local copy rots; same size, other bytes
    masters = {area: preservation.read_manifest(s.root, area, identifier) for area in W.AREAS}
    assert s.drain() == 0
    release = I.read_state(s.state_dir)["spool_release"]
    assert release["released"] == 1 and release["kept_pending"] == 1 and release["stopped"].startswith("refused")
    assert len(s.spool_records()) == 1 and len(s.spool_files()) == 2                      # the damaged copy and its record stay for the operator
    assert all(preservation.verify_master(s.root, area, identifier) for area in W.AREAS)   # the master on the share is untouched and verifies
    assert {area: preservation.read_manifest(s.root, area, identifier) for area in W.AREAS} == masters


def test_s8_a_damaged_master_is_released_only_after_it_verifies_again(make):
    """Documents what ``outage_spool.drain`` does: the verified spool copy is promoted against the declared digest first, which heals a
    master that no longer verifies; the copy is released only once ``verify_master`` holds."""
    s, (identifier,) = stranded(make, packs=1)
    master = next(p for p in s.root.rglob("*.warc.gz") if identifier in p.name)
    flip_a_byte(master)
    assert not preservation.verify_master(s.root, local_first.AREAS[0], identifier)         # the master is damaged
    assert s.drain() == 0
    assert I.read_state(s.state_dir)["spool_release"] == {"released": 2, "kept_pending": 0, "stopped": None}
    assert all(preservation.verify_master(s.root, area, identifier) for area in W.AREAS) and s.spool_files() == []


# --- S9: the disarm does not wait for the share ------------------------------------------------------------------------------------


def arm_for_tick(world, s):
    """The operator's tick over this intake: its plan in the repository, its state with the baseline of an armed intake."""
    state = I.read_state(s.state_dir)
    state["baseline"] = {"manifest_sha256": "b" * 64, "file": "docs/baseline.json", "pinned_commit": world.pinned, "plan": PLAN_PATH,
                         "authorization": {"authorization_id": AUTH}, "tests_passed": 1, "preflight": "READY"}
    state["disarmed"] = None
    I.write_state(s.state_dir, state)
    (world.work / PLAN_PATH).write_bytes(record_json(s.plan))
    (world.work / "docs" / "baseline.json").write_bytes(record_json(world.baseline))
    git(world.work, "add", "--", "docs/baseline.json")
    if git(world.work, "status", "--porcelain", "--", "docs/baseline.json"):
        git(world.work, "commit", "-q", "-m", "baseline")
        git(world.work, "push", "-q", "origin", "main")
    return SimpleNamespace(intake=INTAKE), (lambda repository: (s.env, {"RUNTIME": s.workspace.root}))


def test_s9_the_first_tick_after_the_controller_ended_disarms_with_the_share_away_and_the_finalization_waits(make, world, monkeypatch):  # noqa: F811
    s = make(share_down=during((0, 80)))
    state = s.run()
    s.step()
    assert state["status"] == I.FINALIZING and s.pending()
    arguments, loader = arm_for_tick(world, s)
    assert states(world) == {"file": "enabled", "HEAD": "enabled", "origin": "enabled"}
    removed = []
    tick = lambda: tool.command_tick(arguments, world.work, world.run, unregister=removed.append, loader=loader,  # noqa: E731
                                     ensure=lambda repository, intake_id: {"action": "alive"})
    assert tick() == 0                                                                  # the share is away: the finalization waits, the switch does not
    assert states(world) == {"file": "disabled", "HEAD": "disabled", "origin": "disabled"}
    waiting = I.read_state(s.state_dir)
    assert waiting["acquisition_closed"]["status"] == I.FINALIZING and waiting["disarmed"]["clean"] is True
    assert waiting["finalized"] is None and "still pending" in waiting["finalization_waits"] and removed == []
    block = I.lifecycle(waiting)
    assert block["acquisition"]["state"] == I.ACQUISITION_CLOSED and block["finalization"]["state"] == I.FINALIZATION_WAITING
    assert block["preservation"]["state"] == I.PRESERVATION_PENDING_LOCAL and block["release_eligible"] is False
    assert not s.preserved_rows()
    closed_at = waiting["acquisition_closed"]["at"]
    s.to(85)                                                                            # the share is back; the worker catches up between two ticks
    s.step()
    s.step()
    assert tick() == 0 and I.read_state(s.state_dir)["acquisition_closed"]["at"] == closed_at       # a tick may still be needed to finish
    for _ in range(5):
        if I.read_state(s.state_dir)["finalized"] is not None:
            break
        s.step()
        s.wait(120)
        tick()
    done = I.read_state(s.state_dir)
    assert done["finalized"]["verification"] == "PASS" and done["acquisition_closed"]["at"] == closed_at and removed == [INTAKE]
    block = I.lifecycle(done)
    assert block["finalization"]["state"] == I.FINALIZED and block["release_eligible"] is True and block["preservation"]["state"] == I.PRESERVATION_COMPLETE
    assert states(world) == {"file": "disabled", "HEAD": "disabled", "origin": "disabled"}
    s.assert_preserved_and_consistent()


# --- S10: one copy only -------------------------------------------------------------------------------------------------------------


def test_s10_without_an_independent_volume_the_packs_stay_single_copy_and_the_unchanged_bounds_stop_the_requests(make):
    s = make(dual=False, share_down=DOWN_FOR_EVER, limits={"pending_max_packs": 2})
    state = s.run()
    assert state["status"] == I.FINALIZING and state["cycle"] == 2                        # the third cycle was not begun: three packs pending, bound 2
    assert state["held_because"] == "3 packs pending, more than the policy's 2" and len(s.b.items()) < 40      # (S1: the same intake asked in all three cycles)
    assert state["local_copies"] == {"at": state["local_copies"]["at"], "dual_copy": 0, "single_copy": 3}
    s.step()
    assert s.spool_records()                                                            # the worker spooled them as ever ...
    assert {local_first.copy_state(s.workspace, s.spool, i)["state"] for i in s.pending()} == {local_first.SINGLE}   # ... and they are not a second copy
    assert "volume of its own" in local_first.copy_state(s.workspace, s.spool, s.pending()[0])["why"]
    assert "more than the policy's 2" in I.pending_refusal(s.env, s.pending(), s.b.clock.now)
    s.wait(IA.LOCAL_UNIT_RETRY_SECONDS + 1)
    s.drain()
    regular, local = s.units()
    assert regular == [] and local == []                                                  # no local unit, no regular unit
    assert SP.unit_admissions(s.workspace)["admitted"] == {}
    s.to(100)
    s.share_down = lambda at: False                                                       # the share comes back: the same intake is preserved
    s.catch_up()
    s.assert_preserved_and_consistent()
