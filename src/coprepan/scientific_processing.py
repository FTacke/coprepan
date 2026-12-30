"""Regular scientific processing of new, safely stored intake (CPD-0053; ``scientific-processing/2`` of CPD-0057): which
documents are due, processing them once, and the backlog -- under a versioned scope
(``config/scientific/processing_scope.json``).

Per document, in order: extraction (the extractor ``coprepan.adoption`` names for the outlet) → the original publication date and whether it lies in the quarter in
force at the acquisition (``publication-date/1``) → CORE (the adopted rule set) → scientific holds (source-hold
register) → for a document in the quarter with positive CORE and no hold: the typed stock, ``text-normalization/1`` and the NLP
annotation (write-once layer store). The metadata envelope ``editorial-metadata/3`` is stored for every extracted page
(**provisional** enrichment). Every outcome is a row of an append-only processing ledger; a document with a terminal row under the
scope version is never processed again (no double annotation); a failure is retried up to the scope's attempt limit, then
``ESCALATED`` for a person. Nothing is deleted for any outcome. A newer adopted version applies to new documents; processed ones
are processed once more only when named to :func:`reprocess` (targeted reprocessing), and every row records its own versions.

Eligible: item fetches with a 2xx answer whose fetch is ``RAW_PRESERVED``, fetched at or after the scope's ``fetched_from`` (new
intake only -- no backfill), never in a run the holdout register lists, never a document an open reservation holds, and in a run
the register protects by its start time only when the run is **admitted**: it belongs to an intake that is completed, verified,
cleanly disarmed and started under a delegated intake authorisation of this repository -- or the scope names it in
``allow_runs``. CO.RA.PAN has priority: a run stops at ``PAUSE_IO`` and does not start in a quiet window of the resource policy.

**Local basis (CPD-0068).** While the preservation share is away, a closed run whose items are verified locally (sealed workspace
pack and a second, re-hashed copy in the spool on another volume) is published as a *local unit* and -- when the resource policy's
``local_first.process_local_units`` allows -- processed on the basis ``LOCAL_VERIFIED``: ``delivery.raw_basis`` of every row says so.
That is processing, never preservation. The current basis of a document is computed (:func:`current_raw_basis`): ``RAW_PRESERVED``
once the regular unit of its run is admitted, and nothing is reprocessed then (the terminal row by fetch id stands). Every consumer
that makes an export, a release, a dataset or a deletion approval takes ``RAW_PRESERVED`` documents only and counts the others as
``PRESERVATION_PENDING_LOCAL`` (:func:`exportable`).
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping

from . import adoption, content_quality as Q, core_pipeline, exclusive, extraction as E, jsonl, layer_store, own_material as OM, pack
from . import pipeline_versions as V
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
    admit_units: bool = False                       # scientific-processing/3: closed acquisition runs of exchange/v1 (CPD-0060)
    carries: frozenset[str] = frozenset()           # earlier scope versions whose terminal rows stand (no reprocessing)


def load_scope(root: Path = _REPOSITORY) -> Scope:
    doc = json.loads((root / SCOPE_PATH).read_text(encoding="utf-8"))
    if doc.get("schema") != SCOPE_SCHEMA:
        raise ValueError(f"{SCOPE_PATH}: not a {SCOPE_SCHEMA} document")
    e, lim = doc["eligible"], doc["limits"]
    return Scope(doc["version"], doc["status"], e["fetched_from"], frozenset(e.get("allow_runs") or ()), int(lim["max_documents_per_run"]),
                 int(lim["threads"]), int(lim["max_attempts_before_escalation"]), bool(lim["respect_pause_io"]), bool(lim["respect_quiet_windows"]),
                 bool(e.get("admit_completed_intakes", False)), bool(e.get("admit_units", False)),
                 frozenset(doc.get("carry_over_from") or ()))


def versions_of(scope: Scope) -> frozenset[str]:
    """The scope versions whose rows decide what is done: this one and those it carries over."""
    return frozenset({scope.version}) | scope.carries


def ledger_path(workspace: core_pipeline.Workspace) -> Path:
    return workspace.root / "scientific" / "processing.jsonl"


def ledger_rows(workspace: core_pipeline.Workspace, ledger: Path | None = None) -> list[dict[str, Any]]:
    path = ledger or ledger_path(workspace)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _view_row(row: dict[str, Any]) -> dict[str, Any]:
    """A row as :class:`LedgerView` holds it: without the metadata envelope reference and the statements of the publication date, which
    no reader of a view uses (the statements were about half of the ledger's bytes on 2026-12-26). The ledger itself is untouched."""
    row.pop("metadata", None)
    stated = row.get("publication_date")
    if stated:
        stated.pop("statements", None)
    return row


class LedgerView:
    """The processing ledger parsed once and then extended by what was appended: one object serves every step of a tick.

    Each call of :meth:`rows` looks at the file again and reads what follows the last line it took, so a row appended since --
    by this process or by another -- is there, as with a fresh :func:`ledger_rows`. Nothing rests on the writer lock (a tick does
    not hold it between its steps). It rests on the ledger being append-only: a file that was replaced, has become shorter or no
    longer has the last line where it was is read again from the start; a row rewritten further up in place would not be seen.
    The rows are :func:`_view_row` rows -- whoever needs a whole row (an export, a reprocessing) takes :func:`ledger_rows`.
    ``sha256``: the digest of the bytes the last :meth:`rows` stands for, ``None`` for a missing or empty ledger."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._reset()

    def _reset(self) -> None:
        self._rows: list[dict[str, Any]] = []
        self._offset, self._last, self._file = 0, b"", None
        self._digest = hashlib.sha256()
        self.sha256: str | None = None

    def rows(self) -> list[dict[str, Any]]:
        try:
            handle = open(self.path, "rb", buffering=1 << 20)
        except FileNotFoundError:
            self._reset()
            return []
        tail = b""
        with handle:
            status = os.fstat(handle.fileno())
            identity = (status.st_dev, status.st_ino)
            if self._offset:
                handle.seek(self._offset - len(self._last))
                if identity != self._file or status.st_size < self._offset or handle.read(len(self._last)) != self._last:
                    self._reset()
            self._file = identity
            handle.seek(self._offset)
            while self._offset < status.st_size:
                line = handle.readline()
                if not line.endswith(b"\n"):
                    tail = line                       # no newline (yet): looked at now, not kept
                    break
                if line.strip():                      # a line that cannot be read raises here and again at the next call
                    self._rows.append(_view_row(json.loads(line.decode("utf-8"))))
                self._digest.update(line)
                self._offset, self._last = self._offset + len(line), line
        rows, digest = list(self._rows), self._digest
        if tail:
            if tail.strip():
                rows.append(_view_row(json.loads(tail.decode("utf-8"))))     # an incomplete row raises, as in ledger_rows
            digest = digest.copy()
            digest.update(tail)
        self.sha256 = digest.hexdigest() if self._offset or tail else None
        return rows


def last_state(rows: Iterable[Mapping[str, Any]], scope_version: str | Iterable[str]) -> dict[str, dict[str, Any]]:
    """Per fetch id: the last row under this scope version (or under any of several: a version and those it carries over), and
    how many attempts failed."""
    versions = {scope_version} if isinstance(scope_version, str) else set(scope_version)
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        if row["scope_version"] not in versions:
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
        if is_unit_intake(path.parent):
            continue                      # admitted per closed run (unit_admissions); its state file is the controller's alone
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


def is_unit_intake(directory: Path) -> bool:
    """An intake that publishes closed runs under ``exchange/v1`` (it has a ``units`` directory). Its ``state.json`` is never read
    here: the controller replaces it while it runs."""
    from . import exchange as X  # noqa: PLC0415

    return (Path(directory) / X.UNITS_DIRECTORY).is_dir()


UNITS_CHECKED = "units_checked.jsonl"        # <workspace>/scientific/: each unit file checked once (digest, pack check outcome)


def _units_checked(workspace: core_pipeline.Workspace) -> dict[str, dict[str, Any]]:
    path = ledger_path(workspace).parent / UNITS_CHECKED
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            out[row["unit_sha256"]] = row
    return out


RAW_PRESERVED, LOCAL_VERIFIED = "RAW_PRESERVED", "LOCAL_VERIFIED"       # the two raw bases of a delivery (exchange.RAW_BASES)
PENDING_LOCAL = "PRESERVATION_PENDING_LOCAL"       # what an export/release/dataset says of a document processed on a local basis, raw data not yet preserved


def local_units_allowed(root: Path = _REPOSITORY) -> bool:
    """Whether processing may take *local* units (CPD-0068): ``local_first.process_local_units`` of this repository's resource policy.
    An absent section, ``false``, or a policy that cannot be read is ``False`` (fail-closed)."""
    from . import resource_policy as RP  # noqa: PLC0415

    try:
        local = RP.load_policy(RP.default_policy_path(root)).local_first
    except (OSError, ValueError):                 # ResourcePolicyError is a ValueError
        return False
    return local is not None and bool(local.process_local_units)


def unit_admissions(workspace: core_pipeline.Workspace, root: Path = _REPOSITORY, *, check: bool = True,
                    local: bool | None = None) -> dict[str, Any]:
    """The closed acquisition runs (``exchange/v1`` units) that processing may take, and those it refuses.

    A run is admitted when its unit file is a valid unit (verification ``PASS``: every 2xx item promoted to the preservation root and
    read back there, never a spool copy), its intake is authorised in this repository under the authorisation the unit names, the
    unit is not a holdout, and every pack it names is sealed with exactly the bytes and digest the unit states. The pack check is
    made once per unit file (``units_checked.jsonl``); a refused unit stays refused and needs a person. ``check=False`` reads only
    the record of earlier checks (for ``status``).

    CPD-0068: a run without a regular unit may be admitted by its **local unit** (``units_local/``, verification ``LOCAL_VERIFIED``:
    sealed pack and a second verified copy, raw data not yet preserved) -- only when ``local`` allows it (``None``: the repository's
    resource policy, :func:`local_units_allowed`; read only when a local unit exists). The same checks apply; the admission says
    ``raw_basis``. A run that has a regular unit file -- admitted, refused or not yet checked -- never uses its local unit: the
    regular unit decides alone. ``regular_runs`` of the result: the runs admitted by a regular unit (what makes a document's basis
    ``RAW_PRESERVED``, :func:`current_raw_basis`)."""
    from . import exchange as X  # noqa: PLC0415

    authorised = intake_authorizations(root)
    checked = _units_checked(workspace)
    admitted: dict[str, dict[str, Any]] = {}
    regular_runs: set[str] = set()
    refused: list[dict[str, str]] = []
    named: set[str] = set()
    unchecked = 0
    local_allowed = local

    def take(directory: Path, path: Path, reader, basis: str, label: str) -> None:
        nonlocal unchecked
        data = path.read_bytes()
        digest = sha256_bytes(data)
        try:
            unit = reader(path)
        except X.ExchangeError as error:
            refused.append({"unit": f"{label}/{path.name}", "reason": str(error)[:300]})
            return
        named.update(p["pack_id"] for p in unit["packs"])
        problem = None
        if unit["intake_id"] != directory.name or path.stem != unit["run_id"]:
            problem = "the unit does not belong where it lies"
        elif authorised.get(unit["intake_id"]) != unit["authorization_id"]:
            problem = f"intake {unit['intake_id']} is not authorised in this repository under {unit['authorization_id']}"
        if problem is None:
            known = checked.get(digest)
            if known is None and check:
                wrong = X.pack_mismatches(unit, workspace.packs)
                known = {"unit_sha256": digest, "intake_id": unit["intake_id"], "run_id": unit["run_id"],
                         "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                         "packs": len(unit["packs"]), "outcome": "REFUSED" if wrong else "ADMITTED", "problems": wrong[:20]}
                target = ledger_path(workspace).parent / UNITS_CHECKED
                target.parent.mkdir(parents=True, exist_ok=True)
                jsonl.append_row(target, "coprepan-scientific-units-checked/v1", known)
                checked[digest] = known
            if known is None:
                unchecked += 1
                return
            if known["outcome"] != "ADMITTED":
                problem = "packs differ from the unit: " + "; ".join(known.get("problems") or [])
        if problem:
            refused.append({"unit": f"{label}/{path.name}", "reason": problem[:300]})
            return
        admitted[unit["run_id"]] = {"intake_id": unit["intake_id"], "authorization_id": unit["authorization_id"], "unit": unit,
                                    "unit_sha256": digest, "raw_basis": basis}
        if basis == RAW_PRESERVED:
            regular_runs.add(unit["run_id"])

    for directory in sorted(p for p in (workspace.root / "intake").glob("*") if p.is_dir() and is_unit_intake(p)):
        regular_files = X.unit_files(workspace.root, directory.name)
        for path in regular_files:
            take(directory, path, X.read_unit, RAW_PRESERVED, directory.name)
        have_regular = {path.stem for path in regular_files}
        for path in X.local_unit_files(workspace.root, directory.name):
            if local_allowed is None:
                local_allowed = local_units_allowed(root)
            if not local_allowed or path.stem in have_regular:
                continue                                  # not allowed: unread, no trace; a regular unit decides alone
            take(directory, path, X.read_local_unit, LOCAL_VERIFIED, f"{directory.name}/{X.LOCAL_UNITS_DIRECTORY}")
    return {"admitted": admitted, "refused": refused, "unchecked": unchecked, "named_packs": named, "regular_runs": regular_runs}


def unit_records(admitted: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Fetch records, in the shape :func:`eligible` reads, of the items of admitted units -- built from the units alone, so that
    neither the request log nor the preservation ledger of a running intake is read. Each carries where its body lies (``_pack_id``)
    and what the acquisition recorded for the date rule (``_acquired``), and in ``_delivery`` the unit's ``raw_basis``
    (``RAW_PRESERVED`` for a regular unit, ``LOCAL_VERIFIED`` for a local one: CPD-0068) -- which reaches the processing ledger row."""
    out = []
    for run_id, admission in sorted(admitted.items()):
        unit = admission["unit"]
        basis = admission.get("raw_basis", RAW_PRESERVED)
        for item in unit["items"]:
            out.append({"fetch_id": item["fetch_id"], "outlet_id": item["outlet_id"], "run_id": run_id, "fetch_kind": "item",
                        "outcome": "FETCHED", "fetch_started_at": item["fetch_started_at"], "response": {"status": item["status"]},
                        "request": {"requested_url": item["requested_url"]}, "_pack_id": item["pack_id"],
                        "_acquired": {"scope_at": (unit.get("quarter_scope") or {}).get("at"), "feed_published": list(item["feed_published"] or ())},
                        "_delivery": {"intake_id": admission["intake_id"], "run_id": run_id, "unit_sha256": admission["unit_sha256"],
                                      "raw_basis": basis}})
    return out


def row_raw_basis(row: Mapping[str, Any], regular_runs: Iterable[str]) -> str:
    """The *current* raw basis of the document a ledger row describes -- computed, never stored a second time. ``RAW_PRESERVED``
    unless the row was processed from a local unit (``delivery.raw_basis`` ``LOCAL_VERIFIED``) and no regular unit of its run is
    admitted yet: then ``LOCAL_VERIFIED`` (the raw data is verified locally, not preserved on the share). A row without a delivery
    (a legacy document, an admitted-run document) or from a regular unit is ``RAW_PRESERVED``."""
    delivery = row.get("delivery") or {}
    if delivery.get("raw_basis") == LOCAL_VERIFIED and (delivery.get("run_id") or row.get("run_id")) not in regular_runs:
        return LOCAL_VERIFIED
    return RAW_PRESERVED


def current_raw_basis(workspace: core_pipeline.Workspace, rows: Iterable[Mapping[str, Any]] | None = None, *, root: Path = _REPOSITORY,
                      regular_runs: Iterable[str] | None = None) -> dict[str, str]:
    """``{fetch_id: RAW_PRESERVED | LOCAL_VERIFIED}`` of the documents in the processing ledger (the last row of each fetch, any scope
    version). ``LOCAL_VERIFIED`` = processed from a local unit whose run has no admitted regular unit yet; it becomes
    ``RAW_PRESERVED`` by itself when the regular unit is admitted (nothing is rewritten). The regular units are read (their record
    of checks, no pack) only when the ledger holds a local-basis row; pass ``regular_runs`` when the caller has read them already."""
    rows = ledger_rows(workspace) if rows is None else rows
    last: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        last[row["fetch_id"]] = row
    if regular_runs is None:
        regular_runs = (unit_admissions(workspace, root, check=False, local=False)["regular_runs"]
                        if any((row.get("delivery") or {}).get("raw_basis") == LOCAL_VERIFIED for row in last.values()) else ())
    regular = set(regular_runs)
    return {fetch_id: row_raw_basis(row, regular) for fetch_id, row in last.items()}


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
    def _rows(path: Path) -> Iterator[dict[str, Any]]:
        """One row at a time: the discovery events are the largest table (2.9 GB on 2026-12-25), and held whole they took 29.7 GB."""
        if not path.exists():
            return
        with path.open(encoding="utf-8") as lines:
            for line in lines:
                if line.strip():
                    yield json.loads(line)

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
        basis = preservation.get(r["fetch_id"])
        # CPD-0068: the one exception to RAW_PRESERVED -- a record built from an admitted *local* unit, whose basis is the unit's own
        # LOCAL_VERIFIED (both must say so: the map handed in and the record's delivery). Every other criterion below is unchanged.
        local_unit = basis == LOCAL_VERIFIED and (r.get("_delivery") or {}).get("raw_basis") == LOCAL_VERIFIED
        if not (basis == RAW_PRESERVED or local_unit) or r["fetch_started_at"] < scope.fetched_from:
            continue
        if frozenset.__contains__(holdout, r["run_id"]):
            continue
        if r["run_id"] in holdout and r["run_id"] not in allowed:
            continue
        if reservations.reserved(r, register):
            continue
        out.append(dict(r))
    return sorted(out, key=lambda r: (r["fetch_started_at"], r["fetch_id"]))


LEGACY_PACKS = "legacy_packs.json"         # <workspace>/scientific/: per sealed pack no unit names, its 2xx item records (a cache)
_LEGACY_SCHEMA = "coprepan-scientific-legacy-packs/v1"


def _slim(record: Mapping[str, Any], pack_id: str) -> dict[str, Any]:
    return {"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "run_id": record["run_id"], "fetch_kind": record["fetch_kind"],
            "outcome": record["outcome"], "fetch_started_at": record["fetch_started_at"],
            "response": {"status": record["response"]["status"], "final_url": record["response"].get("final_url")},
            "request": {"requested_url": record["request"]["requested_url"]}, "_pack_id": pack_id}


def legacy_records(workspace: core_pipeline.Workspace, named_packs: Iterable[str], *, remember: bool = True) -> list[dict[str, Any]]:
    """The item fetches with a 2xx answer in the **sealed** packs that no unit names (the intake before ``exchange/v1``), each with
    its pack. A sealed pack is immutable, so each is read once and kept in ``legacy_packs.json``; an open pack is never read -- it
    may belong to an acquisition that is writing it, and a legacy intake that is still writing blocks processing anyway
    (:func:`intake_running`). A sealed pack of a running intake that no unit names yet holds only runs the holdout register
    protects by start time and that only a unit admits (:func:`eligible`)."""
    from .canary_driver import pack_ids  # noqa: PLC0415

    path = ledger_path(workspace).parent / LEGACY_PACKS
    cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"schema": _LEGACY_SCHEMA, "packs": {}}
    named = set(named_packs)
    changed = False
    out: list[dict[str, Any]] = []
    for identifier in pack_ids(workspace):
        sealed = workspace.packs / f"{identifier}.warc.gz"
        if identifier in named or not sealed.exists():
            continue
        if identifier not in cache["packs"]:
            kept = []
            for entry in pack.scan(sealed, identifier):
                record = pack.read_fetch_record(sealed, entry)
                if record.get("fetch_kind") == "item" and record.get("outcome") == "FETCHED" and 200 <= int(record["response"]["status"]) < 300:
                    kept.append(_slim(record, identifier))
            cache["packs"][identifier] = kept
            changed = True
        out.extend(cache["packs"][identifier])
    if changed and remember:                    # ``remember=False``: a dry run, which writes nothing
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(cache, sort_keys=True) + "\n", encoding="utf-8")
        temporary.replace(path)
    return out


