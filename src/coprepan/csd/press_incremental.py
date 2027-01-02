"""The incremental press intake: one ``working_state`` from what the ledger gained since the last one, with no pass over the corpus.

``press_build.build_state`` (Phase II) reads the whole ledger three times per intake, every fetch record of the workspace, sealed
packs in order until the new fetches are found, the reuse pickle and the memo in full, every catalogue of the store (reuse test,
previous binding, freeze) and restates every relation subject and every corpus-state group. This module makes the same state
from the work index (:mod:`.work_index`):

1. the ledger prefix is checked (tail, last block, one block in rotation) and only the bytes after the cursor are read;
2. each new row updates its fetch's last state (``scientific_processing.last_state``: the scope versions, failures), its run and,
   when the row is ``DONE_ANNOTATED``, whether a hold covers it; a changed holds register re-evaluates the annotated fetches from
   the index (no ledger read); a changed set of scope versions refuses (reconciliation, ``rebuild``);
3. a new fetch's record comes from its unit (``delivery``) or the legacy pack cache, read only and never written; its pack is
   opened through its stored index -- no other pack is read;
4. one version per work, decided **before** any part is written: a work with one new fetch is taken in directly; a work with
   several is read first and decided in the order the Phase II reader met them, so the outcome and the recorded supersessions are
   those of ``press_build`` -- but a version superseded within the intake writes no part;
5. only the relation subjects whose pairs changed (a new or departed member and its partners) are restated; only the runs with
   new rows (decisions), the runs whose fetches changed (exclusions) and the new outlets are; everything else keeps its part;
6. the freeze reads the cached catalogues; the index changes commit with the new head after the freeze, in one transaction.

The result is the state ``press_build`` makes from the same ledger prefix (``press_qualify``/``csd_press equivalence``); what is
corpus-proportional and stays is named in the run report (the freeze of a complete binding; the store's segment headers).
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import time
from datetime import date
from pathlib import Path
from typing import Any, Mapping

from .. import linguistic_layers as LL
from . import linguistic as LI
from . import press as P
from . import release as R
from .intake import Intake
from .store import Store, utc_now
from .work_index import WorkIndex, WorkIndexError

PER_DOCUMENT_TABLES = ("documents", "units", "sentences", "tokens")
CORPUS_TABLES = ("decisions", "exclusions", "outlets")
VIOLATION = "analysis_contract_violation"
#: The refusals :data:`analysis_export.EMPTY_LEMMA_RULE` answers (CPD-0096); any other finding stays refused.
EMPTY_LEMMA_REFUSALS = "SELECT fetch_id FROM refused WHERE reason=? AND detail LIKE '%lemma='''' is not a valid value%'"
UNIT_KIND = "not_in_bundle_unit_kind"
WITHDRAWN = "withdrawn"                     # contract 6.3: a recorded legal withdrawal (never an exclusion by choice)
DONE = "DONE_ANNOTATED"


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class _Context:
    """The repository readings an intake depends on, and their digests (a change is detected, never assumed)."""

    def __init__(self, runtime: Path):
        from .. import core_pipeline, layer_store, own_material, registry, scientific_processing as SP, source_monitor

        self.SP = SP
        self.workspace = core_pipeline.Workspace(Path(runtime))
        self.scope = SP.load_scope()
        self.versions = sorted(SP.versions_of(self.scope))
        self.registry_path = SP._REPOSITORY / "config" / "outlet_registry.json"
        self.reg = registry.load_registry(self.registry_path)
        self.registry_sha = _sha_file(self.registry_path)
        self.holds_path = SP._REPOSITORY / source_monitor.HOLDS_PATH
        self.holds = source_monitor.holds(SP._REPOSITORY)
        self.holds_sha = _sha_file(self.holds_path)
        self.is_held = source_monitor.is_held
        self.own_material = own_material
        self.conditioned, self.verdicts = own_material.state(self.reg, SP._REPOSITORY)
        self.layers = layer_store.LayerStore(Path(runtime) / "layers")


# --- fetch records: units and the legacy pack cache, read only ---------------------------------------------------------------

PENDING_LOCAL = "PRESERVATION_PENDING_LOCAL"      # scientific_processing.PENDING_LOCAL: a document whose raw data the share does not hold yet


def _gate_local(idx: WorkIndex, ctx: _Context, ledger: Path, rows: list) -> tuple[list, dict[str, list[int]], set[int], set[str]]:
    """CPD-0068: a dataset rests on ``RAW_PRESERVED`` raw data only. A ledger row processed from a *local* unit (``delivery.raw_basis``
    ``LOCAL_VERIFIED``) whose run has no admitted regular unit yet is **not applied**: it is kept in the index (``deferred_local``:
    fetch id -> its ledger lines) and decided on again at every intake -- the cursor moves past the line, so the index itself must
    remember it. Once the regular unit is admitted the rows are applied as any others (their records then come from the regular
    unit) and their run is restated.

    A later row of the same fetch is authoritative: it supersedes the held rows. A held row whose regular unit **is** admitted is
    applied (before the later row, in ledger order); one whose regular unit is not admitted is **dropped**, never applied -- its
    unit file may not exist, and the dataset takes no row of a not yet preserved basis. A dropped line is remembered
    (``superseded_local``) so a restated run keeps leaving it out of its decision log; when its run's regular unit is admitted later it
    is a decision of the dataset again and its run is restated. Returns ``(the rows to take now, in ledger order; {fetch_id: [lines]}
    still pending; the lines the dataset does not take now, pending and dropped; the runs to restate for a dropped line that became
    takeable)``."""
    held: dict[str, list[int]] = {fid: [int(n) for n in lines] for fid, lines in (idx.get("deferred_local") or {}).items()}
    dropped: set[int] = {int(n) for n in (idx.get("superseded_local") or [])}
    local = lambda r: (r.get("delivery") or {}).get("raw_basis") == ctx.SP.LOCAL_VERIFIED  # noqa: E731
    if not held and not dropped and not any(local(r) for _ln, _off, _n, r in rows):
        return rows, {}, set(), set()
    regular = ctx.SP.unit_admissions(ctx.workspace, check=False, local=False)["regular_runs"]
    preserved = lambda r: ctx.SP.row_raw_basis(r, regular) == ctx.SP.RAW_PRESERVED  # noqa: E731
    new_lines = {ln for ln, _off, _n, _r in rows}
    released_lines: list[int] = []
    for ln, _off, _n, r in rows:                           # in ledger order: a later row of the fetch decides
        fid = r["fetch_id"]
        if local(r) and not preserved(r):
            held.setdefault(fid, []).append(ln)
            continue
        for n in held.pop(fid, []):                        # superseded by a row that is applied now
            if preserved(idx.row_at(ledger, n)):
                if n not in new_lines:
                    released_lines.append(n)               # its regular unit is admitted: applied first, in ledger order
            else:
                dropped.add(n)                             # never applied: the later row is authoritative
    for fid, lines in sorted(held.items(), key=lambda item: item[1][0]):
        if lines[-1] in new_lines:
            continue                                       # judged just now
        if preserved(idx.row_at(ledger, lines[-1])):
            released_lines += [n for n in lines if n not in new_lines]
            del held[fid]
    restate: set[str] = set()
    for n in sorted(dropped - new_lines):                  # a dropped line whose regular unit has been admitted since
        if preserved(idx.row_at(ledger, n)):
            dropped.discard(n)
            restate.add(idx.db.execute("SELECT run_id FROM lrows WHERE line=?", (n,)).fetchone()[0])
    released = []
    for ln in sorted(released_lines):
        offset, length = idx.db.execute("SELECT offset, length FROM lrows WHERE line=?", (ln,)).fetchone()
        released.append((ln, offset, length, idx.row_at(ledger, ln)))
    idx.put("superseded_local", sorted(dropped))
    taken = released + [row for row in rows if row[0] not in dropped]
    return taken, held, {n for lines in held.values() for n in lines} | dropped, restate


def _load_unit(idx: WorkIndex, ctx: _Context, delivery: Mapping[str, Any]) -> None:
    """The items of the unit a row's delivery names, as ``scientific_processing.unit_records`` builds them -- after the checks
    of ``unit_admissions`` (where it lies, the authorisation, the recorded pack check). Read only. A row processed from a *local* unit
    (``raw_basis`` ``LOCAL_VERIFIED``) that reaches here is one whose regular unit is admitted (:func:`_gate_local`): its records come
    from that regular unit, the one file ``units/<run>.json``. The digest such a row names is the local unit's, so the check is that
    the regular unit's own digest has a recorded ADMITTED pack check (below), not that the file equals the row's digest. A regular
    unit that is not published is a :class:`WorkIndexError`."""
    from .. import exchange as X

    local = delivery.get("raw_basis") == X.LOCAL_VERIFIED
    path = X.units_directory(ctx.workspace.root, delivery["intake_id"]) / f"{delivery['run_id']}.json"
    if local:
        if not path.is_file():
            raise WorkIndexError(f"unit {path.name}: a row processed from a local unit, but the regular unit of its run is not published")
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
    else:
        sha = delivery["unit_sha256"]
    if idx.db.execute("SELECT 1 FROM units WHERE unit_sha256=?", (sha,)).fetchone():
        return
    if not local and hashlib.sha256(path.read_bytes()).hexdigest() != sha:
        raise WorkIndexError(f"unit {path.name}: not the bytes the ledger row names ({sha[:12]})")
    unit = X.read_unit(path)
    if unit["intake_id"] != delivery["intake_id"] or unit["run_id"] != delivery["run_id"]:
        raise WorkIndexError(f"unit {path.name} does not belong where it lies")
    if ctx.SP.intake_authorizations().get(unit["intake_id"]) != unit["authorization_id"]:
        raise WorkIndexError(f"intake {unit['intake_id']} is not authorised under {unit['authorization_id']}")
    checked = ctx.SP._units_checked(ctx.workspace).get(sha)
    if not checked or checked.get("outcome") != "ADMITTED":
        raise WorkIndexError(f"unit {path.name}: no recorded ADMITTED pack check")
    admission = {"intake_id": unit["intake_id"], "authorization_id": unit["authorization_id"], "unit": unit, "unit_sha256": sha}
    records = ctx.SP.unit_records({unit["run_id"]: admission})
    idx.db.executemany("INSERT OR REPLACE INTO loc(fetch_id, source, pack_id, record) VALUES (?, 'unit', ?, ?)",
                       [(r["fetch_id"], r["_pack_id"], json.dumps(r, sort_keys=True)) for r in records])
    idx.db.execute("INSERT INTO units(unit_sha256, intake_id, run_id, packs) VALUES (?,?,?,?)",
                   (sha, unit["intake_id"], unit["run_id"], json.dumps(sorted(p["pack_id"] for p in unit["packs"]))))


def _named_packs(ctx: _Context) -> set[str]:
    from .. import exchange as X

    named: set[str] = set()
    for directory in sorted(p for p in (ctx.workspace.root / "intake").glob("*") if p.is_dir() and ctx.SP.is_unit_intake(p)):
        for path in X.unit_files(ctx.workspace.root, directory.name):
            try:
                named.update(p["pack_id"] for p in X.read_unit(path)["packs"])
            except X.ExchangeError:
                continue
    return named


def _load_legacy(idx: WorkIndex, ctx: _Context, missing: set[str]) -> dict[str, int]:
    """Records of fetches in sealed packs no unit names (``legacy_records``): the workspace's cache, read only; a sealed pack the
    cache lacks is scanned here and remembered in the index -- the workspace is never written."""
    from .. import pack
    from ..canary_driver import pack_ids

    out = {"cache_records": 0, "packs_scanned": 0}
    cache = ctx.SP.ledger_path(ctx.workspace).parent / ctx.SP.LEGACY_PACKS
    named = _named_packs(ctx)
    sig = [cache.stat().st_size, cache.stat().st_mtime_ns] if cache.exists() else None
    if sig and idx.get("legacy_cache_sig") != sig:
        data = json.loads(cache.read_text(encoding="utf-8"))
        rows = [(r["fetch_id"], pid, json.dumps(r, sort_keys=True)) for pid, recs in data["packs"].items() if pid not in named
                for r in recs]
        idx.db.executemany("INSERT OR IGNORE INTO loc(fetch_id, source, pack_id, record) VALUES (?, 'legacy', ?, ?)", rows)
        idx.db.executemany("INSERT OR IGNORE INTO packs_seen(pack_id) VALUES (?)", [(p,) for p in data["packs"]])
        idx.put("legacy_cache_sig", sig)
        out["cache_records"] = len(rows)
    still = {f for f in missing if not idx.db.execute("SELECT 1 FROM loc WHERE fetch_id=?", (f,)).fetchone()}
    if still:
        seen = {p for (p,) in idx.db.execute("SELECT pack_id FROM packs_seen")}
        for identifier in pack_ids(ctx.workspace):
            sealed = ctx.workspace.packs / f"{identifier}.warc.gz"
            if identifier in seen or identifier in named or not sealed.exists():
                continue
            for entry in pack.scan(sealed, identifier):
                record = pack.read_fetch_record(sealed, entry)
                if record.get("fetch_kind") == "item" and record.get("outcome") == "FETCHED" and 200 <= int(record["response"]["status"]) < 300:
                    slim = ctx.SP._slim(record, identifier)
                    idx.db.execute("INSERT OR IGNORE INTO loc(fetch_id, source, pack_id, record) VALUES (?, 'legacy', ?, ?)",
                                   (slim["fetch_id"], identifier, json.dumps(slim, sort_keys=True)))
            idx.db.execute("INSERT OR IGNORE INTO packs_seen(pack_id) VALUES (?)", (identifier,))
            out["packs_scanned"] += 1
    return out


def _work_of(ctx: _Context, record: Mapping[str, Any]) -> str | None:
    """The work (document id) of a fetch from its record alone, when the record carries the final address (legacy records do);
    otherwise unknown before reading. Checked against the document after reading."""
    from .. import identity

    final = (record.get("response") or {}).get("final_url")
    if not final:
        return None
    key = identity.canonical_url_key(ctx.reg.url_rules(record["outlet_id"]), requested_url=record["request"]["requested_url"],
                                     final_url=final).key
    return identity.document_id(record["outlet_id"], key)


def _record(idx: WorkIndex, fetch_id: str) -> dict[str, Any] | None:
    row = idx.db.execute("SELECT record FROM loc WHERE fetch_id=?", (fetch_id,)).fetchone()
    return json.loads(row[0]) if row else None


# --- reading one candidate (the per-entry body of scientific_processing.export_candidates) ----------------------------------

def _read_candidate(ctx: _Context, row: Mapping[str, Any], record: Mapping[str, Any], entry, *, extraction_only: bool = False):
    from .. import analysis_export, enrichment, identity, nlp_annotation as NLP, pack
    from .. import quarter as QS
    from .. import core_pipeline

    sealed = ctx.workspace.packs / f"{record['_pack_id']}.warc.gz"
    stored = pack.read_fetch_record(sealed, entry)
    extracted = ctx.SP.replay_extractor(row).run(pack.read_body(sealed, entry), body_sha256=stored["body_sha256"],
                                                  **core_pipeline._extraction_arguments(stored))
    if hashlib.sha256(extracted.payload).hexdigest() != row["extraction_payload_sha256"]:
        raise analysis_export.ExportRefused(f"{row['fetch_id']}: the extraction is not the one the ledger row names")
    url = record["request"]["requested_url"]
    key = identity.canonical_url_key(ctx.reg.url_rules(record["outlet_id"]), requested_url=url,
                                     final_url=stored["response"].get("final_url")).key
    document = identity.document_id(record["outlet_id"], key)
    version = identity.document_version_id(document, extracted.record["extracted_text_sha256"])
    if analysis_export.typed_refusal(version, extracted.record):
        return {"refused": UNIT_KIND}
    skipped = analysis_export.typed_projection(version, extracted.record)[1]
    annotation = json.loads(ctx.layers.read(NLP.STAGE, row["nlp"]["fingerprint"]).decode("utf-8"))
    sentences, texts = NLP.export_annotation(annotation)
    candidate = {"outlet_id": record["outlet_id"], "document_id": document, "record": extracted.record, "document_version_id": version,
                 "annotation": sentences, "unit_texts": texts, "normalized": True, "fetched_at": record["fetch_started_at"]}
    stated = row["publication_date"]
    candidate["publication_date"] = {"date": stated["date"], "basis": stated["basis"],
                                     "cohort": QS.quarter_of(date.fromisoformat(stated["date"])).label}
    found = {"candidate": candidate, "row": row, "record": record, "stored": stored, "extracted": extracted, "annotation": annotation}
    fp = (row.get("metadata") or {}).get("fingerprint")
    found["enrichment"] = json.loads(ctx.layers.read(enrichment.STAGE, fp).decode("utf-8")) if fp else None
    return {"found": found, "skipped_units": len(skipped)}


# --- the intake -----------------------------------------------------------------------------------------------------------------

class _Steps(dict):
    """Step timings; with a probe (process (read, written) bytes), also the bytes since the previous step, per step."""

    def __init__(self, probe=None):
        super().__init__()
        self.probe, self.io = probe, {}
        self.last = probe() if probe else None

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        if self.probe and self.last:
            now = self.probe()
            if now:
                self.io[key] = {"read": now[0] - self.last[0], "written": now[1] - self.last[1]}
                self.last = now


def build_increment(*, runtime: Path, ledger: Path, store_root: Path, index_path: Path, state_id: str, staging: bool = True,
                    full_check: bool = False, crash_after_freeze: bool = False, progress=None, probe=None,
                    reference_freeze: bool = False, hard_exit: str | None = None, linguistic_switches=None) -> dict[str, Any]:
    """``probe``: an optional callable giving the process's (bytes read, bytes written) so far; the result then carries
    ``io_by_step``. ``reference_freeze``: validate every binding entry (the reference path) instead of carrying the head's.

    Linguistic layers (``linguistic_layers``; inactive): the chain continues with the layer tables its head carries. A new document
    gets the rows of a carried layer only when the ``new_documents`` switch is on (``linguistic_switches``, default: the tracked
    configuration); a switch that is on for a layer the head does not carry adds nothing (``csd.linguistic.introduce`` is the
    declared step) and is reported. A document whose layer cannot be computed is taken in without it and named: the layer is then
    incomplete and no release takes it until a backfill has completed it."""
    from ..analysis_contract import ContractViolation
    from .. import analysis_export, pack

    started = time.perf_counter()
    t = _Steps(probe)
    io = {"ledger_bytes_read": 0}
    idx = WorkIndex(index_path)
    index_bytes_before = idx.bytes_on_disk()
    lock = contextlib.ExitStack()
    try:
        store = Store(store_root, create=True)
        lock.enter_context(store.writer(f"press increment {state_id}"))      # one writer per store, as press_build
        ctx = _Context(Path(runtime))
        head = idx.get("head")
        adopt = None
        begun = idx.begun()
        if begun and begun.get("kind"):                # a declared step (restate, layers) is resumed by its own, never adopted here
            raise WorkIndexError(f"a {begun['kind']} step to {begun['state_id']} was begun and did not commit; rerun it "
                                 "(csd_press restate-status or restate-versions, or linguistic_backfill: the one that was begun) "
                                 "before the next intake")
        if begun:                                  # a crash after the journal was begun: was the state frozen?
            if begun["state_id"] in store.states():
                adopt = begun["state_id"]
                if adopt != state_id:
                    raise WorkIndexError(f"intake {begun['intake_no']} froze {adopt} but did not commit; rerun it as {adopt}")
            else:
                idx.journal_end(begun["intake_no"], "ABANDONED", None, {"reason": "not frozen; redone"})
        switches = linguistic_switches if linguistic_switches is not None else LL.load_switches()
        switched = switches.layers("new_documents")
        if head:
            if head["state"] not in store.states() or _sha_file(store.release_dir(head["state"]) / "CSD_RELEASE.json") != head["manifest_sha256"]:
                raise WorkIndexError(f"the index's head {head['state']} is not the state frozen in this store")
            carried_layers = LI.state_layers(store, head["state"])
        else:
            carried_layers = switched                  # the first state of a chain: nothing to change a specification against
        writing = [n for n in carried_layers if n in switched]
        layer_keys = LI.layer_keys(carried_layers)          # (table, layer)
        spec = LI.press_spec(carried_layers)
        store.register_types(LI.press_types(carried_layers), source=P.SPEC_NAME)
        layer_failed: dict[str, str] = {}
        if head:
            R.check_continuation(store, head["state"], spec)
        stored_versions = idx.get("scope_versions")
        if stored_versions is not None and stored_versions != ctx.versions:
            raise WorkIndexError(f"scope versions changed ({stored_versions} -> {ctx.versions}): rebuild the index (reconciliation)")
        previous = head["state"] if head else None

        t0 = time.perf_counter()
        check = idx.verify_prefix(ledger, full=full_check)
        rows, cursor, blocks = idx.read_new(ledger)
        io["ledger_bytes_read"] += check["bytes_read"] + (cursor["offset"] - check["offset"])
        t["ledger"] = round(time.perf_counter() - t0, 3)
        intake_no = adopt and begun["intake_no"] or idx.journal_begin(state_id, check["offset"])

        idx.begin()
        # segments the cache lacks (a compaction, a crashed intake's): their parts count for the reuse test and the locations
        synced_before = idx.sync_catalogue(store)
        # --- 1. the new rows -------------------------------------------------------------------------------------------------
        t0 = time.perf_counter()
        touched: set[str] = set()                  # fetches whose exclusion standing may have changed
        old_runs: dict[str, str] = {}
        runs_new_rows: set[str] = set()
        done_new: set[str] = set()
        if idx.get("lemma_rule") != analysis_export.EMPTY_LEMMA_RULE:    # CPD-0096: refusals the rule answers are read again
            again = [f for (f,) in idx.db.execute(EMPTY_LEMMA_REFUSALS, (VIOLATION,))]
            idx.db.executemany("DELETE FROM refused WHERE fetch_id=?", [(f,) for f in again])
            touched.update(again)
        idx.db.executemany("INSERT INTO lrows(line, offset, length, run_id, fetch_id) VALUES (?,?,?,?,?)",
                           [(ln, off, n, r.get("run_id") or "unknown", r.get("fetch_id")) for ln, off, n, r in rows])
        rows_read = rows
        rows, pending_local, deferred_lines, restate_local = _gate_local(idx, ctx, ledger, rows)   # CPD-0068: rows of a not yet preserved basis wait
        runs_new_rows |= restate_local                 # a superseded row that became takeable: its run's decisions are restated
        for ln, _off, _n, r in rows:
            fid, run = r["fetch_id"], r.get("run_id") or "unknown"
            runs_new_rows.add(run)
            touched.add(fid)
            prior = idx.db.execute("SELECT state, failures, run_of FROM fstate WHERE fetch_id=?", (fid,)).fetchone()
            if prior and prior[2] != run:
                old_runs.setdefault(fid, prior[2])
            if ln in deferred_lines:             # processed from a local unit, raw data not preserved: no state, no record, no document
                idx.db.execute("INSERT INTO fstate(fetch_id, run_of) VALUES (?, ?) ON CONFLICT(fetch_id) DO UPDATE SET run_of=excluded.run_of",
                               (fid, run))
                continue
            if r.get("delivery"):
                _load_unit(idx, ctx, r["delivery"])
            if r["scope_version"] in ctx.versions:
                failures = (prior[1] if prior else 0) + (r["state"] == ctx.SP.FAILED)
                idx.db.execute("INSERT INTO fstate(fetch_id, state, failures, last_line, outlet_id, run_of, held) VALUES (?,?,?,?,?,?,NULL) "
                               "ON CONFLICT(fetch_id) DO UPDATE SET state=excluded.state, failures=excluded.failures, "
                               "last_line=excluded.last_line, outlet_id=excluded.outlet_id, run_of=excluded.run_of, held=NULL",
                               (fid, r["state"], failures, ln, r["outlet_id"], run))
                if r["state"] == DONE:
                    done_new.add(fid)
            else:
                idx.db.execute("INSERT INTO fstate(fetch_id, run_of) VALUES (?, ?) ON CONFLICT(fetch_id) DO UPDATE SET run_of=excluded.run_of",
                               (fid, run))
        missing = {f for f in done_new if _record(idx, f) is None}
        legacy = _load_legacy(idx, ctx, missing) if missing else {}
        # --- 2. holds -------------------------------------------------------------------------------------------------------
        recheck = set(done_new)
        holds_changed = idx.get("holds_sha256") not in (None, ctx.holds_sha)
        if holds_changed:
            recheck |= {f for (f,) in idx.db.execute("SELECT fetch_id FROM fstate WHERE state=?", (DONE,))}
        for outlet in sorted(ctx.conditioned):     # a verdict may have been withdrawn since: looked at again at every intake
            recheck |= {f for (f,) in idx.db.execute("SELECT fetch_id FROM fstate WHERE state=? AND outlet_id=?", (DONE, outlet))}
        for fid in sorted(recheck):
            record = _record(idx, fid)
            if record is None:
                raise WorkIndexError(f"{fid}: annotated, but no fetch record in a unit or a sealed legacy pack")
            outlet = idx.db.execute("SELECT outlet_id FROM fstate WHERE fetch_id=?", (fid,)).fetchone()[0]
            held = 1 if ctx.is_held(outlet, record["fetch_started_at"], ctx.holds) else 0
            if not held and outlet in ctx.conditioned:
                line = idx.db.execute("SELECT last_line FROM fstate WHERE fetch_id=?", (fid,)).fetchone()[0]
                held = int(ctx.own_material.blocks(idx.row_at(ledger, line), conditioned=ctx.conditioned, verdicts=ctx.verdicts))
            before = idx.db.execute("SELECT held FROM fstate WHERE fetch_id=?", (fid,)).fetchone()[0]
            if before != held:
                touched.add(fid)
            idx.db.execute("UPDATE fstate SET held=? WHERE fetch_id=?", (held, fid))
        # --- 2b. late corrections and decisions: a work one of whose read fetches got a new row or a changed hold is decided
        # again, as a build from this ledger prefix would decide it -- every read version of the work becomes a candidate again
        # (a version that is no longer annotated, or held, is not one; an older version may take its place). A fetch's refusal
        # is re-examined on a new row. Parts and reuse entries are found again by identity; nothing is rewritten.
        new_row_fids = {r["fetch_id"] for _ln, _off, _n, r in rows}
        if new_row_fids:
            idx.db.executemany("DELETE FROM refused WHERE fetch_id=?", [(f,) for f in sorted(new_row_fids)])
        redo_works = {w for (w,) in (idx.db.execute("SELECT work FROM fetch WHERE fetch_id=?", (f,)).fetchone() or (None,)
                                     for f in sorted(touched)) if w is not None}
        redone = 0
        for work in sorted(redo_works):
            versions = [f for (f,) in idx.db.execute("SELECT fetch_id FROM fetch WHERE work=?", (work,))]
            idx.db.execute("DELETE FROM member WHERE work=?", (work,))
            idx.db.executemany("DELETE FROM fetch WHERE fetch_id=?", [(f,) for f in versions])
            idx.db.executemany("DELETE FROM superseded WHERE fetch_id=?", [(f,) for f in versions])
            touched.update(versions)
            redone += len(versions)
        t["rows_and_holds"] = round(time.perf_counter() - t0, 3)

        # --- 3. candidates: annotated, not held, never read, never refused --------------------------------------------------
        t0 = time.perf_counter()
        wanted = [f for (f,) in idx.db.execute(
            "SELECT fetch_id FROM fstate WHERE state=? AND held=0 AND fetch_id NOT IN (SELECT fetch_id FROM fetch) "
            "AND fetch_id NOT IN (SELECT fetch_id FROM refused)", (DONE,))]
        located = []                               # (pack_id, position, fetch_id, row, record, entry)
        by_pack: dict[str, list[str]] = {}
        for fid in wanted:
            by_pack.setdefault(_record(idx, fid)["_pack_id"], []).append(fid)
        for pid in sorted(by_pack):
            index = {e.fetch_id: (i, e) for i, e in enumerate(pack.read_index(ctx.workspace.packs, pid))}
            for fid in by_pack[pid]:
                if fid not in index:
                    raise analysis_export.ExportRefused(f"{fid}: not in its pack {pid}")
                last_line, failures = idx.db.execute("SELECT last_line, failures FROM fstate WHERE fetch_id=?", (fid,)).fetchone()
                row = {**idx.row_at(ledger, last_line), "failures": failures}       # last_state's row, as exportable yields it
                located.append((pid, index[fid][0], fid, row, _record(idx, fid), index[fid][1]))
        located.sort(key=lambda x: (x[0], x[1]))   # the Phase II reader's order: pack id, then position in the pack
        hint: dict[str, list[int]] = {}             # work -> candidates of this intake (a work with several is contested)
        works: list[str | None] = []
        for i, (_p, _pos, fid, row, record, _e) in enumerate(located):
            work = row.get("document_id") or _work_of(ctx, record)
            works.append(work)
            hint.setdefault(work or f"?{fid}", []).append(i)
        t["select"] = round(time.perf_counter() - t0, 3)

        # withdrawals (contract 6.3) recorded since the last intake: their documents leave membership; the fetches whose
        # exclusion rows name them are restated (rule ``null``), the relation subjects that named them recomputed
        withdrawn = set(store.withdrawn())
        seen = set(idx.get("withdrawn_seen", []))
        newly = withdrawn - seen
        if newly:
            touched.update(f for (f,) in idx.db.execute(
                f"SELECT fetch_id FROM superseded WHERE dvid IN ({','.join('?' * len(newly))}) OR newer IN ({','.join('?' * len(newly))})",
                (*sorted(newly), *sorted(newly))))
        intake = Intake(store, spec, intake_id=f"press-{state_id}", staging=staging, part_lookup=idx.has_part)
        members = dict(idx.db.execute("SELECT work, fetch_id FROM member").fetchall())
        members_before = dict(members)
        fetch_meta = lambda f: idx.db.execute("SELECT work, dvid, fetched_at FROM fetch WHERE fetch_id=?", (f,)).fetchone()  # noqa: E731
        left: dict[str, int] = {}
        new_superseded: dict[str, tuple[str, str]] = {}
        pending: dict[str, Any] = {}               # dvid -> PressDocument of a work with several new fetches (decided at the end);
        #                                            the only documents held in memory past their own step
        n = deferred = 0
        t0 = time.perf_counter()

        def refuse(fid: str, reason: str, detail: str | None = None) -> None:
            idx.db.execute("INSERT OR REPLACE INTO refused(fetch_id, reason, detail) VALUES (?,?,?)", (fid, reason, detail))
            left[reason] = left.get(reason, 0) + 1
            touched.add(fid)

        def take(doc, defer: bool) -> None:
            """press_build's rule for one document, in arrival order; parts are written now or, for a contested work, at the end."""
            idx.db.execute("INSERT OR REPLACE INTO fetch(fetch_id, work, dvid, fetched_at, published, outlet, cluster, run) VALUES (?,?,?,?,?,?,?,?)",
                           (doc.fetch_id, doc.work_id, doc.document_id, doc.fetched_at, doc.published, doc.outlet_id, doc.cluster,
                            idx.db.execute("SELECT run_of FROM fstate WHERE fetch_id=?", (doc.fetch_id,)).fetchone()[0]))
            current = members.get(doc.work_id)
            cur = fetch_meta(current) if current else None
            if cur and cur[2] >= doc.fetched_at:
                new_superseded[doc.fetch_id] = (doc.document_id, cur[1])
                touched.add(doc.fetch_id)
            else:
                if cur:
                    new_superseded[current] = (cur[1], doc.document_id)
                    touched.add(current)
                    pending.pop(cur[1], None)
                    if cur[1] in intake.cluster_of:
                        intake.forget(cur[1])
                if doc.document_id in intake.cluster_of:
                    intake.forget(doc.document_id)
                if defer:
                    pending[doc.document_id] = doc
                else:
                    intake.add_document(doc.document_id, doc.tables)
                members[doc.work_id] = doc.fetch_id
                touched.add(doc.fetch_id)
            idx.reuse_add(doc.document_id, outlet_id=doc.outlet_id, body_text=doc.body_text, published=doc.published or None,
                          fetched_at=doc.fetched_at)

        for i, (pid, _pos, fid, row, record, entry) in enumerate(located):
            work = works[i]
            got = _read_candidate(ctx, row, record, entry)
            if "refused" in got:
                refuse(fid, got["refused"])
                continue
            if got["skipped_units"]:
                left["units_left_out_module_caption_of_another_kind"] = left.get("units_left_out_module_caption_of_another_kind", 0) + got["skipped_units"]
            try:
                doc = P.document_input(got["found"], ctx.reg.resolve(got["found"]["candidate"]["outlet_id"]))
            except ContractViolation as error:
                refuse(fid, VIOLATION, str(error)[:500])
                continue
            if work is not None and doc.work_id != work:
                raise WorkIndexError(f"{fid}: the ledger row names work {work}, the document is {doc.work_id}")
            if doc.document_id in withdrawn:                    # an intake refuses a withdrawn document (section 6.3)
                refuse(fid, WITHDRAWN)
                continue
            if writing:                                         # a linguistic layer never holds the document itself back
                try:
                    not_there = LI.add_to_document(doc.document_id, doc.tables, writing, spec)
                    if not_there:
                        layer_failed[doc.document_id] = "; ".join(f"{n}: {w}" for n, w in not_there.items())[:300]
                except Exception as error:
                    layer_failed[doc.document_id] = f"{type(error).__name__}: {error}"[:300]
            # a work met once in this intake is decided now (against the member, from metadata, before any part is written); a
            # work met several times -- or one whose work could not be known before reading -- waits for the end of the intake
            defer = work is None or len(hint[work]) > 1
            deferred += defer
            take(doc, defer=defer)
            n += 1
            if progress and n % 500 == 0:
                progress({"documents": n, "seconds": round(time.perf_counter() - t0, 1)})
        for dvid, doc in pending.items():          # the contested works' final versions
            intake.add_document(dvid, doc.tables)
        t["documents"] = round(time.perf_counter() - t0, 3)

        # --- 4. members: superseded and held ------------------------------------------------------------------------------
        for f, (dvid, newer) in new_superseded.items():
            idx.db.execute("INSERT OR REPLACE INTO superseded(fetch_id, dvid, newer) VALUES (?,?,?)", (f, dvid, newer))
        held_members = [w for w, f in members.items() if idx.db.execute("SELECT held FROM fstate WHERE fetch_id=?", (f,)).fetchone()[0] == 1]
        for w in held_members:
            touched.add(members[w])
            del members[w]
        for w, f in (list(members.items()) if newly else []):   # a newly withdrawn member leaves; its exclusion row says why
            if fetch_meta(f)[1] in newly:
                refuse(f, WITHDRAWN)
                del members[w]
        idx.db.execute("DELETE FROM member")
        idx.db.executemany("INSERT INTO member(work, fetch_id) VALUES (?, ?)", sorted(members.items()))
        member_fetches = set(members.values())
        gone_sup = [f for (f,) in idx.db.execute("SELECT fetch_id FROM superseded") if f in member_fetches]
        idx.db.executemany("DELETE FROM superseded WHERE fetch_id=?", [(f,) for f in gone_sup])
        touched.update(gone_sup)
        touched.update(set(members_before.values()) ^ member_fetches)
        info = {f: (d, fa, pub, o, c) for f, d, fa, pub, o, c in idx.db.execute(
            "SELECT fetch_id, dvid, fetched_at, published, outlet, cluster FROM fetch WHERE fetch_id IN (SELECT fetch_id FROM member)")}
        dvids = {info[f][0]: info[f] for f in member_fetches}
        before_dvids = {d for (d,) in idx.db.execute("SELECT key FROM bind WHERE tbl='documents' AND layer=?",
                                                     (spec.table("documents").base,))}
        added, removed = set(dvids) - before_dvids, before_dvids - set(dvids)
        order = sorted(dvids, key=lambda d: (dvids[d][2] or "9999", dvids[d][1], d))
        cluster_of = {d: dvids[d][4] for d in dvids}

        # --- 5. binding: carried, new documents, relations --------------------------------------------------------------------
        prev = idx.head_binding()
        document_tables = (*PER_DOCUMENT_TABLES, *sorted({table for table, _l in layer_keys} - set(PER_DOCUMENT_TABLES)))
        # a document taken in again keeps a head's layer part only if the parts it read (the tokens; for a column of documents also the
        # units) and, for a stand-off layer, the base part it anchors on are the same ones
        watched = {key: {*layer.inputs, *([(key[0], spec.table(key[0]).base)] if key in layer.standoff else [])}
                   for layer in LL.ordered(carried_layers) for key in layer.keys}
        retaken = {key: {d for d in intake.cluster_of
                         if any((prev.get((*read, d)) or (None,))[0] != intake.binding.get((*read, d)) for read in reads)}
                   for key, reads in watched.items()}
        binding: dict[tuple[str, str, str], tuple[str, str] | str] = {
            k: v for k, v in prev.items()
            if k[0] in document_tables and k[2] in dvids and not (k[:2] in layer_keys and k[2] in retaken.get(k[:2], ()))}
        binding.update({k: v for k, v in intake.binding.items() if k[2] in dvids and k[0] in document_tables})
        lacking = [d for d in dvids if ("documents", spec.table("documents").base, d) not in binding]
        if lacking:
            raise WorkIndexError(f"{len(lacking)} member(s) without parts, e.g. {lacking[0]}: the index and the store disagree")
        t0 = time.perf_counter()
        subjects = (added | removed | idx.reuse_partners(added | removed)) & set(dvids)
        rel = P.relation_rows(idx.reuse_relations(subjects, set(dvids)), set(dvids))
        binding.update({k: v for k, v in prev.items() if k[0] == "relations" and k[2] in dvids and k[2] not in subjects})
        for subject, rrows in rel.items():
            intake.add_table("relations", subject, {"reuse": rrows}, cluster=cluster_of[subject])
        binding.update({k: v for k, v in intake.binding.items() if k[0] == "relations" and k[2] in subjects})
        t["relations"] = round(time.perf_counter() - t0, 3)

        # --- 6. corpus-state groups: only what changed ------------------------------------------------------------------------
        t0 = time.perf_counter()
        groups = {tb: set(v) for tb, v in idx.head_groups().items()}
        restated = {tb: set() for tb in CORPUS_TABLES}
        groups.setdefault("decisions", set())
        for run in sorted(runs_new_rows):                                              # decisions (not the rows of a not yet preserved basis)
            decided = P.decision_groups(idx.run_rows(ledger, run, skip_lines=deferred_lines)).get(run)
            if decided:
                intake.add_group("decisions", run, {"decision": decided})
                restated["decisions"].add(run)
                groups["decisions"].add(run)
            else:
                groups["decisions"].discard(run)
        ex_runs = {r for (r,) in (idx.db.execute("SELECT run_of FROM fstate WHERE fetch_id=?", (f,)).fetchone() for f in touched)}
        ex_runs |= set(old_runs.values())
        refused_detail = dict(idx.db.execute("SELECT fetch_id, detail FROM refused WHERE detail IS NOT NULL").fetchall())
        groups.setdefault("exclusions", set())
        for run in sorted(ex_runs):                                                    # exclusions
            ex = _exclusion_rows(idx, run, member_fetches, refused_detail, withdrawn, pending_local)
            if ex:
                intake.add_group("exclusions", run, {"exclusion": ex})
                restated["exclusions"].add(run)
                groups["exclusions"].add(run)
            else:
                groups["exclusions"].discard(run)
        outlets = {dvids[d][3] for d in dvids}                                         # outlets
        registry_changed = idx.get("registry_sha256") not in (None, ctx.registry_sha)
        for outlet in sorted(outlets - (set() if registry_changed else groups.get("outlets", set()))):
            row = analysis_export.outlet_row(ctx.reg.resolve(outlet))
            intake.add_group("outlets", outlet, {"outlet": [{k: v for k, v in row.items() if k != "outlet_id"}]})
            restated["outlets"].add(outlet)
        groups["outlets"] = outlets
        for tb in CORPUS_TABLES:
            layer = spec.table(tb).base
            for key in groups.get(tb, ()):
                k = (tb, layer, key)
                if key in restated[tb]:
                    binding[k] = intake.binding[k]
                elif k in prev:
                    binding[k] = prev[k]
                else:
                    raise WorkIndexError(f"{tb}/{key}: a group without a part")
            for other in spec.table(tb).layers:
                if other != layer:
                    raise WorkIndexError(f"{tb}: stand-off layers of corpus_scoped tables are not handled incrementally")
        t["corpus_tables"] = round(time.perf_counter() - t0, 3)

        # --- 7. close, catalogue, freeze ------------------------------------------------------------------------------------
        t0 = time.perf_counter()
        ledger_info = {"ledger_file": ledger.name, "ledger_lines": cursor["lines"], "ledger_bytes": cursor["offset"],
                       "ledger_prefix_sha256": None}
        receipt = intake.close(provenance={"ledger": ledger.name, "ledger_lines": cursor["lines"], "previous": previous,
                                           "work_index_intake": intake_no})
        synced = idx.sync_catalogue(store)
        t["close"] = round(time.perf_counter() - t0, 3)
        t0 = time.perf_counter()
        # each bound part's location: carried with its part from the head (the segment still available), else the newest
        # available location from the catalogue cache -- the freeze's locate, without reading a catalogue
        avail: dict[str, bool] = {}

        def available(seg: str) -> bool:                   # once per segment (not per part: a stat each)
            if seg not in avail:
                avail[seg] = store.available(seg)
            return avail[seg]

        fresh = idx.parts_in(synced_before + synced)       # parts with a location newer than the head knew
        located_binding: dict[tuple[str, str, str], tuple[str, str, int, int]] = {}
        for k, v in binding.items():
            if isinstance(v, tuple) and v[0] not in fresh and available(v[1]):
                located_binding[k] = tuple(v)
                continue
            pid = v[0] if isinstance(v, tuple) else v
            where = next(((s, a, n) for s, a, n in idx.locations(pid) if available(s)), None)
            if where is None:
                raise WorkIndexError(f"part {pid}: no available location")
            located_binding[k] = (pid, *where)
        starts = {v[0]: (v[1], v[2], v[3]) for v in located_binding.values()}
        idx.advance(cursor, blocks)
        ledger_info["ledger_prefix_sha256"] = idx.prefix_sha256(cursor)
        left.update(_state_counts(idx, pending_local))
        if pending_local:
            left[PENDING_LOCAL] = len(pending_local)
        superseded_total = idx.db.execute("SELECT count(*) FROM superseded").fetchone()[0]
        plain = {k: v[0] for k, v in located_binding.items()}
        group_lists = {tb: sorted(v) for tb, v in groups.items() if v}
        # incremental validation: entries are carried only from a head whose validation record is proven -- it names the head
        # state and its manifest, and the stored binding (with each part's catalogue values) has the digest it recorded
        record = idx.get("head_validation")
        carried, refused_carry = proven_carry(record, head, prev, reference_freeze=reference_freeze)
        if hard_exit == "before_freeze":        # a real abort (test): parts written, nothing frozen
            os._exit(75)
        if adopt:
            frozen = _adopt(store, adopt, order, cluster_of, plain, group_lists)
            frozen["freeze_validation"] = {"mode": "adopted"}
        else:
            frozen = R.freeze(store, spec, state_id=state_id, kind="working_state", documents=order, cluster_of=cluster_of, binding=plain,
                              groups=group_lists, previous=previous,
                              provenance={"source": "coprepan native layer objects", **ledger_info, "intake": receipt["intake"],
                                          "left_out": left, "superseded": superseded_total, "builder": "press_incremental",
                                          "work_index": {"intake_no": intake_no, "cursor_from": check["offset"]}},
                              readings={"holds": "config of the repository at the build commit (source_monitor.holds)",
                                        "holds_sha256": ctx.holds_sha, "outlet_registry_sha256": ctx.registry_sha},
                              catalogue=idx.catalogue, locate=lambda pid: starts[pid], carried=carried,
                              carried_pins={k: record.get(k) for k in ("validator", "spec_sha256", "types_sha256")} if carried else None,
                              catalogue_entries=idx.catalogue_entries, parts_count=idx.parts_count)
        validation = dict(frozen["freeze_validation"])
        if refused_carry:
            validation["carry_refused"] = refused_carry
        t["freeze"] = round(time.perf_counter() - t0, 3)
        if crash_after_freeze:
            raise RuntimeError("injected crash after the freeze, before the index commits (test)")
        if hard_exit == "after_freeze":         # a real abort (test): no clean-up runs, the lock and the open transaction stay
            os._exit(75)
        t0 = time.perf_counter()
        # each entry's catalogue values for the next carry: a carried entry keeps the proven ones, every other entry (all of
        # them after a full validation or an adoption) is looked up in the catalogue cache
        trusted = validation["mode"] == "incremental"
        need: dict[str, set[str]] = {}
        for k, v in located_binding.items():
            p = prev.get(k)
            if trusted and p is not None and p[0] == v[0] and p[1] == v[1]:
                located_binding[k] = (*v[:4], p[4], p[5])
            else:
                need.setdefault(v[1], set()).add(v[0])
        values = {}
        for seg, pids in need.items():
            for e in idx.catalogue_entries(seg, pids):
                values[(seg, e["part_id"])] = (str(e["binds"]["layer_version"]), e["binds"]["status"])
        for k, v in located_binding.items():
            if (v[1], v[0]) in values:
                located_binding[k] = (*v[:4], *values[(v[1], v[0])])
        head_change = idx.set_head(located_binding, group_lists, old=prev)
        idx.put("head", {"state": state_id, "manifest_sha256": frozen["manifest_sha256"]})
        if adopt:
            idx.db.execute("DELETE FROM meta WHERE key='head_validation'")        # the next freeze validates in full
        else:
            idx.put("head_validation", {"state": state_id, "manifest_sha256": frozen["manifest_sha256"], "validator": R.FREEZE_VALIDATOR,
                                        "spec_sha256": spec.sha256(), "types_sha256": frozen["types_sha256"],
                                        "binding_sha256": WorkIndex.binding_digest(located_binding), "mode": validation["mode"]})
        t["values_and_record"] = round(time.perf_counter() - t0, 3)
        t0 = time.perf_counter()
        idx.put("holds_sha256", ctx.holds_sha)
        idx.put("registry_sha256", ctx.registry_sha)
        idx.put("scope_versions", ctx.versions)
        idx.put("lemma_rule", analysis_export.EMPTY_LEMMA_RULE)
        idx.put("deferred_local", pending_local)
        idx.put("withdrawn_seen", sorted(withdrawn))
        result = {"state": state_id, "previous": previous, "documents": len(order), "new_rows": len(rows_read), "new_documents_read": n,
                  "added": len(added), "removed": len(removed), "superseded_in_intake": len(new_superseded),
                  "works_redecided": len(redo_works), "fetches_redecided": redone, "deferred_documents": deferred,
                  "relation_subjects_restated": len(subjects), "relation_subjects_with_rows": len(rel),
                  "groups_restated": {tb: len(v) for tb, v in restated.items()}, "holds_changed": holds_changed,
                  "legacy": legacy, "catalogues_synced": len(synced_before) + len(synced), "receipt": receipt, "cursor": {"from": check["offset"], **cursor},
                  "prefix_check": check, "manifest_sha256": frozen["manifest_sha256"], "adopted": bool(adopt),
                  "freeze_validation": validation, **head_change}
        if carried_layers or switched:
            result["linguistic"] = {"carried": list(carried_layers), "written_for_new_documents": writing,
                                    "pending_introduction": [n for n in switched if n not in carried_layers],
                                    "refused_switches": {f"{n}/{u}": why for (n, u), why in switches.off.items()},
                                    "failed": layer_failed}
        idx.journal_end(intake_no, "ADOPTED" if adopt else "COMMITTED", cursor["offset"],
                        {"state": state_id, "manifest_sha256": frozen["manifest_sha256"], "freeze_validation": validation})
        idx.commit()
        t["commit"] = round(time.perf_counter() - t0, 3)
    except BaseException:
        idx.rollback()
        idx.close()
        lock.close()
        raise
    lock.close()
    idx.close()
    if t.io:
        result["io_by_step"] = t.io
    result.update({"timings": dict(t), "seconds": round(time.perf_counter() - started, 3), "io": io,
                   "index_bytes": {"before": index_bytes_before, "after": idx.bytes_on_disk()}, "built_utc": utc_now()})
    return result


