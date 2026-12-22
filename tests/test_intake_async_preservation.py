"""intake-controller/6 with the preservation worker (offline, not activated): the real controller (``intake.run``), the real worker
(``preservation_worker.run_step``) and the real ledger, pack and receipt code, against the loopback outlet, in **virtual time**.

The two processes are simulated cooperatively: whenever the controller sleeps, the worker is given the virtual time of that sleep, and
each promotion it makes costs 15 s of the worker's own clock (a pack, two promotions, 30 s: the 28-35 s a pack measured in
``in7-20261218-24h``). A promotion the *controller* makes costs the same on the controller's clock, so what the controller waits for
is visible. Shown: what a cycle waits for before its first request, in /5 and in /6 with and without a worker; that no promotion is
made by a /6 controller while a worker is alive; that a bound on pending packs neither stalls the intake nor lets it ask for more; a
share that is away, a quiet window, a derivation the share's gate refuses; the same pack preserved twice (inline and by a receipt);
a controller that died between a ledger transition and a hand-over; two real processes (worker and controller) on one workspace.
"""

from __future__ import annotations

import dataclasses
import json
import subprocess
import sys
import textwrap
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from coprepan import acquisition, canary_driver as D, core_pipeline as C, intake as I, outage_spool, preservation, preservation_worker as W
from coprepan import resource_policy as R
from coprepan import storage_roots as S
from coprepan.acquisition import RecordedExchange
from test_adaptive_intake import budget, put_stock
from test_canary_findings import OTHER_WWW, OUTLET, WWW
from test_intake_interleaved import PAGE, T0, Bench, plan_of, sites  # noqa: F401  (sites: the fixture)
from test_quarter_intake import serve

REPO = Path(__file__).resolve().parents[1]
PACK_SECONDS = 30
QUIET_NIGHT = datetime(2026, 12, 15, 1, 0, tzinfo=timezone.utc)          # 02:00 Berlin, a Tuesday: inside CO.RA.PAN's window 01:15-07:45


def policy(**changes):
    base = R.load_policy(REPO / "config" / "resource_policy.json")
    return dataclasses.replace(base, free_space_floor_bytes={"RUNTIME": 0, "SPOOL": 0, "BACKUP": 0}, **changes)