DECISION_SCHEMA = "coprepan-scientific-escalation-decision/v1"
DECISIONS = "escalation_decisions.jsonl"
DECISION_ACTIONS = ("RETRY", "ACKNOWLEDGE")


def escalation_decisions(workspace: core_pipeline.Workspace) -> list[dict[str, Any]]:
    """The operator's recorded decisions on ESCALATED documents (2026-12-22, OPS-3), oldest first."""
    path = ledger_path(workspace).parent / DECISIONS
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def escalation_standing(last: Mapping[str, Mapping[str, Any]], decisions: Iterable[Mapping[str, Any]]) -> dict[str, set[str]]:
    """``{"retry": fetch ids to take up again, "acknowledged": fetch ids whose escalation a person has taken note of}``;
    ``last`` is ``last_state(...)`` (fetch id -> its last ledger row).

    A decision counts only for the ESCALATED row it follows (``at`` after that row's ``processed_at``) and only while the
    document's last row is that ESCALATED row: a retry that ended in a new row is spent, a newer escalation needs a new decision."""
    standing: dict[str, set[str]] = {"retry": set(), "acknowledged": set()}
    latest: dict[str, Mapping[str, Any]] = {}
    for d in decisions:
        latest[d["fetch_id"]] = d
    for fid, d in latest.items():
        row = last.get(fid)
        if row is not None and row["state"] == ESCALATED and str(d["at"]) > str(row.get("processed_at") or ""):
            standing["retry" if d["action"] == "RETRY" else "acknowledged"].add(fid)
    return standing


