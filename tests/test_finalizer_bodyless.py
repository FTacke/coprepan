"""The finalizer and the packs without a body (offline, loopback outlet only).

In ``in7-20261218-24h`` two packs held only ``FETCH_FAILED`` answers. Such a pack has no body, so it is never promoted to the preservation root,
and the finalizer used to fail for it (``NotPreserved``). It now counts them in ``bodyless`` -- but only a pack that really holds no body:
a pack whose body is missing from the share, a pack that is sealed and pending, a damaged pack and a pack whose index cannot be read are
problems, never "body-less".

Each test builds a real /3 intake with the Bench, finalizes it once (PASS), adds packs of the plan's outlet to the same workspace under a run
that belongs to the intake, and finalizes again.
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from coprepan import acquisition, core_pipeline as C, intake as I, pack
from coprepan.acquisition import RecordedExchange
from test_canary_findings import OUTLET, WWW
from test_intake_interleaved import PAGE, T0, Bench, plan_of, sites  # noqa: F401  (sites: the fixture)
from test_quarter_intake import serve

DETAIL = "preservation_readback_and_fixity"
RAW = "every_answer_is_raw_preserved"


def got(receipt):
    return {c["check"]: c for c in receipt["verification"]["checks"]}


def fetched(url, at, n):
    return RecordedExchange(requested_url=url, fetch_started_at=at, fetch_finished_at=at + timedelta(seconds=1), status=200,
                            response_headers=(("Content-Type", "text/html; charset=utf-8"),), body=PAGE.format(n=n).encode("utf-8"),
                            channel_id=f"{OUTLET}:ch:rss_001")


def failed(url, at):
    return RecordedExchange(requested_url=url, fetch_started_at=at, fetch_finished_at=at + timedelta(seconds=1), status=None,
                            response_headers=(), body=None, failure_reason="timeout", channel_id=f"{OUTLET}:ch:rss_001")


@pytest.fixture
def intake(tmp_path, sites):  # noqa: F811
    first, second = sites
    serve(first, WWW, "a", [("/a1", T0 + timedelta(minutes=1)), ("/a2", T0 + timedelta(minutes=2))])
    serve(second, "www.otro-ejemplo.test", "b", [])
    bench = Bench(tmp_path, first, second, plan_of())
    bench.run()
    receipt = I.finalize(bench.plan, bench.state_dir, bench.environment)
    assert receipt["verification"]["status"] == "PASS", receipt["verification"]["checks"]
    return bench


def add_pack(bench, exchanges, tag, *, seal="pending", at=None):
    """One sealed pack of the intake's outlet, under a run the intake owns; returns its id (``seal``: pending | preserved)."""
    at = at or T0 + timedelta(hours=1)
    run = C.recorded_replay_run(at, [OUTLET], {"bodyless": tag})
    result = C.acquire_recorded(bench.workspace, bench.environment.registry, run, OUTLET, exchanges)
    acquisition.close_run(bench.workspace.root, run, finished_at=at, status="COMPLETED", counts={}, pack_ids=[], errors=[])
    state = I.read_state(bench.state_dir)
    state["run_ids"] = [*state["run_ids"], run.run_id]
    I.write_state(bench.state_dir, state)
    (identifier,) = result["open_pack_ids"]
    if seal == "preserved":
        C.preserve_pack(bench.workspace, identifier, preservation_root=bench.environment.preservation_root, now=at)
    else:
        C._seal_and_mark_pending(bench.workspace, identifier, at)
    return identifier


def refinalize(bench):
    return I.finalize(bench.plan, bench.state_dir, bench.environment)


def failing(receipt):
    return {name for name, c in got(receipt).items() if c["status"] == "FAIL"}


def test_a_pack_of_only_failed_answers_is_counted_as_bodyless_and_the_finalization_passes(intake):
    identifier = add_pack(intake, [failed(f"{WWW}/x1", T0 + timedelta(hours=1)), failed(f"{WWW}/x2", T0 + timedelta(hours=1, minutes=1))], "only-failed")
    assert not list(intake.root.rglob(f"*{identifier}*"))                                  # never promoted
    receipt = refinalize(intake)
    assert receipt["verification"]["status"] == "PASS", receipt["verification"]["checks"]
    detail = got(receipt)[DETAIL]
    assert detail["status"] == "PASS" and " 1 packs without a body" in detail["detail"] and "all verify" in detail["detail"]


