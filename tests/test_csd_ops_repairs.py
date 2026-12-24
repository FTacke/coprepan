"""Operations repairs of 2026-12-22 (cross-corpus audit OPS-1, OPS-2, OPS-3, OPS-4, OPS-10).

* OPS-1: the controlled copy verifies each distinct object once (``verify.verify_states``), in the order release / base / head /
  others, within a time budget that never cuts the first three tiers and names what it did not verify; an interrupted backup
  directory is cleared only on its own STARTED marker's proof; the backup status states the age of the newest verified copy.
* OPS-2: an idle cycle builds no state. OPS-10: a transient failure backs off and resets itself, an integrity failure stays sticky.
* OPS-3: a placeholder date at the edge of the calendar no longer overflows; an ESCALATED document can be retried or acknowledged.
* OPS-4: refused documents are reported with their reason.

The CSD parts need the CANDIDATE pins pyarrow/duckdb (skipped without them); everything is written below ``tmp_path``.
"""

from __future__ import annotations

import errno
import json
import os
import sqlite3
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("duckdb")

import pyarrow.parquet as pq  # noqa: E402

from test_csd_store import SPEC, TYPES, build, doc  # noqa: E402

from coprepan import publication_date as PD, quarter as QS  # noqa: E402
from coprepan.csd import backup, copying, cycle, release as R, spec as S, verify, views  # noqa: E402
from coprepan.csd.intake import Intake  # noqa: E402
from coprepan.csd.store import Store, StoreError  # noqa: E402


# --- OPS-1 -----------------------------------------------------------------------------------------------------------------


def _chain(tmp_path: Path):
    """A store of five states: s1 (docs 1-3), s2 (doc 2 corrected, doc 4 added), s3 (doc 2 corrected again: s2's version of doc 2
    is referenced by s2 ALONE), s4 (= s3 again, the head) and a release r1 frozen from s1."""
    raw = json.loads(json.dumps(SPEC))
    raw["layers"]["meta"]["status"] = "ACCEPTED_WITH_LIMITATION"
    spec = S.load(raw)
    store = Store(tmp_path / "s", create=True)
    store.register_types(TYPES, source="test")
    docs = [doc(1), doc(2), doc(3)]
    intake = Intake(store, spec, intake_id="in-s1", row_group_rows=3)
    for dvid, tables in docs:
        intake.add_document(dvid, tables)
    intake.close()
    R.freeze(store, spec, state_id="s1", kind="working_state", documents=intake.order, cluster_of=intake.cluster_of, binding=intake.binding)
    documents, cluster_of, binding, _g = R.binding_of(store, "s1")

    def correct(state, previous, words, add=None, drop=()):
        nonlocal documents, cluster_of, binding
        it = Intake(store, spec, intake_id=f"in-{state}", staging=True)
        it.add_document(*doc(2, words=words))
        if add:
            it.add_document(*add)
        it.close()
        gone = {docs[1][0], *drop}
        keep = {k: v for k, v in binding.items() if k[2] not in gone}
        keep.update(it.binding)
        order = [d for d in documents if d not in gone] + it.order
        R.freeze(store, spec, state_id=state, kind="working_state", documents=order, cluster_of={**cluster_of, **it.cluster_of},
                 binding=keep, previous=previous)
        documents, cluster_of, binding = order, {**cluster_of, **it.cluster_of}, keep

    correct("s2", "s1", ("Hola", "señora"), add=doc(4, month="2026-10"))
    correct("s3", "s2", ("Hola", "señorita"), drop=(doc(4, month="2026-10")[0],))     # doc 4 leaves again: in-s2's objects only s2 binds
    R.freeze(store, spec, state_id="s4", kind="working_state", documents=documents, cluster_of=cluster_of, binding=binding, previous="s3")
    R.freeze_release(store, spec, from_state="s1", release_id="r1", decision={"id": "TEST-REL-1", "by": "test", "at": "2026-12-14"})
    return Store(store.root)


def _segments_of(store: Store, state: str) -> set[str]:
    return {r["segment"] for r in pq.read_table(store.release_dir(state) / "SEGMENTS.parquet").to_pylist()}


def _flip_a_byte(store_root: Path, segment: str) -> None:
    path = Store(store_root).object_path(segment)
    os.chmod(path, 0o644)
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 0xFF
    path.write_bytes(bytes(data))


def test_the_verification_order_is_release_base_head_others(tmp_path):
    store = _chain(tmp_path)
    tiers = dict(copying.verification_order(store))
    assert tiers["r1"] == "release" and tiers["s1"] == "release"          # the release and the state it was frozen from
    assert tiers["s4"] == "head"                                           # the newest working state
    assert tiers["s2"] == "other" and tiers["s3"] == "other"
    order = [s for s, _t in copying.verification_order(store)]
    assert order.index("r1") < order.index("s4") < order.index("s3") < order.index("s2") or order[:2] in (["r1", "s1"], ["s1", "r1"])
    assert [t for _s, t in copying.verification_order(store)] == sorted((t for _s, t in copying.verification_order(store)),
                                                                        key=["release", "base", "head", "other"].index)


