"""``scripts/preservation_worker.py readiness``, offline: a PASS / FAIL / INFO per prerequisite of regular worker operation, read locally.

Each check is shown on its passing and its failing side with the real code (real OS locks held by real processes, a real ledger with a pending
pack, real inbox and receipt files, the real share gate). Shown too: nothing is written (no lock file is created to ask), the PRESERVATION root is
never resolved or called, and the exit code says READY or NOT READY. No worker is started on a store, no task is registered.
"""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace

import pytest

from coprepan import canary_driver as D, core_pipeline, preservation, preservation_worker as W, resource_policy as R, storage_roots
from test_canary_driver import site  # noqa: F401  (the loopback outlet fixture)
from test_preservation_worker import NOW, pending
from test_preservation_worker_cli import cli

REPO = Path(__file__).resolve().parents[1]
CONFIGURED = {"COPREPAN_PRESERVATION_ROOT": "the-preservation-share"}           # a name, never a path: the check must not resolve it
GREEN = {"environment": CONFIGURED, "task": lambda: False, "processes": lambda: []}

HOLDER = textwrap.dedent("""
    import sys, time
    from pathlib import Path
    from coprepan.exclusive import exclusive

    with exclusive(Path(sys.argv[1]), "a holder"):
        print("held", flush=True)
        time.sleep(120)
""")


class Share:
    """The PRESERVATION root as the controller hands it over: ``held()`` is the gate's local answer; *calling* it would contact the share."""

    def __init__(self, held=None):
        self._held, self.called = held, 0

    def held(self):
        return self._held

    def __call__(self):
        self.called += 1
        raise AssertionError("readiness must not resolve the PRESERVATION root")


def zero_floor_policy(**floors):
    base = R.load_policy(R.default_policy_path(REPO))
    return dataclasses.replace(base, free_space_floor_bytes={"RUNTIME": 0, "SPOOL": 0, "BACKUP": 0, **floors})


def environment(workspace, *, share=None, policy=None):
    return SimpleNamespace(workspace=workspace, preservation_root=share or Share(), spool_root=None, spool_policy=None, resource_policy=policy or zero_floor_policy())


def check(workspace, **kwargs):
    kwargs.setdefault("probes", GREEN)
    rows = cli.readiness(workspace, kwargs.pop("env", None) or environment(workspace), {"RUNTIME": workspace.root}, **kwargs)
    return {name: (status, detail) for status, name, detail in rows}


def hold(tmp_path, directory):
    script = tmp_path / "holder.py"
    script.write_text(HOLDER, encoding="utf-8")
    process = subprocess.Popen([sys.executable, str(script), str(directory)], stdout=subprocess.PIPE, text=True, env={**os.environ, "PYTHONPATH": str(REPO / "src")})
    assert process.stdout.readline().strip() == "held"
    return process


def release(process):
    process.kill()
    process.wait()


def snapshot(root):
    return sorted((str(p.relative_to(root)), p.stat().st_size, p.stat().st_mtime_ns) for p in Path(root).rglob("*")) if Path(root).exists() else None


@pytest.fixture
def empty(tmp_path):
    workspace = core_pipeline.Workspace(tmp_path / "ws")
    workspace.root.mkdir()
    return workspace


# --- a ready workspace, and what the command does not do --------------------------------------------------------------------------


def test_a_quiet_workspace_is_ready_and_asking_writes_nothing_and_never_contacts_the_share(empty, capsys, monkeypatch):
    share = Share()
    monkeypatch.setattr(storage_roots, "resolve_root", lambda *a, **k: pytest.fail("a root was resolved"))
    before = snapshot(empty.root)
    rows = check(empty, env=environment(empty, share=share))
    assert [n for n, (s, _) in rows.items() if s == "FAIL"] == []
    assert {"worker_not_running", "supervisor_not_running", "stop_file_absent", "queue_accounted", "runtime_root", "runtime_free_space_floor",
            "preservation_root_configured", "scheduled_task", "workspace_lock_free", "no_unfinished_intake"} <= set(rows)
    assert snapshot(empty.root) == before and share.called == 0                          # not even a lock file was made to ask
    assert cli.main(["readiness"], loader=lambda repository: (environment(empty), {"RUNTIME": empty.root}), probes=GREEN) == 0
    printed = capsys.readouterr().out
    assert "READY" in printed and "NOT READY" not in printed and "PASS  worker_not_running" in printed


def test_the_exit_code_and_the_last_line_say_not_ready_and_name_what_fails(empty, capsys):
    (W.worker_directory(empty)).mkdir(parents=True)
    (W.worker_directory(empty) / W.STOP_FILE).write_text("stop\n", encoding="utf-8")
    assert cli.main(["readiness"], loader=lambda repository: (environment(empty), {"RUNTIME": empty.root}), probes=GREEN) == 1
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last.startswith("NOT READY") and "stop_file_absent" in last


# --- each prerequisite, on its failing side -----------------------------------------------------------------------------------------


def test_a_running_worker_or_supervisor_or_a_standing_stop_file_is_not_ready(empty, tmp_path):
    import preservation_worker_supervisor as SV

    worker = hold(tmp_path, W.worker_directory(empty))
    try:
        found = check(empty)
        assert found["worker_not_running"][0] == "FAIL" and found["supervisor_not_running"][0] == "PASS"
    finally:
        release(worker)
    supervisor = hold(tmp_path, SV.supervisor_directory(empty))
    try:
        assert check(empty)["supervisor_not_running"][0] == "FAIL"
    finally:
        release(supervisor)
    assert check(empty)["worker_not_running"][0] == "PASS"                                # killed holders leave nothing stale
    (W.worker_directory(empty) / W.STOP_FILE).write_text("stop\n", encoding="utf-8")
    assert check(empty)["stop_file_absent"][0] == "FAIL"


