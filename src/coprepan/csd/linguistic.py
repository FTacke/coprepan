"""The shared Linguistic Annotation layers in the Corpus Supply Database (:mod:`coprepan.linguistic_layers`;
docs/nlp/MORPH_POST_LAYER.md). **PREPARED, INACTIVE**: with ``config/scientific/linguistic_layers.json`` all null, no state carries a
layer table and every other module behaves as before.

One rule computes a layer, two ways lead to it: the incremental intake hands a new document's rows to :func:`add_to_document` before it
is taken in; :func:`backfill` reads the stored token parts of the documents of the head and takes the layer parts in beside them. No
source is fetched, nothing is extracted or parsed, and no token part is written or rebound. Parts are content-addressed, so a repeated
run finds what it already wrote.

Which layer a chain of states carries is said by its own frozen ``CORPUS_SPEC.json``; adding or removing one is a declared specification
change made here (:func:`introduce`, :func:`backfill`, :func:`remove`), never a side effect of an intake. A release takes a layer only
when the ``release`` switch is on and the layer is complete (:func:`release_selection`); ``release.freeze`` refuses a release that binds
an incomplete one.
"""

from __future__ import annotations

import contextlib
import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from .. import linguistic_layers as LL
from . import press as P
from .identity import content_digest
from .store import Store, utc_now

KIND = "layers"                                  # the work index's journal kind of a head step made here
PROVENANCE_KIND = "csd-linguistic-layers/v1"
JOURNAL_FILE = "backfill.jsonl"
BINDING_TOKENS = ("tokens", "token")
BINDING_UNITS = ("units", "unit")
NLP_ROWS = ("documents", "nlp")


class LinguisticRefused(ValueError):
    pass


# --- what a state carries ----------------------------------------------------------------------------------------------------------


def state_layers(store: Store, state_id: str) -> tuple[str, ...]:
    """The layers the state's frozen specification holds."""
    raw = json.loads((store.release_dir(state_id) / "CORPUS_SPEC.json").read_text(encoding="utf-8"))
    have = {(t["name"], layer) for t in raw["tables"] for layer in t["layers"]}
    return tuple(name for name, layer in LL.LAYERS.items() if set(layer.keys) <= have)


def press_spec(layers: Sequence[str] = ()):
    """press.load_spec with the layers; without one the call is the one it always was."""
    return P.load_spec(tuple(layers)) if layers else P.load_spec()


def press_types(layers: Sequence[str] = ()):
    return P.types_json(tuple(layers)) if layers else P.types_json()


def spec_for_state(store: Store, state_id: str):
    """The code's press specification with the layers the state carries: what continues its chain."""
    return press_spec(state_layers(store, state_id))


def head_spec(store_root: Path | str, index_path: Path | str):
    """:func:`spec_for_state` of the work index's head (the index is read only); the code's specification when there is no head to
    ask -- the step that called refuses that itself."""
    try:
        return spec_for_state(Store(store_root), head_of_index(index_path))
    except (LinguisticRefused, sqlite3.Error, OSError):
        return P.load_spec()