def proven_carry(record: Mapping[str, Any] | None, head: Mapping[str, Any] | None, prev: Mapping[tuple[str, str, str], tuple],
                 *, reference_freeze: bool = False) -> tuple[dict | None, str | None]:
    """The binding entries an incremental freeze may carry from the head, or ``None`` and why not. A carry needs the head's
    validation record (written with the head, in the same transaction) to name the head state and its manifest, and the stored
    head binding -- each part with its location and catalogue values -- to have the digest the record names. The record's
    validator, specification and types are compared by the freeze itself (``carried_pins``)."""
    if reference_freeze:
        return None, "reference freeze requested"
    if not head:
        return None, "no previous state"
    if record is None:
        return None, "no validation record for the head"
    if record.get("state") != head.get("state") or record.get("manifest_sha256") != head.get("manifest_sha256"):
        return None, "the validation record names another state"
    if any(len(v) < 6 or v[4] is None or v[5] is None for v in prev.values()) \
            or WorkIndex.binding_digest(prev) != record.get("binding_sha256"):
        return None, "the stored head binding is not the one the validation record names"
    return {k: (v[0], v[1], v[4], v[5], v[3]) for k, v in prev.items()}, None


def _exclusion_rows(idx: WorkIndex, run: str, member_fetches: set[str], refused_detail: Mapping[str, str],
                    withdrawn: set[str] = frozenset(), pending_local: Mapping[str, Any] = {}) -> list[dict[str, Any]]:
    """``press.exclusion_groups`` for one run, from the index: the last state when it is not annotated, a hold since processing,
    a refusal, a supersession of a fetch that is not a member. A withdrawn document named in a supersession is nulled (the
    declared rule of ``press.REFERENCES``)."""
    out = []
    for fid, state, held in idx.db.execute("SELECT fetch_id, state, held FROM fstate WHERE run_of=?", (run,)).fetchall():
        if fid in pending_local:             # CPD-0068: processed from a local unit, the raw data not preserved yet -- that is the one reason
            out.append({"fetch_id": fid, "reason": PENDING_LOCAL, "document_version_id": None, "detail": None})
            continue
        detail = refused_detail.get(fid)
        reasons = []
        if state is not None and state != DONE:
            reasons.append(state)
        elif state == DONE and held == 1:
            reasons.append("held_since_processing")
        ref = idx.db.execute("SELECT reason FROM refused WHERE fetch_id=?", (fid,)).fetchone()
        if ref:
            reasons.append(ref[0])
        for reason in reasons:
            out.append({"fetch_id": fid, "reason": reason, "document_version_id": None, "detail": {"finding": detail} if detail else None})
        sup = idx.db.execute("SELECT dvid, newer FROM superseded WHERE fetch_id=?", (fid,)).fetchone()
        if sup and fid not in member_fetches:
            out.append({"fetch_id": fid, "reason": "superseded_by_newer_version",
                        "document_version_id": None if sup[0] in withdrawn else sup[0],
                        "detail": {"newer": None if sup[1] in withdrawn else sup[1]}})
    out.sort(key=lambda r: (r["fetch_id"], r["reason"]))
    return out


