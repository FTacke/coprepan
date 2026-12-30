"""Fingerprints of the code a test depends on (gate architecture, 2026-12-28; rebuilt 2026-12-29).

Every test module runs in a process of its own, so the record names every project file that was loaded and every function that ran
(``gate_trace``). What of those files counts is decided by *names*, not by following imports:

* of a function that ran: its whole text;
* of every loaded file: the statements that do something when it is loaded (calls, registrations, decorators, blocks);
* every constant, class, import and function signature of a loaded file whose NAME occurs in one of the texts above, and in turn whatever
  is named in those. It does not matter through which import, alias, re-export, ``*`` or dynamic load the name was reached.

So a formatting change, a comment, the body of a function that did not run and a new definition nobody names change nothing.

Standard library only; imports nothing of the project."""

from __future__ import annotations

import ast
import functools
import hashlib
import os
import pickle
import re
import subprocess
import tempfile
import threading
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Iterable

INDEX_VERSION = 9
SWEEP_VERSION = 3
REST = "<rest>"                     # what a file does when it is loaded
CLASSES = "<classes>"               # its classes that inherit from others: they count for everybody only where a base class acts on them
ALL = "<all>"                       # the whole text of a file
CODE_ROOTS = ("src/", "scripts/", "tests/", "")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def text_digest(data: bytes) -> str:
    """Digest of what a reader with universal newlines sees: the same for a checkout with LF and one with CRLF. Only for content that was
    read that way (``gate_trace``: ``text``) and for Python source, whose line ends the compiler does not see either."""
    return digest(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n") if b"\r" in data else data)


#: git questions about one commit or object named in full or by at least seven hex digits: the answer can never change
_OBJECT = re.compile(r"[0-9a-f]{7,40}(?:\^\{\w+\})?(?::.*)?")


def fixed_answer(words: tuple[str, ...]) -> bool:
    rest = [w for w in words[2:] if not w.startswith("-")]
    if words[1] == "cat-file":
        rest = [w for w in rest if w not in ("blob", "commit", "tree", "tag")]
        return "--filters" not in words and "--textconv" not in words and len(rest) == 1 and _OBJECT.fullmatch(rest[0]) is not None
    if words[1] in ("show", "archive", "ls-tree"):
        return bool(rest) and _OBJECT.fullmatch(rest[0]) is not None and (words[1] != "show" or len(rest) == 1)
    return False


def sweep_of(words: tuple[str, ...]) -> tuple[tuple[str, ...], tuple[str, ...]] | None:
    """(options, pathspec) of a ``git grep`` whose answer depends on nothing but the files in its scope; None for every other question."""
    if tuple(words[:2]) != (".", "grep") or "--" not in words:
        return None
    cut = words.index("--")
    options, spec, bare, i = tuple(words[2:cut]), tuple(words[cut + 1:]), 0, 2
    while i < cut:
        if words[i] == "-e":
            i += 1
        elif not words[i].startswith("-"):
            bare += 1
        elif words[i] not in ("-l", "-z", "-a", "-E", "-F", "-i", "-h", "-o", "-n", "-lE", "--untracked", "--no-exclude-standard"):
            return None
        i += 1
    return (options, spec) if bare == ("-e" not in options) else None


# --- definitions of one file -------------------------------------------------------------------------------------------------------------

#: calls in the value of a constant that register nothing and only compute
HARMLESS_CALLS = frozenset("""Path PurePath PurePosixPath compile frozenset set dict tuple list sorted namedtuple TypeVar getLogger timedelta date datetime
    range len str int float bool bytes MappingProxyType Decimal Fraction min max sum abs round zip enumerate reversed any all map filter join resolve get items
    keys values split rsplit partition rpartition strip lstrip rstrip getenv lower upper format encode decode replace fromkeys union with_name with_suffix
    absolute as_posix expanduser parse_args literal_eval escape startswith endswith dirname basename abspath normpath normcase isoformat strftime
    fromisoformat timezone ZoneInfo itemgetter attrgetter partial copy deepcopy NewType cast object isinstance""".split())
PLAIN_BASES = frozenset("""object Exception RuntimeError ValueError KeyError TypeError OSError LookupError ArithmeticError PermissionError FileNotFoundError
    TimeoutError NotImplementedError AssertionError ConnectionError BaseException NamedTuple TypedDict Protocol ABC Enum IntEnum StrEnum str int float dict
    list tuple set Generic Structure Thread TestCase""".split())
#: decorators that change only the function they stand on; it counts with them as soon as it runs or is named
PLAIN_DECORATORS = frozenset("""property staticmethod classmethod cached_property cache lru_cache wraps contextmanager dataclass total_ordering
    abstractmethod setter getter deleter overload final override""".split())
_IDENTIFIER = re.compile(r"[A-Za-z_]\w*")
_NAMELIKE = re.compile(r"[\w.:/\\-]{1,200}")


def _dump(node: ast.AST) -> str:
    return ast.dump(node, annotate_fields=False, include_attributes=False)


def _is_doc(st: ast.AST) -> bool:
    return isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant) and isinstance(st.value.value, str)


