"""The preservation worker (PROPOSED, offline): the share I/O of preservation without the ledger, receipts, and their application.

Everything runs on temporary directories against the loopback outlet of the canary driver's tests; the "share" is a local directory.
Shown: the worker leaves the ledger byte for byte as it found it; a receipt makes a pack ``RAW_PRESERVED`` only in the controller's
apply step, which makes no contact with the share and feeds the existing derivation unchanged; a killed step loses nothing; a held
share, a busy ledger and a refused content end a step honestly; a receipt that does not match is set aside, never deleted.
"""

from __future__ import annotations

import inspect
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from coprepan import canary_driver as D, extraction, preservation, preservation_worker as W
from coprepan.storage_roots import StorageRefusal
from support_processes import KILL, hold, release
from test_canary_driver import site  # noqa: F401  (the loopback outlet fixture)
from test_deferred_preservation import deferred_run

NOW = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)


def pending(tmp_path, site):  # noqa: F811
    run, _ = deferred_run(tmp_path, site)
    (pack_id,) = D.pending_pack_ids(run.workspace)
    W.reconcile(run.workspace, [pack_id], now=NOW)                 # the controller's hand-over: the inbox says what the ledger says
    return run, pack_id


def step(run, **kwargs):
    kwargs.setdefault("max_packs", 10)
    return W.run_step(run.workspace, lambda: run.root, now=lambda: NOW, **kwargs)


