"""CPD-0079 on the lasting copy (CPD-0089): the daily verification is incremental and resumable, and the working-state plan keeps
every dependency.

* what a run verified stands while its inputs are the same and it is young enough; whatever is new, changed, left out or due is
  verified; ``verification_complete`` is false while anything is neither;
* what a run does not finish is taken up by the next one;
* the lifecycle plan keeps chain starts, restatements and everything a release names, and names no candidate at all when a release
  record cannot be read (the plan of 2026-12-24 listed ``base-1`` as a candidate).

Needs the CANDIDATE pins pyarrow/duckdb; everything is written below ``tmp_path``.
"""

from __future__ import annotations

import datetime as dt
import json
import os

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("duckdb")

from test_csd_ops_repairs import _chain  # noqa: E402
from test_csd_store import build, doc  # noqa: E402

from coprepan.csd import backup, backup_verify, compaction, copying, lasting, lifecycle, release as R, retention, verify  # noqa: E402
from coprepan.csd.store import Store  # noqa: E402


def _later(days: float) -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)


def _setup(tmp_path):
    store = _chain(tmp_path)                       # required: r1, s1 (release) and s4 (head); s2 and s3 are history
    root = tmp_path / "csd"
    root.mkdir()
    return store, root


def _run(store, root, **kw):
    out = lasting.run_backup(store.root, root, reread_seconds=0, **kw)
    return out, backup.read_record(root / backup.LASTING)


def _freeze_again(store, spec, state, previous):
    """A further working state with the binding of ``previous`` (as an intake's new state: new files, shared objects)."""
    documents, cluster_of, binding, _groups = R.binding_of(store, previous)
    R.freeze(store, spec, state_id=state, kind="working_state", documents=documents, cluster_of=cluster_of, binding=binding,
             previous=previous)


# --- what stands and what is verified again ----------------------------------------------------------------------------------------------


def test_a_state_past_the_reverification_age_is_verified_again_or_the_copy_says_it_is_not(tmp_path):
    store, root = _setup(tmp_path)
    _run(store, root)
    _out, short = _run(store, root, verify_budget_seconds=0, now=_later(31))
    assert short["verification_complete"] is False and short["carried"] == {}
    assert sorted((x["state"], "older than 30 days" in x["why"]) for x in short["not_verified"]) == [("s2", True), ("s3", True)]
    _out, fresh = _run(store, root, now=_later(31))
    assert sorted(fresh["verified"]) == ["r1", "s1", "s2", "s3", "s4"] and fresh["verification_complete"] is True


def test_a_carried_proof_that_has_aged_past_the_limit_proves_nothing(tmp_path):
    store, root = _setup(tmp_path)
    _run(store, root)
    ref = retention.reference_copy(root, require_preservation=False)["copy"]
    entry = ref["record"]["verified"]["s2"]
    carried = {**ref, "record": {**ref["record"], "verified": {}, "carried": {"s2": {**entry, "verified_on": "2026-12-01"}}}}
    assert retention.state_proof(store, carried, "s2", now=_later(29))["ok"] is True
    late = retention.state_proof(store, carried, "s2", now=_later(31))
    assert late["ok"] is False and late["why"].startswith("CARRIED_PROOF_TOO_OLD")
    undated = {**carried, "record": {**carried["record"], "carried": {"s2": {**carried["record"]["carried"]["s2"], "verified_utc": None}}}}
    assert retention.state_proof(store, undated, "s2")["ok"] is False


@pytest.mark.parametrize("damage", ["no_time", "no_fingerprint"])
def test_a_missing_or_invalid_proof_is_no_basis_and_the_state_is_verified_again(tmp_path, monkeypatch, damage):
    store, root = _setup(tmp_path)
    _run(store, root)
    path = root / backup.LASTING / backup.RECORD
    record = json.loads(path.read_text(encoding="utf-8"))
    for entry in record["verified"].values():
        entry.pop("verified_utc" if damage == "no_time" else "fingerprint")
    path.write_text(json.dumps(record), encoding="utf-8")
    asked, real = [], verify.verify_state
    monkeypatch.setattr(verify, "verify_state", lambda copy, state, **kw: asked.append(state) or real(copy, state, **kw))
    _out, second = _run(store, root)
    assert {"s2", "s3"} <= set(asked) and second["verification_complete"] is True


def test_changed_inputs_are_verified_again(tmp_path):
    store, spec, *_ = build(tmp_path / "s", [doc(i, country=c, month=m) for i, (c, m) in
                                             enumerate([("ar", "2026-12"), ("mx", "2026-12"), ("ar", "2026-11")])], staging=True)
    for state, previous in (("s2", "s1"), ("s3", "s2")):
        _freeze_again(store, spec, state, previous)
    root = tmp_path / "csd"
    root.mkdir()
    _run(store, root)
    assert compaction.compact(Store(store.root), "tokens", "text")["written"]        # s2's parts are now read from other objects
    out, record = _run(Store(store.root), root)
    assert out["verification"]["verification"]["planned"]["changed"] >= 1 and record["verification_complete"] is True