class _Names(ast.NodeVisitor):
    """Every name a piece of code mentions: names, attributes, keywords, imported names and words in strings that could be names.
    ``*x``: everything in ``x`` is looked through (``vars(x)``, ``dir(x)``, ``getattr(x, <computed>)``, ``x.__dict__``)."""

    def __init__(self) -> None:
        self.names: set[str] = set()

    def generic_visit(self, node: ast.AST) -> None:
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and _is_doc(body[0]) and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            for name, value in ast.iter_fields(node):
                for child in (value[1:] if name == "body" else value if isinstance(value, list) else [value]):
                    if isinstance(child, ast.AST):
                        self.visit(child)
            return
        super().generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        self.names.add(node.id)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self.names.add(node.attr)
        if node.attr == "__dict__" and isinstance(node.value, ast.Name):
            self.names.add("*" + node.value.id)
        self.visit(node.value)

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str) and _NAMELIKE.fullmatch(node.value):
            self.names.update(_IDENTIFIER.findall(node.value))

    def visit_Call(self, node: ast.Call) -> None:
        called = node.func.id if isinstance(node.func, ast.Name) else node.func.attr if isinstance(node.func, ast.Attribute) else ""
        if called in ("vars", "dir", "getmembers", "getattr", "hasattr") and node.args:
            first = node.args[0]
            asked = node.args[1] if len(node.args) > 1 and called in ("getattr", "hasattr") else None
            if asked is None or not isinstance(asked, ast.Constant):
                last = first.id if isinstance(first, ast.Name) else first.attr if isinstance(first, ast.Attribute) else None
                if last:
                    self.names.add("*" + last)
        self.generic_visit(node)

    def visit_keyword(self, node: ast.keyword) -> None:
        if node.arg:
            self.names.add(node.arg)
        self.visit(node.value)

    def visit_arg(self, node: ast.arg) -> None:
        self.names.add(node.arg)
        if node.annotation is not None:
            self.visit(node.annotation)

    def visit_Global(self, node: ast.Global) -> None:
        self.names.update(node.names)

    def visit_Import(self, node: ast.Import) -> None:
        for bound, module, attr, _ in _import_rows(node):
            self.names.add(bound)
            self.names.update(_IDENTIFIER.findall(f"{module} {attr or ''}"))

    visit_ImportFrom = visit_Import                                        # type: ignore[assignment]


def names_in(nodes: Iterable[ast.AST]) -> frozenset[str]:
    v = _Names()
    for n in nodes:
        v.visit(n)
    return frozenset(v.names)


def _import_rows(node: ast.AST) -> list[tuple[str, str, str | None, int]]:
    """(bound name, module, name in it or None, level)"""
    rows: list[tuple[str, str, str | None, int]] = []
    if isinstance(node, ast.Import):
        for a in node.names:
            rows.append((a.asname or a.name.split(".")[0], a.name, None, 0))
    elif isinstance(node, ast.ImportFrom):
        for a in node.names:
            rows.append((a.asname or a.name, node.module or "", a.name, node.level))
    return rows


def _computes_only(node: ast.AST) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            called = n.func.id if isinstance(n.func, ast.Name) else n.func.attr if isinstance(n.func, ast.Attribute) else ""
            if called not in HARMLESS_CALLS:
                return False
        elif isinstance(n, (ast.NamedExpr, ast.Await, ast.Yield, ast.YieldFrom)):
            return False
    return True


