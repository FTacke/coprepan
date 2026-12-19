"""The preservation worker in regular operation, offline: what a restart after a kill must not lose or double, what a dead process leaves
behind (a lock, a heartbeat, a STOP file), which gates the worker holds at, that nothing in ``rejected/`` is ever deleted, and that a disarm
leaves nothing behind.

Complements ``test_preservation_worker.py`` (receipts, killed step after the promotion, refused content, second worker),
``test_preservation_worker_cli.py`` (status, step, run, stop, pause file) and ``test_intake_async_preservation.py`` (the controller with the
worker on a virtual clock, the pending-bound stall, the quiet window, the budget surviving a step boundary). Real code, temporary directories,
no worker started on a store, no task, no share: the "share" is a local directory.
"""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
import textwrap
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from coprepan import canary_driver as D, intake as I, preservation, preservation_worker as W, resource_policy as R
from test_canary_driver import site  # noqa: F401  (the loopback outlet fixture)
from test_intake_async_preservation import policy, sim, sites  # noqa: F401  (sites: the fixture)
from test_intake_interleaved import T0
from test_preservation_worker import NOW, pending, step
from test_preservation_worker_cli import cli

REPO = Path(__file__).resolve().parents[1]
NOON = datetime(2026, 12, 16, 11, 0, tzinfo=timezone.utc)            # a Wednesday, 12:00 in Berlin: a weekday, no quiet window

HOLDER = textwrap.dedent("""
    import sys, time
    from pathlib import Path
    from coprepan.exclusive import exclusive

    with exclusive(Path(sys.argv[1]), "a worker"):
        print("held", flush=True)
        time.sleep(120)
""")


def hold(tmp_path, directory):
    script = tmp_path / "holder.py"
    script.write_text(HOLDER, encoding="utf-8")
    process = subprocess.Popen([sys.executable, str(script), str(directory)], stdout=subprocess.PIPE, text=True, env={**os.environ, "PYTHONPATH": str(REPO / "src")})
    assert process.stdout.readline().strip() == "held"
    return process


def release(process):
    process.kill()
    process.wait()


# --- what a dead process leaves behind -------------------------------------------------------------------------------------------


