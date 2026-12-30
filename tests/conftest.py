"""Test configuration: suites and guards.

Suites
    Every ``tests/test_*.py`` belongs to exactly one manifest under ``tests/suites/`` (one file
    name per line, ``#`` comments). ``python -m pytest --suite <name> tests`` runs one suite;
    without ``--suite`` everything runs. Membership is checked by
    ``tests/test_repository_contract.py``.

Release gate
    a ``--suite release_gate`` run in which a gate test is skipped because a CSD pin (pyarrow,
    duckdb) is not installed **fails**: a skipped test guards nothing (CPD-0084). The same holds for a
    gate module in a run of ``scripts/gate_v1.py``, which starts each module by itself (CPD-0086).

Guards (autouse)
    * no network: a test that opens a socket connection to anything but a literal loopback
      address fails (AGENTS.md §7);
    * no storage root: every ``COPREPAN_*_ROOT`` is removed from the environment, so a test can
      never reach a real preservation or workspace target (AGENTS.md §15).
"""

from __future__ import annotations

import ipaddress
import os
import socket
from pathlib import Path

import pytest

SUITES_DIR = Path(__file__).parent / "suites"
SUITE_NAMES = tuple(sorted(path.stem for path in SUITES_DIR.glob("*.txt")))


# What a skip says when a CSD pin is missing (``pytest.importorskip``).
PIN_SKIPS = ("could not import 'pyarrow'", "could not import 'duckdb'")
_gate_pin_skips: set[str] = set()
# ``scripts/gate_v1.py`` starts each module in a process of its own, without ``--suite``, and names module and suite here. Taken out of
# the environment: it is not for what a test starts.
_GATE_MODULE, _, _GATE_SUITE = os.environ.pop("PROJECT_GATE_SUITE", "").partition("=")


def in_release_gate(module: str) -> bool:
    if module == _GATE_MODULE:        # the gate named it: the list is not read, so a new line in it does not run this module again
        return _GATE_SUITE == "release_gate"
    return module in suite_members("release_gate")


def failing_pin_skips(config) -> set[str]:
    """The release-gate modules whose pin skips fail this run: all of them under ``--suite release_gate``; in a run of the gate
    the module of the process."""
    if "release_gate" in (config.getoption("--suite") or ()):
        return _gate_pin_skips
    return _gate_pin_skips & {_GATE_MODULE}


def note_skip(report) -> None:
    """Remember a release-gate module that skipped something for a missing pin."""
    module = Path(report.nodeid.split("::", 1)[0]).name
    if report.skipped and any(p in str(report.longrepr) for p in PIN_SKIPS) and in_release_gate(module):
        _gate_pin_skips.add(module)


def pytest_collectreport(report):
    note_skip(report)          # a module that is skipped as a whole


def pytest_runtest_logreport(report):
    note_skip(report)          # a single test


def pytest_sessionfinish(session, exitstatus):
    # a module that is skipped as a whole leaves a run of its own with "no tests collected"
    if failing_pin_skips(session.config) and exitstatus in (pytest.ExitCode.OK, pytest.ExitCode.NO_TESTS_COLLECTED):
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    skips = failing_pin_skips(config)
    if skips:
        terminalreporter.write_line(
            f"RELEASE GATE NOT PASSED: tests skipped for missing CSD pins in {', '.join(sorted(skips))}; "
            "run the gate with the CSD interpreter (config/stack/csd-requirements.txt)", red=True)


class NetworkAccessInTest(RuntimeError):
    """A test tried to reach the network."""


def suite_members(name: str) -> list[str]:
    members = []
    for line in (SUITES_DIR / f"{name}.txt").read_text(encoding="utf-8").splitlines():
        entry = line.split("#", 1)[0].strip()
        if entry:
            members.append(entry)
    return members


def pytest_addoption(parser):
    parser.addoption(
        "--suite",
        action="append",
        choices=SUITE_NAMES,
        default=None,
        help="run only the named suite (repeatable); see tests/suites/",
    )


def pytest_collection_modifyitems(config, items):
    wanted = config.getoption("--suite")
    if not wanted:
        return
    members = {member for name in wanted for member in suite_members(name)}
    selected = [item for item in items if Path(str(item.fspath)).name in members]
    deselected = [item for item in items if item not in selected]
    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = selected


def is_loopback(address) -> bool:
    """Whether a socket address is a literal loopback address. Names are never resolved here:
    ``localhost`` is refused, because what a name resolves to is not this guard's to trust.
    """
    host = address[0] if isinstance(address, tuple) and address else None
    if not isinstance(host, str):
        return False
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Refuse every connection that leaves this machine.

    A connection to a literal loopback address is allowed, so that a test can exercise the real
    HTTP stack against a server it started itself (AGENTS.md §7). Everything else — any name, any
    non-loopback address — raises before a packet is sent.
    """
    real_connect, real_connect_ex = socket.socket.connect, socket.socket.connect_ex
    real_create_connection = socket.create_connection

    def refuse(address):
        raise NetworkAccessInTest(
            f"tests must not touch the network (tried {address!r}); only a literal loopback "
            "address of a server the test started is allowed (AGENTS.md §7)"
        )

    def connect(self, address):
        return real_connect(self, address) if is_loopback(address) else refuse(address)

    def connect_ex(self, address):
        return real_connect_ex(self, address) if is_loopback(address) else refuse(address)

    def create_connection(address, *args, **kwargs):
        return real_create_connection(address, *args, **kwargs) if is_loopback(address) else refuse(address)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "create_connection", create_connection)


@pytest.fixture(autouse=True)
def no_storage_roots(monkeypatch):
    for name in list(os.environ):
        if name.startswith("COPREPAN_") and name.endswith("_ROOT"):
            monkeypatch.delenv(name)