def test_the_order_is_new_changed_left_out_overdue_then_the_slice():
    now = dt.datetime(2026, 12, 31, tzinfo=dt.timezone.utc)

    def entry(day, fingerprint="f"):
        return {"fingerprint": fingerprint, "verified_utc": f"2026-12-{day:02d}T00:00:00Z"}

    order = [("rel", "release"), ("head", "head")] + [(s, "other") for s in ("new2", "new1", "chg", "left", "due", "cur_old", "cur_new")]
    inputs = {s: {"fingerprint": "f"} for s, _t in order}
    known = {"chg": entry(30, "g"), "due": entry(1), "cur_old": entry(20), "cur_new": entry(30)}
    out = backup_verify.plan(order, inputs, known, {"left"}, reverify_days=29, now=now)
    assert out["required"] == ["rel", "head"] and out["must"] == ["new2", "new1", "chg", "left", "due"]
    assert out["slice"] == ["cur_old"] and out["carry"] == {"cur_old", "cur_new"}
    assert "cur_new" not in out["why"] and "older than 29 days" in out["why"]["due"]


# --- resuming -------------------------------------------------------------------------------------------------------------------------


def test_a_run_that_is_killed_leaves_what_it_verified_and_the_next_one_carries_on(tmp_path, monkeypatch):
    store, root = _setup(tmp_path)
    real = verify.verify_state

    def killed(copy, state, **kw):
        if state == "s2":
            raise KeyboardInterrupt
        return real(copy, state, **kw)

    monkeypatch.setattr(verify, "verify_state", killed)
    with pytest.raises(KeyboardInterrupt):
        lasting.run_backup(store.root, root)
    record = backup.read_record(root / backup.LASTING)
    assert record["verification_complete"] is False and {"r1", "s1", "s4"} <= set(record["verified"])
    assert "s2" in [x["state"] for x in record["not_verified"]]
    monkeypatch.undo()
    _out, after = _run(store, root)
    assert after["verification_complete"] is True and after["copy_id"] == record["copy_id"]
    assert sorted(after["verified"]) == ["r1", "s1", "s2", "s3", "s4"]


def test_what_one_run_leaves_out_the_next_one_takes_up(tmp_path):
    store, root = _setup(tmp_path)
    _out, first = _run(store, root, verify_budget_seconds=0)
    assert first["verification_complete"] is False and sorted(x["state"] for x in first["not_verified"]) == ["s2", "s3"]
    assert "NOT verified" in first["verification_scope"]
    status = backup.status(root)
    assert any(a.startswith("VERIFICATION_INCOMPLETE: 2 state(s)") for a in status["attention"]) and status["not_verified_states"] == 2
    _out, second = _run(store, root)
    assert second["verification_complete"] is True and {"s2", "s3"} <= set(second["verified"])
    assert not any(a.startswith("VERIFICATION_INCOMPLETE") for a in backup.status(root)["attention"])


# --- the working-state plan -----------------------------------------------------------------------------------------------------------


def _releases(tmp_path):
    """base-1 -> base-2 (a declared restatement) -> w1 -> w2 -> w3, a release from base-2 and one from w2."""
    store, spec, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    documents, cluster_of, binding, _groups = R.binding_of(store, "s1")

    def freeze(state, previous, provenance=None):
        R.freeze(store, spec, state_id=state, kind="working_state", documents=documents, cluster_of=cluster_of, binding=binding,
                 previous=previous, provenance=provenance)

    freeze("s2", "s1", {"builder": "restate", "kind": "csd-status-restatement/v1", "decision": "T-RESTATE", "from_state": "s1"})
    for state, previous in (("s3", "s2"), ("s4", "s3"), ("s5", "s4"), ("s6", "s5")):
        freeze(state, previous)
    R.freeze_release(store, spec, from_state="s4", release_id="r1", without_layers=["meta"],
                     decision={"id": "T-1", "by": "test", "at": "2026-12-15"})
    return Store(store.root)


def test_the_plan_keeps_the_chain_start_and_restatements_that_it_listed_as_candidates(tmp_path):
    store = _releases(tmp_path)
    out = lifecycle.plan(store, keep_last=1)
    assert out["candidates"] == ["s3", "s5"]
    assert "chain start (no previous state)" in out["kept"]["s1"]                # base-1 on the real store: listed until now
    assert any(w.startswith("declared restatement (T-RESTATE)") for w in out["kept"]["s2"])
    assert any("s2 restates it" in w for w in out["kept"]["s1"])
    assert "release r1 frozen from it" in out["kept"]["s4"]
    # kept for retention, but no release tier of the verification order
    tiers = dict(copying.verification_order(store))
    assert tiers["s1"] == "base" and tiers["s2"] == "other" and tiers["s4"] == "release"


@pytest.mark.parametrize("damage", ["release_unreadable", "release_gone", "release_altered", "named_state_gone", "working_unreadable"])
def test_the_plan_names_no_candidate_when_a_release_record_cannot_be_established(tmp_path, damage):
    store = _releases(tmp_path)
    record = lambda s: store.release_dir(s) / "CSD_RELEASE.json"  # noqa: E731
    target = {"release_unreadable": "r1", "release_altered": "r1", "working_unreadable": "s3"}.get(damage)
    if damage in ("release_unreadable", "working_unreadable"):
        os.chmod(record(target), 0o644)
        record(target).write_text("{not json", encoding="utf-8")
    elif damage == "release_altered":
        data = json.loads(record(target).read_text(encoding="utf-8"))
        data["previous_release"], data["provenance"] = None, {}
        os.chmod(record(target), 0o644)
        record(target).write_text(json.dumps(data), encoding="utf-8")
    else:
        os.replace(store.release_dir("r1" if damage == "release_gone" else "s4"), tmp_path / "moved")
    with pytest.raises(lifecycle.LifecycleRefused, match="no candidate|unknown"):
        lifecycle.plan(Store(store.root), keep_last=1)
    with pytest.raises(lifecycle.LifecycleRefused):
        retention.gather(Store(store.root))