def index_source(text: str, imported_alone: bool = False) -> dict[str, Any]:
    """The definitions of one file. ``imported_alone``: every run of the gate imports this file once by itself (``src/``), so a definition that
    only stops the import needs no test that names it.

    ``run``: function -> (hash, names); ``named``: name -> [(key, hash, names)]; ``rest``: (hash, names); ``lambdas``: keys with a lambda;
    ``imports``: rows; ``defined``: every name; ``bound``: imported name -> last part of what it stands for."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")                                    # an invalid escape in a script is not this tool's subject
        tree = ast.parse(text)
    run: dict[str, list[ast.AST]] = {}
    signatures: dict[str, list[str]] = {}
    docs: list[str] = []
    values: dict[str, list[tuple[str, list[ast.AST], int]]] = {}            # constant or class -> [(text, nodes, position)]
    always: list[tuple[str, list[ast.AST], int]] = []
    imports: list[tuple[str, str, str | None, int]] = []
    position: dict[str, int] = {}
    lambdas: set[str] = set()
    inherit: list[tuple[str, list[ast.AST], int]] = []
    at = 0

    def function(node: Any, prefix: str) -> list[ast.AST]:
        """Registers the function; returns what is evaluated when it is defined (decorators, defaults)."""
        key = prefix + node.name
        run.setdefault(key, []).append(node)
        a = node.args
        signatures.setdefault(key, []).append("".join(_dump(d) for d in node.decorator_list) + _dump(a) + type(node).__name__ + (_dump(node.returns) if node.returns else ""))
        if node.body and _is_doc(node.body[0]):
            docs.append(key + _dump(node.body[0]))
        extra = [*node.decorator_list, *a.defaults, *[d for d in a.kw_defaults if d is not None]]
        # a default that is a plain value, and in ``src/`` one that only computes, does nothing while the file is loaded
        return [n for n in extra if not (_literal(n) or imported_alone and (_plain_decorator(n) if n in node.decorator_list else _computes_only(n)))]

    def klass(node: ast.ClassDef, prefix: str) -> list[ast.AST]:
        """Registers its methods; returns everything else of it."""
        name = prefix + node.name
        out: list[ast.AST] = [*node.decorator_list, *node.bases, *node.keywords]
        for st in node.body:
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out.extend(function(st, name + "."))
                out.append(ast.Constant(f"def.{st.name}"))
            elif isinstance(st, ast.ClassDef):
                out.append(ast.Constant(f"class.{st.name}"))
                out.extend(klass(st, name + "."))
            elif _is_doc(st):
                docs.append(name + _dump(st))
            else:
                out.append(st)
        return out

    def value(name: str, nodes: list[ast.AST], what: str = "") -> None:
        values.setdefault(name, []).append((what + "".join(_dump(n) for n in nodes), nodes, at))
        if any(isinstance(x, ast.Lambda) for n in nodes for x in ast.walk(n)):
            lambdas.add(name)

    def acts(name: str, nodes: list[ast.AST]) -> None:
        always.append((name + "".join(_dump(n) for n in nodes), nodes, at))

    def statements(body: list[ast.stmt], nested: bool) -> None:
        nonlocal at
        for st in body:
            at += 1
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                extra = function(st, "")
                if extra:
                    acts(st.name, extra)
                position[st.name] = at
            elif isinstance(st, ast.ClassDef):
                nodes = klass(st, "")
                bases = {b.id if isinstance(b, ast.Name) else b.attr if isinstance(b, ast.Attribute) else "?" for b in st.bases}
                value(st.name, nodes, "class")
                if st.decorator_list and not all("dataclass" in _dump(d) or "total_ordering" in _dump(d) for d in st.decorator_list) \
                        or st.keywords or not imported_alone:
                    acts(st.name, nodes)
                elif bases - PLAIN_BASES:                                   # a base class can register it somewhere
                    inherit.append((st.name + "".join(_dump(n) for n in nodes), nodes, at))
                position[st.name] = at
            elif isinstance(st, (ast.Import, ast.ImportFrom)):
                imports.extend(_import_rows(st))
                for row in _import_rows(st):
                    position[row[0]] = at
            elif _is_doc(st):
                docs.append(_dump(st))
            elif isinstance(st, (ast.Assign, ast.AnnAssign)) and not nested \
                    and all(isinstance(t, ast.Name) for t in (st.targets if isinstance(st, ast.Assign) else [st.target])):
                for t in st.targets if isinstance(st, ast.Assign) else [st.target]:
                    nodes = [n for n in (getattr(st, "annotation", None), st.value) if n is not None]
                    value(t.id, nodes)
                    if st.value is not None and not (_literal(st.value) or imported_alone and _computes_only(st.value)):
                        acts(t.id, nodes)
                    position[t.id] = at
            elif isinstance(st, ast.Assign) and not nested and _names_only(st.targets) and (_literal(st.value) or imported_alone and _computes_only(st.value)):
                for n in _names_only(st.targets):                           # ``A, B = 1, 2``
                    value(n, [st])
                    position[n] = at
            else:
                if not nested:
                    acts("", [st])                                          # as a whole, and what it defines one by one
                    for n in ast.walk(st):
                        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                            position.setdefault(n.id, at)
                            value(n.id, [st])
                for block in (getattr(st, "body", []), getattr(st, "orelse", []), getattr(st, "finalbody", []),
                              *[h.body for h in getattr(st, "handlers", [])], *[c.body for c in getattr(st, "cases", [])]):
                    if isinstance(block, list):
                        statements(block, True)

    statements(tree.body, False)

    def finish(rows: list[tuple[str, list[ast.AST], int]]) -> tuple[str, frozenset[str]]:
        """Hash and names; a name that is defined only further down in the file counts with the hash (it is not there yet at that moment)."""
        used = [names_in(nodes) for _, nodes, _ in rows]
        later = [sorted(n for n in names if position.get(n, 0) > pos) for names, (_, _, pos) in zip(used, rows)]
        body = "\n".join(f"{text}|{late}" for (text, _, _), late in zip(rows, later))
        return digest(body.encode("utf-8", "surrogatepass")), frozenset().union(*used)

    named: dict[str, list[tuple[str, str, frozenset[str]]]] = {}
    acting = [(digest(text.encode("utf-8", "surrogatepass")), names_in(nodes), pos) for text, nodes, pos in always]
    for name, rows in values.items():
        sha, used = finish(rows)
        # what was done to the things it is computed from before it was computed: ``A.append(1)`` above or below ``B = len(A)``
        before = [d for d, names, pos in acting if any(pos < at_ and names & used for _, _, at_ in rows)]
        named.setdefault(name, []).append((name, digest((sha + repr(before)).encode()) if before else sha, used))
    for key, texts in signatures.items():                                   # with what its defaults and decorators name
        used = names_in([x for n in run[key] for x in (n.args, *n.decorator_list)])
        named.setdefault(key.rpartition(".")[2], []).append((key + "()", digest("\n".join(texts).encode("utf-8", "surrogatepass")), used))
    ran = {key: (digest("\n".join(_dump(n) for n in nodes).encode("utf-8", "surrogatepass")), names_in(nodes)) for key, nodes in run.items()}
    rest = finish(always)
    own = set(rest[1]).union(*(n for _, n in ran.values()), *(e[2] for rows in named.values() for e in rows))
    silent = []
    for row in dict.fromkeys(imports):
        entry = (f"import {row[0]}", digest(repr([r for r in imports if r[0] == row[0]]).encode()), frozenset(_IDENTIFIER.findall(f"{row[1]} {row[2] or ''}")))
        if row[0] not in own:                                               # nothing here uses it: a re-export, or it is loaded for what it does
            silent.append(row)
        if entry not in named.setdefault(row[0], []):
            named[row[0]].append(entry)
    if silent:
        rest = digest((rest[0] + repr(sorted(silent, key=repr))).encode()), rest[1] | ({"__all__"} if any(r[2] == "*" for r in silent) else frozenset())
    if docs:
        named.setdefault("__doc__", []).append(("__doc__", digest("\n".join(docs).encode("utf-8", "surrogatepass")), frozenset()))
    bound = {}
    for node in ast.walk(tree):                                             # also inside functions
        for b, module, attr, _ in _import_rows(node):
            bound.setdefault(b, set()).add(attr or module.rpartition(".")[2])
    hooks = any(k.rpartition(".")[2] in ("__init_subclass__", "__set_name__", "__prepare__", "__instancecheck__") for k in run) or any(
        isinstance(n, ast.ClassDef) and any(isinstance(b, ast.Name) and (b.id == "type" or b.id.endswith("Meta")) for b in n.bases) for n in ast.walk(tree))
    return {"run": ran, "named": named, "rest": rest, "classes": finish(inherit) if inherit else None, "hooks": hooks, "lambdas": tuple(sorted(lambdas)), "imports": tuple(imports),
            "defined": frozenset(position) | frozenset(run) | frozenset(values), "bound": bound}


def _names_only(targets: list[ast.expr]) -> list[str]:
    """The names an assignment binds; nothing when it writes anywhere else (``a.b = ``, ``a[1] = ``)."""
    out: list[str] = []
    for t in targets:
        for x in (t.elts if isinstance(t, (ast.Tuple, ast.List)) else [t]):
            if not isinstance(x, ast.Name):
                return []
            out.append(x.id)
    return out


def _plain_decorator(node: ast.AST) -> bool:
    called = node.func if isinstance(node, ast.Call) else node
    name = called.id if isinstance(called, ast.Name) else called.attr if isinstance(called, ast.Attribute) else ""
    return name in PLAIN_DECORATORS and (not isinstance(node, ast.Call) or all(_computes_only(x) for x in (*node.args, *node.keywords)))


def _literal(node: ast.AST) -> bool:
    return all(isinstance(n, (ast.Constant, ast.Tuple, ast.List, ast.Set, ast.Dict, ast.UnaryOp, ast.USub, ast.UAdd, ast.Load)) for n in ast.walk(node))


def code_key(qualname: str, index: dict[str, Any]) -> str:
    """The definition a code object belongs to: ``f.<locals>.g`` -> ``f``; the body of a class or of the file, a lambda or comprehension outside
    a function -> the rest."""
    key = qualname.split(".<locals>", 1)[0]
    if key in index["run"]:
        return key
    return "<lambda>" if "<lambda>" in key or "<genexpr>" in key else REST


def _in_bundles(fn: Any, items: list[str]) -> list[tuple[str, Any]]:
    """``(item, fn(item))`` from 16 threads; a thread gets a bundle, because handing over one small file costs as much as reading it."""
    size = max(1, min(256, len(items) // 64))
    bundles = [items[i:i + size] for i in range(0, len(items), size)]
    with ThreadPoolExecutor(16) as pool:
        return [row for rows in pool.map(lambda b: [(x, fn(x)) for x in b], bundles) for row in rows]


class Tree:
    """The files of one checkout, read once. ``cache`` keeps the parsed index of a file by its content."""

    def __init__(self, root: Path, cache: Path | None = None) -> None:
        self.root = Path(root)
        self.cache_path = cache
        self._cache: dict[str, dict[str, Any]] = {}
        self._dirty = False
        if cache is not None and cache.is_file():
            try:
                version, rows = pickle.loads(cache.read_bytes())
                self._cache = {k: v for k, v in rows.items() if "run" in v and "named" in v} if version == INDEX_VERSION else {}
            except Exception:  # noqa: BLE001 - a damaged cache is only slower
                self._cache = {}
        self._left_out: dict[str, str] = {}                                # tracked files a sparse checkout leaves out: path -> blob
        self._left_out_dirs: dict[str, set[str]] = {}
        self._blobs: subprocess.Popen | None = None
        self._raw: dict[str, str | None] = {}
        self._text: dict[str, str] = {}
        self._query: dict[tuple[str, ...], str] = {}
        self._at_first: dict[tuple[str, ...], str | None] = {}              # answers before the run, for every ``ask_again`` of it
        self._index: dict[str, dict[str, Any] | None] = {}
        self._listing: dict[str, str] = {}
        self._exists: dict[str, str] = {}
        self._lock, self._locks = threading.Lock(), {}
        self._names_seen: dict[tuple[str, ...], frozenset[str] | None] = {}
        self._now: tuple[str, dict[str, str]] | None = None
        self._sweeps: dict[tuple[str, ...], dict[str, Any]] = {}
        self._sweeps_dirty = False
        self._others: tempfile.TemporaryDirectory | None = None
        self._sweeps_path = cache.with_name("searches_v1.pickle") if cache is not None else None
        if self._sweeps_path is not None:
            try:
                version, rows = pickle.loads(self._sweeps_path.read_bytes())
                fields = {"commit", "loose", "read", "found", "answer", "scope"}
                self._sweeps = {k: v for k, v in rows.items() if set(v) == fields} if version == SWEEP_VERSION else {}
            except Exception:  # noqa: BLE001 - without it every search runs in full
                self._sweeps = {}
        self._module: dict[tuple[str, int, str], str | None] = {}
        self._instead: dict[str, list[str]] = {}

    # --- files -------------------------------------------------------------------------------------------------------------------------
    def use_left_out(self, rows: dict[str, str]) -> None:
        """A sparse checkout: judge the files it leaves out by their committed content, as a complete checkout holds them."""
        self._left_out = rows
        for path in rows:
            while path:
                parent, _, name = path.rpartition("/")
                known = self._left_out_dirs.setdefault(parent, set())
                if name in known:
                    break
                known.add(name)
                path = parent

    def _blob(self, oid: str) -> bytes:
        if self._blobs is None:
            self._blobs = subprocess.Popen(["git", "cat-file", "--batch"], cwd=self.root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                           creationflags=0x08000000 if os.name == "nt" else 0)
        self._blobs.stdin.write(oid.encode() + b"\n")
        self._blobs.stdin.flush()
        head = self._blobs.stdout.readline().split()
        if len(head) != 3:
            raise OSError(f"no object {oid}")
        data = self._blobs.stdout.read(int(head[2]))
        self._blobs.stdout.read(1)
        return data

    def _forget_others(self) -> None:
        if self._others is not None:
            self._others.cleanup()
            self._others = None

    def close(self) -> None:
        self._forget_others()
        self._names_seen = {}
        if self._blobs is not None:
            self._blobs.stdin.close()
            self._blobs.stdout.close()
            self._blobs.wait()
            self._blobs = None

    def preload(self, rels: Iterable[str]) -> None:
        """Read many files at once: on Windows most of the time per file is waiting for the virus scanner."""
        todo = [r for r in set(rels) if r not in self._raw and r not in self._left_out]

        def one(rel: str) -> tuple[str, str]:
            try:
                with open(os.path.join(self.root, rel), "rb", buffering=0) as fh:
                    data = fh.read()
            except OSError:
                return "ABSENT", "ABSENT"
            raw = digest(data)
            return raw, text_digest(data) if b"\r" in data else raw

        for rel, (raw, text) in _in_bundles(one, todo):
            self._raw[rel], self._text[rel] = raw, text

    def ask_early(self, questions: Iterable[tuple[str, ...]]) -> None:
        """What git can answer while the files are still being read: every question but the searches, and for those the names of their files."""
        questions = {tuple(q) for q in questions}
        sweeps = {q: sweep_of(q) for q in questions if not self._left_out}
        jobs: list[Any] = [self._present] if any(sweeps.values()) else []
        jobs += [functools.partial(self._scope, *a) for a in {(s[1], "--untracked" in s[0], "--no-exclude-standard" in s[0]) for s in sweeps.values() if s}]
        jobs += [functools.partial(self.query, q) for q in questions if not sweeps.get(q)]
        with ThreadPoolExecutor(12) as pool:
            for job in [pool.submit(j) for j in jobs]:
                job.result()

    def _scope(self, spec: tuple[str, ...], untracked: bool, ignored: bool) -> tuple[frozenset[str] | None, frozenset[str] | None]:
        """(tracked, other) files a pathspec names, as git itself understands it."""
        tracked = self._names("ls-files", "-z", "--", *spec)
        if not untracked:
            return tracked, frozenset()
        if not ignored:
            return tracked, self._names("ls-files", "-z", "--others", "--exclude-standard", "--", *spec)
        return tracked, self._names("ls-files", "-z", "--", *spec, index=self._others_index())

    def _others_index(self) -> str:
        """One walk over the checkout instead of one per search: every untracked and ignored file (without compiled Python) in an index of its
        own, which git then asks with each pathspec."""
        with self._lock_for("others"):
            if self._others is None:
                rows = self._git("ls-files", "-z", "--others")[1].split(b"\0")
                self._others = tempfile.TemporaryDirectory(prefix="gate-others-", ignore_cleanup_errors=True)
                path = os.path.join(self._others.name, "index")
                body = b"".join(b"100644 " + b"1" * 40 + b" 0\t" + r + b"\0" for r in rows if r and not r.endswith((b"/", b".pyc")))
                rc, _ = self._git("update-index", "-z", "--index-info", index=path, given=body)
                if rc:
                    raise RuntimeError("the list of untracked files could not be written")
            return os.path.join(self._others.name, "index")

    def code_state(self, files: Iterable[str]) -> str:
        """The text of the files the closure of a run goes through, as one digest: while it is the same, so is the closure."""
        return digest("\n".join([str(INDEX_VERSION), *(f"{f} {self.text(f)}" for f in sorted(files))]).encode("utf-8", "surrogateescape"))

    def preload_queries(self, questions: Iterable[tuple[str, ...]]) -> None:
        """Ask many git questions at the same time: nearly all of the time is the start of a process."""
        todo = [q for q in {tuple(q) for q in questions} if q not in self._query and not fixed_answer(q)]
        with ThreadPoolExecutor(12) as pool:
            list(pool.map(self.query, todo))

    def raw(self, rel: str) -> str:
        """Digest of the bytes; ``ABSENT`` without the file."""
        if rel not in self._raw:
            try:
                data = self._blob(self._left_out[rel]) if rel in self._left_out else (self.root / rel).read_bytes()
                self._raw[rel], self._text[rel] = digest(data), text_digest(data)
            except OSError:
                self._raw[rel] = self._text[rel] = "ABSENT"
        return self._raw[rel]

    def text(self, rel: str) -> str:
        """Digest of the text, whatever its line ends; ``ABSENT`` without the file."""
        self.raw(rel)
        return self._text[rel]

    def is_left_out(self, rel: str) -> bool:
        return rel in self._left_out or rel in self._left_out_dirs

    def exists(self, rel: str) -> str:
        if rel not in self._exists:
            p = os.path.join(self.root, rel)
            self._exists[rel] = "file" if rel in self._left_out else "dir" if os.path.isdir(p) or rel in self._left_out_dirs \
                else "file" if os.path.lexists(p) else "ABSENT"
        return self._exists[rel]

    def preload_listings(self, rels: Iterable[str]) -> None:
        self._listing.update(_in_bundles(self._list, sorted(set(rels) - set(self._listing))))

    def listing(self, rel: str) -> str:
        if rel not in self._listing:
            self._listing[rel] = self._list(rel)
        return self._listing[rel]

    def _list(self, rel: str) -> str:
        more = self._left_out_dirs.get("" if rel == "." else rel, set())
        try:
            names = {n for n in os.listdir(os.path.join(self.root, rel)) if n not in ("__pycache__", ".pytest_cache")
                     and not n.endswith(".egg-info")}                      # only where the project is installed; what a test reads in it counts as a file
        except OSError:
            if not more:
                return "ABSENT"
            names = set()
        return digest("\n".join(sorted(names | more)).encode("utf-8", "surrogatepass"))

    def query(self, words: tuple[str, ...]) -> str:
        """Digest of the answer of a read-only git question, asked again in this checkout: ``(folder, "ls-files", ...)``."""
        words = tuple(words)
        if fixed_answer(words):
            return "fixed"
        if words not in self._query:
            sweep = sweep_of(words) if not self._left_out else None
            answer = self._sweep(words, *sweep) if sweep is not None else None
            if answer is not None:
                self._query[words] = answer
                return answer
            try:
                done = subprocess.run(["git", "--no-optional-locks", *words[1:]], cwd=os.path.join(self.root, words[0]), capture_output=True,
                                      stdin=subprocess.DEVNULL, creationflags=0x08000000 if os.name == "nt" else 0)
                self._query[words] = f"{done.returncode}:{digest(done.stdout)}"
            except OSError:                                                # its folder is not there
                self._query[words] = "ABSENT"
        return self._query[words]

    # --- searches through the repository -----------------------------------------------------------------------------------------------
    # A search reads up to 70,000 files, and there are about twenty of them. The file names one found are kept together with the commit and
    # the uncommitted files they were found in; the next time only the files that differ since then are searched again. Which files differ
    # is not left to time stamps alone: git's comparison of the commits and its status, and on top the content of every file that was read
    # for any other reason (all code, and everything a test looked at).

    def _git(self, *args: str, index: str | None = None, given: bytes = b"") -> tuple[int, bytes]:
        done = subprocess.run(["git", "--no-optional-locks", *args], cwd=self.root, capture_output=True, input=given,
                              env={**os.environ, "GIT_INDEX_FILE": index} if index else None, creationflags=0x08000000 if os.name == "nt" else 0)
        return done.returncode, done.stdout

    def _names(self, *args: str, index: str | None = None) -> frozenset[str] | None:
        key = (*args, bool(index))
        with self._lock_for(("names", *key)):
            if key not in self._names_seen:
                rc, out = self._git(*args, index=index)
                self._names_seen[key] = None if rc else frozenset(x for x in out.decode("utf-8", "surrogateescape").split("\0") if x)
            return self._names_seen[key]

    def _lock_for(self, key: Any) -> threading.Lock:
        with self._lock:
            return self._locks.setdefault(key, threading.Lock())

    def _present(self) -> tuple[str, dict[str, str]]:
        """The commit, and the content of every file git calls changed or untracked."""
        with self._lock_for("present"):
            if self._now is None:
                commit = self._git("rev-parse", "HEAD")[1].decode().strip()
                rows = self._git("status", "--porcelain", "-z", "--untracked-files=all", "--no-renames")[1].decode("utf-8", "surrogateescape")
                self._now = commit, {r[3:]: self._content(r[3:]) for r in rows.split("\0") if r}
            return self._now

    def _content(self, rel: str) -> str:
        try:
            return digest(Path(self.root, rel).read_bytes())
        except OSError:
            return "ABSENT"

    def _sweep(self, words: tuple[str, ...], options: tuple[str, ...], spec: tuple[str, ...]) -> str | None:
        commit, dirty = self._present()
        scope, others = self._scope(spec, "--untracked" in options, "--no-exclude-standard" in options)
        if not commit or scope is None or others is None or len(others) > 3000:
            return None
        # every file that is not as committed, in the scope or not: one that is taken out of the index leaves the scope and can come back
        loose = {**dirty, **{f: dirty.get(f) or self._content(f) for f in others}}
        scope = scope | others
        read = {f: self._raw[f] for f in scope if self._raw.get(f) is not None}
        only_names = "-l" in options
        found: set[str] | None = None
        old = self._sweeps.get(words)
        if old is not None:
            moved = self._names("diff", "--name-only", "--no-renames", "-z", old["commit"], commit, "--")
            if moved is not None:
                changed = (moved | {f for f in {*loose, *old["loose"]} if loose.get(f) != old["loose"].get(f)}
                           | {f for f, d in read.items() if old["read"].get(f, d) != d}) & scope
                if not changed and old["scope"] == digest("\0".join(sorted(scope)).encode("utf-8", "surrogateescape")) and not only_names:
                    return self._keep_sweep(words, commit, loose, read, scope, old["found"], old["answer"])
                if only_names and len(changed) <= 2000:
                    found = {f for f in old["found"] if f in scope and f not in changed}
                    ordered = sorted(changed)
                    for i in range(0, len(ordered), 100):
                        rc, out = self._git("--literal-pathspecs", "grep", *options, *(() if "-z" in options else ("-z",)), "--", *ordered[i:i + 100])
                        if rc not in (0, 1):
                            return None
                        found.update(x for x in out.decode("utf-8", "surrogateescape").split("\0") if x)
        if only_names:
            if found is None:
                rc, out = self._git("grep", *options, *(() if "-z" in options else ("-z",)), "--", *spec)
                if rc not in (0, 1):
                    return None
                found = {x for x in out.decode("utf-8", "surrogateescape").split("\0") if x in scope}
            return self._keep_sweep(words, commit, loose, read, scope, found, "found:" + digest("\0".join(sorted(found)).encode("utf-8", "surrogateescape")))
        rc, out = self._git(*words[1:])
        return self._keep_sweep(words, commit, loose, read, scope, set(), f"{rc}:{digest(out)}") if rc in (0, 1) else None

    def _keep_sweep(self, words: tuple[str, ...], commit: str, loose: dict[str, str], read: dict[str, str], scope: Iterable[str], found: set[str],
                    answer: str) -> str:
        with self._lock:
            self._sweeps[words] = {"commit": commit, "loose": loose, "read": read, "found": found, "answer": answer,
                                   "scope": digest("\0".join(sorted(scope)).encode("utf-8", "surrogateescape"))}
            self._sweeps_dirty = True
        return answer

    def ask_again(self, questions: Iterable[tuple[str, ...]], quiet: bool) -> set[tuple[str, ...]]:
        """The questions whose answer is another one than before the run. One that nobody asked before the run is asked now; unless the
        checkout was ``quiet`` meanwhile it counts as changed: what the test was told cannot be compared."""
        questions = {tuple(q) for q in questions if not fixed_answer(tuple(q))}
        self._now, self._names_seen = None, {}
        self._forget_others()
        before = {}
        for q in questions:
            now = self._query.pop(q, None)
            before[q] = self._at_first.setdefault(q, now)
        self.preload_queries(questions)
        return {q for q in questions if before[q] != self.query(q) and not (quiet and before[q] is None)}

    def index(self, rel: str) -> dict[str, Any] | None:
        if rel not in self._index:
            sha = self.text(rel)
            got = self._cache.get((sha, rel.startswith("src/"))) if sha != "ABSENT" else None
            if sha != "ABSENT" and got is None:
                try:                                                        # digest and definitions of the same bytes, whatever is saved meanwhile
                    data = self._blob(self._left_out[rel]) if rel in self._left_out else (self.root / rel).read_bytes()
                except OSError:
                    data = b""
                try:
                    got = index_source(data.decode("utf-8-sig"), rel.startswith("src/"))
                except (SyntaxError, ValueError):
                    got = {"run": {}, "named": {}, "rest": ("", frozenset()), "classes": None, "hooks": False, "lambdas": (), "imports": (), "defined": frozenset(), "bound": {}, "unparsed": True}
                self._cache[text_digest(data), rel.startswith("src/")] = got
                self._dirty = True
            self._index[rel] = got
        return self._index[rel]

    def save(self) -> None:
        if self._sweeps_path is not None and self._sweeps_dirty:
            self._sweeps_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self._sweeps_path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_bytes(pickle.dumps((SWEEP_VERSION, dict(list(self._sweeps.items())[-200:])), protocol=5))
            try:
                os.replace(tmp, self._sweeps_path)
            except OSError:                                                # another run reads it this moment: that one's next save
                tmp.unlink(missing_ok=True)
            self._sweeps_dirty = False
        if self.cache_path is None or not self._dirty:
            return
        used = {self._text[r] for r in self._index if self._text.get(r)}
        keep = {k: v for k, v in self._cache.items() if k[0] in used} if len(self._cache) > 40_000 else self._cache
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.cache_path.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_bytes(pickle.dumps((INDEX_VERSION, keep), protocol=5))
        try:
            os.replace(tmp, self.cache_path)
        except OSError:                                                    # another run reads it this moment
            tmp.unlink(missing_ok=True)
        self._dirty = False

    # --- names -------------------------------------------------------------------------------------------------------------------------
    def module_file(self, module: str, level: int, rel: str) -> str | None:
        """The file of an imported module, or None when it is not part of the checkout."""
        key = (module, level, rel.rpartition("/")[0] if level else "")
        if key not in self._module:
            if level:
                base = rel.split("/")[:-1]
                base = base[: len(base) - (level - 1)] if level > 1 else base
                stems = ["/".join(base + ([p for p in module.split(".")] if module else []))]
            else:
                path = module.replace(".", "/")
                stems = [r + path for r in CODE_ROOTS]
            found = None
            for stem in stems:
                for cand in (stem + ".py", stem + "/__init__.py"):
                    if os.path.isfile(os.path.join(self.root, cand)):
                        found = cand
                        break
                if found:
                    break
            self._module[key] = found
        return self._module[key]

    def replacements(self, rel: str) -> list[str]:
        """Files that would be imported instead of this one if they were there: a package beside the module, the same name in another root."""
        if rel not in self._instead:
            stem = rel.removesuffix("/__init__.py").removesuffix(".py")
            folder, _, name = stem.rpartition("/")
            out = [stem + "/__init__.py"] if not rel.endswith("/__init__.py") else []
            if folder in ("", "src", "scripts", "tests"):
                out += [f"{root}{name}{form}" for root in CODE_ROOTS if root.rstrip("/") != folder for form in (".py", "/__init__.py")]
            self._instead[rel] = out
        return self._instead[rel]

    def closure(self, executed: Iterable[tuple[str, str]]) -> dict[str, str]:
        """``{"file::definition": hash}`` of everything the executed definitions depend on, over the files that were loaded."""
        ran: dict[str, set[str]] = {}
        for rel, key in executed:
            ran.setdefault(rel, set()).add(key)
        out: dict[str, str] = {}
        waiting: dict[str, list[tuple[str, tuple[str, str, frozenset[str]]]]] = {}
        todo: list[tuple[str, frozenset[str]]] = []
        hooks = any((self.index(rel) or {}).get("hooks") for rel in ran)
        for rel, keys in ran.items():
            idx = self.index(rel)
            if idx is None:
                out[f"{rel}::{ALL}"] = "ABSENT"
                continue
            if idx.get("unparsed"):
                out[f"{rel}::{ALL}"] = self.text(rel)
                continue
            for name, entries in idx["named"].items():
                waiting.setdefault(name, []).extend((rel, e) for e in entries)
            out[f"{rel}::{REST}"] = idx["rest"][0]
            todo.append((rel, idx["rest"][1]))
            if hooks and idx["classes"]:
                out[f"{rel}::{CLASSES}"] = idx["classes"][0]
                todo.append((rel, idx["classes"][1]))
            for key in keys:
                if key == "<lambda>":
                    todo.append((rel, frozenset(idx["lambdas"])))
                elif key != REST:
                    got = idx["run"].get(key)
                    out[f"{rel}::{key}"] = got[0] if got else "ABSENT"
                    if got:                                                 # and the class of a method
                        todo.append((rel, got[1] | frozenset(key.split("."))))
        seen: set[str] = set()
        while todo:
            rel, names = todo.pop()
            for name in names:
                if name.startswith("*"):                                    # everything in it is looked through
                    parts = self.index(rel)["bound"].get(name[1:], ())
                    for other in ran:
                        if other.removesuffix("/__init__.py").removesuffix(".py").rpartition("/")[2] in parts:
                            out[f"{other}::{ALL}"] = self.text(other)
                elif name not in seen:
                    seen.add(name)
                    if name == "globals":
                        out[f"{rel}::{ALL}"] = self.text(rel)
                    for other, (key, sha, more) in waiting.get(name, ()):
                        out[f"{other}::{key}"] = sha
                        if more:
                            todo.append((other, more))
                elif name == "globals":
                    out[f"{rel}::{ALL}"] = self.text(rel)
        return out


__all__ = ["ALL", "REST", "Tree", "code_key", "digest", "fixed_answer", "index_source", "names_in", "sweep_of", "text_digest"]
