"""Text 4.0 sections 15.3 and 15.4: relations to members (R4.4) and declared references to withdrawn documents (R4.5).

Both rules read rows of bound parts, so they live apart from the binding checks of ``release.check_release``. Every regular read
path applies them: ``verify.verify_state`` (R4.4 fails the verification, R4.5 gives ``WITHDRAWN_REFERENCES``), ``views.connect``
(a declared reference to a withdrawn document refuses unless the caller names a reduced reading, which the result records) and
``archive.package`` (a package is never built from a state with such findings).

R4.4: ``scope: "release"`` layers of a ``release_wide`` table (text reuse) are a function of the membership of the state. A row
may name another member in ``target_document_id``; every target is a member of the same state. A target that is a withdrawn
document is the R4.5 case and is not counted twice.

R4.5: the frozen specification (``CORPUS_SPEC.json``) declares ``references``, each column (and JSON path) that holds a document
id of the corpus with a rule: ``recompute``, ``null`` or ``remove_row``. A state passes only if no bound row names a withdrawn
document in a declared column. A state without a declaration is not checked, and says so.
"""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any, Collection, Iterable, Iterator, Mapping, Sequence

from .spec import REFERENCE_KEYS, REFERENCE_RULES
from .store import Store, StoreError

TARGET_COLUMN = "target_document_id"
RELATION_FINDING = "RELATION_TARGET_NOT_MEMBER"
UNDECLARED = "UNDECLARED"
CHECKED = "CHECKED_NO_FINDINGS"
REDUCED = "REDUCED_READING_WITH_FINDINGS"