def test_the_copy_reads_each_distinct_object_once_and_every_state_is_sealed(tmp_path):
    store = _chain(tmp_path)
    out = copying.copy_store(store.root, tmp_path / "copy")
    assert out["ok"] and out["complete"] and out["failed"] == [] and out["not_verified"] == []
    assert set(out["verified"]) == set(store.states())
    copy = Store(tmp_path / "copy")
    union = set().union(*(_segments_of(copy, s) for s in copy.states()))
    assert out["verification"]["objects_hashed"] == len(union) > 0
    hashed = [json.loads(x) for x in (copy.root / "EVIDENCE.jsonl").read_text(encoding="utf-8").splitlines()]
    per_object = [e["object"] for e in hashed if e["statement"] == "fixity"]
    assert sorted(per_object) == sorted(union)                              # exactly one fixity read per distinct object
    content_rows = [(e["content_digest"], e["object"]) for e in hashed if e["statement"] == "content"]
    assert len(content_rows) == len(set(content_rows))                      # and each part's rows checked once per object
    for state in copy.states():                                             # the seal a gated reader needs, for every state
        assert verify.check_seal(copy, state) == []
        assert views.connect(copy.root, state, allow_working_state=True)
    # the same statement as before: what a per-state full verification of the copy says
    for state in copy.states():
        assert verify.verify_state(copy, state, full=True, buckets=0)["ok"]


def test_a_corrupted_object_that_only_an_intermediate_state_references_is_found(tmp_path):
    store = _chain(tmp_path)
    only_s2 = _segments_of(store, "s2") - _segments_of(store, "s1") - _segments_of(store, "s3") - _segments_of(store, "s4") \
        - _segments_of(store, "r1")
    assert only_s2, "the fixture must have an object that s2 alone references"
    _flip_a_byte(store.root, sorted(only_s2)[0])
    out = copying.copy_store(store.root, tmp_path / "copy")
    assert out["ok"] is False and out["failed"] == ["s2"]                   # found, and named, though s1/s3/s4/r1 are intact
    assert all(out["verified"][s]["ok"] for s in ("r1", "s1", "s3", "s4")) and out["verified"]["s2"]["ok"] is False
    # the identity: the old procedure (every state verified in full on the copy) names the same failing states
    reference = copying.copy_store(store.root, tmp_path / "reference", verify_copy=False)
    assert reference["ok"] is False
    ref = Store(tmp_path / "reference")
    failing = [s for s in ref.states() if not verify.verify_state(ref, s, full=True, buckets=0)["ok"]]
    assert failing == out["failed"]
    assert any(p for p in verify.check_seal(Store(tmp_path / "copy"), "s2"))   # no seal for the failing state: a reader refuses it


def test_a_corrupted_object_of_the_head_or_a_release_state_fails_the_copy_whatever_the_budget(tmp_path):
    store = _chain(tmp_path)
    _flip_a_byte(store.root, sorted(_segments_of(store, "r1"))[0])
    out = copying.copy_store(store.root, tmp_path / "copy", verify_budget_seconds=0)
    assert out["ok"] is False and "r1" in out["failed"]


def test_the_budget_never_cuts_release_base_or_head_and_names_the_rest(tmp_path):
    store = _chain(tmp_path)
    out = copying.copy_store(store.root, tmp_path / "copy", verify_budget_seconds=0)
    assert out["ok"] and out["complete"] is False
    assert set(out["verified"]) == {"r1", "s1", "s4"}
    assert sorted(x["state"] for x in out["not_verified"]) == ["s2", "s3"] and all(x["tier"] == "other" for x in out["not_verified"])
    assert "budget" in out["stopped"]
    copy = Store(tmp_path / "copy")
    assert verify.check_seal(copy, "s4") == [] and verify.check_seal(copy, "r1") == []      # a gated reader takes head and release
    assert any("no verification seal" in p for p in verify.check_seal(copy, "s2"))          # and refuses what was not verified
    # states named by the caller are all required: nothing is left out silently
    asked = copying.copy_store(store.root, tmp_path / "copy2", states=["s2", "s3"], verify_budget_seconds=0)
    assert asked["ok"] and set(asked["verified"]) == {"s2", "s3"} and asked["complete"] is True


def test_verify_states_refuses_a_copy_with_earlier_evidence(tmp_path):
    store = _chain(tmp_path)
    assert verify.verify_state(store, "s1")["ok"]
    with pytest.raises(ValueError, match="without earlier evidence"):
        verify.verify_states(store, ["s1"])


def _fresh_copy(tmp_path: Path) -> Store:
    tmp_path.mkdir(parents=True, exist_ok=True)
    store = _chain(tmp_path)
    out = copying.copy_store(store.root, tmp_path / "copy", verify_copy=False)
    assert out["files_copied"] > 0
    return Store(tmp_path / "copy")


