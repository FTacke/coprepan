"""CPD-0079: the daily backup's verification is incremental and resumable, and the working-state plan keeps every dependency.

* a new dated copy verifies the required states and whatever is new, changed, left out or due; unchanged states are carried and
  never listed as verified; ``verification_complete`` is false while anything is neither;
* what a run does not finish is taken up by the next run, the same day or later; a damaged object or a failed state is never
  carried over;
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

from test_csd_ops_repairs import _chain, _flip_a_byte, _segments_of  # noqa: E402
from test_csd_store import build, doc  # noqa: E402

from coprepan.csd import backup, backup_verify, compaction, copying, lifecycle, preserve, release as R, retention, verify  # noqa: E402
from coprepan.csd.store import Store  # noqa: E402


def _later(days: float) -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)


def _setup(tmp_path):
    store = _chain(tmp_path)                       # required: r1, s1 (release) and s4 (head); s2 and s3 are history
    root = tmp_path / "csd"
    root.mkdir()
    return store, root


def _run(store, root, day, **kw):
    out = backup.run_backup(store.root, root, keep=7, today=day, **kw)
    return out, backup.read_record(root / day)


def _log(root):
    return [json.loads(x) for x in (root / backup.LOG).read_text(encoding="utf-8").splitlines()]


def _freeze_again(store, spec, state, previous):
    """A further working state with the binding of ``previous`` (as an intake's new state: new files, shared objects)."""
    documents, cluster_of, binding, _groups = R.binding_of(store, previous)
    R.freeze(store, spec, state_id=state, kind="working_state", documents=documents, cluster_of=cluster_of, binding=binding,
             previous=previous)


# --- carrying -------------------------------------------------------------------------------------------------------------------------


def test_the_next_copy_carries_unchanged_states_and_never_calls_them_verified(tmp_path):
    store, root = _setup(tmp_path)
    _out, first = _run(store, root, "2026-12-01")
    assert sorted(first["verified"]) == ["r1", "s1", "s2", "s3", "s4"] and first["carried"] == {} and first["verification_complete"] is True
    out, second = _run(store, root, "2026-12-02")
    assert out["outcome"] == "COPIED" and second["verification_complete"] is True and second["not_verified"] == []
    assert sorted(second["verified"]) == ["r1", "s1", "s4"] and sorted(second["carried"]) == ["s2", "s3"]
    assert second["carried"]["s2"]["verified_on"] == "2026-12-01" and second["carried"]["s2"]["copy_id"] == first["copy_id"]
    assert second["carried"]["s2"]["verified_utc"] == first["verified"]["s2"]["verified_utc"]
    oldest = min(first["verified"][s]["verified_utc"] for s in ("s2", "s3"))
    assert second["oldest_verification_utc"] == oldest < second["verified"]["s4"]["verified_utc"]
    copy = Store(root / "2026-12-02" / "store")
    assert verify.check_seal(copy, "s4") == [] and "no verification seal" in verify.check_seal(copy, "s2")[0]
    # every object a carried state reads was hashed on THIS copy
    hashed = {e["object"] for e in (json.loads(x) for x in copy.evidence_path.read_text(encoding="utf-8").splitlines())
              if e["statement"] == "fixity" and e["copy"] == copy.copy_id and e["result"] == "OK"}
    assert _segments_of(copy, "s2") | _segments_of(copy, "s3") <= hashed
    # carried a second time: the age still counts from the one full verification, not from the carry
    _out, third = _run(store, root, "2026-12-03")
    assert third["carried"]["s2"]["verified_utc"] == first["verified"]["s2"]["verified_utc"]
    assert third["carried"]["s2"]["verified_on"] == "2026-12-01"


def test_the_preservation_step_and_the_retention_proof_accept_a_copy_with_carried_states(tmp_path):
    store, root = _setup(tmp_path)
    _run(store, root, "2026-12-01")
    _out, record = _run(store, root, "2026-12-02")
    assert record["carried"] and preserve.check_source(root / "2026-12-02", record) == []
    ref = retention.reference_copy(root, require_preservation=False)["copy"]
    assert ref["date"] == "2026-12-02" and ref["carried_states"] == 2 and "s2" in ref["verified_states"]
    proof = retention.state_proof(store, ref, "s2", deep=True)
    assert proof["ok"] is True and "full verification" in proof["basis"] and "2026-12-01" in proof["basis"]
    # and it still refuses a copy that changed: an object only the carried states read
    only_history = _segments_of(store, "s2") - _segments_of(store, "s1") - _segments_of(store, "s4") - _segments_of(store, "r1")
    assert only_history
    _flip_a_byte(root / "2026-12-02" / "store", sorted(only_history)[0])
    assert any("since it was hashed" in p for p in preserve.check_source(root / "2026-12-02", record))


def test_a_state_past_the_reverification_age_is_verified_again_or_the_copy_says_it_is_not(tmp_path):
    store, root = _setup(tmp_path)
    _run(store, root, "2026-12-01")
    _out, short = _run(store, root, "2026-12-02", verify_budget_seconds=0, now=_later(31))
    assert short["verification_complete"] is False and short["carried"] == {}
    assert [(x["state"], "older than 30 days" in x["why"]) for x in short["not_verified"]] == [("s3", True), ("s2", True)]
    out, fresh = _run(store, root, "2026-12-03", now=_later(31))
    assert sorted(fresh["verified"]) == ["r1", "s1", "s2", "s3", "s4"] and fresh["verification_complete"] is True
    assert out["copy"]["verification"]["planned"]["overdue"] == 2


def test_a_carried_proof_that_has_aged_past_the_limit_proves_nothing_even_on_a_complete_copy(tmp_path):
    store, root = _setup(tmp_path)
    _run(store, root, "2026-12-01")
    _run(store, root, "2026-12-02")                              # complete, s2 and s3 carried; then no backup runs any more
    ref = retention.reference_copy(root, require_preservation=False)["copy"]
    assert retention.state_proof(store, ref, "s2", now=_later(29))["ok"] is True
    late = retention.state_proof(store, ref, "s2", now=_later(31))
    assert late["ok"] is False and late["why"].startswith("CARRIED_PROOF_TOO_OLD")
    assert retention.state_proof(store, ref, "s4", now=_later(31))["ok"] is True          # verified on the copy itself
    undated = {**ref, "record": {**ref["record"], "carried": {"s2": {**ref["record"]["carried"]["s2"], "verified_utc": None}}}}
    assert retention.state_proof(store, undated, "s2")["ok"] is False


@pytest.mark.parametrize("damage", ["unreadable", "not_ok", "no_time", "no_fingerprint"])
def test_a_missing_or_invalid_proof_is_no_basis_and_the_state_is_verified_again(tmp_path, damage):
    store, root = _setup(tmp_path)
    _run(store, root, "2026-12-01")
    path = root / "2026-12-01" / backup.RECORD
    if damage == "unreadable":
        path.write_text("{", encoding="utf-8")
    else:
        record = json.loads(path.read_text(encoding="utf-8"))
        if damage == "not_ok":
            record["ok"] = False
        else:
            for entry in record["verified"].values():
                entry.pop("verified_utc" if damage == "no_time" else "fingerprint")
        path.write_text(json.dumps(record), encoding="utf-8")
    _out, second = _run(store, root, "2026-12-02")
    assert second["carried"] == {} and sorted(second["verified"]) == ["r1", "s1", "s2", "s3", "s4"]
    assert second["verification_complete"] is True


def test_the_oldest_carried_states_are_reverified_before_they_all_fall_due(tmp_path):
    store, root = _setup(tmp_path)
    _run(store, root, "2026-12-01")
    _out, record = _run(store, root, "2026-12-02", now=_later(2))
    # two historical states, a cycle of 30 - 5 runs: one a day, the oldest first
    assert record["verification"]["planned"]["slice"] == 1 and record["verification_complete"] is True
    assert len(record["carried"]) == 1 and set(record["carried"]) < {"s2", "s3"} and len(record["verified"]) == 4
    # with no time for the slice the state stays carried: it is not overdue
    _out, tight = _run(store, root, "2026-12-03", verify_budget_seconds=0, now=_later(2))
    assert tight["verification_complete"] is True and tight["not_verified"] == [] and sorted(tight["carried"]) == ["s2", "s3"]


def test_changed_inputs_are_verified_again(tmp_path):
    store, spec, *_ = build(tmp_path / "s", [doc(i, country=c, month=m) for i, (c, m) in
                                             enumerate([("ar", "2026-12"), ("mx", "2026-12"), ("ar", "2026-11")])], staging=True)
    for state, previous in (("s2", "s1"), ("s3", "s2")):
        _freeze_again(store, spec, state, previous)
    root = tmp_path / "csd"
    root.mkdir()
    _run(store, root, "2026-12-01")
    assert compaction.compact(Store(store.root), "tokens", "text")["written"]        # s2's parts are now read from other objects
    out, record = _run(Store(store.root), root, "2026-12-02")
    assert out["copy"]["verification"]["planned"]["changed"] == 1 and "s2" in record["verified"] and record["carried"] == {}
    assert record["verification_complete"] is True
    _out, after = _run(Store(store.root), root, "2026-12-03")
    assert sorted(after["carried"]) == ["s2"]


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


def test_a_run_that_is_killed_leaves_what_it_verified_and_the_same_day_carries_on(tmp_path, monkeypatch):
    store, root = _setup(tmp_path)
    real = verify.verify_state

    def killed(copy, state, **kw):
        if state == "s2":
            raise KeyboardInterrupt
        return real(copy, state, **kw)

    monkeypatch.setattr(verify, "verify_state", killed)
    with pytest.raises(KeyboardInterrupt):
        backup.run_backup(store.root, root, keep=7, today="2026-12-01")
    record = backup.read_record(root / "2026-12-01")
    assert record["verification_complete"] is False and {"r1", "s1", "s4"} <= set(record["verified"])
    assert "s2" in [x["state"] for x in record["not_verified"]]
    monkeypatch.undo()
    asked = []
    monkeypatch.setattr(verify, "verify_state", lambda copy, state, **kw: asked.append(state) or real(copy, state, **kw))
    out, after = _run(store, root, "2026-12-01")
    assert out["outcome"] == "RESUMED" and backup.EXIT_CODES["RESUMED"] == 0
    assert after["verification_complete"] is True and after["copy_id"] == record["copy_id"] and after["at"] == record["at"]
    assert asked and not set(asked) & set(record["verified"])                   # nothing verified on this copy is done again
    assert sorted(after["verified"]) == ["r1", "s1", "s2", "s3", "s4"]
    again, _rec = _run(store, root, "2026-12-01")
    assert again["outcome"] == "ALREADY_VERIFIED"


def test_a_copy_that_another_run_is_still_verifying_is_not_continued(tmp_path):
    store, root = _setup(tmp_path)
    _out, record = _run(store, root, "2026-12-01", verify_budget_seconds=0)
    marker = backup.read_started(root / "2026-12-01")
    marker.pop("ended")                                                          # as a live run's: no end, a live process
    (root / "2026-12-01" / backup.STARTED).write_text(json.dumps(marker), encoding="utf-8")
    before = (root / "2026-12-01" / backup.RECORD).read_bytes()
    out, _rec = _run(store, root, "2026-12-01")
    assert out["outcome"] == "BLOCKED_ACTIVE" and backup.EXIT_CODES["BLOCKED_ACTIVE"] == 3
    assert (root / "2026-12-01" / backup.RECORD).read_bytes() == before and record["verification_complete"] is False


def test_what_one_day_leaves_out_the_next_day_takes_up(tmp_path):
    store, root = _setup(tmp_path)
    out, first = _run(store, root, "2026-12-01", verify_budget_seconds=0)
    assert first["verification_complete"] is False and sorted(x["state"] for x in first["not_verified"]) == ["s2", "s3"]
    assert "NOT verified" in first["verification_scope"]
    # an incompletely verified copy can still be transferred: the listed states claim nothing (CPD-0070 lists them again)
    assert preserve.check_source(root / "2026-12-01", first) == []
    status = backup.status(root)
    assert any(a.startswith("VERIFICATION_INCOMPLETE: 2 state(s)") for a in status["attention"]) and status["not_verified_states"] == 2
    _out, second = _run(store, root, "2026-12-02")
    assert second["verification_complete"] is True and {"s2", "s3"} <= set(second["verified"])
    assert not any(a.startswith("VERIFICATION_INCOMPLETE") for a in backup.status(root)["attention"])


def test_a_damaged_object_of_a_carried_state_is_found_and_the_state_is_not_carried_again(tmp_path):
    store, root = _setup(tmp_path)
    _run(store, root, "2026-12-01")
    only_history = _segments_of(store, "s2") - _segments_of(store, "s1") - _segments_of(store, "s4") - _segments_of(store, "r1") \
        - _segments_of(store, "s3")
    assert only_history
    _flip_a_byte(store.root, sorted(only_history)[0])
    out, record = _run(store, root, "2026-12-02")
    assert out["outcome"] == "VERIFY_FAILED" and record is None and out["copy"]["failed"] == ["s2"]
    assert [e["state"] for e in _log(root) if e["event"] == "state_failed"] == ["s2"]
    assert "s2" not in backup_verify.basis(root)[0] and "s3" in backup_verify.basis(root)[0]
    out, record = _run(store, root, "2026-12-03")                               # still damaged: still found, never carried
    assert out["outcome"] == "VERIFY_FAILED" and record is None


def test_a_failure_after_the_record_was_published_withdraws_it(tmp_path, monkeypatch):
    store, root = _setup(tmp_path)
    real = verify.verify_state
    seen = []

    def failing(copy, state, **kw):
        if state == "s2":
            seen.append((root / "2026-12-01" / backup.RECORD).is_file())
            return {"ok": False, "outcome": "INJECTED_FAILURE"}
        return real(copy, state, **kw)

    monkeypatch.setattr(verify, "verify_state", failing)
    out, record = _run(store, root, "2026-12-01")
    assert seen == [True]                                                        # published once the required states had passed
    assert out["outcome"] == "VERIFY_FAILED" and record is None and (root / "2026-12-01" / backup.RETRACTED).is_file()
    assert backup.classify(root)["unverified"] == ["2026-12-01"]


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


# --- expected against present (night audit 2026-12-30) --------------------------------------------------------------------------------


def _remove_state(store, name):
    import shutil

    for path in store.release_dir(name).rglob("*"):
        os.chmod(path, 0o644)
    shutil.rmtree(store.release_dir(name))


def test_a_state_the_registry_records_and_the_store_lost_is_reported_and_nothing_is_pruned(tmp_path):
    store, root = _setup(tmp_path)
    backup.run_backup(store.root, root, keep=1, today="2026-12-01")
    _remove_state(store, "s2")
    out = backup.run_backup(store.root, root, keep=1, today="2026-12-02")
    assert out["outcome"] == "STATES_MISSING" and out["states_missing"] == ["s2"] and backup.EXIT_CODES[out["outcome"]] == 1
    assert (root / "2026-12-01").is_dir()                                        # the copy that still holds s2
    assert any(a.startswith("STATES_MISSING") for a in backup.status(root)["attention"])
    again = backup.run_backup(store.root, root, keep=1, today="2026-12-02")
    assert again["outcome"] == "STATES_MISSING"


def test_a_state_lost_together_with_its_registry_line_is_found_through_the_earlier_copy(tmp_path):
    store, root = _setup(tmp_path)
    backup.run_backup(store.root, root, keep=1, today="2026-12-01")
    registry = sorted(store.root.rglob("REGISTRY*.jsonl"))[-1]
    lines = registry.read_bytes().splitlines(keepends=True)
    assert b'"r1"' in lines[-1]
    registry.write_bytes(b"".join(lines[:-1]))
    _remove_state(store, "r1")
    out = backup.run_backup(store.root, root, keep=1, today="2026-12-02")
    assert out["outcome"] == "STATES_MISSING" and out["states_missing"] == ["r1"] and (root / "2026-12-01").is_dir()


def test_a_retired_state_is_not_missing(tmp_path):
    store, root = _setup(tmp_path)
    backup.run_backup(store.root, root, keep=7, today="2026-12-01")
    retention._journal_append(Store(store.root), {"event": "STATE_RETIRED", "state": "s2"})
    _remove_state(store, "s2")
    out = backup.run_backup(store.root, root, keep=7, today="2026-12-02")
    assert out["outcome"] == "COPIED"