def declared_references(raw_spec: Mapping[str, Any], tables: Mapping[str, Mapping[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """The ``references`` of a frozen specification, checked against the manifest's ``tables`` (``{table: {layers: {layer:
    [columns]}}}``): ``(declarations, problems)``. Any other rule, an unknown key, a table, layer or column the state does not
    have, a bad path or a duplicate is a problem; a state with a bad declaration is refused, never read as undeclared."""
    refs = raw_spec.get("references")
    if refs is None:
        return [], []
    if not isinstance(refs, list):
        return [], ["REFERENCES_DECLARATION_INVALID: references is not a list"]
    out: list[dict[str, Any]] = []
    problems: list[str] = []
    seen: set[tuple[Any, ...]] = set()
    for r in refs:
        if not isinstance(r, Mapping) or set(r) - set(REFERENCE_KEYS) or r.get("rule") not in REFERENCE_RULES:
            problems.append(f"REFERENCES_DECLARATION_INVALID: {r!r}: an object with {REFERENCE_KEYS} and a rule of {REFERENCE_RULES}")
            continue
        path = r.get("path") or []
        ok = all(isinstance(r.get(k), str) and r[k] for k in ("table", "layer", "column"))
        ok = ok and isinstance(path, list) and all(isinstance(s, str) and s for s in path)
        layers = (tables.get(r.get("table")) or {}).get("layers") or {} if ok else {}
        if not ok or r["layer"] not in layers or r["column"] not in layers[r["layer"]]:
            problems.append(f"REFERENCES_DECLARATION_INVALID: {dict(r)}: no such table, layer and column in this state")
            continue
        key = (r["table"], r["layer"], r["column"], tuple(path))
        if key in seen:
            problems.append(f"REFERENCES_DECLARATION_INVALID: {dict(r)} is declared twice")
            continue
        seen.add(key)
        out.append({"table": r["table"], "layer": r["layer"], "column": r["column"], "path": list(path), "rule": r["rule"]})
    return out, problems


def frozen_facts(store: Store, state_id: str) -> dict[str, Any]:
    """What the state's frozen specification says about R4.4 and R4.5: ``references`` (declared), ``relations`` (the
    ``(table, layer)`` of release-scope layers of release_wide tables that carry ``target_document_id``) and ``problems``."""
    d = store.release_dir(state_id)
    spec_path, man_path = d / "CORPUS_SPEC.json", d / "CSD_RELEASE.json"
    if not spec_path.exists() or not man_path.exists():               # a release before revision 3: nothing is declared
        return {"references": [], "relations": [], "problems": []}
    raw = json.loads(spec_path.read_text(encoding="utf-8"))
    tables = json.loads(man_path.read_text(encoding="utf-8")).get("tables") or {}
    refs, problems = declared_references(raw, tables)
    layers = raw.get("layers") or {}
    relations = sorted((t, l) for t, info in tables.items() if info.get("kind") == "release_wide"
                       for l, cols in (info.get("layers") or {}).items()
                       if (layers.get(l) or {}).get("scope", "document") == "release" and TARGET_COLUMN in cols)
    return {"references": refs, "relations": relations, "problems": problems}


def column_values(store: Store, binding: Mapping[tuple[str, str, str], str], wanted: Collection[tuple[str, str]],
                  column: str, *, available: set[str] | None = None) -> Iterator[tuple[str, str, str, str, Any]]:
    """``(table, layer, key, part_id, value)`` for every row of the bound parts of the ``(table, layer)`` in ``wanted``. One
    column of each object is read once, however many parts lie in it. ``available``: ``store.available_segments()`` as the
    caller's pass already took it, so that the objects are looked at once per pass. A segment that another process retired
    since then is noticed when it is opened: the objects are listed again and its parts resolved once more."""
    import pyarrow.parquet as pq

    def read(sha: str) -> list[Any]:
        return pq.read_table(store.object_path(sha), columns=[column]).column(column).to_pylist()

    by_segment: dict[str, list[tuple[str, str, str, str, int, int]]] = defaultdict(list)
    available = store.available_segments() if available is None else available     # one look per pass, not per part
    for (table, layer, key), pid in sorted(binding.items()):
        if (table, layer) in wanted:
            seg, start, rows = store.current_location(pid, available=available)
            by_segment[seg].append((table, layer, key, pid, start, rows))
    for seg in sorted(by_segment):
        try:
            reads = [(by_segment[seg], read(seg))]
        except FileNotFoundError:
            available = store.available_segments()
            moved: dict[str, list[tuple[str, str, str, str, int, int]]] = defaultdict(list)
            for table, layer, key, pid, _start, _rows in by_segment[seg]:
                now, start, rows = store.current_location(pid, available=available)
                moved[now].append((table, layer, key, pid, start, rows))
            reads = [(moved[now], read(now)) for now in sorted(moved)]
        for parts, values in reads:
            for table, layer, key, pid, start, rows in parts:
                for value in values[start:start + rows]:
                    yield table, layer, key, pid, value


def relation_target_problems(rows: Iterable[tuple[str, Any]], members: Collection[str], withdrawn: Collection[str] = ()) -> list[str]:
    """R4.4 on data: ``rows`` are ``(subject, target)``. A target that is neither a member nor a withdrawn document is a finding;
    a withdrawn target is the R4.5 finding and is not counted here."""
    return [f"{RELATION_FINDING}: {subject} names {target}, which is no member of the state" for subject, target in rows
            if target is not None and target not in members and target not in withdrawn]


def relation_target_findings(store: Store, state_id: str, *, binding: Mapping[tuple[str, str, str], str], members: Collection[str],
                             withdrawn: Collection[str] | None = None, facts: Mapping[str, Any] | None = None,
                             available: set[str] | None = None) -> dict[str, Any]:
    """R4.4 on a state: every bound row of a release-scope relation layer names a member (or a withdrawn document, which is
    R4.5). ``{"ok", "findings": [str], "rows_read", "layers": [[table, layer]]}``."""
    facts = facts or frozen_facts(store, state_id)
    gone = set(store.withdrawn() if withdrawn is None else withdrawn)
    wanted = set(map(tuple, facts["relations"]))
    out: dict[str, Any] = {"ok": True, "findings": [], "rows_read": 0, "layers": [list(x) for x in facts["relations"]]}
    if not wanted:
        return out
    members = members if isinstance(members, (set, frozenset, dict)) else set(members)
    for table, layer, key, _pid, target in column_values(store, binding, wanted, TARGET_COLUMN, available=available):
        out["rows_read"] += 1
        if target is not None and target not in members and target not in gone:
            out["findings"].append(f"{RELATION_FINDING}: {table}/{layer} {key} names {target}, which is no member of the state")
    out["ok"] = not out["findings"]
    return out


def reference_findings(store: Store, state_id: str, references: Iterable[Mapping[str, Any]], *,
                       binding: Mapping[tuple[str, str, str], str] | None = None,
                       withdrawn: Iterable[str] | None = None, available: set[str] | None = None) -> dict[str, Any]:
    """Every bound row of ``state_id`` whose declared reference column (or JSON path inside it) names a withdrawn document:
    ``{"ok", "findings": [{table, layer, column, path, rule, part_id, key, value}], "rows_read", "withdrawn_documents"}``.
    Reads only the declared columns of the declared tables, and nothing at all while no document is withdrawn."""
    refs = check_references(references)
    gone = set(store.withdrawn() if withdrawn is None else withdrawn)
    out: dict[str, Any] = {"ok": True, "findings": [], "rows_read": 0, "withdrawn_documents": len(gone)}
    if not gone or not refs:
        return out
    if binding is None:
        from . import release as R

        binding = R.binding_of(store, state_id)[2]
    for ref in refs:
        for table, layer, key, pid, value in column_values(store, binding, {(ref["table"], ref["layer"])}, ref["column"],
                                                           available=available):
            out["rows_read"] += 1
            if ref["path"]:
                value = json.loads(value) if isinstance(value, str) else value
                for step in ref["path"]:
                    value = value.get(step) if isinstance(value, Mapping) else None
            if isinstance(value, str) and value in gone:
                out["findings"].append({**ref, "part_id": pid, "key": key, "value": value})
    out["ok"] = not out["findings"]
    return out


def check_references(references: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for r in references:
        if r.get("rule") not in REFERENCE_RULES or not r.get("table") or not r.get("layer") or not r.get("column"):
            raise StoreError(f"reference declaration {dict(r)}: table, layer, column and a rule of {REFERENCE_RULES} are required")
        out.append({"table": r["table"], "layer": r["layer"], "column": r["column"], "path": list(r.get("path") or []),
                    "rule": r["rule"]})
    return out


def reader_references(store: Store, state_id: str, *, reduced_reading: bool = False, withdrawn: Mapping[str, Any] | None = None,
                      facts: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """What a reader says about references when it opens ``state_id`` (R4.5(b) and (c)): ``status`` is ``UNDECLARED`` (no
    declaration: no claim about references), ``CHECKED_NO_FINDINGS`` or ``REDUCED_READING_WITH_FINDINGS`` (findings, and the caller
    named a reduced reading). Without a reduced reading, findings raise: the state is refused. The check does not rely on a seal:
    a withdrawal moves the withdrawn document's own segments, not the segment of a part that merely names it."""
    facts = facts or frozen_facts(store, state_id)
    if facts["problems"]:
        raise StoreError(f"{state_id}: " + "; ".join(facts["problems"][:3]))
    if not facts["references"]:
        return {"status": UNDECLARED, "declared": 0, "findings": [], "reduced_reading": reduced_reading}
    found = reference_findings(store, state_id, facts["references"],
                               withdrawn=None if withdrawn is None else list(withdrawn))
    if found["findings"] and not reduced_reading:
        e = found["findings"][0]
        raise WithdrawnReferences(f"{state_id}: WITHDRAWN_REFERENCES: {len(found['findings'])} bound row(s) name a withdrawn document "
                                  f"in a declared column, e.g. {e['table']}/{e['layer']}.{e['column']} of {e['key']} names "
                                  f"{e['value']} (rule {e['rule']}); declare a reduced reading to read the rest")
    return {"status": REDUCED if found["findings"] else CHECKED, "declared": len(facts["references"]),
            "findings": found["findings"], "reduced_reading": reduced_reading}


class WithdrawnReferences(StoreError):
    """A declared reference names a withdrawn document and the reader declared no reduced reading (R4.5(b))."""


__all__ = ["declared_references", "frozen_facts", "column_values", "relation_target_problems", "relation_target_findings",
           "reference_findings", "check_references", "reader_references", "WithdrawnReferences", "TARGET_COLUMN",
           "RELATION_FINDING", "UNDECLARED", "CHECKED", "REDUCED"]
