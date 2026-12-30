"""The backup of the workstation-only runtime state (CPD-0078): incremental, resumable, restorable, share rules kept."""

from __future__ import annotations

import importlib.util
import json
import os
import sqlite3
from pathlib import Path

import pytest

from coprepan import primary_backup, state_backup

REPO = Path(__file__).resolve().parents[1]


def write(root: Path, relative: str, data: bytes) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


@pytest.fixture
def places(tmp_path, monkeypatch):
    monkeypatch.setattr(state_backup, "CHUNK", 64)
    source = tmp_path / "workspace"
    write(source, "discovery/events.jsonl", b"".join(b'{"n": %d}\n' % n for n in range(40)))
    write(source, "layers/nlp_annotation/00/aa/payload", b"x" * 500)
    write(source, "layers/nlp_annotation/00/bb/payload", b"x" * 500)
    write(source, "packs/o/pk.warc.gz", b"preserved elsewhere")
    write(source, "csd/store/releases/r/file", b"own copies")
    write(source, "cache/preservation_manifests/m", b"re-seeded")
    write(source, "checks/verified-0.state", b"cache")
    write(source, "checks/integrity/receipts/r.json", b"{}")
    write(source, "work/x.tmp", b"transient")
    write(source, "admission/empty", b"")
    return source, tmp_path / "target"


def test_what_is_taken_and_a_restore_gives_it_back(places, tmp_path):
    source, target = places
    out = state_backup.run(source, target)
    assert out["errors"] == 0 and out["files"] == 5
    files = state_backup.listing(target)[0]
    assert sorted(files) == ["admission/empty", "checks/integrity/receipts/r.json", "discovery/events.jsonl",
                             "layers/nlp_annotation/00/aa/payload", "layers/nlp_annotation/00/bb/payload"]
    restored = tmp_path / "restored"
    assert state_backup.restore(target, restored)["failures"] == 0
    proof = state_backup.compare(restored, source, target)
    assert proof["equal"] == 5 and proof["differences"] == 0 and proof["changed_since_the_run"] == 0
    with pytest.raises(state_backup.StateBackupError):
        state_backup.restore(target, restored)                                  # only into an empty directory


def test_a_second_run_reads_only_what_changed_and_keeps_the_history(places, tmp_path):
    source, target = places
    first = state_backup.run(source, target)
    again = state_backup.run(source, target)
    assert again["read_files"] == 0 and again["stored_bytes"] == 0 and again["files"] == 5
    with open(source / "discovery/events.jsonl", "ab") as handle:
        handle.write(b'{"n": 40}\n{"half')
    (source / "layers/nlp_annotation/00/bb/payload").unlink()
    third = state_backup.run(source, target)
    assert third["read_files"] == 1 and third["files"] == 4
    assert third["stored_bytes"] < first["stored_bytes"]                        # the unchanged chunks are not stored again
    now = tmp_path / "now"
    state_backup.restore(target, now)
    assert (now / "discovery/events.jsonl").read_bytes().endswith(b'{"n": 40}\n')  # cut at the last complete line
    assert not (now / "layers/nlp_annotation/00/bb/payload").exists()
    then = tmp_path / "then"
    state_backup.restore(target, then, manifest=first["run"])
    assert (then / "layers/nlp_annotation/00/bb/payload").read_bytes() == b"x" * 500


def test_an_interrupted_run_keeps_its_finished_segments(places, monkeypatch):
    source, target = places
    monkeypatch.setattr(state_backup, "SEGMENT", 1)
    stored = state_backup._write

    def stop_at_the_manifest(path, data):
        if path.name.endswith(".json.zst"):
            raise KeyboardInterrupt
        stored(path, data)

    monkeypatch.setattr(state_backup, "_write", stop_at_the_manifest)
    with pytest.raises(KeyboardInterrupt):
        state_backup.run(source, target)
    assert state_backup.manifests(target) == [] and state_backup.chunk_index(target)
    monkeypatch.setattr(state_backup, "_write", stored)
    out = state_backup.run(source, target)
    assert out["errors"] == 0 and out["stored_bytes"] == 0


