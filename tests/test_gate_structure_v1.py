"""The report on the tests themselves (``gate_v1.py structure``, CPD-0086): what it must notice, and what it must not take for a finding.

On an evidence of its own in memory; no process is started. The way from a real run to the report is in ``test_gate_v1.py``."""

from __future__ import annotations

import json
import sqlite3
import sys
import time
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "_gate"))
import gate_structure as GS  # noqa: E402

NOW = 1_800_000_000.0


class NoIndex:
    """No project code: the links between components have their own test."""

    def index(self, rel):
        return None


class World:
    def __init__(self, tmp: Path) -> None:
        self.root, self.folder = tmp / "repo", tmp / "gate"
        (self.root / "tests").mkdir(parents=True)
        self.folder.mkdir()
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE result (id INTEGER PRIMARY KEY, module TEXT, env TEXT, seconds REAL, counts TEXT, outcome TEXT, "
                        "reusable INTEGER, inputs BLOB)")
        self.suites: dict[str, str] = {}

    def result(self, module: str, seconds: float = 2.0, *, tests: int = 3, outcome: str = "PASS", reusable: bool = True, code: tuple = (),
               tree: bool = False, content: str = "") -> None:
        self.suites.setdefault(module, "release_gate")
        inputs = {"code": dict.fromkeys(code, "x"), "executed": [[f"tests/{module}", "<rest>"], *([c.split("::")[0], "f"] for c in code)], "files": {"data/x.json": content},
                  **({"tree": "t"} if tree else {})}
        self.db.execute("INSERT INTO result (module, env, seconds, counts, outcome, reusable, inputs) VALUES (?,?,?,?,?,?,?)",
                        (module, "e", seconds, json.dumps({"passed": tests}), outcome, int(reusable), zlib.compress(json.dumps(inputs).encode())))

    def runs(self, *rows: dict) -> None:
        with open(self.folder / "runs.jsonl", "a", encoding="utf-8") as fh:
            for i, row in enumerate(rows):
                utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW - 3600 + i))
                fh.write(json.dumps({"utc": utc, "level": "merge", "rc": 0, "seconds": 60, "ran": 4, "reused": 96, "full_because": [], "cold": 0, **row}) + "\n")

    def report(self, at: float = NOW, keep: bool = True) -> dict:
        doc = GS.report(self.root, self.folder, self.db, NoIndex(), self.suites, {"release_gate"}, ["e"], at)
        if keep:
            GS.write(self.folder, doc)
        return doc


def found(doc: dict) -> set[tuple[str, str]]:
    return {(f["kind"], f["subject"]) for f in doc["findings"]}


@pytest.fixture()
def world(tmp_path) -> World:
    w = World(tmp_path)
    for i in range(200):
        w.result(f"test_m{i:03}.py", 2.0)
    return w


def test_a_module_tied_to_the_whole_checkout_or_never_reusable_or_slow_is_named_and_others_are_not(world):
    world.result("test_whole.py", tree=True)
    world.result("test_open.py", reusable=False)
    world.result("test_long.py", 90)
    doc = world.report()
    assert found(doc) == {("WHOLE_CHECKOUT", "test_whole.py"), ("NEVER_REUSED", "test_open.py"), ("SLOW", "test_long.py")}
    assert doc["whole_checkout"] == 1 and doc["suites"]["release_gate"]["modules"] == 203


def test_a_busy_machine_slows_no_test_down_but_a_slower_test_is_found(world):
    world.result("test_long.py", 20)
    world.report()
    for i in range(200):                                                    # the same tests beside production: three times as long
        world.result(f"test_m{i:03}.py", 6.0)
    world.result("test_long.py", 60)
    doc = world.report(NOW + 86400)
    assert doc["load_factor"] == 3 and not [f for f in doc["findings"] if f["kind"] == "SLOWER"]
    world.result("test_long.py", 180, tests=3)
    doc = world.report(NOW + 2 * 86400)
    assert ("SLOWER", "test_long.py") in found(doc)


def test_a_finding_keeps_the_day_it_was_first_seen(world):
    world.result("test_whole.py", tree=True)
    first = world.report()["findings"][0]["since"]
    assert world.report(NOW + 7 * 86400)["findings"][0]["since"] == first


def test_only_a_failure_on_the_very_same_inputs_makes_a_module_unstable(world):
    world.result("test_repaired.py", outcome="FAIL", content="wrong")
    world.result("test_repaired.py", content="right")
    world.result("test_moody.py", outcome="FAIL", content="same")
    world.result("test_moody.py", content="same")
    assert {s for k, s in found(world.report()) if k == "UNSTABLE"} == {"test_moody.py"}


