"""What a test module really uses: executed functions, files read, directories listed, child processes (gate architecture, 2026-12-28).

Two users: the pytest plugin (``gate_plugin``, one process for each test module) and, in Python children of a test, ``sitecustomize`` in ``child/`` (found through PYTHONPATH).
Observation never changes a result: every callback swallows its own errors and marks the record INCOMPLETE instead. An incomplete record is
never reused.

Needs Python 3.12 (``sys.monitoring``). Standard library only."""

from __future__ import annotations

import atexit
import builtins
import functools
import importlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

ENV_DIR = "PROJECT_GATE_TRACE_DIR"
ENV_CTX = "PROJECT_GATE_TRACE_CTX"
ENV_ROOT = "PROJECT_GATE_TRACE_ROOT"
TOOL = 4
#: git questions whose answer is asked again when the evidence is judged (``gate_index.Tree.query``)
GIT_QUERIES = ("ls-files", "grep", "check-ignore", "check-attr", "config", "show", "cat-file", "diff", "log",
               "merge-base", "ls-tree", "archive", "status", "hash-object", "rev-parse")
#: git questions about where the checkout is or which commit it stands on: a stamp, not an input of a result
GIT_NEUTRAL = ("rev-parse", "version", "init")
IGNORED_PARTS = ("/__pycache__", "/.pytest_cache", "/tests/_gate/")
#: programs that only see what their command line names (a temporary file, a stream); everything else started in the checkout reads "the tree"
NEUTRAL_PROGRAMS = ("tasklist", "taskkill", "schtasks", "icacls", "timeout", "ping", "sleep", "hostname", "ssh-add")
#: the same, unless started in a folder of the checkout with an argument that could be a file there
RELATIVE_PROGRAMS = ("where", "cmd", "powershell", "pwsh", "node")
#: programs that read only files named on their command line: one of the checkout that is named by a relative path is recorded
MEDIA_PROGRAMS = ("ffmpeg", "ffprobe")
#: the list of the running processes: no file of the checkout is looked at
PROCESS_LIST = re.compile(r'(?i).*-Command\s+"?Get-CimInstance Win32_\w+(?!.*(?:Get-Content|Import-|Invoke-|\.\\|&)).*')
#: an argument without any place: an option, a number, a word without a dot or slash, or a full path (which ``named`` has looked at)
NO_PLACE = re.compile(r'(?:-{1,2}|/)[\w:=,.]*|[\w:=,%+]+|(?:[A-Za-z]:)?[\\/].*|')
#: the content of the folder the program was started in
LISTS_FOLDER = re.compile(r"(?i)(?<![\w-])(?:dir|ls|gci|Get-ChildItem)(?![\w-])")
#: programs that run a script: a script of the checkout named on the command line is an input, with everything it can reach (``_scripts``)
SCRIPT_PROGRAMS = ("bash", "sh", "node")
#: only the syntax of the named files is looked at, nothing is run: wherever it was started, the named files are the whole input
SYNTAX_CHECK = re.compile(r'\s*(?:"[^"]+"|\S+)\s+(?:-n|--check)((?:\s+(?:"[^"]+"|[^\s"]+))+)\s*')
#: ``python -c "import time; time.sleep(20)"``: a process that only has to exist. It is often killed before it has begun
JUST_WAITS = re.compile(r'\s*(?:"[^"]+"|\S+)\s+-c\s+"?(?:pass|import time; ?time\.sleep\([\d.]+\))"?\s*')
#: a file name in a script
FILE_NAME = re.compile(r"[\w.-]+\.(?:sh|bash|sbatch|py|js|mjs|cjs|json|jsonl|yml|yaml|txt|ps1|tsv|csv|env|sql|R|md|toml|ini|cfg|gz|zst|sif|def)\b")
#: what a script can reach without naming it: a pattern, a name put together from variables, any other name with an ending under a folder
OPEN_NAME = re.compile(r"[\w}\"']/[\w.${}-]*[*?\[]|/[\w.-]*\$\{?\w+\}?[\w.-]*\.[A-Za-z]\w*|\$\{?\w+\}?[\w-]*\.(?:sh|py|json|jsonl|yml|yaml|txt|csv|tsv)\b")
#: variables that name the checkout in every process of a test run and say nothing about what the process reads
ENV_STAMPS = ("PYTHONPATH", "PWD", "OLDPWD", "VIRTUAL_ENV", "PYTEST_CURRENT_TEST")
#: what a shell or an editor leaves in every process it starts; a Python program does not look at it
SHELL_STAMPS = ("PWD", "OLDPWD", "PYTEST_CURRENT_TEST", "CLAUDE_PROJECT_DIR")
#: the workstation settings file of the checkout: no test may depend on it, and it is never read into the evidence, not even as a digest
LOCAL_SETTINGS = ".env"


