"""An ESCALATED document can leave the standing alarm through a recorded operator decision (OPS-3, 2026-12-22).

``RETRY`` (after a code fix) takes the document up again under the same attempt limit; ``ACKNOWLEDGE`` records that a person has
seen it (the document stays ESCALATED, ``needs_a_person`` no longer stays on for it). Nothing here touches live data: a workspace
below ``tmp_path``, no model, no network.
"""

from __future__ import annotations

import json

import pytest

from coprepan import core_pipeline, scientific_processing as SP

ACTIVE = SP.Scope(version="t/1", status="ACTIVE", fetched_from="2026-12-08T00:00:00Z", allow_runs=frozenset(), max_documents=5,
                  threads=1, max_attempts=3, respect_pause=False, respect_quiet=False)
CLEAN_RUN = {"started": True, "processed": 0, "states": {}, "backlog_before": 0, "seconds": 0.0}


def _workspace(tmp_path):
    return core_pipeline.Workspace(tmp_path / "ws")


def _row(state, fetch_id="ft1:a", processed_at="2026-12-12T10:00:00Z", **extra):
    return {"scope_version": "t/1", "fetch_id": fetch_id, "state": state, "processed_at": processed_at, **extra}


def _escalate(workspace, fetch_id="ft1:a", at="2026-12-12T10:00:00Z"):
    SP._record(workspace, SP.ledger_path(workspace), _row(SP.ESCALATED, fetch_id, at, error="OverflowError: date value out of range"))


def test_a_decision_needs_an_escalated_document_a_known_action_and_who_and_why(tmp_path):
    workspace = _workspace(tmp_path)
    SP._record(workspace, SP.ledger_path(workspace), _row(SP.DONE_ANNOTATED, "ft1:done"))
    _escalate(workspace)
    with pytest.raises(ValueError, match="not ESCALATED"):
        SP.decide_escalation(workspace, ACTIVE, fetch_id="ft1:done", action="RETRY", by="op", reason="why")
    with pytest.raises(ValueError, match="not ESCALATED"):
        SP.decide_escalation(workspace, ACTIVE, fetch_id="ft1:unknown", action="RETRY", by="op", reason="why")
    with pytest.raises(ValueError, match="action"):
        SP.decide_escalation(workspace, ACTIVE, fetch_id="ft1:a", action="DELETE", by="op", reason="why")
    for by, reason in (("", "why"), ("op", "  ")):
        with pytest.raises(ValueError, match="who"):
            SP.decide_escalation(workspace, ACTIVE, fetch_id="ft1:a", action="RETRY", by=by, reason=reason)
    assert SP.escalation_decisions(workspace) == []


def test_an_acknowledgement_ends_the_standing_alarm_but_the_document_stays_escalated_and_a_new_escalation_asks_again(tmp_path, monkeypatch):
    workspace = _workspace(tmp_path)
    monkeypatch.setattr(SP, "run", lambda *a, **k: CLEAN_RUN)
    _escalate(workspace)
    assert SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")["needs_a_person"] is True
    row = SP.decide_escalation(workspace, ACTIVE, fetch_id="ft1:a", action="ACKNOWLEDGE", by="the operator", reason="known year-1 date, retried later")
    assert row["escalated_at"] == "2026-12-12T10:00:00Z" and "OverflowError" in row["error"]
    out = SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")
    assert out["needs_a_person"] is False and out["escalated"] == 1 and out["escalated_acknowledged"] == 1
    attention = json.loads((workspace.root / "scientific" / "attention.json").read_text(encoding="utf-8"))
    assert attention["escalated_fetch_ids"] == ["ft1:a"] and attention["escalated_open_fetch_ids"] == []
    last = SP.last_state(SP.ledger_rows(workspace), {"t/1"})
    assert last["ft1:a"]["state"] == SP.ESCALATED                           # an acknowledgement changes no document state
    # another document is escalated later: the alarm is on again for that one only
    _escalate(workspace, "ft1:b", at="2026-12-13T10:00:00Z")
    out = SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")
    assert out["needs_a_person"] is True and out["escalated"] == 2
    assert json.loads((workspace.root / "scientific" / "attention.json").read_text(encoding="utf-8"))["escalated_open_fetch_ids"] == ["ft1:b"]
    # the first one escalated AGAIN after the acknowledgement: that acknowledgement does not cover the new escalation
    _escalate(workspace, "ft1:a", at="2099-01-01T00:00:00Z")
    assert "ft1:a" not in SP.escalation_standing(SP.last_state(SP.ledger_rows(workspace), {"t/1"}), SP.escalation_decisions(workspace))["acknowledged"]