def decide_escalation(workspace: core_pipeline.Workspace, scope: Scope, *, fetch_id: str, action: str, by: str, reason: str,
                      now: datetime | None = None) -> dict[str, Any]:
    """Record an operator's decision on one ESCALATED document: ``RETRY`` (after a code fix: the next regular run takes the
    document up again, under the same attempt limit) or ``ACKNOWLEDGE`` (a person has seen it; the document stays ESCALATED and no
    longer keeps ``needs_a_person`` on). Appended to ``<workspace>/scientific/escalation_decisions.jsonl``; nothing else changes
    and no ledger row is written. Refused for a document that is not ESCALATED now, or without who and why."""
    if action not in DECISION_ACTIONS:
        raise ValueError(f"action must be one of {DECISION_ACTIONS}")
    if not by.strip() or not reason.strip():
        raise ValueError("a decision names who decides and why")
    state = last_state(ledger_rows(workspace), versions_of(scope)).get(fetch_id)
    if state is None or state["state"] != ESCALATED:
        raise ValueError(f"{fetch_id}: not ESCALATED now ({state and state['state']}): nothing to decide")
    at = (now or datetime.now(timezone.utc)).isoformat(timespec="seconds").replace("+00:00", "Z")
    row = {"fetch_id": fetch_id, "action": action, "by": by.strip(), "reason": reason.strip(), "at": at,
           "escalated_at": state.get("processed_at"), "error": state.get("error"), "scope_version": scope.version}
    directory = ledger_path(workspace).parent
    directory.mkdir(parents=True, exist_ok=True)
    with exclusive.exclusive(directory, "scientific escalation decision"):
        jsonl.append_row(directory / DECISIONS, DECISION_SCHEMA, row)
    return row