#: ``bash -c "echo ok"``: the question whether a shell is there. Only words, numbers and shell variables, no path and no other command
SHELL_PROBE = re.compile(r'\s*(?:"[^"]+"|\S+)\s+-l?c\s+"?echo(?: \w+| \$\w+| \$\(\([\d+]+\)\))+(?:; uname -s)?"?\s*')


def _writing(args: tuple) -> bool:
    mode, flags = args[1] if len(args) > 1 else None, args[2] if len(args) > 2 else 0
    if isinstance(mode, str):
        return any(c in mode for c in "wax+")
    return isinstance(flags, int) and bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT))


def _kind(path: Any) -> str:
    """"file", "dir" or "ABSENT", with the original functions."""
    return "dir" if _ISDIR(path) else "file" if _EXISTS(path) else "ABSENT"


_ISDIR, _EXISTS, _FIND_SPEC, _IMPORT = os.path.isdir, os.path.lexists, importlib.util.find_spec, importlib.import_module
#: formats whose libraries open the file themselves, unseen: the question whether it is there counts as reading it
#: the same for a file they open without asking: which one cannot be observed, so all of these kinds count for a module that loads the library
UNSEEN_FILES = {"pyarrow": ("*.parquet", "*.arrow", "*.feather"), "duckdb": ("*.parquet", "*.duckdb", "*.csv", "*.tsv")}
READ_UNSEEN = (".parquet", ".duckdb", ".arrow", ".feather", ".npy", ".npz", ".sif", ".onnx", ".safetensors", ".wav", ".flac", ".mp3")


class Record:
    __slots__ = ("executed", "files", "text", "stats", "dirs", "queries", "writes", "outside", "flags", "why", "children", "started", "seconds")

    def __init__(self) -> None:
        self.executed: set[tuple[str, str]] = set()
        self.files: set[str] = set()                        # read as bytes: every byte counts
        self.text: set[str] = set()                         # read as text with universal newlines: LF or CRLF gives the same content
        self.stats: set[tuple[str, str]] = set()            # (path, what was there: "file", "dir", "ABSENT")
        self.dirs: set[str] = set()
        self.queries: set[tuple[str, ...]] = set()         # (folder, git arguments...)
        self.outside: set[str] = set()                      # files of a sister checkout or a workspace, absolute
        self.writes: set[str] = set()                       # files of the checkout opened for writing
        self.flags: set[str] = set()
        self.why: dict[str, str] = {}                      # flag -> what set it first
        self.children = 0
        self.started = time.time()
        self.seconds = 0.0

    def flag(self, name: str, why: str) -> None:
        self.flags.add(name)
        self.why.setdefault(name, why[:300])

    def plain(self) -> dict[str, Any]:
        return {"executed": sorted(self.executed), "files": sorted(self.files), "text": sorted(self.text), "stats": sorted(self.stats), "dirs": sorted(self.dirs),
                "queries": sorted(self.queries), "writes": sorted(self.writes), "outside": sorted(self.outside),
                "flags": sorted(self.flags), "why": self.why, "children": self.children}


_WRITE = os.write                                # taken at load: a test may replace ``os.write`` to stop its child mid-write


class _Noted(set):
    """A set that writes every new entry to an open file before it is used."""

    def __init__(self, name: str, note: Any) -> None:
        super().__init__()
        self.name, self.note = name, note

    def add(self, item: Any) -> None:
        if item not in self:
            set.add(self, item)
            self.note(self.name, item)


class NotedRecord(Record):
    """The record of a child process, on disk entry by entry: a child that is killed or leaves with ``os._exit`` has told what it saw until
    then, because each entry is written before the function runs or the file is opened."""

    __slots__ = ("_fd",)
    SETS = ("executed", "files", "text", "stats", "dirs", "queries", "outside", "writes")

    def __init__(self, path: str) -> None:
        super().__init__()
        self._fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0))
        for name in self.SETS:
            setattr(self, name, _Noted(name, self.note))

    def note(self, name: str, item: Any) -> None:
        _WRITE(self._fd, (json.dumps([name, item]) + "\n").encode("utf-8"))

    def flag(self, name: str, why: str) -> None:
        if name not in self.flags:
            self.note("flag", [name, why[:300]])
        super().flag(name, why)

    def count_child(self) -> None:
        self.children += 1
        self.note("child", 1)


def read_notes(path: Path) -> dict[str, Any]:
    """The entries of a child that did not end normally. A last line that was cut off belongs to something that never happened."""
    got: dict[str, Any] = {**{k: [] for k in NotedRecord.SETS}, "flags": [], "why": {}, "children": 0}
    for line in path.read_bytes().split(b"\n")[:-1]:
        name, item = json.loads(line)
        if name == "child":
            got["children"] += 1
        elif name == "flag":
            got["flags"].append(item[0])
            got["why"][item[0]] = item[1]
        else:
            got[name].append(item)
    return got