def test_a_mixed_pack_preserved_to_the_root_passes_and_only_its_fetched_body_is_verified(intake):
    before = int(got(refinalize(intake))[DETAIL]["detail"].split(" bodies")[0])
    identifier = add_pack(intake, [fetched(f"{WWW}/m1", T0 + timedelta(hours=1), 91), failed(f"{WWW}/m2", T0 + timedelta(hours=1, minutes=1))],
                          "mixed", seal="preserved")
    assert list(intake.root.rglob(f"*{identifier}*"))                                      # promoted: it has a body
    receipt = refinalize(intake)
    assert receipt["verification"]["status"] == "PASS", receipt["verification"]["checks"]
    detail = got(receipt)[DETAIL]["detail"]
    assert int(detail.split(" bodies")[0]) == before + 1                                  # the failed answer is not a body
    assert " 0 packs without a body" in detail and "all verify" in detail
    assert got(receipt)["raw_preserved_matches_verified_bytes"]["status"] == "PASS"


def test_a_mixed_pack_sealed_and_pending_but_not_promoted_fails_and_is_never_taken_for_bodyless(intake):
    identifier = add_pack(intake, [fetched(f"{WWW}/p1", T0 + timedelta(hours=1), 92), failed(f"{WWW}/p2", T0 + timedelta(hours=1, minutes=1))], "pending")
    receipt = refinalize(intake)
    assert receipt["verification"]["status"] == "FAIL"
    assert RAW in failing(receipt)
    assert " 0 packs without a body" in got(receipt)[DETAIL]["detail"]                    # it holds a body: a problem, not a body-less pack
    assert identifier in got(receipt)[DETAIL]["detail"] and got(receipt)[DETAIL]["status"] == "FAIL"


def test_a_pack_whose_body_master_is_gone_from_the_share_fails_and_is_not_bodyless(intake):
    identifier = add_pack(intake, [fetched(f"{WWW}/g1", T0 + timedelta(hours=1), 93)], "gone", seal="preserved")
    masters = [p for p in intake.root.rglob("*") if p.is_file() and identifier in p.name]
    assert masters
    for path in masters:                                                                   # the master and its manifest, as a share that lost them
        path.unlink()
    receipt = refinalize(intake)
    assert receipt["verification"]["status"] == "FAIL"
    detail = got(receipt)[DETAIL]
    assert detail["status"] == "FAIL" and identifier in detail["detail"] and " 0 packs without a body" in detail["detail"]


def damage(path):
    data = bytearray(path.read_bytes())
    for k in range(len(data) // 2, min(len(data), len(data) // 2 + 16)):
        data[k] ^= 0xFF
    path.write_bytes(bytes(data))


def test_a_damaged_pack_of_only_failed_answers_is_never_passed_silently_as_bodyless(intake):
    identifier = add_pack(intake, [failed(f"{WWW}/d1", T0 + timedelta(hours=1)), failed(f"{WWW}/d2", T0 + timedelta(hours=1, minutes=1))], "damaged")
    (warc,) = [p for p in intake.workspace.packs.glob(f"{identifier}*.warc.gz")]
    damage(warc)
    try:
        receipt = refinalize(intake)
    except (pack.PackError, OSError) as error:        # as loud as it gets: the finalization does not complete (today: PackTornTail while reading the records)
        assert identifier in str(error)
        return
    assert receipt["verification"]["status"] == "FAIL", receipt["verification"]["checks"]


def test_a_pack_whose_index_cannot_be_read_is_a_problem_and_not_bodyless(intake):
    identifier = add_pack(intake, [failed(f"{WWW}/i1", T0 + timedelta(hours=1))], "no-index")
    indexes = [p for p in intake.workspace.packs.glob(f"{identifier}*") if not p.name.endswith(".warc.gz") and p.is_file()]
    assert indexes, sorted(p.name for p in intake.workspace.packs.glob(f"{identifier}*"))
    for path in indexes:
        path.unlink()
    assert I._holds_no_body(intake.workspace, identifier) is False
    receipt = refinalize(intake)
    assert receipt["verification"]["status"] == "FAIL"
    assert " 0 packs without a body" in got(receipt)[DETAIL]["detail"]
