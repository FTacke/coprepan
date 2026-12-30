"""The gate runner (CPD-0086) on a small repository of its own: it must run everything a change can affect, and may reuse only what it cannot.

Every scenario here is one that selected or reused wrongly would let a regression through: a constant two imports away, a file read as data, a
file that appears in a listed folder, a file that is deleted, code that only a child process runs, a test that failed last time, a broken
import, a change of the test infrastructure."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests" / "_gate"), str(ROOT / "scripts")]
import gate_index as GI  # noqa: E402

pytestmark = pytest.mark.skipif(sys.version_info < (3, 12), reason="sys.monitoring needs Python 3.12")

FILES = {
    ".gitignore": "__pycache__/\n",
    "src/pkg/__init__.py": "",
    "src/pkg/limits.py": "BASE = 2\nLIMIT = BASE * 5\nUNUSED = 1\n",
    "src/pkg/a.py": '"""Text."""\nfrom .limits import LIMIT\n\n\ndef under(n):\n    return n < LIMIT\n\n\ndef other(n):\n    return n\n',
    "src/pkg/b.py": "import json\nfrom pathlib import Path\n\nROOT = Path(__file__).resolve().parents[2]\n\n\ndef read():\n"
                    "    return json.loads((ROOT / 'data' / 'x.json').read_text(encoding='utf-8'))\n\n\n"
                    "def names():\n    return sorted(p.name for p in (ROOT / 'data' / 'many').iterdir())\n\n\n"
                    "def switch():\n    return (ROOT / 'data' / 'switch_on').exists()\n",
    "src/pkg/late.py": "def value():\n    return 7\n",
    "scripts/child.py": "import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))\n"
                        "from pkg import late\nprint(late.value())\n",
    "data/x.json": '{"v": 1}\n',
    "data/many/one.txt": "1\n",
    "docs/note.md": "note\n",
    "tests/conftest.py": "import sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))\n",
    "tests/test_const.py": "from pkg import a\n\n\ndef test_it():\n    assert a.under(9) and not a.under(10)\n",
    "tests/test_data.py": "from pkg import b\n\n\ndef test_it():\n    assert b.read()['v'] >= 1\n",
    "tests/test_listing.py": "from pkg import b\n\n\ndef test_it():\n    assert 'one.txt' in b.names()\n",
    "tests/test_exists.py": "from pkg import b\n\n\ndef test_it():\n    assert b.switch() is False\n",
    "tests/test_child.py": "import subprocess, sys\nfrom pathlib import Path\n\n\ndef test_it():\n"
                           "    script = Path(__file__).resolve().parents[1] / 'scripts' / 'child.py'\n"
                           "    assert subprocess.run([sys.executable, str(script)], capture_output=True, text=True).stdout.strip() == '7'\n",
    "tests/test_git.py": "import subprocess\nfrom pathlib import Path\n\n\ndef test_it():\n"
                         "    out = subprocess.run(['git', 'ls-files', 'docs'], cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True).stdout\n"
                         "    assert 'note.md' in out\n",
    "tests/test_lost_child.py": "import subprocess, sys\nfrom pathlib import Path\n\n\ndef test_it():\n"
                                "    script = Path(__file__).resolve().parents[1] / 'scripts' / 'child.py'\n"
                                "    assert subprocess.run([sys.executable, '-I', str(script)], capture_output=True, text=True).stdout.strip() == '7'\n",
    "scripts/slow.py": "import sys, time\nfrom pathlib import Path\nroot = Path(__file__).resolve().parents[1]\nsys.path.insert(0, str(root / 'src'))\n"
                       "from pkg import killed\nprint(killed.value(), (root / 'data' / 'killed.txt').read_text(), flush=True)\ntime.sleep(60)\n",
    "src/pkg/killed.py": "def value():\n    return 1\n\n\ndef unused():\n    return 2\n",
    "data/killed.txt": "seen",
    "data/raw.txt": "a\nb\n",
    "data/text.txt": "a\nb\n",
    "tests/test_killed_child.py": "import subprocess, sys\nfrom pathlib import Path\n\n\ndef test_it():\n"
                                  "    script = Path(__file__).resolve().parents[1] / 'scripts' / 'slow.py'\n"
                                  "    p = subprocess.Popen([sys.executable, str(script)], stdout=subprocess.PIPE, text=True)\n"
                                  "    line = p.stdout.readline()\n    p.kill()\n    p.communicate()\n    assert line.strip() == '1 seen'\n",
    "tests/test_bytes.py": "from pathlib import Path\n\n\ndef test_it():\n"
                           "    assert (Path(__file__).resolve().parents[1] / 'data' / 'raw.txt').read_bytes().split() == [b'a', b'b']\n",
    "tests/test_text.py": "from pathlib import Path\n\n\ndef test_it():\n"
                          "    assert (Path(__file__).resolve().parents[1] / 'data' / 'text.txt').read_text() == 'a\\nb\\n'\n",
    "tests/test_always.py": "def test_it():\n    assert True\n",
    "tests/suites/release_gate.txt": "test_const.py\ntest_data.py\ntest_listing.py\ntest_exists.py\ntest_child.py\ntest_git.py\ntest_lost_child.py\ntest_killed_child.py\n"
                                            "test_bytes.py\ntest_text.py\ntest_always.py\n",
}
LOST = "test_lost_child.py"                                              # its child leaves no record: any change of the checkout runs it
ALL = {"test_const.py", "test_data.py", "test_listing.py", "test_exists.py", "test_child.py", "test_git.py", "test_always.py",
       "test_killed_child.py", "test_bytes.py", "test_text.py", LOST}


class Repo:
    def __init__(self, folder: Path) -> None:
        self.root, self.evidence = folder / "repo", folder / "evidence"
        for rel, text in FILES.items():
            self.put(rel, text)
        shutil.copytree(ROOT / "tests" / "_gate", self.root / "tests" / "_gate", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / "scripts" / "gate_v1.py", self.root / "scripts" / "gate_v1.py")
        policy = json.loads((ROOT / "config" / "gate_policy_v1.json").read_text(encoding="utf-8"))
        policy.update(always=["test_always.py"], base="HEAD", project_python=None, production_suite="release_gate",
                      generated_records=["records/wave/", "docs/agent-runs/"],
                      suites={level: ["release_gate"] for level in ("dev", "merge", "full", "weekly")})
        policy["resources"].update(keep_free_commit_gib=0, least_seconds_per_worker=0.5)
        self.put("config/gate_policy_v1.json", json.dumps(policy))
        # nothing leads the runs of this repository back to the checkout they are tested in: its own copy of the runner is all they know
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("PROJECT_GATE", "COPREPAN_", "CORAPAN_", "PYTHONPATH", "PYTEST_"))}
        self.env.update(PROJECT_GATE_EVIDENCE=str(self.evidence), PROJECT_GATE_TEMP=str(folder), PYTHONDONTWRITEBYTECODE="1",
                        TEMP=str(folder), TMP=str(folder), TMPDIR=str(folder))      # the logs a red run keeps go away with the test
        self.git("init", "-q", "-b", "main")
        self.commit("start")

    def put(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def edit(self, rel: str, old: str, new: str) -> None:
        text = (self.root / rel).read_text(encoding="utf-8")
        assert old in text
        self.put(rel, text.replace(old, new))

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "core.autocrlf=false", *args], cwd=self.root,
                       check=True, capture_output=True)

    def commit(self, text: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", text)

    def gate(self, level: str = "merge", *args: str) -> dict:
        report = self.evidence.parent / "report.json"
        done = subprocess.run([sys.executable, "scripts/gate_v1.py", level, "--json", str(report), "--jobs", "2", *args], cwd=self.root,
                              env=self.env, capture_output=True, text=True, timeout=300)
        assert report.is_file(), done.stdout[-2000:] + done.stderr[-2000:]
        out = json.loads(report.read_text(encoding="utf-8"))
        report.unlink()
        out["ran"], out["text"] = set(out["plan"]["run"]), done.stdout + done.stderr
        assert out["rc"] == done.returncode
        return out


@pytest.fixture(scope="module")
def base(tmp_path_factory) -> Repo:
    repo = Repo(tmp_path_factory.mktemp("gate"))
    first = repo.gate("merge")
    assert first["rc"] == 0 and first["ran"] == ALL, first["text"]
    return repo


@pytest.fixture()
def repo(base) -> Repo:
    yield base
    base.git("reset", "-q", "--hard", "HEAD")
    base.git("clean", "-q", "-fd")


def test_an_unchanged_checkout_runs_the_critical_checks_only(repo):
    got = repo.gate()
    assert got["rc"] == 0 and got["ran"] == {"test_always.py"}, got["text"]


@pytest.mark.parametrize("rel,old,new", [
    ("src/pkg/a.py", '"""Text."""', '"""Another text."""'),
    ("src/pkg/a.py", "def other(n):\n    return n", "def other(n):\n    return n + 1"),
    ("src/pkg/limits.py", "UNUSED = 1", "UNUSED = 2\nNEW = 3"),
    ("docs/note.md", "note", "another note"),
])
def test_a_change_no_test_depends_on_runs_nothing_further(repo, rel, old, new):
    repo.edit(rel, old, new)
    got = repo.gate()
    assert got["ran"] == {"test_always.py", LOST}, got["plan"]["run"]


@pytest.mark.parametrize("rel,old,new,must_run,fails", [
    ("src/pkg/a.py", "n < LIMIT", "n <= LIMIT", "test_const.py", True),
    ("src/pkg/limits.py", "BASE = 2", "BASE = 3", "test_const.py", True),                     # a constant behind a constant behind an import
    ("data/x.json", '"v": 1', '"v": 0', "test_data.py", True),                              # a file read as data
    ("src/pkg/late.py", "return 7", "return 8", "test_child.py", True),                      # code only a child process runs
    ("tests/test_const.py", "a.under(9)", "a.under(8)", "test_const.py", False),
])
def test_a_change_a_test_depends_on_runs_it_and_only_what_it_affects(repo, rel, old, new, must_run, fails):
    repo.edit(rel, old, new)
    got = repo.gate()
    assert got["ran"] == {"test_always.py", LOST, must_run}, got["plan"]["run"]
    assert got["rc"] == (1 if fails else 0), got["text"]
    if fails:                                                                # a failure is never reused away: unchanged, it runs and fails again
        again = repo.gate()
        assert must_run in again["ran"] and again["rc"] == 1


@pytest.mark.parametrize("rel,old,new,fails", [
    ("src/pkg/killed.py", "return 1", "return 3", True),                    # a function the child ran before it was killed
    ("data/killed.txt", "seen", "other", True),                             # a file it read
])
def test_what_a_killed_child_saw_counts(repo, rel, old, new, fails):
    repo.edit(rel, old, new)
    got = repo.gate()
    assert "test_killed_child.py" in got["ran"] and (got["rc"] == 1) is fails, got["text"]


def test_what_a_killed_child_did_not_see_does_not_count(repo):
    repo.edit("src/pkg/killed.py", "return 2", "return 4")
    got = repo.gate()
    assert got["rc"] == 0 and got["ran"] == {"test_always.py", LOST}, got["text"]


def test_line_ends_count_for_a_reader_of_bytes_only(repo):
    """A checkout with CRLF and one with LF hold the same text; a reader of bytes sees two."""
    for rel in ("data/raw.txt", "data/text.txt", "data/x.json", "src/pkg/a.py", "src/pkg/limits.py", "tests/test_const.py", "tests/test_text.py"):
        repo.put(rel, (repo.root / rel).read_text(encoding="utf-8").replace("\n", "\r\n"))
    got = repo.gate()
    assert got["rc"] == 0 and got["ran"] - {LOST} == {"test_always.py", "test_bytes.py"}, got["text"]
    repo.put("data/text.txt", "a\r\nc\r\n")                                 # and another content is another content
    got = repo.gate()
    assert got["rc"] == 1 and "test_text.py" in got["ran"], got["text"]


def test_the_local_settings_file_is_no_input(repo):
    """The workstation settings of a checkout are no input of a test, and their content must not appear in the evidence."""
    repo.put(".env", "SECRET_KEY=abc\n")
    got = repo.gate()
    assert "test_const.py" not in got["ran"] and got["rc"] == 0, got["text"]


def test_a_new_file_in_a_listed_folder_and_a_file_whose_absence_was_seen_count(repo):
    repo.put("data/many/two.txt", "2\n")
    repo.put("data/switch_on", "")
    got = repo.gate()
    assert got["ran"] == {"test_always.py", LOST, "test_listing.py", "test_exists.py"}, got["plan"]["run"]
    assert got["rc"] == 1 and "test_exists.py" in str(got["result"]["failures"])


def test_a_deleted_module_and_a_deleted_data_file_count(repo):
    (repo.root / "data" / "x.json").unlink()
    (repo.root / "docs" / "note.md").rename(repo.root / "docs" / "renamed.md")
    repo.git("add", "-A")
    got = repo.gate()
    assert got["ran"] == {"test_always.py", LOST, "test_data.py", "test_git.py"}, got["plan"]["run"]
    assert got["rc"] == 1


def test_a_removed_name_is_found_without_running_a_test(repo):
    repo.edit("src/pkg/a.py", "def other(n):\n    return n\n", "")
    repo.put("src/pkg/user.py", "from .a import other\n")
    got = repo.gate()
    assert got["rc"] == 1 and any("src/pkg/user.py" in p for p in got["plan"]["problems"]), got["text"]


def test_a_work_folder_with_read_only_files_is_removed(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import gate_v1 as G
    kept = tmp_path / "other.txt"
    kept.write_text("x", encoding="utf-8")
    sealed = tmp_path / "work" / "deep" / "sealed.txt"
    sealed.parent.mkdir(parents=True)
    sealed.write_text("x", encoding="utf-8")
    sealed.chmod(0o444)
    G.drop(tmp_path / "work")
    G.drop(tmp_path / "work")                                              # nothing there: no error
    assert not (tmp_path / "work").exists() and kept.exists()


def test_a_shell_probe_and_a_clone_between_other_places_do_not_tie_a_test_to_the_checkout(tmp_path):
    import gate_trace as GT

    def flags(line, cwd=None):
        rec = GT.Record()
        GT.Tracer(ROOT)._child(rec, line, cwd or str(ROOT))
        return rec.flags, rec.queries

    there = str(tmp_path / "a"), str(tmp_path / "b")
    for line in ('"/opt/a folder/bash.exe" -c "echo ok"', 'bash -c "echo $((1+1))"', 'bash -c "echo $BASH_VERSION; uname -s"',
                 f'git -c core.longpaths=true clone --quiet --shared "{there[0]}" "{there[1]}"'):
        assert flags(line) == (set(), set()), line
    for line in ('bash -c "echo ok; cat AGENTS.md"', 'bash -c "echo $(<AGENTS.md)"', 'bash -c "echo $(ls)"', 'bash -c "echo ok" run.sh', "bash run.sh",
                 f'git clone . "{there[1]}"', f'git clone "{ROOT}" "{there[1]}"', "git commit -m x"):
        assert "TREE" in flags(line)[0], line
    assert flags("git merge-base --is-ancestor a HEAD") == (set(), {(".", "merge-base", "--is-ancestor", "a", "HEAD")})


def test_a_script_of_the_checkout_counts_with_everything_it_reaches(tmp_path):
    import gate_trace as GT

    root = tmp_path / "repo"
    for rel, text in {"scripts/run.sh": '#!/bin/bash\nsource "$(dirname "$0")/lib.sh"\nbash "$X/../jobs/other.sh"\n', "scripts/lib.sh": "f() { :; }\n",
                      "scripts/jobs/other.sh": "cat values.json\n", "config/values.json": "{}\n", "scripts/alone.sh": "python -I tool.py\n",
                      "src/not_named.py": "x = 1\n", "scripts/check.js": "let a\n"}.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8", newline="\n")
    for words in (["init", "-q"], ["add", "-A"]):
        subprocess.run(["git", *words], cwd=root, check=True, capture_output=True)
    tracer = GT.Tracer(root)
    outside, place = str(tmp_path), root.as_posix()

    def seen(line, cwd=outside, env=None):
        rec = GT.Record()
        tracer._child(rec, line, cwd, {} if env is None else env)
        return "TREE" in rec.flags, rec.text, rec.dirs, rec.children

    everything = {"scripts/run.sh", "scripts/lib.sh", "scripts/jobs/other.sh", "config/values.json"}
    unix = "/" + place[0].lower() + place[2:] if place[1:2] == ":" else place
    for line in (f'bash "{place}/scripts/run.sh" 1 2', *([] if " " in place else [f"bash {place}/scripts/run.sh"]), f'bash -c "source \\"{unix}/scripts/run.sh\\"; f"'):
        assert seen(line) == (False, everything, {"scripts", "scripts/jobs"}, 0), line
    assert seen("bash -c \"cd /tmp && echo x\"") == (False, set(), set(), 0)            # nothing leads to the checkout
    for args in ((f'bash "{place}/scripts/run.sh"', place), (f'bash -c "ls {place}/scripts"',), (f'bash -c "cd {unix} && ls"',),
                 (f'bash "{place}/scripts/alone.sh"',), ("bash run.sh", outside, {"HERE": place}), (f'bash -c "cat {place}/scripts/*.sh"',),
                 (f"node -e \"require('{place}/scripts/gone.js')\"",)):
        assert seen(*args)[0], args
    # only the syntax is looked at: the named file, wherever it was started
    assert seen(f'node --check "{place}/scripts/check.js"', place) == (False, {"scripts/check.js"}, set(), 0)
    assert seen(f'bash -n "{place}/scripts/run.sh"', place) == (False, {"scripts/run.sh"}, set(), 0)
    # a Python child that nothing leads to the checkout is not one of its children; every other one has to report
    assert seen("python -I tool.py", outside, {"A": "b"})[3] == 0
    assert [seen("python -I tool.py", *a)[3] for a in ((place,), (outside, {"A": place}), (outside, {"PYTHONPATH": place + "/tests"}))] == [1, 1, 1]
    assert seen(f"python -I {place}/scripts/tool.py", outside, {"A": "b"})[3] == 1
    assert [seen(f'python -c "{code}"', place)[3] for code in ("import time; time.sleep(20)", "pass", "import time, a; time.sleep(20)")] == [0, 0, 1]
    # a script outside that uses the standard library only and asks for no variable stands alone, whatever the environment says
    for text, counts in (("import sys, json\nprint(1)\n", 0), ("import os\n", 1), ("import coprepan\n", 1), (f"x = '{place}/a'\n", 1)):
        (tmp_path / "own.py").write_text(text, encoding="utf-8")
        assert seen("python own.py", outside, {"A": place})[3] == counts, text
    # a browser, a media file by its full or relative name, a list of processes, a new repository elsewhere; and what does look at the checkout
    (root / "clip.mp3").write_text("x", encoding="utf-8")
    for line, tree in (("ffmpeg -y -f lavfi -i sine=frequency=440:duration=8 -c:a flac /x/a.flac", False), ("ffmpeg -i clip.mp3 /x/a.flac", False),
                       (f"git init -q {outside}/other", False), ('powershell -NoProfile -Command "Get-CimInstance Win32_Process | Select-Object Id"', False),
                       ('powershell -Command "Get-Content AGENTS.md"', False), ("cmd /c dir", True), ("cmd /c type clip.mp3", True),
                       ('powershell -Command "Get-Content clip.mp3"', True), ("powershell -File scripts/x.ps1", False), ("git rev-parse HEAD:clip.mp3", False),
                       (f"git worktree add {outside}/w", True)):
        assert seen(line, place)[0] is tree, line
    # a page's own code reaches what it requires; one that reads files is looked through as any script
    for text, tree in (("const a = 'state.json';\n", False), ("const fs = require('fs'); fs.readFileSync(`data/${name}.json`)\n", True)):
        (root / "scripts" / "check.js").write_text(text, encoding="utf-8")
        assert GT.Tracer(root)._reachable(("scripts/check.js",), set(), set()) is not tree, text
    # a sister folder whose name begins in the same way is another place
    assert not seen(f'bash -c "ls {place}_workspace"')[0]


@pytest.mark.skipif(os.name != "nt", reason="short names are a matter of Windows")
def test_the_tests_get_a_temporary_folder_without_a_blank(repo, tmp_path):
    folder = tmp_path / "Some User"
    folder.mkdir()
    repo.put("tests/test_place.py", "import os, tempfile\n\n\ndef test_it(tmp_path):\n    places = [tempfile.gettempdir(), os.environ['TMP'], os.environ['TEMP']]\n"
                                    "    assert len(set(places)) == 1 and ' ' not in places[0], places\n")
    repo.edit("tests/suites/release_gate.txt", "test_const.py\n", "test_const.py\ntest_place.py\n")
    repo.env, before = {**repo.env, **dict.fromkeys(("TEMP", "TMP", "TMPDIR", "PROJECT_GATE_TEMP"), str(folder))}, repo.env
    try:
        got = repo.gate("dev", "test_place.py")
    finally:
        repo.env = before
    import gate_v1 as G
    if " " in str(G.without_blanks(folder)):
        pytest.skip("this disk keeps no short names")
    assert got["rc"] == 0 and "test_place.py" in got["ran"], got["text"]


def test_the_tests_write_beside_the_checkout_and_what_a_killed_run_left_goes_after_two_days(repo):
    import gate_v1 as G

    place = repo.root.parent / "gt"
    repo.edit("config/gate_policy_v1.json", '"../../gt"', '"../gt"')
    old, fresh, other = place / "gold1", place / "gnew1", place / "notes"
    for folder in (old, fresh, other):
        folder.mkdir(parents=True)
    for folder in (old, other):
        os.utime(folder, (1_600_000_000, 1_600_000_000))
    repo.put("tests/test_place.py", "import tempfile\nfrom pathlib import Path\n\n\ndef test_it(tmp_path):\n"
                                    "    assert {Path(tempfile.gettempdir()).parents[1].name, tmp_path.parents[2].name} == {'gt'}, tmp_path\n")
    repo.edit("tests/suites/release_gate.txt", "test_const.py\n", "test_const.py\ntest_place.py\n")
    before, repo.env = repo.env, {k: v for k, v in repo.env.items() if k != "PROJECT_GATE_TEMP"}
    try:
        got = repo.gate("dev", "test_place.py")
    finally:
        repo.env = before
    assert got["rc"] == 0 and "test_place.py" in got["ran"], got["text"]
    assert sorted(p.name for p in place.iterdir()) == ["gnew1", "notes"], "the run's own folder and the old one are gone, nothing else"
    assert G.temporary_dir({}) is None or os.environ.get("PROJECT_GATE_TEMP")


def test_answers_that_cannot_change_are_not_asked_again():
    sha = "4190ca0bb61bb02f08b439d25aac05b848b15457"
    for words in (("cat-file", "blob", sha), ("cat-file", "-p", sha + ":a/b.py"), ("show", sha[:9] + ":a.json"), ("archive", "--format=tar", sha[:9], "src")):
        assert GI.fixed_answer((".", *words)), words
    for words in (("cat-file", "--filters", ":a.json"), ("show", "HEAD:a.json"), ("show", ":a.json"), ("ls-files", "-z"), ("log", sha), ("ls-tree", "main"),
                  ("diff", sha), ("merge-base", "--is-ancestor", sha, "HEAD"), ("show", sha[:9] + ":a", "HEAD:b"), ("cat-file", "blob", "HEAD")):
        assert not GI.fixed_answer((".", *words)), words


SEARCHES = [(".", "grep", "-l", "-z", "-F", "-e", "needle", "--", "src/", "data/"),
            (".", "grep", "-l", "-z", "-a", "-E", "-i", "-e", "nee[d]le", "--"),
            (".", "grep", "--untracked", "--no-exclude-standard", "-l", "-z", "-F", "-e", "needle", "-e", "other", "--",
             ":(glob,icase)**/*.txt", ":(exclude,glob)**/deep/**"),
            (".", "grep", "--untracked", "-l", "-F", "-e", "needle", "--", "data/*.txt"),
            (".", "grep", "-h", "-o", "-a", "-E", "--untracked", "--no-exclude-standard", "-e", "needle[0-9]+", "--", "data/*.txt"),
            (".", "grep", "-n", "needle", "--", "src")]


def test_a_repeated_search_answers_what_a_new_one_answers(tmp_path):
    """Every way in which the files of a search can change, one after the other: the kept answer, brought up to date, is the answer of a search
    from the beginning -- and what that finds is what git itself finds."""
    root, store = tmp_path / "r", tmp_path / "e" / "index_v1.pickle"

    def git(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "core.autocrlf=false", *args], cwd=root,
                              check=args[0] != "grep", capture_output=True).stdout

    def put(rel, text):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(text.encode("utf-8"))

    def unseen_edit(rel, text):
        """Same size, same time stamp: neither git's status nor any other look at the time shows it."""
        at = os.stat(root / rel)
        assert len(text.encode("utf-8")) == at.st_size
        put(rel, text)
        os.utime(root / rel, ns=(at.st_atime_ns, at.st_mtime_ns))

    root.mkdir()
    git("init", "-q", "-b", "main")
    put(".gitignore", "*.local.txt\n")
    for rel, text in {"src/a.py": "x = 'needle'\n", "src/b.py": "x = 'nothin'\n", "data/one.txt": "needle1\n", "data/deep/two.txt": "needle2\n",
                      "docs/n.md": "Needle\n"}.items():
        put(rel, text)
    git("add", "-A")
    git("commit", "-q", "-m", "1")
    first = git("rev-parse", "HEAD").decode().strip()
    steps = [
        ("nothing", lambda: None),
        ("an edit", lambda: put("src/b.py", "x = 'needle' + 'more'\n")),
        ("a commit", lambda: (git("add", "-A"), git("commit", "-q", "-m", "2"))),
        ("an untracked file", lambda: put("data/new.txt", "needle3\n")),
        ("an ignored file", lambda: put("data/x.local.txt", "needle4 other\n")),
        ("its next content", lambda: put("data/x.local.txt", "gone\n")),
        ("a deleted file", lambda: (root / "data/one.txt").unlink()),
        ("a staged file", lambda: (put("data/staged.txt", "needle5\n"), git("add", "data/staged.txt"))),
        ("a change of the work tree after it", lambda: put("data/staged.txt", "nothing\n")),
        ("a move", lambda: (git("add", "-A"), git("commit", "-q", "-m", "3"), git("mv", "src/a.py", "src/c.py"))),
        ("an edit no time stamp shows", lambda: unseen_edit("src/c.py", "x = 'noodle'\n")),
        ("an older commit", lambda: (git("reset", "-q", "--hard", first), git("clean", "-q", "-fdx"))),
        ("a rewritten history", lambda: (put("src/a.py", "x = 'needle9'\n"), git("add", "-A"), git("commit", "-q", "--amend", "-m", "4"))),
    ]
    seen = set()
    for what, step in steps:
        step()
        kept = GI.Tree(root, store)
        files = [str(f.relative_to(root)).replace("\\", "/") for f in root.rglob("*.py")]
        kept.preload(files)
        now = {q: kept.query(q) for q in SEARCHES}
        found = {q: kept._sweeps[q]["found"] for q in SEARCHES if "-l" in q}
        kept.save()
        kept.close()
        fresh = GI.Tree(root)
        assert now == {q: fresh.query(q) for q in SEARCHES}, what
        fresh.close()
        for q, names in found.items():
            assert names == {n for n in git(*q[1:]).decode().replace("\n", "\0").split("\0") if n}, (what, q)
        seen.add(tuple(now.values()))
    assert len(seen) == 9                                                 # the steps do change the answers; four lead back to an earlier one