class Sim:
    """The controller's bench plus a worker that lives in virtual time."""

    def __init__(self, tmp_path, sites, monkeypatch, *, controller, worker=True, share_down=lambda at: False, **changes):  # noqa: F811
        first, second = sites
        serve(first, WWW, "a", [("/a1", T0 + timedelta(minutes=1)), ("/a2", T0 + timedelta(minutes=2))])
        serve(second, OTHER_WWW, "b", [])
        self.b = Bench(tmp_path, first, second, plan_of(controller=controller, budget=budget(**changes)))
        put_stock(self.b, {})
        self.worker_alive, self.share_down, self.worker_time = worker, share_down, T0
        self.in_worker, self.controller_promotions, self.worker_promotions = False, 0, 0
        env = self.b.environment
        env.resource_policy, env.sleep, env.worker_alive = policy(), self.sleep, lambda: self.worker_alive
        env.preservation_root = self.controller_root
        env.read_root = lambda: self.b.root
        real = preservation.promote

        def promote(*args, **kwargs):
            if self.in_worker:
                self.worker_time += timedelta(seconds=PACK_SECONDS / 2)
                self.worker_promotions += 1
            else:
                self.b.clock.sleep(PACK_SECONDS / 2)
                self.controller_promotions += 1
            return real(*args, **kwargs)

        monkeypatch.setattr(preservation, "promote", promote)

    # the two roots: the same share, seen at the time of the one asking
    def controller_root(self):
        if self.share_down(self.b.clock()):
            raise S.StorageRootUnreachable("PRESERVATION: not reachable")
        return self.b.root

    def worker_root(self):
        if self.share_down(self.worker_time):
            raise S.StorageRootUnreachable("PRESERVATION: not reachable")
        return self.b.root

    def hold(self):
        return None

    def work_until(self, target):
        if not self.worker_alive:
            return
        # The worker is busy until ``worker_time``; it begins a pack whenever it is free before this sleep ends. (Its receipt is visible
        # at the pack's start instead of its end: at most one pack, 30 s, early -- the one simplification of this simulation.)
        self.worker_time = max(self.worker_time, self.b.clock())
        while self.worker_time < target:
            self.in_worker = True
            try:
                result = W.run_step(self.b.workspace, self.worker_root, now=lambda: self.worker_time, max_packs=1, hold=self.hold,
                                    spool_root=lambda: self.b.spool, spool_policy=outage_spool.SpoolPolicy(min_free_bytes=1, max_spool_bytes=1 << 30))
            finally:
                self.in_worker = False
            if not result["receipted"]:
                self.worker_time = max(self.worker_time, target)                    # nothing to do or the share is away: it looks again later
                break

    def sleep(self, seconds):
        self.work_until(self.b.clock() + timedelta(seconds=seconds))
        self.b.clock.sleep(seconds)

    def seed(self, n, *, hand_over=True):
        """``n`` sealed packs of earlier days, pending, as a night window leaves them."""
        ids = []
        for k in range(n):
            at = T0 - timedelta(days=1) + timedelta(minutes=k)
            run = C.recorded_replay_run(at, [OUTLET], {"seed": k})
            exchange = RecordedExchange(requested_url=f"{WWW}/seed{k}", fetch_started_at=at, fetch_finished_at=at + timedelta(seconds=1), status=200,
                                        response_headers=(("Content-Type", "text/html; charset=utf-8"),), body=PAGE.format(n=k).encode("utf-8"),
                                        channel_id=f"{OUTLET}:ch:rss_001")
            got = C.acquire_recorded(self.b.workspace, self.b.environment.registry, run, OUTLET, [exchange])
            acquisition.close_run(self.b.workspace.root, run, finished_at=at, status="COMPLETED", counts={}, pack_ids=[], errors=[])
            for identifier in got["open_pack_ids"]:
                if hand_over:
                    W.seal_for_worker(self.b.workspace, [identifier], now=at)
                else:
                    C._seal_and_mark_pending(self.b.workspace, identifier, at)
                ids.append(identifier)
        return ids

    def first_request_after(self):
        runs = set(I.read_state(self.b.state_dir)["run_ids"])
        rows = [r for r in D.fetch_records(self.b.workspace) if r["run_id"] in runs]          # the intake's own, not the seeded packs'
        return min(datetime.fromisoformat(r["fetch_started_at"].replace("Z", "+00:00")) for r in rows) - T0

    def states(self):
        return set(self.b.workspace.ledger().states().values())

    def pending(self):
        return D.pending_pack_ids(self.b.workspace)


def sim(tmp_path, sites, monkeypatch, **kwargs):  # noqa: F811
    return Sim(tmp_path, sites, monkeypatch, **kwargs)


# --- what a cycle waits for ---------------------------------------------------------------------------------------


def test_in_five_the_first_request_waits_for_the_whole_backlog_in_six_with_a_worker_it_waits_for_nothing(tmp_path, sites, monkeypatch):  # noqa: F811
    five = sim(tmp_path / "five", sites, monkeypatch, controller=I.CONTROLLER_5, worker=False)
    five.seed(6, hand_over=False)
    five.b.run()
    waited_in_five = five.first_request_after()
    assert waited_in_five >= timedelta(seconds=6 * PACK_SECONDS) and five.controller_promotions >= 12      # the backlog was preserved in front of the cycle

    six = sim(tmp_path / "six", sites, monkeypatch, controller=I.CONTROLLER_6, worker=True)
    six.seed(6)
    state = six.b.run()
    assert six.first_request_after() <= timedelta(seconds=I.PRE_CYCLE_SECONDS)                              # the cycle began at once
    assert six.controller_promotions == 0 and six.worker_promotions >= 12                                    # the controller never touched the share
    assert six.pending() == [] and not six.states() - {"RAW_PRESERVED", "FETCH_FAILED"}                       # the worker finished it all
    assert max(state["pre_cycle_seconds"].values()) <= I.PRE_CYCLE_SECONDS
    assert state["worker_pass"]["route"] == "worker" and state["derive_backlog"] == [] if "derive_backlog" in state else True


def test_without_a_worker_six_still_never_waits_in_front_of_a_cycle_and_preserves_in_the_idle_tail(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=False)
    s.seed(6)
    state = s.b.run()
    assert s.first_request_after() <= timedelta(seconds=I.PRE_CYCLE_SECONDS)
    assert s.pending() == [] and s.controller_promotions >= 12                                              # a missing worker costs time, not requests
    assert state["catch_up"]["route"] in ("inline", "worker", "no_worker")
    assert s.b.items()                                                                                     # and the requests were made


