"""The incremental closing check of an intake and the complete integrity check of the workspace (decision CPD-0077).

Damage is done the way no listing can see: one byte of a file is changed and its size and modification time are put back.
So what finds it did **read** the object, and what does not find it did not."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from coprepan import acquisition, admission, core_pipeline as C, extraction, integrity, layer_store, pack, recovery, resource_policy
from coprepan import intake as I, intake_report
from coprepan.acquisition import RecordedExchange
from coprepan.jsonl import append_chained
from coprepan.ledger import Ledger
from support_http import LocalSite
from test_core_pipeline import OUTLET, T0, WWW, make_registry
from test_finalizer_io import finished
from test_intake_interleaved import sites  # noqa: F401  (the fixture)
from test_offline_e2e import Pass, script

REPO = Path(__file__).resolve().parents[1]
BAD = (recovery.DAMAGED, recovery.NEEDS_REPAIR)


# --- a workspace, and ways to damage it -----------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def passed(tmp_path_factory):
    """One complete acquisition pass without labels."""
    base = tmp_path_factory.mktemp("passed")
    with LocalSite() as site:
        script(site)
        one = Pass(base, site).all()
    return base, one


def fetches_of(workspace, identifier: str) -> set[str]:
    return {entry.fetch_id for entry in pack.read_index(workspace.packs, identifier)}


class World:
    def __init__(self, base: Path, one) -> None:
        self.base, self.one = base, one
        self.workspace, self.root = C.Workspace(base / "workspace"), base / "preservation_root"
        self.registry, self.pack_id = one.registry, one.pack_id
        self._now = datetime.now(timezone.utc)

    def tick(self) -> datetime:
        """The clock of the checks: one minute later every time, so that what runs later is dated later."""
        self._now += timedelta(minutes=1)
        return self._now

    def identifier(self, days_ago: int) -> str:
        return pack.pack_id(OUTLET, (T0 - timedelta(days=days_ago)).strftime("%Y%m%d"))

    def label(self):
        """A later processing step of older documents: new rows that name their fetches and layer answers."""
        admission.label_pack(self.workspace, preservation_root=self.root, identifier=self.pack_id, results=self.one.results,
                             extractor=extraction.BASELINE, labelled_at="2026-10-07T13:00:00.000000Z")

    def fetches(self) -> set[str]:
        return fetches_of(self.workspace, self.pack_id)

    def add_pack(self, days_ago: int) -> str:
        """An older acquisition day of one page: its pack, preserved, with its identity rows and layer answer."""
        at = T0 - timedelta(days=days_ago)
        run = C.recorded_replay_run(at, [OUTLET], {"seed": days_ago})
        body = f"<html><body><article><h1>Nota {days_ago}</h1><p>Texto de la nota numero {days_ago}.</p></article></body></html>"
        exchange = RecordedExchange(requested_url=f"{WWW}/seed{days_ago}", fetch_started_at=at, fetch_finished_at=at + timedelta(seconds=1),
                                    status=200, response_headers=(("Content-Type", "text/html; charset=utf-8"),),
                                    body=body.encode("utf-8"), channel_id=f"{OUTLET}:ch:rss_001")
        C.acquire_recorded(self.workspace, self.registry, run, OUTLET, [exchange])
        identifier = self.identifier(days_ago)
        acquisition.close_run(self.workspace.root, run, finished_at=at + timedelta(hours=1), status="COMPLETED", counts={},
                              pack_ids=[identifier])
        C.seal_and_preserve(self.workspace, identifier, preservation_root=self.root, now=at + timedelta(hours=8))
        C.identify_and_extract(self.workspace, self.registry, preservation_root=self.root, identifier=identifier,
                               extractor=extraction.BASELINE, now=at + timedelta(hours=9))
        return identifier


@pytest.fixture
def world(tmp_path, passed):
    base, one = passed
    shutil.copytree(base, tmp_path / "w")
    return World(tmp_path / "w", one)


def change_one_byte(path: Path) -> None:
    before = path.stat()
    data = bytearray(path.read_bytes())
    data[len(data) // 2] ^= 1
    path.write_bytes(bytes(data))
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert (path.stat().st_size, path.stat().st_mtime_ns) == (before.st_size, before.st_mtime_ns)


def answers(workspace) -> dict[str, Path]:
    """``{"stage/fingerprint": payload file}`` of every layer answer."""
    return {key: next(slot.rglob(layer_store.PAYLOAD_NAME)) for key, (signature, slot) in integrity.list_layers(workspace.layers).items()
            if signature is not None}


def answer_of(world, text: str) -> Path:
    """The payload of the first stored extraction answer that holds ``text``."""
    return next(payload for key, payload in sorted(answers(world.workspace).items())
                if key.startswith(extraction.STAGE + "/") and text in payload.read_text(encoding="utf-8"))


def closing(world, *, own_packs=(), own_fetches=(), intake_id="in-test", at=None):
    return integrity.closing_check(world.workspace.root, world.root, intake_id=intake_id, own_packs=set(own_packs),
                                   own_fetches=set(own_fetches), now=world.tick() if at is None else at)


def complete(world, **kwargs):
    kwargs.setdefault("scratch", world.base / "scratch")
    kwargs.setdefault("pause", 0)
    if "now" not in kwargs:
        kwargs["now"] = world.tick()
    return integrity.complete_check(world.workspace.root, **kwargs)


def found(diagnosis) -> str:
    return json.dumps([diagnosis.get("needs_repair"), diagnosis.get("damaged"), diagnosis.get("layers"),
                       (diagnosis.get("identity") or {}).get("versions_without_verifying_extraction")])


# --- what the closing check finds: what the intake wrote -------------------------------------------------------------------


def test_the_first_check_reads_everything_and_the_next_one_reads_nothing_old(world):
    first, record = closing(world, intake_id="in-one")
    packs, slots = len(integrity.list_packs(world.workspace.packs)), len(answers(world.workspace))
    assert first["classification"] == recovery.CLEAN, found(first)
    assert record["read"]["packs"] == packs and sum(record["read"]["layer_answers"].values()) == slots
    assert record["not_reread"]["packs"] == 0 and record["basis"].startswith("no complete check and no earlier closing check")
    assert record["complete_check"]["state"] == integrity.MISSING

    second, record = closing(world, intake_id="in-two")
    assert second["classification"] == recovery.CLEAN, found(second)
    assert record["read"]["packs"] == 0 and record["read"]["layer_answers"] == {} and record["read"]["version_layer_relations"] == 0
    assert record["read"]["masters_on_root"] == 0
    assert record["not_reread"]["packs"] == packs and sum(record["not_reread"]["layer_answers"].values()) == slots


@pytest.mark.parametrize("what", ["own_pack", "own_master", "own_layer_answer", "record_table"])
def test_damage_in_what_the_intake_wrote_is_found_although_it_was_verified_before(world, what):
    assert complete(world)["result"] == integrity.OK
    if what == "own_pack":
        change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")
    elif what == "own_master":
        change_one_byte(world.root / world.one.promotion.relative_path)
    elif what == "own_layer_answer":
        change_one_byte(sorted(answers(world.workspace).items())[0][1])
    else:
        change_one_byte(world.workspace.root / "requests" / "requests.jsonl")
    diagnosis, record = closing(world, own_packs={world.pack_id}, own_fetches=world.fetches())
    assert diagnosis["classification"] in BAD, found(diagnosis)
    if what == "own_master":
        assert diagnosis["ledger_and_packs"]["preserved_but_master_does_not_verify"]


@pytest.mark.parametrize("what", ["pack", "layer_answer"])
def test_damage_in_an_older_object_that_new_rows_refer_to_is_found(world, what):
    assert complete(world)["result"] == integrity.OK
    world.label()                                             # rows that name the older fetches and their layer answers
    if what == "pack":
        change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")
    else:
        for payload in answers(world.workspace).values():
            change_one_byte(payload)
    diagnosis, record = closing(world)                         # an intake that itself wrote none of them
    assert diagnosis["classification"] in BAD, found(diagnosis)
    kind = "packs" if what == "pack" else "layer_answers"
    assert record["read"]["because"][kind].get("named_by_new_rows"), record["read"]["because"]


def test_an_older_layer_answer_that_a_new_processing_row_names_is_read(world):
    processing = world.workspace.root / "scientific" / "processing.jsonl"
    processing.parent.mkdir(parents=True, exist_ok=True)
    stored = sorted(answers(world.workspace).items())
    first, second = stored[0], stored[1]
    processing.write_bytes(b'{"nlp":{"fingerprint":"' + first[0].split("/")[1].encode() + b'"}}\n')
    assert complete(world)["result"] == integrity.OK
    _, record = closing(world, intake_id="in-quiet")          # nothing was appended since: nothing is pulled in
    assert record["read"]["layer_answers"] == {}
    with open(processing, "ab") as handle:
        handle.write(b'{"nlp":{"fingerprint":"' + second[0].split("/")[1].encode() + b'"}}\n')
    change_one_byte(first[1])
    change_one_byte(second[1])
    diagnosis, record = closing(world)
    assert record["read"]["because"]["layer_answers"] == {"named_by_new_rows": 1}
    assert diagnosis["layers"]["answers_that_do_not_verify"] == [second[0].split("/")[1][:16]], found(diagnosis)


def test_a_master_preserved_since_the_last_check_is_read_on_the_root(tmp_path):
    with LocalSite() as site:
        script(site)
        one = Pass(tmp_path / "w", site)
        one.acquire()
        world = World(tmp_path / "w", one)
        assert complete(world)["result"] == integrity.OK
        one.preserve()                                          # new ledger rows name the pack and its master
    change_one_byte(world.root / one.promotion.relative_path)
    diagnosis, record = closing(world)
    assert diagnosis["ledger_and_packs"]["preserved_but_master_does_not_verify"], found(diagnosis)
    assert diagnosis["classification"] == recovery.DAMAGED and record["read"]["masters_on_root"] >= 1
    again, _ = closing(world, intake_id="in-later")             # a master that did not verify is read again
    assert again["ledger_and_packs"]["preserved_but_master_does_not_verify"]


def test_a_complete_check_in_between_does_not_hide_a_newly_preserved_master(tmp_path):
    with LocalSite() as site:
        script(site)
        one = Pass(tmp_path / "w", site)
        one.acquire()
        world = World(tmp_path / "w", one)
        closing(world, intake_id="in-before")
        one.preserve()
    assert complete(world)["result"] == integrity.OK            # it reads no master
    change_one_byte(world.root / one.promotion.relative_path)
    diagnosis, _ = closing(world, intake_id="in-after")
    assert diagnosis["ledger_and_packs"]["preserved_but_master_does_not_verify"], found(diagnosis)


@pytest.mark.parametrize("what", ["pack", "layer_answer"])
def test_an_object_that_was_verified_and_is_gone_is_reported(world, what):
    assert complete(world)["result"] == integrity.OK
    if what == "pack":
        for path in world.workspace.packs.glob(f"{world.pack_id}.*"):
            path.unlink()
    else:
        shutil.rmtree(sorted(answers(world.workspace).items())[0][1].parents[1])
    diagnosis, _ = closing(world)
    assert any(text.startswith("EVIDENCE LOST") and "verified earlier" in text for text in diagnosis["damaged"]), found(diagnosis)


# --- what only the complete check finds ------------------------------------------------------------------------------------


def test_damage_in_an_old_unaffected_object_is_found_by_the_complete_check_and_not_by_the_closing_check(world):
    old = world.add_pack(30)
    assert complete(world)["result"] == integrity.OK
    new = world.add_pack(20)                                    # an intake since then
    new_fetches = fetches_of(world.workspace, new)
    old_answer = next(payload for key, payload in answers(world.workspace).items() if "Nota 30" in payload.read_text(encoding="utf-8"))
    change_one_byte(world.workspace.packs / f"{old}.warc.gz")
    change_one_byte(old_answer)

    diagnosis, record = closing(world, own_packs={new}, own_fetches=new_fetches)
    assert diagnosis["classification"] == recovery.CLEAN, found(diagnosis)      # neither object was read
    assert record["not_reread"]["packs"] == 2 and sum(record["not_reread"]["layer_answers"].values()) > 0

    receipt = complete(world)
    assert receipt["result"] == integrity.FINDINGS
    assert any(old in text for text in receipt["findings"]["damaged"]), receipt["findings"]
    assert "stored layer answers that do not verify" in receipt["findings"]["damaged"]
    assert integrity.complete_status(world.workspace.root, datetime.now(timezone.utc))["state"] == integrity.FAILED

    later, _ = closing(world, intake_id="in-later")              # what failed is no longer taken as verified
    assert any(old in text for text in later["damaged"]) and "stored layer answers that do not verify" in later["damaged"], found(later)


def test_a_change_that_a_listing_can_see_is_read_by_the_next_closing_check(world):
    old = world.add_pack(30)
    assert complete(world)["result"] == integrity.OK
    path = world.workspace.packs / f"{old}.warc.gz"
    change_one_byte(path)
    os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 1_000_000_000))
    diagnosis, record = closing(world)
    assert any(old in text for text in diagnosis["damaged"]), found(diagnosis)
    assert record["read"]["because"]["packs"] == {"new_or_changed": 1}


# --- the complete check against the full audit -----------------------------------------------------------------------------


@pytest.mark.parametrize("what", ["nothing", "pack", "layer_answer", "record_table", "torn_tail"])
def test_the_complete_check_answers_as_the_full_audit_does(world, what):
    world.add_pack(30)
    world.label()
    if what == "pack":
        change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")
    elif what == "layer_answer":
        change_one_byte(sorted(answers(world.workspace).items())[0][1])
    elif what == "record_table":
        change_one_byte(world.workspace.root / "admission" / "labels.jsonl")
    elif what == "torn_tail":
        with open(world.workspace.root / "requests" / "requests.jsonl", "ab") as handle:
            handle.write(b'{"half')
    audit = recovery.diagnose(world.workspace.root)
    receipt = complete(world)
    assert receipt["classification"] == audit["classification"], (receipt["findings"], audit["damaged"], audit["needs_repair"])
    assert {name: receipt["findings"][name] for name in ("damaged", "needs_repair")} == {
        "damaged": audit["damaged"], "needs_repair": audit["needs_repair"]}
    assert receipt["resumable"] == audit["resumable"] and receipt["in_flight_not_judged"] == []
    assert (receipt["result"] == integrity.OK) == (what == "nothing")


def test_the_receipt_says_what_was_read_and_under_which_record(world):
    receipt = complete(world, code_commit="abc")
    assert receipt["schema"] == integrity.RECEIPT_SCHEMA and receipt["check_version"] == integrity.COMPLETE_VERSION
    assert receipt["code"]["commit"] == "abc" and receipt["result"] == integrity.OK
    assert receipt["counts"]["packs"] == 1 and sum(receipt["counts"]["layer_answers"].values()) == len(answers(world.workspace))
    assert receipt["record_heads_at_start"] and receipt["started_at"] <= receipt["ended_at"]
    directory = world.workspace.root / integrity.DIRECTORY
    assert [path.name for path in (directory / integrity.RECEIPTS).glob("*.json")] and not (directory / integrity.PROGRESS).exists()
    assert not (directory / integrity.ATTEMPT).exists() and list((world.base / "scratch").iterdir()) == []


def test_the_complete_check_takes_no_lock_of_the_workspace(world, monkeypatch):
    locked: list[Path] = []
    real = integrity.exclusive

    def recording(directory, purpose):
        locked.append(Path(directory))
        return real(directory, purpose)

    monkeypatch.setattr(integrity, "exclusive", recording)
    assert complete(world)["result"] == integrity.OK
    assert locked == [world.workspace.root / integrity.DIRECTORY]
    with pytest.raises(integrity.Refused):
        complete(world, scratch=world.workspace.root / "scratch")


def test_a_row_appended_while_the_record_is_copied_is_no_finding(world):
    table = world.workspace.root / "requests" / "requests.jsonl"
    whole = table.read_bytes()

    def a_writer_finishes(_seconds):
        with open(table, "ab") as handle:
            handle.write(b'f": "row still being written"')

    with open(table, "ab") as handle:
        handle.write(b'{"hal')                                   # a writer is in the middle of a line
    receipt = complete(world, sleep=a_writer_finishes)
    assert receipt["result"] == integrity.OK, receipt["findings"]
    assert table.read_bytes().startswith(whole)


def test_an_object_that_changes_while_it_is_read_is_in_flight_and_not_damaged(world, monkeypatch):
    moving = sorted(answers(world.workspace).items())[0]
    real = recovery._read_slot

    def writing(store, slot):
        if slot.name == moving[0].split("/")[1]:
            stat = moving[1].stat()
            os.utime(moving[1], ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))
            return "unverifiable"
        return real(store, slot)

    monkeypatch.setattr(recovery, "_read_slot", writing)
    receipt = complete(world, sleep=lambda seconds: None)
    assert receipt["result"] == integrity.OK and receipt["in_flight_not_judged"] == [f"layer {moving[0]}"]
    monkeypatch.setattr(recovery, "_read_slot", lambda store, slot: "unverifiable" if slot.name == moving[0].split("/")[1] else real(store, slot))
    receipt = complete(world, sleep=lambda seconds: None)          # unchanged around the read: the finding counts
    assert receipt["result"] == integrity.FINDINGS and receipt["in_flight_not_judged"] == []


def test_an_open_pack_that_is_being_written_is_not_opened(tmp_path):
    with LocalSite() as site:
        script(site)
        one = Pass(tmp_path / "w", site)
        one.acquire()
    world = World(tmp_path / "w", one)
    opened = world.workspace.packs / f"{one.pack_id}.warc.gz.open"
    with open(opened, "ab") as handle:
        handle.write(b"half a record")                         # as a writer leaves it in the middle of an append
    receipt = complete(world)
    assert receipt["result"] == integrity.OK and receipt["in_flight_not_judged"] == [f"pack {one.pack_id}"], receipt["findings"]
    hours_ago = (datetime.now(timezone.utc) - integrity.OPEN_PACK_QUIET * 2).timestamp()
    os.utime(opened, (hours_ago, hours_ago))                     # nobody has written it for two hours
    receipt = complete(world)
    assert receipt["result"] == integrity.FINDINGS and receipt["in_flight_not_judged"] == []
    assert any(one.pack_id in text for text in receipt["findings"]["needs_repair"]), receipt["findings"]


def test_sealing_waits_for_a_reader_that_holds_the_open_pack(tmp_path, monkeypatch):
    with LocalSite() as site:
        script(site)
        one = Pass(tmp_path / "w", site)
        one.acquire()
    refusals = []
    real = os.replace

    def held_twice(source, target):
        if str(source).endswith(".warc.gz.open") and len(refusals) < 2:
            refusals.append(source)
            raise PermissionError("held by a reader")
        return real(source, target)

    monkeypatch.setattr(os, "replace", held_twice)
    one.preserve()
    assert len(refusals) == 2 and (one.workspace.packs / f"{one.pack_id}.pack.json").is_file()


# --- interruption ----------------------------------------------------------------------------------------------------------


class Stop(BaseException):
    pass


def stop_after(monkeypatch, n: int) -> list[str]:
    seen: list[str] = []
    real = recovery._read_slot

    def reading(store, slot):
        if len(seen) == n:
            raise Stop
        seen.append(slot.name)
        return real(store, slot)

    monkeypatch.setattr(recovery, "_read_slot", reading)
    return seen


def test_an_interrupted_complete_check_carries_on_and_reads_the_rest(world, monkeypatch):
    for days in (30, 40, 50):
        world.add_pack(days)
    total = len(answers(world.workspace))
    first = stop_after(monkeypatch, 3)
    with pytest.raises(Stop):
        complete(world, workers=1)
    status = integrity.complete_status(world.workspace.root, datetime.now(timezone.utc))
    assert status["state"] == integrity.MISSING and status["unfinished_attempt_since"]
    assert "has not finished" in integrity.attention(status)
    assert list((world.base / "scratch").iterdir()) == []
    monkeypatch.undo()
    second = stop_after(monkeypatch, total)                      # never stops; counts
    receipt = complete(world, workers=1)
    assert receipt["result"] == integrity.OK and receipt["resumed_at"] and receipt["started_at"] < receipt["resumed_at"]
    assert not set(first) & set(second) and len(first) + len(second) == total
    assert receipt["counts"]["read_in_an_earlier_attempt"]["layers"] == 3
    assert "unfinished_attempt_since" not in integrity.complete_status(world.workspace.root, datetime.now(timezone.utc))


def test_an_attempt_older_than_three_days_is_started_again(world, monkeypatch):
    total = len(answers(world.workspace))
    stop_after(monkeypatch, 3)
    with pytest.raises(Stop):
        complete(world, workers=1, now=T0)
    monkeypatch.undo()
    second = stop_after(monkeypatch, total + 1)
    receipt = complete(world, workers=1, now=T0 + integrity.RESUME_WITHIN + timedelta(hours=1))
    assert receipt["resumed_at"] is None and len(second) == total


def test_an_interrupted_closing_check_leaves_nothing_behind_and_repeats_as_the_first(world, monkeypatch):
    assert complete(world)["result"] == integrity.OK
    world.label()
    other = World(world.base.parent / "other", world.one)
    shutil.copytree(world.base, other.base)
    stop_after(monkeypatch, 2)
    with pytest.raises(Stop):
        closing(world)
    assert list((world.workspace.root / integrity.DIRECTORY).glob("closing-*")) == []
    monkeypatch.undo()
    interrupted, record = closing(world)
    uninterrupted, expected = closing(other)
    assert record["read"] == expected["read"] and record["not_reread"] == expected["not_reread"]
    assert interrupted["classification"] == uninterrupted["classification"] == recovery.CLEAN
    repeated, again = closing(world)                              # the finalization run again
    assert again == record


# --- the work follows the new data -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("old_days", [3, 24])
def test_the_closing_checks_reads_do_not_grow_with_the_stock(world, monkeypatch, old_days):
    for k in range(old_days):
        world.add_pack(30 + k)
    assert complete(world)["result"] == integrity.OK
    new = world.add_pack(10)
    new_fetches = fetches_of(world.workspace, new)
    reads = {"packs": 0, "slots": 0}
    real_pack, real_slot = recovery._read_pack, recovery._read_slot
    monkeypatch.setattr(recovery, "_read_pack", lambda *a: reads.__setitem__("packs", reads["packs"] + 1) or real_pack(*a))
    monkeypatch.setattr(recovery, "_read_slot", lambda *a: reads.__setitem__("slots", reads["slots"] + 1) or real_slot(*a))
    diagnosis, record = closing(world, own_packs={new}, own_fetches=new_fetches)
    assert diagnosis["classification"] == recovery.CLEAN, found(diagnosis)
    assert reads == {"packs": 1, "slots": 1}                      # the same for a stock of 4 and of 25 older packs
    assert record["read"]["packs"] == 1 and record["read"]["masters_on_root"] == 1 and record["read"]["version_layer_relations"] == 1
    assert record["not_reread"]["packs"] == old_days + 1


# --- status, and the weekly command ----------------------------------------------------------------------------------------


def test_missing_old_and_failed_are_shown_and_hold_nothing(world):
    now = datetime.now(timezone.utc)
    missing = integrity.complete_status(world.workspace.root, now)
    assert missing["state"] == integrity.MISSING and "no complete integrity check" in integrity.attention(missing)
    complete(world)
    ok = integrity.complete_status(world.workspace.root, datetime.now(timezone.utc))
    assert ok["state"] == integrity.OK and integrity.attention(ok) is None
    old = integrity.complete_status(world.workspace.root, now + timedelta(days=9))
    assert old["state"] == integrity.OLD and "days old" in integrity.attention(old)
    change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")
    complete(world)
    failed = integrity.complete_status(world.workspace.root, datetime.now(timezone.utc))
    assert failed["state"] == integrity.FAILED and "found damage" in integrity.attention(failed)
    _, record = closing(world)                                    # the closing check runs as before and states it
    assert record["complete_check"]["state"] == integrity.FAILED and "FAILED" in integrity.describe(record)


def tool():
    spec = importlib.util.spec_from_file_location("integrity_check_tool", REPO / "scripts" / "integrity_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_weekly_slot_is_saturday_ten_and_a_missed_one_stays_due(tmp_path):
    check = tool()
    saturday = datetime(2026, 12, 26, 9, 0, tzinfo=timezone.utc)                  # 10:00 in Berlin, in winter
    assert check.last_slot(saturday) == saturday and check.last_slot(saturday - timedelta(minutes=1)) == saturday - timedelta(days=7)
    assert check.last_slot(saturday + timedelta(days=6)) == saturday
    assert check.due(tmp_path, saturday)                                          # never run
    receipts = tmp_path / integrity.DIRECTORY / integrity.RECEIPTS
    receipts.mkdir(parents=True)
    (receipts / "complete-20261226T090100000000Z.json").write_text(json.dumps({"started_at": "2026-12-26T09:00:30.000000Z"}), encoding="utf-8")
    assert not check.due(tmp_path, saturday + timedelta(days=1)) and not check.due(tmp_path, saturday + timedelta(days=6, hours=23))
    assert check.due(tmp_path, saturday + timedelta(days=7)) and check.due(tmp_path, saturday + timedelta(days=9))


def test_a_check_started_shortly_before_a_slot_counts_for_it(tmp_path):
    """The first production check began at 07:45 on a Saturday, before the 10:00 slot: the task must not repeat it that day."""
    check = tool()
    saturday = datetime(2026, 12, 26, 9, 0, tzinfo=timezone.utc)
    receipts = tmp_path / integrity.DIRECTORY / integrity.RECEIPTS
    receipts.mkdir(parents=True)
    receipt = receipts / "complete-20261226T073419680167Z.json"
    receipt.write_text(json.dumps({"started_at": "2026-12-26T06:45:32.222590Z"}), encoding="utf-8")
    assert not check.due(tmp_path, saturday + timedelta(hours=1)) and not check.due(tmp_path, saturday + timedelta(days=6, hours=23))
    assert check.due(tmp_path, saturday + timedelta(days=7))
    receipt.write_text(json.dumps({"started_at": "2026-12-25T08:59:00.000000Z"}), encoding="utf-8")     # more than a day before
    assert check.due(tmp_path, saturday)


def test_the_command_runs_reports_and_defers(world, monkeypatch, capsys):
    check = tool()
    monkeypatch.setattr(check, "below_normal_priority", lambda: None)
    monkeypatch.setattr(check, "code_commit", lambda: "abc")
    monkeypatch.setattr(check, "free_commit", lambda: 64 << 30)
    arguments = ["--runtime", str(world.workspace.root)]
    run = arguments + ["complete", "--ignore-windows", "--scratch", str(world.base / "scratch")]
    log = world.workspace.root / integrity.DIRECTORY / check.LOG

    pause = resource_policy.pause_path(world.workspace.root)
    pause.parent.mkdir(parents=True, exist_ok=True)
    pause.write_text("operator", encoding="utf-8")
    assert check.main(run) == 0 and "deferred: paused" in log.read_text(encoding="utf-8")
    pause.unlink()
    monkeypatch.setattr(check, "free_commit", lambda: 1 << 30)
    assert check.main(run) == 0 and "free commit 1.0 GiB" in log.read_text(encoding="utf-8")
    assert integrity.complete_status(world.workspace.root, datetime.now(timezone.utc))["state"] == integrity.MISSING
    monkeypatch.setattr(check, "free_commit", lambda: 64 << 30)

    assert check.main(run + ["--if-due"]) == 0 and f"{integrity.OK} in" in log.read_text(encoding="utf-8")
    lines = len(log.read_text(encoding="utf-8").splitlines())
    assert check.main(run + ["--if-due"]) == 0 and len(log.read_text(encoding="utf-8").splitlines()) == lines
    capsys.readouterr()
    assert check.main(arguments + ["status"]) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["state"] == integrity.OK and status["attention"] is None and status["due"] is False
    change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")
    assert check.main(run) == 1
    assert check.main(["--runtime", str(world.base / "nowhere"), "status"]) == 2


# --- the wiring: the intake's finalization, its report and the status commands ----------------------------------------------


def test_the_finalization_of_an_intake_checks_incrementally_and_says_what_it_did_not_read(tmp_path, sites, monkeypatch):  # noqa: F811
    s = finished(tmp_path, sites, monkeypatch)                       # five older packs, and an intake of two runs
    workspace = s.b.workspace
    assert integrity.complete_check(workspace.root, scratch=tmp_path / "scratch", pause=0)["result"] == integrity.OK
    receipt = I.finalize(s.b.plan, s.b.state_dir, s.b.environment)
    verification, record = receipt["verification"], receipt["closing_check"]
    assert verification["status"] == "PASS", verification["checks"]
    assert verification["scope"] == integrity.CLOSING_VERSION == record["version"]
    assert record["not_reread"]["packs"] == 5 and record["read"]["packs"] >= 1
    assert record["read"]["masters_on_root"] == record["read"]["packs"] and record["complete_check"]["state"] == integrity.OK
    assert "not re-read: 5 packs" in json.dumps(verification["checks"])
    text = intake_report.render(receipt, intake_report.measure(workspace.root, s.b.plan, I.read_state(s.b.state_dir)), s.b.plan)
    assert "Closing check `closing-check/1`" in text and "Last complete integrity check: **OK**" in text

    again = I.finalize(s.b.plan, s.b.state_dir, s.b.environment)      # the finalization is repeatable
    assert {k: v for k, v in again.items() if k not in ("finalized_at_utc", "stage_seconds")} == {
        k: v for k, v in receipt.items() if k not in ("finalized_at_utc", "stage_seconds")}

    seeded = {f"{path.name.split('.')[0]}" for path in workspace.packs.glob("*.pack.json")}
    own = sorted(I._packs_of(workspace, I._intake_records(s.b.environment, s.b.plan, I.read_state(s.b.state_dir),
                                                          set(I.read_state(s.b.state_dir)["run_ids"]), workspace.ledger())[0]))
    assert own and set(own) < seeded
    change_one_byte(next(s.b.environment.preservation_root().rglob(f"{own[0]}.warc.gz")))      # its preserved master
    broken = I.finalize(s.b.plan, s.b.state_dir, s.b.environment)
    assert broken["verification"]["status"] == "FAIL", broken["verification"]["checks"]


def test_the_status_commands_show_the_complete_check(world):
    now = datetime.now(timezone.utc)
    assert I.complete_check_line(world.workspace.root, now)["state"] == integrity.MISSING
    spec = importlib.util.spec_from_file_location("storage_contract_tool_i", REPO / "scripts" / "storage_contract.py")
    contract = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(contract)
    policy = resource_policy.load_policy(resource_policy.default_policy_path(REPO))
    health = contract._health({}, world.workspace.root, policy, None, {})["operations"]
    assert health["complete_integrity_check"]["state"] == integrity.MISSING
    assert any("no complete integrity check" in action for action in health["operator_action"])
    assert complete(world)["result"] == integrity.OK
    line = I.complete_check_line(world.workspace.root, datetime.now(timezone.utc))
    assert line["state"] == integrity.OK and line["attention"] is None
    health = contract._health({}, world.workspace.root, policy, None, {})["operations"]
    assert not any("integrity" in action for action in health["operator_action"])


def test_the_installer_registers_nothing_unless_told_to():
    text = (REPO / "scripts" / "install_integrity_task.ps1").read_text(encoding="utf-8")
    assert "complete --if-due" in text and "-StartWhenAvailable" in text and "IgnoreNew" in text and "-RunLevel Limited" in text
    assert text.count("Register-ScheduledTask -TaskName") == 1 and "if ($Plan -or $Install)" in text


# --- the order of two checks, and what one of them could not verify ---------------------------------------------------------


@pytest.mark.parametrize("what", ["pack", "layer_answer"])
def test_a_closing_check_beside_the_complete_check_does_not_override_what_it_finds(world, monkeypatch, what):
    old = world.add_pack(30)
    target = world.workspace.packs / f"{old}.warc.gz" if what == "pack" else answer_of(world, "Nota 30")
    real, beside = recovery._read_pack, []

    def reading(directory, identifier):
        if not beside:                              # a closing check verifies everything, then the object is damaged
            beside.append(None)
            beside[0] = closing(world, intake_id="in-beside")[0]["classification"]
            change_one_byte(target)
        return real(directory, identifier)

    monkeypatch.setattr(recovery, "_read_pack", reading)
    assert complete(world, workers=1)["result"] == integrity.FINDINGS
    monkeypatch.undo()
    assert beside == [recovery.CLEAN]
    after, _ = closing(world, intake_id="in-after")
    assert after["classification"] in BAD, found(after)

    change_one_byte(target)                          # repaired: a check that starts now verifies it, and it counts again
    repaired, _ = closing(world, intake_id="in-repaired")
    assert repaired["classification"] == recovery.CLEAN, found(repaired)
    quiet, record = closing(world, intake_id="in-quiet")
    assert quiet["classification"] == recovery.CLEAN and record["read"]["packs"] == 0 and record["read"]["layer_answers"] == {}


def test_what_a_check_found_between_two_attempts_of_a_complete_check_stays_found(world, monkeypatch):
    old = world.add_pack(30)
    stop_after(monkeypatch, 0)                        # the packs are verified and written to the progress file
    with pytest.raises(Stop):
        complete(world, workers=1)
    monkeypatch.undo()
    change_one_byte(world.workspace.packs / f"{old}.warc.gz")
    between, _ = closing(world, intake_id="in-between")           # reads everything: nothing was recorded as verified
    assert between["classification"] in BAD
    assert complete(world, workers=1)["counts"]["read_in_an_earlier_attempt"]["packs"] == 2
    after, _ = closing(world, intake_id="in-after")
    assert after["classification"] in BAD, found(after)


@pytest.mark.parametrize("what", ["pack", "layer_answer"])
def test_damage_a_closing_check_found_is_reported_by_the_next_one_too(world, what):
    assert complete(world)["result"] == integrity.OK
    world.label()                                                 # rows that name the objects: the first check reads them
    if what == "pack":
        change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")
    else:
        for payload in answers(world.workspace).values():
            change_one_byte(payload)
    first, _ = closing(world, intake_id="in-first")
    assert first["classification"] in BAD, found(first)
    second, _ = closing(world, intake_id="in-second")              # no row names them any more; the listing is unchanged
    assert second["classification"] in BAD, found(second)


def test_a_clock_set_back_does_not_reorder_the_checks(world):
    assert closing(world, intake_id="in-ahead", at=world.tick() + timedelta(days=10))[0]["classification"] == recovery.CLEAN
    change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")
    assert complete(world)["result"] == integrity.FINDINGS
    later, _ = closing(world, intake_id="in-later")               # the check of before is dated after the complete check
    assert later["classification"] in BAD, found(later)


def test_a_check_dated_before_the_complete_check_but_made_after_it_counts(world):
    assert complete(world)["result"] == integrity.OK
    world.add_pack(20)
    closing(world, intake_id="in-new", at=T0 - timedelta(days=30))
    _, record = closing(world, intake_id="in-next")
    assert record["read"]["packs"] == 0 and record["read"]["layer_answers"] == {}, record["read"]


# --- masters of other intakes ------------------------------------------------------------------------------------------------


def master_of(world, identifier: str) -> Path:
    return next(world.root.rglob(f"{identifier}.warc.gz"))


def unverified_masters(diagnosis) -> int:
    return diagnosis["ledger_and_packs"]["preserved_but_master_does_not_verify"]


def test_another_intakes_promotion_without_its_last_row_is_no_finding_here(world, monkeypatch):
    assert complete(world)["result"] == integrity.OK
    closing(world, intake_id="in-zero")
    real = Ledger.transition

    def interrupted(self, subject, state, **arguments):
        if state == "RAW_PRESERVED":
            raise Stop                                # the master is promoted; the ledger still says pending
        return real(self, subject, state, **arguments)

    monkeypatch.setattr(Ledger, "transition", interrupted)
    with pytest.raises(Stop):
        world.add_pack(5)
    monkeypatch.undo()
    other = world.identifier(5)
    diagnosis, record = closing(world, own_packs={world.pack_id}, own_fetches=world.fetches(), intake_id="in-A")
    assert diagnosis["classification"] == recovery.CLEAN, found(diagnosis)
    assert record["read"]["masters_on_root"] == 1

    C.seal_and_preserve(world.workspace, other, preservation_root=world.root, now=T0)      # the worker finishes
    change_one_byte(master_of(world, other))
    diagnosis, _ = closing(world, intake_id="in-B")                # its later row brings it in
    assert unverified_masters(diagnosis), found(diagnosis)


def test_a_failed_master_is_not_forgotten_by_a_complete_check(world):
    assert complete(world)["result"] == integrity.OK
    closing(world, intake_id="in-zero")
    other = world.add_pack(12)
    change_one_byte(master_of(world, other))
    for intake in ("in-A", "in-B"):
        diagnosis, _ = closing(world, intake_id=intake)
        assert unverified_masters(diagnosis), (intake, found(diagnosis))
    assert complete(world)["result"] == integrity.OK               # it reads no master
    diagnosis, _ = closing(world, intake_id="in-C")
    assert unverified_masters(diagnosis), found(diagnosis)


@pytest.mark.parametrize("unreadable", ["workspace_pack", "ledger"])
def test_a_master_that_could_not_be_read_is_read_by_a_later_check(world, unreadable):
    assert complete(world)["result"] == integrity.OK
    closing(world, intake_id="in-zero")
    other = world.add_pack(12)
    change_one_byte(master_of(world, other))
    damaged = (world.workspace.packs / f"{other}.warc.gz" if unreadable == "workspace_pack"
               else world.workspace.root / "ledgers" / "preservation.jsonl")
    change_one_byte(damaged)
    diagnosis, record = closing(world, intake_id="in-A")
    assert diagnosis["classification"] in BAD and not unverified_masters(diagnosis), found(diagnosis)
    change_one_byte(damaged)                                        # repaired
    diagnosis, _ = closing(world, intake_id="in-B")
    assert unverified_masters(diagnosis), found(diagnosis)
    assert record["not_reread"]["masters_carried_over"] >= 1        # and the first check said so


def test_rows_of_a_reprocessing_read_no_master_on_the_share(world):
    packs = [world.pack_id] + [world.add_pack(days) for days in (20, 21, 22)]
    world.label()
    assert complete(world)["result"] == integrity.OK
    closing(world, intake_id="in-zero")
    table = world.workspace.root / "admission" / "labels.jsonl"
    row = json.loads(table.read_bytes().splitlines()[0])
    row = {name: value for name, value in row.items() if name not in ("schema", "previous_row_sha256", "previous_record_sha256")}
    for identifier in packs:                                         # as a relabelling of the stock under new rules appends
        for fetch_id in sorted(fetches_of(world.workspace, identifier)):
            append_chained(table, admission.LABEL_SCHEMA, {**row, "fetch_id": fetch_id, "ruleset": "new/2"})
    diagnosis, record = closing(world, intake_id="in-A")
    assert diagnosis["classification"] == recovery.CLEAN, found(diagnosis)
    assert record["read"]["packs"] == len(packs)                      # the workspace packs are re-read, locally
    assert record["read"]["masters_on_root"] == 0 and record["not_reread"]["masters_carried_over"] == 0


# --- what is gone ------------------------------------------------------------------------------------------------------------


def nlp_answer(world) -> Path:
    """A stored answer that no record needs; returns its slot."""
    fingerprint = layer_store.fingerprint("nlp", "x/1", {"a": "0" * 64})
    world.workspace.layer_store().put("nlp", fingerprint, b"{}")
    return world.workspace.layers / "nlp" / fingerprint[:2] / fingerprint


def gone_of_the_coverage(diagnosis) -> list[str]:
    return [text for text in diagnosis["damaged"] if "verified earlier" in text]


@pytest.mark.parametrize("what", ["nlp_answer", "pack", "extraction_answer"])
def test_what_is_gone_is_reported_until_a_complete_check_has_reported_it(world, what):
    slot = nlp_answer(world)
    if what == "extraction_answer":
        slot = answer_of(world, "").parents[1]
    assert complete(world)["result"] == integrity.OK
    if what == "pack":
        for path in world.workspace.packs.glob(f"{world.pack_id}.*"):
            path.unlink()
    else:
        shutil.rmtree(slot)
    for intake in ("in-A", "in-B"):
        diagnosis, _ = closing(world, intake_id=intake)
        assert gone_of_the_coverage(diagnosis), (intake, found(diagnosis))
    assert complete(world)["findings"]["vanished"]
    diagnosis, _ = closing(world, intake_id="in-C")
    assert not gone_of_the_coverage(diagnosis), found(diagnosis)
    if what == "nlp_answer":
        assert diagnosis["classification"] == recovery.CLEAN, found(diagnosis)
    elif what == "pack":                                             # what the record needs stays reported by the record
        assert diagnosis["classification"] == recovery.DAMAGED
        assert diagnosis["ledger_and_packs"]["ledger_claims_bytes_no_pack_has"], found(diagnosis)
    else:
        assert diagnosis["classification"] in BAD
        assert diagnosis["identity"]["versions_without_verifying_extraction"], found(diagnosis)


# --- a complete check that is killed, and damaged caches ---------------------------------------------------------------------


@pytest.mark.parametrize("what", ["damaged", "gone"])
def test_a_complete_check_killed_between_its_two_writes_hides_nothing(world, monkeypatch, what):
    slot = nlp_answer(world)
    assert complete(world)["result"] == integrity.OK
    if what == "damaged":
        change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")
    else:
        shutil.rmtree(slot)
    written: list[str] = []

    def second_dies(real):
        def write(path, data):
            receipt = path.parent.name == integrity.RECEIPTS and not path.name.endswith(".diagnosis.json")
            if receipt or path.name == integrity.COMPLETE_COVERAGE:
                if written:
                    raise Stop
                written.append(path.name)
            return real(path, data)

        return write

    for name in ("write_bytes_atomic", "write_bytes_exclusive"):
        monkeypatch.setattr(integrity, name, second_dies(getattr(integrity, name)))
    with pytest.raises(Stop):
        complete(world)
    monkeypatch.undo()
    diagnosis, _ = closing(world, intake_id="in-A")
    assert diagnosis["classification"] in BAD, found(diagnosis)
    assert integrity.complete_status(world.workspace.root, world.tick())["unfinished_attempt_since"]
    receipt = complete(world)                                        # the attempt is carried on and reports it
    assert receipt["result"] == integrity.FINDINGS
    diagnosis, _ = closing(world, intake_id="in-B")
    assert (diagnosis["classification"] in BAD) == (what == "damaged"), found(diagnosis)


def test_a_damaged_line_of_the_progress_file_resumes_nothing(world, monkeypatch):
    total = len(answers(world.workspace))
    stop_after(monkeypatch, 3)
    with pytest.raises(Stop):
        complete(world, workers=1)
    monkeypatch.undo()
    with open(world.workspace.root / integrity.DIRECTORY / integrity.PROGRESS, "ab") as handle:
        handle.write(b"{damaged\n")
    second = stop_after(monkeypatch, total + 1)
    receipt = complete(world, workers=1)
    assert receipt["resumed_at"] is None and receipt["counts"]["read_in_an_earlier_attempt"] == {} and len(second) == total


def test_an_object_that_changed_between_two_attempts_is_read_by_the_second(world, monkeypatch):
    old = world.add_pack(30)
    stop_after(monkeypatch, 0)
    with pytest.raises(Stop):
        complete(world, workers=1)
    monkeypatch.undo()
    path = world.workspace.packs / f"{old}.warc.gz"
    change_one_byte(path)
    os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 1_000_000_000))
    receipt = complete(world, workers=1)
    assert receipt["resumed_at"] and receipt["counts"]["read_in_an_earlier_attempt"]["packs"] == 1
    assert receipt["result"] == integrity.FINDINGS and any(old in text for text in receipt["findings"]["damaged"])


@pytest.mark.parametrize("damage", ["one_character", "wrong_shape", "wrong_shape_with_its_hash", "not_json"])
def test_a_damaged_cache_file_means_reading_more_and_never_a_finding(world, damage):
    assert complete(world)["result"] == integrity.OK
    closing(world, intake_id="in-zero")
    directory = world.workspace.root / integrity.DIRECTORY
    files = [directory / integrity.COMPLETE_COVERAGE, directory / "closing-in-zero.state"]
    wrong = {"schema": integrity.COVERAGE_SCHEMA, "layers": [1], "packs": {}}
    if damage == "one_character":                      # a slot name in the record of what was verified
        key = sorted(answers(world.workspace))[0]
        changed = key[:-1] + ("0" if key[-1] != "0" else "1")
        for path in files:
            path.write_bytes(path.read_bytes().replace(key.encode(), changed.encode()))
    else:
        for path in files + [directory / "sequence.state"]:
            path.write_bytes(json.dumps(wrong).encode() if damage == "wrong_shape"
                             else integrity._sealed(wrong) if damage == "wrong_shape_with_its_hash" else b"\xff\xfe{")
    diagnosis, record = closing(world, intake_id="in-A")
    assert diagnosis["classification"] == recovery.CLEAN, found(diagnosis)
    if damage != "one_character":
        assert record["not_reread"]["packs"] == 0 and record["not_reread"]["layer_answers"] == {}


@pytest.mark.parametrize("receipt", ['{"schema": SCHEMA}', '{"schema": SCHEMA, "ended_at": "2026-12-26T00:00:00", "result": "OK"}',
                                     '{"schema": SCHEMA, "ended_at": 5, "result": "OK"}', "[1]", "{"])
def test_a_receipt_that_cannot_be_used_is_a_failed_check_and_stops_nothing(world, receipt):
    assert complete(world)["result"] == integrity.OK
    directory = world.workspace.root / integrity.DIRECTORY / integrity.RECEIPTS
    (directory / "complete-9.json").write_text(receipt.replace("SCHEMA", json.dumps(integrity.RECEIPT_SCHEMA)), encoding="utf-8")
    status = integrity.complete_status(world.workspace.root, world.tick())
    assert status["state"] == integrity.FAILED and "cannot be used" in integrity.attention(status)
    _, record = closing(world)
    assert record["complete_check"]["state"] == integrity.FAILED


# --- what a row that is not merged still says, unusable caches, and a receipt that was never written --------------------------


def beside_the_read_of(monkeypatch, identifier: str, do):
    """Run ``do`` once, just before the pack ``identifier`` is read."""
    real, done = recovery._read_pack, []

    def reading(directory, name):
        if name == identifier and not done:
            done.append(None)
            do()
        return real(directory, name)

    monkeypatch.setattr(recovery, "_read_pack", reading)


def test_a_finding_of_a_closing_check_that_started_before_the_complete_check_stays(world, monkeypatch):
    old = world.add_pack(30)
    assert complete(world)["result"] == integrity.OK

    def complete_then_damage():                      # it starts after the closing check, and reads the object while whole
        assert complete(world, workers=1)["result"] == integrity.OK
        change_one_byte(world.workspace.packs / f"{old}.warc.gz")

    beside_the_read_of(monkeypatch, old, complete_then_damage)
    first, _ = closing(world, own_packs={old}, intake_id="in-A")
    monkeypatch.undo()
    assert first["classification"] in BAD, found(first)
    after, _ = closing(world, intake_id="in-B")
    assert after["classification"] in BAD, found(after)


def test_a_finalization_run_again_still_reads_what_it_could_not_verify(world, monkeypatch):
    assert complete(world)["result"] == integrity.OK
    slot = nlp_answer(world)                          # new since the complete check
    payload = next(slot.rglob(layer_store.PAYLOAD_NAME))
    real, first = recovery._read_slot, []

    def reading(store, path):
        finding = real(store, path)
        if path.name == slot.name and not first:      # the complete check has read it; then it is damaged and A reads it
            first.append(None)
            change_one_byte(payload)
            first[0] = closing(world, intake_id="in-A")[0]["classification"]
        return finding

    monkeypatch.setattr(recovery, "_read_slot", reading)
    assert complete(world, workers=1)["result"] == integrity.OK
    monkeypatch.undo()
    assert first[0] in BAD
    again, _ = closing(world, intake_id="in-A")
    assert again["classification"] in BAD, found(again)


def test_a_finding_that_a_later_check_cleared_is_not_read_again_after_a_complete_check(world):
    assert complete(world)["result"] == integrity.OK
    change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")
    assert closing(world, own_packs={world.pack_id}, intake_id="in-A")[0]["classification"] in BAD
    change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")              # repaired
    assert closing(world, own_packs={world.pack_id}, intake_id="in-B")[0]["classification"] == recovery.CLEAN
    assert complete(world)["result"] == integrity.OK
    _, record = closing(world, intake_id="in-C")
    assert record["read"]["packs"] == 0 and record["read"]["layer_answers"] == {}, record["read"]


@pytest.mark.parametrize("which", ["coverage_of_the_complete_check", "row_that_held_the_failure"])
def test_an_unusable_cache_file_does_not_let_the_others_vouch_for_a_damaged_object(world, which):
    old = world.add_pack(30)
    closing(world, intake_id="in-zero")                             # it verified the object while whole
    directory = world.workspace.root / integrity.DIRECTORY
    if which == "coverage_of_the_complete_check":
        change_one_byte(world.workspace.packs / f"{old}.warc.gz")
        assert complete(world)["result"] == integrity.FINDINGS
        (directory / integrity.COMPLETE_COVERAGE).write_bytes(b"{")
    else:
        assert complete(world)["result"] == integrity.OK
        change_one_byte(world.workspace.packs / f"{old}.warc.gz")
        assert closing(world, own_packs={old}, intake_id="in-A")[0]["classification"] in BAD
        (directory / "closing-in-A.state").write_bytes(b"{")
    diagnosis, record = closing(world, intake_id="in-B")
    assert diagnosis["classification"] in BAD, found(diagnosis)
    assert record["basis"].startswith("unusable cache files") and record["not_reread"]["packs"] == 0


def test_an_unusable_cache_file_reports_nothing_as_gone_that_was_reported_before(world):
    slot = nlp_answer(world)
    closing(world, intake_id="in-zero")                             # it lists the answer as verified
    shutil.rmtree(slot)
    assert complete(world)["findings"]["vanished"]
    (world.workspace.root / integrity.DIRECTORY / integrity.COMPLETE_COVERAGE).write_bytes(b"{")
    diagnosis, _ = closing(world, intake_id="in-A")
    assert diagnosis["classification"] == recovery.CLEAN and not gone_of_the_coverage(diagnosis), found(diagnosis)


def test_an_older_receipt_does_not_stand_in_after_a_complete_check_that_was_stopped_before_its_own(world, monkeypatch):
    started = complete(world)["started_at"]
    assert integrity.recent_complete_check(world.workspace.root, world.tick()) == started
    change_one_byte(world.workspace.packs / f"{world.pack_id}.warc.gz")
    real = integrity.write_bytes_exclusive

    def no_receipt(path, data):
        if not path.name.endswith(".diagnosis.json"):
            raise Stop
        return real(path, data)

    monkeypatch.setattr(integrity, "write_bytes_exclusive", no_receipt)
    with pytest.raises(Stop):
        complete(world)
    assert integrity.recent_complete_check(world.workspace.root, world.tick()) is None


# --- a finished complete check moves unusable coverage files aside -------------------------------------------------------------


def checks_of(world) -> Path:
    return world.workspace.root / integrity.DIRECTORY


def test_a_finished_complete_check_moves_an_unusable_row_aside_and_the_next_closing_check_reads_its_own_again(world):
    closing(world, intake_id="in-a")
    row = checks_of(world) / "closing-in-a.state"
    row.write_bytes(b"not a row")
    diagnosis, record = closing(world, intake_id="in-b")
    assert record["basis"].startswith("unusable cache files") and record["not_reread"]["packs"] == 0

    receipt = complete(world)

    assert receipt["result"] == integrity.OK and receipt["unusable_cache_files"] == {"moved_aside": [row.name], "not_moved": []}
    assert not row.exists() and (checks_of(world) / (row.name + ".damaged")).read_bytes() == b"not a row"
    written = integrity._receipts(checks_of(world))[-1]
    assert json.loads(written.read_bytes()) == receipt
    diagnosis, record = closing(world, intake_id="in-c")
    assert not record["basis"].startswith("unusable") and record["not_reread"]["packs"] > 0
    assert record["read"]["packs"] == 0 and integrity.load_coverage(world.workspace.root)["unusable"] == []
    assert "unusable_cache_files" not in complete(world)


@pytest.mark.parametrize("which", ["new", "changed"])
def test_an_unusable_file_that_is_new_or_changed_since_the_complete_check_started_stays(world, monkeypatch, which):
    row = checks_of(world) / "closing-in-late.state"
    if which == "changed":
        row.parent.mkdir(parents=True, exist_ok=True)
        row.write_bytes(b"damaged before")
    identifier = sorted(integrity.list_packs(world.workspace.packs))[0]
    beside_the_read_of(monkeypatch, identifier, lambda: (row.parent.mkdir(parents=True, exist_ok=True),
                                                         row.write_bytes(b"written beside the check")))

    receipt = complete(world)

    assert "unusable_cache_files" not in receipt and row.read_bytes() == b"written beside the check"
    assert not list(checks_of(world).glob("*.damaged"))
    monkeypatch.undo()
    assert complete(world)["unusable_cache_files"]["moved_aside"] == [row.name]          # it was there when this one started


def test_a_file_that_appeared_between_two_attempts_of_a_complete_check_stays(world, monkeypatch):
    before = checks_of(world) / "closing-in-before.state"
    before.parent.mkdir(parents=True, exist_ok=True)
    before.write_bytes(b"damaged before the first attempt")
    stop_after(monkeypatch, 1)
    with pytest.raises(Stop):
        complete(world)
    monkeypatch.undo()
    between = checks_of(world) / "closing-in-between.state"            # the first attempt's reads are older than this row
    between.write_bytes(b"damaged between the attempts")

    receipt = complete(world)

    assert receipt["resumed_at"] and receipt["unusable_cache_files"]["moved_aside"] == [before.name]
    assert between.exists()


def test_a_file_that_cannot_be_moved_aside_is_only_reported(world, monkeypatch):
    closing(world, intake_id="in-a")
    row = checks_of(world) / "closing-in-a.state"
    row.write_bytes(b"not a row")
    real = os.replace

    def held(source, target):
        if str(target).endswith(".damaged"):
            raise PermissionError("held by another program")
        real(source, target)

    monkeypatch.setattr(os, "replace", held)

    receipt = complete(world)

    assert receipt["result"] == integrity.OK and row.exists()
    assert receipt["unusable_cache_files"] == {"moved_aside": [], "not_moved": [f"{row.name}: PermissionError"]}
    assert json.loads(integrity._receipts(checks_of(world))[-1].read_bytes()) == receipt
    diagnosis, record = closing(world, intake_id="in-b")
    assert record["basis"].startswith("unusable cache files") and record["not_reread"]["packs"] == 0


def test_a_complete_check_with_findings_moves_the_file_aside_and_its_findings_stay_reported(world):
    closing(world, intake_id="in-a")
    row = checks_of(world) / "closing-in-a.state"
    row.write_bytes(b"not a row")
    identifier = sorted(integrity.list_packs(world.workspace.packs))[0]
    change_one_byte(pack._paths(world.workspace.packs, identifier)["sealed"])

    receipt = complete(world)

    assert receipt["result"] == integrity.FINDINGS and receipt["unusable_cache_files"]["moved_aside"] == [row.name]
    diagnosis, record = closing(world, intake_id="in-b")
    assert identifier in found(diagnosis) and not record["basis"].startswith("unusable")
    assert record["read"]["packs"] == 1                                                  # that one, and not the stock


def test_a_failed_master_of_another_intake_stays_reported_after_its_damaged_row_was_moved_aside(world):
    assert complete(world)["result"] == integrity.OK
    closing(world, intake_id="in-zero")                                 # the older row from which the master is derived again
    other = world.add_pack(12)
    change_one_byte(master_of(world, other))
    assert unverified_masters(closing(world, intake_id="in-A")[0])
    (checks_of(world) / "closing-in-A.state").write_bytes(b"not a row")

    assert complete(world)["unusable_cache_files"]["moved_aside"] == ["closing-in-A.state"]      # it reads no master

    for intake in ("in-C", "in-D"):
        diagnosis, record = closing(world, intake_id=intake)
        assert not record["basis"].startswith("unusable") and unverified_masters(diagnosis), (intake, found(diagnosis))


def test_the_complete_check_reports_what_vanished_although_a_closing_record_is_unusable(world):
    assert complete(world)["result"] == integrity.OK
    slot = nlp_answer(world)
    closing(world, intake_id="in-a")                                    # verified
    closing(world, intake_id="in-b")
    (checks_of(world) / "closing-in-b.state").write_bytes(b"not a row")
    shutil.rmtree(slot)

    receipt = complete(world)

    assert receipt["result"] == integrity.FINDINGS and len(receipt["findings"]["vanished"]) == 1, receipt["findings"]
    assert receipt["unusable_cache_files"]["moved_aside"] == ["closing-in-b.state"]
    assert not gone_of_the_coverage(closing(world, intake_id="in-c")[0])                 # reported, once
