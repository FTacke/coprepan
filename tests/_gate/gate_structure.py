"""How the test suite itself develops: what it costs, what is coupled to what, and what became worse (CPD-0086, 2026-12-29).

Reads what the gate records anyway (the evidence and ``runs.jsonl``) and the test files. Runs no test, calls no model, changes no test.
Every finding is a hint for a person or for the next session that works on the file. None is a limit and none makes a run red: a check that
is needed stays, however long it takes.

A machine under load makes every module slower. A module therefore counts as slower only against the others of the same report: its change is
divided by the median change of all modules."""

from __future__ import annotations

import ast
import hashlib
import json
import statistics
import time
import warnings
import zlib
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

SCHEMA = "project-gate-structure/v1"
LATEST, HISTORY = "structure_latest.json", "structure_history.jsonl"
COMPARE_WITH = 8                                                            # earlier reports
RECENT_DAYS = 28


def lines_of(path: Path) -> list[dict[str, Any]]:
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except ValueError:                                          # a line cut off by a crash
                    continue
                if isinstance(row, dict):
                    out.append(row)
    except OSError:
        pass
    return out


def share(values: Iterable[float], part: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * part))] if ordered else 0


def package(rel: str) -> str | None:
    """``src/<package>/<component>/...`` -> the component; a module directly in the package stands for itself."""
    parts = Path(rel).parts
    return parts[2].removesuffix(".py") if len(parts) > 2 and parts[0] == "src" else None


# --- what the evidence says --------------------------------------------------------------------------------------------------------------

def newest(db: Any, modules: set[str], envs: list[str]) -> dict[str, dict[str, Any]]:
    marks = ",".join("?" * len(envs))
    out = {}
    for m, seconds, counts, outcome, reusable, blob in db.execute(
            f"SELECT module, seconds, counts, outcome, reusable, inputs FROM result WHERE id IN (SELECT MAX(id) FROM result WHERE env IN ({marks}) "
            "GROUP BY module)", envs):
        if m in modules:
            out[m] = {"seconds": seconds, "tests": sum(json.loads(counts).values()), "outcome": outcome, "reusable": bool(reusable),
                      "inputs": json.loads(zlib.decompress(blob))}
    return out


def unstable(db: Any, modules: set[str]) -> dict[str, int]:
    """Modules that failed and passed on the very same inputs in the same environment: how often they failed so."""
    seen: dict[tuple[str, str], set[str]] = defaultdict(set)
    for m, env, outcome in db.execute("SELECT module, env, outcome FROM result"):
        seen[m, env].add(outcome)
    out: Counter = Counter()
    for (m, env), outcomes in seen.items():
        if len(outcomes) < 2 or m not in modules:
            continue
        passed, failed = set(), Counter()
        for outcome, blob in db.execute("SELECT outcome, inputs FROM result WHERE module=? AND env=?", (m, env)):
            key = hashlib.sha256(zlib.decompress(blob)).hexdigest()
            if outcome == "PASS":
                passed.add(key)
            else:
                failed[key] += 1
        out[m] += sum(n for key, n in failed.items() if key in passed)
    return {m: n for m, n in out.items() if n}


