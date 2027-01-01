"""CPD-0089: the one lasting copy per medium, and one working state a day.

* each file is stored once; an unchanged store writes no payload; every state stays complete and verifiable;
* a loss, a shortened register or damaged bytes at the source never reach the copy; damage of the copy is found by reading and
  repaired only from bytes proven right; an interrupted run is carried on;
* the readers of the backup (status, distribution, PRESERVATION) use the lasting copy, and no further full copy is made;
* ordinary news waits for the day's state, nothing is lost by it, a withdrawal or a begun intake does not wait.

Needs the CANDIDATE pins pyarrow/duckdb; everything is written below ``tmp_path``.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import stat

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("duckdb")

from csd_dated_copy import make_dated_copy  # noqa: E402
from test_csd_ops_repairs import _chain, _flip_a_byte, _segments_of  # noqa: E402
from test_csd_store import SPEC, _csd_press_cli  # noqa: E402
from test_targeted_reprocessing import _deliver_late, _members, bench  # noqa: E402, F401

from coprepan.csd import backup as B, copying, distribution, idle, lasting as L, preserve as P, protection, release as R, retention, spec as S, verify as V  # noqa: E402
from coprepan.csd.lasting import payload  # noqa: E402
from coprepan.csd.store import Store  # noqa: E402

STATES = ["r1", "s1", "s2", "s3", "s4"]


@pytest.fixture(autouse=True)
def _no_workstation_signal(monkeypatch):
    monkeypatch.delenv("COPREPAN_SIBLING_PRESERVATION_STATE", raising=False)
    monkeypatch.setattr(P, "POLL_SECONDS", 0.0)


def files(root):
    return {rel: path.read_bytes() for rel, (_size, path) in payload(root).items() if rel != ".writer.lock.released"}


def times(root):
    return {rel: path.stat().st_mtime_ns for rel, (_size, path) in payload(root).items() if rel != ".writer.lock.released"}


def writable_rmtree(path):
    shutil.rmtree(path, onerror=lambda f, p, e: (os.chmod(p, stat.S_IWRITE), f(p)))


def freeze_next(store, state="s5", previous="s4", status="ACCEPTED_WITH_LIMITATION"):
    """The next working state with the content of the head: it brings its state files and no object."""
    raw = json.loads(json.dumps(SPEC))
    raw["layers"]["meta"]["status"] = status
    documents, cluster_of, binding, _g = R.binding_of(store, previous)
    R.freeze(store, S.load(raw), state_id=state, kind="working_state", documents=documents, cluster_of=cluster_of, binding=binding, previous=previous)


def rot(path):
    """One bit of a file changes, its size and time do not."""
    before = path.stat()
    os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 1
    path.write_bytes(bytes(data))
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))


@pytest.fixture()
def world(tmp_path):
    store = _chain(tmp_path)
    root = tmp_path / "d" / "csd_backup"
    root.parent.mkdir()
    first = L.run_backup(store.root, root)
    assert first["outcome"] == "SUPPLEMENTED", first
    return {"store": store, "root": root, "copy": root / "lasting" / "store", "to": tmp_path / "share" / "csd", "tmp": tmp_path}


def run(w, **kw):
    return L.run_backup(w["store"].root, w["root"], **kw)


def send(w, **kw):
    w["to"].parent.mkdir(exist_ok=True)
    return L.run_preserve(w["root"], w["to"], require_other_volume=False, **kw)


# --- the first copy, supplementing, restoring ----------------------------------------------------------------------------------


def test_the_first_copy_is_complete_and_verified_and_an_unchanged_store_writes_no_payload(world):
    assert files(world["copy"]) == files(world["store"].root)
    record = B.read_record(world["root"] / "lasting")
    assert set(record["verified"]) == set(STATES) and record["verification_complete"] and Store(world["copy"]).copy_id != world["store"].copy_id
    before = times(world["copy"])
    again = run(world)
    assert again["outcome"] == "UNCHANGED" and (again["supplement"]["copied"], again["supplement"]["bytes"]) == (0, 0) and B.exit_code(again) == 0
    assert times(world["copy"]) == before
    assert len(B.read_record(world["root"] / "lasting")["contents"]) == 1


def test_a_new_state_adds_its_own_files_only_and_every_state_stays_verifiable(world):
    before = times(world["copy"])
    freeze_next(world["store"])
    out = run(world)
    assert out["outcome"] == "SUPPLEMENTED" and out["supplement"]["new_states"] == ["s5"]
    changed = {rel for rel, at in times(world["copy"]).items() if before.get(rel) != at}
    assert {rel for rel in changed if not rel.endswith(".jsonl")} == {rel for rel in files(world["store"].root) if rel.startswith("releases/s5/")}
    record = B.read_record(world["root"] / "lasting")
    assert set(record["verified"]) == {*STATES, "s5"} and len(record["contents"]) == 2
    assert V.verify_states(Store(world["copy"]), [*STATES, "s5"], must=6, resume=True)["ok"]


def test_the_store_is_restored_from_the_lasting_copy_alone(world):
    want = files(world["store"].root)
    writable_rmtree(world["store"].root)
    out = copying.copy_store(world["copy"], world["tmp"] / "restored")
    assert out["ok"] and out["complete"] and set(out["verified"]) == set(STATES)
    assert files(world["tmp"] / "restored") == want


def test_an_old_verification_is_renewed_on_the_same_copy(world):
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=31)
    first = {s: v["verified_utc"] for s, v in B.read_record(world["root"] / "lasting")["verified"].items()}
    assert run(world, now=later)["outcome"] == "UNCHANGED"
    second = {s: v["verified_utc"] for s, v in B.read_record(world["root"] / "lasting")["verified"].items()}
    assert set(second) == set(first) and all(second[s] > first[s] for s in first)


# --- damage and loss ------------------------------------------------------------------------------------------------------------


def test_what_is_lost_at_the_source_stays_in_the_copy_and_is_reported(world):
    store = world["store"]
    lost = store.object_path(sorted(_segments_of(store, "s2") - _segments_of(store, "s4") - _segments_of(store, "r1"))[0])
    rel = lost.relative_to(store.root).as_posix()
    os.chmod(lost, stat.S_IWRITE | stat.S_IREAD)
    lost.unlink()
    out = run(world)
    assert out["outcome"] == "FILES_MISSING" and rel in out["files_missing"] and B.exit_code(out) == 1
    assert V.verify_states(Store(world["copy"]), ["s2"], must=1, resume=True)["ok"]
    assert any(a.startswith("FILES_MISSING") for a in B.status(world["root"])["attention"])
    (world["root"] / "accepted_file_losses.json").write_text(json.dumps({rel: "test"}), encoding="utf-8")
    assert run(world)["outcome"] == "UNCHANGED"


@pytest.mark.parametrize("name, damaged", [
    ("REGISTRY.jsonl", b""), ("INTAKES.jsonl", b'{"x": 1}\n'), ("TYPES.json", b"{}"), ("releases/s2/CSD_RELEASE.json", b"{}")])
def test_a_shortened_or_other_file_never_replaces_the_held_one(world, name, damaged):
    held, record = (world["copy"] / name).read_bytes(), B.read_record(world["root"] / "lasting")
    path = world["store"].root / name
    os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
    path.write_bytes(damaged)
    out = run(world)
    assert out["outcome"] == "CONFLICT" and any(c.startswith(name) for c in out["supplement"]["conflicts"]) and B.exit_code(out) == 1
    assert (world["copy"] / name).read_bytes() == held
    assert B.read_record(world["root"] / "lasting") == record                                  # it stands, and ages


def test_an_object_damaged_at_the_source_is_not_taken_over_and_no_state_is_completed(tmp_path):
    store = _chain(tmp_path)
    segment = sorted(_segments_of(store, "s4"))[0]
    _flip_a_byte(store.root, segment)
    root = tmp_path / "csd_backup"
    out = L.run_backup(store.root, root)
    assert out["outcome"] == "SOURCE_DAMAGED" and segment in out["blocker"] and B.newest_verified(root) is None
    assert not list((root / "lasting" / "store" / "objects").rglob(f"{segment}*"))
    assert not list((root / "lasting" / "store").glob("releases/*/CSD_RELEASE.json"))


@pytest.mark.parametrize("kind", ["object", "state file"])
def test_bytes_that_changed_on_the_medium_are_found_by_reading_and_repaired_from_the_source(world, kind):
    copy = Store(world["copy"])
    path = copy.object_path(sorted(_segments_of(copy, "s4"))[0]) if kind == "object" else copy.release_dir("s2") / "DOCUMENTS.parquet"
    good = path.read_bytes()
    rot(path)
    out = run(world)
    assert out["outcome"] == "UNCHANGED" and out["supplement"]["repaired_count"] == 1 and path.read_bytes() == good
    aside = list((world["root"] / "lasting" / "set_aside").iterdir())
    assert len(aside) == 1 and aside[0].read_bytes() != good                                    # the damaged file is kept for a person


def test_a_damaged_file_the_source_cannot_prove_is_left_and_reported(world):
    copy = Store(world["copy"])
    name = "releases/s2/DOCUMENTS.parquet"
    rot(world["copy"] / name)
    rot(world["store"].root / name)
    with open(world["store"].root / name, "ab") as handle:
        handle.write(b"x")
    bad = (copy.root / name).read_bytes()
    out = run(world)
    assert out["outcome"] == "CONFLICT" and (copy.root / name).read_bytes() == bad and not (world["root"] / "lasting" / "set_aside").exists()


def test_a_file_missing_in_the_copy_is_brought_back_and_one_missing_on_both_sides_is_reported(world):
    copy = Store(world["copy"])
    path = copy.object_path(sorted(_segments_of(copy, "s4"))[0])
    good = path.read_bytes()
    path.unlink()
    out = run(world)
    assert out["supplement"]["repaired_count"] == 1 and path.read_bytes() == good
    name = "releases/s2/DOCUMENTS.parquet"
    os.chmod(world["store"].root / name, stat.S_IWRITE | stat.S_IREAD)
    (world["store"].root / name).unlink()
    (world["copy"] / name).unlink()
    gone = run(world)
    assert gone["outcome"] == "CONFLICT" and "gone from this copy and from the source" in gone["blocker"]


def test_the_reading_takes_the_files_read_longest_ago_within_its_time(world):
    ledger = world["root"] / "lasting" / "FILE_FIXITY.jsonl"
    rows = [json.loads(x) for x in ledger.read_text(encoding="utf-8").splitlines()]
    assert {r["path"] for r in rows} == set(files(world["copy"]))                              # every file has been read on this medium
    assert run(world, reread_seconds=0)["supplement"]["reread"] == 0
    rows[3]["verified_utc"] = "2020-01-01T00:00:00Z"
    ledger.write_text("".join(json.dumps(r) + "\n" for r in rows[:-1]), encoding="utf-8")      # one old row, one file never noted
    out = run(world, reread_seconds=0)
    after = {r["path"]: r["verified_utc"] for r in map(json.loads, ledger.read_text(encoding="utf-8").splitlines())}
    assert out["supplement"]["reread"] == 1 and rows[-1]["path"] in after                        # what was never noted is always read
    assert run(world, reread_seconds=60)["supplement"]["reread"] == len(rows)


def test_a_failed_verification_withdraws_the_record_and_the_next_run_repairs(world, monkeypatch):
    copy = Store(world["copy"])
    path = copy.object_path(sorted(_segments_of(copy, "s4"))[0])
    freeze_next(world["store"])
    rot(path)
    os.utime(path)                                                                            # a new time: the verification reads it again
    out = run(world, reread_seconds=0)
    assert out["outcome"] == "VERIFY_FAILED" and B.read_record(world["root"] / "lasting") is None and B.exit_code(out) == 1
    healed = run(world, reread_seconds=0)                                                       # reads everything without being told to
    assert healed["outcome"] == "UNCHANGED" and healed["supplement"]["repaired_count"] == 1
    assert set(B.read_record(world["root"] / "lasting")["verified"]) == {*STATES, "s5"}


# --- interruption ---------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("at", ["PARTS.parquet", "CSD_RELEASE.json", "REGISTRY.jsonl"])
def test_a_run_cut_off_leaves_the_earlier_states_and_the_next_one_finishes(world, monkeypatch, at):
    freeze_next(world["store"])
    real = L._write

    def cut(source, target, **kw):
        if target.name == at:
            target.with_name(target.name + ".tmp").write_bytes(b"half")
            raise KeyboardInterrupt
        return real(source, target, **kw)

    monkeypatch.setattr(L, "_write", cut)
    with pytest.raises(KeyboardInterrupt):
        run(world)
    monkeypatch.setattr(L, "_write", real)
    assert B.newest_verified(world["root"])[0] == "lasting" and "s5" not in B.read_record(world["root"] / "lasting")["verified"]
    assert V.verify_states(Store(world["copy"]), ["r1", "s4"], must=2, resume=True)["ok"]
    out = run(world)
    assert out["outcome"] == "SUPPLEMENTED" and out["supplement"]["conflicts"] == []
    assert files(world["copy"]) == files(world["store"].root) and "s5" in B.read_record(world["root"] / "lasting")["verified"]


def test_a_first_copy_cut_off_is_carried_on_without_sending_anything_twice(tmp_path, monkeypatch):
    store = _chain(tmp_path)
    root, real, done = tmp_path / "csd_backup", L._write, []

    def cut(source, target, **kw):
        if len(done) == 9:
            raise KeyboardInterrupt
        done.append(target)
        return real(source, target, **kw)

    monkeypatch.setattr(L, "_write", cut)
    with pytest.raises(KeyboardInterrupt):
        L.run_backup(store.root, root)
    monkeypatch.setattr(L, "_write", real)
    assert B.newest_verified(root) is None
    out = L.run_backup(store.root, root)
    assert out["outcome"] == "SUPPLEMENTED" and out["supplement"]["copied"] == len(files(store.root)) - 9


def test_a_write_that_reads_back_differently_is_not_put_in_place(world, monkeypatch):
    freeze_next(world["store"])
    real = os.fsync
    monkeypatch.setattr(L.os, "fsync", lambda fd: (real(fd), os.ftruncate(fd, 1)))
    out = run(world)
    assert out["outcome"] == "COPY_FAILED" and "read back" in out["blocker"]
    assert not (world["copy"] / "releases" / "s5" / "CSD_RELEASE.json").exists()


def test_a_held_store_is_waited_for_and_a_dead_writers_lock_is_taken_over(world):
    held = world["store"].writer("another")
    held.__enter__()
    waits = []

    def sleep(seconds):
        waits.append(seconds)
        if len(waits) == 2:
            held.__exit__(None, None, None)

    assert run(world, sleep=sleep)["outcome"] == "UNCHANGED" and len(waits) == 2
    with world["store"].writer("another"):
        assert run(world, lock_wait_seconds=0)["outcome"] == "BLOCKED_LOCK"
    from coprepan.csd import lock_recovery

    dead = {**lock_recovery.own_lock_fields(), "pid": 999_999, "process_started": 1.0}
    (world["copy"] / ".writer.lock").write_text(json.dumps(dead), encoding="utf-8")
    assert run(world, lock_wait_seconds=0)["outcome"] == "UNCHANGED"


# --- what moves, and what is refused ---------------------------------------------------------------------------------------------


def test_a_withdrawn_object_is_withdrawn_in_the_copy_without_being_stored_twice(world):
    store = world["store"]
    path = store.object_path(sorted(_segments_of(store, "s2") - _segments_of(store, "s4") - _segments_of(store, "r1"))[0])
    rel = path.relative_to(store.root).as_posix()
    moved = store.root / "retired" / rel.split("/", 1)[1]
    moved.parent.mkdir(parents=True, exist_ok=True)
    os.replace(path, moved)
    out = L.supplement(store.root, world["root"] / "lasting", medium="BACKUP")
    assert out["complete"] and (out["moved"], out["bytes"]) == (1, 0)
    assert not (world["copy"] / rel).exists() and (world["copy"] / moved.relative_to(store.root)).is_file()


def test_a_sealed_registry_epoch_is_followed_and_loses_no_line(world):
    held = (world["copy"] / "REGISTRY.jsonl").read_bytes()
    world["store"].seal_epoch(reason="test")
    assert run(world)["outcome"] == "SUPPLEMENTED"
    assert files(world["copy"]) == files(world["store"].root)
    assert any(p.read_bytes().startswith(held) for p in (world["copy"] / "provenance" / "registry").glob("epoch-*.jsonl"))


def test_only_a_lasting_copy_of_the_same_medium_is_supplemented(world, tmp_path):
    store = world["store"].root
    with pytest.raises(L.SupplementRefused, match="not of 'PRESERVATION'"):
        L.supplement(store, world["root"] / "lasting", medium="PRESERVATION")
    (tmp_path / "dated" / "store").mkdir(parents=True)
    with pytest.raises(L.SupplementRefused, match="no lasting copy"):
        L.supplement(store, tmp_path / "dated", medium="BACKUP")
    with pytest.raises(L.SupplementRefused, match="lie in each other"):
        L.supplement(store, store / "inside", medium="BACKUP")


def test_a_dated_copy_that_still_exists_stays_untouched_and_stays_readable(tmp_path):
    store = _chain(tmp_path)
    root = tmp_path / "csd_backup"
    make_dated_copy(store.root, root, "2026-12-29")
    assert B.verified_names(root) == ["2026-12-29"] and B.status(root)["newest_verified"] == "2026-12-29"
    assert [r["release_id"] for r in distribution.releases(root)] == ["r1"]
    dated = {p.relative_to(root): p.stat().st_mtime_ns for p in (root / "2026-12-29").rglob("*")}
    assert L.run_backup(store.root, root)["outcome"] == "SUPPLEMENTED"
    assert B.verified_names(root) == ["lasting", "2026-12-29"] and B.status(root)["attention"] == []
    assert "lasting" in json.dumps(distribution.releases(root)) and retention.reference_copy(root, require_preservation=False)["copy"]["date"] == "lasting"
    (tmp_path / "share").mkdir()
    assert L.run_preserve(root, tmp_path / "share" / "csd", require_other_volume=False)["outcome"] == "PRESERVED"
    assert P.status(root, tmp_path / "share" / "csd", check_share=True)["fully_protected_date"] == "lasting"
    assert {p.relative_to(root): p.stat().st_mtime_ns for p in (root / "2026-12-29").rglob("*")} == dated


# --- PRESERVATION ---------------------------------------------------------------------------------------------------------------


def test_the_share_receives_what_is_new_once_and_the_status_says_what_waits(world):
    assert P.status(world["root"])["protection"] == "PENDING_PRESERVATION"
    first = send(world)
    assert first["outcome"] == "PRESERVED", first
    there = world["to"] / "lasting" / "store"
    assert files(there) == files(world["store"].root)
    ids = {Store(p).copy_id for p in (world["store"].root, world["copy"], there)}
    assert len(ids) == 3 and P.read_record(world["to"] / "lasting")["required_states"]["releases"] == ["r1"]
    done = P.status(world["root"])
    assert done["protection"] == "FULL" and done["fully_protected_date"] == "lasting" and done["pending"] == []
    assert retention.reference_copy(world["root"])["copy"]["date"] == "lasting"
    before = times(there)
    assert send(world)["outcome"] == "ALREADY_PRESERVED" and times(there) == before
    freeze_next(world["store"])
    run(world)
    waits = P.status(world["root"], now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=80))
    assert waits["protection"] == "BACKLOG_EXCEEDED" and retention.reference_copy(world["root"])["copy"] is None
    second = send(world)
    assert second["outcome"] == "PRESERVED" and second["supplement"]["new_states"] == ["s5"]
    assert second["supplement"]["copied"] == len([rel for rel in files(there) if rel.startswith("releases/s5/")]) + second["supplement"]["grown_count"]
    assert P.status(world["root"])["protection"] == "FULL"


@pytest.mark.parametrize("refusals, outcome", [(2, "PRESERVED"), (100, "SHARE_UNAVAILABLE")])
def test_a_file_the_share_holds_for_a_moment_is_moved_again_and_a_lasting_refusal_stands(world, monkeypatch, refusals, outcome):
    real, refused = os.replace, {}

    def held(source, target):
        name = str(target)
        if "objects" in name and str(world["to"]) in name and refused.setdefault("name", name) == name and refused.get("n", 0) < refusals:
            refused["n"] = refused.get("n", 0) + 1
            raise PermissionError(13, "held by another process", str(source))
        return real(source, target)

    monkeypatch.setattr(L, "HELD_WAITS", (0.0,) * 3)
    world["to"].parent.mkdir()
    monkeypatch.setattr(L.os, "replace", held)
    result = L.run_preserve(world["root"], world["to"], require_other_volume=False)
    assert result["outcome"] == outcome, result.get("blocker")
    assert refused["n"] == min(refusals, 4)


def test_the_hold_and_the_time_budget_stop_the_transfer_and_the_next_run_carries_on(world):
    held = send(world, hold=lambda: ("SCHEDULED_PAUSE", "window"))
    assert held["outcome"] == "SCHEDULED_PAUSE" and not world["to"].exists()
    asked = []

    def after_a_while():
        asked.append(1)
        return ("DEFERRED_RESOURCE_PRIORITY", "window closed") if len(asked) > 12 else None

    cut = send(world, hold=after_a_while)
    sent = cut["supplement"]["copied"]
    assert cut["outcome"] == "STOPPED_HELD" and cut["resumable"] and 0 < sent < len(files(world["copy"])) and P.exit_code(cut) == 3
    assert P.read_record(world["to"] / "lasting") is None and P.status(world["root"])["protection"] == "PENDING_PRESERVATION"
    done = send(world)
    assert done["outcome"] == "PRESERVED" and done["supplement"]["copied"] == len(files(world["copy"])) - sent
    again = send(world, hold=lambda: ("SCHEDULED_PAUSE", "window"))
    assert again["outcome"] == "ALREADY_PRESERVED" and "not contacted" in again["basis"]


def test_the_transfer_is_paced(world):
    slept = []
    out = send(world, max_bytes_per_second=1000, sleep=slept.append)
    assert out["outcome"] == "PRESERVED" and sum(slept) >= 0.9 * out["supplement"]["bytes"] / 1000


def test_damage_on_the_share_is_found_repaired_from_the_local_copy_and_cleared(world):
    send(world)
    there = Store(world["to"] / "lasting" / "store")
    path = there.object_path(sorted(_segments_of(there, "r1"))[0])
    good = path.read_bytes()
    rot(path)
    found = None
    for _ in range(protection.BUCKETS):                                                       # the rotation reads a part of the objects a run
        found = send(world, reread_seconds=0)
        if P.exit_code(found) == 1:
            break
    assert P.exit_code(found) == 1 and any("PROTECTION_COPY_DAMAGED" in a for a in found["attention"])
    healed = send(world, reread_seconds=0)
    assert path.read_bytes() == good and healed["supplement"]["repaired_count"] == 1 and P.exit_code(healed) == 0
    assert not any("DAMAGED" in a for a in healed.get("attention") or [])


def test_nothing_is_sent_from_an_unverified_or_foreign_copy(world, tmp_path):
    record = world["root"] / "lasting" / B.RECORD
    saved = record.read_bytes()
    record.unlink()
    assert send(world)["outcome"] == "NO_VERIFIED_BACKUP" and not world["to"].exists()
    doc = json.loads(saved)
    record.write_text(json.dumps({**doc, "copy_id": "copy-other"}), encoding="utf-8")
    assert send(world)["outcome"] == "SOURCE_NOT_INTACT" and not world["to"].exists()


def test_the_command_line_runs_both_steps(world, capsys):
    cli = _csd_press_cli()
    base = ["backup", "--store", str(world["store"].root), "--to-root", str(world["root"])]
    assert cli.main([*base, "--lasting"]) == 0 and json.loads(capsys.readouterr().out)["outcome"] == "UNCHANGED"
    assert cli.main(base) == 0 and json.loads(capsys.readouterr().out)["kind"] == "lasting"     # without the option: the same
    with pytest.raises(SystemExit):
        cli.main([*base, "--keep", "7"])
    capsys.readouterr()
    checkout = world["tmp"] / "workstation"
    checkout.mkdir()
    world["to"].parent.mkdir()
    send_ = ["preserve", "--backup-root", str(world["root"]), "--to-root", str(world["to"]), "--workstation-checkout", str(checkout),
             "--allow-same-volume", "--lasting", "--now"]
    assert cli.main([*send_, "2026-12-17T08:00:00+00:00"]) == 3                                  # the protection window of the share
    capsys.readouterr()
    assert cli.main([*send_, "2026-12-17T11:00:00+00:00"]) == 0
    assert json.loads(capsys.readouterr().out)["outcome"] == "PRESERVED"


# --- one working state a day -----------------------------------------------------------------------------------------------------


def test_the_day_turns_at_the_named_local_time():
    zone = dt.timezone(dt.timedelta(hours=1))
    at = lambda d, h, m=0: dt.datetime(2026, 12, d, h, m, tzinfo=zone)  # noqa: E731
    assert idle.day_taken("2026-12-30T20:12:00Z", "21:00", at(30, 23))
    assert idle.day_taken("2026-12-30T20:12:00Z", "21:00", at(31, 20, 59))
    assert not idle.day_taken("2026-12-30T20:12:00Z", "21:00", at(31, 21, 0))
    assert not idle.day_taken("2026-12-28T20:12:00Z", "21:00", at(30, 9))                     # the evening was missed: at once


def _probe(b, **kw):
    return idle.probe(runtime=b.workspace.root, ledger=b.ledger, store_root=b.store, index_path=b.index, **kw)


def test_new_rows_wait_for_the_evening_and_none_is_lost(bench):  # noqa: F811
    bench.increment("s1")
    frozen = dt.datetime.fromisoformat(R.manifest(Store(bench.store), "s1")["frozen_utc"].replace("Z", "+00:00"))
    day = dict(state_after=(frozen - dt.timedelta(minutes=5)).strftime("%H:%M"))
    quiet = _probe(bench, **day, now=frozen + dt.timedelta(hours=24))
    assert quiet["idle"] and "waiting" not in quiet                                            # nothing new: no state, on no day
    _deliver_late(bench)
    assert not _probe(bench)["idle"]                                                          # without the option: at once
    waits = _probe(bench, **day, now=frozen + dt.timedelta(hours=3))
    assert waits["idle"] and waits["head"]["state"] == "s1" and waits["waiting"]["ledger_lines"] == 1
    due = _probe(bench, **day, now=frozen + dt.timedelta(hours=24))
    assert not due["idle"] and "new complete ledger line" in due["why"]
    out = bench.increment("s2")
    assert out["new_rows"] == 1 and out["added"] == 1 and len(_members(bench, "s2")[0]) == len(_members(bench, "s1")[0]) + 1


def test_a_withdrawal_and_a_begun_intake_do_not_wait(bench, monkeypatch):  # noqa: F811
    from coprepan.csd import press_incremental

    bench.increment("s1")
    _deliver_late(bench)
    now = dt.datetime.now().astimezone()
    day = dict(state_after=(now - dt.timedelta(hours=1)).strftime("%H:%M"), now=now)
    assert _probe(bench, **day)["idle"]
    with monkeypatch.context() as m:
        m.setattr(Store, "withdrawn", lambda self: {"some-document": {}})
        assert not _probe(bench, **day)["idle"]
    args = dict(runtime=bench.workspace.root, ledger=bench.ledger, store_root=bench.store, index_path=bench.index, state_id="s2")
    with pytest.raises(RuntimeError, match="injected"):
        press_incremental.build_increment(**args, crash_after_freeze=True)
    got = _probe(bench, **day)
    assert not got["idle"] and "begun" in got["why"]
    out = press_incremental.build_increment(**args)
    assert out["adopted"] and out["added"] == 1 and _probe(bench)["idle"]


def test_one_state_for_two_deliveries_binds_what_a_chain_of_two_binds(bench):  # noqa: F811
    from coprepan.csd import press_incremental
    from test_targeted_reprocessing import NAMED, _adopt

    bench.increment("a1")
    root = bench.workspace.root / "csd-daily"
    root.mkdir()

    def daily(state):
        return press_incremental.build_increment(runtime=bench.workspace.root, ledger=bench.ledger, store_root=root / "store",
                                                 index_path=root / "index.sqlite", state_id=state)

    daily("b1")
    _deliver_late(bench)
    bench.increment("a2")
    _adopt(bench.monkeypatch, new=True)
    bench.reprocess(NAMED)
    bench.increment("a3")
    daily("b2")
    a, b = R.binding_of(Store(bench.store), "a3"), R.binding_of(Store(root / "store"), "b2")
    assert a[:3] == b[:3] and {k: sorted(v) for k, v in a[3].items()} == {k: sorted(v) for k, v in b[3].items()}
    assert V.verify_state(Store(root / "store"), "b2", full=True)["ok"]


def test_the_cycle_states_what_waits_and_is_no_failure(bench, tmp_path):  # noqa: F811
    from coprepan import observatory_export as E
    from coprepan.csd import cycle

    bench.increment("s1")
    _deliver_late(bench)
    now = dt.datetime.now().astimezone()
    out = cycle.run_cycle(store_root=bench.store, index_path=bench.index, status_dir=tmp_path / "status", increment=None, state_prefix="w",
                          idle_probe=lambda: _probe(bench, state_after=(now - dt.timedelta(hours=1)).strftime("%H:%M"), now=now))
    assert out["outcome"] == "IDLE" and out["state"] == "s1" and out["waiting"]["ledger_lines"] == 1 and out["consecutive_failures"] == 0
    assert E._cycle(out)["waiting"]["head_frozen_utc"]
