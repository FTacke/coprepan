#!/usr/bin/env python
"""The one entry point for test runs before a merge, on ``main``, weekly and before a release (CPD-0086).

    python scripts/gate_v1.py plan                       # what would run now, and why (runs nothing)
    python scripts/gate_v1.py dev [tests/test_x.py ...]  # while working: only what your change can have affected
    python scripts/gate_v1.py merge                      # before and after a merge: critical checks + everything affected
    python scripts/gate_v1.py full                       # before a release: the whole production suite; see release_objection()
    python scripts/gate_v1.py weekly                     # production suite + component qualification, nothing reused
    python scripts/gate_v1.py structure                  # how the tests develop: cost, coupling, what became worse (runs no test)

How the scope is found: every run records which functions each test module executed and which files it read (``tests/_gate``). A module whose
recorded inputs are all unchanged, in the same environment, has a valid earlier PASS and is not run again -- on a branch, on an integration
branch or on ``main``. Everything else runs. ``config/gate_policy_v1.json`` names the checks that always run and the changes that always
need the whole production suite. Without a usable record the module runs; nothing is ever assumed to be fine.

Evidence lies in the git folder of the main checkout (``.git/project-gate/evidence_v1.sqlite``); a lost or damaged file only means that
everything runs once.
Exit codes: 0 green, 1 a test failed or was not executed, 2 the run itself failed, 5 nothing could be decided (a usage error)."""

from __future__ import annotations

import argparse
import ast
import ctypes
import fnmatch
import functools
import hashlib
import json
import os
import shutil
import stat
import sqlite3
import subprocess
import sys
import tempfile
import time
import zlib
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "_gate"))

import gate_index as GI  # noqa: E402
import gate_structure as GS  # noqa: E402

SCHEMA = "project-gate-evidence/v1"
POLICY = ROOT / "config" / "gate_policy_v1.json"
KEEP_PER_MODULE = 20
KEEP_OTHER_ENVIRONMENTS = 14                                              # days
RELEASE_REUSE_DAYS = 7                                                    # as long as the weekly complete run reaches back
KEEP_EVERY = float(os.environ.get("PROJECT_GATE_KEEP_EVERY", 300))              # seconds
IDLE, BELOW_NORMAL = 0x00000040, 0x00004000
NO_WINDOW = 0x08000000


# --- environment -------------------------------------------------------------------------------------------------------------------------

def policy() -> dict[str, Any]:
    return json.loads(POLICY.read_text(encoding="utf-8"))


def git(*args: str, root: Path = ROOT) -> str:
    done = subprocess.run(["git", "--no-optional-locks", *args], cwd=root, capture_output=True, creationflags=NO_WINDOW if os.name == "nt" else 0)
    if done.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout.decode("utf-8", "replace")


def evidence_dir(pol: dict[str, Any]) -> Path:
    override = os.environ.get("PROJECT_GATE_EVIDENCE")
    if override:
        return Path(override)
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()).parent      # the main checkout
    return (common / pol["evidence_beside_main_checkout"]).resolve()


def temporary_dir(pol: dict[str, Any]) -> Path | None:
    """Where the tests write. On the disk of the checkout, under a short name: with the folder on the external disk production works on, the same
    complete run took 70 minutes instead of 22 (29.12.2026). ``None``: the machine's own temporary folder. Folders of runs that were ended from
    outside go after two days; the folder holds nothing else."""
    override = os.environ.get("PROJECT_GATE_TEMP")
    if override or not pol.get("temporary_beside_main_checkout"):
        return Path(override) if override else None
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()).parent      # the main checkout
    folder = (common / pol["temporary_beside_main_checkout"]).resolve()
    try:
        folder.mkdir(exist_ok=True)
        for left in folder.glob("g*"):
            if time.time() - left.stat().st_mtime > 2 * 86400:
                drop(left)
    except OSError:
        return None if not folder.is_dir() else folder
    return folder


def left_out() -> dict[str, str]:
    """``path -> blob`` of every tracked file a sparse checkout leaves out; empty in a complete one."""
    out = {}
    for row in git("ls-files", "-t", "-s", "-z").split("\0"):
        if row.startswith("S "):
            meta, _, path = row.partition("\t")
            out[path] = meta.split()[2]
    return out


def environment_key(complete: bool) -> str:
    from importlib.metadata import distributions

    dists = sorted({f"{d.metadata['Name']}=={d.version}".lower() for d in distributions() if d.metadata["Name"]})
    body = "\n".join([sys.version, sys.platform, f"complete={complete}", f"index={GI.INDEX_VERSION}", *dists])
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


@functools.cache
def machine_key() -> str:
    """The programs outside Python that the tests start, and the version of the operating system."""
    import platform

    body = [platform.platform(), platform.version(), platform.machine()]
    for program in ("git", "ffmpeg", "ffprobe", "bash", "Rscript"):
        path = shutil.which(program)
        try:
            at = os.stat(path) if path else None
        except OSError:
            at = None
        body.append(f"{program}={path}:{at.st_size}:{at.st_mtime_ns}" if at else f"{program}=ABSENT")
    return hashlib.sha256("\n".join(body).encode("utf-8")).hexdigest()[:16]


def release_objection(row: dict[str, Any], inputs: dict[str, Any], state: str) -> str | None:
    """Why a result does not count for the gate of a release (``full``), or None. A merge asks whether the recorded inputs of a module are
    unchanged. A release asks more: the very same checkout as a whole, the same programs, everything executed, everything observed, and not
    older than a week. A result without one of these statements does not count, and the module runs."""
    if row["outcome"] != "PASS" or not row["reusable"]:
        return "the last run did not pass, or could not be recorded completely"
    if inputs.get("whole") != [state, machine_key()]:
        return "no result of this very checkout and machine"
    if "tree" in inputs:
        return "starts programs that cannot be observed"
    if row["counts"].get("skipped"):
        return "a test was skipped"
    oldest = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - RELEASE_REUSE_DAYS * 86400))
    return f"older than {RELEASE_REUSE_DAYS} days" if row["utc"] < oldest else None


def uncommitted() -> dict[str, str]:
    """``path -> digest`` of every file that differs from HEAD, and of every untracked file that is not ignored."""
    # one question instead of two: "status" looks at the folders with several threads, "ls-files --others" with one (1 s, not 4)
    paths = {row[3:] for row in git("status", "--porcelain", "-z", "--untracked-files=all", "--no-renames").split("\0") if row}
    out = {}
    for rel in sorted(paths):
        try:
            out[rel] = GI.digest((ROOT / rel).read_bytes())
        except OSError:
            out[rel] = "-"
    return out