def test_only_a_search_that_depends_on_its_files_alone_is_kept():
    for q in SEARCHES:
        assert GI.sweep_of(q) is not None, q
    for q in [(".", "grep", "-l", "x", "HEAD", "--", "src"), (".", "grep", "--cached", "-l", "x", "--", "src"), ("sub", "grep", "-l", "x", "--", "src"),
              (".", "grep", "-l", "x"), (".", "grep", "-f", "patterns", "--", "src"), (".", "ls-files", "--", "src"), (".", "grep", "-c", "x", "--", "src")]:
        assert GI.sweep_of(q) is None, q


def test_known_code_is_compared_again_when_a_file_of_it_changes_and_a_module_that_would_replace_it_is_watched(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    for rel, text in {"scripts/helper.py": "A = 1\n", "tests/test_x.py": "import helper\n\n\ndef test_x():\n    assert helper.A\n"}.items():
        (tmp_path / rel).parent.mkdir(exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8")
    files = ["scripts/helper.py", "tests/test_x.py"]
    states = [GI.Tree(tmp_path).code_state(files)]
    assert GI.Tree(tmp_path).code_state(files) == states[0]
    (tmp_path / "scripts/helper.py").write_text("A = 2\n", encoding="utf-8")
    assert GI.Tree(tmp_path).code_state(files) != states[0]
    assert {"src/helper.py", "scripts/helper/__init__.py"} <= set(GI.Tree(tmp_path).replacements("scripts/helper.py"))


def test_a_long_run_stores_its_results_on_the_way_and_adds_them_up(repo, monkeypatch):
    """An interrupted run loses only what ran since the last time; the sum of the parts is the result of the run."""
    whole = repo.gate("weekly")
    ids = {m: i for m, i in sqlite3.connect(repo.evidence / "evidence_v1.sqlite").execute("SELECT module, MAX(id) FROM result GROUP BY module")}
    repo.env["PROJECT_GATE_KEEP_EVERY"] = "0"
    try:
        parts = repo.gate("weekly")
    finally:
        del repo.env["PROJECT_GATE_KEEP_EVERY"]
    for key in ("passed", "failed", "skipped", "failures", "not_executed", "checkout_changed"):
        assert parts["result"][key] == whole["result"][key], key
    assert len(parts["result"]["slowest"]) == len(whole["result"]["slowest"]) and parts["rc"] == whole["rc"] == 0
    rows = sqlite3.connect(repo.evidence / "evidence_v1.sqlite").execute("SELECT module, COUNT(*) FROM result WHERE id > ? GROUP BY module",
                                                                         (max(ids.values()),)).fetchall()
    assert rows and all(n == 1 for _, n in rows) and {m for m, _ in rows} == parts["ran"]


def test_a_release_takes_over_only_what_passed_on_this_very_checkout(repo):
    """``full``: a repetition on the same checkout runs what cannot be proven, and one changed letter anywhere runs everything."""
    first = repo.gate("weekly")
    assert first["rc"] == 0 and first["ran"] == ALL and not first["plan"]["reused"]
    again = repo.gate("full")
    assert again["rc"] == 0 and "test_always.py" in again["ran"] and again["plan"]["reused"], again["text"]
    assert again["ran"] | set(again["plan"]["reused"]) == ALL and not again["ran"] & set(again["plan"]["reused"])
    assert repo.gate("weekly")["ran"] == ALL                                 # the weekly run takes over nothing
    repo.put("src/pkg/nobody_reads_this.txt", "x\n")                         # a merge would reuse nearly everything here
    try:
        assert repo.gate("full")["ran"] == ALL
    finally:
        (repo.root / "src/pkg/nobody_reads_this.txt").unlink()


def test_the_folder_of_an_installation_is_no_change_of_the_listing(tmp_path):
    """The main checkout is installed and holds src/<project>.egg-info, a worktree is not: every module that looks into src ran twice."""
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    before = GI.Tree(tmp_path).listing("src")
    (tmp_path / "src" / "pkg.egg-info").mkdir()
    assert GI.Tree(tmp_path).listing("src") == before
    (tmp_path / "src" / "pkg2").mkdir()
    assert GI.Tree(tmp_path).listing("src") != before


def test_what_does_not_count_for_a_release(monkeypatch):
    import gate_v1 as G

    monkeypatch.setattr(G, "machine_key", lambda: "machine")
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    row = {"outcome": "PASS", "reusable": True, "utc": now, "counts": {"passed": 3}}
    inputs = {"whole": ["state", "machine"]}
    assert G.release_objection(row, inputs, "state") is None
    for other in ({"outcome": "FAIL"}, {"reusable": False}, {"counts": {"passed": 3, "skipped": 1}},
                  {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 8 * 86400))}):
        assert G.release_objection({**row, **other}, inputs, "state"), other
    for seen in ({}, {"whole": ["other", "machine"]}, {"whole": ["state", "other"]}, {**inputs, "tree": "state"}):
        assert G.release_objection(row, seen, "state"), seen