def test_a_state_that_does_not_fit_in_memory_ends_the_run_honestly_not_with_a_crash(tmp_path, monkeypatch):
    # measured 2026-12-22: the first full-size run ended with a MemoryError at state 316 of 437 (shared commit limit); the whole copy
    # was lost. Now: one retry with the caches dropped, else the run stops there and names the states it did not verify.
    copy = _fresh_copy(tmp_path)
    real = verify.verify_state
    seen = {"n": 0}

    def flaky(store, state, **kw):
        if state == "s3":
            seen["n"] += 1
            if seen["n"] == 1:
                raise MemoryError
        return real(store, state, **kw)

    monkeypatch.setattr(verify, "verify_state", flaky)
    once = verify.verify_states(copy, ["s1", "s2", "s3", "s4"])
    assert once["ok"] is True and once["verified"] == ["s1", "s2", "s3", "s4"] and seen["n"] == 2          # the retry made it

    def never(store, state, **kw):
        if state == "s3":
            raise MemoryError
        return real(store, state, **kw)

    other = _fresh_copy(tmp_path / "again")
    monkeypatch.setattr(verify, "verify_state", never)
    out = verify.verify_states(other, ["s1", "s2", "s3", "s4"])
    assert out["ok"] is False and out["verified"] == ["s1", "s2"] and out["not_verified"] == ["s3", "s4"]
    assert "MemoryError while verifying s3" in out["stopped"]


def test_the_compact_register_keeps_the_object_keys_not_the_rows(tmp_path):
    copy = _fresh_copy(tmp_path)
    assert verify.verify_states(copy, ["s1", "s2"])["ok"] is True
    full, compact = verify._Evidence(Store(copy.root)), verify._Evidence(Store(copy.root), compact=True)
    assert compact.content == {} and full.content and compact.content_objects == full.content_objects
    assert compact.content_rows == full.content_rows > 0 and compact.fixity == full.fixity


def test_the_backup_record_names_what_was_verified_and_marks_its_start(tmp_path):
    store = _chain(tmp_path)
    root = tmp_path / "csd"
    root.mkdir()
    out = backup.run_backup(store.root, root, keep=3, today="2026-12-20", verify_budget_seconds=0)
    assert out["outcome"] == "COPIED"
    rec = backup.read_record(root / "2026-12-20")
    assert rec["verification_complete"] is False and sorted(rec["verified"]) == ["r1", "s1", "s4"]
    assert sorted(x["state"] for x in rec["not_verified"]) == ["s2", "s3"] and "NOT verified" in rec["verification_scope"]
    marker = backup.read_started(root / "2026-12-20")
    assert marker["pid"] == os.getpid() and marker["ended"]["outcome"] == "COPIED"
    log = [json.loads(x) for x in (root / backup.LOG).read_text(encoding="utf-8").splitlines()]
    assert [e["event"] for e in log] == ["backup_started", "backup"] and log[0]["pid"] == os.getpid()
    full = backup.run_backup(store.root, root, keep=3, today="2026-12-21")
    assert backup.read_record(root / "2026-12-21")["verification_complete"] is True and full["retention"]["removed"] == []


def _dead_marker(dated: Path, *, host: str | None = None, pid: int = 2 ** 22 + 12345, **extra) -> None:
    from coprepan.csd.lock_recovery import this_host

    dated.mkdir(parents=True)
    (dated / "store").mkdir()
    (dated / "store" / "partial.bin").write_bytes(b"x")
    marker = {"created_by": backup.CREATED_BY, "date": dated.name, "at": "2026-12-18T22:20:00Z", "pid": pid,
              "host": host or this_host(), "process_started": 1, **extra}
    (dated / backup.STARTED).write_text(json.dumps(marker), encoding="utf-8")


def test_an_interrupted_copy_is_cleared_only_on_its_own_markers_proof(tmp_path):
    store = _chain(tmp_path)
    root = tmp_path / "csd"
    root.mkdir()
    # the present state of the real backup root: unverified directories without a marker are never touched
    (root / "2026-12-18" / "store").mkdir(parents=True)
    (root / "2026-12-18" / "store" / "EVIDENCE.jsonl").write_text("x", encoding="utf-8")
    assert backup.clear_interrupted(root)["removed"] == []                  # no verified copy at all: nothing is removed
    assert backup.run_backup(store.root, root, keep=7, today="2026-12-17")["outcome"] == "COPIED"
    out = backup.clear_interrupted(root)
    assert out["removed"] == [] and "no STARTED marker" in out["kept"][0]["why"] and (root / "2026-12-18").is_dir()
    # a marker of this module whose process is dead, with a verified copy present: removed, receipted like a retention removal
    _dead_marker(root / "2026-12-19")
    # the same, but the owner is alive (this very process, its real start time): kept
    from coprepan.csd.lock_recovery import own_lock_fields

    _dead_marker(root / "2026-12-20", **{k: v for k, v in own_lock_fields().items() if k != "host"})
    # a run that ended on its own terms (a failed verification) is for a person even when its process is gone
    _dead_marker(root / "2026-12-21", ended={"at": "x", "outcome": "VERIFY_FAILED"})
    # more than the copy and the marker: kept
    _dead_marker(root / "2026-12-22")
    (root / "2026-12-22" / "operator-note.txt").write_text("hands off", encoding="utf-8")
    # a marker that names another host: cannot be judged here
    _dead_marker(root / "2026-12-23", host="another-host")
    out = backup.clear_interrupted(root)
    assert [r["dir"] for r in out["removed"]] == ["2026-12-19"] and out["removed"][0]["outcome"] == "REMOVED"
    kept = {k["dir"]: k["why"] for k in out["kept"]}
    assert set(kept) == {"2026-12-18", "2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23"}
    assert "VERIFY_FAILED" in kept["2026-12-21"] and "holds more than" in kept["2026-12-22"] and "another host" in kept["2026-12-23"]
    assert not (root / "2026-12-19").exists() and all((root / d).is_dir() for d in kept)
    receipts = [json.loads(x) for x in (root / backup.LOG).read_text(encoding="utf-8").splitlines()]
    removal = [e for e in receipts if e["event"] == "remove" and e["dir"] == "2026-12-19"]
    assert len(removal) == 1 and removal[0]["bytes"] > 0 and "interrupted copy of this module" in removal[0]["why"]
    assert removal[0]["started"]["pid"] == 2 ** 22 + 12345