def reach(rows: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """How many modules, and how much test time, a change of one definition calls up. Does not depend on the load of the machine."""
    count, cost, loaded = Counter(), Counter(), Counter()
    for r in rows.values():
        for key in r["inputs"]["code"]:
            if not key.startswith(("src/", "scripts/")):
                continue
            rel, _, name = key.partition("::")
            if name == "<rest>":
                loaded[rel] += 1
            elif not name.endswith(("()", "<all>", "__doc__", "<classes>")) and not name.startswith("import "):
                count[key] += 1
                cost[key] += r["seconds"]
    half = len(rows) / 2
    return {"definitions": len(count), "modules_median": share(count.values(), .5), "modules_p90": share(count.values(), .9),
            "seconds_median": round(share(cost.values(), .5), 1), "seconds_p90": round(share(cost.values(), .9), 1),
            "loaded_by_most": sorted(rel for rel, n in loaded.items() if n > half)}


# --- what the test files say -------------------------------------------------------------------------------------------------------------

class _NoValues(ast.NodeTransformer):
    def visit_Constant(self, node: ast.Constant) -> ast.AST:  # noqa: N802
        return ast.Constant(value=type(node.value).__name__)


def alike(files: Iterable[Path]) -> tuple[list[list[str]], list[list[str]]]:
    """(tests with the same text, groups of at least three tests of one module that differ in constants only). Fixtures of the same name can
    differ from module to module, so the same text in two modules counts only when the test takes no argument."""
    same, nearly = defaultdict(list), defaultdict(list)
    for path in files:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        except (OSError, SyntaxError, ValueError):
            continue
        own, imported = _names_of(tree)
        for scope, prefix in [(tree, "")] + [(c, c.name + "::") for c in tree.body if isinstance(c, ast.ClassDef)]:
            for f in scope.body:
                if not isinstance(f, ast.FunctionDef) or not f.name.startswith("test"):
                    continue
                body = f.body[1:] if ast.get_docstring(f) is not None else f.body
                if sum(isinstance(n, ast.stmt) for b in body for n in ast.walk(b)) < 3:
                    continue
                where, taken = f"{path.name}::{prefix}{f.name}", ast.dump(f.args) + "".join(ast.dump(d) for d in f.decorator_list)
                text = "".join(ast.dump(b) for b in body)
                used = {n.id for b in body for n in ast.walk(b) if isinstance(n, ast.Name)}
                private = path.name + prefix if f.args.args or used & own else json.dumps({n: imported[n] for n in sorted(used & set(imported))})
                same[private, taken, text].append(where)
                shape = "".join(ast.dump(_NoValues().visit(b)) for b in body)
                nearly[path.name + prefix, taken, shape].append(where)
    exact = [g for g in same.values() if len(g) > 1]
    known = {tuple(g) for g in exact}
    return exact, [g for g in nearly.values() if len(g) > 2 and tuple(g) not in known]


def _names_of(tree: ast.Module) -> tuple[set[str], dict[str, str]]:
    """(names the module defines, imported name -> what it stands for). With them the same text can mean something else in another module."""
    own = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))} \
        | {t.id for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign)) for x in (n.targets if isinstance(n, ast.Assign) else [n.target])
           for t in ast.walk(x) if isinstance(t, ast.Name)}
    imported = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                imported[a.asname or a.name.split(".")[0]] = f"{getattr(n, 'module', '') or ''}:{a.name}"
    return own, imported


def edges(tree: Any, files: Iterable[str]) -> list[str]:
    """Which component of ``src`` imports which other one."""
    out = set()
    for rel in files:
        here, idx = package(rel), tree.index(rel)
        if here is None or idx is None:
            continue
        for _, module, attr, level in idx["imports"]:
            target = (tree.module_file(f"{module}.{attr}" if module else attr, level, rel) if attr not in (None, "*") else None) \
                or tree.module_file(module, level, rel)
            there = package(target) if target else None
            if there and there not in (here, "__init__"):
                out.add(f"{here} -> {there}")
    return sorted(out)


# --- what the runs say -------------------------------------------------------------------------------------------------------------------