def test_answers_are_compared_with_those_before_the_run_however_often_results_are_stored(tmp_path):
    answers = iter(("before", "after", "after"))
    tree = GI.Tree(tmp_path)
    tree.query = lambda q: tree._query.setdefault(q, None) or tree._query.__setitem__(q, next(answers)) or tree._query[q]
    q = (".", "ls-files")
    tree.query(q)
    assert tree.ask_again([q], quiet=False) == {q}
    assert tree.ask_again([q], quiet=False) == {q}                          # a module that ran before the change, stored later


def test_an_input_that_changes_during_the_run_makes_the_result_useless(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import gate_v1 as G
    monkeypatch.setattr(G, "ROOT", tmp_path)
    (tmp_path / "many").mkdir()
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    start = max((tmp_path / n).stat().st_mtime_ns for n in ("many", "a.txt"))
    inputs = {"files": {}, "text": {"a.txt": "0"}, "code": {}, "stats": {"flag": "ABSENT"}, "dirs": {"many": "0"}, "queries": [[[".", "ls-files"], "0:1"]]}
    assert G.changed_since(inputs, start, set()) is None
    assert "flag" in G.changed_since(inputs, start, {"flag"})
    assert "ls-files" in G.changed_since(inputs, start, set(), {(".", "ls-files")})
    time.sleep(0.05)
    (tmp_path / "a.txt").write_text("y", encoding="utf-8")
    assert "a.txt" in G.changed_since(inputs, start, set())
    (tmp_path / "many" / "new.txt").write_text("x", encoding="utf-8")
    assert "many" in G.changed_since({**inputs, "text": {}}, start, set())


def test_a_folder_beside_the_checkout_counts_with_its_content_only_for_a_test_that_lists_it(tmp_path, monkeypatch):
    """2026-12-29: pytest asks of the folder that holds all worktrees whether it is a file; every result then depended on its listing, and
    opening or closing any worktree ran all 1,135 modules."""
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import gate_trace as GT
    import gate_v1 as G
    beside = tmp_path / "panhispanic_media_corpora" / "worktrees"
    (beside / "own" / "tests").mkdir(parents=True)
    tracer = GT.Tracer(beside / "own")
    tracer.current = GT.Record()
    place = beside.as_posix()
    tracer.rel(beside)
    assert tracer.current.outside == {place} and G.outside(place) == "dir"
    tracer.active = True
    tracer._audit("os.listdir", (str(beside),))
    assert tracer.current.outside == {place, place + "/*"}
    was, start = {p: G.outside(p) for p in tracer.current.outside}, G.last_touched(beside)
    empty = {"files": {}, "text": {}, "code": {}, "stats": {}, "dirs": {}, "queries": []}
    assert G.changed_since({**empty, "outside": was}, start, set()) is None
    time.sleep(0.05)
    (beside / "another").mkdir()
    G.outside.cache_clear()                                                # as in the next run
    assert G.outside(place) == was[place] and G.outside(place + "/*") != was[place + "/*"]
    assert G.changed_since({**empty, "outside": {place: "dir"}}, start, set()) is None
    assert place in G.changed_since({**empty, "outside": was}, start, set())
    assert G.outside(place + "/gone") == G.outside(place + "/gone/*") == "ABSENT"


def test_what_a_loaded_module_does_at_import_time_counts_for_a_test_that_uses_nothing_of_it(repo):
    repo.put("src/pkg/table.py", "ROWS = {}\n\n\ndef register(k, v):\n    ROWS[k] = v\n")
    repo.put("src/pkg/plug.py", "from .table import register\n\nregister('a', 1)\n\n\ndef unrelated():\n    return 1\n")
    repo.put("src/pkg/use.py", "from . import plug, table\n\n\ndef value():\n    return table.ROWS['a']\n")
    repo.put("tests/test_plug.py", "from pkg import use\n\n\ndef test_it():\n    assert use.value() == 1\n")
    repo.edit("tests/suites/release_gate.txt", "test_const.py\n", "test_const.py\ntest_plug.py\n")
    assert repo.gate()["rc"] == 0
    repo.edit("src/pkg/plug.py", "return 1", "return 2")
    assert "test_plug.py" not in repo.gate()["ran"]
    repo.edit("src/pkg/plug.py", "register('a', 1)", "register('a', 5)")
    got = repo.gate()
    assert got["rc"] == 1 and "test_plug.py" in got["ran"], got["text"]


def test_a_module_that_stops_while_it_is_loaded_is_found_although_no_selected_test_uses_it(repo):
    """The proof round of 2026-12-28: an assertion at import time in a module that others load without using it."""
    repo.put("src/pkg/unused.py", "TEXT = 'abc'\nassert TEXT.endswith('x'), 'moved'\n")
    got = repo.gate()
    assert got["rc"] == 1 and any("pkg.unused" in p and "moved" in p for p in got["plan"]["problems"]), got["text"]
    repo.put("src/pkg/unused.py", "import a_library_that_is_not_installed\n")
    assert not any("import of" in p for p in repo.gate()["plan"]["problems"])


def test_a_new_test_module_runs_and_one_in_no_suite_list_is_a_problem(repo):
    repo.put("tests/test_new.py", "def test_it():\n    assert True\n")
    assert any("test_new.py" in p for p in repo.gate("plan")["plan"]["problems"])
    repo.edit("tests/suites/release_gate.txt", "test_const.py\n", "test_const.py\ntest_new.py\n")
    got = repo.gate()
    assert got["rc"] == 0 and got["ran"] == {"test_always.py", LOST, "test_new.py"}, got["text"]


def test_the_suite_can_grow_while_a_small_change_stays_small(repo):
    """The proof for the rules on new tests (D231, 2026-12-29), on real runs: a small extension calls up its own test only, a new regression
    test runs and fails when the defect is back, a new broad dependency is named when it comes and stays in the report on the tests."""
    repo.edit("src/pkg/a.py", "def other(n):\n    return n\n", "def other(n):\n    return abs(n)\n")
    repo.put("tests/test_other.py", "from pkg import a\n\n\ndef test_it():\n    assert a.other(-1) == 1\n")
    repo.edit("tests/suites/release_gate.txt", "test_const.py\n", "test_const.py\ntest_other.py\n")
    got = repo.gate()
    assert got["rc"] == 0 and got["ran"] == {"test_always.py", LOST, "test_other.py"}, got["text"]
    assert "NOTE" not in got["text"], got["text"]                             # nothing to say about a small independent test
    repo.edit("src/pkg/a.py", "abs(n)", "n")                                  # the defect again
    got = repo.gate()
    assert got["rc"] == 1 and "test_other.py" in got["ran"] and "tests/test_other.py::test_it" in got["text"]
    repo.edit("src/pkg/a.py", "def other(n):\n    return n\n", "def other(n):\n    return abs(n)\n")
    repo.edit("tests/test_other.py", "from pkg import a\n", "import subprocess, sys\nfrom pathlib import Path\nfrom pkg import a\n")
    repo.edit("tests/test_other.py", "    assert a.other(-1) == 1\n", "    assert a.other(-1) == 1\n    subprocess.run([sys.executable, '-I', str(Path("
              "__file__).resolve().parents[1] / 'scripts' / 'child.py')], check=False)\n")
    got = repo.gate()
    assert got["rc"] == 0 and "NOTE test_other.py runs after every change from now on" in got["text"], got["text"]
    report = repo.evidence.parent / "structure.json"
    done = subprocess.run([sys.executable, "scripts/gate_v1.py", "structure", "--json", str(report)], cwd=repo.root, env=repo.env, capture_output=True,
                          text=True, timeout=300)
    doc = json.loads(report.read_text(encoding="utf-8"))
    assert done.returncode == 0 and ("WHOLE_CHECKOUT", "test_other.py") in {(f["kind"], f["subject"]) for f in doc["findings"]}, done.stdout
    assert doc["runs"]["merge_runs"] >= 3 and doc["suites"]["release_gate"]["modules"] == len(ALL) + 1
    assert "WHOLE_CHECKOUT test_other.py" in repo.gate("plan")["text"]        # the next session that touches it is told


def test_a_change_of_the_test_infrastructure_runs_the_whole_production_suite(repo):
    repo.edit("tests/conftest.py", "import sys\n", "import sys\nimport os\n")
    assert repo.gate("plan")["ran"] == ALL and repo.gate("dev")["ran"] == ALL     # it decides how every module runs, whatever the level
    repo.git("checkout", "-q", "--", "tests/conftest.py")
    repo.edit("config/gate_policy_v1.json", '"schema"', ' "schema"')              # no test looks at it: only its class asks for the whole suite
    got = repo.gate("plan")
    assert got["ran"] == ALL and got["plan"]["full_because"]
    assert "PLAN ONLY" in got["text"] and "GREEN" not in got["text"], "a plan is no result"


def test_the_result_of_a_branch_counts_on_the_merged_main(repo):
    repo.edit("src/pkg/a.py", "def other(n):\n    return n", "def other(n):\n    return -n")
    repo.edit("src/pkg/late.py", "return 7", "return 3 + 4")
    assert repo.gate()["ran"] == {"test_always.py", LOST, "test_child.py"}
    repo.git("switch", "-q", "-c", "work")
    repo.commit("work")
    repo.git("switch", "-q", "main")
    repo.put("docs/wave.md", "a commit beside the work\n")
    repo.commit("wave")
    repo.git("merge", "-q", "--no-ff", "-m", "merge", "work")
    got = repo.gate()
    assert got["rc"] == 0 and got["ran"] == {"test_always.py", LOST, "test_git.py"}, got["plan"]["run"]     # the list of docs/ did change
    release = repo.gate("full")                                              # what passed on the branch does not count for a release
    assert set(release["plan"]["reused"]) == {"test_git.py"} and release["ran"] == ALL - {"test_git.py"}, release["text"]
    repo.git("reset", "-q", "--hard", "HEAD~2")
    repo.git("branch", "-q", "-D", "work")


def test_the_whole_suite_runs_once_for_each_state_of_the_change_classes(repo):
    repo.edit("config/gate_policy_v1.json", '"schema"', ' "schema"')
    repo.commit("test infrastructure")
    first = repo.gate("merge", "--base", "HEAD~1")
    assert first["rc"] == 0 and first["ran"] == ALL and first["plan"]["full_because"], first["text"]
    again = repo.gate("merge", "--base", "HEAD~1")
    assert not again["plan"]["full_because"] and again["ran"] == {"test_always.py"}, again["text"]
    repo.edit("src/pkg/limits.py", "UNUSED = 1", "UNUSED = 2")                # the class files are the same: the rest is compared as always
    assert repo.gate("plan", "--base", "HEAD~1")["ran"] == {"test_always.py", LOST}
    repo.edit("src/pkg/a.py", "n < LIMIT", "n <= LIMIT")
    red = repo.gate("merge", "--base", "HEAD~1")
    assert red["rc"] == 1 and {"test_always.py", "test_const.py"} <= red["ran"] < ALL
    repo.edit("config/gate_policy_v1.json", '"schema"', ' "schema"')          # a class file differs from every earlier run: the whole suite again
    red = repo.gate("merge", "--base", "HEAD~1")
    assert red["rc"] == 1 and red["ran"] == ALL and red["plan"]["full_because"]
    again = repo.gate("merge", "--base", "HEAD~1")                           # the same content: what failed runs again and stays red
    assert again["rc"] == 1 and {"test_always.py", "test_const.py"} <= again["ran"] < ALL, again["plan"]["run"]
    repo.git("reset", "-q", "--hard", "HEAD~1")


def test_the_records_of_a_production_wave_run_nothing_further(repo):
    repo.gate()                                                             # a result of this very state, whatever ran before this test
    repo.put("records/wave/exp_1.yml", "run: 1\n")
    repo.put("docs/agent-runs/2026-12-28_x.md", "report\n")
    got = repo.gate()
    assert got["ran"] == {"test_always.py"}, got["plan"]["run"]


def test_a_sparse_checkout_uses_the_results_of_a_complete_one(repo):
    repo.gate()                                                             # a result of this very state, whatever ran before this test
    repo.git("sparse-checkout", "set", "--no-cone", "/*", "!/data/")
    try:
        assert not (repo.root / "data").exists()
        assert repo.gate("dev")["ran"] == set()
        repo.edit("src/pkg/a.py", "n < LIMIT", "n <= LIMIT")
        got = repo.gate("dev")
        assert got["ran"] - {LOST} == {"test_const.py"} and got["rc"] == 1, got["text"]
        repo.git("checkout", "-q", "--", "src/pkg/a.py")
        repo.put("data/switch_on", "")                                      # a file where the complete checkout has none
        assert "test_exists.py" in repo.gate("dev")["ran"]
    finally:
        shutil.rmtree(repo.root / "data", ignore_errors=True)
        repo.git("sparse-checkout", "disable")


def test_the_project_conftest_fails_a_pin_skip_in_a_gate_run_and_a_new_test_module_runs_alone(repo):
    """The real ``tests/conftest.py`` in the small repository. It holds the guard of CPD-0084 although the gate starts every module by itself,
    without ``--suite`` (night audit of 2026-12-30, d-4); and a new line in a suite list runs nothing but the new module."""
    repo.put("tests/conftest.py", (ROOT / "tests" / "conftest.py").read_text(encoding="utf-8")
             + "\nimport sys\nsys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))\n")
    assert repo.gate()["rc"] == 0
    repo.put("tests/test_new.py", "def test_it():\n    assert True\n")
    repo.edit("tests/suites/release_gate.txt", "test_const.py\n", "test_const.py\ntest_new.py\n")
    got = repo.gate()
    assert got["rc"] == 0 and got["ran"] == {"test_always.py", LOST, "test_new.py"}, got["plan"]["run"]
    skip = "pytest.skip(\"could not import 'pyarrow': No module named 'pyarrow'\""
    repo.put("tests/test_whole_skip.py", f"import pytest\n\n{skip}, allow_module_level=True)\n")
    repo.put("tests/test_one_skip.py", f"import pytest\n\n\ndef test_it():\n    {skip})\n")
    repo.edit("tests/suites/release_gate.txt", "test_const.py\n", "test_const.py\ntest_whole_skip.py\ntest_one_skip.py\n")
    got = repo.gate()
    failed = {f.split(":")[0].removeprefix("tests/") for f in got["result"]["failures"]}
    assert got["rc"] == 1 and failed == {"test_whole_skip.py", "test_one_skip.py"}, got["text"]


def test_damaged_evidence_only_means_that_everything_runs(repo):
    repo.evidence.joinpath("evidence_v1.sqlite").write_bytes(b"not a database, but long enough to be read as one" * 50)
    got = repo.gate()
    assert got["rc"] == 0 and got["ran"] == ALL
    assert repo.gate()["ran"] == {"test_always.py"}


TESTS = "from pkg.§ import f\n\n\ndef test_it():\n    assert f() == 1\n"
#: name -> (files, test, edit). Each was a miss of the first gate (independent review of 2026-12-29): the test fails after the edit
MISSED = {
    "star": ({"src/pkg/§.py": "from .§_c import *\ndef f():\n    return LIMIT\n", "src/pkg/§_c.py": "LIMIT = 1\n"}, TESTS, ("src/pkg/§_c.py", "1", "2")),
    "other_name": ({"src/pkg/§.py": "from math import floor as r\ndef f():\n    return r(1.5)\n"}, TESTS, ("src/pkg/§.py", "floor", "ceil")),
    "reexported": ({"src/pkg/§.py": "from . import §_c\n", "src/pkg/§_c.py": "LIMIT = 1\n"},
                   "from pkg import § as m\n\n\ndef test_it():\n    assert m.§_c.LIMIT == 1\n", ("src/pkg/§_c.py", "1", "2")),
    "elsewhere": ({"tools/§.py": "LIMIT = 1\n"}, "import runpy\nfrom pathlib import Path\nR = Path(__file__).resolve().parents[1]\n\n\ndef test_it():\n"
                  "    assert runpy.run_path(str(R / 'tools/§.py'))['LIMIT'] == 1\n", ("tools/§.py", "1", "2")),
    "order": ({"src/pkg/§.py": "A = []\nB = len(A) + 1\nA.append(1)\ndef f():\n    return B\n"}, TESTS,
              ("src/pkg/§.py", "B = len(A) + 1\nA.append(1)\n", "A.append(1)\nB = len(A) + 1\n")),
    "signature": ({"src/pkg/§.py": "def g(a, b=1):\n    return a\n"}, "import inspect\nfrom pkg import § as m\n\n\ndef test_it():\n"
                  "    assert list(inspect.signature(m.g).parameters) == ['a', 'b']\n", ("src/pkg/§.py", "b=1", "c=1")),
    "copied": ({"data/§/a.txt": "one"}, "import shutil\nfrom pathlib import Path\nR = Path(__file__).resolve().parents[1]\n\n\ndef test_it(tmp_path):\n"
               "    shutil.copytree(R / 'data/§', tmp_path / 'c')\n    assert (tmp_path / 'c/a.txt').read_text() == 'one'\n", ("data/§/a.txt", "one", "two")),
    "size": ({"data/§.txt": "a"}, "import os\nfrom pathlib import Path\nR = Path(__file__).resolve().parents[1]\n\n\ndef test_it():\n"
             "    assert os.path.getsize(R / 'data/§.txt') == 1\n", ("data/§.txt", "a", "abc")),
    "shell": ({"data/§.txt": "one"}, "import os\nfrom pathlib import Path\nR = Path(__file__).resolve().parents[1]\n\n\ndef test_it(monkeypatch):\n"
              "    monkeypatch.chdir(R)\n    assert os.system('git grep --untracked -q one -- data/§.txt') == 0\n", ("data/§.txt", "one", "two")),
    "cached_a": ({"src/pkg/§.py": "import functools\ndef c():\n    return 1\n@functools.cache\ndef f():\n    return c()\n"}, TESTS.replace("==", ">="), None),
    "cached_b": ({}, TESTS.replace("§", "cached_a"), ("src/pkg/cached_a.py", "return 1", "return 2")),      # one filled the cache, the other used it
}


def test_the_misses_of_the_first_gate_are_selected(repo):
    for name, (files, test, _) in MISSED.items():
        for rel, text in {**files, f"tests/test_{name}.py": test}.items():
            repo.put(rel.replace("§", name), text.replace("§", name))
    repo.edit("tests/suites/release_gate.txt", "test_const.py\n", "test_const.py\n" + "".join(f"test_{n}.py\n" for n in MISSED))
    first = repo.gate("merge")
    assert first["rc"] == 0 and {f"test_{n}.py" for n in MISSED} <= first["ran"], first["text"]
    assert not {f"test_{n}.py" for n in MISSED} & repo.gate("plan")["ran"]
    for name, (_, _, edit) in MISSED.items():
        if edit:
            repo.edit(*(x.replace("§", name) for x in edit))
    got = repo.gate("merge")
    failed = {f.split("::")[0].removeprefix("tests/") for f in got["result"]["failures"]}
    assert failed == {f"test_{n}.py" for n in MISSED if n != "cached_a"}, got["text"]


def test_a_renamed_module_a_shared_helper_a_skip_that_ends_and_a_hidden_module_are_selected(repo):
    """Night audit of 2026-12-30: the change classes the cases above did not hold. Every one of these tests fails after its change."""
    names = ("renamed", "helper", "skipping", "hidden")
    repo.put("src/pkg/renamed.py", "def f():\n    return 1\n")
    repo.put("tests/test_renamed.py", TESTS.replace("§", "renamed"))
    repo.put("tests/shared_help.py", "import json\nfrom pathlib import Path\n\n\ndef wanted():\n"
             "    return json.loads((Path(__file__).parent / 'fixtures' / 'wanted.json').read_text())['v']\n")
    repo.put("tests/fixtures/wanted.json", '{"v": 1}')
    repo.put("tests/test_helper.py", "from shared_help import wanted\n\n\ndef test_it():\n    assert wanted() == 1\n")
    repo.put("tests/test_skipping.py", "import pytest\nfrom pathlib import Path\nP = Path(__file__).resolve().parents[1] / 'data' / 'later.txt'\n\n\n"
             "@pytest.mark.skipif(not P.exists(), reason='no data')\ndef test_it():\n    assert P.read_text() == 'right'\n")
    repo.put("src/pkg/hidden.py", "def f():\n    return 1\n")
    repo.put("tests/test_hidden.py", TESTS.replace("§", "hidden"))
    repo.edit("tests/suites/release_gate.txt", "test_const.py\n", "test_const.py\n" + "".join(f"test_{n}.py\n" for n in names))
    first = repo.gate()
    assert first["rc"] == 0 and first["result"]["skipped"] == 1 and " 1 skipped" in first["text"], first["text"]
    assert not {f"test_{n}.py" for n in names} & repo.gate("plan")["ran"]
    (repo.root / "src/pkg/renamed.py").rename(repo.root / "src/pkg/renamed_to.py")
    repo.put("tests/fixtures/wanted.json", '{"v": 2}')
    repo.put("data/later.txt", "wrong")
    repo.put("src/pkg/hidden/__init__.py", "def f():\n    return 2\n")          # a package goes before a module of the same name
    got = repo.gate()
    failed = {f.split("::")[0].split(":")[0].removeprefix("tests/") for f in got["result"]["failures"]}
    assert got["rc"] == 1 and failed == {f"test_{n}.py" for n in names}, got["text"]


def test_a_module_that_breaks_off_harms_only_itself_and_is_no_pass(repo):
    """A stopped session once left the modules beside it with a PASS they never earned."""
    repo.put("tests/test_const.py", "import pytest\nfrom pkg import a\n\n\ndef test_it():\n    pytest.exit('stop')\n\n\ndef test_not_reached():\n    assert False\n")
    repo.put("tests/test_text.py", "import not_there_at_all\n")
    repo.edit("src/pkg/late.py", "return 7", "return 8")
    got = repo.gate()
    failed = {f.split("::")[0].split(":")[0] for f in got["result"]["failures"]}
    assert got["rc"] == 1 and failed == {"tests/test_const.py", "tests/test_text.py", "tests/test_child.py", "tests/" + LOST}, got["text"]
    assert {"test_const.py", "test_text.py", "test_child.py"} <= repo.gate("plan")["ran"]


def test_a_test_module_in_a_subfolder_is_a_problem(repo):
    repo.put("tests/deep/test_below.py", "def test_it():\n    assert False\n")
    got = repo.gate("plan")
    assert got["rc"] == 1 and any("test_below.py" in p for p in got["plan"]["problems"])


def test_settings_of_the_caller_do_not_reach_a_test(repo, monkeypatch):
    repo.put("tests/test_const.py", "import os\n\n\ndef test_it():\n    assert 'COPREPAN_X_ROOT' not in os.environ and 'COPREPAN_X' not in os.environ\n")
    monkeypatch.setitem(repo.env, "COPREPAN_X", "1")
    monkeypatch.setitem(repo.env, "COPREPAN_X_ROOT", "1")
    assert repo.gate("dev")["rc"] == 0


def test_a_file_moved_into_place_with_an_old_time_stamp_is_seen_as_touched(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import gate_v1 as G
    (tmp_path / "new.txt").write_text("x", encoding="utf-8")
    os.utime(tmp_path / "new.txt", (1_000_000_000, 1_000_000_000))
    time.sleep(0.05)
    before = time.time_ns()
    time.sleep(0.05)
    os.replace(tmp_path / "new.txt", tmp_path / "file.txt")
    assert (tmp_path / "file.txt").stat().st_mtime_ns < before < G.last_touched(tmp_path / "file.txt") and G.last_touched(tmp_path / "gone") == 0


def test_two_definitions_of_one_name_and_an_unparsable_file_are_never_equal_to_the_former(tmp_path):
    for rel, text in {"src/m.py": "def f():\n    return 1\n"}.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8")
    was = GI.Tree(tmp_path).closure([("src/m.py", "f")])
    (tmp_path / "src/m.py").write_text("def f():\n    return 1\n\n\ndef f():\n    return 2\n", encoding="utf-8")
    assert GI.Tree(tmp_path).closure([("src/m.py", "f")]) != was
    (tmp_path / "src/m.py").write_text("def f(:\n", encoding="utf-8")
    assert GI.Tree(tmp_path).closure([("src/m.py", "f")]) != was


def test_every_declared_change_class_names_files_that_exist():
    """A renamed module must not silently leave the class that asks for the whole production suite."""
    policy = json.loads((ROOT / "config" / "gate_policy_v1.json").read_text(encoding="utf-8"))
    empty = [p for row in policy["whole_production_suite"] for p in row["paths"] if p != "pytest.ini" and not any(ROOT.glob(p))]
    assert empty == [] and all(row["why"] for row in policy["whole_production_suite"])


@pytest.mark.skipif(os.name != "nt", reason="Windows priority classes")
@pytest.mark.parametrize("short,wanted", [(False, ["64", "1"]), (True, ["16384", "2"])])
def test_a_run_gives_way_to_production_with_everything_it_starts(short, wanted):
    """Lowest processor class and low disk priority, in the run and in what it starts; a short run below normal with ordinary disk priority."""
    read = ("import ctypes as c; k=c.WinDLL('kernel32'); n=c.WinDLL('ntdll'); k.GetCurrentProcess.restype=c.c_void_p; "
            "k.GetPriorityClass.argtypes=[c.c_void_p]; n.NtQueryInformationProcess.argtypes=[c.c_void_p,c.c_ulong,c.c_void_p,c.c_ulong,c.c_void_p]; "
            "v=c.c_ulong(9); n.NtQueryInformationProcess(k.GetCurrentProcess(),33,c.byref(v),4,None); print(k.GetPriorityClass(k.GetCurrentProcess()), v.value)")
    code = f"import subprocess, sys; import gate_v1 as G; assert G.give_way({short}); subprocess.run([sys.executable, '-c', {read!r}])"
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([os.environ.get("PYTHONPATH", ""), str(ROOT / "scripts")])}
    normal = 0x00000020 if os.name == "nt" else 0                             # not the class of the run this test itself belongs to
    done = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=120, creationflags=normal)
    if short and done.stdout.split()[1:] == ["1"]:
        pytest.skip("this test runs with low disk priority itself, and a process cannot be told apart from that")
    assert done.stdout.split() == wanted, done.stdout + done.stderr


def test_the_record_of_a_child_is_not_written_with_a_replaced_os_write(tmp_path, monkeypatch):
    """A crash test replaces ``os.write`` to stop its child half way through a write; the tracer's own lines must not reach it."""
    import gate_trace as GT

    record = GT.NotedRecord(str(tmp_path / "record.jsonl"))
    monkeypatch.setattr(os, "write", lambda *a: (_ for _ in ()).throw(AssertionError("the replaced write was used")))
    record.files.add("src/x.py")
    monkeypatch.undo()
    assert "src/x.py" in (tmp_path / "record.jsonl").read_text(encoding="utf-8")