def head_of_index(index_path: Path | str) -> str:
    db = sqlite3.connect(Path(index_path).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        row = db.execute("SELECT value FROM meta WHERE key='head'").fetchone()
    finally:
        db.close()
    if not row:
        raise LinguisticRefused("the work index names no head state")
    return json.loads(row[0])["state"]


def layer_keys(names: Iterable[str]) -> frozenset[tuple[str, str]]:
    """The (table, layer) pairs of the named layers: a stand-off layer shares its table with the press's own layers."""
    return frozenset(key for layer in LL.ordered(names) for key in layer.keys)


# --- a new document (the incremental intake) -------------------------------------------------------------------------------------


def document_input(document_id: str, tables: Mapping[str, Mapping[str, Sequence[Mapping[str, Any]]]], inputs, spec) -> LL.DocumentInput:
    """What a layer reads, from the rows of a document about to be taken in: the digest of each input is that of the part the intake
    will write (the same columns, the same rows)."""
    rows, digests, columns = {}, {}, {}
    for table, layer in inputs:
        declared = spec.table(table).layer_columns(layer)
        stored = list((tables.get(table) or {}).get(layer) or ())
        rows[(table, layer)] = stored
        columns[(table, layer)] = tuple(sorted(set(stored[0]) if stored else declared))
        digests[(table, layer)] = content_digest(document_id, layer, declared, stored)
    nlp = tables["documents"][NLP_ROWS[1]][0]["nlp_instrument"]
    return LL.DocumentInput(document_id, nlp, rows, digests, columns)


def add_to_document(document_id: str, tables: dict[str, dict[str, list]], names: Sequence[str], spec) -> dict[str, str]:
    """The named layers of one document added to its tables, each layer whole or not at all; the answer is why a layer is not there
    (and with it those that read it). A document without rows of a layer's first input (no tokens) has no rows of that layer, unless
    the layer states a value for every document."""
    wanted = LL.ordered(names)
    inputs = sorted({key for layer in wanted for key in layer.inputs})
    doc = document_input(document_id, tables, inputs, spec)
    present = [layer.name for layer in wanted if layer.every_document or doc.rows[layer.inputs[0]]]
    computed, failed = _compute_each(doc, present)
    added: dict[tuple[str, str], list] = {}
    for name, result in computed.items():
        added.update(result.rows)
        added[LL.LAYERS[name].document_table] = [result.document_row]
    for (table, layer), rows in added.items():                  # beside what the table has: a stand-off layer joins the tokens
        tables[table] = {**tables.get(table, {}), layer: rows}
    return failed


def _compute_each(doc: LL.DocumentInput, names: Sequence[str]) -> tuple[dict[str, LL.Computed], dict[str, str]]:
    """The layers one by one, so that one that cannot be computed does not take the others with it."""
    done: dict[str, LL.Computed] = {}
    failed: dict[str, str] = {}
    for name in names:
        lacking = [a for a in LL.LAYERS[name].after if a in failed]
        if lacking:
            failed[name] = f"{lacking[0]} failed for this document"
            continue
        try:
            done.update(LL.compute([name], doc))
        except Exception as error:
            failed[name] = f"{type(error).__name__}: {error}"[:300]
    return done, failed


# --- reading stored parts ----------------------------------------------------------------------------------------------------------


def _bound(binding: Mapping[tuple[str, str, str], str], key: tuple[str, str]) -> dict[str, str]:
    return {k: pid for (table, layer, k), pid in binding.items() if (table, layer) == key}


def _locate(store: Store, parts: Mapping[str, str]) -> dict[str, tuple[str, int, int]]:
    """document -> (segment, row_start, rows)."""
    available = store.available_segments()
    return {document: store.current_location(pid, available=available) for document, pid in parts.items()}


def _by_segment(located: Mapping[str, tuple[str, int, int]]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for document, (segment, _start, _rows) in located.items():
        out.setdefault(segment, []).append(document)
    return out


def _read(store: Store, located: Mapping[str, tuple[str, int, int]], columns: Sequence[str]):
    """``(document, its stored rows of the columns)``; a segment is read once. A JSON column comes as its stored text."""
    import pyarrow.parquet as pq

    for segment, documents in sorted(_by_segment(located).items()):
        data = pq.read_table(store.object_path(segment), columns=list(columns))
        for document in sorted(documents, key=lambda d: located[d][1]):
            _s, start, count = located[document]
            yield document, data.slice(start, count).to_pylist()


def _entries(store: Store, located: Mapping[str, tuple[str, int, int]], parts: Mapping[str, str]) -> dict[str, dict[str, Any]]:
    """document -> the catalogue entry of its part (content digest and binds, pins included)."""
    out: dict[str, dict[str, Any]] = {}
    for segment, documents in _by_segment(located).items():
        entries = {p["part_id"]: p for p in store.catalogue_parts(segment)}
        for document in documents:
            out[document] = entries[parts[document]]
    return out


def document_rows(store: Store, spec, binding: Mapping[tuple[str, str, str], str], name: str) -> dict[str, dict[str, Any]]:
    """document -> its bound document row of the layer (with ``document_id``)."""
    table, layer = LL.LAYERS[name].document_table
    parts = _bound(binding, (table, layer))
    if not parts:
        return {}
    columns = spec.table(table).layer_columns(layer)
    return {document: {**rows[0], "document_id": document} for document, rows in _read(store, _locate(store, parts), columns) if rows}


def _unit_rows(store: Store, spec, binding: Mapping[tuple[str, str, str], str], documents: Sequence[str],
               layers: Sequence[LL.Layer]) -> dict[str, list[dict[str, Any]]]:
    """document -> its bound unit rows, with the columns the layers read (empty when none reads the units)."""
    reads = {c for layer in layers for c in layer.unit_reads}
    if not reads:
        return {}
    parts = _bound(binding, BINDING_UNITS)
    columns = [c for c in spec.table(BINDING_UNITS[0]).layer_columns(BINDING_UNITS[1]) if c in reads]
    return dict(_read(store, _locate(store, {d: parts[d] for d in documents if d in parts}), columns))


def _computed_again(store: Store, spec, binding: Mapping[tuple[str, str, str], str], documents: Sequence[str], layer: LL.Layer):
    """``(document, its document row or None)``: a layer of every document computed anew from the bound tokens and units."""
    tokens = _bound(binding, BINDING_TOKENS)
    located = _locate(store, {d: tokens[d] for d in documents if d in tokens})
    units = _unit_rows(store, spec, binding, list(located), [layer])
    declared = spec.table(BINDING_TOKENS[0]).layer_columns(BINDING_TOKENS[1])
    for document, rows in _read(store, located, [c for c in declared if c in layer.reads]):
        doc = LL.DocumentInput(document, {}, {BINDING_TOKENS: rows, BINDING_UNITS: units.get(document, [])}, {}, {})
        done, _failed = _compute_each(doc, [layer.name])
        yield document, done[layer.name].document_row if layer.name in done else None


# --- completeness ----------------------------------------------------------------------------------------------------------------


def layer_problems(store: Store, spec, binding: Mapping[tuple[str, str, str], str], documents: Sequence[str], name: str) -> list[str]:
    """Why a release binding these parts may not carry the layer (empty: complete, current, computed on the bound tokens)."""
    layer = LL.LAYERS[name]
    members = set(documents)
    bound = {(t, l) for t, l, _k in binding}
    inputs = {d: pid for d, pid in _bound(binding, layer.inputs[0]).items() if d in members}
    located = _locate(store, inputs)
    wanted = list(documents) if layer.every_document else [d for d in inputs if located[d][2] > 0]
    rows = document_rows(store, spec, binding, name)
    counts = {key: {d: n for d, (_s, _a, n) in _locate(store, _bound(binding, key)).items()} for key in layer.row_tables}
    problems = layer.release_problems(rows.values(), counts, wanted)
    if layer.every_document:                                    # no input digest is stored: the values are computed again
        stated = {d: {k: v for k, v in row.items() if k != "document_id"} for d, row in rows.items() if d in members}
        stale = sum(1 for d, again in _computed_again(store, spec, binding, list(stated), layer) if again != stated[d])
        stale += sum(1 for d in stated if d not in inputs)
    else:
        entries = _entries(store, {d: located[d] for d in wanted if d in rows}, inputs)
        stale = sum(1 for d, entry in entries.items() if rows[d]["input_sha256"] != entry["content_digest"])
    if stale:
        problems.append(f"{stale} document(s) computed on other rows than the bound ones")
    problems += [f"it reads {a}, which these parts do not hold" for a in layer.after if not bound & set(LL.LAYERS[a].keys)]
    return problems


def bound_problems(store: Store, spec, binding: Mapping[tuple[str, str, str], str], documents: Sequence[str]) -> list[str]:
    """:func:`layer_problems` of every layer the binding holds a part of (``release.freeze``, kind ``release``)."""
    bound = {(t, l) for t, l, _k in binding}
    return [f"{name}: {p}" for name, layer in LL.LAYERS.items() if bound & set(layer.keys)
            for p in layer_problems(store, spec, binding, documents, name)]


def release_selection(store: Store, spec, binding: Mapping[tuple[str, str, str], str], members: Sequence[str], names: Sequence[str],
                      switches: LL.Switches) -> tuple[list[tuple[str, str]], dict[str, dict[str, Any]]]:
    """``((table, layer) pairs the release leaves out, per layer what was decided)`` for the layers ``names`` of the working state: a
    layer goes in only when the release switch is on and it is complete for the members."""
    drop: list[tuple[str, str]] = []
    report: dict[str, dict[str, Any]] = {}
    for layer in LL.ordered(names):
        why = switches.refusal(layer.name, "release")
        problems = [why] if why else layer_problems(store, spec, binding, members, layer.name)
        if layer.status == "PROVISIONAL":
            problems.append("its admission status is PROVISIONAL (the rules are not qualified): no release takes it")
        problems += [f"it is computed after {a}, which the release leaves out" for a in layer.after if not report.get(a, {}).get("included")]
        report[layer.name] = {"included": not problems, **({"why": problems[:10]} if problems else
                                                           {"decision": switches.on[(layer.name, "release")]})}
        if problems:
            drop += list(layer.keys)
    return drop, report


# --- the dry run -------------------------------------------------------------------------------------------------------------------


class _Survey:
    """The head's documents, their tokens and what of each layer is there."""

    def __init__(self, store: Store, state_id: str, names: Sequence[str], binding=None, journal: Sequence[Mapping[str, Any]] = ()):
        from . import release as R

        documents, cluster_of, bound, _groups = R.binding_of(store, state_id)
        self.documents, self.cluster_of = documents, cluster_of
        self.binding = bound if binding is None else binding
        self.carried = state_layers(store, state_id)
        self.names = [layer.name for layer in LL.ordered(names)]
        self.spec = press_spec(tuple(n for n in LL.LAYERS if n in self.carried or n in self.names))
        self.tokens = _bound(self.binding, BINDING_TOKENS)
        self.located = _locate(store, self.tokens)
        self.with_tokens = [d for d in documents if d in self.tokens and self.located[d][2] > 0]
        #: every document with a token part, also an empty one: the population of a layer of every document
        self.with_part = [d for d in documents if d in self.tokens]
        self.entries = _entries(store, {d: self.located[d] for d in self.with_part}, self.tokens)
        #: (layer, document) -> {table: (layer name, part id)} already there for the current tokens and rules
        self.done: dict[tuple[str, str], dict[str, tuple[str, str]]] = {}
        journalled = {(e["layer"], e["document_id"]): e for e in journal}
        index = store.location_index()
        for name in self.names:
            layer = LL.LAYERS[name]
            stored = document_rows(store, self.spec, self.binding, name) if name in self.carried else {}
            counts = {t: {d: n for d, (_s, _a, n) in _locate(store, _bound(self.binding, (t, l))).items()}
                      for t, l in layer.row_tables} if stored else {}
            for document in self.population(name):
                digest = self.entries[document]["content_digest"]
                row = stored.get(document)
                if row is not None and layer.is_current(row, digest) and (layer.every_document or _whole(layer, row, counts, document)):
                    self.done[(name, document)] = {t: (l, self.binding[(t, l, document)])
                                                   for t, l in (*layer.row_tables, layer.document_table)
                                                   if (t, l, document) in self.binding}
                    continue
                entry = journalled.get((name, document))
                if entry is not None and layer.is_current(entry["row"], digest) and entry.get("basis") == self.basis(layer, document) and \
                        all(pid in index for _l, pid in entry["parts"].values()):
                    self.done[(name, document)] = {t: tuple(v) for t, v in entry["parts"].items()}
        todo = {d for n in self.names for d in self.population(n) if (n, d) not in self.done}
        self.todo = [d for d in self.with_part if d in todo]

    def population(self, name: str) -> list[str]:
        """The documents the layer is to state something about."""
        return self.with_part if LL.LAYERS[name].every_document else self.with_tokens

    def applies(self, name: str, document: str) -> bool:
        return LL.LAYERS[name].every_document or self.located[document][2] > 0

    def basis(self, layer: LL.Layer, document: str) -> list[str] | None:
        """The bound parts a part of a layer of every document rests on -- what it read and what it anchors on -- since its row says
        none; ``None`` for the other layers, whose row states the digest of what it read."""
        if not layer.every_document:
            return None
        keys = (*layer.inputs, *((t, self.spec.table(t).base) for t, _l in layer.standoff))
        return [self.binding.get((t, l, document), "") for t, l in keys]

    def counts(self, store: Store) -> dict[str, Any]:
        return {"documents": len(self.documents), "documents_with_tokens": len(self.with_tokens),
                "tokens": sum(self.located[d][2] for d in self.with_tokens),
                "layers": {n: {"carried_by_the_state": n in self.carried,
                               "documents_done": sum(1 for d in self.population(n) if (n, d) in self.done),
                               "documents_to_do": sum(1 for d in self.population(n) if (n, d) not in self.done)} for n in self.names}}


def _whole(layer: LL.Layer, row: Mapping[str, Any], counts: Mapping[str, Mapping[str, int]], document: str) -> bool:
    """Are the stored rows the ones the document row states?"""
    stated = counts[layer.row_tables[0][0]].get(document, 0)
    return stated == row[layer.count] and all((counts[t].get(document, 0) > 0) == (stated > 0) for t, _l in layer.row_tables)


def _computed(store: Store, survey: _Survey, documents: Sequence[str]):
    """``(document, {layer: Computed}, {layer: why})`` for the layers each document lacks, from the stored parts: those computed,
    and why the others could not be."""
    nlp = _locate(store, {d: survey.binding[(*NLP_ROWS, d)] for d in documents})
    instruments = {d: rows[0]["nlp_instrument"] for d, rows in _read(store, nlp, ["nlp_instrument"])}
    needed = LL.ordered(LL.with_after(survey.names))
    if {key for layer in needed for key in layer.inputs} - {BINDING_TOKENS, BINDING_UNITS}:
        raise LinguisticRefused("a layer reads more than the tokens and units: the backfill does not read that yet")
    units = _unit_rows(store, survey.spec, survey.binding, documents, needed)
    declared = survey.spec.table(BINDING_TOKENS[0]).layer_columns(BINDING_TOKENS[1])
    reads = {c for layer in needed for c in layer.reads}
    columns = [c for c in declared if c in reads]
    for document, tokens in _read(store, {d: survey.located[d] for d in documents}, columns):
        doc = LL.DocumentInput(document, instruments[document], {BINDING_TOKENS: tokens, BINDING_UNITS: units.get(document, [])},
                               {BINDING_TOKENS: survey.entries[document]["content_digest"]}, {BINDING_TOKENS: tuple(declared)})
        # one document that cannot be computed stays without the layer and is named
        yield (document, *_compute_each(doc, [n for n in survey.names
                                               if (n, document) not in survey.done and survey.applies(n, document)]))


def plan(*, store_root: Path | str, state_id: str, layers: Sequence[str], compute: int = 0) -> dict[str, Any]:
    """The dry run: what a backfill of ``layers`` from ``state_id`` would do. Writes nothing. ``compute``: the layers of so many of
    the documents to do are computed in memory and thrown away (rows and seconds of a sample, evenly spread over the list)."""
    started = time.perf_counter()
    store = Store(store_root)
    survey = _Survey(store, state_id, layers)
    out: dict[str, Any] = {"dry_run": True, "state": state_id, **survey.counts(store)}
    out["survey_seconds"] = round(time.perf_counter() - started, 3)
    if compute and survey.todo:
        step = max(len(survey.todo) // compute, 1)
        sample = survey.todo[::step][:compute]
        t0 = time.perf_counter()
        rows = {n: 0 for n in survey.names}
        failed: dict[str, str] = {}
        for document, computed, why in _computed(store, survey, sample):
            if why:
                failed[document] = "; ".join(f"{n}: {w}" for n, w in why.items())
            for name, result in computed.items():
                rows[name] += sum(len(v) for v in result.rows.values())
        out["sample"] = {"documents": len(sample), "tokens": sum(survey.located[d][2] for d in sample), "rows": rows,
                         "failed": failed, "seconds": round(time.perf_counter() - t0, 3), "note": "a sample, not the stock"}
    return out


# --- the head steps ----------------------------------------------------------------------------------------------------------------


class _Head:
    """The work index's head under the store's writer lock: verified, its binding proven, ready for one declared step."""

    def __init__(self, store_root: Path | str, index_path: Path | str, state_id: str, lock: contextlib.ExitStack, what: str):
        from . import release as R
        from .press_incremental import _sha_file, proven_carry
        from .work_index import WorkIndex, WorkIndexError

        if not Path(index_path).is_file():
            raise LinguisticRefused(f"no work index at {index_path}")
        self.state_id = state_id
        self.idx = WorkIndex(index_path)
        try:
            self.store = Store(store_root)
            lock.enter_context(self.store.writer(f"csd {what} {state_id}"))
            head = self.idx.get("head")
            if not head:
                raise LinguisticRefused("the work index has no head state")
            self.head, self.previous = head, head["state"]
            if self.previous not in self.store.states() or \
                    _sha_file(self.store.release_dir(self.previous) / "CSD_RELEASE.json") != head["manifest_sha256"]:
                raise WorkIndexError(f"the index's head {self.previous} is not the state frozen in this store")
            begun = self.idx.begun()
            self.adopt, self.intake_no = False, None
            if begun:
                if begun.get("kind") != KIND or begun["state_id"] != state_id:
                    raise WorkIndexError(f"journal entry {begun['intake_no']} ({begun.get('kind') or 'intake'} of "
                                         f"{begun['state_id']}) is begun and not committed: resume it with its own command first")
                if state_id in self.store.states():
                    self.adopt, self.intake_no = True, begun["intake_no"]
                else:
                    self.idx.journal_end(begun["intake_no"], "ABANDONED", None, {"kind": KIND, "reason": "not frozen; redone"})
            elif state_id in self.store.states():
                raise LinguisticRefused(f"{state_id} is already frozen in this store")
            self.idx.sync_catalogue(self.store)
            self.prev = self.idx.head_binding()
            carried, why = proven_carry(self.idx.get("head_validation"), head, self.prev)
            if carried is None:
                raise WorkIndexError(f"the index's head binding is not proven ({why}): reconcile it first")
            self.manifest = R.manifest(self.store, self.previous)
            self.carried = state_layers(self.store, self.previous)
        except BaseException:
            self.idx.close()
            raise

    def move(self, new_spec, new_binding: Mapping[tuple[str, str, str], str], *, reason: str, provenance: Mapping[str, Any],
             decision: str, fail_at: str | None = None) -> dict[str, Any]:
        """Freeze ``new_binding`` as the working state ``state_id`` continuing the head and move the head to it."""
        from .restate import _freeze_and_move_head, _members

        documents, cluster_of, groups = _members(self.store, self.previous)
        had = self.manifest["corpus_spec"]["sha256"]
        spec_change = None if had == new_spec.sha256() else {"from_spec_sha256": had, "reason": reason}
        cursor = self.idx.cursor()["offset"]
        intake_no = self.intake_no if self.adopt else self.idx.journal_begin(self.state_id, cursor, kind=KIND)
        self.idx.begin()
        frozen, head_change, _synced = _freeze_and_move_head(
            self.idx, self.store, state_id=self.state_id, previous=self.previous, head=self.head, prev=self.prev,
            new_binding=new_binding, documents=documents, cluster_of=cluster_of, groups=groups, new_spec=new_spec,
            old_man=self.manifest, spec_change=spec_change,
            provenance={"kind": PROVENANCE_KIND, "from_state": self.previous,
                        "from_state_manifest_sha256": self.head["manifest_sha256"], "decision": decision, **provenance},
            adopt=self.adopt, intake_no=intake_no, cursor_offset=cursor,
            journal={"kind": KIND, "decision": decision}, fail_at=fail_at, timings={})
        return {"state": self.state_id, "previous": self.previous, "manifest_sha256": frozen["manifest_sha256"],
                "adopted": self.adopt, "spec_changed": spec_change is not None, **head_change}

    def close(self) -> None:
        self.idx.rollback()
        self.idx.close()


@contextlib.contextmanager
def _head(store_root, index_path, state_id: str, what: str):
    with contextlib.ExitStack() as lock:
        head = _Head(store_root, index_path, state_id, lock, what)
        try:
            yield head
        finally:
            head.close()


def _allowed(switches: LL.Switches, names: Sequence[str], uses: Sequence[str]) -> str:
    refusals = [r for n in names for u in uses if (r := switches.refusal(n, u))]
    if refusals or not names:
        raise LinguisticRefused("; ".join(refusals) or "no layer named")
    return ", ".join(sorted({switches.on[(n, u)] for n in names for u in uses}))


def _with_what_it_reads(names: Sequence[str], carried: Sequence[str]) -> None:
    """A chain takes a layer only beside the layers it reads: carried already, or named in the same step."""
    lacking = [f"{n} reads {a}" for n in names for a in LL.LAYERS[n].after if a not in names and a not in carried]
    if lacking:
        raise LinguisticRefused(f"{'; '.join(lacking)}, which the head does not carry: take them together or that one first")


def introduce(*, store_root: Path | str, index_path: Path | str, state_id: str, layers: Sequence[str],
              switches: LL.Switches | None = None) -> dict[str, Any]:
    """The chain takes the layer (its tables and stand-off columns), empty: from the next intake on, new documents have their rows (switch ``new_documents``).
    No part is written or rebound."""
    switches = switches if switches is not None else LL.load_switches()
    names = [layer.name for layer in LL.ordered(layers)]
    decision = _allowed(switches, names, ("new_documents",))
    with _head(store_root, index_path, state_id, "layers introduce") as head:
        _with_what_it_reads(names, head.carried)
        if set(names) <= set(head.carried) and not head.adopt:
            return {"state": head.previous, "written": False, "why": "the head carries the layer(s) already"}
        wanted = tuple(n for n in LL.LAYERS if n in head.carried or n in names)
        spec = press_spec(wanted)
        head.store.register_types(press_types(wanted), source=P.SPEC_NAME)
        return {"written": True, **head.move(spec, {k: v[0] for k, v in head.prev.items()}, decision=decision, provenance={
            "step": "introduce", "layers": names}, reason=f"the chain takes linguistic layer(s) {', '.join(names)} (decision {decision})")}


def remove(*, store_root: Path | str, index_path: Path | str, state_id: str, layers: Sequence[str], decision: str) -> dict[str, Any]:
    """The way back: the chain drops the layer (its tables and stand-off columns). Its parts stay stored, unbound; no other part
    changes."""
    if not str(decision or "").strip():
        raise LinguisticRefused("a layer is removed only under a recorded decision (decision reference missing)")
    names = [layer.name for layer in LL.ordered(layers)]
    with _head(store_root, index_path, state_id, "layers remove") as head:
        if not set(names) & set(head.carried) and not head.adopt:
            return {"state": head.previous, "written": False, "why": "the head does not carry the layer(s)"}
        wanted = tuple(n for n in head.carried if n not in names)
        orphaned = [f"{n} reads {a}" for n in wanted for a in LL.LAYERS[n].after if a not in wanted]
        if orphaned:
            raise LinguisticRefused(f"{'; '.join(orphaned)}: remove it together with what it reads")
        gone = layer_keys(names)
        binding = {k: v[0] for k, v in head.prev.items() if k[:2] not in gone}
        return {"written": True, **head.move(press_spec(wanted), binding, decision=decision, provenance={
            "step": "remove", "layers": names}, reason=f"the chain drops linguistic layer(s) {', '.join(names)} (decision {decision})")}


def _journal(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out = []
    for line in path.read_bytes().split(b"\n"):
        try:
            out.append(json.loads(line))
        except ValueError:           # the line a killed run did not finish: its documents are computed again
            continue
    return out


def _journal_add(path: Path, entries: Sequence[Mapping[str, Any]]) -> None:
    with open(path, "ab") as handle:
        if handle.tell():
            handle.write(b"\n")
        handle.write(b"\n".join(json.dumps(e, ensure_ascii=False, sort_keys=True).encode("utf-8") for e in entries))
        handle.flush()
        os.fsync(handle.fileno())


def backfill(*, store_root: Path | str, index_path: Path | str, state_id: str, layers: Sequence[str], workdir: Path | str,
             switches: LL.Switches | None = None, batch_documents: int = 2000, max_documents: int | None = None,
             row_group_rows: int = 1_000_000, fail_after_batches: int | None = None, fail_at: str | None = None,
             progress=None) -> dict[str, Any]:
    """The layers for the documents of the work index's head that lack them, computed from the stored token parts, then one working
    state ``state_id`` that binds them and the head is moved to it. Needs the switches ``new_documents`` and ``backfill``.

    Resumable by document: each batch's parts are written and then named in ``workdir``'s journal; a rerun takes them from there
    (only for the same tokens and rules). With nothing to do, nothing is written. ``max_documents``: at most so many documents in this
    run (the state then carries an incomplete layer, which no release takes). ``fail_after_batches`` and ``fail_at`` (tests)."""
    from .intake import Intake

    started = time.perf_counter()
    switches = switches if switches is not None else LL.load_switches()
    names = [layer.name for layer in LL.ordered(layers)]
    decision = _allowed(switches, names, ("new_documents", "backfill"))
    workdir = Path(workdir)
    journal_path = workdir / JOURNAL_FILE
    with _head(store_root, index_path, state_id, "layers backfill") as head:
        _with_what_it_reads(names, head.carried)
        store = head.store
        journal = _journal(journal_path)
        binding = {k: v[0] for k, v in head.prev.items()}
        survey = _Survey(store, head.previous, names, binding=binding, journal=journal)
        todo = survey.todo[:max_documents] if max_documents is not None else survey.todo
        before = survey.counts(store)
        changes_nothing = set(names) <= set(head.carried) and not todo and \
            all(binding.get((t, l, d)) == pid for (_n, d), parts in survey.done.items() for t, (l, pid) in parts.items())
        if changes_nothing and not head.adopt:
            return {"state": head.previous, "written": False, "why": "every document with tokens is done", **before}
        wanted = tuple(n for n in LL.LAYERS if n in head.carried or n in names)
        store.register_types(press_types(wanted), source=P.SPEC_NAME)
        workdir.mkdir(parents=True, exist_ok=True)
        # in the order of the token segments, so that a batch reads few of them
        todo = sorted(todo, key=lambda d: survey.located[d][:2])
        failed: dict[str, str] = {}
        written = {"parts_new": 0, "rows_new": 0, "segments_written": 0, "bytes_written": 0}
        batches = 0
        for start in range(0, len(todo), batch_documents):
            batch = todo[start:start + batch_documents]
            intake = Intake(store, survey.spec, intake_id=f"layers-{state_id}-{start:07d}", staging=True,
                            row_group_rows=row_group_rows, part_lookup=head.idx.has_part)
            entries: list[dict[str, Any]] = []
            for document, computed, why in _computed(store, survey, batch):
                if why:
                    failed[document] = "; ".join(f"{n}: {w}" for n, w in why.items())
                pins, cluster = survey.entries[document]["binds"], survey.cluster_of[document]
                for name, result in computed.items():
                    layer = LL.LAYERS[name]
                    parts = {}
                    for (t, l), rows in (*result.rows.items(), (layer.document_table, [result.document_row])):
                        if (t, l) in layer.standoff:                       # beside the stored base part, which stays as it is
                            base = survey.binding[(t, survey.spec.table(t).base, document)]
                            pid = intake.add_layer_part(t, l, document, rows, anchor_part=base, merged=pins, doc_parts={},
                                                        cluster=cluster)
                        else:
                            pid = intake.add_computed(t, document, rows, pins=pins, cluster=cluster)
                        parts[t] = (l, pid)
                    survey.done[(name, document)] = parts
                    entries.append({"layer": name, "document_id": document, "row": result.document_row, "parts": parts,
                                    **({"basis": survey.basis(layer, document)} if layer.every_document else {})})
            receipt = intake.close(provenance={"kind": PROVENANCE_KIND, "from_state": head.previous, "layers": names,
                                               "decision": decision})
            head.idx.sync_catalogue(store)
            if entries:
                _journal_add(journal_path, entries)
            for key in written:
                written[key] += receipt[key]
            batches += 1
            if progress:
                progress({"documents": start + len(batch), "of": len(todo), "seconds": round(time.perf_counter() - started, 1)})
            if fail_after_batches is not None and batches >= fail_after_batches:
                raise RuntimeError("injected interruption after a batch (test)")

        # the binding: the head's, and for every document that is done its layer parts in place of the head's
        for (name, document), parts in survey.done.items():
            layer = LL.LAYERS[name]
            for table, lname in layer.keys:
                binding.pop((table, lname, document), None)
            for table, (lname, pid) in parts.items():
                binding[(table, lname, document)] = pid
        remaining = {n: sum(1 for d in survey.population(n) if (n, d) not in survey.done) for n in names}
        moved = head.move(survey.spec, binding, decision=decision, fail_at=fail_at, provenance={
            "step": "backfill", "layers": names, "documents": len(todo), "remaining": remaining, "written": written},
            reason=f"the chain takes linguistic layer(s) {', '.join(names)} (decision {decision})")
        linguistic = layer_keys(LL.LAYERS)          # the token table's own parts (tokens, NER): the same before and after
        tokens_of = lambda bound: {k for k in bound if k[0] == BINDING_TOKENS[0] and k[:2] not in linguistic}  # noqa: E731
        tokens_same = tokens_of(binding) == tokens_of(head.prev) and all(binding[k] == head.prev[k][0] for k in tokens_of(head.prev))
    return {"written": True, **moved, **before, "documents_processed": len(todo), "remaining": remaining, "failed": failed,
            "batches": batches, **written, "token_parts_unchanged": tokens_same,
            "seconds": round(time.perf_counter() - started, 3), "finished_utc": utc_now()}


__all__ = ["LinguisticRefused", "KIND", "press_spec", "press_types", "state_layers", "spec_for_state", "head_spec", "head_of_index", "layer_keys",
           "document_input", "add_to_document", "document_rows", "layer_problems", "bound_problems", "release_selection", "plan",
           "introduce", "remove", "backfill"]