class Tracer:
    def __init__(self, root: str | os.PathLike[str]) -> None:
        self.root = os.path.abspath(os.fspath(root)).replace("\\", "/").rstrip("/")
        self.prefix = self.root.lower() + "/"
        # the checkout in a command line or a variable, also as Git Bash and WSL write it (/c/..., /mnt/c/...); not a sister folder that
        # only begins with the same name
        drive, colon, rest = self.root.lower().partition(":")
        head = f"(?:{re.escape(drive)}:|/(?:cygdrive/|mnt/)?{re.escape(drive)})" if colon else ""
        self.place = re.compile(head + re.escape(rest if colon else self.root.lower()) + r"(?![\w-])")
        self._reach: dict[tuple[str, ...], tuple[bool, set[str], set[str]]] = {}
        self.family = self.prefix.split("/panhispanic_media_corpora/")[0] + "/panhispanic_media_corpora/" \
            if "/panhispanic_media_corpora/" in self.prefix else None
        self.current: Record | None = None
        self.asked_for: set[str] = set()                 # names of modules an import or ``find_spec`` asked for
        self._rel: dict[str, str | None] = {}
        self._busy = threading.local()
        self.active = False

    # --- paths -------------------------------------------------------------------------------------------------------------------------
    def rel(self, path: Any, listed: Any = False) -> str | None:
        """Checkout-relative path with forward slashes; None outside the checkout. A place beside the checkout is noted; the content of a folder
        there (``/*``) only when it was ``listed`` (or that function says so): pytest asks of every folder above a test file what it is."""
        if not isinstance(path, str):
            if isinstance(path, bytes):
                path = os.fsdecode(path)
            elif hasattr(path, "__fspath__"):
                path = os.fspath(path)
                if isinstance(path, bytes):
                    path = os.fsdecode(path)
            else:
                return None
        got = self._rel.get(path, 0)
        if got == 0:
            if path.lower() in ("nul", "con", "/dev/null", "\\\\.\\nul"):
                return None
            full = path if os.path.isabs(path) else os.path.join(os.getcwd(), path)
            norm = os.path.normpath(full).replace("\\", "/")
            if norm.startswith("//?/"):
                norm = norm[4:]
            low = norm.lower()
            if low.startswith(self.prefix):
                got = norm[len(self.prefix):]
                if got == LOCAL_SETTINGS or any(p in "/" + got + "/" for p in IGNORED_PARTS):
                    got = None
            elif low + "/" == self.prefix:
                got = "."
            else:
                got = None
                if self.family and low.startswith(self.family) and "/envs/" not in low and "site-packages" not in low and "/.git/" not in low + "/" \
                        and "/__pycache__" not in low and not low.endswith("/" + LOCAL_SETTINGS):
                    if self.current is not None:
                        whole = listed and (listed is True or listed()) and _kind(norm) == "dir"
                        self.current.outside.add(norm + "/*" if whole else norm)
                    return None                                            # not cached: it counts for every module that does it
            if os.path.isabs(path):
                if len(self._rel) > 200_000:
                    self._rel.clear()
                self._rel[path] = got
        return got                                                          # type: ignore[return-value]

    # --- callbacks ---------------------------------------------------------------------------------------------------------------------
    def _started(self, code: Any, _offset: int) -> Any:
        try:
            rec = self.current
            rel = self.rel(code.co_filename) if not code.co_filename.startswith("<") else None
            if rel is None:
                return sys.monitoring.DISABLE
            if rec is not None:
                rec.executed.add((rel, code.co_qualname))
        except Exception:  # noqa: BLE001
            self._broken()
        return sys.monitoring.DISABLE

    def _broken(self) -> None:
        if self.current is not None:
            self.current.flag("INCOMPLETE", f"observer: {sys.exc_info()[1]!r}")

    def _by_project(self) -> bool:
        """Is it a file of the checkout that imports, and not one library another?"""
        frame = sys._getframe(2)
        while frame is not None and ("importlib" in frame.f_code.co_filename or frame.f_code.co_filename.endswith("gate_trace.py")):
            frame = frame.f_back
        return frame is not None and frame.f_code.co_filename.replace("\\", "/").lower().startswith(self.prefix)

    def _importing(self) -> tuple[bool, bool]:
        """(is this the import system reading a module, is it pytest compiling a test file)"""
        frame, loader, compiled = sys._getframe(1), False, False
        while frame is not None and not loader and not compiled:
            code = frame.f_code
            if code.co_name == "get_data" and "importlib" in code.co_filename:
                loader = True
            elif code.co_name == "_rewrite_test" and "_pytest" in code.co_filename:
                compiled = True
            frame = frame.f_back
        return loader, compiled

    def _read(self, rec: Record, path: Any, as_text: bool = False) -> None:
        rel = self.rel(path)
        if rel is not None and rel != "." and not rel.startswith(".git/"):
            (rec.text if as_text else rec.files).add(rel)

    def _close(self) -> None:
        """At the end: the files a library opens unseen, and the modules that were asked for and are not there (a file of that name in the
        checkout would be found from then on)."""
        self.active = False
        rec = self.current
        for question in [("ls-files", "-z", "--", *kinds) for name, kinds in UNSEEN_FILES.items() if name in sys.modules] if rec is not None else ():
            done = subprocess.run(["git", "--no-optional-locks", *question], cwd=self.root, capture_output=True, stdin=subprocess.DEVNULL,
                                  creationflags=0x08000000 if os.name == "nt" else 0)
            for rel in done.stdout.decode("utf-8", "replace").split("\0"):
                if rel and rel not in rec.writes:
                    rec.files.add(rel)
            rec.queries.add((".", *question))
        for name in list(self.asked_for) if rec is not None else ():
            if name not in sys.modules and re.fullmatch(r"[\w.]+", name):
                for root in ("src/", "scripts/", "tests/", ""):
                    for form in (".py", "/__init__.py"):
                        rel = root + name.replace(".", "/") + form
                        if not _EXISTS(os.path.join(self.root, rel)):
                            rec.stats.add((rel, "ABSENT"))

    def _audit(self, event: str, args: tuple) -> None:
        if not self.active or event not in ("open", "os.listdir", "os.scandir", "_winapi.CreateProcess", "subprocess.Popen", "sqlite3.connect",
                                            "_winapi.CopyFile2", "shutil.copyfile", "os.link", "os.symlink", "os.system", "os.spawn", "os.exec", "import"):
            return
        if event == "import":
            if isinstance(args[0], str) and self._by_project():
                self.asked_for.add(args[0])
            return
        if getattr(self._busy, "on", False):
            return
        self._busy.on = True
        try:
            rec = self.current
            if event in ("open", "sqlite3.connect"):
                path = args[0]
                if isinstance(path, int) or path is None:
                    return
                if event == "sqlite3.connect" and str(path).startswith("file:"):
                    path = urllib.request.url2pathname(str(path)[5:].split("?", 1)[0])
                    path = path if not re.match(r"[\\/]+[A-Za-z]:", path) else path.lstrip("\\/")
                rel = self.rel(path)
                if rel is None or rel == ".":
                    return
                if rel == ".git" or rel.startswith(".git/"):
                    if rec is not None and rel.startswith((".git/index", ".git/objects", ".git/packed")):
                        rec.flag("TREE", "open " + rel)
                    return                                                  # HEAD, commondir: where the checkout is, a stamp
                if event == "open" and _writing(args):
                    if rec is not None and rel not in rec.files and rel not in rec.text:    # what was read before stays an input
                        rec.writes.add(rel)
                    return
                loader, compiled = self._importing()
                if loader and rel.endswith((".py", ".pyc")):
                    return                                                  # the source of an imported module: its definitions count
                if rec is not None:
                    (rec.text if event == "open" and (compiled or getattr(self._busy, "text", None) == path) else rec.files).add(rel)
            elif event in ("_winapi.CopyFile2", "shutil.copyfile", "os.link", "os.symlink"):
                if rec is not None:
                    self._read(rec, args[0])
            elif event in ("os.system", "os.spawn", "os.exec"):
                if rec is not None:
                    self._child(rec, os.fsdecode(args[0]) if event == "os.system" else subprocess.list2cmdline(map(os.fspath, args[2 if event == "os.spawn" else 1])),
                                None, None, unseen=True)
            elif event in ("os.listdir", "os.scandir"):
                asker = sys._getframe(1).f_code
                # neither the import system looking for a module nor pytest looking for its test file
                counts = asker.co_name != "_fill_cache" and "_pytest" not in asker.co_filename
                rel = self.rel(args[0] if args and args[0] is not None else ".", counts)
                if rel is not None and rec is not None and counts:
                    rec.dirs.add(rel)
            elif event == "subprocess.Popen":
                self._busy.announced = True
                if rec is not None:
                    given = args[1] or args[0] or ""
                    self._child(rec, given if isinstance(given, str) else subprocess.list2cmdline(map(os.fspath, given)), args[2],
                                args[3] if len(args) > 3 else None)
            elif event == "_winapi.CreateProcess":
                # its own arguments are not readable in an audit hook; without a preceding Popen it is multiprocessing: a Python child
                if not getattr(self._busy, "announced", False) and rec is not None:
                    self._python_child(rec)
                self._busy.announced = False
        except Exception:  # noqa: BLE001
            self._broken()
        finally:
            self._busy.on = False

    @staticmethod
    def _python_child(rec: Record) -> None:
        if isinstance(rec, NotedRecord):
            rec.count_child()
        else:
            rec.children += 1

    def _env_names_checkout(self, env: Any, stamps: tuple[str, ...]) -> bool:
        """Does a variable other than ``stamps`` tell the child where the checkout is?"""
        rows = (os.environ if env is None else env).items()
        for name, value in rows:
            name, value = os.fsdecode(name), os.fsdecode(value)
            if name.upper() not in stamps and not name.startswith("PROJECT_GATE") and self.place.search(value.replace("\\", "/").lower()):
                return True
        return False

    def _scripts(self, rec: Record, named: list[str]) -> bool:
        key = tuple(sorted(named))
        if key not in self._reach:
            texts, dirs = set(), set()
            self._reach[key] = (self._reachable(key, texts, dirs), texts, dirs)
        known, texts, dirs = self._reach[key]
        for rel in texts if known else ():
            rec.text.add(rel)
        for rel in dirs if known else ():
            rec.dirs.add(rel)
        return known

    def _reachable(self, named: tuple[str, ...], texts: set[str], dirs: set[str]) -> bool:
        """A script of the checkout, started from outside it: the script, the folder it lies in (a script finds its neighbours through its own
        place) and, again and again, every file of the checkout whose name occurs in one of these texts. False when that cannot be told."""
        names: dict[str, list[str]] | None = None
        todo, seen = list(named), set()
        while todo:
            rel = todo.pop()
            if rel in seen:
                continue
            seen.add(rel)
            full = os.path.join(self.root, rel)
            if not os.path.isfile(full) or len(seen) > 400:
                return False
            texts.add(rel)
            if not rel.endswith((".sh", ".bash", ".sbatch", ".js", ".mjs", ".cjs")):
                continue
            folder = rel.rpartition("/")[0]
            dirs.add(folder or ".")
            with open(full, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            script = rel.endswith((".js", ".mjs", ".cjs"))
            if script and not re.search(r"child_process|(?:node:|[\"'])fs[\"']|\bimport\s*\(|require\((?![\"'])", text):
                # a page's own code: it reaches what it requires; a file name it mentions is one of the reader's folder
                for word in re.findall(r"require\([\"']([^\"']+)[\"']\)|\bfrom\s+[\"']([^\"']+)[\"']", text):
                    near = os.path.normpath(os.path.join(folder, word[0] or word[1])).replace("\\", "/")
                    todo.extend(x for x in (near, near + ".js") if (word[0] or word[1]).startswith(".") and os.path.isfile(os.path.join(self.root, x)))
                continue
            # without comments, the programs given to awk or sed in single quotes, and the labels of a ``case``
            code = re.sub(r"(?m)^\s*#.*$", "", text)
            code = re.sub(r"(?<!-c)(?<=\s)'[^'\n]*'", "''", code)
            code = re.sub(r"(?m)^\s*[^\s()]+\)(?=\s)", "", code)
            if re.search(r"(?m)\s-[a-zA-Z]*[IE][a-zA-Z]*(?=\s|$)", code) and re.search(r"(?i)python|\bpy\b", code):    # an isolated Python is not observed
                return False
            if OPEN_NAME.search(code):                                      # a pattern or a name that is put together: which files cannot be told
                return False
            if names is None:
                names = {}
                done = subprocess.run(["git", "--no-optional-locks", "ls-files", "-z"],
                                      cwd=self.root, capture_output=True, stdin=subprocess.DEVNULL, creationflags=0x08000000 if os.name == "nt" else 0)
                for x in done.stdout.decode("utf-8", "replace").split("\0"):
                    names.setdefault(x.rpartition("/")[2], []).append(x)
            for word in set(FILE_NAME.findall(text)):
                near = f"{folder}/{word}" if folder else word
                hits = [near] if os.path.isfile(os.path.join(self.root, near)) else names.get(word, [])
                if len(hits) > 20:                                          # a name like "config.json": which one is meant cannot be told
                    return False
                todo.extend(hits)
        return True

    def _named(self, line: str) -> list[str] | None:
        """The files of the checkout a command line names; None when it names a folder or something that is not there."""
        text, out = line.replace("\\", "/"), []
        for hit in self.place.finditer(text.lower()):
            at = hit.start()
            end = re.match(r"[^\"';|&<>()*?`$\n]*", text[at:]).end() + at
            words = text[at:end]
            # a path may hold blanks when it is quoted; without quotes it ends at the first one
            quoted = at > 0 and text[at - 1] in "\"'"
            path = words if quoted else words.split(" ", 1)[0]
            rel = self.rel(self.root + path.rstrip("/ ")[hit.end() - at:])
            if rel is None or not os.path.isfile(os.path.join(self.root, rel)):
                return None
            out.append(rel)
        return out

    def _child(self, rec: Record, line: str, cwd: Any, env: Any = None, unseen: bool = False) -> None:
        first = re.match(r'\s*(?:"([^"]+)"|(\S+))', line)
        program = os.path.basename(((first.group(1) or first.group(2)) if first else "").replace("\\", "/")).lower().removesuffix(".exe")
        where = self.rel(str(cwd)) if cwd else self.rel(os.getcwd())
        text = line.replace("\\", "/").lower()
        named = self.place.search(text) is not None
        if unseen:                                                          # ``os.system`` and the like
            if where is not None or named:
                rec.flag("TREE", f"process in the checkout: {line}")
            return
        if re.match(r"(python|py|pythonw)[\d.]*$", program):
            # started outside, with neither argument nor variable that names the checkout (nor its tracer): it cannot know that there is one
            if not JUST_WAITS.fullmatch(line) and (where is not None or named or self._env_names_checkout(env, SHELL_STAMPS)
                                                   and not self._stands_alone(line, str(cwd or os.getcwd()))):
                self._python_child(rec)
            return
        if program in NEUTRAL_PROGRAMS and not named:
            return
        if program == "node" and not named and "/playwright/driver/" in text:  # the browser: its pages come from a server of the test or a
            return                                                          # temporary folder
        if program in RELATIVE_PROGRAMS and not named and (where is None or not LISTS_FOLDER.search(line) and all(
                NO_PLACE.fullmatch(a or b) or self._not_there(str(cwd or os.getcwd()), a or b) for a, b in re.findall(r'"([^"]*)"|(\S+)', line)[1:])):
            return
        if program in MEDIA_PROGRAMS and not named and not ("concat" in line and any(
                self._names_checkout(os.path.join(str(cwd or os.getcwd()), a or b)) for a, b in re.findall(r'-i\s+(?:"([^"]*)"|(\S+))', line))):
            for word in [a or b for a, b in re.findall(r'"([^"]*)"|(\S+)', line)][1:] if where is not None else ():
                rel = self.rel(os.path.join(str(cwd or os.getcwd()), word)) if len(word) < 250 else None
                if rel not in (None, ".") and _kind(os.path.join(self.root, rel)) == "file":
                    rec.files.add(rel)
            return
        if program in ("powershell", "pwsh") and PROCESS_LIST.fullmatch(line):
            return
        if program in ("bash", "sh") and SHELL_PROBE.fullmatch(line):
            return
        if program == "git":
            words = given = [w.strip('"') for w in re.findall(r'"[^"]*"|\S+', line)][1:]
            while words and words[0].startswith("-"):
                if words[0] == "-C" and len(words) > 1:
                    where = self.rel(os.path.join(str(cwd or os.getcwd()), words[1]))
                    words = words[1:]
                elif words[0] == "-c":
                    words = words[1:]
                elif words[0] == "--version":
                    return
                words = words[1:]
            place = next((w.partition("=")[2] or None for w in given if w.startswith(("--git-dir", "--work-tree"))), "")
            if place != "" and (place is None or self.rel(os.path.join(str(cwd or os.getcwd()), place)) is not None or named):
                rec.flag("TREE", f"process in the checkout: {line}")
                return
            if where is None or not words or words[0] in GIT_NEUTRAL and not (words[0] == "rev-parse" and any(":" in w for w in words[1:])):
                return
            if words[0] == "worktree":
                if words[1:2] == ["add"]:                                   # a copy of the checkout that nobody watches
                    rec.flag("TREE", f"process in the checkout: {line}")
                return
            if words[0] == "clone" and not named:                          # from one absolute place outside to another: sees nothing here
                places = [w for w in words[1:] if not w.startswith("-") and ("/" in w or "\\" in w or w.startswith("."))]
                if places and all(os.path.isabs(w) and self.rel(w) is None for w in places):
                    return
            if words[0] in GIT_QUERIES and not any(w.startswith(("--stdin", "--batch")) for w in words):
                rec.queries.add((where, *words))
                return
        if program in SCRIPT_PROGRAMS and named:
            check = SYNTAX_CHECK.fullmatch(line)
            files = self._named(line)
            if files and check and all(self.rel(a or b) in files for a, b in re.findall(r'"([^"]+)"|(\S+)', check.group(1))):
                rec.text.update(files) if not isinstance(rec, NotedRecord) else [rec.text.add(f) for f in files]
                return
            if files and where is None and not self._env_names_checkout(env, ENV_STAMPS) and self._scripts(rec, files):
                return
        if program in SCRIPT_PROGRAMS and where is None and not named and self._led_back(line, str(cwd or os.getcwd())):
            rec.flag("TREE", f"a script outside the checkout names it: {line}")
        if where is not None or named or (program in SCRIPT_PROGRAMS and self._env_names_checkout(env, ENV_STAMPS)):
            rec.flag("TREE", f"process in the checkout: {line}")

    def _led_back(self, line: str, cwd: str) -> bool:
        """A script outside the checkout: does it name the checkout? One that comes through the standard input cannot be seen and counts as if
        it did."""
        words = [a or b for a, b in re.findall(r'"([^"]*)"|(\S+)', line)][1:]
        while words and words[0].startswith("-"):
            if re.fullmatch(r"-[a-z]*c", words[0]):                         # the command itself: ``named`` has looked at it
                return any(self._names_checkout(os.path.join(cwd, w)) for w in re.findall(r"[^\s\"';|&<>()]+\.(?:sh|bash|js)\b", " ".join(words[1:])))
            words = words[1:]
        return self._names_checkout(os.path.join(cwd, words[0])) if words else True

    def _stands_alone(self, line: str, cwd: str) -> bool:
        """``python x.py`` with a script outside the checkout that imports the standard library only and asks for no variable: what the
        environment says about the checkout cannot reach it."""
        words = [a or b for a, b in re.findall(r'"([^"]*)"|(\S+)', line)][1:]
        if not words or words[0].startswith("-"):
            return False
        try:
            text = Path(cwd, words[0]).read_text(encoding="utf-8")
        except (OSError, ValueError):
            return False
        used = re.findall(r"\bimport\s+([\w., ]+)|\bfrom\s+([\w.]+)", text)
        return len(text) < 20_000 and not re.search(r"environ|getenv|__import__|importlib|runpy|exec|subprocess|\bos\b", text) \
            and self.place.search(text.replace("\\", "/").lower()) is None \
            and all(name.strip().split(".")[0].split(" ")[0] in sys.stdlib_module_names for a, b in used for name in (a or b).split(","))

    @staticmethod
    def _not_there(cwd: str, word: str) -> bool:
        """An argument that is no file of the folder and no pattern for some."""
        return len(word) < 250 and not re.search(r"[*?]|\.\.", word) and not any(
            _EXISTS(os.path.join(cwd, part)) for part in {word, *re.split(r"[\s;|&<>()'=]+", word)} if part)

    def _names_checkout(self, script: str) -> bool:
        drive = re.match(r"/([a-zA-Z])/", script)
        script = f"{drive.group(1)}:/{script[3:]}" if drive else script
        try:
            with open(script, encoding="utf-8", errors="replace") as fh:
                return self.place.search(fh.read(2_000_000).replace("\\", "/").lower()) is not None
        except OSError:
            return False

    # --- existence questions (no audit event exists for them) ---------------------------------------------------------------------------
    def _wrap_stat(self) -> None:
        tracer = self

        def wrap(original: Any, content: bool = False) -> Any:
            def asked(path: Any, *a: Any, **k: Any) -> Any:
                rec = tracer.current
                if rec is not None and not isinstance(path, int) and not getattr(tracer._busy, "on", False):
                    tracer._busy.on = True
                    try:
                        rel = tracer.rel(path, content and tracer._size_asked)
                        # "is this a checkout" says nothing about its content; pytest looks at every neighbour of its test file
                        if rel is not None and rel != ".git" and not rel.startswith(".git/") and not tracer._by_pytest():
                            kind = _kind(path)
                            rec.stats.add((rel, kind))
                            if kind == "file" and (rel.lower().endswith(READ_UNSEEN) or content and tracer._size_asked()):
                                rec.files.add(rel)
                    except Exception:  # noqa: BLE001
                        tracer._broken()
                    finally:
                        tracer._busy.on = False
                return original(path, *a, **k)
            asked.__name__ = getattr(original, "__name__", "asked")
            asked.__wrapped__ = original                                    # type: ignore[attr-defined]
            return asked

        os.stat = wrap(os.stat, True)                                       # type: ignore[assignment]
        os.lstat = wrap(os.lstat, True)                                     # type: ignore[assignment]
        os.access = wrap(os.access)                                         # type: ignore[assignment]
        for name in ("exists", "isfile", "isdir", "lexists"):
            if hasattr(os.path, name):
                setattr(os.path, name, wrap(getattr(os.path, name)))

        def noted(original: Any) -> Any:
            @functools.wraps(original)
            def ask(name: Any, package: Any = None) -> Any:
                if isinstance(name, str) and tracer._by_project():
                    tracer.asked_for.add(name if not name.startswith(".") else f"{package}{name}" if package else name)
                return original(name, package)
            return ask

        importlib.util.find_spec = noted(_FIND_SPEC)
        importlib.import_module = noted(_IMPORT)

    @staticmethod
    def _by_pytest() -> bool:
        frame = sys._getframe(2)
        while frame is not None and frame.f_code.co_filename.endswith(("pathlib.py", "gate_trace.py", "genericpath.py", "ntpath.py", "posixpath.py")) \
                and "_pytest" not in frame.f_code.co_filename:
            frame = frame.f_back
        return frame is not None and "_pytest" in frame.f_code.co_filename

    @staticmethod
    def _size_asked() -> bool:
        """Is it the caller who wants size or time of the file, and not a library that only asks whether it is there?"""
        frame = sys._getframe(2)
        while frame is not None and frame.f_code.co_filename.endswith(("pathlib.py", "gate_trace.py", "genericpath.py", "ntpath.py", "posixpath.py")):
            if frame.f_code.co_name in ("exists", "is_file", "is_dir", "is_symlink", "samefile", "resolve", "realpath", "is_mount", "mkdir", "rglob", "glob",
                                        "_select_from", "walk", "expanduser", "owner"):
                return False
            frame = frame.f_back
        return frame is not None and not any(x in frame.f_code.co_filename for x in ("importlib", "_pytest", "pluggy", "shutil.py", "linecache.py", "inspect.py",
                                                                                      "tempfile.py", "glob.py", "zipimport"))

    def _wrap_open(self) -> None:
        """Marks an ``open`` that reads text with universal newlines, for the audit hook that follows within the same call."""
        original, busy = io.open, self._busy

        def marked(file: Any, mode: str = "r", buffering: int = -1, encoding: Any = None, errors: Any = None, newline: Any = None,
                   closefd: bool = True, opener: Any = None) -> Any:
            if newline is not None or not isinstance(mode, str) or "b" in mode or "+" in mode or opener is not None or getattr(busy, "on", False):
                return original(file, mode, buffering, encoding, errors, newline, closefd, opener)
            try:
                busy.text = os.fspath(file) if not isinstance(file, int) else None
            except TypeError:
                busy.text = None
            try:
                return original(file, mode, buffering, encoding, errors, newline, closefd, opener)
            finally:
                busy.text = None

        marked.__name__ = marked.__qualname__ = "open"
        marked.__module__ = "io"
        marked.__doc__ = original.__doc__
        marked.__wrapped__ = original                                       # type: ignore[attr-defined]
        if builtins.open is original:
            builtins.open = marked                                          # type: ignore[assignment]
        io.open = marked                                                    # type: ignore[assignment]

    # --- life cycle --------------------------------------------------------------------------------------------------------------------
    def start(self) -> None:
        mon = sys.monitoring
        mon.use_tool_id(TOOL, "project-gate")
        mon.register_callback(TOOL, mon.events.PY_START, self._started)
        mon.set_events(TOOL, mon.events.PY_START)
        self._wrap_stat()
        self._wrap_open()
        sys.addaudithook(self._audit)
        self.active = True

    def stop(self) -> None:
        self._close()
        self.current = None
        try:
            sys.monitoring.set_events(TOOL, 0)
            sys.monitoring.free_tool_id(TOOL)
        except ValueError:
            pass


def start_in_child() -> None:
    """In a Python child of a traced test: a start mark at once, every observation as it happens (``NotedRecord``), the whole record at a normal
    exit."""
    folder, ctx, root = os.environ.get(ENV_DIR), os.environ.get(ENV_CTX), os.environ.get(ENV_ROOT)
    if not folder or not ctx or not root or not os.path.isdir(folder):
        return
    stem = os.path.join(folder, f"{ctx}.{os.getpid()}.{time.time_ns()}")
    tracer = Tracer(root)
    record = NotedRecord(stem + ".notes")                                   # first the place for the notes, then the mark that promises them
    with open(stem + ".start", "w", encoding="utf-8"):
        pass
    tracer.current = record
    tracer.start()

    def finish() -> None:
        tracer._close()
        body = record.plain()
        with open(stem + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(body, fh)
        os.replace(stem + ".tmp", stem + ".json")

    atexit.register(finish)


def collect_children(folder: str | os.PathLike[str], ctx: str, record: Record) -> None:
    """Adds what the children of this module saw. A child without a record (killed, started isolated, or running a copy of the project) can
    have read anything in the checkout: TREE, the result then counts for the unchanged checkout only."""
    marks = [p for p in Path(folder).glob(f"{ctx}.*.start")]
    expected, bodies = record.children, 0
    for mark in marks:
        body, notes = mark.with_suffix(".json"), mark.with_suffix(".notes")
        try:
            got = json.loads(body.read_text(encoding="utf-8")) if body.is_file() else read_notes(notes)
        except (OSError, ValueError):
            record.flag("TREE", "a Python child did not end normally")
            continue
        bodies += 1
        expected += got["children"]
        record.executed.update((a, b) for a, b in got["executed"])
        record.files.update(got["files"])
        record.text.update(got["text"])
        record.stats.update((a, b) for a, b in got["stats"])
        record.dirs.update(got["dirs"])
        record.queries.update(tuple(q) for q in got["queries"])
        record.writes.update(got["writes"])
        record.outside.update(got["outside"])
        for name in got["flags"]:
            record.flag(name, "child: " + got["why"].get(name, ""))
        for done in (body, mark, notes):
            try:
                done.unlink(missing_ok=True)
            except OSError:                                                # a grandchild that still runs holds its notes
                pass
    if len(marks) < expected:
        record.flag("TREE", f"{expected - len(marks)} Python child process(es) without a record")


__all__ = ["ENV_CTX", "ENV_DIR", "ENV_ROOT", "Record", "Tracer", "collect_children", "start_in_child"]
