"""intake-controller/6 (prepared, not activated): the preservation catch-up runs in the idle tail of a cycle, bounded by the time until the
next cycle is due; at the start of a cycle it only counts. Offline: the preservation itself is replaced by a step that takes half a minute
of a fake clock, as one pack took in in7-20261218-24h.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from coprepan import canary_driver, intake, preservation

NOW = datetime(2026, 12, 18, 9, 0, tzinfo=timezone.utc)


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def world(monkeypatch):
    clock = Clock()
    packs = [f"pk1-uy_diario_ejemplo-20261218-{n:03d}" for n in range(10)]
    taken: list[str] = []

    def preserve(workspace, identifiers, *args, **kwargs):
        clock.now += timedelta(seconds=30)
        taken.extend(identifiers)
        return {identifier: {"state": preservation.STATE_PRESERVED} for identifier in identifiers}

    monkeypatch.setattr(intake, "_warm_cache", lambda *a: None)
    monkeypatch.setattr(intake, "_finish_open_packs", lambda env, ids: {})
    monkeypatch.setattr(canary_driver, "pending_pack_ids", lambda workspace: [p for p in packs if p not in taken])
    monkeypatch.setattr(canary_driver, "_preserve", preserve)
    monkeypatch.setattr(canary_driver, "_derive", lambda *a, **k: {})
    resource_policy = SimpleNamespace(catch_up_packs_per_hour=200)
    env = SimpleNamespace(workspace=object(), preservation_root=lambda: None, spool_root=None, spool_policy=None, registry=None,
                          resource_policy=resource_policy, clock=clock)
    return SimpleNamespace(env=env, clock=clock, taken=taken, packs=packs)


def test_the_tail_begins_a_pack_only_while_the_time_until_the_next_cycle_lasts(world):
    state: dict = {}
    waiting = intake._catch_up(world.env, state, ["uy_diario_ejemplo"], NOW, until=NOW + timedelta(seconds=100))
    assert state["catch_up"]["attempted"] == 4 and state["catch_up"]["preserved"] == 4          # begun at 0, 30, 60 and 90 seconds
    assert state["catch_up"]["stopped_because"] == "the time until the next cycle is spent"
    assert len(waiting) == 6 and world.taken == world.packs[:4]                                 # oldest first
    assert world.clock.now - NOW <= timedelta(seconds=100 + 30)                                 # over the end by one pack at most


def test_without_a_limit_of_time_the_hourly_budget_alone_bounds_the_catch_up(world):
    state: dict = {}
    waiting = intake._catch_up(world.env, state, ["uy_diario_ejemplo"], NOW)
    assert state["catch_up"]["attempted"] == 10 and not waiting and "stopped_because" not in state["catch_up"]


def test_at_the_start_of_a_cycle_the_backlog_is_counted_and_nothing_is_transferred(world):
    state = {"catch_up": {"attempted": 70, "preserved": 70, "backlog": 300, "at": "kept"}}
    waiting = intake._catch_up(world.env, state, ["uy_diario_ejemplo"], NOW, attempt=False)
    assert len(waiting) == 10 and not world.taken and world.clock.now == NOW
    assert state["catch_up"]["at"] == "kept"                                                    # the record of the last tail stays


def test_the_new_controller_is_a_quarter_and_adaptive_controller_and_the_old_one_is_not_changed():
    assert intake.CONTROLLER_6 in intake.CONTROLLERS and intake.CONTROLLER_6 in intake.ADAPTIVE_CONTROLLERS
    assert intake.CONTROLLER_6 in intake.QUARTER_CONTROLLERS
    assert intake.CONTROLLER_5 in intake.ADAPTIVE_CONTROLLERS and intake.CONTROLLER_5 != intake.CONTROLLER_6


def test_a_pack_of_failed_answers_has_no_body_to_read_back_and_is_not_a_failure(monkeypatch):
    from coprepan import pack

    failed = [SimpleNamespace(body_sha256=None)]
    mixed = [SimpleNamespace(body_sha256=None), SimpleNamespace(body_sha256="a" * 64)]
    workspace = SimpleNamespace(packs=object())
    monkeypatch.setattr(pack, "read_index", lambda directory, identifier: {"p-failed": failed, "p-mixed": mixed, "p-empty": []}[identifier])
    assert intake._holds_no_body(workspace, "p-failed") is True
    assert intake._holds_no_body(workspace, "p-mixed") is False and intake._holds_no_body(workspace, "p-empty") is False

    def broken(directory, identifier):
        raise pack.PackError("not sealed")
    monkeypatch.setattr(pack, "read_index", broken)
    assert intake._holds_no_body(workspace, "p-failed") is False