def test_a_lock_held_by_a_killed_process_is_gone_with_it_and_a_fresh_heartbeat_does_not_make_a_dead_worker_alive(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    step(run)                                                                          # a step that has just ended leaves a fresh heartbeat
    status = W.read_status(run.workspace)
    assert status["heartbeat_at"] is not None
    holder = hold(tmp_path, W.worker_directory(run.workspace))
    try:
        assert W.worker_alive(run.workspace) and W.summary(run.workspace)["alive"] is True
    finally:
        release(holder)                                                                # killed, not stopped: it ran no cleanup
    summary = W.summary(run.workspace)
    assert summary["alive"] is False and summary["heartbeat_at"] == status["heartbeat_at"]    # the heartbeat is a record, not a liveness proof
    assert not W.worker_alive(run.workspace)


def test_a_stop_file_left_by_an_earlier_stop_ends_a_worker_at_once_which_is_why_the_supervisor_refuses_it(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    stop = W.worker_directory(run.workspace) / W.STOP_FILE
    stop.parent.mkdir(parents=True, exist_ok=True)
    stop.write_text("stop\n", encoding="utf-8")
    ended = W.run_loop(run.workspace, lambda: run.root, now=lambda: NOW, interval_seconds=0, max_packs=5)
    assert ended["ended"] == "stop_requested" and ended["steps"] == 0 and ended["receipted"] == 0
    assert W.queue(run.workspace) == [pack_id]                                         # not one pack was taken
    stop.unlink()
    assert W.run_loop(run.workspace, lambda: run.root, now=lambda: NOW, interval_seconds=0, max_packs=5, idle_exit_seconds=0)["receipted"] == 1


# --- a kill in the middle of a step does not forget what was spent -----------------------------------------------------------------


def test_a_worker_killed_in_the_middle_of_a_step_neither_loses_nor_doubles_its_hourly_budget_on_restart(tmp_path, sites, monkeypatch):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=False)
    s.seed(6)
    real, calls = W.preserve_to_receipt, []

    def killed_on_the_third(*args, **kwargs):
        calls.append(1)
        if len(calls) == 3:
            raise KeyboardInterrupt                                                   # the process dies after two receipts, before its step ends
        return real(*args, **kwargs)

    monkeypatch.setattr(W, "preserve_to_receipt", killed_on_the_third)
    with pytest.raises(KeyboardInterrupt):
        W.run_step(s.b.workspace, lambda: s.b.root, now=lambda: T0, max_packs=50, packs_per_hour=4)
    monkeypatch.undo()
    assert W.read_status(s.b.workspace)["catch_up_hour"]["used"] == 2                  # written after each pack, not only at the end of the step
    assert len(list((W.worker_directory(s.b.workspace) / W.RECEIPTS).glob("*.json"))) == 2
    restarted = W.run_step(s.b.workspace, lambda: s.b.root, now=lambda: T0, max_packs=50, packs_per_hour=4)
    assert len(restarted["receipted"]) == 2 and restarted["stopped_because"] == "hourly_budget_spent"      # 4 an hour in all, not 4 + 2
    assert W.run_step(s.b.workspace, lambda: s.b.root, now=lambda: T0, max_packs=50, packs_per_hour=4)["receipted"] == []
    assert len(list((W.worker_directory(s.b.workspace) / W.RECEIPTS).glob("*.json"))) == 4
    assert W.run_step(s.b.workspace, lambda: s.b.root, now=lambda: T0 + timedelta(hours=1), max_packs=50, packs_per_hour=4)["receipted"] != []


# --- the gates the worker holds at ------------------------------------------------------------------------------------------


def advisory(tmp_path, at, **fields):
    doc = {"schema": R.SIBLING_SCHEMA, "reachable": True, "mode": "NORMAL", "share_slow": True, "last_probe_s": 1.5,
           "last_probe_utc": (at - timedelta(seconds=30)).isoformat(), "verdict": {"at": at.isoformat(), "decision": "CONTINUE"}}
    doc.update(fields)
    path = tmp_path / "preservation_mode_state.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return {R.SIBLING_SIGNAL_VARIABLE: str(path)}


def cli_loader(s, policy_in_force, variables, *, clock):
    """What ``scripts/preservation_worker.py`` composes: a guarded PRESERVATION root (the real share gate) over the bench's local "share"."""
    gate = R.ShareGate(s.b.workspace.root, policy_in_force, env=variables, clock=clock)
    environment = SimpleNamespace(workspace=s.b.workspace, preservation_root=gate.guard(lambda: s.b.root, transfer=True), spool_root=None, spool_policy=None,
                                  resource_policy=policy_in_force)
    return lambda repository: (environment, {"RUNTIME": s.b.workspace.root})


def run_cli_step(s, capsys, loader):
    assert cli.main(["step", "--max-packs", "10"], loader=loader) == 0
    return json.loads(capsys.readouterr().out)


def test_the_worker_holds_when_the_runtime_volume_is_under_its_floor_and_contacts_nothing(tmp_path, sites, monkeypatch, capsys):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=False)
    s.seed(2)
    low = dataclasses.replace(policy(), free_space_floor_bytes={"RUNTIME": 1 << 62, "SPOOL": 0, "BACKUP": 0})      # no volume has that much free
    result = run_cli_step(s, capsys, cli_loader(s, low, {}, clock=lambda: NOON))
    assert result["attempted"] == 0 and result["stopped_because"].startswith("held: RUNTIME:") and "floor" in result["stopped_because"]
    assert not any(s.b.root.iterdir()) and len(W.queue(s.b.workspace)) == 2
    open_floor = run_cli_step(s, capsys, cli_loader(s, policy(), {}, clock=lambda: NOON))                         # the floor lifted: the same step works
    assert len(open_floor["receipted"]) == 2


