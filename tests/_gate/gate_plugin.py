"""Pytest plugin of the gate runner: one process and one result file for each test module, with everything the module depended on.

Loaded only by ``scripts/gate_v1.py`` (``-p gate_plugin`` with ``tests/_gate`` on PYTHONPATH, ``PROJECT_GATE_OUT`` and ``PROJECT_GATE_MODULE``
set). Observation begins when this file is loaded, before ``conftest.py``: whatever the process does belongs to its one module, also what is
read or computed once and kept for later. It selects nothing, skips nothing and changes no outcome."""

from __future__ import annotations

import json
import os
import time
from collections import Counter
from pathlib import Path

import pytest

import gate_trace as GT

OUT, MODULE = os.environ.get("PROJECT_GATE_OUT"), os.environ.get("PROJECT_GATE_MODULE")
ROOT = Path.cwd().resolve()
_STARTED = time.perf_counter()
_COUNTS: Counter = Counter()
_FAILED: list[str] = []
_COLLECTED: dict[str, int] = {"items": 0, "finished": 0}
_TRACER, _RECORD = None, GT.Record()


def _begin() -> None:
    global _TRACER
    ctx = Path(MODULE).stem
    folder = Path(OUT) / "children"
    folder.mkdir(parents=True, exist_ok=True)
    os.environ[GT.ENV_DIR], os.environ[GT.ENV_ROOT], os.environ[GT.ENV_CTX] = str(folder), str(ROOT), ctx
    child = str(Path(__file__).resolve().parent / "child")
    os.environ["PYTHONPATH"] = os.pathsep.join([child, *[p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p and Path(p).name != "_gate"]])
    _TRACER = GT.Tracer(ROOT)
    _TRACER.current = _RECORD
    _TRACER.start()


if OUT and MODULE and os.environ.get("PROJECT_GATE_TRACE", "1") == "1":
    _begin()


def pytest_configure(config):
    """A ``sitecustomize`` of the project's own (``tests/_sentinel``, if it has one) stays the first of every child (it runs this one)."""
    if _TRACER is not None:
        paths = os.environ.get("PYTHONPATH", "").split(os.pathsep)
        os.environ["PYTHONPATH"] = os.pathsep.join(sorted(paths, key=lambda p: Path(p).name != "_sentinel"))


def _count(what: str, node: str | None = None) -> None:
    _COUNTS[what] += 1
    if node and what in ("failed", "error"):
        _FAILED.append(node)


def pytest_runtest_logreport(report):
    if report.when == "call":
        _count(report.outcome if not hasattr(report, "wasxfail") else "xfailed" if report.skipped else "xpassed", report.nodeid)
    elif report.failed:
        _count("error", report.nodeid)
    elif report.skipped and report.when == "setup":
        _count("skipped")


def pytest_runtest_logfinish(nodeid, location):
    _COLLECTED["finished"] += 1


def pytest_collectreport(report):
    if report.failed:
        _count("error", report.nodeid or "collection")
    elif report.skipped and str(report.nodeid).endswith(".py"):
        _count("skipped")


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    if not (OUT and MODULE):
        return
    if _TRACER is not None:
        _TRACER.stop()
        try:
            GT.collect_children(Path(OUT) / "children", Path(MODULE).stem, _RECORD)
        except Exception:  # noqa: BLE001
            _RECORD.flag("INCOMPLETE", "the records of child processes could not be read")
    items, code = len(getattr(session, "items", ())), int(session.exitstatus)
    if items != _COLLECTED["finished"]:                                    # stopped on the way: what did not run is no pass
        _count("error", f"tests/{MODULE}: {items - _COLLECTED['finished']} of {items} test(s) did not run")
    elif code not in (0, 5) and not _FAILED:
        _count("error", f"tests/{MODULE}: exit code {code} without a failed test")
    body = {"module": MODULE, "counts": dict(_COUNTS), "failed": _FAILED, "seconds": round(time.perf_counter() - _STARTED, 3),
            "traced": _TRACER is not None, **_RECORD.plain()}
    path = Path(OUT) / f"{MODULE}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(body), encoding="utf-8")
    os.replace(tmp, path)