def test_a_backup_run_clears_its_own_dead_leftover_and_makes_the_days_copy(tmp_path):
    store = _chain(tmp_path)
    root = tmp_path / "csd"
    root.mkdir()
    assert backup.run_backup(store.root, root, keep=7, today="2026-12-17")["outcome"] == "COPIED"
    _dead_marker(root / "2026-12-18")
    out = backup.run_backup(store.root, root, keep=7, today="2026-12-18")
    assert out["outcome"] == "COPIED" and [r["dir"] for r in out["interrupted_copies"]["removed"]] == ["2026-12-18"]
    # a leftover without the marker still blocks the day, as before
    (root / "2026-12-19" / "store").mkdir(parents=True)
    (root / "2026-12-19" / "store" / "x").write_bytes(b"x")
    assert backup.run_backup(store.root, root, keep=7, today="2026-12-19")["outcome"] == "BLOCKED_UNVERIFIED_PRESENT"


def test_a_failed_run_leaves_its_directory_for_a_person_even_with_the_marker(tmp_path, monkeypatch):
    store = _chain(tmp_path)
    root = tmp_path / "csd"
    root.mkdir()
    assert backup.run_backup(store.root, root, keep=7, today="2026-12-17")["outcome"] == "COPIED"
    monkeypatch.setattr(verify, "verify_state", lambda *a, **k: {"ok": False, "outcome": "INJECTED_FAILURE"})
    assert backup.run_backup(store.root, root, keep=7, today="2026-12-18")["outcome"] == "VERIFY_FAILED"
    monkeypatch.undo()
    assert backup.read_started(root / "2026-12-18")["ended"]["outcome"] == "VERIFY_FAILED"
    again = backup.run_backup(store.root, root, keep=7, today="2026-12-19")
    assert again["outcome"] == "COPIED" and (root / "2026-12-18" / "store").is_dir()      # not removed: its run ended, it failed


def test_the_backup_status_states_the_age_of_the_newest_verified_copy(tmp_path):
    store = _chain(tmp_path)
    root = tmp_path / "csd"
    root.mkdir()
    assert backup.status(root)["stale"] is True and "NO_VERIFIED_COPY" in backup.status(root)["attention"][0]
    assert backup.run_backup(store.root, root, keep=7, today="2026-12-17")["outcome"] == "COPIED"
    at = datetime.fromisoformat(backup.read_record(root / "2026-12-17")["at"].replace("Z", "+00:00"))
    fresh = backup.status(root, now=at + timedelta(hours=3))
    assert fresh["newest_verified"] == "2026-12-17" and fresh["age_hours"] == 3.0 and fresh["stale"] is False and fresh["attention"] == []
    old = backup.status(root, now=at + timedelta(hours=37))
    assert old["stale"] is True and old["age_hours"] == 37.0 and old["attention"][0].startswith("STALE_BACKUP")


def test_already_preserved_is_an_attention_item_when_the_newest_backup_is_old(tmp_path, monkeypatch):
    from coprepan.csd import preserve

    store = _chain(tmp_path)
    broot = tmp_path / "d_backup" / "csd"
    broot.parent.mkdir()
    assert backup.run_backup(store.root, broot, keep=7, today="2026-12-17")["outcome"] == "COPIED"
    share = tmp_path / "share"
    share.mkdir()
    to = share / "csd"
    assert preserve.run_preserve(broot, to, require_other_volume=False)["outcome"] == "PRESERVED"
    again = preserve.run_preserve(broot, to, require_other_volume=False)                 # a fresh copy: nothing to say
    assert again["outcome"] == "ALREADY_PRESERVED" and again["newest_verified_backup"]["stale"] is False
    assert "attention" not in again and preserve.exit_code(again) == 0
    later = datetime.now(timezone.utc) + timedelta(hours=37)                              # the same state, judged 37 h later
    monkeypatch.setattr(preserve, "_now", lambda: later)
    stale = preserve.run_preserve(broot, to, require_other_volume=False)
    assert stale["outcome"] == "ALREADY_PRESERVED" and 36 < stale["newest_verified_backup"]["age_hours"] < 38
    assert stale["newest_verified_backup"]["stale"] is True and stale["attention"][0].startswith("STALE_BACKUP")
    assert preserve.exit_code(stale) == 3 and preserve.EXIT_CODES["ALREADY_PRESERVED"] == 0
    status = preserve.status(broot, to, check_share=True)
    assert status["backup_stale"] is True and "STALE" in status["summary"] and preserve.status_exit(status) == 3
    assert 36 < status["backup_age_hours"] < 38
    monkeypatch.undo()
    assert preserve.status_exit(preserve.status(broot, to, check_share=True)) == 0


