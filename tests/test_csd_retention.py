"""Retention of the press CSD (audit closure 2026-12-22, order section 8): the planner, the guarded execution, the restore, and the
read-only check of unfinished backup directories. Everything on synthetic stores below ``tmp_path``; the live store, the share and
the real backup root are never touched.

The rule these tests pin (the same in meaning as CO.RA.PAN's): compaction merges and proves equality; a segment bound by a release,
by a retained working state, or not yet protected in its compacted form is NEVER a candidate; retiring working-state-only segments
and old working states is a separate, listed, proven step whose execution needs a recorded operator decision that names the
rule (there is no default period), is bounded, restartable and never creates a hold; the protection copies stay verifiable.

Needs the CANDIDATE pins pyarrow/duckdb.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
from pathlib import Path

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("duckdb")

from test_csd_store import SPEC, TYPES, doc, read_tokens  # noqa: E402

from coprepan.csd import backup, backup_coverage, compaction, copying, lifecycle, preserve, release as R, retention, spec as S, verify  # noqa: E402
from coprepan.csd.intake import Intake  # noqa: E402
from coprepan.csd.store import Store, StoreError  # noqa: E402

DAY = dt.timedelta(days=1)


def _now_plus(days: float) -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)


def _snap(root: Path) -> dict[str, tuple[int, int]]:
    return {p.relative_to(root).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(root.rglob("*")) if p.is_file()}


def _bound(store: Store, state: str) -> set[str]:
    return retention._bound_segments(store, state)


class World:
    """s1 (docs 0-5), s2 (+3 docs), s3 (+3 docs), r1 = a release frozen from s1, the daily compaction, s4 = the head (binds the compacted
    locations). BACKUP copy of 2026-12-17, preserved on the (local stand-in) PRESERVATION root."""

    def __init__(self, tmp_path: Path, *, compact_first: bool = True, backup_it: bool = True, preserve_it: bool = True):
        raw = json.loads(json.dumps(SPEC))
        raw["layers"]["meta"]["status"] = "ACCEPTED_WITH_LIMITATION"
        self.spec = S.load(raw)
        self.root = tmp_path / "s"
        self.tmp = tmp_path
        store = Store(self.root, create=True)
        store.register_types(TYPES, source="test")
        docs1 = [doc(i, country=c, month=m) for i, (c, m) in enumerate([("ar", "2026-12"), ("mx", "2026-12"), ("ar", "2026-11")] * 2)]
        it = Intake(store, self.spec, intake_id="in-s1", staging=True, row_group_rows=3)
        for dvid, tables in docs1:
            it.add_document(dvid, tables)
        it.close()
        R.freeze(store, self.spec, state_id="s1", kind="working_state", documents=it.order, cluster_of=it.cluster_of, binding=it.binding)
        self.grow("s2", "s1", range(6, 9))
        self.grow("s3", "s2", range(9, 12))
        R.freeze_release(Store(self.root), self.spec, from_state="s1", release_id="r1", decision={"id": "TEST-REL-1", "by": "test", "at": "2026-12-14"})
        self.broot = tmp_path / "d_backup" / "csd"
        self.broot.parent.mkdir()
        self.share = tmp_path / "share" / "csd"
        self.share.parent.mkdir()
        if not compact_first:
            self._backup_and_preserve(backup_it, preserve_it)
        self.compact()
        store = self.store()                                              # the head: the same documents, bound at their compacted locations
        documents, cluster_of, binding, groups = R.binding_of(store, "s3")
        R.freeze(store, self.spec, state_id="s4", kind="working_state", documents=documents, cluster_of=cluster_of, binding=binding, previous="s3")
        if compact_first:
            self._backup_and_preserve(backup_it, preserve_it)
        self.archive = tmp_path / "archive"
        self.archive.mkdir()

    def store(self) -> Store:
        return Store(self.root)

    def grow(self, state: str, previous: str, ids) -> None:
        store = self.store()
        documents, cluster_of, binding, groups = R.binding_of(store, previous)
        it = Intake(store, self.spec, intake_id=f"in-{state}", staging=True, row_group_rows=3)
        for i in ids:
            it.add_document(*doc(i, country="ar" if i % 2 else "mx", month="2026-12"))
        it.close()
        R.freeze(store, self.spec, state_id=state, kind="working_state", documents=documents + it.order,
                 cluster_of={**cluster_of, **it.cluster_of}, binding={**binding, **it.binding}, previous=previous)

    def compact(self) -> dict:
        store = self.store()
        with store.writer("test: daily compaction"):
            out = compaction.run_due(store, state_id="s3", policy={"min_staging_segments": 1})
        assert out["due_pairs"] > 0
        return out

    def _backup_and_preserve(self, backup_it: bool, preserve_it: bool) -> None:
        if backup_it:
            assert backup.run_backup(self.root, self.broot, keep=7, today="2026-12-17")["outcome"] == "COPIED"
            if preserve_it:
                assert preserve.run_preserve(self.broot, self.share, require_other_volume=False)["outcome"] == "PRESERVED"

    def decision(self, *, retain_days=7, keep_last=1, scope=("states", "segments"), name="decision.json", **over) -> Path:
        path = self.tmp / name
        path.write_text(json.dumps({"schema": retention.DECISION_SCHEMA, "id": "TEST-RETENTION-1", "by": "test operator", "at": "2026-12-22",
                                    "retention_rule": {"retain_days": retain_days, "keep_last": keep_last}, "scope": list(scope), **over}),
                        encoding="utf-8")
        return path

    def plan(self, **kw):
        kw = {"retain_days": 7, "keep_last": 1, "backup_root": self.broot, "now": _now_plus(10), **kw}
        return retention.plan(self.store(), **kw)

    def execute(self, **kw):
        if "decision_file" not in kw:
            kw["decision_file"] = self.decision()
        kw = {"archive_root": self.archive, "backup_root": self.broot, "index_path": None, "retain_days": 7,
              "keep_last": 1, "by": "test operator", "now": _now_plus(10), **kw}
        return retention.execute(self.root, **kw)


@pytest.fixture()
def world(tmp_path):
    return World(tmp_path)


# --- the planner: read-only, exact, explained ----------------------------------------------------------------------------------------------


def test_the_planner_is_read_only_lists_exactly_and_names_every_reason(world):
    before = _snap(world.root), _snap(world.broot)
    plan = world.plan()
    assert (_snap(world.root), _snap(world.broot)) == before                                 # nothing written, no lock taken, no record
    assert not (world.root / ".writer.lock").exists() and not (world.root / retention.JOURNAL).exists()
    assert plan["read_only"] is True and plan["share_checked"] is False and "no default period" in plan["rule_status"]
    assert plan["reference_copy"]["date"] == "2026-12-17" and plan["reference_copy"]["preserved"] is True
    assert [r["state"] for r in plan["states"]["retire"]] == ["s2", "s3"]
    reasons = plan["states"]["retained"]
    assert any(w == "release" for w in reasons["r1"]) and any("frozen from it" in w or "continued by release" in w for w in reasons["s1"])
    assert any("last 1 working states" in w for w in reasons["s4"])
    for item in plan["states"]["retire"]:                                                    # exact: bytes, age, hash, proof
        assert item["bytes"] > 0 and item["age_days"] > 7 and len(item["manifest_sha256"]) == 64 and item["proof"]["ok"] is True
    assert plan["states"]["retire_bytes"] == sum(i["bytes"] for i in plan["states"]["retire"])
    seg = plan["segments"]
    assert seg["retire"] and seg["retire_bytes"] == sum(c["bytes"] for c in seg["retire"])
    assert all(c["replaced_by"] and c["proof"] for c in seg["retire"])
    assert seg["kept_by_reason"]["BOUND_BY_RELEASE_OR_PINNED_STATE"]["segments"] > 0           # the release's staging segments stay
    assert "preserved" in plan["protection_copies"]["PRESERVATION"] or "share" in plan["protection_copies"]["PRESERVATION"]
    assert len(plan["plan_sha256"]) == 64 and plan["plan_sha256"] == world.plan()["plan_sha256"]          # the same rule, the same list


def test_no_period_is_a_default_anywhere(world):
    with pytest.raises(TypeError):
        retention.plan(world.store(), keep_last=1)                                           # retain_days is the operator's
    with pytest.raises(TypeError):
        retention.execute(world.root, decision_file=world.decision(), archive_root=world.archive, backup_root=world.broot, index_path=None,
                          keep_last=1, by="x")
    with pytest.raises(ValueError):
        retention.evaluate(retention.gather(world.store()), retain_days=0, keep_last=1)
    effects = retention.effects(world.store(), keep_last=1, backup_root=world.broot, now=_now_plus(40))
    assert set(effects["by_retain_days"]) == {"1", "2", "3", "7", "30", "90"} and effects["asked_for"] == [7, 30, 90]
    rows = effects["by_retain_days"]
    assert rows["7"]["states_by_rule"] == rows["30"]["states_by_rule"] == 2 and rows["90"]["states_by_rule"] == 0   # now = +40 days
    assert rows["7"]["states_now"] == 2 and rows["7"]["segments_potential"] >= rows["7"]["segments_now"] > 0


def test_a_young_store_retires_nothing_whatever_the_period(world):
    plan = world.plan(now=_now_plus(0))
    assert plan["states"]["retire"] == [] and plan["segments"]["retire"] == []
    effects = retention.effects(world.store(), keep_last=1, backup_root=world.broot)
    assert all(r["states_by_rule"] == 0 and r["segments_potential"] == 0 for r in effects["by_retain_days"].values())


# --- never a candidate ------------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("days,keep_last", [(1, 0), (7, 1), (7, 2), (30, 1), (1, 3)])
def test_a_segment_of_a_release_a_pin_or_a_retained_state_is_never_a_candidate(world, days, keep_last):
    store = world.store()
    lifecycle.pin(store, "s2", reason="a qualification state", by="test")
    ev = retention.evaluate(retention.gather(store, backup_root=world.broot), retain_days=days, keep_last=keep_last, now=_now_plus(100),
                            assume_protected=True)                                             # even if everything were protected
    candidates = {c["segment"] for c in ev["segments"]["retire"]}
    retired_states = {r["state"] for r in ev["states"]["retire"]}
    assert "s2" not in retired_states and "s1" not in retired_states and "r1" not in retired_states        # the pin, the release's family
    for kept in set(store.states()) - retired_states:
        assert not candidates & _bound(store, kept), f"{kept} binds a candidate"
    assert not candidates & (_bound(store, "r1") | _bound(store, "s1") | _bound(store, "s2"))
    assert all(store.segments()[g]["cluster"] == "mixed" for g in candidates)                  # only staging inputs; compacted outputs never


def test_a_compacted_form_that_no_copy_holds_is_never_protected(tmp_path):
    w = World(tmp_path, compact_first=False)               # the BACKUP copy was made BEFORE the compaction
    plan = w.plan()
    assert [r["state"] for r in plan["states"]["retire"]] == ["s2", "s3"]          # the states themselves are in the copy
    assert plan["segments"]["retire"] == []
    assert plan["segments"]["kept_by_reason"]["COMPACTED_FORM_NOT_PROTECTED"]["segments"] > 0
    assert w.plan(deep=True)["segments"]["retire"] == []


def test_without_a_verified_and_preserved_copy_nothing_is_provable(tmp_path):
    no_copy = World(tmp_path / "a", backup_it=False)
    plan = no_copy.plan()
    assert plan["reference_copy"] is None and plan["states"]["retire"] == [] and plan["segments"]["retire"] == []
    assert set(plan["states"]["blocked"].values()) == {"NO_REFERENCE_COPY: no complete, verified (and preserved) BACKUP copy"}
    unpreserved = World(tmp_path / "b", preserve_it=False)                                    # verified, but not on PRESERVATION
    plan = unpreserved.plan()
    assert plan["reference_copy"] is None and "not (yet) preserved" in plan["reference_copy_rejected"][0]["why"] and plan["states"]["retire"] == []
    assert unpreserved.plan(require_preservation=False)["states"]["retire"] != []              # the operator may accept BACKUP alone
    assert retention.reference_copy(unpreserved.broot, require_preservation=True)["share_checked"] is False


def test_a_copy_that_did_not_verify_every_state_is_no_proof(world):
    rec_path = world.broot / "2026-12-17" / backup.RECORD
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    rec["verification_complete"] = False
    rec["not_verified"] = [{"state": "s2", "tier": "other"}]
    rec_path.write_text(json.dumps(rec), encoding="utf-8")
    plan = world.plan()
    assert plan["reference_copy"] is None and "not verified" in plan["reference_copy_rejected"][0]["why"] and plan["states"]["retire"] == []


def test_a_state_the_copy_does_not_hold_byte_for_byte_stays_and_keeps_its_segments(world):
    copy = world.broot / "2026-12-17" / "store"
    victim = copy / "releases" / "s2" / "DOCUMENTS.parquet"
    os.chmod(victim, 0o644)
    victim.write_bytes(victim.read_bytes()[:-1] + b"\x00")                                    # same size, other bytes
    shallow = world.plan()                                                                    # sizes only: the manifest still agrees
    deep = world.plan(deep=True)                                                              # SHA-256 on both sides
    assert [r["state"] for r in deep["states"]["retire"]] == ["s3"] and "COPY_DIFFERS" in deep["states"]["blocked"]["s2"]
    assert [r["state"] for r in shallow["states"]["retire"]] == ["s2", "s3"]                  # why execution always takes the deep proof
    kept = deep["segments"]["kept_by_reason"]
    assert kept["BOUND_BY_STATE_NOT_YET_RETIRABLE"]["segments"] > 0                           # s2's segments wait for s2
    bound_s2 = _bound(world.store(), "s2")
    assert not {c["segment"] for c in deep["segments"]["retire"]} & bound_s2
    rec_path = world.broot / "2026-12-17" / backup.RECORD
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    del rec["verified"]["s3"]                                                                 # a state the copy never verified
    rec_path.write_text(json.dumps(rec), encoding="utf-8")
    assert "NOT_VERIFIED_ON_COPY" in world.plan()["states"]["blocked"]["s3"]


# --- the guarded execution ------------------------------------------------------------------------------------------------------------------


def test_execution_without_a_matching_decision_is_refused_and_touches_nothing(world):
    before = _snap(world.root), _snap(world.broot), _snap(world.archive)
    bad = [world.decision(retain_days=30, name="other_rule.json"),                       # names another rule
           world.decision(scope=("nonsense",), name="scope.json"), world.decision(name="no_by.json", by=""),
           world.decision(name="other_archive.json", archive_root=str(world.tmp / "elsewhere")),
           world.tmp / "missing.json"]
    for decision in bad:
        out = world.execute(decision_file=decision)
        assert out["outcome"] == "REFUSED" and out["blocker"], decision
    wrong_schema = world.tmp / "schema.json"
    wrong_schema.write_text(json.dumps({"schema": "x", "id": "d", "by": "b", "at": "t"}), encoding="utf-8")
    assert world.execute(decision_file=wrong_schema)["outcome"] == "REFUSED"
    assert world.execute(archive_root=world.root / "inside")["outcome"] == "REFUSED"          # an archive inside the store
    assert world.execute(archive_root=world.tmp / "nowhere")["outcome"] == "REFUSED"          # a root is never made
    assert (_snap(world.root), _snap(world.broot), _snap(world.archive)) == before


def test_execution_retires_states_and_segments_and_everything_still_reads_and_verifies(world):
    store = world.store()
    tokens_head, tokens_release = read_tokens(store, "s4"), read_tokens(store, "r1")
    states_before, objects_before = set(store.states()), {g for g in store.segments() if store.available(g)}
    copy_before = _snap(world.broot)
    share_before = _snap(world.share)
    planned = world.plan()
    out = world.execute(reviewed_plan={"states": [r["state"] for r in planned["states"]["retire"]],
                                       "segments": [c["segment"] for c in planned["segments"]["retire"]]})
    assert out["outcome"] == "DONE" and out["states_retired"] == ["s2", "s3"] and sorted(out["segments_retired"]) == \
        sorted(c["segment"] for c in planned["segments"]["retire"])
    store = world.store()
    assert set(store.states()) == states_before - {"s2", "s3"} == {"s1", "s4", "r1"}
    assert (world.archive / "s2" / "CSD_RELEASE.json").is_file() and (world.archive / "s3" / "SEGMENTS.parquet").is_file()   # moved, not deleted
    retired = set(out["segments_retired"])
    assert retired and all(not store.available(g) and store.retired_path(g).is_file() for g in retired)                    # moved, not deleted
    assert {g for g in store.segments() if store.available(g)} == objects_before - retired
    events = [json.loads(x) for x in (world.root / "REGISTRY.jsonl").read_text(encoding="utf-8").splitlines()]
    assert sum(1 for e in events if e["event"] == "RETIRE" and e["decision"] == "TEST-RETENTION-1") == len(retired)
    assert {e["release_id"] for e in events if e["event"] == "RELEASE"} >= {"s2", "s3"}       # the registry still names the retired states
    assert store.check_registry() == []
    journal = retention.journal(store)
    assert [e["event"] for e in journal] == ["STATE_RETIRE_BEGUN", "STATE_RETIRED", "STATE_RETIRE_BEGUN", "STATE_RETIRED", "SEGMENTS_RETIRED"]
    assert journal[1]["decision_sha256"] and journal[1]["proof"]["ok"] and set(journal[1]["files"]) >= {"CSD_RELEASE.json", "SEGMENTS.parquet"}
    for state in ("s1", "s4", "r1"):                                                            # what remains reads and verifies
        assert verify.verify_state(store, state)["ok"], state
    assert read_tokens(store, "s4") == tokens_head and read_tokens(store, "r1") == tokens_release
    assert _snap(world.broot) == copy_before and _snap(world.share) == share_before            # the protection copies were not touched
    assert not (world.root / ".writer.lock").exists()                                          # and no lock is left behind
    # the lifecycle and the verification order work on what is left (nothing expects a retired state)
    assert set(lifecycle.plan(store, keep_last=8)["kept"]) == {"s1", "s4", "r1"} and len(copying.verification_order(store)) == 3
    again = world.execute()
    assert again["outcome"] == "NOTHING_TO_DO"                                                 # idempotent
    with pytest.raises(R.FreezeRefused, match="registered"):                                   # a retired id is never frozen twice
        R.freeze(store, world.spec, state_id="s2", kind="working_state", documents=[], cluster_of={}, binding={})


def test_the_next_backup_no_longer_carries_the_retired_states_and_still_verifies(world):
    first = backup.read_record(world.broot / "2026-12-17")
    world.execute()
    out = backup.run_backup(world.root, world.broot, keep=7, today="2026-12-18")
    assert out["outcome"] == "COPIED" and out["record"]["verification_complete"] is True
    assert set(out["record"]["verified"]) == {"s1", "s4", "r1"} and set(first["verified"]) == {"s1", "s2", "s3", "s4", "r1"}
    newer = world.broot / "2026-12-18" / "store"
    assert not (newer / "releases" / "s2").exists() and (world.broot / "2026-12-17" / "store" / "releases" / "s2").is_dir()
    assert out["record"]["bytes_copied"] > 0 and (newer / retention.JOURNAL).is_file()            # the journal travels with the copy
    assert all(verify.verify_state(Store(newer), s)["ok"] for s in ("s1", "s4", "r1"))


def test_a_retired_state_comes_back_from_the_archive_and_verifies_though_its_segments_are_retired(world):
    world.execute()
    store = world.store()
    assert "s2" not in store.states()
    out = retention.restore_state(world.root, world.archive, "s2", by="test operator")
    assert out["restored"] is True and out["problems"] == []
    store = world.store()
    assert "s2" in store.states() and not (world.archive / "s2").exists()
    assert verify.verify_state(store, "s2")["ok"]                                              # retired segments resolve to their current locations
    assert retention.journal(store)[-1]["event"] == "STATE_RESTORED"
    with pytest.raises(retention.RetentionRefused):                                            # not twice
        retention.restore_state(world.root, world.archive, "s2", by="x")
    with pytest.raises(retention.RetentionRefused):                                            # never retired
        retention.restore_state(world.root, world.archive, "s4", by="x")


def test_a_restore_refuses_an_archive_that_is_not_what_was_retired(world):
    world.execute()
    victim = world.archive / "s3" / "PARTS.parquet"
    os.chmod(victim, 0o644)
    victim.write_bytes(victim.read_bytes() + b"x")
    with pytest.raises(retention.RetentionRefused, match="not the ones the journal recorded"):
        retention.restore_state(world.root, world.archive, "s3", by="x")
    assert "s3" not in world.store().states()


def test_the_execution_is_bounded_and_the_next_run_continues(world):
    ticks = iter(range(0, 1000))
    out = world.execute(max_seconds=1.5, clock=lambda: float(next(ticks)))                      # one state fits, the budget ends the run
    assert out["outcome"] == "PARTIAL" and len(out["states_retired"]) == 1 and out["segments_retired"] == []
    assert set(world.store().states()) == {"s1", "s3", "s4", "r1"}
    out = world.execute()
    assert out["outcome"] == "DONE" and out["states_retired"] == ["s3"]
    assert world.execute()["outcome"] == "NOTHING_TO_DO"


def test_a_stop_inside_a_move_is_settled_by_the_next_run(world):
    with pytest.raises(KeyboardInterrupt):
        world.execute(_stop_after_begun="s3")
    store = world.store()
    assert retention.journal(store)[-1]["event"] == "STATE_RETIRE_BEGUN" and "s3" in store.states()
    assert not (world.root / ".writer.lock").exists()                                          # the lock came back with the stop
    out = world.execute()
    assert out["reconciled"] == [{"state": "s3", "settled": "ABORTED"}] and out["outcome"] == "DONE" and "s3" in out["states_retired"]
    # the other case: the directory was moved but the record was not written
    w2 = World(world.tmp / "again")
    with pytest.raises(KeyboardInterrupt):
        w2.execute(_stop_after_begun="s3")
    os.replace(w2.store().release_dir("s3"), w2.archive / "s3")
    out = w2.execute()
    assert out["reconciled"] == [{"state": "s3", "settled": "RETIRED"}] and "s3" not in w2.store().states()
    assert retention.restore_state(w2.root, w2.archive, "s3", by="x")["restored"]


def test_a_held_writer_lock_is_a_blocked_run_never_a_hold(world):
    before = _snap(world.root), _snap(world.archive)
    with world.store().writer("a live writer (the cycle, a backup)"):
        out = world.execute()
    assert out["outcome"] == "BLOCKED_LOCK" and "states_retired" not in out and "another writer holds the store" in out["blocker"]
    store = world.store()
    assert set(store.states()) == {"s1", "s2", "s3", "s4", "r1"} and _snap(world.archive) == before[1]
    assert world.execute()["outcome"] == "DONE"                                                # the next window needs no person


def test_the_execution_keeps_to_the_reviewed_plan_and_to_the_decisions_scope(world):
    out = world.execute(reviewed_plan={"states": ["s2"], "segments": []})
    assert out["states_retired"] == ["s2"] and out["segments_retired"] == []
    assert "s3" in world.store().states()
    w2 = World(world.tmp / "scope")
    out = w2.execute(decision_file=w2.decision(scope=("segments",)))                           # segments only: the states stay
    assert out["states_retired"] == [] and set(w2.store().states()) == {"s1", "s2", "s3", "s4", "r1"}
    assert out["segments_retired"] == []                                                       # their binders (s2, s3) are still there
    w3 = World(world.tmp / "scope2")
    out = w3.execute(decision_file=w3.decision(scope=("states",)))
    assert out["states_retired"] == ["s2", "s3"] and out["segments_retired"] == [] and all(w3.store().available(g) for g in w3.store().segments())


def test_the_contracts_own_guard_still_refuses_a_part_without_another_location(world):
    store = world.store()
    out = next(g for g, h in store.segments().items() if h.get("compacted_from") and store.available(g))
    inputs = store.segments()[out]["compacted_from"]
    with store.writer("t"):
        store.retire(inputs, decision="TEST", actor="t")              # the staging inputs may go: the output holds their parts
        with pytest.raises(StoreError, match="no other available location"):
            store.retire([out], decision="TEST", actor="t")           # the only location of a part never does


# --- unfinished backup directories ----------------------------------------------------------------------------------------------------------


def _unfinished(world: World, date: str = "2026-12-16") -> Path:
    out = copying.copy_store(world.root, world.broot / date / "store", verify_copy=False)         # no record is written: an interrupted copy
    assert out["ok"] is False
    return world.broot / date


def test_an_unfinished_directory_is_inventoried_and_a_later_complete_copy_covers_it(world):
    mine = _unfinished(world)
    before = _snap(world.broot)
    inv = backup_coverage.unfinished(world.broot)
    assert [i["directory"] for i in inv] == ["2026-12-16"] and inv[0]["has_verification_record"] is False
    assert inv[0]["states"] == 5 and inv[0]["classes"]["objects"]["files"] > 0 and inv[0]["bytes"] > 0 and inv[0]["entries"] == ["store"]
    out = backup_coverage.coverage(world.broot, "2026-12-16")
    assert out["verdict"] == "COVERED" and out["covered"] is True and out["covering_copy"]["date"] == "2026-12-17"
    assert out["counts"]["IDENTICAL"]["files"] > 0 and "MISSING" not in out["counts"] and out["read_only"] is True
    assert _snap(world.broot) == before and mine.is_dir()                                      # read-only: nothing written, nothing removed
    deep = backup_coverage.coverage(world.broot, "2026-12-16", deep=True)
    assert deep["verdict"] == "COVERED"


def test_an_unfinished_copy_is_not_covered_without_a_later_complete_verified_copy(world):
    _unfinished(world, "2026-12-18")                                                           # later than the only verified copy
    out = backup_coverage.coverage(world.broot, "2026-12-18")
    assert out["verdict"] == "NO_LATER_COMPLETE_VERIFIED_COPY" and out["covered"] is False
    _unfinished(world, "2026-12-15")
    rec_path = world.broot / "2026-12-17" / backup.RECORD
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    rec["verification_complete"] = False
    rec_path.write_text(json.dumps(rec), encoding="utf-8")                                     # later, but states were not verified
    assert backup_coverage.coverage(world.broot, "2026-12-15")["verdict"] == "NO_LATER_COMPLETE_VERIFIED_COPY"
    rec["verification_complete"] = True
    rec_path.write_text(json.dumps(rec), encoding="utf-8")
    informative = backup_coverage.coverage(world.broot, "2026-12-18", against="2026-12-17")    # an EARLIER copy named by hand is no cover
    assert informative["verdict"] == "INFORMATIVE_ONLY_NOT_A_COVER" and informative["covered"] is False


def test_what_the_later_copy_lacks_or_holds_differently_is_named(world):
    mine = _unfinished(world)
    later = world.broot / "2026-12-17" / "store"
    obj = sorted((later / "objects").rglob("*.parquet"))[0]
    rel = obj.relative_to(later)
    os.chmod(obj, 0o644)
    obj.unlink()                                                                               # the later copy lost an object
    out = backup_coverage.coverage(world.broot, "2026-12-16")
    assert out["verdict"] == "NOT_COVERED" and out["counts"]["MISSING"]["files"] == 1 and out["samples"]["MISSING"] == [rel.as_posix()]
    shutil.copyfile(mine / "store" / rel, obj)
    assert backup_coverage.coverage(world.broot, "2026-12-16")["verdict"] == "COVERED"
    broken = mine / "store" / rel                                                                  # the unfinished copy's object: other bytes
    os.chmod(broken, 0o644)
    data = bytearray(broken.read_bytes())
    data[len(data) // 2] ^= 0xFF
    broken.write_bytes(bytes(data))
    assert backup_coverage.coverage(world.broot, "2026-12-16")["verdict"] == "COVERED"           # by name and size only ...
    assert backup_coverage.coverage(world.broot, "2026-12-16", deep=True)["counts"]["CONFLICT"]["files"] == 1       # ... the deep proof sees it
    whole = obj.read_bytes()
    broken.write_bytes(whole[: len(whole) // 2])                                               # a truncated object: a fragment of the complete one
    fragment = backup_coverage.coverage(world.broot, "2026-12-16", deep=True)
    assert fragment["verdict"] == "COVERED" and fragment["counts"]["PREFIX"]["files"] == 1
    broken.write_bytes(whole)
    truncated = mine / "store" / "REGISTRY.jsonl"
    os.chmod(truncated, 0o644)
    truncated.write_bytes(truncated.read_bytes()[:-10])                                        # an append-only register cut short: a prefix
    assert backup_coverage.coverage(world.broot, "2026-12-16")["counts"]["PREFIX"]["files"] == 1


def test_a_state_retired_after_an_unfinished_copy_was_made_is_not_claimed_as_covered(world):
    _unfinished(world)                                                                         # holds s2 and s3
    world.execute()
    backup.run_backup(world.root, world.broot, keep=7, today="2026-12-18")                      # a later complete copy WITHOUT them
    retired = [e["state"] for e in retention.journal(world.store()) if e["event"] == "STATE_RETIRED"]
    out = backup_coverage.coverage(world.broot, "2026-12-16", retired_states=retired)
    assert out["covering_copy"]["date"] == "2026-12-18" and out["verdict"] == "COVERED_EXCEPT_RETIRED_STATES" and out["covered"] is False
    assert out["counts"]["RETIRED_STATE"]["files"] > 0
    assert backup_coverage.coverage(world.broot, "2026-12-16")["verdict"] == "NOT_COVERED"      # without the journal they are simply missing
