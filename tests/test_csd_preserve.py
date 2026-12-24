"""The local-first PRESERVATION step of the CSD protection copies (src/coprepan/csd/preserve.py).

Needs the CANDIDATE pins pyarrow/duckdb (skipped without them). Everything is written below ``tmp_path``: the "BACKUP root" and the
"PRESERVATION root" are two directories there, the share's windows and CO.RA.PAN's state are fixed clocks and files.
"""

import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("duckdb")

from test_csd_store import SPEC, _csd_press_cli, build, doc  # noqa: E402

from coprepan import resource_policy as RP  # noqa: E402
from coprepan.csd import backup, copying, lock_recovery, preserve, release as R, spec as S, verify, views  # noqa: E402
from coprepan.csd.intake import Intake  # noqa: E402
from coprepan.csd.store import Store, StoreError  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
THURSDAY_MORNING = datetime(2026, 12, 17, 8, 0, tzinfo=timezone.utc)      # 09:00 Europe/Berlin: inside the share protection window
THURSDAY_NOON = datetime(2026, 12, 17, 11, 0, tzinfo=timezone.utc)        # 12:00 Europe/Berlin: after it
SATURDAY_NOON = datetime(2026, 12, 19, 11, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _no_workstation_signal(monkeypatch):
    monkeypatch.delenv("COPREPAN_SIBLING_PRESERVATION_STATE", raising=False)
    monkeypatch.setattr(preserve, "POLL_SECONDS", 0.0)


@pytest.fixture()
def world(tmp_path):
    """A working store, a BACKUP root with verified copies of three days, an (empty) PRESERVATION root."""
    store, *_ = build(tmp_path / "work", [doc(1), doc(2)])
    backup_root = tmp_path / "d_backup" / "csd"
    backup_root.parent.mkdir()
    for day in ("2026-12-14", "2026-12-15", "2026-12-16"):
        assert backup.run_backup(store.root, backup_root, keep=7, today=day)["outcome"] == "COPIED"
    share = tmp_path / "share"
    share.mkdir()
    return {"store": store, "backup": backup_root, "to": share / "csd", "tmp": tmp_path}


def run(w, **kwargs):
    kwargs.setdefault("require_other_volume", False)           # tmp_path is one volume
    return preserve.run_preserve(w["backup"], w["to"], **kwargs)


def counting_copy(monkeypatch):
    calls = []
    real = copying.copy_store

    def spy(source, destination, **kw):
        calls.append((Path(source), Path(destination)))
        return real(source, destination, **kw)

    monkeypatch.setattr(copying, "copy_store", spy)
    return calls


def share_log(w):
    return [json.loads(x) for x in (w["to"] / "preserve_log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


def local_log(w):
    return [json.loads(x) for x in (w["backup"] / "preserve_log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


def test_only_the_newest_verified_backup_is_transferred_from_the_backup_copy_never_the_working_store(world, monkeypatch):
    calls = counting_copy(monkeypatch)
    src = Store(world["backup"] / "2026-12-16" / "store")
    os.replace(world["store"].root, world["tmp"] / "work-moved-away")    # the working store is gone: nothing may read it
    out = run(world)
    assert out["outcome"] == "PRESERVED" and preserve.EXIT_CODES[out["outcome"]] == 0 and out["date"] == "2026-12-16"
    assert len(calls) == 1 and calls[0][0] == world["backup"] / "2026-12-16" / "store"      # the BACKUP copy is the source, once
    assert sorted(p.name for p in world["to"].iterdir()) == ["2026-12-16", "preserve_log.jsonl"]    # no older date, no staging, no lock
    dated = world["to"] / "2026-12-16"
    rec = json.loads((dated / preserve.RECORD).read_text(encoding="utf-8"))
    assert rec["ok"] is True and rec["date"] == "2026-12-16" and rec["created_by"] == preserve.CREATED_BY
    assert rec["source_backup_copy_id"] == src.copy_id                   # the source copy's identity is recorded ...
    assert rec["copy_id"] != src.copy_id and rec["copy_id"] == Store(dated / "store").copy_id   # ... and is not the new copy's own
    assert rec["verified"]["s1"]["ok"] and rec["local_first"] is True
    assert sorted(p.name for p in dated.iterdir()) == sorted([preserve.LEDGER, preserve.OWNER, preserve.RECORD, "store"])
    assert rec["policy"] == preserve.POLICY and rec["file_fixity"]["result"] == "PASS" and rec["required_states"]["result"] == "PASS"
    assert rec["verification_complete"] is True and rec["other_states"] == {"total": 0, "verified": 0, "not_verified": []}
    assert verify.verify_state(Store(dated / "store"), "s1")["ok"]       # copy-bound evidence of its own
    con = views.connect(dated / "store", "s1", allow_working_state=True)
    assert con.execute("SELECT copy, copy_binding FROM csd_access").fetchone() == (rec["copy_id"], "BOUND")
    state = json.loads((world["backup"] / preserve.STATE).read_text(encoding="utf-8"))
    assert state["pending"] is None and state["last_preserved"]["preserved_copy_id"] == rec["copy_id"]
    assert [e["outcome"] for e in local_log(world)] == ["PRESERVED"] and [e["outcome"] for e in share_log(world)] == ["PRESERVED"]
    assert verify.check_seal(src, "s1") == []                            # the BACKUP copy stays as verified as it was


def test_an_already_preserved_date_is_not_copied_again(world, monkeypatch):
    assert run(world)["outcome"] == "PRESERVED"
    calls = counting_copy(monkeypatch)
    before = sorted(p.name for p in world["to"].rglob("*") if p.name != "preserve_log.jsonl")
    out = run(world)
    assert out["outcome"] == "ALREADY_PRESERVED" and out["source_copy_matches"] is True and calls == []
    assert sorted(p.name for p in world["to"].rglob("*") if p.name != "preserve_log.jsonl") == before
    # inside a hold the local record answers without any contact with the share
    gone = world["tmp"] / "no-share" / "csd"
    held = preserve.run_preserve(world["backup"], gone, hold=lambda: ("DEFERRED_RESOURCE_PRIORITY", "window"), require_other_volume=False)
    assert held["outcome"] == "ALREADY_PRESERVED" and "share was not contacted" in held["basis"] and not gone.exists()


def test_an_own_staging_leftover_is_removed_a_foreign_one_never_touched_and_a_verified_one_is_promoted(world, monkeypatch):
    to = world["to"]
    to.mkdir()
    own = to / ".staging-2026-12-15-deadbeef"
    (own / "store").mkdir(parents=True)
    (own / "store" / "partial.parquet").write_bytes(b"half")
    (own / preserve.OWNER).write_text(json.dumps({"created_by": preserve.CREATED_BY, "date": "2026-12-15", "pid": 1, "host": "x",
                                                  "started_utc": "2026-12-15T22:00:00Z"}), encoding="utf-8")
    foreign = to / ".staging-2026-12-16-cafe"
    foreign.mkdir()
    (foreign / "note.txt").write_text("someone else's", encoding="utf-8")
    calls = counting_copy(monkeypatch)
    out = run(world)
    assert out["outcome"] == "PRESERVED" and len(calls) == 1
    assert not own.exists() and (foreign / "note.txt").read_text(encoding="utf-8") == "someone else's"
    assert out["staging"]["foreign"] == [foreign.name] and [r["dir"] for r in out["staging"]["removed"]] == [own.name]
    receipts = [e for e in share_log(world) if e.get("event") == "remove"]
    assert receipts and receipts[0]["dir"] == own.name and receipts[0]["outcome"] == "REMOVED"
    # a staging directory that already holds the verified record of this date is promoted by one rename: no second transfer
    second = world["tmp"] / "share2" / "csd"
    second.parent.mkdir()
    shutil.move(str(to / "2026-12-16"), str(second.parent / "moved"))
    second.mkdir()
    shutil.move(str(second.parent / "moved"), str(second / ".staging-2026-12-16-0a0a0a0a"))
    marker = json.loads((second / ".staging-2026-12-16-0a0a0a0a" / preserve.OWNER).read_text(encoding="utf-8"))
    assert marker["state"] == "VERIFIED"
    calls.clear()
    out2 = preserve.run_preserve(world["backup"], second, require_other_volume=False)
    assert out2["outcome"] == "PRESERVED" and calls == [] and out2["resumed_from"] == ".staging-2026-12-16-0a0a0a0a"
    assert preserve.read_record(second / "2026-12-16") and not list(second.glob(".staging-*"))


def test_a_final_directory_without_a_record_is_reported_and_never_overwritten(world, monkeypatch):
    dated = world["to"] / "2026-12-16"
    (dated / "store").mkdir(parents=True)
    (dated / "store" / "partial.bin").write_bytes(b"x")
    calls = counting_copy(monkeypatch)
    out = run(world)
    assert out["outcome"] == "BLOCKED_UNRECORDED_PRESENT" and preserve.EXIT_CODES[out["outcome"]] == 3 and calls == []
    assert (dated / "store" / "partial.bin").read_bytes() == b"x" and not (dated / preserve.RECORD).exists()
    state = json.loads((world["backup"] / preserve.STATE).read_text(encoding="utf-8"))
    assert state["pending"]["state"] == "PENDING_PRESERVATION" and state["pending"]["last_outcome"] == "BLOCKED_UNRECORDED_PRESENT"


def test_a_failed_verification_keeps_the_copy_for_a_person_and_is_no_retry_licence(world, monkeypatch):
    real = verify.verify_state
    monkeypatch.setattr(verify, "verify_state", lambda *a, **k: {"ok": False, "outcome": "INJECTED_FAILURE"})
    out = run(world)
    assert out["outcome"] == "VERIFY_FAILED" and preserve.EXIT_CODES[out["outcome"]] == 1
    assert not (world["to"] / "2026-12-16").exists() and len(list(world["to"].glob(".failed-2026-12-16-*"))) == 1
    monkeypatch.setattr(verify, "verify_state", real)
    calls = counting_copy(monkeypatch)
    again = run(world)
    assert again["outcome"] == "BLOCKED_FAILED_PRESENT" and preserve.EXIT_CODES[again["outcome"]] == 3 and calls == []
    pending = preserve.status(world["backup"])["pending"]
    assert [p["date"] for p in pending] == ["2026-12-16", "2026-12-15", "2026-12-14"]          # still D: only


def test_an_interrupted_copy_is_cleaned_on_the_next_attempt_and_the_share_gate_is_told(world, monkeypatch):
    seen = []
    real = shutil.copyfile
    count = {"n": 0}

    def flaky(src, dst, **kw):
        count["n"] += 1
        if count["n"] == 3:
            raise OSError("the share went away")
        return real(src, dst, **kw)

    monkeypatch.setattr(shutil, "copyfile", flaky)
    out = run(world, on_share_failure=seen.append)
    assert out["outcome"] == "COPY_FAILED" and seen and "the share went away" in seen[0]
    left = list(world["to"].glob(".staging-2026-12-16-*"))
    assert len(left) == 1 and not (world["to"] / "2026-12-16").exists()
    monkeypatch.setattr(shutil, "copyfile", real)
    out2 = run(world)                                        # carried on, not thrown away: what was copied stays
    assert out2["outcome"] == "PRESERVED" and not list(world["to"].glob(".staging-*"))
    assert out2["staging"]["removed"] == [] and out2["transfer"]["resumed_from"] == left[0].name
    assert 0 < out2["transfer"]["files"] < out2["transfer"]["files_total"]


def test_the_hold_refuses_before_the_share_is_touched_and_stops_a_transfer_between_files(world, monkeypatch):
    policy = RP.load_policy(RP.default_policy_path(REPO))
    inside = preserve.share_hold(policy, None, {}, THURSDAY_MORNING)
    assert inside and inside[0] == RP.DEFERRED_RESOURCE_PRIORITY and "share protection window" in inside[1]
    assert preserve.share_hold(policy, None, {}, THURSDAY_NOON) is None
    weekend = preserve.share_hold(policy, None, {}, SATURDAY_NOON)
    assert weekend and weekend[0] == RP.SCHEDULED_PAUSE                                           # the calendar of CPD-0035
    assert preserve.share_hold(policy, None, {}, SATURDAY_NOON, ignore_windows=True) is None       # the operator's explicit order
    night = preserve.share_hold(policy, None, {}, datetime(2026, 12, 17, 0, 30, tzinfo=timezone.utc))      # 01:30 Berlin
    assert night and "quiet window" in night[1]
    assert preserve.share_hold(policy, None, {}, THURSDAY_MORNING, windows=()) is None             # the protection windows are replaceable
    # refused: nothing of the share is touched, the verified BACKUP copy is a pending protection job
    calls = counting_copy(monkeypatch)
    out = run(world, hold=lambda: preserve.share_hold(policy, None, {}, THURSDAY_MORNING))
    assert out["outcome"] == RP.DEFERRED_RESOURCE_PRIORITY and preserve.EXIT_CODES[out["outcome"]] == 3 and calls == []
    assert not world["to"].exists()
    run(world, hold=lambda: preserve.share_hold(policy, None, {}, THURSDAY_MORNING))
    job = json.loads((world["backup"] / preserve.STATE).read_text(encoding="utf-8"))["pending"]
    assert job["state"] == "PENDING_PRESERVATION" and job["attempts"] == 2 and job["date"] == "2026-12-16" and "D: only" in job["protection"]
    # a window that opens during the transfer stops it between files; what was copied is kept and carried on
    polls = {"n": 0}

    def opens_later():
        polls["n"] += 1
        return None if polls["n"] <= 2 else (RP.DEFERRED_RESOURCE_PRIORITY, "the window opened")

    stopped = run(world, hold=opens_later)
    assert stopped["outcome"] == "STOPPED_HELD" and "the window opened" in stopped["reason"]
    left = [p.name for p in world["to"].iterdir() if p.name != "preserve_log.jsonl"]
    assert len(left) == 1 and left[0].startswith(".staging-2026-12-16-") and stopped["resumable"] is True
    # the time budget ends it the same way, and the next free run finishes the same staging
    budget = run(world, max_minutes=-1.0)                    # spent before the first file, whatever the clock resolution
    assert budget["outcome"] == "STOPPED_TIME_BUDGET" and [p.name for p in world["to"].glob(".staging-*")] == left
    done = run(world)
    assert done["outcome"] == "PRESERVED" and done["transfer"]["resumed_from"] == left[0] and not list(world["to"].glob(".staging-*"))


def test_the_sibling_state_of_the_share_holds_the_transfer(tmp_path):
    policy = RP.load_policy(RP.default_policy_path(REPO))
    sibling = tmp_path / "state.json"
    env = {"COPREPAN_SIBLING_PRESERVATION_STATE": str(sibling)}
    fresh = THURSDAY_NOON.isoformat().replace("+00:00", "Z")
    sibling.write_text(json.dumps({"schema": RP.SIBLING_SCHEMA, "last_probe_utc": fresh, "reachable": False, "mode": "DEGRADED_X",
                                   "last_error_class": "Timeout"}), encoding="utf-8")
    degraded = preserve.share_hold(policy, None, env, THURSDAY_NOON)
    assert degraded and degraded[0] == RP.DEFERRED_SHARE_UNAVAILABLE
    sibling.write_text(json.dumps({"schema": RP.SIBLING_SCHEMA, "last_probe_utc": fresh, "reachable": True, "mode": "NORMAL",
                                   "share_slow": True, "last_probe_s": 9.0, "decision": "CONTINUE"}), encoding="utf-8")
    slow = preserve.share_hold(policy, None, env, THURSDAY_NOON)
    assert slow and slow[0] == RP.DEFERRED_RESOURCE_PRIORITY
    sibling.write_text(json.dumps({"schema": RP.SIBLING_SCHEMA, "last_probe_utc": fresh, "reachable": True, "mode": "NORMAL",
                                   "share_slow": False}), encoding="utf-8")
    assert preserve.share_hold(policy, None, env, THURSDAY_NOON) is None
    pause = tmp_path / "ws" / "state"
    pause.mkdir(parents=True)
    (pause / RP.PAUSE_FILE).write_text("operator", encoding="utf-8")
    assert "PAUSE_IO" in preserve.share_hold(policy, tmp_path / "ws", env, THURSDAY_NOON)[1]
    assert [w.days for w in preserve.default_protection_windows()] == [("mon", "tue", "wed", "thu", "fri")]
    assert preserve.parse_window("sat-mon@01:00-02:00").days == ("sat", "sun", "mon")
    with pytest.raises(ValueError):
        preserve.parse_window("funday@08:00-09:00")


def test_the_transfer_is_paced_to_the_byte_rate(world):
    slept = []
    out = run(world, max_bytes_per_second=1, sleep=slept.append)
    assert out["outcome"] == "PRESERVED" and sum(slept) > 0 and out["transfer"]["paced_seconds"] > 0
    assert out["transfer"]["bytes"] == out["copy"]["bytes_copied"] > 0


def test_retention_keeps_the_newest_verified_preserved_copies_and_nothing_else_is_touched(tmp_path):
    store, *_ = build(tmp_path / "work", [doc(1)])
    backup_root, to = tmp_path / "d" / "csd", tmp_path / "share" / "csd"
    backup_root.parent.mkdir()
    to.parent.mkdir()
    to.mkdir()
    (to / "notes").mkdir()
    (to / "notes" / "keep.txt").write_text("a person's file", encoding="utf-8")
    (to / "2026-11-30").mkdir()                                              # an unrecorded dated directory
    (to / "2026-11-30" / "x.bin").write_bytes(b"x")
    outs = []
    for day in ("2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"):
        assert backup.run_backup(store.root, backup_root, keep=7, today=day)["outcome"] == "COPIED"
        outs.append(preserve.run_preserve(backup_root, to, keep=2, require_other_volume=False, refresh_days=0))
    assert [o["outcome"] for o in outs] == ["PRESERVED"] * 4
    last = outs[-1]["retention"]
    assert last["verified"][:2] == ["2026-12-04", "2026-12-03"] and sorted(p.name for p in to.iterdir() if p.is_dir()) == \
        ["2026-11-30", "2026-12-03", "2026-12-04", "notes"]
    assert (to / "notes" / "keep.txt").exists() and (to / "2026-11-30" / "x.bin").exists() and last["unverified"] == ["2026-11-30"]
    receipts = [e for e in (json.loads(x) for x in (to / "preserve_log.jsonl").read_text(encoding="utf-8").splitlines()) if e.get("event") == "remove"]
    assert [r["dir"] for r in receipts] == ["2026-12-01", "2026-12-02"] and all(r["outcome"] == "REMOVED" and r["bytes"] > 0 for r in receipts)
    # more than the copy, its record and the owner marker: kept back
    (to / "2026-12-03" / "operator-note.txt").write_text("hands off", encoding="utf-8")
    assert backup.run_backup(store.root, backup_root, keep=7, today="2026-12-05")["outcome"] == "COPIED"
    after = preserve.run_preserve(backup_root, to, keep=1, require_other_volume=False, refresh_days=0)["retention"]
    assert [r["dir"] for r in after["removed"]] == ["2026-12-04"] and [k["dir"] for k in after["kept_back"]] == ["2026-12-03"]
    assert (to / "2026-12-05" / preserve.RECORD).exists()
    with pytest.raises(ValueError):
        preserve.run_preserve(backup_root, to, keep=0, require_other_volume=False)


def test_a_backup_copy_that_no_longer_matches_its_record_is_not_transferred(world, monkeypatch):
    calls = counting_copy(monkeypatch)
    objects = sorted((world["backup"] / "2026-12-16" / "store" / "objects").rglob("*.parquet"))
    with open(objects[0], "ab") as handle:
        handle.write(b"tamper")                                              # the verified copy changed since its seal
    out = run(world)
    assert out["outcome"] == "SOURCE_NOT_INTACT" and preserve.EXIT_CODES[out["outcome"]] == 1 and calls == [] and not world["to"].exists()
    assert any("changed or missing" in p or "bytes" in p for p in out["problems"])
    assert backup.run_backup(world["store"].root, world["backup"], keep=7, today="2026-12-16")["outcome"] == "ALREADY_VERIFIED"
    # a record that names another copy
    (world["backup"] / "2026-12-17").mkdir()
    rec = json.loads((world["backup"] / "2026-12-16" / backup.RECORD).read_text(encoding="utf-8"))
    rec.update(date="2026-12-17", copy_id="copy-someone-else")
    (world["backup"] / "2026-12-17" / backup.RECORD).write_text(json.dumps(rec), encoding="utf-8")
    shutil.copytree(world["backup"] / "2026-12-15" / "store", world["backup"] / "2026-12-17" / "store")
    again = run(world)
    assert again["date"] == "2026-12-17" and again["outcome"] == "SOURCE_NOT_INTACT" and any("names copy" in p for p in again["problems"])


def test_nothing_to_preserve_without_a_verified_backup(tmp_path):
    root = tmp_path / "d" / "csd"
    root.mkdir(parents=True)
    (root / "2026-12-16").mkdir()                                            # a dated directory without a record is no source
    out = preserve.run_preserve(root, tmp_path / "share" / "csd", require_other_volume=False)
    assert out["outcome"] == "NO_VERIFIED_BACKUP" and preserve.EXIT_CODES[out["outcome"]] == 3 and not (tmp_path / "share").exists()


def test_one_run_at_a_time_and_a_dead_runs_lock_is_taken_over(world):
    to = world["to"]
    to.mkdir()
    (to / preserve.LOCK).write_text(json.dumps({"created_by": preserve.CREATED_BY, **lock_recovery.own_lock_fields()}), encoding="utf-8")
    busy = run(world)
    assert busy["outcome"] == "BLOCKED_ACTIVE" and preserve.EXIT_CODES[busy["outcome"]] == 3 and (to / preserve.LOCK).exists()
    (to / preserve.LOCK).write_text(json.dumps({"created_by": preserve.CREATED_BY, "pid": 2147480000, "host": lock_recovery.this_host(),
                                                "process_started": 1}), encoding="utf-8")
    assert run(world)["outcome"] == "PRESERVED" and not (to / preserve.LOCK).exists()


def test_the_same_volume_is_no_second_copy(world):
    out = preserve.run_preserve(world["backup"], world["to"])                 # require_other_volume defaults to True
    assert out["outcome"] == "REFUSED" and not list(world["to"].glob("2026-*"))
    inside = world["backup"] / "preserved"
    with pytest.raises(StoreError):
        preserve.run_preserve(world["backup"], inside, require_other_volume=False)


def test_status_shows_the_pending_job_the_backlog_and_full_protection(world):
    for day in ("2026-12-14", "2026-12-15", "2026-12-16"):                   # fixed verification times of the BACKUP copies
        path = world["backup"] / day / backup.RECORD
        rec = json.loads(path.read_text(encoding="utf-8"))
        rec["at"] = f"{day}T21:30:00.000000Z"
        path.write_text(json.dumps(rec), encoding="utf-8")
    base = datetime(2026, 12, 16, 21, 30, tzinfo=timezone.utc)
    soon = preserve.status(world["backup"], now=base.replace(hour=23))
    assert soon["protection"] == "PENDING_PRESERVATION" and soon["newest_preserved_copy"] is None and soon["fully_protected_date"] is None
    assert soon["newest_verified_backup"]["date"] == "2026-12-16" and soon["pending"][0]["protection"] == "D: only"
    assert "backlog_warning" not in soon and "PENDING PRESERVATION (D: only)" in soon["summary"]
    late = preserve.status(world["backup"], now=datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc))        # the oldest pending is 4.6 days old
    assert late["protection"] == "BACKLOG_EXCEEDED" and preserve.STATUS_EXIT[late["protection"]] == 1
    assert late["backlog"]["oldest_pending_date"] == "2026-12-14" and late["backlog"]["limit_hours"] == 72 and "BACKLOG" in late["backlog_warning"]
    assert preserve.status(world["backup"], now=datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc), backlog_hours=200)["protection"] \
        == "PENDING_PRESERVATION"
    assert run(world)["outcome"] == "PRESERVED"
    done = preserve.status(world["backup"], now=base.replace(hour=23))
    assert done["protection"] == "FULL" and done["fully_protected_date"] == "2026-12-16" and done["pending"] == []
    assert done["newest_preserved_copy"]["date"] == "2026-12-16" and done["share_checked"] is False
    checked = preserve.status(world["backup"], world["to"], now=base.replace(hour=23), check_share=True)
    assert checked["share_checked"] is True and checked["fully_protected_date"] == "2026-12-16"
    shutil.rmtree(world["to"] / "2026-12-16")                                 # the share lost it: only the share check sees that
    drift = preserve.status(world["backup"], world["to"], now=base.replace(hour=23), check_share=True)
    assert drift["protection"] == "PENDING_PRESERVATION" and drift["fully_protected_date"] is None


def test_the_cli_runs_preserve_and_status_with_the_documented_exit_codes(world, capsys, monkeypatch):
    cli = _csd_press_cli()
    checkout = world["tmp"] / "workstation"                                   # no .env here: nothing is configured from it
    checkout.mkdir()
    base = ["--backup-root", str(world["backup"])]
    common = ["preserve", *base, "--to-root", str(world["to"]), "--workstation-checkout", str(checkout), "--allow-same-volume"]
    assert cli.main(common + ["--now", "2026-12-17T08:00:00+00:00"]) == 3                      # 09:00 Berlin: the protection window
    held = json.loads(capsys.readouterr().out)
    assert held["outcome"] == RP.DEFERRED_RESOURCE_PRIORITY and not world["to"].exists()
    assert cli.main(["preserve-status", *base, "--now", "2026-12-17T08:00:00+00:00"]) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["protection"] == "PENDING_PRESERVATION" and status["last_attempt"]["last_outcome"] == RP.DEFERRED_RESOURCE_PRIORITY
    assert cli.main(common + ["--now", "2026-12-17T11:00:00+00:00"]) == 0                      # 12:00 Berlin
    done = json.loads(capsys.readouterr().out)
    assert done["outcome"] == "PRESERVED" and done["budget"]["max_bytes_per_second"] == 2097152 and done["budget"]["max_minutes"] == 90
    assert cli.main(common + ["--now", "2026-12-17T11:00:00+00:00"]) == 0
    assert json.loads(capsys.readouterr().out)["outcome"] == "ALREADY_PRESERVED"
    assert cli.main(["preserve-status", *base, "--now", "2026-12-17T11:00:00+00:00"]) == 0
    assert json.loads(capsys.readouterr().out)["protection"] == "FULL"
    # FULL: no backlog. 2026-12-22 (audit OPS-1): but the newest verified BACKUP copy is older than 36 h at that time, which is an
    # attention item with exit 3 -- "FULL" and "ALREADY_PRESERVED" no longer hide a daily backup that stopped finishing
    assert cli.main(["preserve-status", *base, "--now", "2099-12-25T11:00:00+00:00", "--backlog-hours", "1"]) == 3   # far ahead: the copies carry the real time
    late = json.loads(capsys.readouterr().out)
    assert late["protection"] == "FULL" and "backlog" not in late and late["backup_stale"] is True and late["attention"][0].startswith("STALE_BACKUP")
    # the roots must keep their roles: PRESERVATION copies go under COPREPAN_PRESERVATION_ROOT, never into the backup role's root
    monkeypatch.setenv("COPREPAN_PRESERVATION_ROOT", str(world["tmp"] / "other-share"))
    assert cli.main(common) == 3
    assert json.loads(capsys.readouterr().out)["outcome"] == "REFUSED"
    monkeypatch.setenv("COPREPAN_PRESERVATION_ROOT", str(world["to"].parent))
    monkeypatch.setenv("COPREPAN_BACKUP_ROOT", str(world["to"]))
    assert cli.main(common) == 3 and "takes no CSD copies" in json.loads(capsys.readouterr().out)["blocker"]


def test_binding_a_copy_survives_a_path_that_cannot_be_resolved(tmp_path, monkeypatch):
    """A DFS share path can resolve to a backend the workstation has no logon for (WinError 1326): the copy binding falls back to the
    path as given instead of failing the verification of a PRESERVATION copy."""
    store, *_ = build(tmp_path / "s", [doc(1)])
    real = Path.resolve

    def refusing(self, *a, **k):
        if self.name == "COPY_ID":
            raise OSError(1326, "logon failure")
        return real(self, *a, **k)

    monkeypatch.setattr(Path, "resolve", refusing)
    identity = store._copy_identity()
    assert identity["path"] == os.path.abspath(store.root / "COPY_ID") and identity["ino"]
    assert store.copy_binding_problem() is None


# --- the verification of the PRESERVATION copy over a share: bounded, resumable, one look per object (2026-12-17) -----------


def two_states(root: Path, n: int = 3) -> Store:
    """A store with two frozen states: s1 (n documents), s2 = s1 plus one late document in an older month (new objects)."""
    store, *_ = build(root, [doc(i) for i in range(1, n + 1)] + [doc(n + 1, country="mx", month="2026-11")])
    spec = S.load(SPEC)
    documents, cluster_of, binding, groups = R.binding_of(store, "s1")
    intake = Intake(store, spec, intake_id="in-s2", staging=True)
    intake.add_document(*doc(n + 2, month="2026-10"))
    intake.close()
    R.freeze(store, spec, state_id="s2", kind="working_state", documents=documents + intake.order,
             cluster_of={**cluster_of, **intake.cluster_of}, binding={**binding, **intake.binding}, previous="s1")
    return Store(root)


def evidence(store: Store) -> list[dict]:
    return [json.loads(x) for x in store.evidence_path.read_text(encoding="utf-8").splitlines()] if store.evidence_path.exists() else []


def fresh_copy(store: Store, dst: Path) -> Store:
    copying.copy_store(store.root, dst, verify_copy=False)
    return Store(dst)


def test_verification_looks_at_each_object_once_per_pass_never_once_per_part(tmp_path, monkeypatch):
    """The cause of the 2026-12-17 failure on the share: the referential pass looked at the object of every PART (``available``:
    one stat each, ~70 ms over the share; ~387,000 parts in base-1), and so did the relation check (R4.4) for every relation part.
    Now one look per object and pass, however many parts."""
    store, *_ = build(tmp_path / "s", [doc(1)] + [doc(i, target=doc(1)[0]) for i in range(2, 41)])
    objects = {str(store.object_path(s)) for s in store.segments()}
    parts = sum(len(store.catalogue_parts(s)) for s in store.segments())
    looks = []
    real_is_file, real_stat = Path.is_file, os.stat

    def is_file(self):
        if str(self) in objects:
            looks.append(str(self))
        return real_is_file(self)

    def stat(path, *a, **k):
        if str(path) in objects:
            looks.append(str(path))
        return real_stat(path, *a, **k)

    monkeypatch.setattr(Path, "is_file", is_file)
    monkeypatch.setattr(os, "stat", stat)
    out = verify.verify_state(Store(store.root), "s1", full=True)
    assert out["ok"] and out["referential"]["parts"] == parts > 10 * len(objects) and out["relations"]["rows_read"] >= 39
    # availability in the referential pass and in the relation check (is_file = a stat each), and the fixity stat
    assert len(looks) <= 6 * len(objects), (len(looks), len(objects), parts)


def test_a_stopped_verification_keeps_its_evidence_gives_no_verdict_and_the_next_run_continues(tmp_path):
    store = two_states(tmp_path / "s")
    assert verify.verify_state(store, "s1", full=True)["ok"]
    seal = verify._seal_path(store, "s1")
    sealed = seal.read_bytes()
    copy = fresh_copy(store, tmp_path / "copy")
    asked = {"n": 0}

    def stop_after_two():
        asked["n"] += 1
        return "budget spent (test)" if asked["n"] > 2 else None

    out = verify.verify_state(copy, "s1", full=False, stop=stop_after_two)
    assert out["outcome"] == verify.INCOMPLETE and out["ok"] is False and out["stopped"] == "budget spent (test)"
    assert out["fixity"]["incomplete"] and out["fixity"]["ok"] is False and out["fixity"]["objects_done"] == 2
    assert out["content"]["ok"] is False and out["fixity"]["objects"] > 2 and "seal" not in out
    assert not verify._seal_path(copy, "s1").exists() and verify.check_seal(copy, "s1")        # no verdict: no seal
    rows = evidence(copy)
    assert sum(r["statement"] == "fixity" for r in rows) == 2 and all(r["copy"] == copy.copy_id for r in rows if "copy" in r)
    assert [r.get("stopped") for r in rows if r["statement"] == "run"] == ["budget spent (test)"]
    again = verify.verify_state(Store(copy.root), "s1", full=False)
    assert again["ok"] and again["fixity"]["reused"] + again["fixity"]["rotated"] >= 1      # the evidence done is not redone
    assert again["fixity"]["checked"] + again["fixity"]["reused"] == again["fixity"]["objects"]
    assert again["content"]["coverage"] == 1.0 and verify.check_seal(Store(copy.root), "s1") == []
    # a stop never withdraws an earlier seal: it is no negative evidence (the source store's seal stays as it was)
    out = verify.verify_state(store, "s1", full=True, stop=lambda: "stopped at once")
    assert out["outcome"] == verify.INCOMPLETE and seal.read_bytes() == sealed


def test_the_incremental_verification_of_a_fresh_copy_hashes_every_object_and_refuses_a_corrupted_byte(tmp_path):
    """On a copy without evidence (copy state is never copied) ``full=False`` hashes every object of the first state and checks
    every part's content; a later state reuses only THIS copy's evidence. One changed byte fails it."""
    store = two_states(tmp_path / "s")
    copy = fresh_copy(store, tmp_path / "copy")
    s1 = verify.verify_state(copy, "s1", full=False)
    assert s1["ok"] and s1["fixity"]["checked"] == s1["fixity"]["objects"] and s1["fixity"]["reused"] == 0
    assert s1["content"]["checked"] == s1["content"]["parts"] and s1["content"]["reused"] == 0
    s2 = verify.verify_state(copy, "s2", full=False)
    assert s2["ok"] and s2["fixity"]["checked"] >= 1 and s2["fixity"]["checked"] + s2["fixity"]["reused"] == s2["fixity"]["objects"]
    assert s2["content"]["checked"] >= 1 and s2["content"]["coverage"] == 1.0
    bad = fresh_copy(store, tmp_path / "bad")
    s1_objects = sorted(json.loads(verify._seal_path(copy, "s1").read_text(encoding="utf-8"))["objects"])
    victim = bad.object_path(s1_objects[0])                                    # an object s1 binds
    os.chmod(victim, 0o644)
    data = bytearray(victim.read_bytes())
    data[len(data) // 2] ^= 0x01                                              # one bit, same size
    victim.write_bytes(bytes(data))
    out = verify.verify_state(bad, "s1", full=False)
    assert not out["ok"] and out["outcome"] == "FAIL" and out["fixity"]["failed"] == 1
    assert any(victim.stem in p for p in out["fixity"]["problems"]) and not verify._seal_path(bad, "s1").exists()


def two_state_world(tmp_path):
    store = two_states(tmp_path / "work")
    backup_root = tmp_path / "d_backup" / "csd"
    backup_root.parent.mkdir()
    assert backup.run_backup(store.root, backup_root, keep=7, today="2026-12-17")["outcome"] == "COPIED"
    (tmp_path / "share").mkdir()
    return {"store": store, "backup": backup_root, "to": tmp_path / "share" / "csd", "tmp": tmp_path}


def dead_lock(to: Path) -> None:
    (to / preserve.LOCK).write_text(json.dumps({"created_by": preserve.CREATED_BY, "pid": 2147480000, "host": lock_recovery.this_host(),
                                                "process_started": 1}), encoding="utf-8")


def test_a_stopped_verification_keeps_the_staging_and_the_next_run_finishes_it_without_a_second_transfer(tmp_path, monkeypatch):
    w = two_state_world(tmp_path)
    calls = counting_copy(monkeypatch)
    real_state = verify.verify_state
    monkeypatch.setattr(verify, "verify_state", lambda store, state, **kw: {"ok": False, "outcome": verify.INCOMPLETE,
                                                                             "stopped": "the hold applies"})
    out = run(w)
    monkeypatch.setattr(verify, "verify_state", real_state)
    assert out["outcome"] == "STOPPED_TIME_BUDGET" and preserve.EXIT_CODES[out["outcome"]] == 3 and out["resumable"] is True
    assert len(calls) == 1 and not (w["to"] / "2026-12-17").exists()
    stage = w["to"] / out["staging_left"]
    marker = json.loads((stage / preserve.OWNER).read_text(encoding="utf-8"))
    assert marker["state"] == "VERIFY_STOPPED" and marker["verify_attempts"] == 1 and "hold applies" in marker["stopped"]
    assert not (w["to"] / preserve.LOCK).exists()
    job = json.loads((w["backup"] / preserve.STATE).read_text(encoding="utf-8"))["pending"]
    assert job["state"] == "PENDING_PRESERVATION" and job["last_outcome"] == "STOPPED_TIME_BUDGET"
    done = run(w)
    assert done["outcome"] == "PRESERVED" and len(calls) == 1 and done["resumed_verification_of"] == stage.name   # no second copy
    rec = preserve.read_record(w["to"] / "2026-12-17")
    assert rec and rec["verification"]["attempts"] == 2 and rec["verification"]["resumed_from"] == stage.name
    assert rec["verification"]["compare"]["ok"] and rec["verification"]["compare"]["hashed_files"] > 0
    assert sorted(rec["verified"]) == ["s1", "s2"] and all(v["ok"] for v in rec["verified"].values())
    copy = Store(w["to"] / "2026-12-17" / "store")
    assert rec["copy_id"] == copy.copy_id != rec["source_backup_copy_id"] and copy.copy_binding_status() == "BOUND"
    assert all(verify.check_seal(copy, s) == [] for s in ("s1", "s2")) and not list(w["to"].glob(".staging-*"))


def test_the_copy_is_verified_in_one_run_releases_first_and_a_stopped_run_is_continued(tmp_path, monkeypatch):
    """2026-12-23: state by state, a copy with some hundred states never finished its first one over the share."""
    w = two_state_world(tmp_path)
    seen = []
    real = verify.verify_states

    def spy(store, states, **kw):
        seen.append((list(states), kw.get("resume")))
        return real(store, states, **kw)

    monkeypatch.setattr(verify, "verify_states", spy)
    state_dirs = []
    real_state = verify.verify_state

    def one_then_stop(store, state, **kw):
        state_dirs.append(state)
        if len(state_dirs) == 2 and len(seen) == 1:                # the first run stops at its second state
            return {"ok": False, "outcome": verify.INCOMPLETE, "stopped": "the verification's time budget is spent"}
        return real_state(store, state, **kw)

    monkeypatch.setattr(verify, "verify_state", one_then_stop)
    first = run(w)
    assert first["outcome"] == "STOPPED_TIME_BUDGET" and first["resumable"] is True
    done = run(w)
    assert done["outcome"] == "PRESERVED"
    copy_runs = [s for s in seen if s[1] is True]
    assert sorted(copy_runs[0][0]) == ["s1", "s2"] and len(copy_runs[1][0]) == 1, "the sealed state is not verified again"
    store = Store(w["to"] / "2026-12-17" / "store")
    assert all(verify.check_seal(store, s) == [] for s in ("s1", "s2"))


def test_evidence_on_a_copy_is_only_continued_on_request(tmp_path):
    store, *_ = build(tmp_path / "work", [doc(1), doc(2)])
    state = store.states()[0]
    assert verify.verify_states(store, [state], resume=True)["ok"]
    with pytest.raises(ValueError):
        verify.verify_states(store, [state])


def test_the_same_content_is_not_transferred_again_and_a_new_release_is(tmp_path, monkeypatch):
    w = two_state_world(tmp_path)
    assert run(w)["outcome"] == "PRESERVED"
    calls = counting_copy(monkeypatch)
    assert backup.run_backup(w["store"].root, w["backup"], keep=7, today="2026-12-18")["outcome"] == "COPIED"
    out = run(w)                                             # a newer backup date, the same releases and the same current corpus
    assert out["outcome"] == "ALREADY_PRESERVED" and calls == [c for c in calls if "d_backup" in str(c[1])]
    assert out["covered"]["date"] == "2026-12-18" and out["covered"]["preserved_date"] == "2026-12-17"
    assert sorted(p.name for p in w["to"].iterdir() if p.is_dir()) == ["2026-12-17"]
    status = preserve.status(w["backup"])
    assert status["protection"] == "FULL" and status["pending"] == [] and status["covered_without_a_new_copy"]["date"] == "2026-12-18"
    held = run(w, hold=lambda: ("DEFERRED_RESOURCE_PRIORITY", "window"))            # the local record answers, the share is not touched
    assert held["outcome"] == "ALREADY_PRESERVED" and "share was not contacted" in held["basis"]
    R.freeze_release(Store(w["store"].root), S.load(SPEC), from_state="s2", release_id="r1",
                     decision={"id": "D-1", "by": "test", "at": "2026-12-18T10:00:00+01:00"}, without_layers=["meta"])
    assert backup.run_backup(w["store"].root, w["backup"], keep=7, today="2026-12-19")["outcome"] == "COPIED"
    new = run(w)
    assert new["outcome"] == "PRESERVED" and new["preserved"]["releases"] == ["r1"]


def test_an_old_preserved_copy_is_made_again(tmp_path):
    w = two_state_world(tmp_path)
    assert run(w)["outcome"] == "PRESERVED"
    assert backup.run_backup(w["store"].root, w["backup"], keep=7, today="2026-12-18")["outcome"] == "COPIED"
    assert run(w, refresh_days=0)["outcome"] == "PRESERVED"


def test_what_was_begun_is_finished_before_a_newer_backup_date(tmp_path, monkeypatch):
    w = two_state_world(tmp_path)
    real_state = verify.verify_state
    monkeypatch.setattr(verify, "verify_state", lambda store, state, **kw: {"ok": False, "outcome": verify.INCOMPLETE, "stopped": "held"})
    assert run(w)["resumable"] is True
    monkeypatch.setattr(verify, "verify_state", real_state)
    assert backup.run_backup(w["store"].root, w["backup"], keep=7, today="2026-12-18")["outcome"] == "COPIED"
    out = run(w)
    assert out["outcome"] == "PRESERVED" and out["date"] == "2026-12-17" and out["newer_backup_waits"] == "2026-12-18"
    assert out["staging"]["removed"] == [] and (w["to"] / "2026-12-17" / preserve.RECORD).exists()


def test_historical_states_are_listed_as_not_verified_until_a_budget_verifies_them(tmp_path):
    store = two_states(tmp_path / "work")
    spec = S.load(SPEC)
    documents, cluster_of, binding, groups = R.binding_of(store, "s2")
    intake = Intake(store, spec, intake_id="in-s3", staging=True)
    intake.add_document(*doc(9, month="2026-12"))
    intake.close()
    R.freeze(store, spec, state_id="s3", kind="working_state", documents=documents + intake.order,
             cluster_of={**cluster_of, **intake.cluster_of}, binding={**binding, **intake.binding}, previous="s2")
    backup_root = tmp_path / "d_backup" / "csd"
    backup_root.parent.mkdir()
    assert backup.run_backup(Store(store.root).root, backup_root, keep=7, today="2026-12-17")["outcome"] == "COPIED"
    (tmp_path / "share").mkdir()
    out = preserve.run_preserve(backup_root, tmp_path / "share" / "csd", require_other_volume=False)
    assert out["outcome"] == "PRESERVED"
    rec = preserve.read_record(tmp_path / "share" / "csd" / "2026-12-17")
    assert rec["required_states"]["states"] == {"s1": "base", "s3": "head"} and rec["verification_complete"] is False
    assert rec["other_states"] == {"total": 1, "verified": 0, "not_verified": ["s2"]} and "s2" not in rec["verified"]
    copy = Store(tmp_path / "share" / "csd" / "2026-12-17" / "store")
    assert verify.check_seal(copy, "s2"), "nothing is claimed for a state that was not verified"
    assert out["preserved"]["other_states_not_verified"] == 1 and out["preserved"]["file_fixity"] == "PASS"
    assert verify.verify_state(copy, "s2")["ok"]                     # it can be verified later on this copy


def test_an_object_no_verified_state_binds_is_still_hashed_and_a_damaged_one_fails(tmp_path, monkeypatch):
    w = two_state_world(tmp_path)
    real = preserve._verify_copy

    def damage_then_verify(source, copy_dir, **kw):
        stray = copy_dir / "objects" / "00" / ("0" * 64 + ".parquet")
        stray.parent.mkdir(parents=True, exist_ok=True)
        stray.write_bytes(b"not what its name says")
        (source / stray.relative_to(copy_dir)).parent.mkdir(parents=True, exist_ok=True)
        (source / stray.relative_to(copy_dir)).write_bytes(b"not what its name says")
        return real(source, copy_dir, **kw)

    monkeypatch.setattr(preserve, "_verify_copy", damage_then_verify)
    out = run(w)
    assert out["outcome"] == "VERIFY_FAILED" and not (w["to"] / "2026-12-17").exists() and list(w["to"].glob(".failed-*"))


def test_a_file_already_read_on_the_copy_is_not_read_again(tmp_path, monkeypatch):
    w = two_state_world(tmp_path)
    real_state = verify.verify_state
    monkeypatch.setattr(verify, "verify_state", lambda store, state, **kw: {"ok": False, "outcome": verify.INCOMPLETE, "stopped": "held"})
    first = run(w)
    stage = w["to"] / first["staging_left"]
    rows = [json.loads(x) for x in (stage / preserve.LEDGER).read_text(encoding="utf-8").splitlines()]
    assert rows and all(r["sha256"] and r["size"] >= 0 for r in rows)
    monkeypatch.setattr(verify, "verify_state", real_state)
    from coprepan.csd import identity

    read = []
    real_hash = identity.sha256_file
    monkeypatch.setattr(identity, "sha256_file", lambda path: (read.append(str(path)), real_hash(path))[1])
    with open(stage / preserve.LEDGER, "a", encoding="utf-8") as handle:
        handle.write('{"path": "cut of')                      # a run cut off while writing: completed lines stand
    with open(stage / "store" / "EVIDENCE.jsonl", "a", encoding="utf-8") as handle:
        handle.write('{"statement": "fix')
    assert run(w)["outcome"] == "PRESERVED"
    again = [p for p in read if str(stage.name) in p and any(p.replace("\\", "/").endswith(r["path"]) for r in rows)
             and "seals" not in p and "segments" not in p]
    assert again == [], again[:5]


def test_a_dead_writer_lock_on_the_backup_copy_does_not_block_the_transfer_for_good(tmp_path):
    w = two_state_world(tmp_path)
    (w["backup"] / "2026-12-17" / "store" / ".writer.lock").write_text(json.dumps({
        "created_by": "csd", "pid": 2147480000, "host": lock_recovery.this_host(), "process_started": 1, "purpose": "copy to x"}), encoding="utf-8")
    assert run(w)["outcome"] == "PRESERVED"


def test_the_backup_retention_keeps_the_source_of_an_unfinished_preservation(tmp_path, monkeypatch):
    w = two_state_world(tmp_path)
    real_state = verify.verify_state
    monkeypatch.setattr(verify, "verify_state", lambda store, state, **kw: {"ok": False, "outcome": verify.INCOMPLETE, "stopped": "held"})
    assert run(w)["resumable"] is True
    monkeypatch.setattr(verify, "verify_state", real_state)
    for day in ("2026-12-18", "2026-12-19", "2026-12-20"):
        backup.run_backup(w["store"].root, w["backup"], keep=2, today=day)
    assert (w["backup"] / "2026-12-17" / "store").is_dir()
    assert run(w)["outcome"] == "PRESERVED"


def test_a_preserved_copy_that_failed_its_rotation_covers_nothing(tmp_path):
    w = two_state_world(tmp_path)
    first = run(w)
    assert first["outcome"] == "PRESERVED"
    assert backup.run_backup(w["store"].root, w["backup"], keep=7, today="2026-12-18")["outcome"] == "COPIED"
    (w["backup"] / "protection_status.json").write_text(json.dumps({"copies": {"PRESERVATION": {
        "copy_id": first["preserved"]["preserved_copy_id"], "result": "PASS", "damaged": {"at": "2026-12-18T00:00:00Z"}}}}), encoding="utf-8")
    assert run(w, fixity_budget_seconds=0)["outcome"] == "PRESERVED"


def test_the_verification_order_reads_every_manifest_once_and_sizes_nothing(tmp_path, monkeypatch):
    """2026-12-23: over the share the order alone took an hour: each manifest twice, and every file of every candidate state looked at."""
    store = two_states(tmp_path / "work")
    read, listed = [], []
    real_text, real_iter = Path.read_text, Path.iterdir
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (read.append(self), real_text(self, *a, **k))[1])
    monkeypatch.setattr(Path, "iterdir", lambda self: (listed.append(self), real_iter(self))[1])
    order = copying.verification_order(Store(store.root))
    assert [s for s, _t in order]
    assert len([p for p in read if p.name == "CSD_RELEASE.json"]) == len(order)
    assert not [p for p in listed if p.parent.name == "releases"]


def test_the_seals_of_several_states_look_at_each_object_and_catalogue_once(tmp_path, monkeypatch):
    store = two_states(tmp_path / "work")
    copy = fresh_copy(store, tmp_path / "copy")
    assert verify.verify_states(copy, ["s1", "s2"])["ok"]
    copy = Store(copy.root)
    looked = []
    real = verify._catalogue_files
    monkeypatch.setattr(verify, "_catalogue_files", lambda s, seg: (looked.append(seg), real(s, seg))[1])
    seen: dict = {}
    assert verify.check_seal(copy, "s1", seen=seen) == [] and verify.check_seal(copy, "s2", seen=seen) == []
    assert len(looked) == len(set(looked))
    looked.clear()
    victim = next(p for p in (copy.root / "objects").rglob("*.parquet"))
    os.chmod(victim, 0o644)
    victim.write_bytes(victim.read_bytes() + b"x")
    assert any(verify.check_seal(copy, s) for s in ("s1", "s2"))       # without a shared memory a later change is seen


def test_the_hold_is_asked_between_the_seals_of_an_earlier_attempt(tmp_path, monkeypatch):
    w = two_state_world(tmp_path)
    real_state = verify.verify_state
    calls = {"n": 0}

    def one_state_then_stop(store, state, **kw):
        calls["n"] += 1
        return real_state(store, state, **kw) if calls["n"] == 1 else {"ok": False, "outcome": verify.INCOMPLETE, "stopped": "held"}

    monkeypatch.setattr(verify, "verify_state", one_state_then_stop)
    assert run(w)["resumable"] is True
    monkeypatch.setattr(verify, "verify_state", real_state)
    checked = []
    real_check = verify.check_seal
    monkeypatch.setattr(verify, "check_seal", lambda store, state, **kw: (checked.append(state) if "share" in str(store.root) else None,
                                                                           real_check(store, state, **kw))[1])
    stops = {"held": True}
    out = run(w, hold=lambda: ("DEFERRED_RESOURCE_PRIORITY", "quiet window") if stops["held"] and checked else None)
    assert out["outcome"] == "STOPPED_HELD" and len(checked) <= 1


class Killed(BaseException):
    """Stands in for the task scheduler ending the process: nothing after it runs in the killed run."""


def test_a_kill_during_the_verification_resumes_from_the_copied_staging(tmp_path, monkeypatch):
    w = two_state_world(tmp_path)
    calls = counting_copy(monkeypatch)
    real = verify.verify_state

    def killed_in_s2(store, state, **kw):
        if state == "s2":
            raise Killed()
        return real(store, state, **kw)

    monkeypatch.setattr(verify, "verify_state", killed_in_s2)
    with pytest.raises(Killed):
        run(w)
    monkeypatch.setattr(verify, "verify_state", real)
    dead_lock(w["to"])                                       # a killed run leaves its lock behind (here released by finally)
    stage = next(w["to"].glob(".staging-2026-12-17-*"))
    assert json.loads((stage / preserve.OWNER).read_text(encoding="utf-8"))["state"] == "VERIFYING"
    assert verify.check_seal(Store(stage / "store"), "s1") == []            # s1 was verified before the kill
    done = run(w)
    assert done["outcome"] == "PRESERVED" and len(calls) == 1 and not (w["to"] / preserve.LOCK).exists()
    rec = done["record"]
    assert rec["verified"]["s1"]["basis"].startswith("the passing seal of an earlier attempt") and rec["verified"]["s2"]["basis"] == "verified now"
    fx = rec["verified"]["s2"]["fixity"]
    assert fx["reused"] + fx["rotated"] >= 1                                    # this copy's own evidence of s1 counts for s2


def test_a_leftover_copied_before_the_kill_is_resumed_only_when_its_bytes_are_the_backup_copy(tmp_path, monkeypatch):
    """The situation of 2026-12-17: the transfer finished, the copy got its COPY_ID, the run was killed in the verification while
    the marker still said COPYING. The next run proves the payload equal to the BACKUP copy and verifies it; in a leftover whose
    payload differs only what differs is copied again."""
    w = two_state_world(tmp_path)
    src = w["backup"] / "2026-12-17" / "store"
    w["to"].mkdir()
    stage = w["to"] / ".staging-2026-12-17-fee733dc"
    stage.mkdir()
    (stage / preserve.OWNER).write_text(json.dumps({"created_by": preserve.CREATED_BY, "date": "2026-12-17", "state": "COPYING",
                                                    "source_backup_copy_id": Store(src).copy_id, "pid": 2147480000, "host": "x",
                                                    "started_utc": "2026-12-17T11:00:01Z"}), encoding="utf-8")
    copying.copy_store(src, stage / "store", verify_copy=False)
    assigned = Store(stage / "store").bind_copy()["copy"]
    dead_lock(w["to"])
    calls = counting_copy(monkeypatch)
    done = run(w)
    assert done["outcome"] == "PRESERVED" and calls == [] and done["resumed_verification_of"] == stage.name
    assert done["record"]["copy_id"] == assigned and done["resume_check"]["ok"]
    # the same leftover with one changed byte in a catalogue (same size): that file is copied again, nothing else
    second = tmp_path / "share2" / "csd"
    second.mkdir(parents=True)
    stage2 = second / stage.name
    shutil.copytree(w["to"] / "2026-12-17", stage2, copy_function=shutil.copyfile)
    os.remove(stage2 / preserve.RECORD)
    header = sorted((stage2 / "store" / "segments").glob("*.json"))[0]
    os.chmod(header, 0o644)
    text = header.read_bytes()
    header.write_bytes(text.replace(b'"', b"'", 1) if text.count(b'"') else text + b" ")
    again = preserve.run_preserve(w["backup"], second, require_other_volume=False)
    assert again["outcome"] == "PRESERVED" and calls == [] and again["resumed_verification_of"] == stage2.name
    assert again["staging"]["removed"] == [] and again["repair"]["files"] == 1 and again["resume_check"]["ok"]
    assert any("bytes differ" in p for p in again["repair"]["problems"])


def test_a_corrupted_byte_on_the_preservation_copy_fails_its_verification(tmp_path, monkeypatch):
    w = two_state_world(tmp_path)
    real = copying.copy_store

    def copy_then_rot(source, destination, **kw):
        out = real(source, destination, **kw)
        victim = sorted((Path(destination) / "objects").rglob("*.parquet"))[-1]
        os.chmod(victim, 0o644)
        data = bytearray(victim.read_bytes())
        data[-100] ^= 0x01
        victim.write_bytes(bytes(data))
        return out

    monkeypatch.setattr(copying, "copy_store", copy_then_rot)
    out = run(w)
    assert out["outcome"] == "VERIFY_FAILED" and len(list(w["to"].glob(".failed-2026-12-17-*"))) == 1
    assert not (w["to"] / "2026-12-17").exists()