# --- OPS-2, OPS-10, OPS-4: the cycle ---------------------------------------------------------------------------------------------


def _cycle_world(tmp_path):
    store, spec, *_ = build(tmp_path / "s", [doc(1), doc(2)])
    documents, cluster_of, binding, groups = R.binding_of(store, "s1")
    calls = {"n": 0, "raise": None}

    def increment(state_id):
        calls["n"] += 1
        if calls["raise"] is not None:
            raise calls["raise"]
        s = Store(store.root)
        with s.writer(f"press increment {state_id}"):
            out = R.freeze(s, spec, state_id=state_id, kind="working_state", documents=documents, cluster_of=cluster_of,
                           binding=binding)
        return {"documents": len(documents), "manifest_sha256": out["manifest_sha256"]}

    kw = dict(store_root=store.root, index_path=tmp_path / "none.sqlite", status_dir=tmp_path / "status", increment=increment)
    return store, kw, calls


def test_an_idle_cycle_builds_no_state_returns_the_head_and_records_itself(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    first = cycle.run_cycle(**kw, state_prefix="a")
    assert first["outcome"] == "OK"
    head = first["state"]
    before = Store(store.root).states()
    probe_answer = {"idle": True, "why": "nothing new", "cursor": {"offset": 100, "lines": 3}, "head": {"state": head, "manifest_sha256": "x"}}
    n = calls["n"]
    out = cycle.run_cycle(**kw, state_prefix="b", idle_probe=lambda: probe_answer)
    assert out["outcome"] == "IDLE" and out["state"] == head and calls["n"] == n          # no intake call, no new state
    assert Store(store.root).states() == before
    assert out["steps"]["intake"]["idle"] is True and out["steps"]["intake"]["cursor"] == {"offset": 100, "lines": 3}
    assert "younger than" in out["steps"]["verify"]["skipped"]                             # the head's seal is fresh: no re-verification
    log = [json.loads(x) for x in (kw["status_dir"] / cycle.LOG).read_text(encoding="utf-8").splitlines()]
    assert [e["outcome"] for e in log] == ["OK", "IDLE"] and log[1]["cursor"] == {"offset": 100, "lines": 3} and log[1]["state"] == head
    assert cycle.read_status(kw["status_dir"])["outcome"] == "IDLE"
    # a seal older than a day is renewed by the idle cycle (readers accept 7 days): the head stays readable
    seal = verify._seal_path(Store(store.root), head)
    data = json.loads(seal.read_text(encoding="utf-8"))
    data["verified_utc"] = "2026-01-01T00:00:00Z"
    seal.write_text(json.dumps(data), encoding="utf-8")
    assert verify.check_seal(Store(store.root), head)                                      # stale now
    renewed = cycle.run_cycle(**kw, state_prefix="c", idle_probe=lambda: probe_answer)
    assert renewed["outcome"] == "IDLE" and renewed["steps"]["verify"]["ok"] is True and Store(store.root).states() == before
    assert verify.check_seal(Store(store.root), head) == []


def test_a_probe_in_doubt_or_failing_means_a_normal_cycle(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    assert cycle.run_cycle(**kw, state_prefix="a", idle_probe=lambda: {"idle": False, "why": "new ledger lines"})["outcome"] == "OK"
    def broken():
        raise RuntimeError("index unreadable")
    out = cycle.run_cycle(**kw, state_prefix="b", idle_probe=broken)
    assert out["outcome"] == "OK" and "probe failed" in out["steps"]["idle_probe"]["why"] and calls["n"] == 2
    assert len(Store(store.root).states()) == 3


def test_the_idle_probe_without_a_work_index_is_never_idle(tmp_path):
    from coprepan.csd import idle

    answer = idle.probe(runtime=tmp_path, ledger=tmp_path / "l.jsonl", store_root=tmp_path / "s", index_path=tmp_path / "none.sqlite")
    assert answer["idle"] is False and "no work index" in answer["why"]


@pytest.mark.parametrize("error,transient", [
    (OSError(errno.EBUSY, "busy"), True), (OSError(errno.ENOSPC, "disk full"), True), (PermissionError(errno.EACCES, "denied"), True),
    (OSError(13, "sharing violation", None, 32), True), (sqlite3.OperationalError("database is locked"), True),
    (StoreError("/x: another writer holds the store ({})"), True), (MemoryError(), True), (TimeoutError(), True),
    (FileNotFoundError(errno.ENOENT, "gone"), False), (ValueError("bad"), False), (RuntimeError("the ledger changed"), False),
    (StoreError("segment catalogue does not match its header"), False), (KeyError("x"), False)])
def test_cycle_errors_are_classified(error, transient):
    assert cycle.is_transient(error) is transient


def test_a_transient_failure_backs_off_and_resets_itself_an_integrity_failure_stays_sticky(tmp_path):
    store, kw, calls = _cycle_world(tmp_path)
    now = {"t": datetime(2026, 12, 22, 3, 0, tzinfo=timezone.utc)}
    clock = lambda: now["t"]  # noqa: E731
    calls["raise"] = OSError(errno.EBUSY, "resource busy")
    for expected_wait in (15, 30, 60, 120):
        out = cycle.run_cycle(**kw, clock=clock)
        assert out["outcome"] == "TRANSIENT_FAILED" and out["consecutive_failures"] == 0
        retry = datetime.fromisoformat(out["retry_after"].replace("Z", "+00:00"))
        assert retry - now["t"] == timedelta(minutes=expected_wait)
        n = calls["n"]
        waiting = cycle.run_cycle(**kw, clock=clock)                                         # before retry_after: nothing is tried
        assert waiting["outcome"] == "BACKOFF" and calls["n"] == n and waiting["retry_after"] == out["retry_after"]
        now["t"] = retry + timedelta(seconds=1)
    for _ in range(3):                                                                       # the cap of the back-off
        now["t"] += timedelta(hours=5)
        out = cycle.run_cycle(**kw, clock=clock)
    assert out["outcome"] == "TRANSIENT_FAILED" and datetime.fromisoformat(out["retry_after"].replace("Z", "+00:00")) - now["t"] == timedelta(hours=4)
    calls["raise"] = None                                                                    # the condition passes: reset by itself
    now["t"] += timedelta(hours=5)
    ok = cycle.run_cycle(**kw, clock=clock)
    assert ok["outcome"] == "OK" and ok["transient_failures"] == 0 and ok.get("retry_after") is None
    calls["raise"] = RuntimeError("the ledger prefix changed")                               # integrity: three in a row, then sticky
    assert cycle.run_cycle(**kw, clock=clock)["outcome"] == "FAILED"
    assert cycle.run_cycle(**kw, clock=clock)["outcome"] == "FAILED"
    third = cycle.run_cycle(**kw, clock=clock)
    assert third["outcome"] == "BLOCKED_FAILURES" and "3 failures in a row" in third["blocker"] and third["blocked_cause"] == "INTEGRITY"
    calls["raise"] = None
    assert cycle.run_cycle(**kw, clock=clock)["outcome"] == "BLOCKED_FAILURES"              # stays blocked until a person resets


def test_a_transient_condition_that_does_not_pass_never_ends_in_a_lasting_stop(tmp_path):
    """Since 2026-12-22 (audit closure 9.B) a reversible condition is retried on the capped back-off for as long as it lasts: the
    earlier rule turned 24 of them in a row into a ``BLOCKED_FAILURES`` that only a person could lift. The fourteen-day runs are in
    ``test_csd_cycle_escalation.py``."""
    store, kw, calls = _cycle_world(tmp_path)
    now = {"t": datetime(2026, 12, 22, 3, 0, tzinfo=timezone.utc)}
    calls["raise"] = sqlite3.OperationalError("database is locked")
    outcomes = []
    for _ in range(30):
        outcomes.append(cycle.run_cycle(**kw, clock=lambda: now["t"])["outcome"])
        now["t"] += timedelta(hours=5)
    assert set(outcomes) == {"TRANSIENT_FAILED"}                                            # 30 in a row: still retrying, never blocked
    calls["raise"] = None
    assert cycle.run_cycle(**kw, clock=lambda: now["t"])["outcome"] == "OK"                 # and the first success ends it, no reset


def test_refused_documents_appear_in_the_cycle_status_with_their_reason(tmp_path):
    index = tmp_path / "index.sqlite"
    db = sqlite3.connect(index)
    db.execute("CREATE TABLE refused(fetch_id TEXT PRIMARY KEY, reason TEXT NOT NULL, detail TEXT)")
    db.executemany("INSERT INTO refused VALUES (?,?,?)", [("ft1:a", "analysis_contract_violation", "tokens[63]: lemma='' is not a valid value"),
                                                           ("ft1:b", "analysis_contract_violation", "tokens[1559]: lemma='' is not a valid value"),
                                                           ("ft1:c", "withdrawn", None)])
    db.commit()
    db.close()
    summary = cycle.refused_documents(index)
    assert summary["count"] == 3 and summary["by_reason"] == {"analysis_contract_violation": 2, "withdrawn": 1}
    assert {d["fetch_id"]: d["detail"] for d in summary["documents"]}["ft1:a"] == "tokens[63]: lemma='' is not a valid value"
    assert cycle.refused_documents(tmp_path / "none.sqlite") == {"count": 0, "by_reason": {}, "documents": []}
    assert cycle.refused_documents(tmp_path)["count"] is None                                # unreadable: reported, never a crash
    store, kw, calls = _cycle_world(tmp_path)
    kw["index_path"] = index
    out = cycle.run_cycle(**kw, state_prefix="a", idle_probe=None)
    assert out["outcome"] in ("OK", "FAILED")                                                # the lock step reads the real index format
    # (the status carries the report whenever the cycle ends OK, IDLE or VERIFY_FAILED)
    if out["outcome"] == "OK":
        assert out["refused"]["count"] == 3 and json.loads((kw["status_dir"] / cycle.STATUS).read_text(encoding="utf-8"))["refused"]["by_reason"]


# --- OPS-3 -----------------------------------------------------------------------------------------------------------------------


def test_a_year_one_placeholder_date_no_longer_overflows_and_is_a_placeholder():
    stated = datetime(1, 1, 1, 0, 0, tzinfo=timezone(timedelta(hours=2)))
    assert QS.local_date(stated, "America/Lima") == date(1, 1, 1)                           # was: OverflowError
    assert QS.local_date(stated, None) == date(1, 1, 1)
    assert QS.local_date(datetime(2026, 12, 30, 23, 0, tzinfo=timezone(timedelta(hours=-5))), "America/Bogota") == date(2026, 12, 30)
    html = ('<html><head><meta property="article:published_time" content="0001-01-01T00:00:00+02:00"></head><body></body></html>')
    record = PD.decide(html=html, url="https://example.org/nota", timezone_name="America/Lima", retrieved_at="2026-12-12T10:00:00Z")
    assert record["verdict"] == PD.UNKNOWN and record["date"] is None                       # the class every other placeholder has
    assert [r["problem"] for r in record["statements"]["publication"]] == ["placeholder"]
    year_one_naive = PD.decide(html=html.replace("+02:00", ""), url="https://example.org/nota", timezone_name="America/Lima",
                               retrieved_at="2026-12-12T10:00:00Z")
    assert year_one_naive["verdict"] == PD.UNKNOWN
    assert PD.decide(html=html.replace("0001-01-01", "1970-01-01"), url="https://example.org/nota", timezone_name="America/Lima",
                     retrieved_at="2026-12-12T10:00:00Z")["verdict"] == PD.UNKNOWN          # unchanged for the others


# --- CSD-3: the protection copies are read again -----------------------------------------------------------------------------------


def _backed_up(tmp_path: Path):
    store = _chain(tmp_path)
    broot = tmp_path / "d_backup" / "csd"
    broot.parent.mkdir()
    assert backup.run_backup(store.root, broot, keep=7, today="2026-12-17")["outcome"] == "COPIED"
    return store, broot


def test_a_rotation_rereads_a_bucket_of_the_release_objects_through_the_copys_own_evidence(tmp_path):
    from coprepan.csd import protection

    _store, broot = _backed_up(tmp_path)
    copy = broot / "2026-12-17" / "store"
    runs_before = sum(1 for line in (copy / "EVIDENCE.jsonl").read_text(encoding="utf-8").splitlines() if '"statement":"run"' in line)
    out = protection.run(broot)
    assert out["BACKUP"]["result"] == "PASS" and out["failed"] is False and "PRESERVATION" not in out
    runs_after = sum(1 for line in (copy / "EVIDENCE.jsonl").read_text(encoding="utf-8").splitlines() if '"statement":"run"' in line)
    assert runs_after == runs_before + 1                                                   # verify's own mechanism: one more run on the copy
    status = json.loads((broot / protection.STATUS).read_text(encoding="utf-8"))
    entry = status["copies"]["BACKUP"]
    assert status["schema"] == protection.SCHEMA and entry["result"] == "PASS" and entry["copy_id"] == backup.read_record(broot / "2026-12-17")["copy_id"]
    assert entry["last_full_verification_utc"] == backup.read_record(broot / "2026-12-17")["at"]
    assert entry["last_rotation_utc"] and entry["oldest_object_evidence_utc"] and entry["state"] in ("s1", "r1")
    assert entry["oldest_object_evidence_utc"] <= entry["last_rotation_utc"]
    # the gated reader still accepts the state the rotation renewed
    assert verify.check_seal(Store(copy), entry["state"]) == []


def test_a_damaged_object_of_a_protection_copy_is_found_within_a_cycle_of_rotations(tmp_path):
    from coprepan.csd import preserve, protection

    store, broot = _backed_up(tmp_path)
    copy = broot / "2026-12-17" / "store"
    victim = sorted(_segments_of(Store(copy), "r1"))[0]
    path = Store(copy).object_path(victim)
    before = path.stat()
    _flip_a_byte(copy, victim)
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))        # size and mtime as before: only a re-hash can see it
    found = None
    for _ in range(protection.BUCKETS * 2):
        out = protection.run(broot)
        if out["failed"]:
            found = out
            break
    assert found is not None, "the damaged object was not found within two cycles of the rotation"
    status = protection.read_status(broot)
    assert status["copies"]["BACKUP"]["result"] == "FAIL" and status["attention"][0].startswith("PROTECTION_COPY_DAMAGED")
    assert victim in json.dumps(status["copies"]["BACKUP"]["problems"])
    assert preserve.exit_code({"outcome": "ALREADY_PRESERVED", "protection_rotation": {"failed": True}}) == 1
    assert preserve.status_exit(preserve.status(broot)) == 1