def test_a_controller_that_has_a_worker_makes_no_promotion_at_all_not_even_at_the_start_or_the_end(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=True)
    s.seed(3, hand_over=False)                                       # left sealed and pending by an earlier process, no inbox entry
    s.b.run()
    receipt = I.finalize(s.b.plan, s.b.state_dir, s.b.environment)
    assert s.controller_promotions == 0
    checks = {c["check"]: c for c in receipt["verification"]["checks"]}
    assert receipt["verification"]["status"] == "PASS", checks
    assert checks["every_applied_pack_is_derived"]["status"] == "PASS"


# --- bounds and stalls ----------------------------------------------------------------------------------------------------


def test_a_bound_on_pending_packs_stops_the_requests_and_the_worker_lifts_it_without_a_stall(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=True)
    s.b.environment.resource_policy = policy(pending_max_packs=3)
    s.seed(6)                                                          # more than the bound: nothing may be asked until the worker has made room
    s.b.run()
    assert s.b.items(), "the intake stalled: it never asked for anything"
    assert "no request" in (s.b.state_dir / "controller.log").read_text(encoding="utf-8")
    assert s.pending() == []


def test_the_first_six_stalled_on_a_bound_with_no_worker_the_new_one_preserves_inline_and_goes_on(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=False)
    s.b.environment.resource_policy = policy(pending_max_packs=3)
    s.seed(6)
    s.b.run()
    assert s.b.items(), "a bound on pending packs with no worker alive stalled the intake for good"
    assert s.controller_promotions >= 1


def test_acquisition_goes_on_while_the_share_is_away_and_the_packs_wait_and_the_worker_catches_up_when_it_is_back(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=True, share_down=lambda at: at < T0 + timedelta(minutes=40))
    s.b.environment.resource_policy = policy(pending_max_packs=50)
    s.seed(4)
    s.b.run()
    assert s.b.items()                                                # requests were made while the share was away
    assert s.pending() == []                                          # and the worker caught up once it was back
    # while it was away the packs were spooled, as the inline path did; since CPD-0068 the worker releases those spool copies once
    # the share carries the receipted pack (before, they stayed in the spool after the catch-up and blocked the next start)
    # (the spool's directories stay as the trace of the copies; the worker's step history keeps only its last steps)
    assert [p for p in (s.b.spool / "preservation" / "pending").rglob("*") if p.is_dir()]
    assert not list((s.b.spool / "state" / "pending").glob("*.json")) and not [p for p in s.b.spool.rglob("*") if p.is_file()]
    receipt = I.finalize(s.b.plan, s.b.state_dir, s.b.environment)
    assert receipt["verification"]["status"] == "PASS", receipt["verification"]["checks"]


def test_a_derivation_the_shares_gate_refuses_is_kept_and_done_later_and_the_finalization_waits_for_it(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=True)
    refused = {"on": True}

    def gate():
        if refused["on"]:
            raise S.StorageRootUnreachable("PRESERVATION: backing off")
        return s.b.root

    s.b.environment.read_root = gate
    s.seed(2)
    state = s.b.run()
    assert state["derive_backlog"] and s.states() >= {"RAW_PRESERVED"}                                         # applied, not yet derived
    waiting = I.drain(s.b.plan, s.b.state_dir, s.b.environment)
    assert waiting >= len(state["derive_backlog"])                                                           # the drain says so; the finalizer is not asked
    refused["on"] = False
    assert I.drain(s.b.plan, s.b.state_dir, s.b.environment) == 0
    receipt = I.finalize(s.b.plan, s.b.state_dir, s.b.environment)
    assert receipt["verification"]["status"] == "PASS", receipt["verification"]["checks"]


