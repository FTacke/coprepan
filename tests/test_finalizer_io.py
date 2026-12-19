"""The finalizer's reads (2026-12-19): what it reads is counted offline, with counting wrappers, and every reduction is shown to give the same
answer. The finalizer of ``in7-20261218-24h`` took about three hours and recorded no stage; the stages are now in the receipt, and three
reads that grew with the whole workspace or with the number of packs are bounded:

* the fetch records of the intake's runs are read from the packs that can hold them (the plan's outlets, the UTC days of the intake), once,
  not from **every** pack of the workspace three times (``fetch_records``, ``used_from_evidence``, ``reconcile_units``);
* the target's identity marker is read from the share once, not once per pack (``open_preserved_pack(cache=...)``);
* a sealed pack is read once per ``publish_units`` call, not once per run that touches it.

Unchanged, on purpose: every master of the intake's own packs is re-hashed on the share (``recovery.diagnose`` with ``master_scope``), and the
local audit of the whole workspace (``diagnose``): CPD-0037 keeps the finalizer's audit, and replacing it by the incremental check is an
operator decision (``docs/intake/preservation_async_design_2026-12-19.md``, D-F1).
"""

from __future__ import annotations

from datetime import timedelta

from coprepan import canary_driver as D, core_pipeline as C, exchange, intake as I, intake_adaptive as IA, pack
from test_adaptive_intake import budget, put_stock
from test_canary_findings import OTHER_WWW, OUTLET, WWW
from test_intake_async_preservation import Sim
from test_intake_interleaved import T0, sites  # noqa: F401  (sites: the fixture)
from test_quarter_intake import serve


def finished(tmp_path, sites, monkeypatch, *, cycles=2):  # noqa: F811
    """A /5 intake of two cycles (two runs that share the day's packs), and some older packs of the workspace that are not its own."""
    s = Sim(tmp_path, sites, monkeypatch, controller=I.CONTROLLER_5, worker=False, duration_seconds=3600 * cycles + 120)
    s.b.environment.resource_policy = None
    s.seed(5)                                                      # other days: packs the intake must not have to open
    s.b.run()
    return s


def counting(monkeypatch, module, name):
    calls: list = []
    real = getattr(module, name)

    def wrapper(*args, **kwargs):
        calls.append((args, kwargs))
        return real(*args, **kwargs)

    monkeypatch.setattr(module, name, wrapper)
    return calls


def test_the_records_come_from_the_packs_that_can_hold_them_and_are_the_same_as_from_the_whole_workspace(tmp_path, sites, monkeypatch):  # noqa: F811
    s = finished(tmp_path, sites, monkeypatch)
    state, plan, env = I.read_state(s.b.state_dir), s.b.plan, s.b.environment
    runs = set(state["run_ids"])
    ledger = env.workspace.ledger()
    everything = [r for r in D.fetch_records(env.workspace) if r["run_id"] in runs]
    scans = counting(monkeypatch, pack, "scan")
    records, scope = I._intake_records(env, plan, state, runs, ledger)
    assert sorted(r["fetch_id"] for r in records) == sorted(r["fetch_id"] for r in everything) and records
    scoped, total = len(I._scoped_packs(env, plan, state)), len(D.pack_ids(env.workspace))
    assert scoped < total and len(scans) == scoped                               # the five older packs were not opened
    assert scope.startswith(f"{scoped} packs by outlet and day")


def test_a_scope_the_ledger_contradicts_falls_back_to_the_whole_workspace_and_says_so(tmp_path, sites, monkeypatch):  # noqa: F811
    s = finished(tmp_path, sites, monkeypatch)
    state, plan, env = I.read_state(s.b.state_dir), s.b.plan, s.b.environment
    runs = set(state["run_ids"])
    monkeypatch.setattr(D, "pack_ids_in_scope", lambda *args, **kwargs: [])        # a scope that is wrong (a pack named for another day, say)
    records, scope = I._intake_records(env, plan, state, runs, env.workspace.ledger())
    assert scope.startswith("whole workspace")
    assert sorted(r["fetch_id"] for r in records) == sorted(r["fetch_id"] for r in D.fetch_records(env.workspace) if r["run_id"] in runs)


def test_the_finalization_reads_the_targets_marker_through_one_resolved_cache_and_says_where_its_time_went(tmp_path, sites, monkeypatch):  # noqa: F811
    s = finished(tmp_path, sites, monkeypatch)
    opened = counting(monkeypatch, C, "open_preserved_pack")
    resolved = counting(monkeypatch, C, "content_index")
    receipt = I.finalize(s.b.plan, s.b.state_dir, s.b.environment)
    assert receipt["verification"]["status"] == "PASS", receipt["verification"]["checks"]
    assert opened and all(kwargs.get("cache") is not C._RESOLVE and "cache" in kwargs for _, kwargs in opened)    # the cache was handed in, never resolved per pack
    assert len([1 for _, kwargs in opened if "cache" in kwargs]) == len(opened)
    assert len(resolved) < len(opened) + 4                                                                   # not one resolution (one marker read) per pack on top
    assert set(receipt["stage_seconds"]) >= {"records_and_ledger", "bodies_read_back", "recovery_diagnosis", "budget_accounting"}
    assert receipt["records_scope"].split(" ")[1] == "packs"


def test_a_sealed_pack_is_read_once_per_publication_whatever_the_number_of_runs_that_touch_it(tmp_path, sites, monkeypatch):  # noqa: F811
    s = finished(tmp_path, sites, monkeypatch)
    state = I.read_state(s.b.state_dir)
    held = state["adaptive"]
    runs = set(state["run_ids"])
    assert len(runs) >= 2
    for run_id in runs:                                             # as after a process that ended before it could publish
        unit = exchange.unit_path(s.b.workspace.root, s.b.plan["intake_id"], run_id)
        assert unit.exists()
        unit.rename(unit.with_suffix(".moved"))
    packs = sorted(D.pack_ids_in_scope(s.b.workspace, [OUTLET], "20000101", "29991231"))
    held["unpublished"] = {run_id: packs for run_id in runs}
    scans = counting(monkeypatch, pack, "scan")
    IA.publish_units(s.b.environment, s.b.plan, state, s.b.state_dir)
    per_pack = [args[1] for args, _ in scans]
    assert per_pack and len(per_pack) == len(set(per_pack))                       # each pack opened once, however many runs name it
