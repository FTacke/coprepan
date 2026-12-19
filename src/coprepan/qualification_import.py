"""Admission of the raw pages of closed source-qualification runs into regular scientific processing (design:
``docs/intake/qualification_import_design_2026-12-19.md``). PROPOSED, not activated: nothing here is called by the tick.

A qualification canary (``qa-1``, ``qa-2``, ``qr-1`` of 2026-12-17 and the older canaries) fetched item pages under a delegated
*operator* authorisation (``DOA-*``) and left them in sealed packs. Regular processing (``scientific_processing``) does not take
them: the holdout register protects every run that started at or after ``protected_from`` unless the run is *admitted*, and a run
is admitted only through an ``exchange/v1`` unit of an intake that a tracked ``DELEGATED_INTAKE_AUTHORIZATION`` names. This module
is the missing bridge, and only that: it **computes** which fetches may be named by such a unit and **renders** the unit. It does
not process, extract, annotate or decide anything scientific; the unit is taken by the same ``tick`` as every other unit (date rule,
CORE, holds, quarter rule), and the incremental press takes the resulting ledger rows through its own cursor.

The pure core (:func:`classify`, :func:`render_unit`, :func:`check_authorization`) takes plain facts (:class:`View`) and touches no
file. The loaders (:func:`load_runs`, :func:`load_view`) only read the workspace; an unpreserved pack is never opened. A unit is
written only to an explicit directory outside the workspace and outside the repository (:func:`write_units`), under the layout of the
workspace (``<out>/intake/<intake_id>/units/<run_id>.json``), through ``exchange.write_unit`` -- write-once, and validated by
``exchange.validate_unit`` before it is written.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from . import exchange as X
from .canonical import record_json, sha256_file
from .source_monitor import is_held

SCHEMA = "coprepan-qualification-import-census/v1"
ITEM, FETCHED, RAW_PRESERVED = "item", "FETCHED", "RAW_PRESERVED"
PENDING_STATES = frozenset({"FETCHED", "RAW_VERIFIED", "PRESERVATION_PENDING"})
_FILE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,180}$")
_DOA = re.compile(r"\bDOA-\d{4}-\d{2}-\d{2}-\d+\b")

# --- why a fetch is not delivered (closed vocabulary) ------------------------------------------------------------------------
CANDIDATE = "candidate"
HOLDOUT_LISTED = "holdout_run_listed"               # never admitted, whatever a unit says
NOT_ITEM = "not_item"
NOT_FETCHED = "outcome_not_fetched"
NON_2XX = "non_2xx"
ALREADY_PROCESSED = "already_in_scientific_ledger"  # any row of any scope version: never processed again by this path
PENDING = "pending_preservation"                    # FETCHED / RAW_VERIFIED / PRESERVATION_PENDING: its pack is never read
STATE_OTHER = "preservation_state_other"
RECORD_INCOMPLETE = "raw_preserved_without_promotion_record"
BEFORE_SCOPE = "before_scope_fetched_from"          # no backfill (AGENTS.md section 11)
PACK_UNKNOWN = "pack_unknown_to_ledger"
PACK_NOT_FULLY_PRESERVED = "pack_not_fully_preserved"   # the pack holds a fetch that is not RAW_PRESERVED: not read
PACK_NOT_SEALED = "pack_not_sealed"
PACK_DIGEST = "pack_digest_not_the_verified_one"
PACK_SHARED = "pack_shared_with_other_run"
HELD = "outlet_scientific_hold"                     # only when asked for (`exclude_held`): the regular tick labels, it does not drop
BLOCKING = frozenset({PENDING, STATE_OTHER, RECORD_INCOMPLETE, PACK_UNKNOWN, PACK_NOT_FULLY_PRESERVED, PACK_NOT_SEALED, PACK_DIGEST,
                      PACK_SHARED})   # a run holding one of these is not closed-and-verified: no unit for the run at all
RUN_REASONS = ("run_not_completed", "run_without_frozen_baseline", "run_has_unverified_items", "operator_authorization_not_adopted")


class ImportRefused(ValueError):
    """A request this module will not carry out (a path inside the workspace, an unrecorded authorisation, a changed unit)."""


# --- facts -------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class RunSpec:
    run_id: str
    label: str                                  # the wave label of its frozen baseline (qa-1, qr-1, wq-3, ...)
    operator_authorization_id: str | None       # DOA-*: under which the requests were made
    baseline_id: str | None                     # manifest digest of the frozen baseline; becomes the unit's ``plan_sha256``
    status: str | None                          # result.json status of the run
    finished_at: str | None = None


@dataclass(frozen=True)
class FetchFact:
    fetch_id: str
    run_id: str
    outlet_id: str
    fetch_kind: str
    outcome: str
    status: int | None
    requested_url: str
    fetch_started_at: str | None = None         # known only where the preserved pack was read
    candidate_id: str | None = None
    feed_published: tuple[str, ...] = ()


@dataclass(frozen=True)
class PreservationFact:
    state: str | None
    pack_id: str | None = None
    master: str | None = None                   # where promotion put the pack (RAW_PRESERVED transition)
    verified_pack_sha256: str | None = None     # RAW_VERIFIED transition


@dataclass(frozen=True)
class PackFact:
    pack_id: str
    states: frozenset[str]                      # ledger states of every fetch the ledger puts into this pack
    runs: frozenset[str]                        # runs of those fetches
    sealed: bool = False
    sha256: str | None = None                   # computed from the sealed file; None when it was not (and must not be) read
    bytes: int | None = None


@dataclass(frozen=True)
class View:
    """A read-only picture of the workspace and the repository; everything classification needs."""

    fetches: tuple[FetchFact, ...]
    preservation: Mapping[str, PreservationFact]
    packs: Mapping[str, PackFact]
    processed: Mapping[str, str]                # fetch_id -> state of its last row in <ws>/scientific/processing.jsonl (any scope version)
    holdout_listed: frozenset[str] = frozenset()
    reserved: Callable[[FetchFact], Any] = field(default=lambda fetch: None)
    holds: tuple[Mapping[str, Any], ...] = ()
    fetched_from: str = "0000-01-01T00:00:00Z"


@dataclass(frozen=True)
class Classified:
    fetch: FetchFact
    reason: str                                 # CANDIDATE or one of the vocabulary above
    held: str | None = None                     # id of the scientific hold that will label it at processing (not a refusal)
    reserved: str | None = None                 # id of the open reservation that keeps ``eligible`` from taking it for now (not a refusal)


@dataclass(frozen=True)
class RunPlan:
    run: RunSpec
    items: tuple[Classified, ...]
    problems: tuple[str, ...]                   # why the run may not get a unit at all (empty = unit-ready)

    @property
    def candidates(self) -> tuple[Classified, ...]:
        return tuple(c for c in self.items if c.reason == CANDIDATE)

    @property
    def unit_ready(self) -> bool:
        return not self.problems and bool(self.candidates)

    @property
    def admissible(self) -> tuple[Classified, ...]:
        return self.candidates if not self.problems else ()


# --- classification (pure) ---------------------------------------------------------------------------------------------------


def _instant_ok(started: str | None, floor: str) -> bool:
    return started is not None and started >= floor


def classify(runs: Iterable[RunSpec], view: View, *, exclude_held: bool = False) -> list[RunPlan]:
    """One :class:`RunPlan` per run. Order of the item verdicts: holdout, kind, outcome, status, already processed, preservation,
    scope date, reservation, pack. A run with one 2xx item that is neither delivered nor deliberately left out (pending, unverified
    pack, ...) is **not unit-ready**: the unit of a run is write-once and states that every 2xx item of the run is RAW_PRESERVED
    (``exchange.py``), so a partial unit would close the run for good."""
    by_run: dict[str, list[FetchFact]] = {}
    for fetch in view.fetches:
        by_run.setdefault(fetch.run_id, []).append(fetch)
    plans = []
    for run in runs:
        items = []
        for fetch in sorted(by_run.get(run.run_id, []), key=lambda f: f.fetch_id):
            items.append(_classify_one(run, fetch, view, exclude_held))
        problems = []
        if run.status != "COMPLETED":
            problems.append("run_not_completed")
        if not run.baseline_id:
            problems.append("run_without_frozen_baseline")
        if any(c.reason in BLOCKING for c in items):
            problems.append("run_has_unverified_items")
        plans.append(RunPlan(run, tuple(items), tuple(problems)))
    return plans


def _classify_one(run: RunSpec, fetch: FetchFact, view: View, exclude_held: bool) -> Classified:
    if run.run_id in view.holdout_listed:
        return Classified(fetch, HOLDOUT_LISTED)
    if fetch.fetch_kind != ITEM:
        return Classified(fetch, NOT_ITEM)
    if fetch.outcome != FETCHED:
        return Classified(fetch, NOT_FETCHED)
    if fetch.status is None or not 200 <= fetch.status < 300:
        return Classified(fetch, NON_2XX)
    if fetch.fetch_id in view.processed:
        return Classified(fetch, ALREADY_PROCESSED)
    fact = view.preservation.get(fetch.fetch_id)
    state = fact.state if fact else None
    if state in PENDING_STATES:
        return Classified(fetch, PENDING)
    if state != RAW_PRESERVED:
        return Classified(fetch, STATE_OTHER)
    if not fact.master or not fact.verified_pack_sha256 or not fact.pack_id:
        return Classified(fetch, RECORD_INCOMPLETE)
    pack = view.packs.get(fact.pack_id)
    if pack is None:
        return Classified(fetch, PACK_UNKNOWN)
    if pack.states != {RAW_PRESERVED}:
        return Classified(fetch, PACK_NOT_FULLY_PRESERVED)
    if pack.runs != {run.run_id}:
        return Classified(fetch, PACK_SHARED)
    if not pack.sealed or pack.sha256 is None:
        return Classified(fetch, PACK_NOT_SEALED)
    if pack.sha256 != fact.verified_pack_sha256:
        return Classified(fetch, PACK_DIGEST)
    if not _instant_ok(fetch.fetch_started_at, view.fetched_from):
        return Classified(fetch, BEFORE_SCOPE)
    # A reserved document is still delivered: ``eligible`` applies the reservation register at every plan, so the document waits while
    # the reservation is open and is processed when it closes. Leaving it out of the unit would lose it for good (a pack that a
    # unit names is no longer read as a legacy pack).
    reserved = view.reserved(fetch)
    hold = is_held(fetch.outlet_id, fetch.fetch_started_at, view.holds)
    if hold and exclude_held:
        return Classified(fetch, HELD, hold.get("hold_id"), reserved[0] if reserved else None)
    return Classified(fetch, CANDIDATE, hold.get("hold_id") if hold else None, reserved[0] if reserved else None)


# --- authorisation (pure) ----------------------------------------------------------------------------------------------------


def check_authorization(plans: Iterable[RunPlan], *, intake_id: str, authorization_id: str, recorded: Mapping[str, str],
                        adopted_by: Mapping[str, frozenset[str]], adopt: Iterable[str]) -> dict[str, list[str]]:
    """``{"unit": [...], "runs": {run_id: [...]}}``: what stands between these runs and a unit ``admit_units`` would take.

    ``recorded`` is ``scientific_processing.intake_authorizations()`` ({intake_id: authorization_id}); the unit's pair must be in it,
    exactly as ``unit_admissions`` and the press demand. ``adopted_by`` maps an authorisation record to the ``DOA-*`` ids its text
    names; every ``adopt`` id must be named by the record, and every run's operator authorisation must be one of them. Nothing is
    inferred: a run whose requests were made under an authorisation the intake record does not name is not delivered."""
    unit: list[str] = []
    if not _FILE_NAME.match(intake_id or ""):
        unit.append(f"intake id not usable as a directory name: {intake_id!r}")
    if recorded.get(intake_id) != authorization_id:
        unit.append(f"intake {intake_id!r} is not recorded in this repository under {authorization_id!r} (recorded: {recorded.get(intake_id)!r})")
    adopt = frozenset(adopt)
    if not adopt:
        unit.append("no operator authorisation (DOA-*) is named as adopted")
    named = adopted_by.get(authorization_id, frozenset())
    unit.extend(f"{doa} is not named in the record {authorization_id}" for doa in sorted(adopt - named))
    runs = {p.run.run_id: ([f"operator authorisation {p.run.operator_authorization_id!r} is not adopted"]
                           if p.run.operator_authorization_id not in adopt else []) for p in plans}
    return {"unit": unit, "runs": runs}


# --- rendering (pure) --------------------------------------------------------------------------------------------------------


def render_unit(plan: RunPlan, view: View, *, intake_id: str, authorization_id: str, checked_at: str) -> dict[str, Any]:
    """The ``coprepan-acquisition-unit/v1`` of one unit-ready run (every field of ``exchange.UNIT_KEYS``; the contract allows no
    other). ``plan_sha256`` is the digest of the run's frozen baseline (the nearest thing a canary has to an intake plan);
    ``quarter_scope`` is what the run itself recorded (``None`` for a canary: the date rule then falls back to the fetch time, as it
    does for every legacy document); ``selection`` is ``None`` (no selection tier exists for a qualification); ``closed_at`` is the
    instant the run finished. Raises :class:`ImportRefused` for a run that is not unit-ready, :class:`exchange.ExchangeError` for
    a unit the contract refuses."""
    if not plan.unit_ready:
        raise ImportRefused(f"{plan.run.run_id}: not unit-ready ({', '.join(plan.problems) or 'no candidate'})")
    delivered = plan.candidates
    packs = {}
    for c in delivered:
        pack = view.packs[view.preservation[c.fetch.fetch_id].pack_id]
        packs[pack.pack_id] = {"pack_id": pack.pack_id, "sha256": pack.sha256, "bytes": pack.bytes}
    item_fetches = sum(1 for f in view.fetches if f.run_id == plan.run.run_id and f.fetch_kind == ITEM)
    unit = {
        "schema": X.UNIT_SCHEMA, "intake_id": intake_id, "run_id": plan.run.run_id, "authorization_id": authorization_id,
        "plan_sha256": plan.run.baseline_id, "closed_at": plan.run.finished_at or checked_at, "quarter_scope": None, "holdout": False,
        "verification": {"status": "PASS", "method": X.VERIFICATION_METHOD, "checked_at": checked_at},
        "backup_state": "NOT_YET",
        "counts": {"item_fetches": item_fetches, "items_2xx": len(delivered), "raw_preserved": len(delivered)},
        "packs": [packs[k] for k in sorted(packs)],
        "items": [{"fetch_id": c.fetch.fetch_id, "pack_id": view.preservation[c.fetch.fetch_id].pack_id, "outlet_id": c.fetch.outlet_id,
                   "requested_url": c.fetch.requested_url, "fetch_started_at": c.fetch.fetch_started_at, "status": c.fetch.status,
                   "candidate_id": c.fetch.candidate_id, "feed_published": list(c.fetch.feed_published), "selection": None}
                  for c in delivered]}
    X.validate_unit(unit)
    return unit


def _comparable(unit: Mapping[str, Any]) -> dict[str, Any]:
    """A unit without the instant of the check (the one field two builds of the same facts do not share)."""
    copy = json.loads(json.dumps(unit))
    copy["verification"].pop("checked_at", None)
    return copy


# --- writing (the only side effect of this module besides reading) -----------------------------------------------------------


def assert_outside(path: Path, forbidden: Iterable[Path]) -> Path:
    """The resolved ``path``, or :class:`ImportRefused` when it is, or lies inside, one of the forbidden roots (the workspace, the
    repository). Nothing is created here."""
    resolved = Path(path).resolve()
    for root in forbidden:
        root = Path(root).resolve()
        if resolved == root or root in resolved.parents:
            raise ImportRefused(f"{resolved} lies inside {root}: this tool writes proposals outside the workspace and the repository only")
    return resolved


def write_units(plans: Iterable[RunPlan], view: View, out_dir: Path, *, intake_id: str, authorization_id: str, checked_at: str,
                forbidden: Iterable[Path], authorization: Mapping[str, list[str]] | None = None) -> list[dict[str, Any]]:
    """Render and write the unit of every unit-ready run under ``out_dir`` (layout of the workspace). Idempotent: a unit that is
    already there and equals the new one (apart from ``checked_at``) is left alone (``UNCHANGED``); a different one is a
    ``CONFLICT`` and is not touched -- a unit is never rewritten. With ``authorization`` (from :func:`check_authorization`) any
    problem refuses the whole batch before a byte is written. Returns one result per run."""
    out = assert_outside(out_dir, forbidden)
    plans = list(plans)
    if authorization is not None and authorization["unit"]:
        raise ImportRefused("authorisation: " + "; ".join(authorization["unit"]))
    results = []
    for plan in plans:
        row = {"run_id": plan.run.run_id, "label": plan.run.label, "state": None, "items": len(plan.candidates), "reasons": list(plan.problems)}
        extra = (authorization or {"runs": {}})["runs"].get(plan.run.run_id) or []
        if extra:
            row.update(state="REFUSED", reasons=row["reasons"] + extra)
        elif not plan.unit_ready:
            row.update(state="NOT_READY" if plan.candidates or plan.problems else "NOTHING_TO_DELIVER")
        else:
            unit = render_unit(plan, view, intake_id=intake_id, authorization_id=authorization_id, checked_at=checked_at)
            path = X.unit_path(out, intake_id, plan.run.run_id)
            if path.exists():
                same = _comparable(X.read_unit(path)) == _comparable(unit)
                row.update(state="UNCHANGED" if same else "CONFLICT", path=str(path))
            else:
                row.update(state="WRITTEN", path=str(X.write_unit(out, unit)))
        results.append(row)
    return results


# --- the census (pure) -------------------------------------------------------------------------------------------------------


def census(plans: Iterable[RunPlan]) -> dict[str, Any]:
    """Counts only: per run and per outlet, what is deliverable now, what waits and why the rest is left out. Every fetch of
    the runs is in exactly one bucket (``deliverable_now`` + ``waiting_for_run`` + one reason)."""
    runs, outlets = [], {}
    total: Counter[str] = Counter()
    for plan in plans:
        reasons: Counter[str] = Counter(c.reason for c in plan.items if c.reason != CANDIDATE)
        now = len(plan.admissible)
        waiting = len(plan.candidates) - now
        held = sum(1 for c in plan.candidates if c.held)
        reserved = sum(1 for c in plan.candidates if c.reserved)
        runs.append({"label": plan.run.label, "run_id": plan.run.run_id, "operator_authorization_id": plan.run.operator_authorization_id,
                     "fetches": len(plan.items), "deliverable_now": now, "waiting_for_run": waiting, "of_which_held_label": held,
                     "of_which_reserved_now": reserved, "unit_ready": plan.unit_ready, "run_problems": list(plan.problems),
                     "left_out": dict(sorted(reasons.items()))})
        total.update({"fetches": len(plan.items), "deliverable_now": now, "waiting_for_run": waiting, "of_which_held_label": held,
                      "of_which_reserved_now": reserved})
        total.update({f"left_out:{k}": v for k, v in reasons.items()})
        for c in plan.items:
            bucket = outlets.setdefault(c.fetch.outlet_id, Counter())
            bucket["fetches"] += 1
            key = "deliverable_now" if c in plan.admissible else "waiting_for_run" if c.reason == CANDIDATE else f"left_out:{c.reason}"
            bucket[key] += 1
    return {"schema": SCHEMA, "totals": dict(sorted(total.items())), "runs": runs,
            "outlets": {k: dict(sorted(v.items())) for k, v in sorted(outlets.items())}}


# --- loaders (read only) -----------------------------------------------------------------------------------------------------


def load_runs(runtime: Path, repository: Path, *, intake_baselines: bool = False) -> list[RunSpec]:
    """The canary runs of the workspace, each tied to its frozen baseline: ``runs/<run_id>/run.json`` names its baseline digest
    (``configuration.baseline_id``); ``docs/canary/BASELINE_FROZEN_*.json`` gives the wave and the operator authorisation. A run
    whose baseline is not a tracked canary baseline is not listed (intake runs have their own units)."""
    baselines: dict[str, tuple[str, str | None]] = {}
    directories = [Path(repository) / "docs" / "canary"] + ([Path(repository) / "docs" / "intake"] if intake_baselines else [])
    for directory in directories:
        for path in sorted(directory.glob("BASELINE_FROZEN_*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            auth = ((doc.get("canary") or doc.get("intake") or {}).get("authorization") or {})
            label = auth.get("wave") or path.stem.split("_", 3)[-1]
            baselines[doc["manifest_sha256"]] = (label, auth.get("authorization_id"))
    runs = []
    for run_file in sorted((Path(runtime) / "runs").glob("*/run.json")):
        baseline = (json.loads(run_file.read_text(encoding="utf-8")).get("configuration") or {}).get("baseline_id")
        if baseline not in baselines:
            continue
        result = run_file.with_name("result.json")
        done = json.loads(result.read_text(encoding="utf-8")) if result.exists() else {}
        runs.append(RunSpec(run_file.parent.name, baselines[baseline][0], baselines[baseline][1], baseline, done.get("status"),
                            done.get("finished_at")))
    return runs


def load_view(runtime: Path, repository: Path, runs: Iterable[RunSpec], *, with_acquisition_context: bool = False) -> View:
    """Read the request log, the preservation ledger, the scientific ledger and the sealed packs of the given runs. A pack is
    opened (hashed, scanned for the fetch times) only when the ledger says **every** fetch in it is ``RAW_PRESERVED`` and it is
    sealed; a pack with any pending fetch is not opened. Nothing is written. ``with_acquisition_context`` adds the feed dates
    (reads the whole discovery table: slow, needed only to render a unit)."""
    from . import core_pipeline, http_acquisition, pack as pack_module, reservations, scientific_processing as SP, source_monitor
    from .validation_holdout import holdout_runs

    workspace = core_pipeline.Workspace(Path(runtime))
    wanted = {r.run_id for r in runs}
    facts: dict[str, FetchFact] = {}
    for row in http_acquisition.request_rows(workspace):
        if row.get("event") != "FINISHED" or row.get("run_id") not in wanted:
            continue
        for fetch_id in row.get("fetch_ids") or ():
            facts[fetch_id] = FetchFact(fetch_id, row["run_id"], "", row.get("fetch_kind") or "", row.get("final") or "",
                                        (row.get("result") or {}).get("status"), row.get("url") or "", None, row.get("candidate_id"))
    channel_of: dict[str, str] = {}
    run_of: dict[str, str] = {}
    state: dict[str, str] = {}
    pack_of: dict[str, str] = {}
    master: dict[str, str] = {}
    verified: dict[str, str] = {}
    for record in workspace.ledger().records():
        subject = record.subject
        state[subject] = record.new_state
        if record.details.get("run_id"):
            run_of[subject] = record.details["run_id"]
        if record.details.get("channel_id"):
            channel_of[subject] = record.details["channel_id"]
        if record.new_state == "FETCHED" and record.details.get("pack_id"):
            pack_of[subject] = record.details["pack_id"]
        elif record.new_state == "RAW_VERIFIED":
            verified[subject] = record.details.get("pack_sha256") or ""
        elif record.new_state == RAW_PRESERVED:
            master[subject] = record.details.get("master") or ""
    needed_packs = {pack_of[f] for f in facts if f in pack_of}
    pack_states: dict[str, set[str]] = {p: set() for p in needed_packs}
    pack_runs: dict[str, set[str]] = {p: set() for p in needed_packs}
    for subject, identifier in pack_of.items():
        if identifier in pack_states:
            pack_states[identifier].add(state[subject])
            pack_runs[identifier].add(run_of.get(subject, ""))
    packs: dict[str, PackFact] = {}
    started: dict[str, str] = {}
    for identifier in sorted(needed_packs):
        sealed = workspace.packs / f"{identifier}.warc.gz"
        fact = PackFact(identifier, frozenset(pack_states[identifier]), frozenset(pack_runs[identifier]))
        if fact.states == {RAW_PRESERVED} and sealed.exists():        # the only case in which a pack is opened
            digest, size = sha256_file(sealed)
            fact = replace(fact, sealed=True, sha256=digest, bytes=size)
            for entry in pack_module.scan(sealed, identifier):
                if entry.fetch_id in facts:
                    record = pack_module.read_fetch_record(sealed, entry)
                    started[entry.fetch_id] = record["fetch_started_at"]
        packs[identifier] = fact
    preservation = {f: PreservationFact(state.get(f), pack_of.get(f), master.get(f), verified.get(f)) for f in facts}

    def outlet(fetch: FetchFact) -> str:          # the pack id names its outlet; before a pack, the channel or the candidate does
        if fetch.fetch_id in pack_of and pack_module.is_pack_id(pack_of[fetch.fetch_id]):
            return pack_module.pack_outlet(pack_of[fetch.fetch_id])
        return (channel_of.get(fetch.fetch_id) or fetch.candidate_id or "unknown:").split(":")[0]
    facts = {k: replace(v, outlet_id=outlet(v)) for k, v in facts.items()}
    if with_acquisition_context:
        context = SP.acquisition_context(workspace)
        facts = {k: replace(v, candidate_id=context.candidate.get(k) or v.candidate_id,
                            feed_published=tuple(context.feed.get(context.candidate.get(k), ()))) for k, v in facts.items()}
    facts = {k: replace(v, fetch_started_at=started.get(k)) for k, v in facts.items()}
    processed = {row["fetch_id"]: row["state"] for row in SP.ledger_rows(workspace)}     # any row, any scope version
    register = reservations.load(repository)
    return View(tuple(facts[k] for k in sorted(facts)), preservation, packs, processed, frozenset(holdout_runs(repository)),
        lambda fetch: reservations.reserved({"request": {"requested_url": fetch.requested_url}, "fetch_started_at": fetch.fetch_started_at,
                                             "outlet_id": fetch.outlet_id}, register),
        tuple(source_monitor.holds(repository)), SP.load_scope(repository).fetched_from)


def recorded_authorizations(repository: Path) -> tuple[dict[str, str], dict[str, frozenset[str]]]:
    """``(scientific_processing.intake_authorizations(), {authorization_id: DOA ids its record names})``."""
    from . import scientific_processing as SP

    named = {}
    for path in sorted((Path(repository) / "config" / "intake" / "authorizations").glob("*.json")):
        text = path.read_text(encoding="utf-8")
        named[json.loads(text)["authorization_id"]] = frozenset(_DOA.findall(text))
    return SP.intake_authorizations(Path(repository)), named


__all__ = ["RunSpec", "FetchFact", "PreservationFact", "PackFact", "View", "Classified", "RunPlan", "ImportRefused", "classify",
           "check_authorization", "render_unit", "write_units", "assert_outside", "census", "load_runs", "load_view",
           "recorded_authorizations", "CANDIDATE", "HOLDOUT_LISTED", "NOT_ITEM", "NOT_FETCHED", "NON_2XX", "ALREADY_PROCESSED", "PENDING",
           "STATE_OTHER", "RECORD_INCOMPLETE", "BEFORE_SCOPE", "PACK_UNKNOWN", "PACK_NOT_FULLY_PRESERVED", "PACK_NOT_SEALED",
           "PACK_DIGEST", "PACK_SHARED", "HELD", "BLOCKING", "SCHEMA"]
