"""Regular scientific processing of new, safely stored intake (CPD-0053; ``scientific-processing/2`` of CPD-0057): which
documents are due, processing them once, and the backlog -- under a versioned scope
(``config/scientific/processing_scope.json``).

Per document, in order: extraction (``article_html/0.4.2``) → the original publication date and whether it lies in the quarter in
force at the acquisition (``publication-date/1``) → CORE (the adopted ``content-quality/5``) → scientific holds (source-hold
register) → for a document in the quarter with positive CORE and no hold: the typed stock, ``text-normalization/1`` and the NLP
annotation (write-once layer store). The metadata envelope ``editorial-metadata/3`` is stored for every extracted page
(**provisional** enrichment). Every outcome is a row of an append-only processing ledger; a document with a terminal row under the
scope version is never processed again (no double annotation); a failure is retried up to the scope's attempt limit, then
``ESCALATED`` for a person. Nothing is deleted for any outcome.

Eligible: item fetches with a 2xx answer whose fetch is ``RAW_PRESERVED``, fetched at or after the scope's ``fetched_from`` (new
intake only -- no backfill), never in a run the holdout register lists, never a document an open reservation holds, and in a run
the register protects by its start time only when the run is **admitted**: it belongs to an intake that is completed, verified,
cleanly disarmed and started under a delegated intake authorisation of this repository -- or the scope names it in
``allow_runs``. CO.RA.PAN has priority: a run stops at ``PAUSE_IO`` and does not start in a quiet window of the resource policy.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import adoption, content_quality as Q, core_pipeline, exclusive, extraction as E, jsonl, layer_store, pack
from . import publication_date as P, reservations, source_monitor
from .canonical import sha256_bytes

SCOPE_PATH = "config/scientific/processing_scope.json"
SCOPE_SCHEMA = "coprepan-scientific-processing-scope/v1"
LEDGER_SCHEMA = "coprepan-scientific-processing/v1"
TICK_SCHEMA = "coprepan-scientific-processing-tick/v1"
DONE_ANNOTATED, DONE_NOT_CORE, HELD, FAILED, ESCALATED = "DONE_ANNOTATED", "DONE_NOT_CORE", "HELD_SCIENTIFIC", "FAILED", "ESCALATED"
HELD_DATE = "HELD_PUBLICATION_DATE"          # outside the quarter of acquisition, unknown or contradictory: kept, not annotated
TERMINAL = (DONE_ANNOTATED, DONE_NOT_CORE, HELD, HELD_DATE, ESCALATED)
_REPOSITORY = Path(__file__).resolve().parents[2]


class ScopeInactive(RuntimeError):
    """A regular run under a scope that is not ACTIVE."""


@dataclass(frozen=True)
class Scope:
    version: str
    status: str
    fetched_from: str
    allow_runs: frozenset[str]
    max_documents: int
    threads: int
    max_attempts: int
    respect_pause: bool
    respect_quiet: bool
    admit_completed_intakes: bool = False


def load_scope(root: Path = _REPOSITORY) -> Scope:
    doc = json.loads((root / SCOPE_PATH).read_text(encoding="utf-8"))
    if doc.get("schema") != SCOPE_SCHEMA:
        raise ValueError(f"{SCOPE_PATH}: not a {SCOPE_SCHEMA} document")
    e, lim = doc["eligible"], doc["limits"]
    return Scope(doc["version"], doc["status"], e["fetched_from"], frozenset(e.get("allow_runs") or ()), int(lim["max_documents_per_run"]),
                 int(lim["threads"]), int(lim["max_attempts_before_escalation"]), bool(lim["respect_pause_io"]), bool(lim["respect_quiet_windows"]),
                 bool(e.get("admit_completed_intakes", False)))


def ledger_path(workspace: core_pipeline.Workspace) -> Path:
    return workspace.root / "scientific" / "processing.jsonl"


def ledger_rows(workspace: core_pipeline.Workspace, ledger: Path | None = None) -> list[dict[str, Any]]:
    path = ledger or ledger_path(workspace)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def last_state(rows: Iterable[Mapping[str, Any]], scope_version: str) -> dict[str, dict[str, Any]]:
    """Per fetch id: the last row under this scope version, and how many attempts failed."""
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        if row["scope_version"] != scope_version:
            continue
        prior = out.get(row["fetch_id"], {"failures": 0})
        out[row["fetch_id"]] = {**row, "failures": prior["failures"] + (row["state"] == FAILED)}
    return out


def intake_authorizations(root: Path = _REPOSITORY) -> dict[str, str]:
    """``{intake_id: authorization_id}`` of the delegated intake authorisations tracked in the repository."""
    out = {}
    for path in sorted((root / "config" / "intake" / "authorizations").glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("kind") == "DELEGATED_INTAKE_AUTHORIZATION":
            out[record["intake"]["intake_id"]] = record["authorization_id"]
    return out


def admitted_runs(runtime: Path, root: Path = _REPOSITORY) -> dict[str, dict[str, str]]:
    """The runs a regular scope may process although the holdout register protects them by start time: every run of an intake
    that is completed, verified, cleanly disarmed and authorised in this repository. A listed holdout run is never admitted
    (:func:`eligible`). An unreadable or unfinished intake admits nothing."""
    authorised = intake_authorizations(root)
    out: dict[str, dict[str, str]] = {}
    for path in sorted((Path(runtime) / "intake").glob("*/state.json")):
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        finished = state.get("finalized") or {}
        disarmed = state.get("disarmed")          # a record; the bare ``True`` of a start that made no request admits nothing
        if (state.get("intake_id") not in authorised or finished.get("verification") != "PASS"
                or not (isinstance(disarmed, dict) and disarmed.get("clean") is True)):
            continue
        for run_id in state.get("run_ids") or []:
            out[run_id] = {"intake_id": state["intake_id"], "authorization_id": authorised[state["intake_id"]]}
    return out


def outlet_zones(root: Path = _REPOSITORY) -> dict[str, str]:
    registry = json.loads((root / "config" / "outlet_registry.json").read_text(encoding="utf-8"))
    return {o["outlet_id"]: o.get("timezone") or "unknown" for o in registry["outlets"]}


class AcquisitionContext:
    """What the acquisition recorded about a fetch that the date verdict needs: the quarter scope of its run and the
    publication dates its feeds and news sitemaps stated for the address. Read once per processing run."""

    def __init__(self, workspace: core_pipeline.Workspace) -> None:
        self.runs = workspace.root / "runs"
        rows = self._rows(workspace.root / "discovery" / "inputs.jsonl")
        declared = {r["input_fetch_id"] for r in rows if r.get("format") in ("rss", "atom", "sitemap_urlset")}
        self.feed: dict[str, list[str]] = {}
        for row in self._rows(workspace.root / "discovery" / "events.jsonl"):
            stated = (row.get("hints") or {}).get("published")
            if stated and row.get("candidate_id") and row["input_fetch_id"] in declared:
                held = self.feed.setdefault(row["candidate_id"], [])
                if stated not in held:
                    held.append(stated)
        from . import http_acquisition  # noqa: PLC0415

        self.candidate = {fetch: row["candidate_id"] for row in http_acquisition.request_rows(workspace)
                          if row.get("candidate_id") for fetch in row.get("fetch_ids") or ()}
        self._scopes: dict[str, str | None] = {}

    @staticmethod
    def _rows(path: Path):
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def of(self, record: Mapping[str, Any]) -> dict[str, Any]:
        run = record["run_id"]
        if run not in self._scopes:
            path = self.runs / run / "run.json"
            stated = json.loads(path.read_text(encoding="utf-8")).get("configuration", {}) if path.exists() else {}
            self._scopes[run] = (stated.get("quarter_scope") or {}).get("at")
        return {"scope_at": self._scopes[run], "feed_published": self.feed.get(self.candidate.get(record["fetch_id"]), [])}


def acquisition_context(workspace: core_pipeline.Workspace) -> AcquisitionContext:
    return AcquisitionContext(workspace)


def eligible(records: Iterable[Mapping[str, Any]], preservation: Mapping[str, str], scope: Scope, holdout,
             reserved: list[dict[str, Any]] | None = None, admitted: Iterable[str] = ()) -> list[dict[str, Any]]:
    """The fetch records the scope covers: items, 2xx, RAW_PRESERVED, new intake, never a listed holdout run, never a reserved
    document, a run protected by start time only when admitted."""
    register = reservations.load() if reserved is None else reserved
    allowed = scope.allow_runs | frozenset(admitted)
    out = []
    for r in records:
        if r.get("fetch_kind") != "item" or r.get("outcome") != "FETCHED" or not 200 <= int(r["response"]["status"]) < 300:
            continue
        if preservation.get(r["fetch_id"]) != "RAW_PRESERVED" or r["fetch_started_at"] < scope.fetched_from:
            continue
        if frozenset.__contains__(holdout, r["run_id"]):
            continue
        if r["run_id"] in holdout and r["run_id"] not in allowed:
            continue
        if reservations.reserved(r, register):
            continue
        out.append(dict(r))
    return sorted(out, key=lambda r: (r["fetch_started_at"], r["fetch_id"]))


def plan(workspace: core_pipeline.Workspace, scope: Scope, *, records=None, preservation=None, holdout=None,
         ledger: Path | None = None) -> dict[str, Any]:
    """What is due: eligible documents without a terminal row under the scope version (a failure below the limit is due again)."""
    from .canary_driver import fetch_records  # noqa: PLC0415
    from .validation_holdout import holdout_runs  # noqa: PLC0415

    records = fetch_records(workspace) if records is None else records
    preservation = workspace.ledger().states() if preservation is None else preservation
    holdout = holdout_runs() if holdout is None else holdout
    done = last_state(ledger_rows(workspace, ledger), scope.version)
    admitted = admitted_runs(workspace.root) if scope.admit_completed_intakes else {}
    candidates = eligible(records, preservation, scope, holdout, admitted=admitted)
    due = [r for r in candidates if done.get(r["fetch_id"], {}).get("state") not in TERMINAL]
    states: dict[str, int] = {}
    for row in done.values():
        states[row["state"]] = states.get(row["state"], 0) + 1
    return {"scope_version": scope.version, "eligible": len(candidates), "due": due, "backlog": len(due), "states": states,
            "admitted_intakes": sorted({a["intake_id"] for a in admitted.values()}),
            "escalated": sorted(f for f, row in done.items() if row["state"] == ESCALATED)}


def intake_running(runtime: Path) -> str | None:
    """An intake of the workspace that is not disarmed yet (or whose state cannot be read), or ``None``: acquisition comes first."""
    for path in sorted((Path(runtime) / "intake").glob("*/state.json")):
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return f"intake state of {path.parent.name} cannot be read"
        if not state.get("disarmed"):
            return f"intake {path.parent.name} is not disarmed"
    return None


STALE_INTAKE_HOURS = 12      # a running intake rewrites its state far more often than this


def stale_intake(runtime: Path, *, now: float | None = None) -> str | None:
    """An intake that is not disarmed and whose state has not changed for :data:`STALE_INTAKE_HOURS`: it will not end by itself,
    and processing waits for it -- or ``None``."""
    now = time.time() if now is None else now
    for path in sorted((Path(runtime) / "intake").glob("*/state.json")):
        try:
            running = not json.loads(path.read_text(encoding="utf-8")).get("disarmed")
        except (OSError, ValueError):
            running = True
        if running and now - path.stat().st_mtime > STALE_INTAKE_HOURS * 3600:
            return path.parent.name
    return None


def blocked(workspace: core_pipeline.Workspace, scope: Scope, *, now: datetime | None = None) -> str | None:
    """Why a run may not start now (an intake under way, or CO.RA.PAN priority), or ``None``."""
    from . import resource_policy as RP  # noqa: PLC0415

    running = intake_running(workspace.root)
    if running:
        return running
    if scope.respect_pause:
        reason = RP.paused(workspace.root)
        if reason:
            return reason
    if scope.respect_quiet:
        policy = RP.load_policy(RP.default_policy_path(_REPOSITORY))
        return policy.quiet_window(now or datetime.now(timezone.utc))
    return None


def _record(workspace, ledger: Path, row: Mapping[str, Any]) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    jsonl.append_row(ledger, LEDGER_SCHEMA, dict(row))


def process_document(record: Mapping[str, Any], path: Path, entry, *, store: layer_store.LayerStore, annotator, holds,
                     section_map, country_id: str, timezone_name: str | None, acquired: Mapping[str, Any]) -> dict[str, Any]:
    """One document through the scientific path. Returns the ledger row (without schema and time)."""
    from . import enrichment, nlp_annotation as NLP  # noqa: PLC0415
    from .extraction_body import ARTICLE_4_2  # noqa: PLC0415

    stored = pack.read_fetch_record(path, entry)
    body = pack.read_body(path, entry)
    extracted = ARTICLE_4_2.run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored))
    rec = extracted.record
    row: dict[str, Any] = {"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "run_id": record["run_id"],
                           "extractor": "article_html/0.4.2", "extraction_payload_sha256": sha256_bytes(extracted.payload)}
    if rec["outcome"] != E.OUTCOME_EXTRACTED:
        return {**row, "state": DONE_NOT_CORE, "core": {"ruleset": adoption.CORE, "decision": "REJECT", "reason": rec.get("reason")}}
    try:
        html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                            E.declared_charset_of(stored["response"]["headers"]))
    except E.ContentDecodingError:
        html = None
    url = record["request"]["requested_url"]
    dated = P.decide(html=html, url=url, timezone_name=timezone_name, retrieved_at=record["fetch_started_at"],
                     scope_at=acquired.get("scope_at"), feed_published=acquired.get("feed_published") or ())
    row["publication_date"] = {k: dated.get(k) for k in ("rule", "verdict", "reason", "date", "basis", "precision", "time_zone",
                                                         "quarter_in_force", "deciding", "url_path_date")}
    row["publication_date"]["statements"] = dated["statements"]
    f = Q.features(rec, http_status=record["response"]["status"], html=html)
    core = Q.assess(f, url=url, ruleset=adoption.CORE, access=Q.access_features(html, rec) if html is not None else None)
    row["core"] = {"ruleset": adoption.CORE, "decision": core["decision"], "reasons": core["reasons"], "unsure": core.get("unsure", [])}
    metadata, metadata_fp, _ = enrichment.derive_stored(store, body_sha256=stored["body_sha256"], extraction_payload=extracted.payload,
                                                        html=html or "", url=url, outlet_id=record["outlet_id"], country_id=country_id,
                                                        section_map=section_map, version=enrichment.VERSION_3,
                                                        provenance_record={"tool": "scientific_processing"})
    row["metadata"] = {"version": enrichment.VERSION_3, "fingerprint": metadata_fp, "status": "PROVISIONAL",
                       "section_map_sha256": section_map.sha256}
    if dated["verdict"] != P.IN_QUARTER:
        return {**row, "state": HELD_DATE}
    held = source_monitor.is_held(record["outlet_id"], record["fetch_started_at"], holds)
    if held:
        return {**row, "state": HELD, "hold": held.get("hold_id") or held.get("reason")}
    if core["decision"] != Q.ACCEPT:
        return {**row, "state": DONE_NOT_CORE}
    payload, fingerprint, reused, seconds = NLP.annotate_stored(store, extraction_payload=extracted.payload, annotator=annotator,
                                                                provenance={"tool": "scientific_processing"})
    return {**row, "state": DONE_ANNOTATED, "nlp": {"fingerprint": fingerprint, "reused": reused, "seconds": round(seconds, 3),
                                                    "tokens": payload["tokens"], "parser_words_by_text_type": payload["parser_words_by_text_type"]}}


def run(workspace: core_pipeline.Workspace, scope: Scope, *, store_root: Path, regular: bool, only: Iterable[str] | None = None,
        limit: int | None = None, annotator=None, now: datetime | None = None, ledger: Path | None = None) -> dict[str, Any]:
    """Process what is due. ``regular`` runs refuse an inactive scope; a non-regular run (a canary or a dry run) must name its
    documents (``only``) and is recorded as such. Only such a named run may keep its rows in a ledger of its own (a test);
    a regular run writes the processing ledger. One processing run at a time: a second one is refused, so that no document is
    taken twice (the lock is the processing ledger's own -- it does not stop acquisition or preservation)."""
    if regular and scope.status != "ACTIVE":
        raise ScopeInactive(f"{scope.version} is {scope.status}: regular processing is not activated")
    if not regular and not only:
        raise ValueError("a run outside regular processing names its documents")
    if regular and ledger is not None:
        raise ValueError("regular processing writes the processing ledger, no other")
    reason = blocked(workspace, scope, now=now)
    if reason:
        return {"started": False, "reason": reason}
    target = Path(ledger) if ledger is not None else ledger_path(workspace)
    with exclusive.exclusive(target.parent, "scientific processing"):
        return _run_locked(workspace, scope, store_root=store_root, regular=regular, only=only, limit=limit, annotator=annotator,
                           ledger=target)


def _run_locked(workspace, scope: Scope, *, store_root: Path, regular: bool, only, limit, annotator, ledger: Path) -> dict[str, Any]:
    from . import editorial_metadata as M, nlp_annotation as NLP  # noqa: PLC0415

    planned = plan(workspace, scope, ledger=ledger)
    due = planned["due"]
    if only is not None:
        wanted = set(only)
        due = [r for r in due if r["fetch_id"] in wanted]
    due = due[: min(limit or scope.max_documents, scope.max_documents)]
    if not due:                          # nothing to do: no model is loaded for it
        return {"started": True, "scope_version": scope.version, "processed": 0, "states": {}, "not_found_in_sealed_packs": [],
                "seconds": 0.0, "backlog_before": planned["backlog"]}
    by_fetch = {r["fetch_id"]: r for r in due}
    store_root.mkdir(parents=True, exist_ok=True)
    store = layer_store.LayerStore(store_root)
    annotator = annotator or NLP.Annotator(threads=scope.threads)
    holds = source_monitor.holds(_REPOSITORY)
    section_map = M.load_section_map(adoption.SECTION_MAP_QUALIFIED)
    country ={o["outlet_id"]: o["country_id"] for o in json.loads((_REPOSITORY / "config" / "outlet_registry.json").read_text(encoding="utf-8"))["outlets"]}
    failures = {f: row["failures"] for f, row in last_state(ledger_rows(workspace, ledger), scope.version).items()}
    zones, context = outlet_zones(), acquisition_context(workspace)
    counts: dict[str, int] = {}
    started = time.perf_counter()
    from .canary_driver import pack_ids  # noqa: PLC0415

    for identifier in pack_ids(workspace):
        if not by_fetch:
            break
        sealed = workspace.packs / f"{identifier}.warc.gz"
        if not sealed.exists():
            continue                     # an open pack is still being written: its documents wait for the next run
        for entry in pack.scan(sealed, identifier):
            record = by_fetch.pop(entry.fetch_id, None)
            if record is None:
                continue
            from . import resource_policy as RP  # noqa: PLC0415
            if scope.respect_pause and RP.paused(workspace.root):
                by_fetch = {}
                break
            base = {"scope_version": scope.version, "mode": "regular" if regular else "named", "processed_at":
                    datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")}
            try:
                row = process_document(record, sealed, entry, store=store, annotator=annotator, holds=holds, section_map=section_map,
                                       country_id=country.get(record["outlet_id"], "unknown"),
                                       timezone_name=zones.get(record["outlet_id"]), acquired=context.of(record))
            except Exception as error:  # noqa: BLE001 -- every failure is recorded, never swallowed
                attempts = failures.get(record["fetch_id"], 0) + 1
                row = {"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "run_id": record["run_id"],
                       "state": ESCALATED if attempts >= scope.max_attempts else FAILED, "error": f"{type(error).__name__}: {error}"[:500],
                       "attempt": attempts}
            _record(workspace, ledger, {**base, **row})
            counts[row["state"]] = counts.get(row["state"], 0) + 1
    return {"started": True, "scope_version": scope.version, "processed": sum(counts.values()), "states": counts,
            "not_found_in_sealed_packs": sorted(by_fetch), "seconds": round(time.perf_counter() - started, 1),
            "backlog_before": planned["backlog"]}


def tick(workspace: core_pipeline.Workspace, scope: Scope, *, store_root: Path, annotator=None,
         now: datetime | None = None) -> dict[str, Any]:
    """One turn of the operating schedule: at most one bounded regular run, its outcome appended to
    ``<workspace>/scientific/ticks.jsonl``. ``attention.json`` beside it says whether a person is needed
    (``needs_a_person``): after a run that failed as a whole, with a document at the attempt limit, or with an intake that stays
    undisarmed and silent (:func:`stale_intake`). Only a completed clean run says no again."""
    directory = ledger_path(workspace).parent
    outcome: dict[str, Any] = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                               "scope_version": scope.version}
    try:
        result = run(workspace, scope, store_root=store_root, regular=True, annotator=annotator, now=now)
    except ScopeInactive:
        outcome["state"] = "INACTIVE"
    except exclusive.WorkspaceBusy:
        outcome["state"] = "BUSY"
    except Exception as error:  # noqa: BLE001 -- recorded and escalated, never swallowed
        outcome.update({"state": "FAILED", "error": f"{type(error).__name__}: {error}"[:500]})
    else:
        if not result["started"]:
            outcome.update({"state": "BLOCKED", "reason": result["reason"]})
        else:
            outcome.update({"state": "RAN", "processed": result["processed"], "states": result["states"],
                            "backlog_before": result["backlog_before"], "seconds": result["seconds"]})
    escalated = sorted(f for f, row in last_state(ledger_rows(workspace), scope.version).items() if row["state"] == ESCALATED)
    outcome["escalated"] = len(escalated)
    stale = stale_intake(workspace.root) if outcome["state"] == "BLOCKED" else None
    if stale:
        outcome["stale_intake"] = stale
    outcome["needs_a_person"] = outcome["state"] == "FAILED" or bool(escalated) or bool(stale)
    directory.mkdir(parents=True, exist_ok=True)
    jsonl.append_row(directory / "ticks.jsonl", TICK_SCHEMA, outcome)
    if outcome["needs_a_person"] or outcome["state"] == "RAN":          # rewritten, never removed
        (directory / "attention.json").write_text(json.dumps({**outcome, "escalated_fetch_ids": escalated}, indent=1) + "\n",
                                                  encoding="utf-8")
    return outcome


def exportable(rows: Iterable[Mapping[str, Any]], scope_version: str, held) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """The ledger rows an analysis export may take -- the last row of a fetch under the scope version is ``DONE_ANNOTATED`` and no
    scientific hold covers the document **now** -- and why the others are left out."""
    chosen, left = [], {}
    for fetch_id, row in sorted(last_state(rows, scope_version).items()):
        if row["state"] != DONE_ANNOTATED:
            left[row["state"]] = left.get(row["state"], 0) + 1
        elif held(row):
            left["held_since_processing"] = left.get("held_since_processing", 0) + 1
        else:
            chosen.append(dict(row))
    return chosen, left


def export(workspace: core_pipeline.Workspace, scope: Scope, *, store_root: Path, out_dir: Path, ledger: Path | None = None) -> dict[str, Any]:
    """The typed, normalised ``crosscorpus-analysis/v1`` bundle of what the processing ledger holds as annotated. Extraction is
    run again and must give the payload the row names; the annotation is read from the layer store, never made here. The bundle is
    marked a fixture: the joint release contract is not adopted, so nothing here is a release."""
    from . import analysis_contract as AC, analysis_export, identity, nlp_annotation as NLP, registry  # noqa: PLC0415
    from . import quarter as QS  # noqa: PLC0415
    from .canary_driver import fetch_records, pack_ids  # noqa: PLC0415
    from .extraction_body import ARTICLE_4_2  # noqa: PLC0415

    holds = source_monitor.holds(_REPOSITORY)
    started_at = {r["fetch_id"]: r for r in fetch_records(workspace)}
    chosen, left = exportable(ledger_rows(workspace, ledger), scope.version,
                              lambda row: source_monitor.is_held(row["outlet_id"], started_at[row["fetch_id"]]["fetch_started_at"], holds))
    wanted = {row["fetch_id"]: row for row in chosen}
    store = layer_store.LayerStore(store_root)
    reg = registry.load_registry(_REPOSITORY / "config" / "outlet_registry.json")
    documents: dict[str, dict[str, Any]] = {}
    morph: set[str] = set()
    for identifier in pack_ids(workspace):
        sealed = workspace.packs / f"{identifier}.warc.gz"
        if not wanted or not sealed.exists():
            continue
        for entry in pack.scan(sealed, identifier):
            row = wanted.pop(entry.fetch_id, None)
            if row is None:
                continue
            record = started_at[entry.fetch_id]
            stored = pack.read_fetch_record(sealed, entry)
            extracted = ARTICLE_4_2.run(pack.read_body(sealed, entry), body_sha256=stored["body_sha256"],
                                        **core_pipeline._extraction_arguments(stored))
            if sha256_bytes(extracted.payload) != row["extraction_payload_sha256"]:
                raise analysis_export.ExportRefused(f"{entry.fetch_id}: the extraction is not the one the ledger row names")
            url = record["request"]["requested_url"]
            key = identity.canonical_url_key(reg.url_rules(record["outlet_id"]), requested_url=url,
                                             final_url=record["response"].get("final_url")).key
            document = identity.document_id(record["outlet_id"], key)
            version = identity.document_version_id(document, extracted.record["extracted_text_sha256"])
            if analysis_export.typed_refusal(version, extracted.record):
                # the contract gives a caption the unit kind `caption` only; a caption typed from a block of another kind has no
                # decided kind (analysis_export._typed_units). Annotated and kept in the ledger, left out of the bundle and counted.
                left["not_in_bundle_caption_unit_kind"] = left.get("not_in_bundle_caption_unit_kind", 0) + 1
                continue
            annotation = json.loads(store.read(NLP.STAGE, row["nlp"]["fingerprint"]).decode("utf-8"))
            sentences, texts = NLP.export_annotation(annotation)
            morph.update(m for unit in annotation["units"] for sentence in unit["sentences"] for token in sentence for m in token["morph"])
            candidate = {"outlet_id": record["outlet_id"], "document_id": document, "record": extracted.record,
                         "document_version_id": version,
                         "annotation": sentences, "unit_texts": texts, "normalized": True, "fetched_at": record["fetch_started_at"]}
            stated = row["publication_date"]
            candidate["publication_date"] = {"date": stated["date"], "basis": stated["basis"],
                                             "cohort": QS.quarter_of(date.fromisoformat(stated["date"])).label}
            if document not in documents or documents[document]["fetched_at"] < candidate["fetched_at"]:
                documents[document] = candidate           # one version per document: the newest fetch
    if wanted:
        raise analysis_export.ExportRefused(f"{len(wanted)} annotated document(s) are in no sealed pack")
    if not documents:
        return {"state": "NOTHING_TO_EXPORT", "left_out": left}
    contract = {"annotator_id": NLP.ANNOTATOR_VERSION,
                "pins": {"spacy": NLP.SPACY_VERSION, "model": NLP.PARSER_MODEL, "model_version": NLP.PARSER_MODEL_VERSION},
                "chain_version": f"{NLP.VERSION}:{NLP.instrument_sha256()[:16]}",
                "sentence_boundary_policy": NLP.SENTENCE_BOUNDARY_POLICY, "morph_features": sorted(morph), "masked_event_types": []}
    not_pinned = {"state": AC.NOT_AVAILABLE, "id": None, "sha256": None}
    newest = max(d["fetched_at"] for d in documents.values())
    release = {"release_id": "coprepan-0000.9", "release_kind": "fixture", "fixture": True,
               "created_at": newest if "." in newest else newest.replace("Z", ".000000Z"), "annotator_contract": contract,
               "selection_policy": dict(not_pinned), "coverage_reference": dict(not_pinned)}
    outlets = [reg.resolve(o) for o in sorted({d["outlet_id"] for d in documents.values()})]
    bundle = analysis_export.export_bundle(release=release, outlets=outlets, typed=True,
                                           documents=[{k: v for k, v in d.items() if k != "fetched_at"} for d in documents.values()])
    problems = AC.validate(bundle)
    if problems:
        raise analysis_export.ExportRefused(f"the bundle does not validate: {problems[:5]}")
    AC.write_bundle(bundle, Path(out_dir))
    rows_ = bundle["tables"]["documents"]
    return {"state": "VALID", "documents": len(rows_), "tokens_counted": sum(d["tokens_counted"] for d in rows_),
            "default_equals_body": all(d["tokens_counted"] == d["text_type_tokens"]["body"] for d in rows_),
            "manifest_sha256": bundle["release"]["manifest_sha256"], "left_out": left}


__all__ = ["Scope", "ScopeInactive", "load_scope", "plan", "run", "eligible", "last_state", "blocked", "process_document",
           "admitted_runs", "intake_authorizations", "outlet_zones", "acquisition_context", "AcquisitionContext", "HELD_DATE",
           "intake_running", "tick", "exportable", "export", "ledger_path", "ledger_rows", "DONE_ANNOTATED", "DONE_NOT_CORE", "HELD", "FAILED", "ESCALATED",
           "TERMINAL"]
