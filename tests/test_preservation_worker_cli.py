"""The preservation worker's command line, offline: ``status`` reads locally, ``step`` and ``run`` preserve to receipts and stop at a held
gate, ``stop`` asks a loop to end, a second worker is refused. It registers no task and arms nothing; the "share" is a local directory.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

from coprepan import canary_driver as D, preservation, preservation_worker as W, resource_policy
from coprepan.exclusive import WorkspaceBusy
from test_canary_driver import site  # noqa: F401  (the loopback outlet fixture)
from test_deferred_preservation import deferred_run
from test_preservation_worker import NOW

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("preservation_worker_cli_under_test", REPO / "scripts" / "preservation_worker.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


def loader_for(run, **changes):
    policy = resource_policy.load_policy(resource_policy.default_policy_path(REPO))
    environment = SimpleNamespace(workspace=run.workspace, preservation_root=lambda: run.root, spool_root=None, spool_policy=None, resource_policy=policy, **changes)
    return lambda repository: (environment, {"RUNTIME": run.workspace.root})


def pending(tmp_path, site):  # noqa: F811
    run, _ = deferred_run(tmp_path, site)
    (pack_id,) = D.pending_pack_ids(run.workspace)
    W.reconcile(run.workspace, [pack_id], now=NOW)
    return run, pack_id


def test_status_reads_locally_and_a_step_leaves_a_receipt(tmp_path, site, capsys):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    assert cli.main(["status"], loader=loader_for(run)) == 0
    shown = json.loads(capsys.readouterr().out)
    assert shown["summary"]["to_do"] == 1 and shown["summary"]["alive"] is False
    ledger_before = run.workspace.ledger_path.read_bytes()
    assert cli.main(["step", "--max-packs", "5"], loader=loader_for(run)) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["receipted"] == [pack_id]
    assert W.receipt_path(run.workspace, pack_id).is_file() and run.workspace.ledger_path.read_bytes() == ledger_before
    for area in W.AREAS:
        assert preservation.verify_master(run.root, area, pack_id)


def test_run_ends_when_idle_and_on_a_stop_request_and_a_busy_lock_is_refused(tmp_path, site, capsys, monkeypatch):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    assert cli.main(["run", "--idle-exit-seconds", "0", "--interval-seconds", "0", "--max-seconds", "30"], loader=loader_for(run)) == 0
    ended = json.loads(capsys.readouterr().out)
    assert ended["ended"] == "idle" and ended["receipted"] == 1
    def busy(*args, **kwargs):                                    # the lock is per process here; the two-process case is in test_intake_async_preservation
        raise WorkspaceBusy("another worker")

    monkeypatch.setattr(W, "run_step", busy)
    assert cli.main(["step"], loader=loader_for(run)) == 3                           # refused at once, nothing touched
    assert "refused" in capsys.readouterr().out
    monkeypatch.undo()
    assert cli.main(["stop"], loader=loader_for(run)) == 0 and W.stop_requested(run.workspace)
    capsys.readouterr()
    assert cli.main(["run", "--interval-seconds", "0", "--max-seconds", "30"], loader=loader_for(run)) == 0
    assert json.loads(capsys.readouterr().out)["ended"] == "stop_requested"
    assert cli.main(["stop", "--clear"], loader=loader_for(run)) == 0 and not W.stop_requested(run.workspace)


def test_a_held_gate_stops_the_step_without_contact(tmp_path, site, capsys):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    (run.workspace.root / resource_policy.STATE_DIRECTORY).mkdir(parents=True, exist_ok=True)
    resource_policy.pause_path(run.workspace.root).write_text("operator test\n", encoding="utf-8")
    held = SimpleNamespace(held=lambda: resource_policy.paused(run.workspace.root))
    environment_loader = loader_for(run)

    def with_held_root(repository):
        environment, roles = environment_loader(repository)
        root = lambda: run.root  # noqa: E731
        root.held = held.held
        environment.preservation_root = root
        return environment, roles

    assert cli.main(["step"], loader=with_held_root) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["attempted"] == 0 and result["stopped_because"].startswith("held: paused by")
    assert not W.receipt_path(run.workspace, pack_id).exists()