def test_m1_a_pack_whose_derivation_only_now_succeeds_triggers_the_unit_publish_and_one_that_fails_again_does_not(monkeypatch):
    """M1 (Session E, 2026-12-19): the idle tail published only when a receipt was *applied*; a pack applied earlier whose derivation failed
    and succeeds on a later pass left its unit waiting for the next trigger."""
    pack_id = "pk1-uy_example-20261201-000"
    monkeypatch.setattr(W, "apply_receipts", lambda *args, **kwargs: {"preserved": {}, "rejected": {}, "already": []})
    env = type("Env", (), {"clock": staticmethod(lambda: T0), "workspace": None})()
    monkeypatch.setattr(I, "_live_ledger", lambda env_: None)                    # the stub has no workspace: no ledger, no tables are read
    monkeypatch.setattr(D, "DerivationSession", lambda *args, **kwargs: None)

    monkeypatch.setattr(I, "_derive_applied", lambda env_, state_, preserved, **kwargs: [])            # now it derives
    state = {"derive_backlog": [pack_id]}
    done = I._apply_and_derive(env, state)
    assert done["derived_late"] == [pack_id] and done["applied"] == [] and state["derive_backlog"] == []
    assert I.units_may_be_ready({"applied": len(done["applied"]), "derived_late": len(done["derived_late"])})

    monkeypatch.setattr(I, "_derive_applied", lambda env_, state_, preserved, **kwargs: list(preserved))   # it fails again
    state = {"derive_backlog": [pack_id]}
    again = I._apply_and_derive(env, state)
    assert again["derived_late"] == [] and state["derive_backlog"] == [pack_id]                       # kept for the next pass
    assert not I.units_may_be_ready({"applied": 0, "derived_late": len(again["derived_late"])})
    assert not I.units_may_be_ready({"applied": 0})                                                    # nothing happened: no publish
    assert I.units_may_be_ready({"applied": 2})                                                        # the old trigger still holds


# --- the worker and the quiet window ---------------------------------------------------------------------------------


def test_the_worker_holds_in_the_quiet_window_spools_without_contact_and_goes_on_when_the_window_ends(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=False)
    ids = s.seed(3)
    contacted = []
    gate = R.ShareGate(s.b.workspace.root, R.load_policy(REPO / "config" / "resource_policy.json"), env={}, clock=lambda: QUIET_NIGHT)

    def root():
        contacted.append(1)
        return s.b.root

    held = W.run_step(s.b.workspace, root, now=lambda: QUIET_NIGHT, max_packs=10, hold=lambda: gate.closed_because(transfer=True),
                      spool_root=lambda: s.b.spool, spool_policy=outage_spool.SpoolPolicy(min_free_bytes=1, max_spool_bytes=1 << 30))
    assert held["stopped_because"].startswith("held: quiet window") and held["receipted"] == [] and not contacted
    assert sorted(held["spool"]["spooled"]) == sorted(ids) and not any(s.b.root.iterdir())                    # a verified local copy, nothing on the share
    before = s.b.workspace.ledger_path.read_bytes()
    assert before == s.b.workspace.ledger_path.read_bytes() and sorted(s.pending()) == sorted(ids)             # still honestly pending
    morning = QUIET_NIGHT + timedelta(hours=8)
    open_gate = R.ShareGate(s.b.workspace.root, R.load_policy(REPO / "config" / "resource_policy.json"), env={}, clock=lambda: morning)
    after = W.run_step(s.b.workspace, root, now=lambda: morning, max_packs=10, hold=lambda: open_gate.closed_because(transfer=True))
    assert sorted(after["receipted"]) == sorted(ids) and contacted


def test_the_workers_hourly_budget_and_the_cache_warm_up_are_its_own_and_survive_a_restart(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=False)
    s.seed(5)
    now = lambda: T0  # noqa: E731
    first = W.run_step(s.b.workspace, lambda: s.b.root, now=now, max_packs=50, packs_per_hour=2, warm_reads_per_hour=100)
    assert len(first["receipted"]) == 2 and first["stopped_because"] == "hourly_budget_spent" and first["warm"] is not None
    again = W.run_step(s.b.workspace, lambda: s.b.root, now=now, max_packs=50, packs_per_hour=2, warm_reads_per_hour=100)   # a new step, a "restart": no refill
    assert again["receipted"] == [] and again["stopped_because"] == "hourly_budget_spent"
    later = W.run_step(s.b.workspace, lambda: s.b.root, now=lambda: T0 + timedelta(hours=1), max_packs=50, packs_per_hour=2, warm_reads_per_hour=100)
    assert len(later["receipted"]) == 2


def test_a_cycle_never_warms_the_cache_or_listing_the_share_in_front_of_its_requests(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=True)
    s.seed(2)

    def forbidden(*args, **kwargs):
        raise AssertionError("the controller of /6 must not warm the manifest cache")

    monkeypatch.setattr(I, "_warm_cache", forbidden)
    s.b.run()
    assert s.first_request_after() <= timedelta(seconds=I.PRE_CYCLE_SECONDS)


