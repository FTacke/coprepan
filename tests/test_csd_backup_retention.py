"""CPD-0087: the retention of the dated CSD BACKUP copies, and the negative tests of the backup.

* the newest N copies and the newest older one of each of M ISO weeks stay; a copy beyond that goes only if the retained copies
  hold every file and state of it and nothing carries from it;
* a removal that is interrupted or fails half way leaves nothing that reads as a verified copy;
* a lost working state, a vanished register and a lost, shortened or damaged file are reported and nothing is pruned; temporary
  files that go in normal operation are not reported.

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

from test_csd_ops_repairs import _chain, _flip_a_byte, _segments_of  # noqa: E402
from test_csd_store import _csd_press_cli  # noqa: E402

from coprepan.csd import backup, backup_retention as BR, retention  # noqa: E402
from coprepan.csd.store import Store  # noqa: E402


def _later(days: float) -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)


def _setup(tmp_path):
    store = _chain(tmp_path)                       # required: r1, s1 (release) and s4 (head); s2 and s3 are history
    root = tmp_path / "csd"
    root.mkdir()
    return store, root


def _run(store, root, day, **kw):
    kw.setdefault("keep", 100)
    return backup.run_backup(store.root, root, today=day, **kw)


def _fake(root, day, files=None, **record):
    """A dated copy as this module would leave it, with the files named (no store behind it)."""
    dated = root / day
    (dated / backup.COPY_DIR).mkdir(parents=True)
    for rel, text in (files or {"STORE.json": "{}"}).items():
        path = dated / backup.COPY_DIR / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    rec = {"created_by": backup.CREATED_BY, "date": day, "ok": True, "at": f"{day}T22:00:00Z", "copy_id": f"copy-{day}", **record}
    (dated / backup.RECORD).write_text(json.dumps(rec), encoding="utf-8")
    return dated


def _verdicts(plan):
    return {r["dir"]: (r["verdict"], r["class"], r["why"]) for r in plan["copies"]}


def _plan(root, daily=1, weekly=0, **kw):
    kw.setdefault("today", "2027-03-01")
    return _verdicts(BR.plan(root, keep_daily=daily, keep_weekly=weekly, **kw))


def _tree(root):
    return sorted((p.relative_to(root).as_posix(), p.stat().st_size if p.is_file() else -1) for p in root.rglob("*"))


def _unlink(path):
    os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
    path.unlink()


def _remove_dir(path):
    for p in path.rglob("*"):
        os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
    shutil.rmtree(path)


# --- the rule -------------------------------------------------------------------------------------------------------------------------


def test_the_newest_daily_copies_and_the_newest_older_one_of_each_iso_week_stay(tmp_path):
    days = [(dt.date(2027, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(120)]
    for day in days:
        _fake(tmp_path, day)
    out = BR.plan(tmp_path, keep_daily=14, keep_weekly=8, today=days[-1])
    kept = {r["dir"]: r["class"] for r in out["copies"] if r["verdict"] == "KEEP"}
    assert sorted(d for d, c in kept.items() if c == "daily") == days[-14:]
    weekly = sorted(d for d, c in kept.items() if c == "weekly")
    # the oldest daily copy is Saturday 17 April: the older part of its week has a newest copy, then seven Sundays
    assert weekly == ["2027-02-28", "2027-03-07", "2027-03-14", "2027-03-21", "2027-03-28", "2027-04-04", "2027-04-11", "2027-04-16"]
    assert len({dt.date.fromisoformat(d).isocalendar()[:2] for d in weekly}) == 8
    assert len(kept) == 22 and out["remove"]["copies"] == 98 and out["keep"]["bytes"] > 0
    assert not set(weekly) & set(days[-14:])


def test_a_week_without_a_copy_does_not_count_and_the_dry_run_changes_nothing(tmp_path):
    for day in ("2027-01-03", "2027-01-31", "2027-02-01", "2027-02-02"):
        _fake(tmp_path, day)
    before = _tree(tmp_path)
    got = _plan(tmp_path, daily=1, weekly=2)
    assert [d for d, v in got.items() if v[1] == "weekly"] == ["2027-02-01", "2027-01-31"]
    assert got["2027-01-03"][0] == "REMOVE" and _tree(tmp_path) == before


def test_a_keep_marker_and_the_local_counterpart_of_the_preserved_copy_protect(tmp_path):
    for day in ("2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04"):
        _fake(tmp_path, day)
    (tmp_path / "2027-01-01" / "KEEP_BY_ORDER_2026-12-27.txt").write_text("keep", encoding="utf-8")
    (tmp_path / "preserve_state.json").write_text(json.dumps(
        {"last_preserved": {"date": "2027-01-02", "backup_copy_id": "copy-2027-01-02"}, "pending": None}), encoding="utf-8")
    got = _plan(tmp_path)
    assert got["2027-01-01"][:2] == ("KEEP", "protected") and "KEEP_BY_ORDER" in got["2027-01-01"][2]
    assert got["2027-01-02"][:2] == ("KEEP", "protected") and "preserved" in got["2027-01-02"][2]
    assert got["2027-01-03"][0] == "REMOVE"
    out = backup.prune(tmp_path, keep_daily=1, today="2027-01-04")
    assert [r["dir"] for r in out["removed"]] == ["2027-01-03"] and (tmp_path / "2027-01-01").is_dir()


def test_nothing_is_removed_while_a_protection_copy_reports_a_failure(tmp_path):
    for day in ("2027-01-01", "2027-01-02"):
        _fake(tmp_path, day)
    (tmp_path / "protection_status.json").write_text(json.dumps({"copies": {"BACKUP": {"result": "FAIL"}}}), encoding="utf-8")
    out = BR.plan(tmp_path, keep_daily=1, keep_weekly=0, today="2027-01-02")
    assert out["remove"]["copies"] == 0 and "BACKUP" in out["hold"]
    assert backup.prune(tmp_path, keep=1, today="2027-01-02")["removed"] == []


# --- what the retained copies must hold ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("older, newer, held", [
    ({"objects/ab/x.parquet": "abc"}, {"objects/ab/x.parquet": "abc"}, True),
    ({"objects/ab/x.parquet": "abc"}, {"objects/ab/x.parquet": "ab"}, False),          # truncated in the newer one
    ({"objects/ab/x.parquet": "abc"}, {"retired/ab/x.parquet": "abc"}, False),         # moved: the older keeps the old place
    ({"REGISTRY.jsonl": "1\n"}, {"REGISTRY.jsonl": "1\n2\n"}, True),
    ({"REGISTRY.jsonl": "1\n2\n"}, {"REGISTRY.jsonl": "1\n"}, False),                  # lost its tail
    ({"REGISTRY.jsonl": "1\n"}, {"REGISTRY.jsonl": "9\n2\n"}, False),                  # longer, but rewritten
    ({"TYPES.json": '{"t": {"a": null}}'}, {"TYPES.json": '{"t": {"a": "int", "b": "str"}}'}, True),
    ({"TYPES.json": '{"t": {"a": "str"}}'}, {"TYPES.json": '{"t": {"a": "int"}}'}, False),
    ({"TYPES.json": '{"t": {"a": "str"}}'}, {"TYPES.json": '{"t": {"bb": "str"}}'}, False),
    ({"releases/w/CSD_RELEASE.json": "{}"}, {"releases/v/CSD_RELEASE.json": "{}"}, False),
    ({"EVIDENCE.jsonl": "1\n", "COPY_ID": "a", "seals/w.json": "s", ".tmp/duplicate-x.parquet": "d"}, {"STORE.json": "{}"}, True),
])
def test_a_copy_goes_only_if_the_retained_ones_hold_every_file_of_it(tmp_path, older, newer, held):
    _fake(tmp_path, "2027-01-01", older)
    _fake(tmp_path, "2027-01-02", newer)
    got = _plan(tmp_path)["2027-01-01"]
    assert got[0] == ("REMOVE" if held else "KEEP"), got


def test_the_last_copy_of_a_retired_state_is_kept_however_old_it_gets(tmp_path):
    store, root = _setup(tmp_path)
    _run(store, root, "2027-01-01", keep=1)
    retention._journal_append(Store(store.root), {"event": "STATE_RETIRED", "state": "s2"})
    _remove_dir(store.release_dir("s2"))
    for day in ("2027-01-02", "2027-01-03", "2027-01-04"):
        out = _run(store, root, day, keep=1, now=_later(40))             # every carried proof has aged out
        assert out["outcome"] == "COPIED" and "files_missing" not in out
    assert (root / "2027-01-01" / "store" / "releases" / "s2").is_dir()
    why = {k["dir"]: k["why"] for k in out["retention"]["kept_back"]}
    assert "last copy" in why["2027-01-01"] and "releases/s2/" in why["2027-01-01"]
    assert sorted(backup.classify(root)["verified"]) == ["2027-01-01", "2027-01-04"]


def test_the_basis_of_a_carried_verification_stays_until_the_proof_has_aged_out(tmp_path):
    store, root = _setup(tmp_path)
    _run(store, root, "2027-01-01", keep=1)
    out = _run(store, root, "2027-01-02", keep=1)
    record = backup.read_record(root / "2027-01-02")
    assert record["carried"] and out["retention"]["removed"] == []
    assert "basis of a carried verification" in out["retention"]["kept_back"][0]["why"]
    assert _plan(root, now=_later(29))["2027-01-01"][0] == "KEEP"
    assert _plan(root, now=_later(31))["2027-01-01"][0] == "REMOVE"
    # a retained copy that verified the same inputs itself ends the dependency: nothing is carried from the first copy then
    _run(store, root, "2027-01-03", now=_later(31))
    assert backup.read_record(root / "2027-01-03")["carried"] == {}
    got = _plan(root)
    assert got["2027-01-01"][0] == "REMOVE", got


# --- interrupted and failed removals ---------------------------------------------------------------------------------------------------


def _two(tmp_path):
    files = {"STORE.json": "{}", "releases/s1/CSD_RELEASE.json": "{}", "objects/ab/x.parquet": "abc"}
    _fake(tmp_path, "2027-01-01", files)
    _fake(tmp_path, "2027-01-02", files)


@pytest.mark.parametrize("error", [OSError("injected: a file in use"), KeyboardInterrupt()])
def test_a_removal_that_stops_half_way_leaves_nothing_that_counts_as_a_copy(tmp_path, monkeypatch, error):
    _two(tmp_path)

    def half(path):
        (path / backup.COPY_DIR / "objects" / "ab" / "x.parquet").unlink()      # part of the copy is gone, its record is not
        raise error

    monkeypatch.setattr(BR, "_delete_tree", half)
    if isinstance(error, KeyboardInterrupt):
        with pytest.raises(KeyboardInterrupt):
            backup.prune(tmp_path, keep=1, today="2027-01-02")
    else:
        out = backup.prune(tmp_path, keep=1, today="2027-01-02")
        assert [r["outcome"] for r in out["removed"]] == ["REMOVE_INCOMPLETE"]
        assert backup.exit_code({"outcome": "COPIED", "retention": out}) == 3
    seen = backup.classify(tmp_path)
    assert seen["verified"] == ["2027-01-02"] and seen["removing"] == [".removing-2027-01-01"]
    assert any(a.startswith("REMOVAL_INCOMPLETE") for a in backup.status(tmp_path)["attention"])
    monkeypatch.undo()
    out = backup.prune(tmp_path, keep=1, today="2027-01-02")
    assert [(r["dir"], r["outcome"]) for r in out["removed"]] == [("2027-01-01", "REMOVED")] and out["removal_left"] == []
    assert backup.classify(tmp_path)["removing"] == [] and backup.exit_code({"outcome": "COPIED", "retention": out}) == 0


def test_a_removal_that_cannot_start_leaves_the_copy_whole(tmp_path, monkeypatch):
    _two(tmp_path)
    before = _tree(tmp_path / "2027-01-01")

    def refused(src, dst):
        raise PermissionError("injected: a handle is open")

    monkeypatch.setattr(BR.os, "rename", refused)
    out = backup.prune(tmp_path, keep=1, today="2027-01-02")
    assert [r["outcome"] for r in out["removed"]] == ["REMOVE_FAILED"] and _tree(tmp_path / "2027-01-01") == before
    assert backup.classify(tmp_path)["verified"] == ["2027-01-01", "2027-01-02"]
    assert backup.exit_code({"outcome": "COPIED", "retention": out}) == 3


def test_a_leftover_is_not_finished_when_it_is_not_provably_ours_or_holds_the_last_of_something(tmp_path):
    _two(tmp_path)
    os.rename(tmp_path / "2027-01-01", tmp_path / ".removing-2027-01-01")        # by hand: the log knows nothing of it
    out = backup.prune(tmp_path, keep=1, today="2027-01-02")
    assert out["removed"] == [] and "no removal of it" in out["removal_left"][0]["why"]
    backup._append_log(tmp_path, {"event": "remove_begun", "dir": "2027-01-01"})
    (tmp_path / ".removing-2027-01-01" / "store" / "only-here.bin").write_bytes(b"x")
    out = backup.prune(tmp_path, keep=1, today="2027-01-02")
    assert out["removed"] == [] and "no verified copy holds" in out["removal_left"][0]["why"]
    assert (tmp_path / ".removing-2027-01-01" / "store" / "only-here.bin").is_file()


def test_a_read_only_file_does_not_stop_a_removal(tmp_path):
    _two(tmp_path)
    os.chmod(tmp_path / "2027-01-01" / "store" / "objects" / "ab" / "x.parquet", stat.S_IREAD)
    out = backup.prune(tmp_path, keep=1, today="2027-01-02")
    assert [r["outcome"] for r in out["removed"]] == ["REMOVED"] and not (tmp_path / "2027-01-01").exists()


# --- expected against present ----------------------------------------------------------------------------------------------------------


def _damage_and_run(tmp_path, damage, **kw):
    """Two days of backups with ``keep=1``; before the second the working store is damaged."""
    store, root = _setup(tmp_path)
    assert _run(store, root, "2027-01-01", keep=1)["outcome"] == "COPIED"
    damage(store)
    return store, root, _run(store, root, "2027-01-02", keep=1, now=_later(40), **kw)


def _shorten(path):
    path.write_bytes(b"".join(path.read_bytes().splitlines(keepends=True)[:-1]))


def _only_s2(store):
    sha = sorted(_segments_of(store, "s2") - _segments_of(store, "s1") - _segments_of(store, "s3") - _segments_of(store, "s4")
                 - _segments_of(store, "r1"))[0]
    return store.object_path(sha)


@pytest.mark.parametrize("name, damage, outcomes", [
    ("working_state_gone", lambda s: _remove_dir(s.release_dir("s2")), {"STATES_MISSING"}),
    ("all_states_gone", lambda s: _remove_dir(s.root / "releases"), {"STATES_MISSING", "COPY_FAILED", "VERIFY_FAILED"}),
    ("registry_gone", lambda s: _unlink(s.root / "REGISTRY.jsonl"), {"VERIFY_FAILED", "FILES_MISSING"}),
    ("registry_shortened", lambda s: _shorten(s.root / "REGISTRY.jsonl"), {"VERIFY_FAILED", "FILES_MISSING"}),
    ("intake_register_gone", lambda s: _unlink(s.root / "INTAKES.jsonl"), {"FILES_MISSING"}),
    ("intake_register_emptied", lambda s: (s.root / "INTAKES.jsonl").write_bytes(b""), {"FILES_MISSING"}),
    ("type_register_gone", lambda s: _unlink(s.root / "TYPES.json"), {"FILES_MISSING", "VERIFY_FAILED", "COPY_FAILED"}),
    ("object_gone", lambda s: _unlink(_only_s2(s)), {"VERIFY_FAILED", "FILES_MISSING"}),
    ("state_file_gone", lambda s: _unlink(s.release_dir("s2") / "DOCUMENTS.parquet"), {"VERIFY_FAILED", "FILES_MISSING"}),
])
def test_a_lost_state_register_or_file_is_reported_and_the_last_copy_of_it_stays(tmp_path, name, damage, outcomes):
    store, root, out = _damage_and_run(tmp_path, damage)
    assert out["outcome"] in outcomes, (out["outcome"], out.get("blocker"))
    assert backup.exit_code(out) != 0 and out.get("blocker")
    assert not (out.get("retention") or {}).get("removed") and (root / "2027-01-01").is_dir()


def test_a_lost_file_stays_reported_on_later_days_and_the_copy_holding_it_stays(tmp_path):
    store, root, out = _damage_and_run(tmp_path, lambda s: _unlink(s.root / "INTAKES.jsonl"))
    assert out["outcome"] == "FILES_MISSING" and out["files_missing"] == ["INTAKES.jsonl: missing (the 2027-01-01 copy holds it)"]
    assert any(a.startswith("FILES_MISSING") for a in backup.status(root)["attention"])
    third = _run(store, root, "2027-01-03", keep=1, now=_later(40))
    assert third["outcome"] == "FILES_MISSING" and (root / "2027-01-01" / "store" / "INTAKES.jsonl").is_file()


def test_a_lost_file_of_a_state_no_run_has_time_to_verify_is_still_reported(tmp_path):
    store, root, out = _damage_and_run(tmp_path, lambda s: _unlink(s.release_dir("s2") / "PARTS.parquet"), verify_budget_seconds=0)
    assert out["outcome"] in {"FILES_MISSING", "VERIFY_FAILED"}, out
    assert (root / "2027-01-01").is_dir()


def test_a_damaged_state_file_fails_the_verification_and_prunes_nothing(tmp_path):
    def damage(store):
        path = store.release_dir("s2") / "CSD_RELEASE.json"
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
        path.write_bytes(path.read_bytes().replace(b'"s2"', b'"sX"', 1))

    store, root, out = _damage_and_run(tmp_path, damage)
    assert out["outcome"] == "VERIFY_FAILED" and backup.exit_code(out) == 1 and (root / "2027-01-01").is_dir()
    assert "skipped" in out["retention"]


def test_temporary_files_that_go_in_normal_operation_are_no_loss(tmp_path):
    store, root = _setup(tmp_path)
    scratch = [store.root / ".tmp" / "duplicate-x.parquet", store.root / "half.tmp",
               store.root / "releases" / "s9" / "DOCUMENTS.parquet",                  # an unfinished freeze: no manifest yet
               store.root / "releases" / ".abandoned-s8-20270101" / "PARTS.parquet"]
    for path in scratch:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")
    assert _run(store, root, "2027-01-01", keep=1)["outcome"] == "COPIED"
    for path in scratch:
        path.unlink()
    out = _run(store, root, "2027-01-02", keep=1, now=_later(40))
    assert out["outcome"] == "COPIED" and "files_missing" not in out, out


def test_an_object_moved_to_retired_is_not_lost_but_the_copy_with_the_old_place_stays(tmp_path):
    _fake(tmp_path, "2027-01-01", {"objects/ab/x.parquet": "abc"})
    _fake(tmp_path, "2027-01-02", {"retired/ab/x.parquet": "abc"})
    assert BR.lost_files(tmp_path, tmp_path / "2027-01-02", [], BR.Listings(tmp_path)) == []
    assert _plan(tmp_path)["2027-01-01"][0] == "KEEP"


# --- the command line ------------------------------------------------------------------------------------------------------------------


def test_the_command_takes_the_two_numbers_and_the_dry_run_forecasts_without_removing(tmp_path, capsys):
    store, root = _setup(tmp_path)
    cli = _csd_press_cli()
    base = ["backup", "--store", str(store.root), "--to-root", str(root)]
    for day in ("2027-01-01", "2027-01-02"):
        assert cli.main([*base, "--keep-daily", "14", "--keep-weekly", "8", "--date", day]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["retention"]["keep_daily"] == 14 and out["retention"]["keep_weekly"] == 8 and out["retention"]["removed"] == []
    for wrong in (["--keep", "3", "--keep-daily", "3"], ["--keep-weekly", "8"], ["--keep-daily", "0"]):
        with pytest.raises(SystemExit) as stop:
            cli.main([*base, *wrong])
        assert stop.value.code == 2
    capsys.readouterr()
    before = _tree(root)
    argv = ["backup-retention", "--backup-root", str(root), "--keep-daily", "3", "--keep-weekly", "2"]
    assert cli.main([*argv, "--assume-daily-until", "2027-01-20", "--carry-days", "0"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["read_only"] is True and out["hypothetical"]["kept"] == 5 and out["hypothetical"]["removed"] == 13
    assert {r["dir"]: r["verdict"] for r in out["copies"]}["2027-01-01"] == "REMOVE"     # as of 20 January nothing carries from it
    assert _tree(root) == before
    assert cli.main(["backup-retention", "--backup-root", str(tmp_path / "none"), "--keep-daily", "1", "--keep-weekly", "0"]) == 3


def test_an_accepted_loss_is_named_with_a_reason_and_no_longer_reported(tmp_path):
    from coprepan.csd import backup_retention as BR

    (tmp_path / BR.ACCEPTED_LOSSES).write_text(
        "{\"STORE.json\": \"rewritten by a documented repair\", \"TYPES.json\": \" \"}", encoding="utf-8")
    assert BR.accepted_losses(tmp_path) == {"STORE.json"}
    (tmp_path / BR.ACCEPTED_LOSSES).write_text("not json", encoding="utf-8")
    assert BR.accepted_losses(tmp_path) == set()