@functools.lru_cache(maxsize=4)
def committed_rows(commit: str) -> tuple[str, ...]:
    return tuple(r for r in git("ls-tree", "-r", "-z", commit).split("\0") if r)


def tree_state(changes: dict[str, str], pol: dict[str, Any], patterns: list[str] | None = None, but_documents: bool = False) -> str:
    """Digest of the checkout as git sees it: every committed file and every uncommitted change, without the generated records of production
    runs and the run reports (``generated_records``), which change with every submitted job. With ``patterns``: of the matching files only;
    ``but_documents``: without ``docs/`` and every Markdown file."""
    generated = tuple(pol["generated_records"])

    def counts(rel: str) -> bool:
        return not rel.startswith(generated) and (patterns is None or matches(rel, patterns)) \
            and not (but_documents and (rel.startswith("docs/") or rel.endswith(".md")))

    rows = [r for r in committed_rows(git("rev-parse", "HEAD").strip()) if counts(r.partition("\t")[2])]
    body = "\n".join(rows) + json.dumps({k: v for k, v in changes.items() if counts(k)}, sort_keys=True)
    return hashlib.sha256(body.encode("utf-8", "replace")).hexdigest()[:16]


def project_python(pol: dict[str, Any]) -> Path | None:
    """The interpreter every test runs with, or None when it is not installed. ``project_python`` in the policy is looked for beside the
    checkout and beside every folder above it (main checkout, worktrees and clones alike)."""
    rel = pol.get("project_python")
    if not rel:
        return None
    return next((folder / rel for folder in ROOT.parents if (folder / rel).is_file()), None)


def suites() -> dict[str, str]:
    out = {}
    for path in sorted((ROOT / "tests" / "suites").glob("*.txt")):
        for line in path.read_text(encoding="utf-8").splitlines():
            entry = line.split("#", 1)[0].strip()
            if entry:
                out[entry] = path.stem
    return out


# --- evidence ----------------------------------------------------------------------------------------------------------------------------

class Evidence:
    def __init__(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        self.folder = folder
        self.path = folder / "evidence_v1.sqlite"
        try:
            self._open()
        except sqlite3.DatabaseError:
            self.db.close()
            self.path.replace(self.path.with_suffix(f".damaged-{int(time.time())}"))
            self._open()

    def _open(self) -> None:
        self.db = sqlite3.connect(self.path, timeout=60)
        self.db.execute("CREATE TABLE IF NOT EXISTS result (id INTEGER PRIMARY KEY, module TEXT, env TEXT, utc TEXT, commit_sha TEXT, "
                        "outcome TEXT, seconds REAL, counts TEXT, reusable INTEGER, inputs BLOB)")
        self.db.execute("CREATE INDEX IF NOT EXISTS result_module ON result (module, env, id)")
        self.db.execute("CREATE TABLE IF NOT EXISTS same_code (result INTEGER PRIMARY KEY, state TEXT)")
        self.db.commit()

    def add(self, row: dict[str, Any]) -> None:
        blob = zlib.compress(json.dumps(row["inputs"], sort_keys=True, separators=(",", ":")).encode("utf-8"), 6)
        with self.db:
            self.db.execute("INSERT INTO result (module, env, utc, commit_sha, outcome, seconds, counts, reusable, inputs) VALUES (?,?,?,?,?,?,?,?,?)",
                            (row["module"], row["env"], row["utc"], row["commit"], row["outcome"], row["seconds"], json.dumps(row["counts"]),
                             int(row["reusable"]), blob))
            self.db.execute("DELETE FROM result WHERE module=? AND env=? AND id NOT IN (SELECT id FROM result WHERE module=? AND env=? "
                            "ORDER BY id DESC LIMIT ?)", (row["module"], row["env"], row["module"], row["env"], KEEP_PER_MODULE))

    def rows(self, module: str, envs: list[str], most: int = KEEP_PER_MODULE) -> list[dict[str, Any]]:
        cur = self.db.execute(f"SELECT utc, commit_sha, outcome, seconds, counts, reusable, inputs, id FROM result WHERE module=? AND env IN "
                              f"({','.join('?' * len(envs))}) ORDER BY id DESC LIMIT {int(most)}", (module, *envs))
        return [{"utc": r[0], "commit": r[1], "outcome": r[2], "seconds": r[3], "counts": json.loads(r[4]), "reusable": bool(r[5]),
                 "inputs": r[6], "id": r[7]} for r in cur]

    def same_code(self) -> dict[int, str]:
        """``result -> state of the code files`` for which the code of that result was compared definition by definition and found the same."""
        return dict(self.db.execute("SELECT result, state FROM same_code"))

    def add_same_code(self, rows: dict[int, str]) -> None:
        if rows:
            with self.db:
                self.db.executemany("INSERT OR REPLACE INTO same_code (result, state) VALUES (?, ?)", rows.items())
                self.db.execute("DELETE FROM same_code WHERE result NOT IN (SELECT id FROM result)")

    def forget(self, envs: list[str]) -> None:
        """Results of an environment that is no longer used can never be reused; they go after two weeks, and the file reuses their room."""
        before = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - KEEP_OTHER_ENVIRONMENTS * 86400))
        with self.db:
            self.db.execute(f"DELETE FROM result WHERE utc < ? AND env NOT IN ({','.join('?' * len(envs))})", (before, *envs))

    def durations(self) -> dict[str, float]:
        return {m: s for m, s in self.db.execute("SELECT module, AVG(seconds) FROM result GROUP BY module")}


@functools.cache
def outside(path: str) -> str:
    """State of a file or folder of a sister checkout or a workspace that a test looked at; ``folder/*``: that listed it."""
    try:
        if path.endswith("/*"):
            return "dir:" + GI.digest("\n".join(sorted(os.listdir(path[:-2]))).encode("utf-8", "replace"))
        return "dir" if os.path.isdir(path) else GI.digest(Path(path).read_bytes())
    except OSError:
        return "ABSENT"