def runs_block(runs: list[dict[str, Any]], now: float) -> dict[str, Any]:
    """The merge runs of the last weeks. A run without earlier results (a new environment) and a run of the whole suite are counted apart:
    they say nothing about an ordinary change."""
    since = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - RECENT_DAYS * 86400))
    recent = [r for r in runs if str(r.get("utc") or "") >= since]
    merges = [r for r in recent if r.get("level") == "merge" and r.get("ran") is not None]

    def kind(r: dict[str, Any]) -> str:
        if r.get("full_because"):
            return "whole suite"
        return "first run" if r.get("cold", 0) > r["ran"] / 2 and r["ran"] > 20 else "ordinary"

    green = [r for r in merges if r.get("rc") == 0]
    cycles = []
    for i, r in enumerate(green):
        if r.get("in_main"):
            before = next((b for b in reversed(green[:i]) if not b.get("in_main") and b.get("tree") == r.get("tree")), None)
            if before is not None and kind(before) == kind(r) == "ordinary":
                cycles.append(before["seconds"] + r["seconds"])
    ordinary = [r for r in merges if kind(r) == "ordinary"]
    causes: Counter = Counter()
    for r in ordinary:
        for why, n in (r.get("why") or {}).items():
            causes[why] += n
    # one input that calls up modules again and again: how many different runs, how many modules in all
    often = {why: [sum(why in (r.get("why") or {}) for r in ordinary), n] for why, n in causes.most_common(10)}
    small = [r for r in ordinary if 0 < (r.get("changes") or 0) <= 5]
    return {
        "days": RECENT_DAYS, "merge_runs": len(merges), "ordinary": len(ordinary),
        "whole_suite": dict(Counter(x.split(":")[0] for r in merges for x in (r.get("full_because") or [])[:1])),
        "complete_runs": dict(Counter(r["level"] for r in recent if r.get("level") in ("full", "weekly"))),
        "ordinary_seconds_median": round(statistics.median([r["seconds"] for r in ordinary]), 1) if ordinary else None,
        "ordinary_ran_median": statistics.median([r["ran"] for r in ordinary]) if ordinary else None,
        "ordinary_reused_median": statistics.median([r["reused"] for r in ordinary]) if ordinary else None,
        "small_change_ran_median": statistics.median([r["ran"] for r in small]) if small else None,
        "cycle_seconds_median": round(statistics.median(cycles), 1) if cycles else None, "cycles": len(cycles), "often": often,
        "last_complete_run": next(({k: r.get(k) for k in ("utc", "seconds", "workers", "idle", "passed", "failed", "ran")} for r in reversed(runs)
                                   if r.get("level") == "weekly"), None)}


# --- the report --------------------------------------------------------------------------------------------------------------------------

