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


@pytest.mark.parametrize("module,suite,exitstatus,fails", [
    ("test_csd_store.py", "release_gate", 0, True),                  # a single test is skipped
    ("test_csd_store.py", "release_gate", 5, True),                  # the module as a whole: its process collected no test
    ("test_csd_retention.py", "foundation_contract", 5, False),      # not a gate module
])
def test_a_run_of_the_gate_tool_fails_without_the_suite_option(module, suite, exitstatus, fails, monkeypatch):
    """``scripts/gate_v1.py`` starts every module by itself, without ``--suite`` (CPD-0086; night audit 30.12., d-4)."""
    monkeypatch.setattr(C, "_GATE_MODULE", module)
    monkeypatch.setattr(C, "_GATE_SUITE", suite)
    got = finish(None, [(f"tests/{module}", MISSING)], monkeypatch, exitstatus)
    assert got == (pytest.ExitCode.TESTS_FAILED if fails else exitstatus)