def test_the_mirror_copies_what_is_missing_stops_when_held_and_finishes_later(places, tmp_path, monkeypatch):
    source, target = places
    monkeypatch.setattr(state_backup, "SEGMENT", 1)
    state_backup.run(source, target)
    second = tmp_path / "share"
    calls = []
    held = state_backup.mirror(target, second, hold=lambda: None if not calls.append(1) and len(calls) <= 3 else "window")
    assert held["copied"] == 3 and held["held"] == "window" and not held["complete"]
    assert state_backup.status(target, second)["mirror_last_run"] is None        # no manifest before its segments
    done = state_backup.mirror(target, second)
    assert done["complete"] and state_backup.mirror(target, second)["missing_before"] == 0
    restored = tmp_path / "restored"
    assert state_backup.restore(second, restored)["failures"] == 0
    assert state_backup.compare(restored, source, second)["equal"] == 5


def test_verify_finds_damage_and_reads_again_by_age(places, tmp_path):
    source, target = places
    state_backup.run(source, target)
    first = state_backup.verify(target)
    assert first["checked"] == first["segments"] == 1 and first["unverified"] == 0 and not first["damaged"]
    assert state_backup.verify(target)["due"] == 0
    segment = next((target / "segments").glob("*.zst"))
    data = bytearray(segment.read_bytes())
    data[len(data) // 2] ^= 0xFF
    segment.write_bytes(bytes(data))
    broken = state_backup.verify(target, max_age_days=0)
    assert broken["damaged"] and broken["unverified"] == 1
    assert state_backup.restore(target, tmp_path / "r")["failures"] > 0         # a damaged chunk is never written silently


def test_the_csd_index_is_taken_as_a_consistent_snapshot_at_most_weekly(places):
    source, target = places
    path = write(source, "csd/index.sqlite", b"")
    path.unlink()
    connection = sqlite3.connect(path)
    connection.execute("create table t (v)")
    connection.execute("insert into t values (1)")
    connection.commit()
    out = state_backup.run(source, target)
    assert out["errors"] == 0 and "csd/index.sqlite" in state_backup.listing(target)[0]
    connection.execute("insert into t values (2)")
    connection.commit()
    connection.close()
    assert state_backup.run(source, target)["read_files"] == 0                   # younger than a week


def test_a_target_inside_the_source_is_refused(places):
    source, _ = places
    with pytest.raises(state_backup.StateBackupError):
        state_backup.run(source, source / "backup")


def test_the_preservation_backup_does_not_copy_the_mirror_again():
    assert "state_backup" in primary_backup.PRIMARY_SKIPPED_DIRECTORIES
    assert primary_backup._primary_excluded("state_backup/segments/a.zst")


def test_the_command_defers_the_share_and_still_copies(places, tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("state_backup_tool", REPO / "scripts" / "state_backup.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    source, target = places
    monkeypatch.setattr(tool, "below_normal_priority", lambda: None)
    monkeypatch.setattr(tool, "share_policy", lambda runtime: ((lambda: "weekend"), None))
    log = tmp_path / "runs.log"
    code = tool.main(["--log", str(log), "run", "--runtime", str(source), "--target", str(target), "--mirror", str(tmp_path / "share")])
    line = json.loads(log.read_text(encoding="utf-8").splitlines()[-1])
    assert code == 0 and line["mirror"] == {"deferred": "weekend"} and line["copy"]["files"] == 5
    assert not (tmp_path / "share").exists() and os.path.isdir(target / "manifests")


def test_a_vanished_file_and_a_shorter_table_are_losses_and_a_cache_file_is_not(places):
    """Night audit 2026-12-30: a register or a whole folder gone from the source was recorded as a normal removal, errors 0."""
    source, target = places
    write(source, "observatory/composition/c.json", b"{}")
    assert state_backup.run(source, target)["lost"] == 0
    (source / "observatory/composition/c.json").unlink()                         # removed in normal operation
    assert state_backup.run(source, target)["lost"] == 0
    (source / "layers/nlp_annotation/00/aa/payload").unlink()
    (source / "discovery/events.jsonl").write_bytes(b'{"n": 0}\n')
    out = state_backup.run(source, target)
    assert out["lost"] == 2 and out["first_lost"][0].startswith("discovery/events.jsonl: shorter")
    assert state_backup.status(target)["lost"] == 2                              # still said by the next status


def test_what_normal_operation_removes_or_moves_on_is_not_a_loss(places):
    """A queue entry moved on, a stop request and the markers of a finished check disappear every working day."""
    source, target = places
    gone = ["work/preservation_worker/inbox/pk1.json", "work/preservation_worker/receipts/pk1.json",
            "work/preservation_worker/STOP", "work/preservation_worker/supervisor/gave_up.json", "intake/in1/STOP",
            "checks/integrity/progress.state", "checks/integrity/attempt.json"]
    for name in gone:
        write(source, name, b"{}")
    state_backup.run(source, target)
    for name in gone:
        (source / name).unlink()
    assert state_backup.run(source, target)["lost"] == 0


def test_verify_notices_a_segment_that_is_gone(places):
    source, target = places
    state_backup.run(source, target)
    assert state_backup.verify(target)["damaged"] == []
    for path in (target / "segments").glob("*"):
        path.unlink()
    damaged = state_backup.verify(target)["damaged"]
    assert any("is gone" in d for d in damaged) and any("no index holds" in d for d in damaged)


def test_verify_notices_a_segment_that_was_gone_before_it_was_ever_verified(places):
    source, target = places
    state_backup.run(source, target)
    for path in (target / "segments").glob("*"):
        path.unlink()
    assert any("no index holds" in d for d in state_backup.verify(target)["damaged"])


def test_a_loss_stays_open_until_the_file_is_back_or_a_person_accepts_it(places):
    """One red run is overwritten by the next green one: a loss stays a loss (CPD-0078, 2026-12-30)."""
    source, target = places
    state_backup.run(source, target)
    register = source / "admission/empty"
    folder = source / "layers/nlp_annotation/00/aa/payload"
    register.unlink()
    folder.unlink()
    assert state_backup.run(source, target)["lost"] == 2
    again = state_backup.run(source, target)
    assert again["lost"] == 2 and again["newly_lost"] == 0                          # the next run does not forget
    write(source, "layers/nlp_annotation/00/aa/payload", b"x" * 500)
    assert state_backup.run(source, target)["lost"] == 1                            # back again
    with pytest.raises(state_backup.StateBackupError):
        state_backup.acknowledge(target, ["admission/empty"], " ")
    with pytest.raises(state_backup.StateBackupError):
        state_backup.acknowledge(target, ["no/such/file"], "reason")
    assert state_backup.acknowledge(target, ["admission/empty"], "removed on purpose") == {"acknowledged": 1, "open": 0}
    assert state_backup.run(source, target)["lost"] == 0
    assert state_backup.read_losses(target)["acknowledged"][0]["reason"] == "removed on purpose"


def test_a_whole_folder_that_vanished_is_named_and_the_run_before_still_restores_it(places, tmp_path):
    source, target = places
    first = state_backup.run(source, target)
    for path in (source / "layers").rglob("payload"):
        path.unlink()
    out = state_backup.run(source, target)
    assert out["lost"] == 2 and all(x.startswith("layers/") for x in out["first_lost"])
    then = tmp_path / "then"
    assert state_backup.restore(target, then, manifest=first["run"])["failures"] == 0
    assert (then / "layers/nlp_annotation/00/bb/payload").read_bytes() == b"x" * 500


def test_a_run_cut_off_between_the_loss_record_and_the_manifest_finds_the_loss_again(places, monkeypatch):
    source, target = places
    state_backup.run(source, target)
    (source / "admission/empty").unlink()
    stored = state_backup._write

    def stop_at_the_manifest(path, data):
        if path.name.endswith(".json.zst"):
            raise KeyboardInterrupt
        stored(path, data)

    monkeypatch.setattr(state_backup, "_write", stop_at_the_manifest)
    with pytest.raises(KeyboardInterrupt):
        state_backup.run(source, target)
    monkeypatch.setattr(state_backup, "_write", stored)
    assert state_backup.run(source, target)["lost"] == 1 and len(state_backup.read_losses(target)["open"]) == 1


@pytest.mark.parametrize("damaged", ["first", "second"])
def test_the_mirror_never_overwrites_a_file_of_the_second_copy(places, tmp_path, damaged):
    source, target = places
    state_backup.run(source, target)
    second = tmp_path / "share"
    assert state_backup.mirror(target, second)["complete"]
    segment = sorted((target / "segments").glob("*.zst"))[0]
    other = second / segment.relative_to(target)
    victim, intact = (segment, other) if damaged == "first" else (other, segment)
    whole = intact.read_bytes()
    victim.write_bytes(whole[: len(whole) // 2])
    out = state_backup.mirror(target, second)
    assert out["copied"] == 0 and not out["complete"] and segment.name in out["conflicts"][0]
    assert intact.read_bytes() == whole and victim.stat().st_size == len(whole) // 2       # neither side was touched