def test_the_worker_holds_while_the_share_is_slow_beyond_use_and_trickles_when_it_is_slow_but_usable(tmp_path, sites, monkeypatch, capsys):  # noqa: F811
    from coprepan import storage_roots

    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=False)
    s.seed(3)
    slow = policy(slow_share={**R.load_policy(REPO / "config" / "resource_policy.json").slow_share, "trickle_packs_per_step": 1})
    # beyond use (a probe slower than usable_max_probe_seconds): a hold, nothing is transferred
    unusable = advisory(tmp_path, NOON, last_probe_s=6.0)
    held = run_cli_step(s, capsys, cli_loader(s, slow, unusable, clock=lambda: NOON))
    assert held["attempted"] == 0 and held["stopped_because"].startswith("held: sibling advisory") and not any(s.b.root.iterdir())
    # slow but usable (CPD-0051): the step is a trickle of one pack, read from the advisory as the CLI reads it (fresh against the real clock)
    now = datetime.now(timezone.utc)
    usable = advisory(tmp_path, now)
    monkeypatch.setattr(storage_roots, "workstation_environment", lambda *a, **k: usable)
    trickle = run_cli_step(s, capsys, cli_loader(s, slow, usable, clock=lambda: NOON))
    assert len(trickle["receipted"]) == 1 and trickle["stopped_because"] == "throttled" and trickle["throttled_to"] == 1
    assert len(W.queue(s.b.workspace)) == 2                                                                     # the rest waits for the next step


# --- receipts that are set aside are kept ---------------------------------------------------------------------------------------


def test_nothing_in_rejected_is_ever_deleted_not_by_a_second_rejection_a_settling_or_a_good_apply(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    rejected = W.worker_directory(run.workspace) / W.REJECTED
    kept: dict[str, bytes] = {}
    for round_ in (1, 2):
        step(run)
        path = W.receipt_path(run.workspace, pack_id)
        receipt = json.loads(path.read_text(encoding="utf-8"))
        receipt["pack_sha256"] = f"{round_}" * 64
        path.write_text(json.dumps(receipt), encoding="utf-8")
        assert W.apply_receipts(run.workspace, now=NOW)["rejected"][pack_id]
        kept.update({p.name: p.read_bytes() for p in rejected.glob("*.json")})
    step(run)
    path = W.receipt_path(run.workspace, pack_id)
    path.write_bytes(b"this is not json")                                              # a damaged receipt is set aside too, byte for byte
    assert W.apply_receipts(run.workspace, now=NOW)["rejected"]
    kept.update({p.name: p.read_bytes() for p in rejected.glob("*.json")})
    assert len(kept) == 3 and len({v for v in kept.values()}) == 3                       # three different records, none replaced by another
    step(run)
    assert W.apply_receipts(run.workspace, now=NOW)["preserved"]                         # the good receipt is applied
    W.reconcile(run.workspace, [], now=NOW)                                              # and the controller settles what is left
    assert {p.name: p.read_bytes() for p in rejected.glob("*.json")} == kept             # every rejected record is still there, unchanged


# --- a disarm leaves nothing behind ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("worker", [True, False], ids=["worker_alive", "worker_gone_at_the_end"])
def test_after_a_drain_the_inbox_and_the_receipts_are_empty_every_receipt_is_filed_and_the_finalizer_passes(tmp_path, sites, monkeypatch, worker):  # noqa: F811
    s = sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_6, worker=worker)
    ids = s.seed(4)
    s.b.run()
    s.worker_alive = worker
    assert I.drain(s.b.plan, s.b.state_dir, s.b.environment) == 0
    directory = W.worker_directory(s.b.workspace)
    assert W._names(directory / W.INBOX) == [] and W._names(directory / W.RECEIPTS) == []
    assert not list((directory / W.REJECTED).glob("*.json")) if (directory / W.REJECTED).is_dir() else True
    assert s.pending() == [] and not I.read_state(s.b.state_dir).get("derive_backlog")
    if worker:
        filed = {p.name for p in (directory / W.APPLIED).glob("*.json") if not p.name.endswith((".inbox.json", ".settled.json"))}
        assert {f"{preservation._object_id(i)}.json" for i in ids} <= filed             # a receipt was applied for every seeded pack, none was lost
    receipt = I.finalize(s.b.plan, s.b.state_dir, s.b.environment)
    assert receipt["verification"]["status"] == "PASS", receipt["verification"]
    assert D.pending_pack_ids(s.b.workspace) == []