def _candidates(records, preservation, scope: Scope, holdout, register, admitted, units) -> list[dict[str, Any]]:
    """The eligible legacy records, and the eligible items of the admitted units that no legacy record names, in fetch order."""
    candidates = eligible(records, preservation, scope, holdout, register, admitted=admitted)
    if units["admitted"]:
        delivered = unit_records(units["admitted"])
        legacy = {r["fetch_id"] for r in candidates}
        candidates += [r for r in eligible(delivered, {r["fetch_id"]: r["_delivery"]["raw_basis"] for r in delivered}, scope, holdout,
                                           register, admitted=units["admitted"]) if r["fetch_id"] not in legacy]
        candidates.sort(key=lambda r: (r["fetch_started_at"], r["fetch_id"]))
    return candidates


def plan(workspace: core_pipeline.Workspace, scope: Scope, *, records=None, preservation=None, holdout=None,
         ledger: Path | None = None, check_units: bool = True, view: LedgerView | None = None) -> dict[str, Any]:
    """What is due: eligible documents without a terminal row under the scope version or one it carries over (a failure below the
    limit is due again). Under a scope that admits units, the items of admitted closed runs come from their unit files alone.

    The preservation ledger is read only when a legacy document is not done yet: the units say what is preserved for theirs.
    ``view``: the caller's view of the processing ledger (then ``ledger`` is not read on its own)."""
    from .validation_holdout import holdout_runs  # noqa: PLC0415

    holdout = holdout_runs() if holdout is None else holdout
    done = last_state(ledger_rows(workspace, ledger) if view is None else view.rows(), versions_of(scope))
    retry = escalation_standing(done, escalation_decisions(workspace))["retry"]       # an ESCALATED document a person sent back
    admitted = admitted_runs(workspace.root) if scope.admit_completed_intakes else {}
    units = (unit_admissions(workspace, check=check_units) if scope.admit_units
             else {"admitted": {}, "refused": [], "unchecked": 0, "named_packs": set()})
    if records is None:
        records = legacy_records(workspace, units["named_packs"])
    register = reservations.load()
    if preservation is None:                          # only a legacy document not yet done needs the preservation ledger
        assumed = {r["fetch_id"]: "RAW_PRESERVED" for r in records}
        open_ = [r for r in eligible(records, assumed, scope, holdout, register, admitted=admitted)
                 if done.get(r["fetch_id"], {}).get("state") not in TERMINAL or r["fetch_id"] in retry]
        preservation = workspace.ledger().states() if open_ else assumed
    candidates = _candidates(records, preservation, scope, holdout, register, admitted, units)
    due = [r for r in candidates if done.get(r["fetch_id"], {}).get("state") not in TERMINAL or r["fetch_id"] in retry]
    local_admitted = sum(1 for a in units["admitted"].values() if a.get("raw_basis") == LOCAL_VERIFIED)     # runs admitted locally (CPD-0068)
    states: dict[str, int] = {}
    for row in done.values():
        states[row["state"]] = states.get(row["state"], 0) + 1
    return {"scope_version": scope.version, "eligible": len(candidates), "due": due, "backlog": len(due), "states": states,
            "admitted_intakes": sorted({a["intake_id"] for a in admitted.values()}),
            "units": {"admitted": len(units["admitted"]), "refused": units["refused"], "unchecked": units["unchecked"],
                      **({"admitted_local": local_admitted} if local_admitted else {})},
            "escalated": sorted(f for f, row in done.items() if row["state"] == ESCALATED)}


def intake_running(runtime: Path) -> str | None:
    """An intake of the workspace that is not disarmed yet (or whose state cannot be read), or ``None``: acquisition comes first.
    An intake that publishes closed runs (``exchange/v1``) never blocks: its closed runs are processed while it runs."""
    for path in sorted((Path(runtime) / "intake").glob("*/state.json")):
        if is_unit_intake(path.parent):
            continue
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
        if is_unit_intake(path.parent):
            continue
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
                     section_map, country_id: str, timezone_name: str | None, acquired: Mapping[str, Any],
                     registry_=None, preview: bool = False, target: tuple[str, str] | None = None,
                     gate: tuple[frozenset, list] | None = None) -> dict[str, Any]:
    """One document through the scientific path. Returns the ledger row (without schema and time). Since
    ``scientific-processing/3`` the row names the document (``document_id``: the outlet and the canonical key of its address,
    the identity the export uses) and the digest of its canonical BODY (``text-reuse/2``), so that the stock counts a document
    once and can show exact reuse without reading a pack again.

    The extractor is the one adopted for the outlet and the CORE rule set the adopted one (``coprepan.adoption``). ``preview``
    (a dry run): the same decisions, nothing is derived into the layer store and nothing annotated; a document that would be
    annotated is returned as ``DONE_ANNOTATED`` without an ``nlp`` entry. Such a row is never written to a ledger, and only a
    preview may take another ``target`` (extractor, rule set) than the adopted one. ``gate``: ``own_material.state`` of the
    run; the admission condition of an outlet is applied to the CORE record under every rule set, before the state is chosen."""
    from . import enrichment, identity, nlp_annotation as NLP, registry, text_reuse  # noqa: PLC0415

    if target is not None and not preview:
        raise ValueError("only a preview takes a target of its own: processing takes the adopted versions")
    name, rules_name = target or (V.adopted_extractor(record["outlet_id"]), adoption.CORE)
    extractor, rules = V.extractor(name), V.ruleset(rules_name)
    stored = pack.read_fetch_record(path, entry)
    body = pack.read_body(path, entry)
    extracted = extractor.run(body, body_sha256=stored["body_sha256"], **core_pipeline._extraction_arguments(stored))
    rec = extracted.record
    url = record["request"]["requested_url"]
    reg = registry_ or registry.load_registry(_REPOSITORY / "config" / "outlet_registry.json")
    try:
        key = identity.canonical_url_key(reg.url_rules(record["outlet_id"]), requested_url=url,
                                         final_url=(stored.get("response") or {}).get("final_url")).key
        document_id = identity.document_id(record["outlet_id"], key)
    except (registry.UnregisteredOutlet, ValueError):      # counted by the stock as a row without identity, never fatal here
        document_id = None
    row: dict[str, Any] = {"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "run_id": record["run_id"],
                           "document_id": document_id,
                           "extractor": extractor.stage_version, "extraction_payload_sha256": sha256_bytes(extracted.payload)}
    if rec["outcome"] != E.OUTCOME_EXTRACTED:
        return {**row, "state": DONE_NOT_CORE, "core": {"ruleset": rules.name, "decision": "REJECT", "reason": rec.get("reason")}}
    row["body_canonical_sha256"] = text_reuse.canonical_sha256(E.body_text(rec["blocks"]))
    try:
        html, _ = E._decode(E.decode_content(body, stored["response"].get("content_encoding") or "identity"),
                            E.declared_charset_of(stored["response"]["headers"]))
    except E.ContentDecodingError:
        html = None
    dated = P.decide(html=html, url=url, timezone_name=timezone_name, retrieved_at=record["fetch_started_at"],
                     scope_at=acquired.get("scope_at"), feed_published=acquired.get("feed_published") or ())
    row["publication_date"] = {k: dated.get(k) for k in ("rule", "verdict", "reason", "date", "basis", "precision", "time_zone",
                                                         "quarter_in_force", "deciding", "url_path_date")}
    row["publication_date"]["statements"] = dated["statements"]
    f = Q.features(rec, http_status=record["response"]["status"], html=html)
    core = rules.assess(f, url=url, access=rules.access_features(html, rec, url) if html is not None else None)
    row["core"] = {"ruleset": rules.name, "decision": core["decision"], "reasons": core["reasons"], "unsure": core.get("unsure", [])}
    conditioned, verdicts = gate if gate is not None else OM.state(reg)
    admission = OM.judge(record["outlet_id"], conditioned=conditioned, verdicts=verdicts, document_id=document_id,
                         body_sha256=row["body_canonical_sha256"], url=url, html=html)
    if admission is not None:
        row["admission"] = admission
        row["core"] = OM.apply(row["core"], admission)
    if not preview:
        metadata, metadata_fp, _ = enrichment.derive_stored(store, body_sha256=stored["body_sha256"], extraction_payload=extracted.payload,
                                                            html=html or "", url=url, outlet_id=record["outlet_id"],
                                                            country_id=country_id, section_map=section_map, version=enrichment.VERSION_3,
                                                            provenance_record={"tool": "scientific_processing"})
        row["metadata"] = {"version": enrichment.VERSION_3, "fingerprint": metadata_fp, "status": "PROVISIONAL",
                           "section_map_sha256": section_map.sha256}
    if dated["verdict"] != P.IN_QUARTER:
        return {**row, "state": HELD_DATE}
    held = source_monitor.is_held(record["outlet_id"], record["fetch_started_at"], holds)
    if held:
        return {**row, "state": HELD, "hold": held.get("hold_id") or held.get("reason")}
    if row["core"]["decision"] != Q.ACCEPT:
        return {**row, "state": DONE_NOT_CORE}
    if preview:
        return {**row, "state": DONE_ANNOTATED}
    payload, fingerprint, reused, seconds = NLP.annotate_stored(store, extraction_payload=extracted.payload, annotator=annotator,
                                                                provenance={"tool": "scientific_processing"})
    return {**row, "state": DONE_ANNOTATED, "nlp": {"fingerprint": fingerprint, "reused": reused, "seconds": round(seconds, 3),
                                                    "tokens": payload["tokens"], "parser_words_by_text_type": payload["parser_words_by_text_type"]}}