def test_a_process_holding_the_workspace_lock_is_not_ready(empty, tmp_path):
    holder = hold(tmp_path, empty.root)                                                    # a controller or a finalizer writing
    try:
        assert check(empty)["workspace_lock_free"][0] == "FAIL"
    finally:
        release(holder)
    assert check(empty)["workspace_lock_free"][0] == "PASS"


def test_an_inbox_entry_is_accounted_when_its_pack_is_pending_in_the_ledger_and_a_stray_one_is_not(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)                                               # one pending pack, handed over: the inbox says so
    assert check(run.workspace)["queue_accounted"][0] == "PASS"
    stray = W.worker_directory(run.workspace) / W.INBOX / "ghost-20261220-0001.json"
    stray.write_text("{}", encoding="utf-8")
    status, detail = check(run.workspace)["queue_accounted"]
    assert status == "FAIL" and "ghost-20261220-0001" in detail and "no pending pack" in detail
    stray.unlink()
    W.run_step(run.workspace, lambda: run.root, now=lambda: NOW, max_packs=5)             # a receipt waits to be applied: accounted as well
    assert W.receipt_path(run.workspace, pack_id).is_file() and check(run.workspace)["queue_accounted"][0] == "PASS"


def test_an_unreadable_ledger_makes_the_queue_unaccounted_not_a_crash(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    with open(run.workspace.ledger_path, "ab") as handle:
        handle.write(b'{"schema": "garbage', )
    status, detail = check(run.workspace)["queue_accounted"]
    assert status in ("PASS", "FAIL")                                                      # answered either way, never raised
    run.workspace.ledger_path.write_bytes(b"not a ledger\n")
    status, detail = check(run.workspace)["queue_accounted"]
    assert status == "FAIL" and "ledger" in detail


def test_after_a_disarm_the_queue_must_be_empty_not_merely_accounted_and_no_pack_may_stay_refused(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    assert check(run.workspace, phase="post-disarm")["queue_empty"][0] == "FAIL"
    W.run_step(run.workspace, lambda: run.root, now=lambda: NOW, max_packs=5)
    W.apply_receipts(run.workspace, now=NOW)
    W.reconcile(run.workspace, D.pending_pack_ids(run.workspace), now=NOW)
    found = check(run.workspace, phase="post-disarm")
    assert found["queue_empty"][0] == "PASS" and found["no_refused_pack"][0] == "PASS"
    status = W.read_status(run.workspace)
    status["refused"] = {pack_id: "HashMismatch: x"}
    W._write_status(run.workspace, status)
    assert check(run.workspace, phase="post-disarm")["no_refused_pack"][0] == "FAIL"
    assert check(run.workspace, phase="pre-arm")["refused_packs"][0] == "INFO"             # before a wave it is a finding to read, not a block


def test_roots_floor_and_the_unset_share_variable(empty):
    low = zero_floor_policy(RUNTIME=1 << 62)
    assert check(empty, env=environment(empty, policy=low))["runtime_free_space_floor"][0] == "FAIL"
    unset = check(empty, probes={**GREEN, "environment": {}})
    assert unset["preservation_root_configured"][0] == "FAIL" and "never a default" in unset["preservation_root_configured"][1]
    gone = core_pipeline.Workspace(empty.root / "missing")
    assert dict((n, s) for n, (s, _) in check(gone).items())["runtime_root"] == "FAIL"


def test_the_gates_are_reported_as_information_and_a_hold_is_not_a_failure(empty):
    held = check(empty, env=environment(empty, share=Share(held="paused by PAUSE_IO: maintenance")))
    assert held["transfer_gate"][0] == "INFO" and "HELD" in held["transfer_gate"][1] and "PAUSE_IO" in held["transfer_gate"][1]
    assert check(empty)["transfer_gate"][1].startswith("open")


def test_the_scheduled_task_is_checked_against_what_the_operator_expects(empty):
    registered = {**GREEN, "task": lambda: True}
    assert check(empty, probes=registered)["scheduled_task"][0] == "FAIL"                      # nothing is scheduled before D-W5 is decided
    assert check(empty, probes=registered, expect_task="present")["scheduled_task"][0] == "PASS"
    assert check(empty)["scheduled_task"][0] == "PASS"
    assert check(empty, probes={**GREEN, "task": lambda: None})["scheduled_task"][0] == "INFO"  # a system that cannot be asked says so


def test_an_unfinished_intake_is_not_ready_a_finalized_one_is(empty):
    path = empty.root / "intake" / "in8" / "state.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"status": "RUNNING", "finalized": None}), encoding="utf-8")
    status, detail = check(empty)["no_unfinished_intake"]
    assert status == "FAIL" and "in8" in detail
    path.write_text(json.dumps({"status": "COMPLETED", "finalized": {"at": "2026-12-20T00:00:00Z"}}), encoding="utf-8")
    assert check(empty)["no_unfinished_intake"][0] == "PASS"


def test_other_processes_are_listed_for_the_operator_and_never_block(empty):
    listed = check(empty, probes={**GREEN, "processes": lambda: ["4242 python scripts/csd_press.py cycle"]})
    assert listed["other_processes"][0] == "INFO" and "csd_press" in listed["other_processes"][1]
    assert check(empty, probes={**GREEN, "processes": lambda: None})["other_processes"][1].startswith("could not be listed")