def _state_counts(idx: WorkIndex, pending_local: Mapping[str, Any] = {}) -> dict[str, int]:
    out = {s: c for s, c in idx.db.execute("SELECT state, count(*) FROM fstate WHERE state IS NOT NULL AND state != ? GROUP BY state", (DONE,))}
    held = idx.db.execute("SELECT count(*) FROM fstate WHERE state=? AND held=1", (DONE,)).fetchone()[0]
    for fid in pending_local:               # a fetch that waits for its preserved basis is counted as that alone (``PENDING_LOCAL``)
        state, was_held = idx.db.execute("SELECT state, held FROM fstate WHERE fetch_id=?", (fid,)).fetchone() or (None, None)
        if state is not None and state != DONE:
            out[state] = out.get(state, 0) - 1
            if not out[state]:
                del out[state]
        elif state == DONE and was_held == 1:
            held -= 1
    if held:
        out["held_since_processing"] = held
    return out


def _adopt(store: Store, state_id: str, order, cluster_of, binding, groups) -> dict[str, Any]:
    """A state frozen by an intake whose index changes never committed: it is taken as the head only if it is exactly the state
    recomputed now (membership, order, clusters, binding, groups)."""
    docs, clusters, bound, grp = R.binding_of(store, state_id)
    if docs != list(order) or clusters != dict(cluster_of) or bound != dict(binding) or \
            {k: sorted(v) for k, v in grp.items()} != {k: sorted(v) for k, v in groups.items()}:
        raise WorkIndexError(f"{state_id} is frozen but is not the state recomputed from the same ledger range: a person decides")
    return {"manifest_sha256": _sha_file(store.release_dir(state_id) / "CSD_RELEASE.json")}


def rebuild_check(*, ledger: Path, store_root: Path, index_path: Path) -> dict[str, Any]:
    """The reconciliation (a control, not part of an intake): every block of the processed prefix hashed again, and the index's
    head binding compared with the head state's own binding files."""
    idx = WorkIndex(index_path)
    try:
        check = idx.verify_prefix(ledger, full=True)
        head = idx.get("head")
        out = {"prefix": check, "prefix_sha256": idx.prefix_sha256(), "head": head}
        if head:
            store = Store(store_root)
            docs, _c, bound, grp = R.binding_of(store, head["state"])
            mine = {k: v[0] for k, v in idx.head_binding().items()}
            out.update({"binding_equal": mine == bound, "documents": len(docs),
                        "groups_equal": {k: sorted(v) for k, v in grp.items()} == idx.head_groups()})
        return out
    finally:
        idx.close()


__all__ = ["build_increment", "proven_carry", "rebuild_check"]