def always_read(tree: GI.Tree) -> tuple[list[str], list[str]]:
    """(files, folders) that decide how every test module runs, whether or not the module looks at them."""
    sentinel = ROOT / "tests" / "_sentinel"
    return (["tests/conftest.py", "conftest.py", "tests/__init__.py", "__init__.py", "pyproject.toml", "pytest.ini", "tox.ini", "setup.cfg",
             *(f"tests/_sentinel/{p.relative_to(sentinel).as_posix()}" for p in sorted(sentinel.rglob("*")) if p.is_file() and p.suffix != ".pyc")],
            ["tests/_sentinel"])


def inputs_of(tree: GI.Tree, body: dict[str, Any], state: str, classes: str) -> dict[str, Any]:
    """The recorded observations of one module, bound to the digests of the present checkout."""
    test = f"tests/{body['module']}"
    executed: set[tuple[str, str]] = {(test, GI.REST)}
    for rel, qual in body["executed"]:
        if rel.endswith(".py"):
            idx = tree.index(rel)
            if idx is not None:
                executed.add((rel, GI.code_key(qual, idx)))
                executed.add((rel, GI.REST))
    code = tree.closure(executed)
    everywhere, folders = always_read(tree)
    written = set(body["writes"])
    files, text = set(body["files"]) - written, set(body["text"]) | {test, *everywhere}
    text -= files | written                                                 # read both ways: every byte counts
    seen = {f: was for f, was in body["stats"] if f not in files and f not in text and f not in written}
    for rel in {rel for rel, _ in executed}:
        for other in tree.replacements(rel):
            seen.setdefault(other, tree.exists(other))
    return {"executed": sorted(executed), "code": code, "files": {f: tree.raw(f) for f in sorted(files)},
            "text": {f: tree.text(f) for f in sorted(text)},
            "stats": {f: tree.exists(f) if tree.is_left_out(f) else was for f, was in sorted(seen.items())},
            "dirs": {d: tree.listing(d) for d in sorted({*body["dirs"], *folders})},
            "queries": [[q, tree.query(tuple(q))] for q in body["queries"]],
            "outside": {p: outside(p) for p in sorted(set(body["outside"]))}, "classes": classes,
            **({"tree": state} if "TREE" in body["flags"] else {})}


def difference(tree: GI.Tree, inputs: dict[str, Any], state: str, row: int | None = None, same: dict[int, str] | None = None,
               found: dict[int, str] | None = None) -> str | None:
    """None when every input is as recorded; else the first difference, in words. ``same``: for which state of the code files the code of a
    result (``row``) is already known to be the same; ``found`` collects the new ones."""
    for f, was in inputs["files"].items():
        if tree.raw(f) != was:
            return f"file changed: {f}"
    for f, was in inputs["text"].items():
        if tree.text(f) != was:
            return f"file changed: {f}"
    for f, was in inputs["stats"].items():
        if tree.exists(f) != was:
            return f"file appeared or vanished: {f}"
    for d, was in inputs["dirs"].items():
        if tree.listing(d) != was:
            return f"folder content changed: {d}"
    for p, was in inputs["outside"].items():
        if outside(p) != was:
            return f"file outside the checkout changed: {p}"
    for words, was in inputs["queries"]:
        if tree.query(tuple(words)) != was:
            return "answer changed: git " + " ".join(words[1:])[:80]
    code = tree.code_state({rel for rel, _ in inputs["executed"]}) if row is not None else None
    now = inputs["code"] if code is not None and same.get(row) == code else tree.closure([tuple(x) for x in inputs["executed"]])
    if now == inputs["code"] and code is not None:
        found[row] = code
    if now != inputs["code"]:
        changed = sorted(k for k in set(now) | set(inputs["code"]) if now.get(k) != inputs["code"].get(k))
        return f"code changed: {changed[0]}" + (f" and {len(changed) - 1} more" if len(changed) > 1 else "")
    if "tree" in inputs and inputs["tree"] != state:
        return "reads the whole checkout (git), and the checkout changed"
    return None


def last_touched(path: Path | str) -> int:
    """When the file or folder last changed in any way (ns); a copy that keeps an old time stamp does not hide it. 0 without the file."""
    try:
        at = os.stat(path)
    except OSError:
        return 0
    if os.name != "nt":
        return max(at.st_mtime_ns, at.st_ctime_ns)

    class Basic(ctypes.Structure):
        _fields_ = [("created", ctypes.c_longlong), ("read", ctypes.c_longlong), ("written", ctypes.c_longlong), ("changed", ctypes.c_longlong),
                    ("attributes", ctypes.c_ulong)]

    k32 = ctypes.WinDLL("kernel32")
    k32.CreateFileW.restype = ctypes.c_void_p
    k32.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p]
    k32.GetFileInformationByHandleEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = k32.CreateFileW(str(path), 0x80, 7, None, 3, 0x02000000, None)  # read attributes only, everybody may share it, folders too
    if handle in (None, ctypes.c_void_p(-1).value):
        return at.st_mtime_ns
    try:
        got = Basic()
        ok = k32.GetFileInformationByHandleEx(handle, 0, ctypes.byref(got), ctypes.sizeof(got))
    finally:
        k32.CloseHandle(handle)
    return max(at.st_mtime_ns, (got.changed - 116444736000000000) * 100) if ok else at.st_mtime_ns


def changed_since(inputs: dict[str, Any], t: int, changed: set[str], new_answers: set[tuple[str, ...]] = frozenset(),
                  tracked: set[str] | frozenset[str] = frozenset()) -> str | None:
    """The first input that was written after ``t`` (ns), or that git sees differently since the run began. The inputs of a module are read
    after its run; one that changed meanwhile says nothing about what the test saw. ``new_answers``: git questions that get another answer
    than before the run, or that nobody had asked before it while the checkout changed. ``tracked``: git itself watches these; of all others
    the time of the last change of any kind counts, not only the time stamp."""
    files = {*inputs["files"], *inputs["text"], *(k.split("::", 1)[0] for k in inputs["code"])}
    hit = next(iter(sorted((files | set(inputs["stats"])) & changed)), None)
    if hit is None:
        for rel in inputs["dirs"]:
            try:
                if os.stat(ROOT / rel).st_mtime_ns > t and not any(os.path.isdir(ROOT / rel / c) and os.stat(ROOT / rel / c).st_ctime_ns > t
                                                                   for c in ("__pycache__", ".pytest_cache")):
                    hit = rel
                    break
            except OSError:
                continue
    if hit is None:
        hit = next(("git " + " ".join(q[1:])[:80] for q, _ in inputs["queries"] if tuple(q) in new_answers), None)
    if hit is None:
        hit = next((p for p, was in inputs.get("outside", {}).items()
                    if (not os.path.isdir(p) if was == "dir" else last_touched(p.removesuffix("/*")) > t)), None)
    for rel in () if hit else files:
        try:
            if (os.stat(ROOT / rel).st_mtime_ns if rel in tracked else last_touched(ROOT / rel)) > t:
                hit = rel
                break
        except OSError:
            continue
    return f"changed during the run: {hit}" if hit else None


