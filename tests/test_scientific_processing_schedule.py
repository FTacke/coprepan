"""The operating schedule of regular scientific processing (CPD-0057): what a tick records, when it asks for a person, that an
intake under way comes first, and that nothing is scheduled for an inactive scope. No model, no network, no task is registered."""

from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path

from coprepan import core_pipeline, scientific_processing as SP

ACTIVE = SP.Scope(version="t/1", status="ACTIVE", fetched_from="2026-12-08T00:00:00Z", allow_runs=frozenset(), max_documents=5,
                  threads=1, max_attempts=1, respect_pause=False, respect_quiet=False)


def _workspace(tmp_path):
    return core_pipeline.Workspace(tmp_path / "ws")


def _intake(workspace, **state):
    folder = workspace.root / "intake" / "in-x"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "state.json").write_text(json.dumps({"intake_id": "in-x", **state}), encoding="utf-8")


def test_an_intake_that_is_not_disarmed_comes_first(tmp_path):
    workspace = _workspace(tmp_path)
    assert SP.intake_running(workspace.root) is None
    _intake(workspace, status="RUNNING")
    assert "not disarmed" in SP.blocked(workspace, ACTIVE)
    _intake(workspace, disarmed={"clean": True})
    assert SP.blocked(workspace, ACTIVE) is None


def test_an_undisarmed_intake_that_stays_silent_asks_for_a_person(tmp_path):
    workspace = _workspace(tmp_path)
    _intake(workspace, status="RUNNING")
    state = workspace.root / "intake" / "in-x" / "state.json"
    assert not SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")["needs_a_person"]        # it may simply be running
    old = state.stat().st_mtime - (SP.STALE_INTAKE_HOURS + 1) * 3600
    os.utime(state, (old, old))
    outcome = SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")
    assert (outcome["state"], outcome["stale_intake"], outcome["needs_a_person"]) == ("BLOCKED", "in-x", True)


def test_a_tick_records_its_outcome_and_an_inactive_scope_runs_nothing(tmp_path, monkeypatch):
    workspace = _workspace(tmp_path)
    monkeypatch.setattr(SP, "plan", lambda *a, **k: (_ for _ in ()).throw(AssertionError("an inactive scope plans nothing")))
    outcome = SP.tick(workspace, replace(ACTIVE, status="INACTIVE"), store_root=tmp_path / "layers")
    assert (outcome["state"], outcome["needs_a_person"]) == ("INACTIVE", False)
    rows = (workspace.root / "scientific" / "ticks.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(rows[0])["state"] == "INACTIVE" and not (workspace.root / "scientific" / "attention.json").exists()


def test_a_failed_run_or_an_escalated_document_asks_for_a_person_until_a_clean_run(tmp_path, monkeypatch):
    workspace = _workspace(tmp_path)
    flag = workspace.root / "scientific" / "attention.json"

    def asked() -> bool:
        return json.loads(flag.read_text(encoding="utf-8"))["needs_a_person"]

    def broken(*a, **k):
        raise RuntimeError("model missing")

    monkeypatch.setattr(SP, "run", broken)
    assert SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")["needs_a_person"] and "model missing" in flag.read_text(encoding="utf-8")
    monkeypatch.setattr(SP, "run", lambda *a, **k: {"started": False, "reason": "PAUSE_IO"})
    SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")
    assert asked()                                                                    # a blocked turn does not clear it
    monkeypatch.setattr(SP, "run", lambda *a, **k: {"started": True, "processed": 0, "states": {}, "backlog_before": 0, "seconds": 0.0})
    assert not SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")["needs_a_person"] and not asked()
    SP._record(workspace, SP.ledger_path(workspace), {"scope_version": "t/1", "fetch_id": "ft1:a", "state": SP.ESCALATED})
    outcome = SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")
    assert outcome["escalated"] == 1 and outcome["needs_a_person"] and "ft1:a" in flag.read_text(encoding="utf-8")


def test_nothing_is_scheduled_for_an_inactive_scope_or_from_a_linked_worktree(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import importlib

    tool = importlib.import_module("scientific_processing")
    (tmp_path / ".git").write_text("gitdir: elsewhere", encoding="utf-8")
    assert "INACTIVE" in tool.schedule_refusal(replace(ACTIVE, status="INACTIVE"), tmp_path)
    assert "primary checkout" in tool.schedule_refusal(ACTIVE, tmp_path)
    command = tool.schedule_command(tmp_path / "ws", tmp_path / "layers", repository=tmp_path, interpreter="python.exe")
    assert "IgnoreNew" in command and " tick --runtime " in command and "Start-ScheduledTask" not in command
