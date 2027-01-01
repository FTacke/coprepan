"""The local-first PRESERVATION step of the CSD protection copies (src/coprepan/csd/preserve.py).

Needs the CANDIDATE pins pyarrow/duckdb (skipped without them). Everything is written below ``tmp_path``: the "BACKUP root" and the
"PRESERVATION root" are two directories there, the share's windows and CO.RA.PAN's state are fixed clocks and files.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pytest

pytest.importorskip("pyarrow")
pytest.importorskip("duckdb")

from test_csd_store import SPEC, _csd_press_cli, build, doc  # noqa: E402

from coprepan import resource_policy as RP  # noqa: E402
from coprepan.csd import backup, copying, lasting, lock_recovery, preserve, release as R, spec as S, verify  # noqa: E402
from coprepan.csd.intake import Intake  # noqa: E402
from coprepan.csd.store import Store  # noqa: E402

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
    """A working store, the verified lasting copy on the BACKUP root, an (empty) PRESERVATION root."""
    store, *_ = build(tmp_path / "work", [doc(1), doc(2)])
    return _world(store, tmp_path)


def _world(store, tmp_path):
    backup_root = tmp_path / "d_backup" / "csd"
    backup_root.parent.mkdir()
    assert lasting.run_backup(store.root, backup_root)["outcome"] == "SUPPLEMENTED"
    (tmp_path / "share").mkdir()
    return {"store": store, "backup": backup_root, "to": tmp_path / "share" / "csd", "tmp": tmp_path}


def run(w, **kwargs):
    kwargs.setdefault("require_other_volume", False)           # tmp_path is one volume
    return lasting.run_preserve(w["backup"], w["to"], **kwargs)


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


def test_nothing_to_preserve_without_a_verified_backup(tmp_path):
    root = tmp_path / "d" / "csd"
    root.mkdir(parents=True)
    (root / "2026-12-16").mkdir()                                            # a dated directory is no source
    out = lasting.run_preserve(root, tmp_path / "share" / "csd", require_other_volume=False)
    assert out["outcome"] == "NO_VERIFIED_BACKUP" and preserve.EXIT_CODES[out["outcome"]] == 3 and not (tmp_path / "share").exists()


def test_one_run_at_a_time_and_a_dead_runs_lock_is_taken_over(world):
    to = world["to"]
    to.mkdir()
    (to / preserve.LOCK).write_text(json.dumps({"created_by": preserve.CREATED_BY, **lock_recovery.own_lock_fields()}), encoding="utf-8")
    busy = run(world)
    assert busy["outcome"] == "BLOCKED_ACTIVE" and preserve.EXIT_CODES[busy["outcome"]] == 3 and (to / preserve.LOCK).exists()
    dead_lock(to)
    assert run(world)["outcome"] == "PRESERVED" and not (to / preserve.LOCK).exists()


def test_the_same_volume_is_no_second_copy(world):
    out = lasting.run_preserve(world["backup"], world["to"])                  # require_other_volume defaults to True
    assert out["outcome"] == "REFUSED" and not (world["to"] / "lasting").exists()


def test_status_shows_the_pending_job_the_backlog_and_full_protection(world):
    path = world["backup"] / "lasting" / backup.RECORD
    rec = json.loads(path.read_text(encoding="utf-8"))
    rec["at"] = "2026-12-14T21:30:00.000000Z"
    rec["contents"] = [{"key": rec["content_key"], "at": rec["at"]}]
    path.write_text(json.dumps(rec), encoding="utf-8")
    base = datetime(2026, 12, 14, 23, 30, tzinfo=timezone.utc)
    soon = preserve.status(world["backup"], now=base)
    assert soon["protection"] == "PENDING_PRESERVATION" and soon["newest_preserved_copy"] is None and soon["fully_protected_date"] is None
    assert soon["newest_verified_backup"]["date"] == "lasting" and soon["pending"][0]["protection"] == "D: only"
    assert "backlog_warning" not in soon and "PENDING PRESERVATION (D: only)" in soon["summary"]
    late = preserve.status(world["backup"], now=datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc))
    assert late["protection"] == "BACKLOG_EXCEEDED" and preserve.STATUS_EXIT[late["protection"]] == 1
    assert late["backlog"]["limit_hours"] == 72 and "BACKLOG" in late["backlog_warning"]
    assert preserve.status(world["backup"], now=datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc), backlog_hours=200)["protection"] \
        == "PENDING_PRESERVATION"
    assert run(world)["outcome"] == "PRESERVED"
    done = preserve.status(world["backup"], now=base)
    assert done["protection"] == "FULL" and done["fully_protected_date"] == "lasting" and done["pending"] == []
    assert done["newest_preserved_copy"]["date"] == "lasting" and done["share_checked"] is False
    checked = preserve.status(world["backup"], world["to"], now=base, check_share=True)
    assert checked["share_checked"] is True and checked["fully_protected_date"] == "lasting"
    (world["to"] / "lasting" / preserve.RECORD).unlink()                      # the share lost its proof: only the share check sees that
    drift = preserve.status(world["backup"], world["to"], now=base, check_share=True)
    assert drift["newest_preserved_copy"] is None and drift["fully_protected_date"] is None


def test_the_cli_runs_preserve_and_status_with_the_documented_exit_codes(world, capsys, monkeypatch):
    cli = _csd_press_cli()
    checkout = world["tmp"] / "workstation"                                   # no .env here: nothing is configured from it
    checkout.mkdir()
    base = ["--backup-root", str(world["backup"])]
    common = ["preserve", *base, "--to-root", str(world["to"]), "--workstation-checkout", str(checkout), "--allow-same-volume", "--lasting"]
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
    assert cli.main(["preserve-status", *base, "--now", "2099-12-25T11:00:00+00:00", "--backlog-hours", "1"]) == 3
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
    return _world(two_states(tmp_path / "work"), tmp_path)


def dead_lock(to: Path) -> None:
    (to / preserve.LOCK).write_text(json.dumps({"created_by": preserve.CREATED_BY, "pid": 2147480000, "host": lock_recovery.this_host(),
                                                "process_started": 1}), encoding="utf-8")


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
    assert not (w["to"] / preserve.LOCK).exists()
    job = json.loads((w["backup"] / preserve.STATE).read_text(encoding="utf-8"))["pending"]
    assert job["state"] == "PENDING_PRESERVATION" and job["last_outcome"] == "STOPPED_TIME_BUDGET"
    done = run(w)
    assert done["outcome"] == "PRESERVED"
    assert sorted(seen[0][0]) == ["s1", "s2"] and len(seen[1][0]) == 1, "the sealed state is not verified again"
    store = Store(w["to"] / "lasting" / "store")
    assert all(verify.check_seal(store, s) == [] for s in ("s1", "s2"))


def test_evidence_on_a_copy_is_only_continued_on_request(tmp_path):
    store, *_ = build(tmp_path / "work", [doc(1), doc(2)])
    state = store.states()[0]
    assert verify.verify_states(store, [state], resume=True)["ok"]
    with pytest.raises(ValueError):
        verify.verify_states(store, [state])


def test_historical_states_are_listed_as_not_verified_until_a_budget_verifies_them(tmp_path):
    store = two_states(tmp_path / "work")
    spec = S.load(SPEC)
    documents, cluster_of, binding, groups = R.binding_of(store, "s2")
    intake = Intake(store, spec, intake_id="in-s3", staging=True)
    intake.add_document(*doc(9, month="2026-12"))
    intake.close()
    R.freeze(store, spec, state_id="s3", kind="working_state", documents=documents + intake.order,
             cluster_of={**cluster_of, **intake.cluster_of}, binding={**binding, **intake.binding}, previous="s2")
    w = _world(Store(store.root), tmp_path)
    out = run(w)
    assert out["outcome"] == "PRESERVED"
    rec = preserve.read_record(w["to"] / "lasting")
    assert rec["required_states"]["states"] == {"s1": "base", "s3": "head"} and rec["verification_complete"] is False
    assert rec["other_states"] == {"total": 1, "verified": 0, "not_verified": ["s2"]} and "s2" not in rec["verified"]
    copy = Store(w["to"] / "lasting" / "store")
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
        return real(source, copy_dir, **kw)

    monkeypatch.setattr(preserve, "_verify_copy", damage_then_verify)
    out = run(w)
    assert out["outcome"] == "VERIFY_FAILED" and preserve.read_record(w["to"] / "lasting") is None
    assert (w["to"] / "lasting" / preserve.FAILED_RECORD).is_file()


def test_a_dead_writer_lock_on_the_backup_copy_does_not_block_the_transfer_for_good(tmp_path):
    w = two_state_world(tmp_path)
    (w["backup"] / "lasting" / "store" / ".writer.lock").write_text(json.dumps({
        "created_by": "csd", "pid": 2147480000, "host": lock_recovery.this_host(), "process_started": 1, "purpose": "copy to x"}), encoding="utf-8")
    assert run(w)["outcome"] == "PRESERVED"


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