# --- one pack, two paths; a controller that died; two real processes --------------------------------------------------------


def test_a_pack_preserved_inline_while_its_receipt_stands_is_applied_once_and_derived_once(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=False)
    (pack_id,) = s.seed(1)
    W.run_step(s.b.workspace, lambda: s.b.root, now=lambda: T0, max_packs=1)                                 # the worker's receipt stands...
    D._preserve(s.b.workspace, [pack_id], lambda: s.b.root, None, None, s.b.clock)                            # ...and the pack is preserved inline too
    ledger_before = s.b.workspace.ledger_path.read_bytes()
    got = W.apply_receipts(s.b.workspace, now=T0)
    assert got["preserved"] == {} and got["already"] == [pack_id] and s.b.workspace.ledger_path.read_bytes() == ledger_before
    s.b.workspace.ledger()                                                                                    # the hash chain verifies
    rows = [json.loads(line) for line in s.b.workspace.ledger_path.read_text(encoding="utf-8").splitlines()]
    assert sum(1 for r in rows if r.get("new_state") == "RAW_PRESERVED") == 1                                # one transition, not two


def test_a_controller_that_died_between_the_ledger_and_the_hand_over_is_repaired_by_the_next_pass(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=True)
    ids = s.seed(2, hand_over=False)                                                                          # sealed and pending, no inbox entry
    assert W.queue(s.b.workspace) == []
    I._worker_pass(s.b.environment, {}, [OUTLET])
    assert sorted(W.queue(s.b.workspace)) == sorted(ids)
    I._worker_pass(s.b.environment, {}, [OUTLET])                                                             # idempotent
    assert len(W.queue(s.b.workspace)) == 2


def test_a_pack_of_another_outlet_is_not_taken_by_the_worker_of_this_intake(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=True)
    s.seed(2, hand_over=False)
    I._worker_pass(s.b.environment, {}, ["es_otro_diario"])                                                   # an outlet that has no pack
    assert W.queue(s.b.workspace) == []                                                                         # a deferred qualification pack is under its own gates


def test_a_worker_process_and_a_controller_process_share_one_workspace_without_a_refusal_or_a_lost_record(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=False)
    ids = s.seed(8)
    script = tmp_path / "worker_process.py"
    script.write_text(textwrap.dedent("""
        import sys
        from datetime import datetime, timezone
        from pathlib import Path
        from coprepan import core_pipeline, preservation_worker as W
        workspace = core_pipeline.Workspace(Path(sys.argv[1]))
        share = Path(sys.argv[2])
        print(W.run_loop(workspace, lambda: share, now=lambda: datetime.now(timezone.utc), interval_seconds=0.05, idle_exit_seconds=1.0,
                         max_seconds=120, max_packs=3), flush=True)
    """), encoding="utf-8")
    process = subprocess.Popen([sys.executable, str(script), str(s.b.workspace.root), str(s.b.root)], stdout=subprocess.PIPE, text=True,
                               env={**__import__("os").environ, "PYTHONPATH": str(Path(W.__file__).parents[1])})
    try:
        applied: list[str] = []
        import time

        deadline = time.monotonic() + 100
        while len(applied) < len(ids) and time.monotonic() < deadline:
            got = I._apply_and_derive(s.b.environment, {})                                                     # the controller's side, concurrently
            applied += got["applied"]
            assert not got["rejected"]
            time.sleep(0.05)
        out, _ = process.communicate(timeout=60)
    finally:
        process.kill()
    import ast

    loop = ast.literal_eval(out.strip().splitlines()[-1])
    assert sorted(applied) == sorted(set(applied)) == sorted(ids)                  # each pack applied (and derived) exactly once
    assert loop["ended"] == "idle" and len(ids) <= loop["receipted"] <= 2 * len(ids)   # a pack the worker does twice in the window of an apply is "already", never a second state
    s.b.workspace.ledger()                                                                                   # the chain verifies: no record lost
    assert s.pending() == [] and not s.states() - {"RAW_PRESERVED", "FETCH_FAILED"}
    for identifier in ids:
        assert all(preservation.verify_master(s.b.root, area, identifier) for area in W.AREAS)