def test_a_retry_makes_the_document_due_once_and_is_spent_by_the_next_row(tmp_path, monkeypatch):
    workspace = _workspace(tmp_path)
    monkeypatch.setattr(SP, "eligible", lambda records, *a, **k: list(records))
    record = {"fetch_id": "ft1:a", "fetch_started_at": "2026-12-12T09:00:00Z"}

    def due():
        planned = SP.plan(workspace, ACTIVE, records=[record], preservation={"ft1:a": "RAW_PRESERVED"}, holdout=set(), check_units=False)
        return [r["fetch_id"] for r in planned["due"]], planned["escalated"]

    _escalate(workspace)
    assert due() == ([], ["ft1:a"])                                         # ESCALATED is terminal: never due by itself
    SP.decide_escalation(workspace, ACTIVE, fetch_id="ft1:a", action="ACKNOWLEDGE", by="op", reason="seen")
    assert due() == ([], ["ft1:a"])                                         # acknowledging does not retry
    SP.decide_escalation(workspace, ACTIVE, fetch_id="ft1:a", action="RETRY", by="op", reason="quarter.local_date fixed 2026-12-22")
    assert due() == (["ft1:a"], ["ft1:a"])                                  # the latest decision stands: due again
    # the run takes it up: a new row spends the decision (here: held for its date, a terminal state)
    SP._record(workspace, SP.ledger_path(workspace), _row(SP.HELD_DATE, "ft1:a", processed_at="2099-01-01T00:00:00Z"))
    assert due() == ([], [])
    # a document that is retried and escalates again is not due again without a new decision
    _escalate(workspace, "ft1:a", at="2099-02-01T00:00:00Z")
    assert due() == ([], ["ft1:a"])
    standing = SP.escalation_standing(SP.last_state(SP.ledger_rows(workspace), {"t/1"}), SP.escalation_decisions(workspace))
    assert standing == {"retry": set(), "acknowledged": set()}


def test_a_pending_retry_is_no_alarm_until_the_document_is_escalated_again(tmp_path, monkeypatch):
    workspace = _workspace(tmp_path)
    monkeypatch.setattr(SP, "run", lambda *a, **k: CLEAN_RUN)
    _escalate(workspace)
    SP.decide_escalation(workspace, ACTIVE, fetch_id="ft1:a", action="RETRY", by="op", reason="fixed")
    out = SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")
    assert out["needs_a_person"] is False and out["escalation_retry_pending"] == 1
    _escalate(workspace, at="2099-01-01T00:00:00Z")                           # the retry failed again
    assert SP.tick(workspace, ACTIVE, store_root=tmp_path / "layers")["needs_a_person"] is True


def test_the_command_line_records_a_decision_and_refuses_a_document_that_is_not_escalated(tmp_path, monkeypatch, capsys):
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location("sp_cli_under_test", Path(__file__).resolve().parents[1] / "scripts" / "scientific_processing.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    workspace = _workspace(tmp_path)
    monkeypatch.setattr(cli.SP, "load_scope", lambda *a, **k: ACTIVE)
    _escalate(workspace)
    base = ["escalation", "--runtime", str(workspace.root), "--by", "op", "--reason", "seen"]
    assert cli.main([*base, "--fetch-id", "ft1:nope", "--action", "retry"]) == 2
    assert "refused" in json.loads(capsys.readouterr().out)
    assert cli.main([*base, "--fetch-id", "ft1:a", "--action", "acknowledge"]) == 0
    assert json.loads(capsys.readouterr().out)["recorded"]["action"] == "ACKNOWLEDGE"
    assert [d["fetch_id"] for d in SP.escalation_decisions(workspace)] == ["ft1:a"]