def run(workspace: core_pipeline.Workspace, scope: Scope, *, store_root: Path, regular: bool, only: Iterable[str] | None = None,
        limit: int | None = None, annotator=None, now: datetime | None = None, ledger: Path | None = None,
        view: LedgerView | None = None) -> dict[str, Any]:
    """Process what is due. ``regular`` runs refuse an inactive scope; a non-regular run (a canary or a dry run) must name its
    documents (``only``) and is recorded as such. Only such a named run may keep its rows in a ledger of its own (a test);
    a regular run writes the processing ledger. One processing run at a time: a second one is refused, so that no document is
    taken twice (the lock is the processing ledger's own -- it does not stop acquisition or preservation). ``view``: the caller's
    view of that same ledger (a tick's), so that it is parsed once."""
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
                           ledger=target, view=LedgerView(target) if view is None else view)


def _run_locked(workspace, scope: Scope, *, store_root: Path, regular: bool, only, limit, annotator, ledger: Path,
                view: LedgerView) -> dict[str, Any]:
    from . import editorial_metadata as M, nlp_annotation as NLP  # noqa: PLC0415

    planned = plan(workspace, scope, ledger=ledger, view=view)
    due = planned["due"]
    if only is not None:
        wanted = set(only)
        due = [r for r in due if r["fetch_id"] in wanted]
    due = due[: min(limit or scope.max_documents, scope.max_documents)]
    if not due:                          # nothing to do: no model is loaded for it
        return {"started": True, "scope_version": scope.version, "processed": 0, "states": {}, "not_found_in_sealed_packs": [],
                "seconds": 0.0, "backlog_before": planned["backlog"], "units": planned["units"]}
    by_fetch = {r["fetch_id"]: r for r in due}
    store_root.mkdir(parents=True, exist_ok=True)
    store = layer_store.LayerStore(store_root)
    annotator = annotator or NLP.Annotator(threads=scope.threads)
    holds = source_monitor.holds(_REPOSITORY)
    section_map = M.load_section_map(adoption.SECTION_MAP_QUALIFIED)
    country ={o["outlet_id"]: o["country_id"] for o in json.loads((_REPOSITORY / "config" / "outlet_registry.json").read_text(encoding="utf-8"))["outlets"]}
    from . import registry  # noqa: PLC0415
    reg = registry.load_registry(_REPOSITORY / "config" / "outlet_registry.json")
    gate = OM.state(reg)
    failures = {f: row["failures"] for f, row in last_state(view.rows(), versions_of(scope)).items()}
    zones = outlet_zones()
    context: AcquisitionContext | None = None     # read only for a legacy document: a unit carries what its date rule needs
    counts: dict[str, int] = {}
    started = time.perf_counter()
    from . import resource_policy as RP  # noqa: PLC0415
    from .canary_driver import pack_ids  # noqa: PLC0415

    located: dict[str, list[str]] = {}
    for record in by_fetch.values():
        located.setdefault(record.get("_pack_id") or "", []).append(record["fetch_id"])
    unlocated = located.pop("", [])
    order = [p for p in pack_ids(workspace) if p in located] + ([p for p in pack_ids(workspace) if p not in located] if unlocated else [])
    paused = False
    for identifier in order:
        if not by_fetch or paused:
            break
        sealed = workspace.packs / f"{identifier}.warc.gz"
        if not sealed.exists():
            continue                     # an open pack is still being written: its documents wait for the next run
        for entry in pack.scan(sealed, identifier):
            record = by_fetch.get(entry.fetch_id)
            if record is None or record.get("_pack_id") not in (None, identifier):
                continue
            del by_fetch[entry.fetch_id]
            if scope.respect_pause and RP.paused(workspace.root):
                paused = True
                break
            base = {"scope_version": scope.version, "mode": "regular" if regular else "named", "processed_at":
                    datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                    "fetch_started_at": record["fetch_started_at"]}
            if record.get("_delivery"):
                base["delivery"] = dict(record["_delivery"])
            try:
                if record.get("_acquired") is not None:
                    acquired = record["_acquired"]
                else:
                    context = context or acquisition_context(workspace)
                    acquired = context.of(record)
                row = process_document(record, sealed, entry, store=store, annotator=annotator, holds=holds, section_map=section_map,
                                       country_id=country.get(record["outlet_id"], "unknown"),
                                       timezone_name=zones.get(record["outlet_id"]), acquired=acquired, registry_=reg,
                                       gate=gate)
            except Exception as error:  # noqa: BLE001 -- every failure is recorded, never swallowed
                attempts = failures.get(record["fetch_id"], 0) + 1
                row = {"fetch_id": record["fetch_id"], "outlet_id": record["outlet_id"], "run_id": record["run_id"],
                       "state": ESCALATED if attempts >= scope.max_attempts else FAILED, "error": f"{type(error).__name__}: {error}"[:500],
                       "attempt": attempts}
            _record(workspace, ledger, {**base, **row})
            counts[row["state"]] = counts.get(row["state"], 0) + 1
    return {"started": True, "scope_version": scope.version, "processed": sum(counts.values()), "states": counts,
            "not_found_in_sealed_packs": [] if paused else sorted(by_fetch), "paused": paused,
            "seconds": round(time.perf_counter() - started, 1), "backlog_before": planned["backlog"], "units": planned["units"]}