def test_a_share_that_does_not_answer_is_a_recorded_skip_never_a_failure(tmp_path):
    from coprepan.csd import preserve, protection

    _store, broot = _backed_up(tmp_path)
    to = tmp_path / "share" / "csd"
    (tmp_path / "share").mkdir()
    assert preserve.run_preserve(broot, to, require_other_volume=False)["outcome"] == "PRESERVED"
    first = json.loads((broot / protection.STATUS).read_text(encoding="utf-8"))["copies"]
    assert first["PRESERVATION"]["result"] == "PASS" and first["PRESERVATION"]["copy_id"] != first["BACKUP"]["copy_id"]
    held = preserve.run_preserve(broot, to, require_other_volume=False, hold=lambda: ("DEFERRED_SHARE_UNAVAILABLE", "share down"))
    assert held["outcome"] == "ALREADY_PRESERVED" and held["protection_rotation"]["PRESERVATION"]["result"] == "SKIPPED"
    assert held["protection_rotation"]["BACKUP"]["result"] == "PASS" and preserve.exit_code(held) == 0
    entry = json.loads((broot / protection.STATUS).read_text(encoding="utf-8"))["copies"]["PRESERVATION"]
    assert entry["skip"]["result"] == "SKIPPED" and "did not reach the share" in entry["skip"]["reason"]
    assert entry["result"] == "PASS" and entry["last_pass_utc"] == first["PRESERVATION"]["last_pass_utc"]      # the earlier finding stays
    shown = preserve.status(broot, to)["protection_fixity"]["copies"]
    assert set(shown) == {"BACKUP", "PRESERVATION"} and shown["PRESERVATION"]["skip"]["result"] == "SKIPPED"