# --- change classes ----------------------------------------------------------------------------------------------------------------------

def changed_files(base: str | None, uncommitted_now: dict[str, str]) -> list[str]:
    out: set[str] = set(uncommitted_now)
    if base:
        point = git("merge-base", base, "HEAD").strip()
        out.update(x for x in git("diff", "--name-only", "--no-renames", point, "HEAD").splitlines() if x)
    return sorted(out)


def matches(path: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(path, p) for p in patterns)


def full_reasons(changes: list[str], pol: dict[str, Any]) -> list[str]:
    out = []
    for row in pol["whole_production_suite"]:
        hit = [c for c in changes if matches(c, row["paths"])]
        if hit:
            out.append(f"{row['why']}: {hit[0]}" + (f" and {len(hit) - 1} more" if len(hit) > 1 else ""))
    return out


def import_integrity(tree: GI.Tree) -> list[str]:
    """Every ``from project_module import name`` names something that exists. Cheap, static, always run."""
    bad = []
    for rel in git("ls-files", "--cached", "--others", "--exclude-standard", "--", "src/*.py", "scripts/*.py", "tests/*.py").splitlines():
        idx = tree.index(rel)
        if idx is None:
            continue
        if idx.get("unparsed"):
            bad.append(f"{rel}: does not parse")
            continue
        for row in idx["imports"]:
            _, module, attr, level = row
            if attr in (None, "*"):
                continue
            target = tree.module_file(module, level, rel)
            if target is None or tree.module_file(f"{module}.{attr}" if module else attr, level, rel) is not None:
                continue
            got = tree.index(target)
            if got is None or got.get("unparsed") or attr in got["defined"] or attr in got["bound"]:
                continue
            if any(i[2] == "*" for i in got["imports"]):
                continue
            rest = (ROOT / target).read_text(encoding="utf-8-sig")
            if not any(isinstance(n, ast.Name) and n.id == attr and isinstance(n.ctx, ast.Store) for n in ast.walk(ast.parse(rest))) \
                    and f"def {attr}" not in rest and f"class {attr}" not in rest and "__getattr__" not in rest and f" {attr}" not in rest:
                bad.append(f"{rel}: from {module or '.'} import {attr} -- {target} has no such name")
    return bad


_IMPORT_ALL = """
import importlib, json, sys
bad = []
for name in json.load(sys.stdin):
    try:
        importlib.import_module(name)
    except ModuleNotFoundError as e:
        if (e.name or "").split(".")[0] in {n.split(".")[0] for n in sys.argv[1:]}:
            bad.append([name, repr(e)[:200]])
    except BaseException as e:
        bad.append([name, repr(e)[:200]])
print("\\n" + json.dumps(bad))
"""


def import_failures(known: Path | None = None, key: str = "") -> list[str]:
    """Every module below ``src`` is imported once in a process of its own (seconds). A module that stops with an exception while it is loaded
    takes every test down that loads it, also one that uses nothing of it and is therefore not selected. ``key`` names the content of the
    checkout without its documents, and the environment: what loaded without a failure is not loaded again for the very same content."""
    if known is not None:
        try:
            if key in known.read_text(encoding="utf-8").split():
                return []
        except OSError:
            pass
        failures = import_failures()
        if not failures:
            with open(known, "a", encoding="utf-8") as fh:
                fh.write(key + "\n")
        return failures
    src = ROOT / "src"
    names = [".".join(p.relative_to(src).with_suffix("").parts).removesuffix(".__init__") for p in sorted(src.rglob("*.py")) if p.name != "__main__.py"]
    if not names:
        return []
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": os.pathsep.join([str(src), str(ROOT / "scripts"), str(ROOT)])}
    try:
        done = subprocess.run([sys.executable, "-c", _IMPORT_ALL, *sorted({n.split(".")[0] for n in names})], input=json.dumps(names), cwd=ROOT,
                              env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600,
                              creationflags=NO_WINDOW if os.name == "nt" else 0)
        bad = json.loads(done.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, ValueError, IndexError) as error:
        return [f"the project modules could not be imported: {error!r}"]
    return [f"import of {name} fails: {why}" for name, why in bad[:5]] + ([f"{len(bad) - 5} more modules fail on import"] if len(bad) > 5 else [])


# --- plan --------------------------------------------------------------------------------------------------------------------------------