def test_the_worker_preserves_a_pending_pack_to_a_receipt_and_leaves_the_ledger_untouched(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    ledger_before = run.workspace.ledger_path.read_bytes()
    assert W.queue(run.workspace) == [pack_id]
    result = step(run)
    assert result["receipted"] == [pack_id] and result["stopped_because"] is None and result["queue_before"] == 1
    assert run.workspace.ledger_path.read_bytes() == ledger_before                    # not one byte appended
    assert "RAW_PRESERVED" not in set(run.states().values())
    for area in W.AREAS:
        assert preservation.verify_master(run.root, area, pack_id)
    receipt = json.loads(W.receipt_path(run.workspace, pack_id).read_text(encoding="utf-8"))
    assert receipt["masters_reread_past_the_client_cache"] and set(receipt["seconds"]) == {"promote", "reread"}
    assert W.queue(run.workspace) == []                                                  # waiting to be applied, not to be done again
    assert W.read_status(run.workspace)["last_step"]["receipted"] == [pack_id]


def test_applying_the_receipt_makes_the_pack_preserved_without_the_share_and_the_derivation_takes_it(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    step(run)
    applied = W.apply_receipts(run.workspace, now=NOW)
    assert applied["rejected"] == {} and applied["preserved"][pack_id]["state"] == preservation.STATE_PRESERVED
    assert set(run.states().values()) >= {"RAW_PRESERVED"} and "PRESERVATION_PENDING" not in set(run.states().values())
    run.workspace.ledger()                                                              # the hash chain still verifies
    assert D.pending_pack_ids(run.workspace) == []
    assert not list((W.worker_directory(run.workspace) / "receipts").glob("*.json"))
    assert (W.worker_directory(run.workspace) / "applied" / f"{pack_id}.json").is_file()
    derived = D._derive(run.workspace, run.registry, lambda: run.root, applied["preserved"], extraction.BASELINE, lambda: NOW)
    assert "skipped" not in derived[pack_id] and derived[pack_id]["documents"] >= 0
    again = W.apply_receipts(run.workspace, now=NOW)
    assert again == {"preserved": {}, "rejected": {}, "already": [], "busy": []}                                 # repeatable


def test_an_inbox_entry_the_worker_still_has_open_is_filed_at_a_later_pass(tmp_path, site, monkeypatch):  # noqa: F811
    """Windows refuses to move a file another process has open (found by the two-process test under a loaded suite): applying a
    receipt must not fail for that."""
    run, pack_id = pending(tmp_path, site)
    step(run)
    real = os.replace

    def held_open(source, target):
        if Path(source).parent.name == W.INBOX:
            raise PermissionError(32, "used by another process")
        real(source, target)

    monkeypatch.setattr(W.os, "replace", held_open)
    applied = W.apply_receipts(run.workspace, now=NOW)
    monkeypatch.undo()
    assert applied["preserved"][pack_id]["state"] == preservation.STATE_PRESERVED
    assert W.inbox_path(run.workspace, pack_id).is_file()                                 # left where it is, nothing lost
    assert W.reconcile(run.workspace, D.pending_pack_ids(run.workspace), now=NOW)["settled"] == [W.inbox_path(run.workspace, pack_id).stem]
    assert not W.inbox_path(run.workspace, pack_id).exists()


def test_a_step_killed_after_the_promotion_loses_nothing_and_is_simply_run_again(tmp_path, site, monkeypatch):  # noqa: F811
    run, pack_id = pending(tmp_path, site)

    def killed(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(W, "write_bytes_exclusive", killed)
    with pytest.raises(KeyboardInterrupt):
        step(run)
    monkeypatch.undo()
    assert not W.receipt_path(run.workspace, pack_id).exists() and W.queue(run.workspace) == [pack_id]
    assert step(run)["receipted"] == [pack_id]                                           # the promotion recognises its own result


def test_a_share_that_is_held_or_away_ends_the_step_and_writes_nothing(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    held = step(run, hold=lambda: "CO.RA.PAN is recovering")
    assert held["attempted"] == 0 and held["stopped_because"] == "held: CO.RA.PAN is recovering"

    def away():
        raise StorageRefusal("the share is away")

    gone = W.run_step(run.workspace, away, now=lambda: NOW, max_packs=5)
    assert gone["receipted"] == [] and gone["stopped_because"].startswith("target_unavailable")
    assert not any(run.root.iterdir()) and W.queue(run.workspace) == [pack_id]
    assert step(run, max_packs=0)["stopped_because"] == "step_budget_spent"


def test_the_worker_never_reads_the_ledger_so_a_record_being_appended_cannot_disturb_it(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    with open(run.workspace.ledger_path, "ab") as handle:
        handle.write(b'{"schema": "half a record')                                       # what a reader sees mid-append
    before = run.workspace.ledger_path.read_bytes()
    result = step(run, sleep=lambda seconds: None)
    assert result["receipted"] == [pack_id] and result["stopped_because"] is None         # not ledger_busy: the worker does not read it
    assert run.workspace.ledger_path.read_bytes() == before
    assert not list(run.workspace.ledger_path.parent.glob("*.torn-*"))                   # no quarantine from the worker


def test_a_receipt_that_does_not_match_is_set_aside_and_its_pack_is_preserved_again(tmp_path, site):  # noqa: F811
    run, pack_id = pending(tmp_path, site)
    step(run)
    path = W.receipt_path(run.workspace, pack_id)
    receipt = json.loads(path.read_text(encoding="utf-8"))
    receipt["pack_sha256"] = "0" * 64
    path.write_text(json.dumps(receipt), encoding="utf-8")
    ledger_before = run.workspace.ledger_path.read_bytes()
    applied = W.apply_receipts(run.workspace, now=NOW)
    assert applied["preserved"] == {} and "not the one the receipt names" in applied["rejected"][pack_id]
    assert run.workspace.ledger_path.read_bytes() == ledger_before
    assert (W.worker_directory(run.workspace) / "rejected" / f"{pack_id}.json").is_file()
    assert W.queue(run.workspace) == [pack_id]
    assert step(run)["receipted"] == [pack_id] and W.apply_receipts(run.workspace, now=NOW)["preserved"]


def test_a_pack_whose_content_is_refused_is_recorded_and_skipped_until_an_operator_clears_it(tmp_path, site, monkeypatch):  # noqa: F811
    run, pack_id = pending(tmp_path, site)

    def refuse(*args, **kwargs):
        raise preservation.HashMismatch("landed bytes differ")

    monkeypatch.setattr(W.preservation, "promote", refuse)
    first = step(run)
    assert first["refused"][pack_id].startswith("HashMismatch") and first["receipted"] == []
    assert W.read_status(run.workspace)["refused"][pack_id]
    monkeypatch.undo()
    assert step(run)["queue_before"] == 0                                                 # skipped, not retried every step


def test_a_second_worker_process_is_refused_at_once(tmp_path, site):  # noqa: F811
    from coprepan.exclusive import WorkspaceBusy

    run, pack_id = pending(tmp_path, site)
    holder = hold(tmp_path, W.worker_directory(run.workspace))                                  # the first worker
    try:
        with pytest.raises(WorkspaceBusy):
            step(run)
        assert W.queue(run.workspace) == [pack_id] and not any(run.root.iterdir())            # refused before any contact
    finally:
        release(holder)
    assert step(run)["receipted"] == [pack_id]                                                  # the lock went with its process


def test_the_lock_stays_with_the_process_that_holds_it_when_only_its_launcher_ends(tmp_path):
    """The interpreter of a Windows virtual environment is a launcher: ending what was started is not ending the holder."""
    from coprepan.exclusive import WorkspaceBusy, exclusive

    directory = tmp_path / "workspace"

    def free() -> bool:
        try:
            with exclusive(directory, "the next writer"):
                return True
        except WorkspaceBusy:
            return False

    holder = hold(tmp_path, directory, through_launcher=True)
    try:
        assert holder.holder_pid != holder.pid and not free()
    finally:
        release(holder)
    assert free()                                                                               # at once: the holder has ended

    holder = hold(tmp_path, directory, through_launcher=True)
    holder.kill()                                                                               # the launcher alone, what the tests did
    holder.wait(timeout=30)
    try:
        assert not free()                                                                       # one writer at a time: still held
    finally:
        os.kill(holder.holder_pid, KILL)
    deadline = time.monotonic() + 30
    while not free():
        assert time.monotonic() < deadline
        time.sleep(0.01)


def test_the_worker_takes_no_workspace_lock_for_the_share_and_deletes_nothing():
    for function in (W._run_step, W.preserve_to_receipt, W.queue, W.run_loop, W.spool_held, W.warm_cache):
        assert not hasattr(function, "__wrapped__"), function.__name__                    # no @writes_workspace around share I/O
    for function in (W.apply_receipts, W.seal_for_worker):
        assert hasattr(function, "__wrapped__"), function.__name__                        # the ledger's writer holds the workspace lock
    source = inspect.getsource(W)
    assert "unlink(" not in source and "os.remove" not in source and "rmtree" not in source
    assert "transition(" in inspect.getsource(W.apply_receipts) and "transition(" not in inspect.getsource(W._run_step)
    assert "transition(" not in inspect.getsource(W.preserve_to_receipt)
    worker_side = "".join(inspect.getsource(f) for f in (W._run_step, W.run_loop, W.preserve_to_receipt, W.queue, W.spool_held, W.warm_cache))
    assert ".ledger" not in worker_side and "Ledger(" not in worker_side and "pending_pack_ids" not in worker_side   # it never opens the ledger