def test_a_copy_that_cannot_be_read_or_has_no_identity_is_skipped_with_its_reason(tmp_path):
    from coprepan.csd import protection

    _store, broot = _backed_up(tmp_path)
    copy = broot / "2026-12-17" / "store"
    gone = protection.rotate_copy(tmp_path / "nowhere" / "store")
    assert gone["result"] in ("SKIPPED", "ERROR") and gone["reason"]
    (copy / "COPY_ID.binding.json").write_text(json.dumps({"copy_id": "copy-other", "dev": 1, "ino": 2, "path": "x"}), encoding="utf-8")
    skipped = protection.rotate_copy(copy)
    assert skipped["result"] == "SKIPPED" and "binding" in skipped["reason"]


def test_the_rotation_is_bounded_and_resumes(tmp_path):
    from coprepan.csd import protection

    _store, broot = _backed_up(tmp_path)
    copy = broot / "2026-12-17" / "store"
    out = protection.rotate_copy(copy, stop=lambda: "test budget spent")
    assert out["result"] == "INCOMPLETE" and out["stopped"] == "test budget spent"
    assert protection.rotate_copy(copy)["result"] == "PASS"


def test_the_rotation_budget_starts_at_the_first_object_not_at_the_loading_of_the_state():
    from coprepan.csd import protection

    now = [0.0]
    stop = protection._deadline_stop(300, clock=lambda: now[0])
    now[0] = 2000.0                      # the state was loaded for longer than the budget
    assert stop() is None
    now[0] = 2300.0
    assert stop() is None
    now[0] = 2301.0
    assert "budget" in stop()
    assert protection._deadline_stop(None, clock=lambda: now[0])() is None