# --- targeted reprocessing: named documents, processed once more under the adopted versions ------------------------------------------

REPROCESS = "reprocess"            # the ``mode`` of a ledger row this path writes


class ReprocessRefused(ValueError):
    """The request as a whole is refused; nothing was processed or written."""


def _standing(row: Mapping[str, Any]) -> dict[str, Any]:
    core = row.get("core") or {}
    return {"state": row["state"], "extractor": row.get("extractor"), "core_ruleset": core.get("ruleset"),
            "core_decision": core.get("decision"), "body_canonical_sha256": row.get("body_canonical_sha256")}


def reprocess(workspace: core_pipeline.Workspace, scope: Scope, *, fetch_ids: Iterable[str], core: str, extractors: Mapping[str, str],
              decision: str, store_root: Path, dry_run: bool = False, annotator=None, now: datetime | None = None,
              holdout=None) -> dict[str, Any]:
    """Process the **named** fetches once more, including ones with a terminal row. Nothing else is taken, now or by a later tick.

    ``core`` and ``extractors`` (``{outlet_id: extractor}``, every outlet of the list) state what the operator expects. A real run
    refuses unless that is what ``coprepan.adoption`` names, so it never writes a version that is not adopted; a ``dry_run`` may
    name any registered version and writes nothing at all (no ledger row, no layer object, no cache). ``decision``: the recorded
    change decision, kept on every row (``reprocess_decision``; AGENTS.md section 11).

    Eligibility is the regular one (:func:`eligible`), and a fetch needs a terminal row under the scope (or a carried) version: one
    without is the regular run's. A fetch whose last row already has the target extractor and rule set is skipped, so a repeated
    call writes nothing. A document that fails is reported and **leaves no row**: its earlier row stands. New rows go to the
    processing ledger under the same lock and keep the delivery and acquisition context."""
    from .validation_holdout import holdout_runs  # noqa: PLC0415

    wanted = list(dict.fromkeys(f.strip() for f in fetch_ids if f.strip()))
    if not wanted:
        raise ReprocessRefused("no fetch id named")
    try:
        V.ruleset(core)
        for name in extractors.values():
            V.extractor(name)
    except V.UnknownVersion as error:
        raise ReprocessRefused(str(error)) from None
    arguments = dict(wanted=wanted, core=core, extractors=dict(extractors), decision=decision.strip(), store_root=store_root,
                     dry_run=dry_run, annotator=annotator, holdout=holdout_runs() if holdout is None else holdout)
    if dry_run:
        return _reprocess(workspace, scope, **arguments)
    if not arguments["decision"]:
        raise ReprocessRefused("reprocessing is made only under a recorded decision (decision reference missing)")
    if scope.status != "ACTIVE":
        raise ScopeInactive(f"{scope.version} is {scope.status}: nothing is written to the processing ledger")
    reason = blocked(workspace, scope, now=now)
    if reason:
        return {"started": False, "reason": reason}
    with exclusive.exclusive(ledger_path(workspace).parent, "scientific processing"):
        return _reprocess(workspace, scope, **arguments)


def _reprocess(workspace, scope: Scope, *, wanted: list[str], core: str, extractors: dict[str, str], decision: str, store_root: Path,
               dry_run: bool, annotator, holdout) -> dict[str, Any]:
    from . import editorial_metadata as M, nlp_annotation as NLP, registry, resource_policy as RP  # noqa: PLC0415
    from .canary_driver import pack_ids  # noqa: PLC0415

    started = time.perf_counter()
    done = last_state(ledger_rows(workspace), versions_of(scope))
    admitted = admitted_runs(workspace.root) if scope.admit_completed_intakes else {}
    units = (unit_admissions(workspace, check=False) if scope.admit_units
             else {"admitted": {}, "refused": [], "unchecked": 0, "named_packs": set()})
    records = legacy_records(workspace, units["named_packs"], remember=not dry_run)
    named = set(wanted)
    preservation = workspace.ledger().states() if any(r["fetch_id"] in named for r in records) else {}
    found = {r["fetch_id"]: r for r in _candidates(records, preservation, scope, holdout, reservations.load(), admitted, units)
             if r["fetch_id"] in named}

    skipped: dict[str, str] = {}
    due: dict[str, dict[str, Any]] = {}
    gate = OM.state(registry.load_registry(_REPOSITORY / "config" / "outlet_registry.json"))
    adopted = True
    mismatches: set[str] = set()
    for fetch_id in wanted:
        record, row = found.get(fetch_id), done.get(fetch_id)
        if record is None:
            skipped[fetch_id] = "not eligible (unknown, not preserved, holdout, reserved, before fetched_from or run not admitted)"
            continue
        if row is None or row["state"] not in TERMINAL:
            skipped[fetch_id] = "no terminal row: the regular run takes it"
            continue
        outlet = record["outlet_id"]
        if outlet not in extractors:
            raise ReprocessRefused(f"no expected extractor named for outlet {outlet} (fetch {fetch_id})")
        if (V.adopted_extractor(outlet), adoption.CORE) != (extractors[outlet], core):
            adopted = False
            mismatches.add(f"{outlet}: adopted {V.adopted_extractor(outlet)} / {adoption.CORE}, expected {extractors[outlet]} / {core}")
        standing = _standing(row)
        if ((standing["extractor"], standing["core_ruleset"]) == (extractors[outlet], core)
                and not OM.outdated(row, conditioned=gate[0], verdicts=gate[1])):
            skipped[fetch_id] = "already at the target"
            continue
        due[fetch_id] = record
    if not adopted and not dry_run:
        raise ReprocessRefused("the expected target is not what coprepan.adoption names: " + "; ".join(sorted(mismatches)))

    result: dict[str, Any] = {"started": True, "mode": REPROCESS, "dry_run": dry_run, "scope_version": scope.version,
                              "decision": decision or None, "target": {"core": core, "extractors": extractors}, "adopted": adopted,
                              "listed": len(wanted), "due": len(due), "written": 0, "states": {}, "documents": [], "skipped": skipped,
                              "errors": {}, "paused": False}
    if due:
        store = annotate = None
        if not dry_run:
            Path(store_root).mkdir(parents=True, exist_ok=True)
            store = layer_store.LayerStore(store_root)
            annotate = annotator or NLP.Annotator(threads=scope.threads)
        holds = source_monitor.holds(_REPOSITORY)
        section_map = M.load_section_map(adoption.SECTION_MAP_QUALIFIED)
        reg = registry.load_registry(_REPOSITORY / "config" / "outlet_registry.json")
        country = {o["outlet_id"]: o["country_id"] for o in
                   json.loads((_REPOSITORY / "config" / "outlet_registry.json").read_text(encoding="utf-8"))["outlets"]}
        zones = outlet_zones()
        context: AcquisitionContext | None = None
        left = dict(due)
        located = {r.get("_pack_id") for r in due.values()}
        order = [p for p in pack_ids(workspace) if p in located or None in located]
        for identifier in order:
            if not left or result["paused"]:
                break
            sealed = workspace.packs / f"{identifier}.warc.gz"
            if not sealed.exists():
                continue
            for entry in pack.scan(sealed, identifier):
                record = left.get(entry.fetch_id)
                if record is None or record.get("_pack_id") not in (None, identifier):
                    continue
                if scope.respect_pause and RP.paused(workspace.root):
                    result["paused"] = True
                    break
                del left[entry.fetch_id]
                fetch_id, outlet = record["fetch_id"], record["outlet_id"]
                before = done[fetch_id]
                base = {"scope_version": scope.version, "mode": REPROCESS, "reprocess_decision": decision, "processed_at":
                        datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                        "fetch_started_at": record["fetch_started_at"]}
                if record.get("_delivery"):
                    base["delivery"] = dict(record["_delivery"])
                try:
                    if record.get("_acquired") is not None:
                        acquired = record["_acquired"]
                    else:
                        context = context or acquisition_context(workspace)
                        acquired = context.of(record)
                    row = process_document(record, sealed, entry, store=store, annotator=annotate, holds=holds, section_map=section_map,
                                           country_id=country.get(outlet, "unknown"), timezone_name=zones.get(outlet), acquired=acquired,
                                           registry_=reg, preview=dry_run, gate=gate,
                                           target=(extractors[outlet], core) if dry_run else None)
                    if not dry_run:
                        _record(workspace, ledger_path(workspace), {**base, **row})
                        result["written"] += 1
                except Exception as error:  # noqa: BLE001 -- reported to the caller; no row, the earlier one stands
                    result["errors"][fetch_id] = f"{type(error).__name__}: {error}"[:500]
                    continue
                result["states"][row["state"]] = result["states"].get(row["state"], 0) + 1
                after = _standing(row)
                was, will = before["state"] == DONE_ANNOTATED, row["state"] == DONE_ANNOTATED
                result["documents"].append({"fetch_id": fetch_id, "outlet_id": outlet, "before": _standing(before), "after": after,
                                            "annotated": ("STAYS" if was and will else "LEAVES" if was else "JOINS" if will
                                                          else "STAYS_OUT")})
        if not result["paused"]:
            for fetch_id in left:
                result["errors"][fetch_id] = "not found in a sealed pack"
    result["seconds"] = round(time.perf_counter() - started, 1)
    return result