def test_growing_coupling_is_found(world):
    for i in range(200):
        world.result(f"test_m{i:03}.py", code=(f"src/p/a/m{i}.py::f", f"src/p/a/m{i}.py::<rest>"))
    first = world.report()
    assert first["reach"]["modules_p90"] == 1 and first["files_loaded_by_most"] == 0
    for i in range(200):                                                    # now every ten modules share a function, and all of them load one file
        world.result(f"test_m{i:03}.py", code=(f"src/p/a/m{i // 10}.py::f", "src/p/common.py::<rest>"))
    kinds = found(world.report(NOW + 86400))
    assert ("LOADED_BY_MOST", "src/p/common.py") in kinds and ("WIDER_REACH", "modules_p90") in kinds


def test_a_new_link_between_components_is_found(world, monkeypatch):
    monkeypatch.setattr(GS, "edges", lambda *_: ["storage -> paths"])
    world.report()
    monkeypatch.setattr(GS, "edges", lambda *_: ["nlp -> observatory", "storage -> paths"])
    assert ("NEW_LINK", "nlp -> observatory") in found(world.report())


def test_ordinary_merges_are_not_mixed_with_first_and_whole_runs(world):
    world.runs({"tree": "a", "seconds": 100, "in_main": False}, {"tree": "a", "seconds": 20, "in_main": True},
               {"tree": "b", "seconds": 4000, "ran": 1000, "cold": 1000, "in_main": False},
               {"tree": "c", "seconds": 3000, "ran": 900, "full_because": ["release integrity: x"], "in_main": False})
    runs = world.report()["runs"]
    assert runs["merge_runs"] == 4 and runs["ordinary"] == 2 and runs["ordinary_seconds_median"] == 60
    assert runs["cycle_seconds_median"] == 120 and runs["whole_suite"] == {"release integrity": 1}


def test_an_input_that_calls_up_many_modules_again_and_again_is_named(world):
    world.runs(*[{"why": {"file changed: config/busy.json": 40, f"code changed: src/x{i}.py::f": 30}} for i in range(6)])
    doc = world.report()
    assert {s for k, s in found(doc) if k == "OFTEN_INVALIDATED"} == {"file changed: config/busy.json"}
    assert next(f for f in doc["findings"] if f["kind"] == "OFTEN_INVALIDATED")["paths"] == ["config/busy.json"]


SAME = "def test_{n}():\n    x = {f}(1)\n    y = x + 1\n    assert y == {v}\n\n\n"


def test_repeated_tests_are_hints_only_where_the_text_means_the_same(tmp_path):
    def file(name: str, text: str) -> Path:
        path = tmp_path / name
        path.write_text(text, encoding="utf-8")
        return path

    one = file("test_one.py", "from a import work\n\n\n" + SAME.format(n="p", f="work", v=2))
    two = file("test_two.py", "from a import work\n\n\n" + SAME.format(n="q", f="work", v=2))
    other = file("test_other.py", "from b import work\n\n\n" + SAME.format(n="q", f="work", v=2))
    series = file("test_series.py", "from c import work\n\n\n" + "".join(SAME.format(n=f"s{i}", f="work", v=i) for i in range(3)))
    exact, nearly = GS.alike([one, two, other, series])
    assert exact == [["test_one.py::test_p", "test_two.py::test_q"]]
    assert nearly == [[f"test_series.py::test_s{i}" for i in range(3)]]


def test_a_session_that_touches_a_noted_file_is_told_and_no_other(world):
    world.result("test_whole.py", tree=True)
    world.report()
    world.suites["test_old.py"] = "frozen_evidence"

    def hints(*changes):
        return GS.hints(world.folder, list(changes), world.suites, {"release_gate"})

    assert len(hints("tests/test_whole.py")) == 1 and "WHOLE_CHECKOUT" in hints("tests/test_whole.py")[0]
    assert "no gate runs" in hints("tests/test_old.py")[0]
    assert hints("src/p/a.py", "tests/test_m001.py") == []


def test_the_cost_of_a_new_test_module_is_named_and_an_ordinary_one_is_not(world):
    world.report()
    narrow = {"executed": [["tests/test_new.py", "<rest>"]]}
    wide = {"executed": [[f"src/p/m{i}.py", "<rest>"] for i in range(50)]}

    def costs(inputs, seconds=1.0, earlier=None):
        return GS.new_costs(world.folder, "test_new.py", inputs, seconds, 3, earlier, seconds if earlier else None)

    assert costs(narrow) == []
    assert "after every change" in costs({**narrow, "tree": "t"})[0] and "50 project files" in costs(wide)[0] and "took 40 s" in costs(narrow, 40)[0]
    assert costs({**wide, "tree": "t"}, 40, {**wide, "tree": "t"}) == []      # nothing new about it: no word


def test_a_damaged_history_is_no_reason_to_fail(world):
    (world.folder / GS.LATEST).write_text("{", encoding="utf-8")
    (world.folder / GS.HISTORY).write_text('{"modules": {"test_m001.py": [2, 3]}}\n{"mod', encoding="utf-8")
    assert world.report()["compared_with"] == 1
