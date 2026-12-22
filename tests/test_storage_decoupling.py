"""CPD-0051: a slow-but-usable share permits throttled maintenance only; the persistent spool on another device; the throttled,
verified drain. Synthetic material only (the recorded canary of test_core_pipeline)."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from coprepan import core_pipeline as C, outage_spool, preservation, resource_policy as R
from coprepan.storage_roots import StorageRootUnreachable
from test_core_pipeline import T0, Canary

REPOSITORY = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)          # a Friday, 13:00 in Berlin: a maintenance day, no quiet window


def policy(slow_share=True):
    doc = json.loads((REPOSITORY / "config" / "resource_policy.json").read_text(encoding="utf-8"))
    if not slow_share:
        doc.pop("slow_share")
    return R.parse_policy(doc)


def advisory(tmp_path, **fields):
    doc = {"schema": R.SIBLING_SCHEMA, "reachable": True, "mode": "NORMAL", "share_slow": True, "last_probe_s": 1.5,
           "last_probe_utc": (NOW - timedelta(seconds=30)).isoformat(), "verdict": {"at": NOW.isoformat(), "decision": "CONTINUE"}}
    doc.update(fields)
    path = tmp_path / "preservation_mode_state.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return {R.SIBLING_SIGNAL_VARIABLE: str(path)}


# --- the reading of SHARE_SLOW ------------------------------------------------------------------------------------------


def test_the_policy_in_force_reads_slow_share_and_refuses_unknown_keys():
    p = policy()
    assert p.version == "2026-12-20.1" and p.slow_share["usable_max_probe_seconds"] == 5.0     # 2026-12-20.1 (CPD-0068) added local_first only
    doc = json.loads((REPOSITORY / "config" / "resource_policy.json").read_text(encoding="utf-8"))
    doc["slow_share"]["extra"] = 1
    with pytest.raises(R.ResourcePolicyError, match="slow_share"):
        R.parse_policy(doc)
    assert policy(slow_share=False).slow_share is None


@pytest.mark.parametrize("fields, held", [
    ({}, False),                                                    # slow by CO.RA.PAN's relative rule, but 1.5 s and NORMAL/CONTINUE
    ({"last_probe_s": 6.0}, True),                                  # slower than the usable limit
    ({"last_probe_s": None}, True),                                 # no measurement: held
    ({"mode": "RECOVERING", "share_slow": False}, True),            # recovering: held as before
    ({"verdict": {"at": NOW.isoformat(), "decision": "PAUSE"}}, True),   # CO.RA.PAN itself does not continue
    ({"reachable": False}, True),                                   # degraded
    ({"share_slow": False}, False),                                 # normal
])
def test_maintenance_is_held_only_when_the_share_is_not_usable(tmp_path, fields, held):
    env = advisory(tmp_path, **fields)
    hold = R.maintenance_hold(policy(), tmp_path, NOW, env)
    assert (hold is not None) is held
    throttle = R.maintenance_throttle(policy(), NOW, env)
    if not held and fields == {}:
        assert throttle["mode"] == "TRICKLE" and throttle["packs_per_step"] == 20 and throttle["backup_max_minutes"] == 30
    if fields.get("share_slow") is False:
        assert throttle is None


def test_without_the_new_section_every_slow_observation_holds_as_before(tmp_path):
    assert R.maintenance_hold(policy(slow_share=False), tmp_path, NOW, advisory(tmp_path))[0] == R.DEFERRED_RESOURCE_PRIORITY


def test_pause_calendar_and_quiet_windows_still_hold_a_usable_slow_share(tmp_path):
    env = advisory(tmp_path)
    saturday = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
    assert R.maintenance_hold(policy(), tmp_path, saturday.replace(), {**env, R.SIBLING_SIGNAL_VARIABLE: env[R.SIBLING_SIGNAL_VARIABLE]}) is not None
    night = datetime(2026, 12, 4, 3, 0, tzinfo=timezone.utc)        # 04:00 Berlin: CO.RA.PAN's night window
    assert R.maintenance_hold(policy(), tmp_path, night, env)[0] == R.DEFERRED_RESOURCE_PRIORITY
    (tmp_path / R.STATE_DIRECTORY).mkdir()
    R.pause_path(tmp_path).write_text("operator", encoding="utf-8")
    assert R.maintenance_hold(policy(), tmp_path, NOW, env) is not None


def test_the_share_gate_opens_transfers_for_a_usable_slow_share_only(tmp_path):
    runtime = tmp_path / "rt"
    runtime.mkdir()
    gate = R.ShareGate(runtime, policy(), env=advisory(tmp_path), clock=lambda: NOW)
    assert gate.closed_because(transfer=True) is None
    gate = R.ShareGate(runtime, policy(), env=advisory(tmp_path, last_probe_s=9.0), clock=lambda: NOW)
    assert "new preservation transfers wait" in gate.closed_because(transfer=True)
    gate = R.ShareGate(runtime, policy(slow_share=False), env=advisory(tmp_path), clock=lambda: NOW)
    assert gate.closed_because(transfer=True) is not None


# --- the spool on another device and the throttled drain ------------------------------------------------------------------


def pending_canary(tmp_path):
    c = Canary(tmp_path)
    c.acquire()

    def refused():
        raise StorageRootUnreachable("held by the resource policy")

    result = C.preserve_pack(c.workspace, c.pack_id, preservation_root=refused, now=T0 + timedelta(hours=8))
    assert result.state == preservation.STATE_PENDING and result.route == C.ROUTE_WORKSPACE
    return c


SPOOL = outage_spool.SpoolPolicy(min_free_bytes=0, max_spool_bytes=10 ** 9)


def test_a_pending_pack_is_spooled_verified_without_contacting_the_primary_and_idempotently(tmp_path):
    c = pending_canary(tmp_path)
    spool = tmp_path / "spool"
    spool.mkdir()
    out = C.spool_pending_pack(c.workspace, c.pack_id, spool_root=spool, spool_policy=SPOOL, reason="deferred", now=T0 + timedelta(hours=9))
    assert out["spooled"] is True
    records = outage_spool.pending_records(spool)
    assert {r["area"] for r in records} == {C.AREA_PACKS, C.AREA_INDEXES} and all(r["state"] == preservation.STATE_PENDING for r in records)
    assert not any(c.root.rglob("*.warc.gz"))                       # the primary was not touched
    assert set(c.workspace.ledger().states().values()) == {"PRESERVATION_PENDING", "FETCH_FAILED"}
    before = sorted(p.read_bytes() for p in spool.rglob("*") if p.is_file())
    C.spool_pending_pack(c.workspace, c.pack_id, spool_root=spool, spool_policy=SPOOL, reason="deferred", now=T0 + timedelta(hours=10))
    assert sorted(p.read_bytes() for p in spool.rglob("*") if p.is_file()) == before
    assert (c.workspace.packs / f"{c.pack_id}.warc.gz").is_file()  # the workspace copy stays


def test_a_spool_without_room_refuses_and_marks_nothing(tmp_path):
    c = pending_canary(tmp_path)
    with pytest.raises(outage_spool.SpoolCapacityExceeded):
        C.spool_pending_pack(c.workspace, c.pack_id, spool_root=tmp_path / "spool",
                             spool_policy=outage_spool.SpoolPolicy(min_free_bytes=0, max_spool_bytes=10), reason="deferred", now=T0)
    assert outage_spool.pending_records(tmp_path / "spool") == []
    assert "PRESERVATION_PENDING" in set(c.workspace.ledger().states().values())


def test_an_interrupted_spooling_is_completed_by_running_it_again(tmp_path, monkeypatch):
    c = pending_canary(tmp_path)
    spool = tmp_path / "spool"
    spool.mkdir()
    calls = {"n": 0}
    real = outage_spool.write_bytes_atomic

    def crash_on_second_record(path, data):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("power lost")
        return real(path, data)

    monkeypatch.setattr(outage_spool, "write_bytes_atomic", crash_on_second_record)
    with pytest.raises(OSError):
        C.spool_pending_pack(c.workspace, c.pack_id, spool_root=spool, spool_policy=SPOOL, reason="deferred", now=T0)
    monkeypatch.setattr(outage_spool, "write_bytes_atomic", real)
    assert len(outage_spool.pending_records(spool)) == 1
    C.spool_pending_pack(c.workspace, c.pack_id, spool_root=spool, spool_policy=SPOOL, reason="deferred", now=T0)
    assert len(outage_spool.pending_records(spool)) == 2


def test_the_throttled_drain_preserves_verifies_releases_and_confirms_the_ledger(tmp_path):
    c = pending_canary(tmp_path)
    spool = tmp_path / "spool"
    spool.mkdir()
    C.spool_pending_pack(c.workspace, c.pack_id, spool_root=spool, spool_policy=SPOOL, reason="deferred", now=T0)

    def away():
        raise StorageRootUnreachable("still held")

    held = C.drain_spooled_packs(c.workspace, spool_root=spool, preservation_root=away, now=T0, limit=2)
    assert held["packs_preserved"] == [] and len(outage_spool.pending_records(spool)) == 2   # nothing released, nothing lost
    first = C.drain_spooled_packs(c.workspace, spool_root=spool, preservation_root=lambda: c.root, now=T0, limit=1)
    assert first["packs_preserved"] == [] and len(outage_spool.pending_records(spool)) == 1  # half a pack is not preserved
    second = C.drain_spooled_packs(c.workspace, spool_root=spool, preservation_root=lambda: c.root, now=T0, limit=1)
    assert second["packs_preserved"] == [c.pack_id] and outage_spool.pending_records(spool) == []
    assert set(c.workspace.ledger().states().values()) == {"RAW_PRESERVED", "FETCH_FAILED"}
    assert preservation.verify_master(c.root, C.AREA_PACKS, c.pack_id) and preservation.verify_master(c.root, C.AREA_INDEXES, c.pack_id)
    again = C.spool_pending_pack(c.workspace, c.pack_id, spool_root=spool, spool_policy=SPOOL, reason="deferred", now=T0)
    assert again["spooled"] is False                               # a preserved pack is not spooled again


def test_the_drain_hands_the_manifest_cache_to_every_promotion(tmp_path, monkeypatch):
    c = pending_canary(tmp_path)
    spool = tmp_path / "spool"
    spool.mkdir()
    C.spool_pending_pack(c.workspace, c.pack_id, spool_root=spool, spool_policy=SPOOL, reason="deferred", now=T0)
    marker = object()
    seen = []
    real = preservation.promote

    def spy(*args, **kwargs):
        seen.append(kwargs.get("content_index"))
        return real(*args, **{**kwargs, "content_index": None})

    monkeypatch.setattr(preservation, "promote", spy)
    monkeypatch.setattr(C, "content_index", lambda workspace, root: marker)
    C.drain_spooled_packs(c.workspace, spool_root=spool, preservation_root=lambda: c.root, now=T0, limit=2)
    assert seen == [marker, marker]                                # never a full scan of the share per object


def test_new_transfers_wait_in_the_quiet_windows_and_go_on_by_day(tmp_path):
    runtime = tmp_path / "rt"
    runtime.mkdir()
    env = advisory(tmp_path, share_slow=False)
    night = datetime(2026, 12, 4, 3, 0, tzinfo=timezone.utc)        # 04:00 Berlin
    assert "quiet window" in R.ShareGate(runtime, policy(), env=env, clock=lambda: night).closed_because(transfer=True)
    assert R.ShareGate(runtime, policy(), env=env, clock=lambda: night).closed_because() is None      # reads are not held
    assert R.ShareGate(runtime, policy(), env=env, clock=lambda: NOW).closed_because(transfer=True) is None
    assert R.ShareGate(runtime, policy(slow_share=False), env=env, clock=lambda: night).closed_because(transfer=True) is None


def test_the_intake_catch_up_is_throttled_under_a_slow_but_usable_share(tmp_path, monkeypatch):
    from coprepan import canary_driver, intake

    c = pending_canary(tmp_path)
    gate = R.ShareGate(c.workspace.root, policy(), env=advisory(tmp_path), clock=lambda: NOW)

    class Env:
        workspace = c.workspace
        preservation_root = gate.guard(lambda: c.root, transfer=True)
        spool_root = None
        spool_policy = None
        registry = None
        resource_policy = policy()
        clock = staticmethod(lambda: NOW)

    monkeypatch.setattr(intake, "_warm_cache", lambda *a: None)
    monkeypatch.setattr(intake, "_finish_open_packs", lambda env, ids: {})
    monkeypatch.setattr(canary_driver, "_derive", lambda *a, **k: {})
    state = {}
    waiting = intake._catch_up(Env(), state, ["uy_diario_ejemplo"], NOW)
    assert state["catch_up"]["throttle"] == "TRICKLE" and state["catch_up"]["preserved"] == 1 and not waiting
    assert state["catch_up"]["budget_left_this_hour"] <= 20


def test_a_drain_outside_the_calendar_needs_the_operators_order_and_that_order_never_overrides_the_pause_file_or_the_sibling(tmp_path):
    """2026-12-19: one authorised off-calendar maintenance. ``storage_spool.py drain --ignore-windows`` (as ``preservation_backup.py run``)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("storage_spool_under_test", REPOSITORY / "scripts" / "storage_spool.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    saturday = datetime(2026, 12, 19, 17, 0, tzinfo=timezone.utc)                        # 18:00 Berlin, a Saturday
    open_root = lambda: None                                                              # noqa: E731 -- a plain callable: no transfer hold
    held = tool.drain_hold(policy(), tmp_path, saturday, {}, open_root)
    assert held and "weekend" in held                                                     # by default: the calendar says no
    assert tool.drain_hold(policy(), tmp_path, saturday, {}, open_root, ignore_windows=True) is None
    (tmp_path / "state").mkdir(exist_ok=True)
    (tmp_path / "state" / "PAUSE_IO").write_text("release night\n", encoding="utf-8")
    assert tool.drain_hold(policy(), tmp_path, saturday, {}, open_root, ignore_windows=True).endswith("release night")   # the pause file always holds
    (tmp_path / "state" / "PAUSE_IO").unlink()
    degraded = {R.SIBLING_SIGNAL_VARIABLE: str(tmp_path / "degraded.json")}
    (tmp_path / "degraded.json").write_text(json.dumps({"schema": R.SIBLING_SCHEMA, "reachable": False, "mode": "DEGRADED", "share_slow": False,
                                                        "last_probe_utc": (saturday - timedelta(seconds=30)).isoformat(),
                                                        "verdict": {"at": saturday.isoformat(), "decision": "HOLD"}}), encoding="utf-8")
    assert tool.drain_hold(policy(), tmp_path, saturday, degraded, open_root, ignore_windows=True)               # a degraded share holds too