def tick(workspace: core_pipeline.Workspace, scope: Scope, *, store_root: Path, annotator=None,
         now: datetime | None = None) -> dict[str, Any]:
    """One turn of the operating schedule: at most one bounded regular run, its outcome appended to
    ``<workspace>/scientific/ticks.jsonl``. ``attention.json`` beside it says whether a person is needed
    (``needs_a_person``): after a run that failed as a whole, with a document at the attempt limit, or with an intake that stays
    undisarmed and silent (:func:`stale_intake`). Only a completed clean run says no again.

    The processing ledger is parsed once: the run, the escalations and the stock share one :class:`LedgerView`."""
    directory = ledger_path(workspace).parent
    view = LedgerView(ledger_path(workspace))
    outcome: dict[str, Any] = {"at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                               "scope_version": scope.version}
    try:
        result = run(workspace, scope, store_root=store_root, regular=True, annotator=annotator, now=now, view=view)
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
            for key in ("units", "paused"):
                if result.get(key) is not None:
                    outcome[key] = result[key]
    last = last_state(view.rows(), versions_of(scope))
    escalated = sorted(f for f, row in last.items() if row["state"] == ESCALATED)
    standing = escalation_standing(last, escalation_decisions(workspace))
    outcome["escalated"] = len(escalated)
    # a person's recorded acknowledgement ends the standing alarm for that document (it stays ESCALATED, visibly); a document
    # sent back for a retry is not an alarm either until it is escalated again
    open_escalations = [f for f in escalated if f not in standing["acknowledged"] and f not in standing["retry"]]
    outcome["escalated_acknowledged"] = len(standing["acknowledged"])
    outcome["escalation_retry_pending"] = len(standing["retry"])
    stale = stale_intake(workspace.root) if outcome["state"] == "BLOCKED" else None
    if stale:
        outcome["stale_intake"] = stale
    refused_units = len((outcome.get("units") or {}).get("refused") or [])
    if outcome["state"] == "RAN" and scope.admit_units:          # after a run, never in a quiet window or under PAUSE_IO
        from . import scientific_stock  # noqa: PLC0415
        try:
            with exclusive.exclusive(directory, "scientific stock"):
                outcome["stock"] = scientific_stock.write(workspace, scope, view=view)
                outcome["stock_closing"] = scientific_stock.write_closing(workspace, scope, view=view)
        except exclusive.WorkspaceBusy:
            outcome["stock"] = {"written": None, "reason": "busy"}
        except Exception as error:  # noqa: BLE001 -- recorded and escalated
            outcome["stock"] = {"written": None, "error": f"{type(error).__name__}: {error}"[:500]}
    outcome["needs_a_person"] = (outcome["state"] == "FAILED" or bool(open_escalations) or bool(stale) or refused_units > 0
                                 or bool((outcome.get("stock") or {}).get("error")))
    directory.mkdir(parents=True, exist_ok=True)
    jsonl.append_row(directory / "ticks.jsonl", TICK_SCHEMA, outcome)
    if outcome["needs_a_person"] or outcome["state"] == "RAN":          # rewritten, never removed
        (directory / "attention.json").write_text(json.dumps({**outcome, "escalated_fetch_ids": escalated,
                                                              "escalated_open_fetch_ids": open_escalations}, indent=1) + "\n",
                                                  encoding="utf-8")
    return outcome


def exportable(rows: Iterable[Mapping[str, Any]], scope_version: str, held, pending_local: Iterable[str] = ()) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """The ledger rows an analysis export may take -- the last row of a fetch under the scope version is ``DONE_ANNOTATED``, its raw
    basis is ``RAW_PRESERVED`` now and no scientific hold covers the document **now** -- and why the others are left out.
    ``pending_local``: the fetch ids whose current basis is not ``RAW_PRESERVED`` (:func:`current_raw_basis`): a document among them
    is counted as ``PRESERVATION_PENDING_LOCAL`` (in whatever state it is) and never taken (CPD-0068: an export, a release or a
    dataset rests on preserved raw data only)."""
    chosen, left = [], {}
    pending_local = frozenset(pending_local)
    for fetch_id, row in sorted(last_state(rows, scope_version).items()):
        if fetch_id in pending_local:                  # whatever its state: until the raw data is preserved it is that alone
            left[PENDING_LOCAL] = left.get(PENDING_LOCAL, 0) + 1
        elif row["state"] != DONE_ANNOTATED:
            left[row["state"]] = left.get(row["state"], 0) + 1
        elif held(row):
            left["held_since_processing"] = left.get("held_since_processing", 0) + 1
        else:
            chosen.append(dict(row))
    return chosen, left


def replay_extractor(row: Mapping[str, Any]) -> E.Extractor:
    """The extractor a ledger row was made with: the one that replays it. A row that names none or an unregistered one is refused."""
    from . import analysis_export  # noqa: PLC0415

    try:
        return V.extractor(row.get("extractor"))
    except V.UnknownVersion as error:
        raise analysis_export.ExportRefused(f"{row.get('fetch_id')}: {error}") from None


def export_candidates(workspace: core_pipeline.Workspace, scope: Scope, *, store_root: Path, ledger: Path | None = None,
                      left: dict[str, int] | None = None, reg=None, skip: Iterable[str] = (),
                      left_ids: dict[str, list[str]] | None = None) -> Iterable[dict[str, Any]]:
    """Every annotated document an analysis export may take, one at a time, in sealed-pack order (the selection of
    :func:`export`, shared with the scientific dataset adapter ``coprepan.csd.press``). Extraction is run again and must give the
    payload the row names; the annotation is read from the layer store, never made here. Yields ``{"candidate"`` (what
    ``analysis_export.export_bundle`` takes, plus ``fetched_at``), ``"row"`` (the ledger row), ``"record"`` (the fetch record),
    ``"stored"`` (the pack's fetch record), ``"extracted"`` (the extraction), ``"annotation"`` (the NLP payload)``}``. What is
    left out is counted in ``left`` (and, when ``left_ids`` is given, named there by fetch id per reason). One version per document
    is NOT chosen here (the caller's rule). ``skip``: fetch ids the caller already holds -- neither read nor yielded (an
    incremental reader of the same ledger)."""
    from . import analysis_export, identity, nlp_annotation as NLP, registry  # noqa: PLC0415
    from . import quarter as QS  # noqa: PLC0415
    from .canary_driver import fetch_records, pack_ids  # noqa: PLC0415

    left = {} if left is None else left
    holds = source_monitor.holds(_REPOSITORY)
    conditioned, verdicts = OM.state(reg or registry.load_registry(_REPOSITORY / "config" / "outlet_registry.json"))
    if scope.admit_units:                         # never an open pack, never the request log of a running intake
        units = unit_admissions(workspace, check=False)
        started_at = {r["fetch_id"]: r for r in legacy_records(workspace, units["named_packs"]) + unit_records(units["admitted"])}
        regular_runs = units["regular_runs"]
    else:
        started_at = {r["fetch_id"]: r for r in fetch_records(workspace)}
        regular_runs = set()
    all_rows = ledger_rows(workspace, ledger)
    # CPD-0068: only documents whose raw data is RAW_PRESERVED *now* are taken; one processed from a local unit whose regular unit has
    # not arrived is counted as PRESERVATION_PENDING_LOCAL (it is annotated and kept, and joins an export once its basis is preserved)
    pending_local = {f for f, basis in current_raw_basis(workspace, all_rows, regular_runs=regular_runs).items() if basis != RAW_PRESERVED}
    chosen, counted = exportable(all_rows, versions_of(scope),
                                 lambda row: source_monitor.is_held(row["outlet_id"], started_at[row["fetch_id"]]["fetch_started_at"], holds)
                                 or OM.blocks(row, conditioned=conditioned, verdicts=verdicts),
                                 pending_local)
    left.update(counted)
    if left_ids is not None:                      # the same partition as `exportable`, by fetch id
        kept = {row["fetch_id"] for row in chosen}
        for fetch_id, row in sorted(last_state(all_rows, versions_of(scope)).items()):
            if fetch_id in pending_local:
                left_ids.setdefault(PENDING_LOCAL, []).append(fetch_id)
            elif row["state"] != DONE_ANNOTATED:
                left_ids.setdefault(row["state"], []).append(fetch_id)
            elif fetch_id not in kept:
                left_ids.setdefault("held_since_processing", []).append(fetch_id)
    skip = set(skip)
    wanted = {row["fetch_id"]: row for row in chosen if row["fetch_id"] not in skip}
    store = layer_store.LayerStore(store_root)
    reg = reg or registry.load_registry(_REPOSITORY / "config" / "outlet_registry.json")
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
            extracted = replay_extractor(row).run(pack.read_body(sealed, entry), body_sha256=stored["body_sha256"],
                                                  **core_pipeline._extraction_arguments(stored))
            if sha256_bytes(extracted.payload) != row["extraction_payload_sha256"]:
                raise analysis_export.ExportRefused(f"{entry.fetch_id}: the extraction is not the one the ledger row names")
            url = record["request"]["requested_url"]
            key = identity.canonical_url_key(reg.url_rules(record["outlet_id"]), requested_url=url,
                                             final_url=stored["response"].get("final_url")).key
            document = identity.document_id(record["outlet_id"], key)
            version = identity.document_version_id(document, extracted.record["extracted_text_sha256"])
            if analysis_export.typed_refusal(version, extracted.record):
                # a unit whose block kind gives another text type than its own (a BODY block of kind `caption`) has no decided
                # unit kind in the contract (§8.1.2). Annotated and kept in the ledger, left out of the bundle and counted. A
                # module caption of another kind is no such case since typed-projection/2: it is left out alone (CPD-0060).
                left["not_in_bundle_unit_kind"] = left.get("not_in_bundle_unit_kind", 0) + 1
                if left_ids is not None:
                    left_ids.setdefault("not_in_bundle_unit_kind", []).append(entry.fetch_id)
                continue
            skipped = analysis_export.typed_projection(version, extracted.record)[1]
            if skipped:
                left["units_left_out_module_caption_of_another_kind"] = left.get("units_left_out_module_caption_of_another_kind", 0) + len(skipped)
            annotation = json.loads(store.read(NLP.STAGE, row["nlp"]["fingerprint"]).decode("utf-8"))
            sentences, texts = NLP.export_annotation(annotation)
            candidate = {"outlet_id": record["outlet_id"], "document_id": document, "record": extracted.record,
                         "document_version_id": version,
                         "annotation": sentences, "unit_texts": texts, "normalized": True, "fetched_at": record["fetch_started_at"]}
            stated = row["publication_date"]
            candidate["publication_date"] = {"date": stated["date"], "basis": stated["basis"],
                                             "cohort": QS.quarter_of(date.fromisoformat(stated["date"])).label}
            yield {"candidate": candidate, "row": row, "record": record, "stored": stored, "extracted": extracted,
                   "annotation": annotation}
    if wanted:
        raise analysis_export.ExportRefused(f"{len(wanted)} annotated document(s) are in no sealed pack")


def export(workspace: core_pipeline.Workspace, scope: Scope, *, store_root: Path, out_dir: Path, ledger: Path | None = None) -> dict[str, Any]:
    """The typed, normalised ``crosscorpus-analysis/v1`` bundle of what the processing ledger holds as annotated
    (:func:`export_candidates`), one version per document: the newest fetch. The bundle is marked a fixture: the joint release
    contract is not adopted, so nothing here is a release."""
    from . import analysis_contract as AC, analysis_export, nlp_annotation as NLP, registry  # noqa: PLC0415

    left: dict[str, int] = {}
    reg = registry.load_registry(_REPOSITORY / "config" / "outlet_registry.json")
    documents: dict[str, dict[str, Any]] = {}
    morph: set[str] = set()
    for found in export_candidates(workspace, scope, store_root=store_root, ledger=ledger, left=left, reg=reg):
        candidate, document = found["candidate"], found["candidate"]["document_id"]
        morph.update(m for unit in found["annotation"]["units"] for sentence in unit["sentences"] for token in sentence
                     for m in token["morph"])
        if document not in documents or documents[document]["fetched_at"] < candidate["fetched_at"]:
            documents[document] = candidate           # one version per document: the newest fetch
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


__all__ = ["LedgerView", "reprocess", "ReprocessRefused", "REPROCESS", "replay_extractor", "Scope", "ScopeInactive", "load_scope", "plan", "run","eligible", "last_state", "blocked", "process_document",
           "admitted_runs", "intake_authorizations", "outlet_zones", "acquisition_context", "AcquisitionContext", "HELD_DATE",
           "intake_running", "tick", "exportable", "export_candidates", "export", "ledger_path", "ledger_rows", "DONE_ANNOTATED", "DONE_NOT_CORE", "HELD", "FAILED", "ESCALATED",
           "TERMINAL", "RAW_PRESERVED", "LOCAL_VERIFIED", "PENDING_LOCAL", "local_units_allowed", "unit_admissions", "unit_records", "row_raw_basis",
           "current_raw_basis"]