def make_plan(level: str, tree: GI.Tree, ev: Evidence, envs: list[str], state: str, pol: dict[str, Any], changes: list[str],
              only: list[str], classes: str = "") -> dict[str, Any]:
    """``classes``: state of the files of the change classes (``whole_production_suite``), whose effect is not left to the measurement. A
    module of the production suite counts as passed only by a result of this very state -- normally from the integration branch, a few minutes
    before the same content is ``main``. A module that failed there runs again until it passes."""
    by_suite = suites()
    aside = ThreadPoolExecutor(2)
    present = {p.name for p in (ROOT / "tests").glob("test_*.py")}
    plan: dict[str, Any] = {"level": level, "changes": len(changes), "run": {}, "reused": {}, "full_because": [], "problems": []}
    unclassified = sorted(present - set(by_suite))
    missing = sorted(m for m in by_suite if m not in present)
    if unclassified:
        plan["problems"].append(f"test modules in no suite list (tests/suites): {unclassified}")
    deeper = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "tests").rglob("test_*.py") if p.parent != ROOT / "tests")
    if deeper:
        plan["problems"].append(f"test modules in a folder below tests/ are never run: {deeper[:5]}")
    if missing:
        plan["problems"].append(f"suite entries without a file: {missing}")
    scope = [m for m, s in by_suite.items() if m in present and s in pol["suites"][level]]
    if only and level == "dev" and os.environ.get("PROJECT_GATE_ONLY") == "1":
        scope = []
    always = set(pol["always"]) if level != "dev" else set()
    whole = (full_reasons(changes, pol) or ["no result yet for this state of the change classes"])[0] if level == "merge" else None
    if only:
        scope = [m for m in scope if m in only] + [m for m in only if m not in scope and m in present]
    latest: dict[int, dict[str, Any]] = {}
    if level not in ("full", "weekly"):                                     # what the newest result of every module looked at, read at once
        latest = {r["id"]: json.loads(zlib.decompress(r["inputs"])) for m in scope for r in ev.rows(m, envs, 1)}
        newest = list(latest.values())
        questions = {tuple(q) for i in newest for q, _ in i["queries"]}
        early = [aside.submit(tree.ask_early, questions), aside.submit(tree.preload_listings, [d for i in newest for d in i["dirs"]])]
        looked_at = {f for i in newest for f in (*i["files"], *i["text"], *(rel for rel, _ in i["executed"]))}
        tree.preload(looked_at)
        for job in early:
            job.result()
        tree.preload_queries(questions)
        if len(newest) == len(scope):                                       # every module has a record: what is in none of them, no test sees
            plan["seen_by_no_test"] = [c for c in changes if c.startswith(("src/", "scripts/", "config/")) and c not in looked_at]
    production = pol.get("production_suite", "release_gate")
    same, found = ev.same_code(), {}
    for m in sorted(scope):
        if m in only:
            plan["run"][m] = "asked for"
        elif level == "weekly":
            plan["run"][m] = "whole suite, nothing reused"
        elif m in always:
            plan["run"][m] = "critical check, always run"
        elif level == "full":                                               # the newest result only: no failure is passed by
            r = next(iter(ev.rows(m, envs, 1)), None)
            inputs = json.loads(zlib.decompress(r["inputs"])) if r else {}
            why = (release_objection(r, inputs, state) or difference(tree, inputs, state)) if r else "no earlier result in this environment"
            if why:
                plan["run"][m] = f"release: {why}"
            else:
                plan["reused"][m] = {"utc": r["utc"], "commit": r["commit"], "passed": r["counts"].get("passed", 0)}
        else:
            why = None
            for r in ev.rows(m, envs):                                       # newest first: a failure with these very inputs is never passed by
                inputs = latest.get(r["id"]) or json.loads(zlib.decompress(r["inputs"]))
                why_not = difference(tree, inputs, state, r["id"], same, found)
                if why_not is None and r["outcome"] != "PASS":
                    why_not = f"failed with these inputs ({r['utc'][:16]})"
                    plan["run"][m] = why_not
                    break
                if why_not is None and r["reusable"] and whole and by_suite.get(m) == production and inputs["classes"] != classes:
                    why_not, plan["full_because"] = f"whole production suite: {whole}", [whole]
                if why_not is None and r["reusable"]:
                    plan["reused"][m] = {"utc": r["utc"], "commit": r["commit"], "passed": r["counts"].get("passed", 0)}
                    break
                why = why or why_not or "its inputs could not be recorded completely"
            else:
                plan["run"][m] = why or "no earlier result in this environment"
    ev.add_same_code({k: v for k, v in found.items() if same.get(k) != v})
    return plan


# --- run ---------------------------------------------------------------------------------------------------------------------------------

def free_resources() -> tuple[float, float]:
    """(free commit in GiB, idle share of the processors over half a second)."""
    if os.name != "nt":
        return 16.0, max(0.1, 1 - os.getloadavg()[0] / (os.cpu_count() or 1))

    class Mem(ctypes.Structure):
        _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(f"f{i}", ctypes.c_ulonglong) for i in range(7)]

    m = Mem()
    m.n = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))

    def times() -> tuple[int, int]:
        a, b, c = (ctypes.c_ulonglong() for _ in range(3))
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(a), ctypes.byref(b), ctypes.byref(c))
        return a.value, b.value + c.value

    i0, t0 = times()
    time.sleep(0.5)
    i1, t1 = times()
    return m.f3 / 2 ** 30, (i1 - i0) / max(1, t1 - t0)                       # f3 = ullAvailPageFile


def give_way(short: bool = False) -> bool:
    """Lowest processor class and low disk priority for this process; Windows hands both on to every process it starts. Below normal is not
    enough for a long run: production on this machine runs there (on 2026-12-28 two test runs beside CO.RA.PAN's drive stretched its rounds
    from about 6-20 to 37 minutes). A ``short`` run (``short_run_test_seconds`` in the policy) works below normal with ordinary disk priority: somebody
    waits for it, and it is over after a small part of a round. Best effort."""
    if os.name != "nt":
        return False
    k32, nt = ctypes.WinDLL("kernel32"), ctypes.WinDLL("ntdll")
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    k32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    nt.NtSetInformationProcess.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong]
    me, low = k32.GetCurrentProcess(), ctypes.c_ulong(1)
    if short:
        return bool(k32.SetPriorityClass(me, BELOW_NORMAL))
    return bool(k32.SetPriorityClass(me, IDLE)) and nt.NtSetInformationProcess(me, 33, ctypes.byref(low), 4) == 0      # 33 = IO priority


def worker_count(pol: dict[str, Any], jobs: int | None, running: int = 0) -> int:
    """How many workers the machine has room for now, the ``running`` ones included. Asked again during the run: a machine that becomes free
    gets more, a busy one keeps what runs and starts no further one. No reservation, and never fewer than two (one without memory)."""
    if jobs:
        return jobs
    r = pol["resources"]
    commit, idle = free_resources()
    by_memory = running + int((commit - r["keep_free_commit_gib"]) / r["commit_gib_per_worker"])
    by_cpu = running + int((os.cpu_count() or 4) * idle * r["share_of_idle_processors"])
    return max(1, min(by_memory, max(by_cpu, 2), r["most_workers"]))


def without_blanks(folder: Path) -> Path:
    """The same folder under its short Windows name when its path holds a blank (a user name does). A scheduled task, a shell and an editor
    start with different forms of TEMP; the tests get one that every command line survives."""
    if os.name != "nt" or " " not in str(folder):
        return folder
    room = ctypes.create_unicode_buffer(1024)
    n = ctypes.windll.kernel32.GetShortPathNameW(str(folder), room, len(room))
    return Path(room.value) if n and " " not in room.value else folder