def test_a_release_frozen_from_the_head_does_not_put_the_whole_history_beyond_the_time_budget(tmp_path, monkeypatch):
    """Every state names its predecessor: only the release's own states, the start of the chain and the head are always verified."""
    import json

    from coprepan.csd import lifecycle

    names = [f"w{i:03d}" for i in range(60)] + ["rel"]

    class Chain:
        def states(self):
            return names

        def release_dir(self, s):
            return tmp_path / s

    for i, s in enumerate(names):
        (tmp_path / s).mkdir()
        (tmp_path / s / "CSD_RELEASE.json").write_text(json.dumps({"frozen_utc": f"2026-12-22T00:{i // 60:02d}:{i % 60:02d}Z",
                                                                "previous_release": names[i - 1] if i else None}), encoding="utf-8")
    monkeypatch.setattr(lifecycle, "plan", lambda store, keep_last=0, **_kw: {"kept": {"rel": ["release"], "w059": ["frozen from it"]}})
    tiers = dict(copying.verification_order(Chain()))
    assert {s for s, t in tiers.items() if t != "other"} == {"rel", "w059", "w000", "w058"}
    assert [tiers[s] for s in ("rel", "w059", "w000", "w058")] == ["release", "release", "base", "head"]


def test_retention_keeps_the_newest_copy_in_which_every_state_was_verified(tmp_path):
    import json

    def dated(day, complete):
        d = tmp_path / day
        (d / backup.COPY_DIR).mkdir(parents=True)
        rec = {"created_by": backup.CREATED_BY, "date": day, "ok": True, "at": f"{day}T00:00:00Z"}
        (d / backup.RECORD).write_text(json.dumps(rec if complete is None else {**rec, "verification_complete": complete}), encoding="utf-8")

    dated("2026-12-01", None)                                    # an old record without the field: complete
    for day in ("2026-12-02", "2026-12-03", "2026-12-04"):
        dated(day, False)
    out = backup.prune(tmp_path, keep=2, today="2026-12-04")
    assert [r["dir"] for r in out["removed"]] == ["2026-12-02"] and (tmp_path / "2026-12-01").is_dir()
    dated("2026-12-05", True)                                    # a newer complete one: the old one may go
    out = backup.prune(tmp_path, keep=2, today="2026-12-05")
    assert "2026-12-01" in [r["dir"] for r in out["removed"]]