def report(root: Path, folder: Path, db: Any, tree: Any, by_suite: dict[str, str], gated: set[str], envs: list[str],
           now: float | None = None) -> dict[str, Any]:
    """``gated``: the suites some level of the gate runs."""
    now, t0 = now or time.time(), time.time()
    modules = {m for m, s in by_suite.items() if s in gated}
    history = lines_of(folder / HISTORY)[-COMPARE_WITH:]
    try:
        before = json.loads((folder / LATEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        before = {}
    rows = newest(db, modules, envs)
    found: list[dict[str, Any]] = []

    def note(kind: str, subject: str, text: str, paths: Iterable[str]) -> None:
        found.append({"kind": kind, "subject": subject, "text": text, "paths": sorted(set(paths))})

    # one module at a time
    total = sum(r["seconds"] for r in rows.values()) or 1
    past: dict[str, list[list[float]]] = defaultdict(list)
    for h in history:
        for m, pair in (h.get("modules") or {}).items():
            past[m].append(pair)
    usual = {m: statistics.median(p[0] for p in past[m]) for m in rows if past.get(m)}
    ratios = [rows[m]["seconds"] / usual[m] for m in usual if usual[m] >= 1]
    load = statistics.median(ratios) if len(ratios) >= 20 else 1.0
    for m, r in sorted(rows.items(), key=lambda x: -x[1]["seconds"]):
        test = [f"tests/{m}"]
        if "tree" in r["inputs"]:
            note("WHOLE_CHECKOUT", m, f"runs after every change ({r['seconds']:.0f} s): it asks or starts something that can read the whole checkout", test)
        elif r["outcome"] == "PASS" and not r["reusable"]:
            note("NEVER_REUSED", m, f"its last result cannot be used again ({r['seconds']:.0f} s)", test)
        if r["seconds"] > total / 100:
            note("SLOW", m, f"{r['seconds']:.0f} s for {r['tests']} tests, {r['seconds'] / total:.0%} of all test time", test)
        if m in usual:
            more = r["seconds"] / load - usual[m]
            if more > 10 and r["seconds"] / load > 1.6 * usual[m]:
                was = statistics.median(p[1] for p in past[m])
                note("SLOWER", m, f"{r['seconds'] / load:.0f} s, usually {usual[m]:.0f} s, load of the machine taken out; tests {was:.0f} -> {r['tests']}", test)
    for m, n in sorted(unstable(db, modules).items()):
        note("UNSTABLE", m, f"failed {n} time(s) and passed on the same inputs", [f"tests/{m}"])

    # coupling
    r = reach(rows)
    old_reach = [h["reach"] for h in history if h.get("reach")]
    loaded = r["loaded_by_most"]
    earlier = before.get("loaded_by_most")
    for rel in sorted(set(loaded) - set(earlier)) if earlier is not None else ():
        note("LOADED_BY_MOST", rel, "most test modules load it now; what it does while it is loaded concerns all of them", [rel])
    for key, words in (("modules_p90", "modules"), ("seconds_p90", "seconds of tests")):
        was = statistics.median(o[key] for o in old_reach) if old_reach else 0
        if was and r[key] > 1.25 * was:
            note("WIDER_REACH", key, f"one changed function calls up {r[key]:.0f} {words} (90th percentile), before {was:.0f}", [])
    files = sorted(p.relative_to(root).as_posix() for p in (root / "src").rglob("*.py")) if (root / "src").is_dir() else []
    links = edges(tree, files)
    if before.get("links") is not None:
        for link in sorted(set(links) - set(before["links"])):
            here = link.split(" -> ")[0]
            note("NEW_LINK", link, "a component imports another one for the first time", [f for f in files if package(f) == here])
    # the runs
    runs = runs_block(lines_of(folder / "runs.jsonl"), now)
    for why, (times, n) in runs["often"].items():
        if times >= 5 and times >= runs["ordinary"] / 4 and n >= 10 * times:
            note("OFTEN_INVALIDATED", why, f"called up {n} modules in {times} of {runs['ordinary']} ordinary merge runs", [why.split(": ")[-1]])
    # the text of the tests
    exact, nearly = alike(root / "tests" / m for m in sorted(modules))
    for group in exact:
        note("SAME_TEST", group[0], f"{len(group)} tests with the same text: {', '.join(group[1:4])}", [f"tests/{g.split('::')[0]}" for g in group])
    for group in nearly:
        note("ONE_WITH_PARAMETERS", group[0], f"{len(group)} tests of the module differ in constants only", [f"tests/{g.split('::')[0]}" for g in group])

    today = time.strftime("%Y-%m-%d", time.gmtime(now))
    since = {(f["kind"], f["subject"]): f.get("since", today) for f in before.get("findings", [])}
    for f in found:
        f["since"] = since.get((f["kind"], f["subject"]), today)
    breadth = [len({rel for rel, _ in x["inputs"]["executed"]}) for x in rows.values()]
    count: dict[str, dict[str, int]] = {}
    for m, s in sorted(by_suite.items()):
        c = count.setdefault(s, {"modules": 0, "tests": 0})
        c["modules"] += 1
        c["tests"] += rows[m]["tests"] if m in rows else 0
    return {"schema": SCHEMA, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), "suites": count, "modules_measured": len(rows),
            "test_seconds": round(total), "load_factor": round(load, 2), "whole_checkout": sum("tree" in x["inputs"] for x in rows.values()),
            "reach": {k: v for k, v in r.items() if k != "loaded_by_most"}, "files_loaded_by_most": len(loaded), "loaded_by_most": loaded,
            "files_per_module_p95": share(breadth, .95), "seconds_p95": round(share([x["seconds"] for x in rows.values()], .95), 1),
            "links": links, "runs": runs, "slowest": [[round(x["seconds"], 1), m] for m, x in sorted(rows.items(), key=lambda y: -y[1]["seconds"])[:15]],
            "modules": {m: [round(x["seconds"], 1), x["tests"]] for m, x in sorted(rows.items())}, "compared_with": len(history),
            "findings": found, "seconds": round(time.time() - t0, 1)}


def write(folder: Path, doc: dict[str, Any]) -> None:
    """The newest report replaces the last one; one line for each report stays (about 50 KB, once a week)."""
    part = folder / (LATEST + ".part")
    part.write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")
    part.replace(folder / LATEST)
    line = {k: doc[k] for k in ("utc", "suites", "test_seconds", "load_factor", "whole_checkout", "reach", "files_loaded_by_most", "modules")}
    line["links"], line["findings"] = len(doc["links"]), dict(Counter(f["kind"] for f in doc["findings"]))
    line["runs"] = {k: v for k, v in doc["runs"].items() if k != "often"}
    with open(folder / HISTORY, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(line, separators=(",", ":")) + "\n")


def summary(doc: dict[str, Any]) -> str:
    r, runs = doc["reach"], doc["runs"]
    kinds = Counter(f["kind"] for f in doc["findings"])
    tests = sum(s["tests"] for s in doc["suites"].values())
    return (f"{tests} tests in {doc['modules_measured']} modules; one changed function calls up {r['modules_median']:.0f} modules in the median, "
            f"{r['modules_p90']:.0f} at the 90th percentile; {doc['whole_checkout']} modules run after every change; "
            + (f"ordinary merge {runs['ordinary_seconds_median']:.0f} s in the median of {runs['ordinary']}; " if runs["ordinary"] else "")
            + (f"notes: {', '.join(f'{k} {n}' for k, n in kinds.most_common())}" if kinds else "no notes"))


# --- hints during an ordinary run, from what is at hand anyway ------------------------------------------------------------------------------

def hints(folder: Path, changes: list[str], by_suite: dict[str, str], gated: set[str]) -> list[str]:
    """What the last report noted about the changed files, and test modules no level of the gate runs."""
    out = [f"{c} is in suite {by_suite[Path(c).name]}, which no gate runs" for c in changes
           if c.startswith("tests/test_") and by_suite.get(Path(c).name, None) not in {None, *gated}]
    try:
        noted = json.loads((folder / LATEST).read_text(encoding="utf-8"))["findings"]
    except (OSError, ValueError, KeyError):
        return out
    touched = set(changes)
    for f in noted:
        if f["kind"] != "NEW_LINK" and touched & set(f["paths"]):
            out.append(f"{f['kind']} {f['subject']}: {f['text']} (since {f['since']})")
    return out[:12]


def new_costs(folder: Path, module: str, inputs: dict[str, Any], seconds: float, tests: int, earlier: dict[str, Any] | None,
              seconds_before: float | None) -> list[str]:
    """What a new or changed test module costs every later change. ``earlier``: the inputs of its result before this change."""
    out = []
    if "tree" in inputs and (earlier is None or "tree" not in earlier):
        out.append(f"{module} runs after every change from now on: it asks or starts something that can read the whole checkout "
                   "(a program started in the checkout, a git question about all files)")
    try:
        doc = json.loads((folder / LATEST).read_text(encoding="utf-8"))
        files_p95, seconds_p95 = doc["files_per_module_p95"], doc["seconds_p95"]
    except (OSError, ValueError, KeyError):
        return out
    files = len({rel for rel, _ in inputs["executed"]})
    files_before = len({rel for rel, _ in earlier["executed"]}) if earlier else 0
    if files > files_p95 and files > 1.2 * files_before:
        out.append(f"{module} loads {files} project files, more than 95 % of the test modules: a change of any of them can call it up")
    if seconds > max(10.0, seconds_p95) and seconds > 1.5 * (seconds_before or 0):
        out.append(f"{module} took {seconds:.0f} s for {tests} tests, longer than 95 % of the test modules (the machine may be busy)")
    return out