def drop(folder: Path) -> None:
    """Remove a folder of this run. Windows refuses to delete a read-only file (git objects, sealed test releases); what is still in use stays."""
    def again(fn, path, _exc):
        try:
            os.chmod(path, stat.S_IWRITE)
            fn(path)
        except OSError:
            pass
    shutil.rmtree(folder, onexc=again)


def execute(modules: list[str], pol: dict[str, Any], ev: Evidence, jobs: int | None, out: Path, trace: bool = True,
            keep: Callable[[list[str], dict[str, int]], None] | None = None) -> dict[str, Any]:
    """Every module in a pytest process of its own: what one module leaves behind (a filled cache, a changed variable, a stopped session) can
    neither help nor harm another one, and everything the process looked at belongs to that module. It costs 0.7 s for each module.
    ``keep`` gets the finished modules every ``KEEP_EVERY`` seconds of a long run, so an interrupted run loses only the last."""
    known, by_suite = ev.durations(), suites()
    usual = sorted(known.values())[len(known) // 2] if known else 3.0
    cost = {m: known.get(m, usual) + 0.7 for m in modules}
    r = pol["resources"]
    most = min(len(modules), jobs or r["most_workers"], int(sum(cost.values()) / r["least_seconds_per_worker"]) + 1)
    n = min(most, worker_count(pol, jobs))
    asked, peak = time.time(), 0
    todo = sorted(modules, key=lambda m: -cost[m])                          # long modules first: nobody waits for one at the end
    temp = without_blanks(Path(tempfile.mkdtemp(prefix="g", dir=temporary_dir(pol))))
    (temp / "t").mkdir()
    # the caller's own settings stay outside: a result must not depend on the window or the task it was started from. The sister corpus's
    # variables come along when CO.RA.PAN's weekly run starts this one
    env = {**{k: v for k, v in os.environ.items() if not k.upper().startswith(("COPREPAN_", "CORAPAN_", "PYTEST_", "PYTHONPATH"))}, **dict.fromkeys(("TEMP", "TMP", "TMPDIR"), str(temp / "t")), "PYTHONIOENCODING": "utf-8", "PROJECT_GATE_OUT": str(out),
           "PROJECT_GATE_TRACE": "1" if trace else "0",
           "PYTHONPATH": str(ROOT / "tests" / "_gate")}
    running: dict[subprocess.Popen, tuple[str, Any, Path]] = {}
    codes: dict[str, int] = {}
    finished: list[str] = []
    started = kept = time.time()
    short = sum(cost.values()) <= r["short_run_test_seconds"]
    give_way(short)
    flags = ((BELOW_NORMAL if short else IDLE) | NO_WINDOW) if os.name == "nt" else 0
    number = 0
    sweeper = ThreadPoolExecutor(2)
    try:
        while todo or running:
            if todo and len(running) >= n and n < most and time.time() - asked > 5:
                n, asked = min(most, worker_count(pol, jobs, len(running))), time.time()
            while todo and len(running) < n:
                m, number = todo.pop(0), number + 1
                log = open(out / f"{Path(m).stem}.log", "wb")  # noqa: SIM115
                cmd = [sys.executable, "-m", "pytest", "-q", "-p", "gate_plugin", "-p", "no:cacheprovider", "--basetemp", str(temp / str(number)), f"tests/{m}"]
                running[subprocess.Popen(cmd, cwd=ROOT, env={**env, "PROJECT_GATE_MODULE": m, "PROJECT_GATE_SUITE": f"{m}={by_suite.get(m, 'unclassified')}"}, stdout=log, stderr=subprocess.STDOUT,
                                         stdin=subprocess.DEVNULL, creationflags=flags)] = (m, log, temp / str(number))
            peak = max(peak, len(running))
            time.sleep(0.05)
            for proc in [p for p in running if p.poll() is not None]:
                m, log, folder = running.pop(proc)
                log.close()
                codes[m] = proc.returncode
                finished.append(m)
                sweeper.submit(drop, folder)
            if keep is not None and finished and (todo or running) and time.time() - kept > KEEP_EVERY:
                keep(finished, codes)
                finished, kept = [], time.time()
    except BaseException:
        for proc in running:                                                # only the workers this run started
            proc.terminate()
        raise
    finally:
        sweeper.shutdown()
        drop(temp)
    return {"short": short, "workers": peak, "seconds": round(time.time() - started, 1), "codes": codes}


def together(parts: list[dict[str, Any]]) -> dict[str, Any]:
    """The results of several :func:`settle` calls of one run as one; what the checkout looks like is said by the last."""
    out = dict(parts[-1])
    for key in ("passed", "failed", "skipped", "failures", "not_executed", "incomplete", "slowest"):
        out[key] = type(out[key])(sum((p[key] for p in parts), type(out[key])()))
    out["wrote_into_checkout"] = {m: w for p in parts for m, w in p["wrote_into_checkout"].items()}
    out["slowest"] = sorted(out["slowest"], reverse=True)[:15]
    return out


def settle(modules: list[str], codes: dict[str, int], out: Path, tree: GI.Tree, ev: Evidence, env: str, state: str, classes: str, commit: str,
           store: bool, before: dict[str, str], pol: dict[str, Any], started: int) -> dict[str, Any]:
    """Reads the module results; stores the evidence of every module whose inputs did not change while it ran."""
    res: dict[str, Any] = {"passed": 0, "failed": 0, "skipped": 0, "failures": [], "not_executed": [], "incomplete": [], "slowest": [],
                           "wrote_into_checkout": {}}
    now = uncommitted()
    after = tree_state(now, pol)
    res["checkout_changed"] = sorted(k for k in {**before, **now} if before.get(k) != now.get(k))
    changed = set(res["checkout_changed"])
    utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    bodies = {m: json.loads((out / f"{m}.json").read_text(encoding="utf-8")) for m in modules if (out / f"{m}.json").is_file()}
    if store:
        tree.preload(f for b in bodies.values() for f in (*b["files"], *b["text"], *(rel for rel, _ in b["executed"])))
    tracked = {r.partition("\t")[2] for r in committed_rows(commit)}
    asked = {tuple(q) for b in bodies.values() for q in b["queries"]}
    quiet = not changed and git("rev-parse", "HEAD").strip() == commit
    new_answers = tree.ask_again(asked, quiet) if store else set()
    for m in modules:
        body = bodies.get(m)
        if body is None:
            res["not_executed"].append(m)
            continue
        c = Counter(body["counts"])
        if codes.get(m, 0) not in (0, 1, 5) and not body["failed"]:        # it wrote its result and then broke off
            c["error"] += 1
            body["failed"].append(f"tests/{m}: the process ended with code {codes[m]}")
        bad = c["failed"] + c["error"] + c["xpassed"] * 0
        res["passed"] += c["passed"] + c["xfailed"]
        res["failed"] += bad
        res["skipped"] += c["skipped"]
        res["failures"].extend(body["failed"])
        res["slowest"].append((body["seconds"], m))
        if body["writes"]:
            res["wrote_into_checkout"][m] = body["writes"][:20]
        if not store or not body["traced"]:
            continue
        inputs = inputs_of(tree, body, state, classes)
        if quiet and after == state:                                        # the checkout as a whole stood still: may count for a release
            inputs["whole"] = [state, machine_key()]
        moved = changed_since(inputs, started, changed, new_answers, tracked) \
            or ("the checkout changed during the run" if "tree" in inputs and after != state else None) \
            or next((f"changed during the run: {f}" for f, was in inputs["stats"].items() if tree.exists(f) != was), None)
        reusable = not bad and "INCOMPLETE" not in body["flags"] and moved is None
        if not bad and not reusable:
            res["incomplete"].append((m, moved or ",".join(f for f in body["flags"] if f != "TREE")))
        ev.add({"module": m, "env": env, "utc": utc, "commit": commit, "outcome": "FAIL" if bad else "PASS", "seconds": body["seconds"],
                "counts": dict(c), "reusable": reusable, "inputs": inputs})
    res["slowest"] = sorted(res["slowest"], reverse=True)[:15]
    return res


def causes(plan: dict[str, Any]) -> dict[str, int]:
    """What called up the modules of a plan, the widest cause first. A new module and a former failure have no cause in the change."""
    found = Counter(why.partition(" and ")[0] for why in plan["run"].values() if why.startswith(("code changed", "file ", "folder ", "answer changed")))
    return dict(found.most_common(8))


def measured_suites(pol: dict[str, Any]) -> set[str]:
    return {s for level in pol["suites"].values() for s in level}


def structure(pol: dict[str, Any], where: Path | None) -> int:
    """The report on the tests themselves (``gate_structure``). It is a diagnosis: it ends with 0 whatever it finds."""
    folder = evidence_dir(pol)
    ev, tree = Evidence(folder), GI.Tree(ROOT, folder / "index_v1.pickle")
    try:
        doc = GS.report(ROOT, folder, ev.db, tree, suites(), measured_suites(pol), [environment_key(not left_out())])
    finally:
        tree.close()
    if doc["modules_measured"]:
        GS.write(folder, doc)
    if where:
        where.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    for f in doc["findings"]:
        print(f"  NOTE {f['kind']} {f['subject']}: {f['text']} (since {f['since']})")
    print(f"{GS.summary(doc)} -- {doc['seconds']} s")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("level", choices=("plan", "dev", "merge", "full", "weekly", "structure"))
    ap.add_argument("modules", nargs="*", help="test modules that run in any case (dev)")
    ap.add_argument("--base", default=None, help="what the change is measured against (default: origin/main)")
    ap.add_argument("--jobs", type=int, default=None, help="number of workers (default: what the machine has room for)")
    ap.add_argument("--json", type=Path, default=None, help="write the machine-readable result here")
    ap.add_argument("--keep", type=Path, default=None, help="keep the worker logs in this folder")
    ap.add_argument("--no-trace", action="store_true", help="measure without recording (stores no evidence)")
    ap.add_argument("--verbose", action="store_true", help="name every module and its reason")
    a = ap.parse_args(argv)
    t0 = time.time()
    pol = policy()
    wanted = project_python(pol)
    if wanted is not None and os.path.normcase(sys.prefix) != os.path.normcase(str(wanted.parent.parent)):
        # the caller's Python may lack a library and would skip whole modules: always the project's one
        return subprocess.call([str(wanted), str(Path(__file__).resolve()), *(sys.argv[1:] if argv is None else argv)],
                               creationflags=NO_WINDOW if os.name == "nt" and not sys.stdout else 0)
    if a.level == "structure":
        give_way(short=True)
        return structure(pol, a.json)
    level = "merge" if a.level == "plan" else a.level
    side = ThreadPoolExecutor(3)
    first = [side.submit(left_out), side.submit(uncommitted), side.submit(committed_rows, git("rev-parse", "HEAD").strip())]
    absent = first[0].result()
    complete = not absent
    if absent:
        print(f"sparse checkout ({len(absent)} tracked files left out): a test that needs one of them can fail here, and nothing recorded here "
              "counts for a complete checkout")
    room = side.submit(free_resources)                                      # how busy the machine was: a slow run beside production is no slow test
    before = first[1].result()
    env, state = environment_key(complete), tree_state(before, pol)
    classes = tree_state(before, pol, [p for row in pol["whole_production_suite"] for p in row["paths"]])
    envs = [environment_key(True)] + ([env] if absent else [])              # results of a complete checkout count in a sparse one, never vice versa
    folder = evidence_dir(pol)
    folder.mkdir(parents=True, exist_ok=True)
    loading = side.submit(import_failures, folder / "imports_ok.txt", f"{env}-{tree_state(before, pol, but_documents=True)}")
    out = a.keep or Path(tempfile.mkdtemp(prefix="gate-out-"))
    out.mkdir(parents=True, exist_ok=True)
    started = time.time_ns()
    ev = Evidence(folder)                                                   # first of all: it replaces a damaged file
    ahead = sorted(m for m in pol["always"] if (ROOT / "tests" / m).is_file()) if a.level == "merge" else []
    if ahead:                                                               # they run whatever the plan says: no reason to wait for it
        running_ahead = side.submit(lambda: execute(ahead, pol, Evidence(folder), 1, out, trace=not a.no_trace))
    tree = GI.Tree(ROOT, folder / "index_v1.pickle")
    tree.use_left_out(absent)
    base = a.base if a.base is not None else pol["base"]
    changes = changed_files(base, before)
    only = [Path(m).name for m in a.modules]
    plan = make_plan(level, tree, ev, envs, state, pol, changes, only, classes)
    broken = import_integrity(tree)
    tree.save()
    tree.close()
    plan["problems"].extend(broken[:20])
    stopped = loading.result()
    if absent:                                                              # a file that is left out can be the reason
        for text in stopped:
            print(f"note: {text}")
    else:
        plan["problems"].extend(stopped)
    if pol.get("project_python") and wanted is None:
        text = f"{pol['project_python']} is not installed: tests that need its libraries are skipped, and a skipped test guards nothing"
        if level == "dev":
            print(f"note: {text}")
        else:
            plan["problems"].append(text)
    known = ev.durations()
    kinds = Counter(r.split(":")[0] for r in plan["run"].values())
    print(f"{level}: {len(changes)} changed file(s) against {base}; {len(plan['run'])} module(s) to run "
          f"(about {sum(known.get(m, 3.0) for m in plan['run']):.0f} s of test time), {len(plan['reused'])} with a valid earlier PASS")
    for why in plan["full_because"]:
        print(f"  whole production suite -- {why}")
    for kind, count in kinds.most_common():
        print(f"  {count:4} {kind}")
    why = causes(plan)
    if level != "weekly" and why and max(why.values()) > (len(plan["run"]) + len(plan["reused"])) / 20:
        print("  widest causes: " + "; ".join(f"{text} ({n} modules)" for text, n in list(why.items())[:3]))
    for text in GS.hints(folder, changes, suites(), measured_suites(pol)) if level in ("dev", "merge") else ():
        print(f"  NOTE {text}")
    if a.verbose or a.level == "plan":
        for m, reason in list(plan["run"].items())[: None if a.verbose else 40]:
            print(f"    {m}: {reason}")
    if plan.get("seen_by_no_test"):
        print(f"  note: no test looks at {', '.join(plan['seen_by_no_test'][:10])}")
    for p in plan["problems"]:
        print(f"  PROBLEM {p}")
    result: dict[str, Any] = {"schema": SCHEMA, "level": level, "commit": git("rev-parse", "HEAD").strip(), "tree": state, "env": env,
                              "complete_checkout": complete, "plan": plan, "plan_seconds": round(time.time() - t0, 1)}
    rc = 1 if plan["problems"] else 0
    if a.level != "plan" and plan["run"]:
        modules = sorted(plan["run"])
        parts: list[dict[str, Any]] = []
        done_with: set[str] = set()

        def keep(some: list[str], codes: dict[str, int]) -> None:
            done_with.update(some)
            parts.append(settle(some, codes, out, tree, ev, env, state, classes, result["commit"], store=not a.no_trace, before=before, pol=pol,
                                started=started))

        rest = [m for m in modules if m not in ahead]
        run = execute(rest, pol, ev, a.jobs, out, trace=not a.no_trace, keep=keep) if rest else {"seconds": 0, "workers": 0, "codes": {}}
        if ahead:
            first_run = running_ahead.result()
            run = {**first_run, **run, "codes": {**first_run["codes"], **run["codes"]}, "seconds": max(first_run["seconds"], run["seconds"]),
                   "workers": max(first_run["workers"], run["workers"])}
        keep([m for m in modules if m not in done_with], run["codes"])
        res = together(parts)
        tree.save()
        ev.forget(envs)
        if level in ("dev", "merge") and not a.no_trace:                    # what a new or changed test module costs every later change
            for m in (m for m in modules if f"tests/{m}" in changes):
                last = ev.rows(m, [env], 2)
                if last and last[0]["commit"] == result["commit"]:
                    earlier = json.loads(zlib.decompress(last[1]["inputs"])) if len(last) > 1 else None
                    for text in GS.new_costs(folder, m, json.loads(zlib.decompress(last[0]["inputs"])), last[0]["seconds"],
                                             sum(last[0]["counts"].values()), earlier, last[1]["seconds"] if earlier else None):
                        print(f"  NOTE {text}")
        result.update(run=run, result=res)
        print(f"{res['passed']} passed, {res['failed']} failed, {res['skipped']} skipped in {run['seconds']} s with {run['workers']} worker(s)")
        for f in res["failures"][:60]:
            print(f"  FAILED {f}")
        if res["not_executed"]:
            print(f"  NOT EXECUTED {res['not_executed']} (see the logs in {out})")
        abnormal = {m: code for m, code in run["codes"].items() if code not in (0, 1, 5)}
        if abnormal:
            print(f"  ended abnormally: {abnormal} (logs in {out})")
            rc = 1
        if res["checkout_changed"]:
            by = {m: sorted(set(w) & set(res["checkout_changed"])) for m, w in res["wrote_into_checkout"].items()}
            print(f"  the checkout changed during the run (a test writes under tmp_path only): {res['checkout_changed'][:20]}; "
                  f"written by {({m: w for m, w in by.items() if w}) or 'none of the observed tests -- another process'}")
        if a.verbose and res["incomplete"]:
            print("  not reusable: " + "; ".join(f"{m} ({why})" for m, why in res["incomplete"]))
        if res["failed"] or res["not_executed"]:
            rc = 1
            print(f"  logs: {out}")
        elif a.keep is None and rc == 0:
            drop(out)
    elif a.keep is None:
        drop(out)
    side.shutdown()
    result["rc"], result["seconds"] = rc, round(time.time() - t0, 1)
    word = "RED" if rc else "GREEN" if a.level != "plan" else "PLAN ONLY, nothing was run:"
    print(f"{word} {level} {result['commit'][:10]} tree {state} in {result['seconds']} s")
    if a.json:
        a.json.write_text(json.dumps(result, indent=1), encoding="utf-8")
    with open(folder / "runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "level": a.level, "root": str(ROOT),
                             "commit": result["commit"], "env": env, "tree": state, "classes": classes,
                             "rc": rc, "seconds": result["seconds"], "ran": len(plan["run"]),
                             "reused": len(plan["reused"]), "full_because": plan["full_because"][:3],
                             "in_main": (ROOT / ".git").is_dir(), "changes": len(changes), "why": why, "plan_seconds": result["plan_seconds"],
                             "cold": sum(r.startswith("no earlier result") for r in plan["run"].values()),
                             "workers": (result.get("run") or {}).get("workers"), "idle": round(room.result()[1], 2),
                             "passed": (result.get("result") or {}).get("passed"), "failed": (result.get("result") or {}).get("failed")}) + "\n")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
