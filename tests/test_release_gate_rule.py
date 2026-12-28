"""The release gate does not pass on skipped CSD tests (CPD-0084)."""

from types import SimpleNamespace

import pytest

import conftest as C

MISSING = "('x', 1, \"Skipped: could not import 'pyarrow': No module named 'pyarrow'\")"


def finish(suite, reports, monkeypatch, exitstatus=0):
    monkeypatch.setattr(C, "_gate_pin_skips", set())
    for nodeid, longrepr in reports:
        C.note_skip(SimpleNamespace(nodeid=nodeid, skipped=True, longrepr=longrepr))
    session = SimpleNamespace(exitstatus=exitstatus, config=SimpleNamespace(getoption=lambda _: suite))
    C.pytest_sessionfinish(session, exitstatus)
    return session.exitstatus


@pytest.mark.parametrize("nodeid", ["tests/test_csd_store.py", "tests/test_scalability_reads.py::test_x"])
def test_a_gate_run_fails_when_a_gate_test_is_skipped_for_a_missing_pin(nodeid, monkeypatch):
    assert finish(["release_gate"], [(nodeid, MISSING)], monkeypatch) == pytest.ExitCode.TESTS_FAILED


def test_other_skips_other_modules_and_other_runs_are_left_alone(monkeypatch):
    assert finish(["release_gate"], [("tests/test_csd_store.py", "this platform has no symbolic link")], monkeypatch) == 0
    assert finish(["release_gate"], [("tests/test_csd_retention.py", MISSING)], monkeypatch) == 0   # not a gate module
    assert finish(None, [("tests/test_csd_store.py", MISSING)], monkeypatch) == 0                    # the whole suite
